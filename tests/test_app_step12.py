"""Step 12: the Streamlit app. Offline only: fake model, no API calls, no cost, no server.

Stage 1: app/views.py (plain functions over run files).
"""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = ROOT / "app"
sys.path.insert(0, str(APP))

import views  # noqa: E402

LIVE_GOAL = ROOT / "reports" / "agent_runs" / "run-20261212T034626Z-89e6d6"   # read only
LIVE_ASK = ROOT / "reports" / "agent_runs" / "run-20261212T034533Z-af794a"    # read only


# ---------------------------------------------------------------- stage 1: views

def test_read_jsonl_skips_a_half_written_last_line(tmp_path):
    p = tmp_path / "t.jsonl"
    p.write_text('{"event": "start"}\n{"event": "plan", "pl')
    assert views.read_jsonl(p) == [{"event": "start"}]
    assert views.read_jsonl(tmp_path / "missing.jsonl") == []
    assert views.read_json(tmp_path / "missing.json") is None


def test_live_goal_run_rows_and_costs():
    run = views.load_run(LIVE_GOAL)
    events = run["events"]
    tools = views.tool_rows(events)
    assert len(tools) == 13 and all(r["evidence_id"] for r in tools)
    assert {r["tool"] for r in tools} == {"run_sql", "retrieve_policy", "run_python"}
    steps = views.steps_of(events)
    assert [s["step"] for s in steps] == ["s1", "s2", "s3", "s4", "s5", "s6"]
    assert all(s["status"] == "done" and s["evidence_ids"] for s in steps)
    assert len(views.model_rows(events)) == 19
    assert views.run_cost(events) == pytest.approx(0.5924, abs=1e-4)
    assert views.run_status(events) == "done"
    assert views.plan_of(events)["decision"] == "answer"


def test_live_verification_summary():
    summary = views.verification_summary(views.read_json(LIVE_GOAL / "result.json"))
    assert summary["passed"] and summary["counts"] == {"verified": 108} and summary["verified"] == 108
    assert summary["issues"] == [] and summary["could_not_verify"] == [] and summary["model_review"] == []
    assert len(summary["claims"]) == 108
    assert views.verification_summary({"status": "stopped"}) is None


def test_missing_rounds_file_falls_back_to_the_trace():
    # the live runs predate the audit trail: no verification_rounds.json
    rounds = views.rounds_of(LIVE_GOAL, views.read_jsonl(LIVE_GOAL / "trace.jsonl"))
    assert rounds["source"] == "trace" and len(rounds["rounds"]) == 2
    assert len(rounds["rounds"][0]["issues"]) == 14 and rounds["rounds"][1]["issues"] == []
    assert rounds["rounds"][0]["draft"] is None and rounds["error"] is None
    none = views.rounds_of(None, [{"event": "start"}])
    assert none == {"source": "none", "rounds": [], "error": None}


def test_rounds_file_is_used_when_present(tmp_path):
    body = {"rounds": [
        {"round": 1, "draft": "A 7.77 points.", "sha256": views.sha256("A 7.77 points."),
         "claim_counts": {"not recomputable": 1},
         "issues": [{"line": 1, "claim": "7.77 points", "status": "not recomputable", "nearest": None,
                     "reason": "line 1: 7.77 points - not recomputable"}],
         "revision": None, "model_review": None},
        {"round": 2, "draft": "A rose.", "sha256": views.sha256("A rose."), "claim_counts": {},
         "issues": [], "revision": {"outcome": "applied", "removed": ["7.77 points"], "added": []},
         "model_review": []}]}
    (tmp_path / "verification_rounds.json").write_text(json.dumps(body))
    rounds = views.rounds_of(tmp_path, [{"event": "verification_round"}])
    assert rounds["source"] == "file" and [r["round"] for r in rounds["rounds"]] == [1, 2]
    assert rounds["rounds"][0]["issues"] == ["line 1: 7.77 points - not recomputable"]
    assert rounds["rounds"][1]["revision"]["removed"] == ["7.77 points"]
    diff = views.round_changes(rounds["rounds"][0]["draft"], rounds["rounds"][1]["draft"])
    assert "-A 7.77 points." in diff and "+A rose." in diff
    assert views.round_changes("same", "same") == "" and views.round_changes(None, "x") == ""


