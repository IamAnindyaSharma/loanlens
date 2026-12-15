"""Step 11 audit trail: reports/agent_runs/<run>/verification_rounds.json. Fake model only, no cost.

The file is written once per run that reaches the verify node, never overwrites, never changes the
run, and is not part of any hash, evidence.json or the approval record.
"""
import json
import pathlib

import pytest
from test_agents import go, where  # noqa: F401
from test_stage3b_step11 import REQUEST, events, fake, log_lines, memo_fake

import approval
import graph
import report_writer
import rules


def rounds_file(out):
    return pathlib.Path(out["run_dir"]) / "verification_rounds.json"


def load(out):
    return json.loads(rounds_file(out).read_text())


def bad_then_clean(ids):
    return lambda n: (f"Grade A rose 7.77 points [{ids['sql']}]." if n == 0
                      else f"Counts by grade are in the evidence [{ids['sql']}].")


# ---------------------------------------------------------------- what is written

def test_run_with_no_revision_has_one_round(where):
    ids = {}
    f = fake("answer", lambda n: f"Counts by grade are in the evidence [{ids['sql']}].", ids)
    out = go(where, f, request="grade counts")
    body = load(out)
    assert body["run_id"] == out["run_id"] and len(body["rounds"]) == 1
    [r] = body["rounds"]
    assert r["round"] == 1 and r["issues"] == [] and r["revision"] is None
    assert r["claim_counts"] == out["verification"]["claim_counts"]
    assert r["model_review"] == []                       # the model review of the final draft
    assert r["draft"] == out["answer"]


def test_run_with_one_revision_lists_issues_and_the_removed_figure(where):
    ids = {}
    out = go(where, fake("answer", bad_then_clean(ids), ids), request="grade counts")
    r1, r2 = load(out)["rounds"]
    assert [r1["round"], r2["round"]] == [1, 2]
    [issue] = r1["issues"]
    assert issue["claim"] == "7.77 points" and issue["status"] == "not recomputable" and issue["line"] == 1
    assert set(issue) == {"line", "claim", "status", "nearest", "reason"} and "7.77 points" in issue["reason"]
    assert r1["revision"] is None and r1["model_review"] is None
    assert r2["revision"] == {"outcome": "applied", "removed": ["7.77 points"], "added": []}
    assert r2["issues"] == [] and r2["model_review"] == []
    assert "7.77" in r1["draft"] and "7.77" not in r2["draft"]


def test_mismatch_issue_carries_the_nearest_value(where):
    ids = {}
    f = fake("answer", lambda n: f"Grade A is 7.77 percent [{ids['sql']}].", ids)
    out = go(where, f, request="grade counts")
    # whatever the status, nearest is the verifier's own value for that claim, or None
    for r in load(out)["rounds"]:
        for issue in r["issues"]:
            row = next(c for c in out["verification"]["claims"]
                       if c["line"] == issue["line"] and c["shown"] == issue["claim"])
            assert issue["status"] == row["status"] and issue["nearest"] == row["nearest"]


def test_each_round_sha_matches_its_draft(where):
    ids = {}
    out = go(where, fake("answer", bad_then_clean(ids), ids), request="grade counts")
    for r in load(out)["rounds"]:
        assert r["sha256"] == approval.sha256(r["draft"])


def test_rejected_revision_lists_the_figure_it_tried_to_add(where):
    ids = {}
    f = fake("answer", lambda n: (f"Grade A rose 7.77 points [{ids['sql']}]." if n == 0
                                  else f"Grade A rose 9.99 points [{ids['sql']}]."), ids)
    out = go(where, f, request="grade counts")
    rounds = load(out)["rounds"]
    assert len(rounds) == 3                                  # two rejected revisions, each re-verified
    assert rounds[1]["revision"] == {"outcome": "rejected (added figures)", "removed": [],
                                     "added": ["9.99 points"]}
    assert all("9.99" not in r["draft"] for r in rounds)
    assert rounds[-1]["model_review"] == [] and rounds[-1]["issues"]


def test_loop_that_never_converges_records_every_round(where):
    ids = {}
    f = fake("answer", lambda n: f"Grade A rose 7.77 points [{ids['sql']}].", ids)
    out = go(where, f, request="grade counts")
    rounds = load(out)["rounds"]
    assert len(rounds) == 3 and rounds[-1]["issues"] and rules.COULD_NOT_VERIFY in out["answer"]
    assert [r["revision"]["outcome"] for r in rounds[1:]] == ["applied", "applied"]
    assert rounds[-1]["revision"]["removed"] == [] and rounds[-1]["revision"]["added"] == []


# ---------------------------------------------------------------- never overwrites, never changes the run

