"""Step 13 S2b: configuration A's model calls are sent with the Report Writer's output allowance.

Fake client only: no network, no model call. The evidence and guardrail logs go to a temporary
folder, so nothing is added to reports/tool_runs/.
"""
import pathlib
import sys
import threading
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import single_agent  # noqa: E402  (imports graph, hence the gate, first: load order)
import config  # noqa: E402
import context  # noqa: E402
import pytest  # noqa: E402
import sql_analyst  # noqa: E402
import toolbox  # noqa: E402

gate = toolbox.gate
QUERY = "SELECT term_months, count(*) AS loans FROM loans WHERE issue_year = 2016 GROUP BY term_months"


def reply(*blocks):
    stop = "tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn"
    return SimpleNamespace(content=list(blocks), stop_reason=stop,
                           usage=SimpleNamespace(input_tokens=100, output_tokens=50,
                                                 cache_creation_input_tokens=0, cache_read_input_tokens=0))


class Recorder:
    """Fake client: one query, then a finding. Records (role, max_tokens) of every call."""

    def __init__(self):
        self.sent = []
        self.lock = threading.Lock()
        self.messages = self

    def create(self, **kwargs):
        role = ("single_agent" if "You are the LoanLens analyst" in kwargs["system"]
                else "sql_analyst" if "You are the SQL Analyst" in kwargs["system"] else "other")
        with self.lock:
            self.sent.append((role, kwargs["max_tokens"]))
        last = kwargs["messages"][-1]["content"]
        if isinstance(last, list) and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in last):
            return reply(SimpleNamespace(type="text", text="Counts by term.\nSTATUS: done"))
        return reply(SimpleNamespace(type="tool_use", id=f"toolu_b{len(self.sent)}", name="run_sql",
                                     input={"query": QUERY}))


@pytest.fixture
def where(tmp_path, monkeypatch):
    (tmp_path / "logs").mkdir()
    monkeypatch.setattr(gate.common, "LOG", tmp_path / "logs" / "evidence_log.jsonl")
    monkeypatch.setattr(gate.refusal_log, "LOG", tmp_path / "logs" / "guardrail_log.jsonl")
    return {"runs_dir": tmp_path / "runs", "ledger": tmp_path / "ledger.jsonl"}


def test_a_calls_use_16000_and_the_sql_analyst_8000(where):
    fake = Recorder()
    out = single_agent.run_request("Loans issued in 2016 by term?", "ask", "debug", client=fake, **where)
    assert out["status"] == "done", out
    ctx = context.RunContext(fake, "debug", **where)
    sql_analyst.run(ctx, "Count 2016 loans by term.")
    a = [m for r, m in fake.sent if r == "single_agent"]
    s = [m for r, m in fake.sent if r == "sql_analyst"]
    assert len(a) == 2 and len(s) == 2 and {r for r, _ in fake.sent} == {"single_agent", "sql_analyst"}
    assert a == [config.WRITER_MAX_TOKENS] * 2 == [16000, 16000]
    assert s == [config.MAX_TOKENS] * 2 == [8000, 8000]