def test_rounds_not_written_error_is_shown():
    events = [{"event": "verification_round", "claim_counts": {"verified": 1}, "issues": []},
              {"event": "rounds_not_written", "error": "OSError: disk full"}]
    assert views.rounds_of(None, events)["error"] == "OSError: disk full"


def test_hash_guard_fails_closed():
    text = "**DRAFT - not approved.**\n\nBody."
    assert views.hash_guard(text, views.sha256(text))
    assert not views.hash_guard(text + " ", views.sha256(text))
    assert not views.hash_guard(None, views.sha256(text))
    assert not views.hash_guard(text, None) and not views.hash_guard(text, "")


def test_cost_summary_uses_the_caps_given_and_the_reserve_is_display_only():
    c = views.cost_summary(0.6, 3.3186, 3.0, 15.0, 2.0)
    assert c["left"] == pytest.approx(11.6814) and c["left_after_reserve"] == pytest.approx(9.6814)
    assert c["run_share"] == pytest.approx(0.2) and c["ledger_share"] == pytest.approx(3.3186 / 15)
    assert views.cost_summary(5, 20, 3.0, 15.0, 2.0)["run_share"] == 1.0


def test_ledger_total_matches_the_live_ledger_sum():
    path = ROOT / "reports" / "agent_runs" / "spend_ledger.jsonl"
    expected = round(sum(json.loads(line)["cost_usd"] for line in path.read_text().splitlines() if line), 4)
    assert views.ledger_total(path) == expected
    assert views.ledger_total(path.parent / "no_such_ledger.jsonl") == 0


def test_evidence_rows_and_citations():
    rows = views.evidence_rows(views.read_json(LIVE_ASK / "evidence.json"))
    assert len(rows) == 5 and all(r["ok"] for r in rows)
    sql = next(r for r in rows if r["tool"] == "gsql")
    assert sql["content"].startswith("7 rows")
    answer = (LIVE_ASK / "answer.md").read_text()
    cited = views.citations(answer)
    assert cited and all(views.ID_PATTERN.fullmatch(i) for i in cited) and len(cited) == len(set(cited))


def test_redact_replaces_key_shaped_text_everywhere():
    secret = "sk-ant-api03-TESTSECRET-do-not-log-7f3a9c"
    value = {"reason": f"AuthError: bad key {secret}", "rows": [secret, ("x", secret)], secret: 1}
    out = json.dumps(views.redact(value))
    assert secret not in out and views.REDACTED in out
    events = [{"event": "tool_call", "inputs": {"code": secret}, "evidence_id": "", "ok": False,
               "error": secret}]
    assert secret not in json.dumps(views.tool_rows(events))


# ---------------------------------------------------------------- stage 2: runner (fake model)

import threading  # noqa: E402
import time  # noqa: E402

import runner  # noqa: E402  (imports run first, which imports the gate)
from test_agents import SECRET, Fake, plan_of, reply, text  # noqa: E402
from test_stage3b_step11 import sql_step  # noqa: E402

GOAL_REQUEST = "Prepare a risk review of 2016 originations."


def until(predicate, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.02)
    raise AssertionError("condition not reached in time")


def trace_of(run_dir):
    return views.read_jsonl(pathlib.Path(run_dir) / "trace.jsonl")


def approvals(tmp_path):
    return views.read_jsonl(tmp_path / "approvals" / "approval_log.jsonl")


def ask_fake(ids, answer=None):
    return Fake(plan=plan_of(("s1", "sql_analyst", "counts by grade")), sql=sql_step(ids),
                answer=answer or (lambda k, n: reply(text(f"Counts by grade are in the evidence [{ids['sql']}]."))))


def goal_fake(ids):
    return Fake(plan=plan_of(("s1", "sql_analyst", "counts by grade 2016")), sql=sql_step(ids),
                memo=lambda k, n: reply(text("# Risk review of 2016\nSee findings.")))


