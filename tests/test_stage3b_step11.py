"""Step 11 stage 3b: verify-revise loop, Could not verify, full-answer check, approval gate,
evidence.json, run_python refusal. Fake model only: no API calls, no cost."""
import json
import pathlib
import sys

import pytest
from test_agents import (Fake, ctx, go, last_tool_results, plan_of, reply, text, use,  # noqa: F401
                         where)

import approval
import report_writer
import rules
import run
import toolbox
import verifier

GRADE_SQL = "SELECT grade, count(*) AS n FROM loans WHERE issue_year = 2016 GROUP BY 1"
REQUEST = "Prepare a risk review of grade counts."


def events(out, name=None):
    trace = pathlib.Path(out["run_dir"]) / "trace.jsonl"
    found = [json.loads(line) for line in trace.read_text().splitlines()]
    return [e for e in found if name is None or e["event"] == name]


def sql_step(ids):
    """An SQL analyst that runs one grade-count query and reports its id."""
    def sql(k, n):
        if n == 0:
            return reply(use("run_sql", query=GRADE_SQL))
        ids["sql"] = json.loads(last_tool_results(k)[0]["content"])["evidence_id"]
        return reply(text(f"Counts by grade [{ids['sql']}].\nSTATUS: done"))
    return sql


def fake(role, writer, ids):
    """One SQL step, then the answer (Ask, role 'answer') or memo (Goal, role 'memo') from writer(n)."""
    return Fake(plan=plan_of(("s1", "sql_analyst", "counts by grade")), sql=sql_step(ids),
                **{role: lambda k, n: reply(text(writer(n)))})


# ---------------------------------------------------------------- verify -> revise loop

def test_revision_loop_stops_after_two_retries_and_lists_what_could_not_be_verified(where):
    ids = {}
    f = fake("answer", lambda n: f"Grade A rose 7.77 points [{ids['sql']}].", ids)
    out = go(where, f, request="grade counts")
    assert len(f.role_calls("answer")) == 3                     # first answer + 2 revisions
    assert len(events(out, "verification_round")) == 3 and len(events(out, "revised")) == 2
    assert rules.REVISION in f.role_calls("answer")[1]["system"]
    assert len(f.role_calls("review")) == 1                     # model review once, at the end
    assert rules.COULD_NOT_VERIFY in out["answer"]
    section = out["answer"].split(rules.COULD_NOT_VERIFY)[1]
    assert "7.77 points" in section and "not recomputable" in section
    assert out["verification"]["could_not_verify"] and not out["verification"]["passed"]


def test_a_revision_that_removes_the_bad_claim_ends_the_loop(where):
    ids = {}
    f = fake("answer", lambda n: (f"Grade A rose 7.77 points [{ids['sql']}]." if n == 0
                                  else f"Counts by grade are in the evidence [{ids['sql']}]."), ids)
    out = go(where, f, request="grade counts")
    assert len(f.role_calls("answer")) == 2 and len(events(out, "revised")) == 1
    assert rules.COULD_NOT_VERIFY not in out["answer"] and "7.77" not in out["answer"]
    assert out["verification"]["passed"]


def test_a_revision_that_adds_a_figure_is_rejected(where):
    ids = {}
    f = fake("answer", lambda n: (f"Grade A rose 7.77 points [{ids['sql']}]." if n == 0
                                  else f"Grade A rose 9.99 points [{ids['sql']}]."), ids)
    out = go(where, f, request="grade counts")
    rejected = events(out, "revision_rejected")
    assert len(rejected) == 2 and rejected[0]["added"] == ["9.99 points"]
    assert "9.99" not in out["answer"] and "7.77 points" in out["answer"]
    assert not events(out, "revised")


def test_reviser_is_the_writer_in_goal_mode(where):
    ids = {}
    f = fake("memo", lambda n: f"# Review\nGrade A rose 7.77 points [{ids['sql']}].", ids)
    out = go(where, f, request=REQUEST, mode="goal", auto_approve=True)
    calls = f.role_calls("memo")
    assert len(calls) == 3 and rules.REVISION in calls[1]["system"] and calls[1]["max_tokens"] == 16000
    assert out["answer"].startswith(report_writer.DRAFT_BANNER)


