"""The report writer's output cap, its length rule, and what survives if its call fails.

Fake model only: no API calls, no cost.
"""
import json
import pathlib
from types import SimpleNamespace

import pytest
from test_agents import Fake, ctx, go, plan_of, reply, text, where  # noqa: F401  (fixtures)

import config
import llm
import report_writer

OTHER_AGENTS = [a for a in config.AGENTS if a != "report_writer"]
LENGTH_RULE = ("Write a memo of at most about 1,200 words. Do not copy whole tables from the findings: "
               "keep a table only where it drives a conclusion, and show only the rows that matter. "
               "Every number still needs its evidence id.")


def two_step_goal(**handlers):
    """A Goal run with two specialist steps whose findings are easy to recognise."""
    return Fake(plan=plan_of(("s1", "sql_analyst", "first task"), ("s2", "python_analyst", "second task")),
                sql=lambda k, n: reply(text("FINDING FROM THE FIRST STEP\nSTATUS: done")),
                python=lambda k, n: reply(text("FINDING FROM THE SECOND STEP\nSTATUS: done")),
                **handlers)


def goal(where, client):
    return go(where, client, request="Review the book", mode="goal", auto_approve=True)


def events(out):
    trace = pathlib.Path(out["run_dir"]) / "trace.jsonl"
    return [json.loads(line) for line in trace.read_text().splitlines()]


def test_values():
    assert (config.WRITER_MAX_TOKENS, config.MAX_TOKENS) == (16000, 8000)
    assert (config.RUN_CAP_USD, config.TOTAL_CAP_USD) == (3.00, 15.00)


def test_writer_call_sends_16000_and_every_call_in_the_run_8000(where):
    fake = two_step_goal(memo=lambda k, n: reply(text("Memo.")))
    assert goal(where, fake)["status"] == "done"
    sent = [(role, kwargs["max_tokens"]) for role, kwargs in fake.calls]
    assert {role for role, _ in sent} >= {"plan", "sql", "python", "memo", "review"}
    for role, max_tokens in sent:
        assert max_tokens == (16000 if role == "memo" else 8000), role


@pytest.mark.parametrize("agent", config.AGENTS)
def test_pre_call_check_uses_the_number_sent(agent, ctx, monkeypatch):
    fake = Fake(memo=lambda k, n: reply(text("x")))
    c = ctx(fake)
    checked = []
    monkeypatch.setattr(c, "check_before_call", lambda model, estimate, max_tokens: checked.append(max_tokens))
    llm.call(c, agent, "You are the Report Writer", [{"role": "user", "content": "x"}])
    expected = 16000 if agent in ("report_writer", "single_agent") else 8000
    assert checked == [expected]
    assert fake.calls[0][1]["max_tokens"] == expected


def test_run_cap_counts_the_writers_larger_worst_case(ctx):
    """Opus output is $20 per million: 16,000 tokens could cost $0.32, 8,000 only $0.16."""
    fake = Fake(memo=lambda k, n: reply(text("x")))
    c = ctx(fake)
    c.models = config.PROFILES["acceptance"]
    c.cost = config.RUN_CAP_USD - 0.25
    messages = [{"role": "user", "content": "x"}]
    llm.call(c, "verifier", "You are the Report Writer", messages)          # fits at 8,000
    c.cost = config.RUN_CAP_USD - 0.25
    with pytest.raises(llm.StopRun, match="Run spending cap"):
        llm.call(c, "report_writer", "You are the Report Writer", messages)  # does not fit at 16,000
    assert len(fake.calls) == 1


def cut_off(kwargs, n):
    return reply(text("half a memo"), stop="max_tokens",
                 usage=SimpleNamespace(input_tokens=100, output_tokens=16000,
                                       cache_creation_input_tokens=0, cache_read_input_tokens=0))


def test_writer_cut_off_keeps_the_findings_and_the_run_fails(where):
    fake = two_step_goal(memo=cut_off)
    out = goal(where, fake)
    assert out["status"] == "failed" and "max_tokens" in out["reason"]
    folder = pathlib.Path(out["run_dir"])
    saved = (folder / "findings_failed.md").read_text()
    for wanted in ("Step s1", "first task", "FINDING FROM THE FIRST STEP",
                   "Step s2", "second task", "FINDING FROM THE SECOND STEP"):
        assert wanted in saved
    failed = [e for e in events(out) if e["event"] == "assemble_failed"]
    assert len(failed) == 1 and failed[0]["agent"] == "report_writer"
    assert len(fake.role_calls("memo")) == 1          # no retry, no continuation
    assert fake.role_calls("review") == []
    assert not (folder / "memo_draft.md").exists()


def test_writer_api_error_also_keeps_the_findings(where):
    def boom(kwargs, n):
        raise RuntimeError("connection lost")
    out = goal(where, two_step_goal(memo=boom))
    assert out["status"] == "failed"
    assert "FINDING FROM THE SECOND STEP" in (pathlib.Path(out["run_dir"]) / "findings_failed.md").read_text()


def test_successful_run_writes_no_failure_file(where):
    out = goal(where, two_step_goal(memo=lambda k, n: reply(text("Memo."))))
    assert not (pathlib.Path(out["run_dir"]) / "findings_failed.md").exists()


def test_length_rule_is_in_the_writers_system_prompt(where):
    assert LENGTH_RULE in report_writer.SYSTEM
    fake = two_step_goal(memo=lambda k, n: reply(text("Memo.")))
    goal(where, fake)
    assert LENGTH_RULE in fake.role_calls("memo")[0]["system"]