@pytest.fixture
def app_env(tmp_path, monkeypatch):
    """A fresh runner writing to tmp_path, with a fake client set by the test."""
    holder = {}
    monkeypatch.setattr(runner, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(runner, "LEDGER", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(runner, "CLIENT_FACTORY", lambda: holder["client"])
    monkeypatch.setattr(runner, "APPROVAL_TIMEOUT_S", 60)
    r = runner.Runner()
    yield r, holder, tmp_path
    r.cancel()
    r.wait(60)


def test_ask_end_to_end_through_the_runner(app_env):
    r, holder, tmp = app_env
    ids = {}
    holder["client"] = ask_fake(ids)
    current = r.start("grade counts", "ask")
    r.wait(120)
    assert current.status == "done" and current.finished and not r.busy()
    run_dir = r.run_dir()
    assert run_dir.parent == tmp / "runs" and (run_dir / "answer.md").exists()
    assert views.read_json(run_dir / "result.json")["status"] == "done"
    rows = views.tool_rows(trace_of(run_dir))
    assert [row["evidence_id"] for row in rows] == [ids["sql"]]
    assert approvals(tmp) == []                                  # no gate in Ask mode


def goal_to_memo_pause(r, holder, ids):
    holder["client"] = fake = goal_fake(ids)
    current = r.start(GOAL_REQUEST, "goal")
    until(lambda: current.phase == "plan_pause")
    return current, fake


def test_plan_pause_runs_nothing_before_a_yes(app_env):
    r, holder, tmp = app_env
    ids = {}
    current, fake = goal_to_memo_pause(r, holder, ids)
    names = [e["event"] for e in trace_of(r.run_dir())]
    assert "step_start" not in names and "tool_call" not in names and fake.role_calls("sql") == []
    assert current.plan_text.startswith("Plan:") and "s1 sql_analyst" in current.plan_text
    assert not r.answer("memo", True)                            # wrong pause
    assert r.answer("plan", False) and not r.answer("plan", True)  # one answer per pause
    r.wait(60)
    assert current.status == "cancelled" and fake.role_calls("sql") == []
    assert approvals(tmp) == []


@pytest.mark.parametrize("decision", ["yes", "no", "none", "cancel"])
def test_goal_memo_decisions(app_env, monkeypatch, decision):
    r, holder, tmp = app_env
    ids = {}
    current, fake = goal_to_memo_pause(r, holder, ids)
    if decision == "none":
        monkeypatch.setattr(runner, "APPROVAL_TIMEOUT_S", 0.3)    # read when the memo pause starts
    assert r.answer("plan", True)
    if decision != "none":
        until(lambda: current.phase == "memo_pause")
        assert current.hash_ok()
        run_dir = r.run_dir()
        assert not (run_dir / "memo_final.md").exists() and approvals(tmp) == []
        if decision == "yes":
            assert r.answer("memo", True) and not r.answer("memo", False)
        elif decision == "no":
            assert r.answer("memo", False) and not r.answer("memo", True)
        else:
            assert r.cancel()
    r.wait(120)
    run_dir = r.run_dir()
    draft = (run_dir / "memo_draft.md").read_text()
    assert current.draft == draft
    log = approvals(tmp)
    assert len(log) == 1 and log[0]["run_id"] == run_dir.name
    assert log[0]["sha256"] == views.sha256(draft) == current.pause["sha256"]
    expected = {"yes": "yes", "no": "no", "none": "none", "cancel": "none"}[decision]
    assert log[0]["decision"] == expected and log[0]["approved"] is (decision == "yes")
    assert (run_dir / "memo_final.md").exists() is (decision == "yes")
    assert current.status == "done"
    assert current.timed_out == (["memo"] if decision == "none" else [])
    approval_state = views.read_json(run_dir / "result.json")["approval"]
    assert approval_state["decision"] == {"yes": "approved", "no": "declined"}.get(decision, "pending")


def test_plan_pause_timeout_declines_the_plan(app_env, monkeypatch):
    r, holder, tmp = app_env
    monkeypatch.setattr(runner, "APPROVAL_TIMEOUT_S", 0.3)
    holder["client"] = fake = goal_fake({})
    current = r.start(GOAL_REQUEST, "goal")
    r.wait(60)
    assert current.status == "cancelled" and current.timed_out == ["plan"]
    assert fake.role_calls("sql") == [] and approvals(tmp) == []


def test_approve_is_refused_when_the_draft_hash_does_not_match(app_env):
    r, holder, tmp = app_env
    current, _ = goal_to_memo_pause(r, holder, {})
    r.answer("plan", True)
    until(lambda: current.phase == "memo_pause")
    current.draft = current.draft + " "                          # the shown text is not the hashed draft
    assert not current.hash_ok() and not r.answer("memo", True)
    assert r.answer("memo", False)                               # declining is still allowed
    r.wait(120)
    assert not (r.run_dir() / "memo_final.md").exists()
    assert [e["decision"] for e in approvals(tmp)] == ["no"]


def blocking_sql(entered, release):
    def sql(k, n):
        entered.set()
        release.wait(60)
        return reply(text("nothing\nSTATUS: done"))
    return sql


def test_cancel_mid_run_stops_before_the_next_model_call(app_env):
    r, holder, tmp = app_env
    entered, release = threading.Event(), threading.Event()
    holder["client"] = fake = Fake(plan=plan_of(("s1", "sql_analyst", "counts")),
                                   sql=blocking_sql(entered, release),
                                   answer=lambda k, n: reply(text("never")))
    current = r.start("grade counts", "ask")
    until(entered.is_set)
    assert r.cancel()
    release.set()
    r.wait(60)
    assert current.status == "stopped" and fake.role_calls("answer") == []
    result = views.read_json(r.run_dir() / "result.json")
    assert result["status"] == "stopped" and result["reason"] == runner.CANCELLED


def test_one_run_at_a_time(app_env):
    r, holder, tmp = app_env
    entered, release = threading.Event(), threading.Event()
    holder["client"] = Fake(plan=plan_of(("s1", "sql_analyst", "counts")),
                            sql=blocking_sql(entered, release),
                            answer=lambda k, n: reply(text("Done.")))
    r.start("first", "ask")
    until(entered.is_set)
    assert r.busy()
    with pytest.raises(runner.Busy):
        r.start("second", "ask")
    release.set()
    r.wait(60)
    assert not r.busy() and r.current.request == "first"
    assert len(list((tmp / "runs").glob("run-*"))) == 1
    with pytest.raises(ValueError):
        r.start("x", "monitor")
    assert not r.busy()


def test_a_client_error_is_redacted_on_the_run_object(app_env):
    r, holder, tmp = app_env

    def boom():
        raise RuntimeError(f"no client: {SECRET}")
    runner.CLIENT_FACTORY = boom
    current = r.start("q", "ask")
    r.wait(60)
    assert current.status == "error" and SECRET not in current.error and not r.busy()


# ---------------------------------------------------------------- stage 3: the screen (AppTest, fake model)

import os  # noqa: E402
import re  # noqa: E402

from streamlit.testing.v1 import AppTest  # noqa: E402

MAIN = str(APP / "main.py")


@pytest.fixture
def screen(app_env, monkeypatch):
    """AppTest on app/main.py with a fresh cached Runner, tmp folders, a fake client, no env key."""
    _, holder, tmp = app_env
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    env_file = tmp / "dot_env_placeholder"              # existence check only; never read
    env_file.write_text("")
    monkeypatch.setattr(runner, "ENV_FILE", env_file)
    runner.get_runner.clear()
    at = AppTest.from_file(MAIN, default_timeout=30)
    yield at, holder, tmp
    r = runner.get_runner()
    r.cancel()
    r.wait(60)
    runner.get_runner.clear()


def walk(node, out):
    proto = getattr(node, "proto", None)
    if proto is not None:
        out.append(str(proto))
    for attr in ("value", "label", "body"):
        try:
            out.append(str(getattr(node, attr)))
        except Exception:  # noqa: BLE001
            pass
    children = getattr(node, "children", None)
    if isinstance(children, dict):
        for child in children.values():
            walk(child, out)
    return out


def rendered(node):
    return "\n".join(walk(getattr(node, "_tree", node), []))


def walk_elements(node):
    children = getattr(node, "children", None)
    if isinstance(children, dict):
        for child in children.values():
            yield from walk_elements(child)
    else:
        yield node


def button(at, key):
    return next(b for b in at.button if b.key == key)


def run_from_screen(at, mode, request):
    at.run()
    at.text_area(key=f"{mode}_text").input(request)
    button(at, f"{mode}_run").click()
    at.run()
    return runner.get_runner()


def test_three_tabs_and_the_monitor_panel_shows_no_numbers(screen):
    at, _, _ = screen
    at.run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Ask", "Goal", "Monitor"]
    texts = [str(getattr(el, "value", "")) for el in walk_elements(at.tabs[2])]
    assert any("Not built" in t for t in texts) and not any(re.search(r"\d", t) for t in texts)
    assert not any(b.key and "monitor" in b.key for b in at.button)


def test_run_is_enabled_by_the_key_file_alone_and_disabled_with_neither(screen, monkeypatch):
    at, _, tmp = screen
    at.run()
    assert "key found: yes" in [c.value for c in at.sidebar.caption]
    assert not button(at, "ask_run").disabled and not button(at, "goal_run").disabled
    monkeypatch.setattr(runner, "ENV_FILE", tmp / "no_such_file")
    at.run()
    assert "key found: no" in [c.value for c in at.sidebar.caption]
    assert button(at, "ask_run").disabled and button(at, "goal_run").disabled


def test_ask_from_the_screen_shows_answer_citations_and_trace(screen):
    at, holder, tmp = screen
    ids = {}
    holder["client"] = ask_fake(ids)
    r = run_from_screen(at, "ask", "grade counts")
    r.wait(120)
    at.run()
    assert not at.exception and r.current.status == "done"
    page = rendered(at)
    assert "Finished" in page and ids["sql"] in page and "Trace: every tool call and evidence id" in page
    assert "Verification" in page
    assert not button(at, "ask_run").disabled                       # free again


def test_goal_from_the_screen_plan_then_approve_once(screen):
    at, holder, tmp = screen
    holder["client"] = fake = goal_fake({})
    r = run_from_screen(at, "goal", GOAL_REQUEST)
    until(lambda: r.current.phase == "plan_pause")
    at.run()
    assert button(at, "goal_run").disabled                          # one run at a time
    assert fake.role_calls("sql") == []
    button(at, "plan_yes").click()
    at.run()
    until(lambda: r.current.phase == "memo_pause")
    at.run()
    approve = button(at, "memo_yes")
    assert not approve.disabled and "match: yes" in rendered(at)
    approve.click()
    at.run()
    assert button(at, "memo_yes").disabled if any(b.key == "memo_yes" for b in at.button) else True
    r.wait(120)
    at.run()
    run_dir = r.run_dir()
    assert (run_dir / "memo_final.md").exists()
    log = approvals(tmp)
    assert [e["decision"] for e in log] == ["yes"]
    assert log[0]["sha256"] == views.sha256((run_dir / "memo_draft.md").read_text())
    assert "Approved by a person" in rendered(at)


def test_approve_is_disabled_on_the_screen_when_the_hash_does_not_match(screen):
    at, holder, tmp = screen
    holder["client"] = goal_fake({})
    r = run_from_screen(at, "goal", GOAL_REQUEST)
    until(lambda: r.current.phase == "plan_pause")
    r.answer("plan", True)
    until(lambda: r.current.phase == "memo_pause")
    r.current.draft = r.current.draft + "\nAn added line."
    at.run()
    assert button(at, "memo_yes").disabled and not button(at, "memo_no").disabled
    assert "match: NO" in rendered(at)
    button(at, "memo_no").click()
    at.run()
    r.wait(120)
    assert not (r.run_dir() / "memo_final.md").exists()
    assert [e["decision"] for e in approvals(tmp)] == ["no"]


# ---- the key canary

def canary_places(tmp):
    files = [p for p in (tmp / "runs").rglob("*") if p.is_file()]
    return files, [tmp / "ledger.jsonl", tmp / "approvals" / "approval_log.jsonl"]


def assert_no_canary_on_screen(at):
    page = rendered(at)
    assert page and SECRET not in page
    state = json.dumps({k: str(v) for k, v in at.session_state.to_dict().items()})
    assert SECRET not in state


def test_key_canary_never_reaches_the_screen_ledger_or_approval_log(screen, monkeypatch):
    at, holder, tmp = screen
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    holder["client"] = goal_fake({})
    r = run_from_screen(at, "goal", GOAL_REQUEST)
    until(lambda: r.current.phase == "plan_pause")
    at.run()
    assert_no_canary_on_screen(at)
    button(at, "plan_yes").click()
    at.run()
    until(lambda: r.current.phase == "memo_pause")
    at.run()
    assert_no_canary_on_screen(at)
    button(at, "memo_yes").click()
    at.run()
    r.wait(120)
    at.run()
    assert_no_canary_on_screen(at)
    files, logs = canary_places(tmp)
    for path in files + logs:
        if path.exists():
            assert SECRET not in path.read_text(errors="ignore"), path
    assert (r.run_dir() / "memo_final.md").exists()


class ErrorClient:
    """A client whose error message carries the key, as a careless SDK error might."""

    def __init__(self):
        self.messages = self

    def create(self, **kwargs):
        raise RuntimeError(f"authentication failed for key {SECRET}")


def test_key_in_a_client_error_is_redacted_on_screen(screen, monkeypatch):
    at, holder, tmp = screen
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    holder["client"] = ErrorClient()
    r = run_from_screen(at, "ask", "grade counts")
    r.wait(60)
    at.run()
    assert r.current.status == "failed"
    assert_no_canary_on_screen(at)
    assert views.REDACTED in rendered(at)                           # the reason was shown, redacted
    _, logs = canary_places(tmp)
    for path in logs:
        if path.exists():
            assert SECRET not in path.read_text(errors="ignore"), path


def test_key_in_a_client_error_never_reaches_the_run_folder(app_env, monkeypatch):
    r, holder, tmp = app_env
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    holder["client"] = ErrorClient()
    r.start("grade counts", "ask")
    r.wait(60)
    files, _ = canary_places(tmp)
    assert files
    for path in files:
        assert SECRET not in path.read_text(errors="ignore"), path


# ---- static scan of the app code

APP_FILES = sorted(APP.glob("*.py"))


def code_of(path):
    return path.read_text()


def test_static_scan_of_the_app():
    assert {p.name for p in APP_FILES} == {"main.py", "runner.py", "views.py"}
    for path in APP_FILES:
        src = code_of(path)
        assert not re.search(r"\.env\b", src), path
        assert "dotenv" not in src, path
        assert 'type="password"' not in src and "type='password'" not in src, path
        assert not re.search(r"^\s*(import|from)\s+(toolbox|gate|guardrails|tools|anthropic|src\.tools|src\.guardrails)\b",
                             src, re.M), path
        assert not re.search(r"^\s*(import|from)\s+approval\b", src, re.M), path   # cannot call it
        assert "src/tools" not in src and "src\" / \"tools" not in src, path
        assert not re.search(r"open\([^)]*['\"][wax]b?\+?['\"]", src), path
        for call in ("write_text", "write_bytes", "json.dump(", "mkdir", "unlink", "shutil", "rmtree",
                     "os.remove", "rename(", "ctx.write"):
            assert call not in src, (path, call)
    reads = [(p.name, line) for p in APP_FILES for line in code_of(p).splitlines() if "ANTHROPIC" in line]
    assert len(reads) == 1 and reads[0][0] == "main.py"
    assert "bool(os.environ.get(\"ANTHROPIC_API_KEY\"))" in reads[0][1]


# ---- llm.py redaction of the exact environment value (Step 12 change to llm.call's error branch)

def test_exact_environment_key_value_is_redacted_from_model_errors(app_env, monkeypatch):
    r, holder, tmp = app_env
    plain = "plain-env-value-not-key-shaped-91d2e7"           # does not match the sk-ant- pattern
    monkeypatch.setenv("ANTHROPIC_API_KEY", plain)

    class EnvErrorClient:
        def __init__(self):
            self.messages = self

        def create(self, **kwargs):
            raise RuntimeError(f"rejected credential {plain} for this request")
    holder["client"] = EnvErrorClient()
    current = r.start("grade counts", "ask")
    r.wait(60)
    assert current.status == "failed"
    result = views.read_json(r.run_dir() / "result.json")
    assert result["reason"] == "RuntimeError: rejected credential [key redacted] for this request"
    errors = [e["error"] for e in trace_of(r.run_dir()) if e["event"] == "llm_error"]
    assert errors == [result["reason"]]
    files = [p for p in (tmp / "runs").rglob("*") if p.is_file()]
    assert files and all(plain not in p.read_text(errors="ignore") for p in files)


# ---- the steps table text (display bug: ids and dependencies were joined twice)

def multi_sql(ids):
    """An SQL analyst that runs one query per step and reports that step's own evidence id."""
    from test_agents import last_tool_results, use
    from test_stage3b_step11 import GRADE_SQL

    def sql(k, n):
        results = last_tool_results(k)
        if not results:
            return reply(use("run_sql", query=GRADE_SQL))
        i = json.loads(results[0]["content"])["evidence_id"]
        ids.setdefault("all", []).append(i)
        return reply(text(f"Counts by grade [{i}].\nSTATUS: done"))
    return sql


def three_step_plan():
    return plan_of(("s1", "sql_analyst", "counts one"), ("s2", "sql_analyst", "counts two"),
                   ("s3", "sql_analyst", "counts three", "s1", "s2"))


def steps_table(at):
    frames = [d.value for d in at.dataframe]
    return next(f for f in frames if "depends_on" in f.columns and "evidence_ids" in f.columns)


def check_steps_table(table, ids):
    rows = {row["step"]: row for _, row in table.iterrows()}
    assert sorted(rows) == ["s1", "s2", "s3"]
    assert rows["s1"]["depends_on"] == "-" and rows["s2"]["depends_on"] == "-"
    assert rows["s3"]["depends_on"] == "s1, s2"
    found = [rows[s]["evidence_ids"] for s in ("s1", "s2", "s3")]
    assert sorted(found) == sorted(ids["all"])                    # each cell is exactly one whole id
    assert all(views.ID_PATTERN.fullmatch(c) for c in found)
    assert all(row["status"] == "done" for row in rows.values())


def test_steps_table_text_on_an_ask_run_and_a_goal_run(screen):
    at, holder, tmp = screen
    ids = {}
    holder["client"] = Fake(plan=three_step_plan(), sql=multi_sql(ids),
                            answer=lambda k, n: reply(text("Counts by grade are in the evidence.")))
    r = run_from_screen(at, "ask", "grade counts")
    r.wait(120)
    at.run()
    assert r.current.status == "done" and not at.exception
    check_steps_table(steps_table(at), ids)

    runner.get_runner.clear()                                     # a fresh runner for the Goal run
    at2 = AppTest.from_file(MAIN, default_timeout=30)
    ids2 = {}
    holder["client"] = Fake(plan=three_step_plan(), sql=multi_sql(ids2),
                            memo=lambda k, n: reply(text("# Risk review of 2016\nSee findings.")))
    r2 = run_from_screen(at2, "goal", GOAL_REQUEST)
    until(lambda: r2.current.phase == "plan_pause")
    at2.run()
    assert not at2.exception
    plan_table = steps_table(at2)                                 # before any step ran
    assert plan_table.loc[plan_table["step"] == "s3", "depends_on"].iloc[0] == "s1, s2"
    assert set(plan_table["evidence_ids"]) == {""} and set(plan_table["status"]) == {"waiting"}
    button(at2, "plan_yes").click()
    at2.run()
    until(lambda: r2.current.phase == "memo_pause")
    r2.answer("memo", False)
    r2.wait(120)
    at2.run()
    check_steps_table(steps_table(at2), ids2)
    r2.cancel()
