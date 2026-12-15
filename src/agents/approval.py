"""Approval gate (Step 11): no report is final and no model is swapped without a human yes.

    require(kind, text, decision, run_id, counts)

kind is "report" or "model_swap". decision must be exactly True (a person said yes);
anything else raises NotApproved. Every decision - yes, no, or None (no person answered) -
is appended to the approval log with the time, run id, SHA-256 of the text decided on, and
the verification counts. Runs log next to their runs folder (log_for), so reports/approvals/
for real runs and a temporary folder for test runs.
Nothing here asks the person: the caller does, and passes the answer in.
There is no model-swap code in the project; a swap would have to pass through require().
"""
import datetime
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOG = ROOT / "reports" / "approvals" / "approval_log.jsonl"
KINDS = ("report", "model_swap")


class NotApproved(Exception):
    """Raised when a report or model swap has no human yes."""


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def log_for(run_dir):
    """The approval log beside a run's runs folder: <runs folder>/../approvals/approval_log.jsonl."""
    return pathlib.Path(run_dir).resolve().parent.parent / "approvals" / "approval_log.jsonl"


def require(kind, text, decision, run_id=None, counts=None, log=None):
    """Record the decision; return the log entry on a yes, raise NotApproved otherwise."""
    if kind not in KINDS:
        raise ValueError(f"unknown approval kind {kind!r}; expected one of {KINDS}")
    entry = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
             "kind": kind, "run_id": run_id, "approved": decision is True,
             "decision": "yes" if decision is True else ("none" if decision is None else "no"),
             "sha256": sha256(text), "verification_counts": counts or {}}
    path = pathlib.Path(log or LOG)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if decision is None:
        raise NotApproved(f"No human decision was given for this {kind}; it is not approved.")
    if decision is not True:
        raise NotApproved(f"A person did not approve this {kind}.")
    return entry
