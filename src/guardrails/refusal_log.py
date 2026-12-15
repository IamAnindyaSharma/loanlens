"""Every guardrail refusal is raised and logged here, so none can go unrecorded.

Log: reports/tool_runs/guardrail_log.jsonl, one JSON object per line:
  event "refusal"     a request or a piece of text was refused, with the reason
  event "suppressed"  small groups were dropped from a result
  event "sql"         the SQL an agent asked for and the SQL actually executed
"""
import contextvars
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "tools"))
from common import RUNS, Refusal, plain  # noqa: E402

LOG = RUNS / "guardrail_log.jsonl"
MAX_SUBJECT_CHARS = 6000
# Set by the gate so that log lines can be tied to an evidence id
EVIDENCE_ID = contextvars.ContextVar("evidence_id", default=None)


class GuardrailRefusal(Refusal):
    """A refusal made by a guardrail. The tools' result wrapper understands it."""

    def __init__(self, guardrail, reason):
        super().__init__(reason)
        self.guardrail = guardrail
        self.reason = reason


def record(event, guardrail, reason, **extra):
    entry = {"timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
             "event": event, "guardrail": guardrail, "reason": reason,
             "evidence_id": EVIDENCE_ID.get()}
    for key, value in extra.items():
        value = plain(value)
        if value is not None and len(str(value)) > MAX_SUBJECT_CHARS:
            value = str(value)[:MAX_SUBJECT_CHARS] + " ...[cut]"
        entry[key] = value
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def refuse(guardrail, reason, subject=None):
    """Log the refusal with its reason, then raise it."""
    record("refusal", guardrail, reason, subject=subject)
    raise GuardrailRefusal(guardrail, reason)
