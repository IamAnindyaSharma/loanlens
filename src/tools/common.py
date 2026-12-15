"""Shared by all Step 8 tools: evidence ids, result format, call log, database access.

Every tool call returns {"ok", "id", "tool", "result"} or {"ok", "id", "tool", "error"}.
A tool never raises to its caller.

Evidence id: <tool>-<UTC time>-<6 random hex characters>
Log: reports/tool_runs/evidence_log.jsonl, one line per call (refusals too), with
id, tool, timestamp, inputs (exactly as passed), ok, result_hash, error.
result_hash is SHA-256 of the result only. Numbers are rounded to 10 significant
figures and SQL row order is ignored, so a faithful rerun gives the same hash.
"""
import datetime
import decimal
import hashlib
import json
import math
import numbers
import os
import pathlib
import secrets
import sys

# No tool may download anything
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

# LOAD ORDER: xgboost must be imported before torch. Each brings its own OpenMP
# library, and on macOS loading torch first makes the next model prediction crash
# Python (segmentation fault). Import the tools before anything that loads torch.
if "torch" in sys.modules and "xgboost" not in sys.modules:
    raise ImportError("torch was loaded before xgboost, which would crash model scoring. "
                      "Import the LoanLens tools (or xgboost) first.")
import xgboost  # noqa: E402,F401

import duckdb  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
DB = ROOT / "db" / "loanlens.duckdb"
RUNS = ROOT / "reports" / "tool_runs"
LOG = RUNS / "evidence_log.jsonl"
ALLOWED_TABLES = ("loans", "loans_model", "loans_model_24m")
HIDDEN_FIELDS = ("member_id", "emp_title", "url", "desc", "title", "zip_code")
MAX_LOGGED_INPUT = 2_000_000  # characters; larger inputs are refused and logged as a hash


class Refusal(Exception):
    """A request the tool will not carry out. The message goes back to the caller."""


def connect():
    """Read-only connection that cannot touch any file outside the database.

    This is what keeps the hidden fields out of reach: they exist only in the raw
    Parquet files, which this connection is not allowed to open.
    """
    con = duckdb.connect(str(DB), read_only=True,
                         config={"enable_external_access": "false", "memory_limit": "4GB"})
    return con


def plain(value):
    """Convert to JSON-safe Python types."""
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if isinstance(value, numbers.Integral):
        return int(value)
    if isinstance(value, (numbers.Real, decimal.Decimal)):
        f = float(value)
        return f if math.isfinite(f) else str(f)
    if type(value).__name__ == "bool_":
        return bool(value)
    return str(value)


def _rounded(value):
    if isinstance(value, float):
        return float(f"{value:.10g}")
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_rounded(v) for v in value]
    return value


def digest(value):
    text = json.dumps(_rounded(plain(value)), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def call(tool, inputs, work):
    """Run work(evidence_id) -> (result, what_to_hash), log it, and wrap the outcome."""
    now = datetime.datetime.now(datetime.timezone.utc)
    evidence_id = f"{tool}-{now:%Y%m%dT%H%M%SZ}-{secrets.token_hex(3)}"
    entry = {"id": evidence_id, "tool": tool, "timestamp": now.isoformat()}
    try:
        text = repr(inputs)
        if len(text) > MAX_LOGGED_INPUT:
            entry["inputs"] = {"omitted": "too large to log",
                               "sha256": hashlib.sha256(text.encode()).hexdigest()}
            raise Refusal(f"Input is too large ({len(text):,} characters)")
        entry["inputs"] = plain(inputs)
        result, hashed = work(evidence_id)
        result = plain(result)
        entry.update(ok=True, result_hash=digest(hashed), error=None)
        out = {"ok": True, "id": evidence_id, "tool": tool, "result": result}
    except Refusal as e:
        entry.update(ok=False, result_hash=None, error=str(e))
        out = {"ok": False, "id": evidence_id, "tool": tool, "error": str(e)}
    except Exception as e:  # a tool must never raise to the agent
        message = f"The tool could not complete this request ({type(e).__name__}: {str(e)[:300]})"
        entry.update(ok=False, result_hash=None, error=message)
        out = {"ok": False, "id": evidence_id, "tool": tool, "error": message}
    entry.setdefault("inputs", {"omitted": "could not be recorded"})
    RUNS.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return out


def log_entry(evidence_id):
    with open(LOG) as f:
        for line in f:
            entry = json.loads(line)
            if entry["id"] == evidence_id:
                return entry
    raise KeyError(evidence_id)


def replay(evidence_id):
    """Rerun a logged call and compare result hashes. For the Verifier."""
    import importlib

    entry = log_entry(evidence_id)
    modules = {"schema": "list_schema", "sql": "run_sql", "score": "score_loan",
               "policy": "retrieve_policy", "python": "run_python"}
    name = modules[entry["tool"]]
    tool = getattr(importlib.import_module(name), name)
    rerun = tool(**entry["inputs"])
    new = log_entry(rerun["id"])
    return {"original_id": evidence_id, "rerun_id": rerun["id"],
            "match": entry["ok"] == new["ok"] and entry["result_hash"] == new["result_hash"]}