def test_new_figures_compares_shown_numbers():
    assert verifier.new_figures("Rate 7.2% and 48,955 loans.", "Rate 7.2%.") == []
    assert verifier.new_figures("Rate 7.2%.", "Rate 7.3%.") == ["7.3%"]


# ---------------------------------------------------------------- full answer, not just the body

def test_full_answer_is_verified_with_the_code_appended_notes(where):
    ids = {}
    f = fake("answer", lambda n: f"In 2016 the counts by grade are in the evidence [{ids['sql']}].", ids)
    out = go(where, f, request="2016 grade counts")
    assert rules.MATURITY_CAVEAT in out["answer"]                 # appended by code
    rounds = events(out, "verification_round")
    assert len(rounds) == 1 and rounds[0]["issues"] == []         # note found in the full answer
    body = out["answer"].split("\n\n---\n")[0]
    assert ("note missing", "maturity caveat") in {(i["category"], i["detail"])
                                                    for i in verifier.check_draft(body, {})["issues"]}


def test_code_written_notes_are_not_claims():
    note = "Query [gsql-20261211T000000Z-abcdef] left out 3 group(s) with fewer than 10 loans."
    report = verifier.check_draft("Nothing measured.\n\n---\n" + note, {}, set(), fixed=[note])
    assert report["claims"] == [] and not [i for i in report["issues"] if i["category"].startswith("claim")]


def test_model_review_sees_only_policy_statements(where):
    ids = {}
    f = fake("answer", lambda n: f"Counts by grade are in the evidence [{ids['sql']}].", ids)
    go(where, f, request="grade counts")
    sent = f.role_calls("review")[0]["messages"][0]["content"]
    assert "Policy statements:\n(none in this draft)" in sent and "Counts by grade" not in sent


# ---------------------------------------------------------------- approval gate

def memo_fake(ids):
    return fake("memo", lambda n: f"# Review\nCounts by grade are in the evidence [{ids['sql']}].", ids)


def log_lines(where):
    path = approval.log_for(where["runs_dir"] / "x")
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def test_yes_writes_memo_final_and_logs_the_decision(where):
    out = go(where, memo_fake({}), request=REQUEST, mode="goal", auto_approve=True, approve=lambda info: True)
    folder = pathlib.Path(out["run_dir"])
    final = (folder / "memo_final.md").read_text()
    assert final.startswith("**Approved** by a person") and report_writer.DRAFT_BANNER not in final
    assert (folder / "memo_draft.md").exists() and out["approval"]["decision"] == "approved"
    [entry] = log_lines(where)
    assert entry["kind"] == "report" and entry["approved"] and entry["run_id"] == folder.name
    assert entry["sha256"] == approval.sha256(out["answer"]) and "issues" in entry["verification_counts"]


@pytest.mark.parametrize("said, decision", [(False, "declined"), (None, "pending")])
def test_no_or_no_answer_writes_no_final_memo_and_is_logged(where, said, decision):
    out = go(where, memo_fake({}), request=REQUEST, mode="goal", auto_approve=True, approve=lambda info: said)
    assert out["approval"]["decision"] == decision
    assert not (pathlib.Path(out["run_dir"]) / "memo_final.md").exists()
    [entry] = log_lines(where)
    assert not entry["approved"] and entry["decision"] == ("no" if said is False else "none")


def test_yes_flag_skips_the_plan_pause_but_never_the_memo_pause(where):
    asked = []
    out = go(where, memo_fake({}), request=REQUEST, mode="goal", auto_approve=True,
             confirm=lambda: pytest.fail("plan pause must be skipped"), approve=lambda info: asked.append(info))
    assert len(asked) == 1 and asked[0]["kind"] == "report" and "sha256" in asked[0]
    assert out["approval"]["decision"] == "pending"
    out = go(where, memo_fake({}), request=REQUEST, mode="goal", auto_approve=True)   # nobody to ask
    assert out["approval"]["decision"] == "pending"
    assert not (pathlib.Path(out["run_dir"]) / "memo_final.md").exists()