def test_write_refuses_to_overwrite(where, tmp_path):
    ids = {}
    out = go(where, fake("answer", bad_then_clean(ids), ids), request="grade counts")
    path = rounds_file(out)
    before = path.read_bytes()
    ctx = type("C", (), {"run_id": "r", "dir": path.parent})()
    graph.ROUNDS["r"] = {"rounds": [{"round": 1}], "pending": None}
    with pytest.raises(FileExistsError):
        graph.write_rounds(ctx)
    assert path.read_bytes() == before and "r" not in graph.ROUNDS


def test_a_run_that_never_reaches_verify_writes_nothing(where):
    from test_agents import Fake, plan_of, reply, text
    f = Fake(plan=reply(text(json.dumps({"decision": "decline", "message": "No.", "steps": []}))))
    out = go(where, f, request="Approve this loan for John.")
    assert not rounds_file(out).exists()


def test_a_failed_write_does_not_change_the_run(where, monkeypatch):
    ids = {}
    clean = go(where, memo_fake(ids), request=REQUEST, mode="goal", auto_approve=True, approve=lambda i: True)

    def boom(ctx):
        raise OSError("disk full")
    monkeypatch.setattr(graph, "write_rounds", boom)
    shown = []
    ids2 = {}
    from test_agents import go as _go  # noqa: F401
    import run
    out = run.run_request(REQUEST, "goal", client=memo_fake(ids2), auto_approve=True,
                          approve=lambda i: True, show=shown.append, runs_dir=where["runs_dir"],
                          ledger=where["ledger"])
    assert out["status"] == clean["status"] == "done"
    assert out["approval"]["decision"] == "approved" and out["verification"]["passed"] == clean["verification"]["passed"]
    assert not rounds_file(out).exists()
    [event] = events(out, "rounds_not_written")
    assert event["error"] == "OSError: disk full"
    assert [s for s in shown if "verification_rounds.json not written" in str(s)] == [
        "verification_rounds.json not written (OSError: disk full); the run is unchanged."]
    assert (pathlib.Path(out["run_dir"]) / "memo_final.md").exists()


def test_an_existing_file_is_reported_not_raised(where, monkeypatch):
    """The run's own folder already holds the file: the write fails with FileExistsError, the run is fine."""
    import context
    real = context.RunContext.__init__

    def init(self, *a, **k):
        real(self, *a, **k)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "verification_rounds.json").write_text("existing")
    monkeypatch.setattr(context.RunContext, "__init__", init)
    ids = {}
    f = fake("answer", lambda n: f"Counts by grade are in the evidence [{ids['sql']}].", ids)
    out = go(where, f, request="grade counts")
    assert out["status"] == "done" and rounds_file(out).read_text() == "existing"
    [event] = events(out, "rounds_not_written")
    assert event["error"].startswith("FileExistsError")


# ---------------------------------------------------------------- approval and memo files unchanged

def test_approval_and_memo_files_do_not_depend_on_the_audit_file(where):
    ids = {}
    out = go(where, fake("memo", bad_then_clean(ids), ids), request=REQUEST, mode="goal",
             auto_approve=True, approve=lambda i: True)
    folder = pathlib.Path(out["run_dir"])
    last = load(out)["rounds"][-1]
    draft = (folder / "memo_draft.md").read_text()
    final = (folder / "memo_final.md").read_text()
    # the audit trail holds the approved text, byte for byte
    assert last["draft"] == draft == out["answer"] and last["sha256"] == approval.sha256(draft)
    # memo_final differs from memo_draft only in its first line
    assert draft.splitlines()[1:] == final.splitlines()[1:] and draft.splitlines()[0] == report_writer.DRAFT_BANNER
    assert final.startswith("**Approved** by a person")
    [entry] = log_lines(where)
    assert entry["sha256"] == last["sha256"]
    assert set(entry) == {"time", "kind", "run_id", "approved", "decision", "sha256", "verification_counts"}
    assert out["approval"]["sha256"] == last["sha256"]
    assert "verification_rounds" not in json.dumps(out) and "verification_rounds" not in (folder / "evidence.json").read_text()


def test_audit_file_is_not_in_the_result_or_the_trace_hash_chain(where):
    ids = {}
    out = go(where, memo_fake(ids), request=REQUEST, mode="goal", auto_approve=True, approve=lambda i: True)
    folder = pathlib.Path(out["run_dir"])
    result = json.loads((folder / "result.json").read_text())
    assert "rounds" not in result and "verification_rounds" not in json.dumps(result)
    assert sorted(p.name for p in folder.iterdir()) == [
        "evidence.json", "memo_draft.md", "memo_final.md", "result.json", "trace.jsonl",
        "verification_rounds.json"]