def test_command_line_yes_still_passes_an_approver(monkeypatch):
    seen = {}

    def fake_run(*a, **k):
        seen.update(k)
        return {"status": "done", "usage": {}, "run_dir": "x"}
    monkeypatch.setattr(run, "run_request", fake_run)
    monkeypatch.setattr(sys, "argv", ["run.py", "goal", "objective", "--yes"])
    run.main()
    assert seen["auto_approve"] is True and callable(seen["approve"])


def test_ask_mode_has_no_memo_pause(where):
    out = go(where, fake("answer", lambda n: "No figures.", {}), request="q",
             approve=lambda info: pytest.fail("Ask mode must not ask for approval"))
    assert out.get("approval") is None


@pytest.mark.parametrize("decision", [None, False, "yes", 1])
def test_model_swap_without_a_yes_raises_and_is_logged(tmp_path, decision):
    log = tmp_path / "approvals.jsonl"
    with pytest.raises(approval.NotApproved):
        approval.require("model_swap", "risk_model_v2 -> risk_model_v3", decision, log=log)
    [entry] = [json.loads(line) for line in log.read_text().splitlines()]
    assert entry["kind"] == "model_swap" and entry["approved"] is False


def test_model_swap_with_a_yes_is_logged_and_returned(tmp_path):
    entry = approval.require("model_swap", "risk_model_v2 -> risk_model_v3", True, log=tmp_path / "a.jsonl")
    assert entry["approved"] and entry["sha256"] == approval.sha256("risk_model_v2 -> risk_model_v3")


def test_unknown_approval_kind_is_refused(tmp_path):
    with pytest.raises(ValueError):
        approval.require("deploy", "x", True, log=tmp_path / "a.jsonl")


# ---------------------------------------------------------------- evidence.json from run.py

def test_run_writes_evidence_json(where):
    ids = {}
    out = go(where, fake("answer", lambda n: f"Counts [{ids['sql']}].", ids), request="grade counts")
    items = json.loads((pathlib.Path(out["run_dir"]) / "evidence.json").read_text())["items"]
    item = items[ids["sql"]]
    assert item["tool"] == "gsql" and item["result"]["rows"] and item["result"]["dropped_small_groups"] == 0
    assert set(item["result"]) <= {"columns", "rows", "row_count", "truncated", "dropped_small_groups",
                                   "note", "original_sql", "executed_sql"}


# ---------------------------------------------------------------- run_python refusal

TYPED = "rate = 0.2329\nprint(round(100 * rate, 2))"


def test_typed_figure_with_empty_data_from_is_refused(ctx):
    c = ctx(Fake())
    session = toolbox.new_session()
    content, is_error = toolbox.execute(c, "python_analyst", session, "run_python", {"code": TYPED, "data_from": []})
    assert is_error and content.startswith("Not run") and "0.2329" in content
    assert not [i for i in c.evidence if i.startswith("gpython-")]


def test_same_code_with_data_from_runs(ctx):
    c = ctx(Fake())
    session = toolbox.new_session()
    content, is_error = toolbox.execute(c, "sql_analyst", session, "run_sql", {"query": GRADE_SQL})
    sql_id = json.loads(content)["evidence_id"]
    content, is_error = toolbox.execute(c, "python_analyst", session, "run_python",
                                        {"code": TYPED, "data_from": [sql_id]})
    assert not is_error and "23.29" in json.loads(content)["stdout"]


def test_standard_constants_and_chart_settings_without_data_are_not_refused(ctx):
    c = ctx(Fake())
    code = "alpha = 0.05\nz = 1.96\nprint(alpha, z)"
    content, is_error = toolbox.execute(c, "python_analyst", toolbox.new_session(), "run_python",
                                        {"code": code, "data_from": []})
    assert not is_error, content
