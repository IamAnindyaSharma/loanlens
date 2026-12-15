"""LoanLens app, Step 12: plain functions that turn run files into rows and numbers.

No Streamlit and no agent imports here, so everything can be tested on its own. Files are only
ever read. Every text that reaches the screen goes through redact() first.

  read_jsonl(path)             lines of a .jsonl file (a partly written last line is skipped)
  read_json(path)              a .json file, or None when it is missing or not readable yet
  plan_of(events)              the plan from the "plan" trace event
  steps_of(events)             one row per plan step: agent, task, status, evidence ids, reason
  tool_rows(events)            one row per tool call (and per blocked call), with its evidence id
  model_rows(events)           one row per model call: agent, model, tokens, cost
  run_cost(events)             sum of cost_usd over the run's model calls
  ledger_total(path)           sum of cost_usd over the spend ledger (all runs)
  cost_summary(...)            run cost against the run cap, ledger against the total cap
  verification_summary(result) counts, passed, issues, "Could not verify", model review, claims
  rounds_of(run_dir, events)   verification_rounds.json, or the trace fallback when it is missing
  round_changes(a, b)          line differences between two round drafts
  evidence_rows(evidence)      one row per evidence.json item
  citations(text)              evidence ids cited in a text, in order
  hash_guard(text, sha256)     True only when the SHA-256 of text equals sha256
  redact(value)                anything that looks like an Anthropic key is replaced
"""
import difflib
import hashlib
import json
import pathlib
import re

ID_PATTERN = re.compile(r"\b(?:gsql|gschema|gscore|gpolicy|gpython)-\d{8}T\d{6}Z-[0-9a-f]{6}\b")
KEY_PATTERN = re.compile(r"sk-ant-[A-Za-z0-9_\-]+")
REDACTED = "[key redacted]"
ROUNDS_FILE = "verification_rounds.json"
STATUS_ORDER = ("verified", "verified (echo)", "mismatch", "not recomputable", "not verifiable",
                "no evidence id")


# ---------------------------------------------------------------- reading

def read_jsonl(path):
    path = pathlib.Path(path)
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue            # the writer may be half-way through a line
    return out


def read_json(path):
    path = pathlib.Path(path)
    if not path.exists():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def redact(value):
    """A copy of value (text, list or dict) with anything shaped like an Anthropic key replaced."""
    if isinstance(value, str):
        return KEY_PATTERN.sub(REDACTED, value)
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, tuple):
        return tuple(redact(v) for v in value)
    if isinstance(value, dict):
        return {redact(k) if isinstance(k, str) else k: redact(v) for k, v in value.items()}
    return value


# ---------------------------------------------------------------- the trace

def plan_of(events):
    for e in events:
        if e.get("event") == "plan":
            return e.get("plan")
    return None


def steps_of(events):
    plan = plan_of(events) or {}
    rows = {s["id"]: {"step": s["id"], "agent": s.get("agent"), "task": s.get("task", ""),
                      "depends_on": ", ".join(s.get("depends_on") or []) or "-",
                      "status": "waiting", "evidence_ids": "", "reason": ""}
            for s in plan.get("steps") or []}
    for e in events:
        step = e.get("step")
        if e.get("event") == "step_start" and step:
            row = rows.setdefault(step, {"step": step, "agent": e.get("agent"), "task": "",
                                         "depends_on": "-", "evidence_ids": "", "reason": ""})
            row["status"] = "running"
            row["task"] = e.get("task") or row["task"]
        elif e.get("event") == "step_replanned" and step in rows:
            rows[step]["status"] = "re-planned"
            rows[step]["task"] = e.get("task") or rows[step]["task"]
        elif e.get("event") == "step_end" and step:
            row = rows.setdefault(step, {"step": step, "agent": "", "task": "", "depends_on": "-"})
            row["status"] = e.get("status") or "?"
            row["evidence_ids"] = ", ".join(e.get("evidence_ids") or [])
            row["reason"] = e.get("reason") or ""
    return redact(list(rows.values()))


def _short(value, limit=300):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[:limit] + " ..."


def tool_rows(events):
    """Every tool call with its evidence id; blocked calls (refused before running) as well."""
    rows = []
    for e in events:
        if e.get("event") == "tool_call":
            rows.append({"time": e.get("t", "")[11:19], "agent": e.get("agent"), "tool": e.get("tool"),
                         "evidence_id": e.get("evidence_id") or "", "ok": bool(e.get("ok")),
                         "error": e.get("error") or "", "inputs": _short(e.get("inputs"))})
        elif e.get("event") == "tool_blocked":
            rows.append({"time": e.get("t", "")[11:19], "agent": e.get("agent"), "tool": e.get("tool"),
                         "evidence_id": "", "ok": False,
                         "error": f"blocked: {e.get('reason', '')}", "inputs": _short(e.get("typed", ""))})
    return redact(rows)


def model_rows(events):
    return [{"time": e.get("t", "")[11:19], "agent": e.get("agent"), "model": e.get("model"),
             "input_tokens": e.get("input_tokens", 0), "output_tokens": e.get("output_tokens", 0),
             "cost_usd": e.get("cost_usd", 0.0)}
            for e in events if e.get("event") == "llm_usage"]


def other_events(events):
    """Trace events that are not tool or model calls, for the expandable trace."""
    skip = {"tool_call", "tool_blocked", "llm_usage"}
    return redact([{"time": e.get("t", "")[11:19], "event": e.get("event"),
                    "detail": _short({k: v for k, v in e.items() if k not in ("t", "event")})}
                   for e in events if e.get("event") not in skip])


def run_status(events):
    """The run's status from its trace: the 'end' event when there is one, else what it is doing now."""
    for e in reversed(events):
        if e.get("event") == "end":
            return e.get("status") or "ended"
    if not events:
        return "starting"
    return "running"


# ---------------------------------------------------------------- cost

def run_cost(events):
    return round(sum(float(e.get("cost_usd") or 0) for e in events if e.get("event") == "llm_usage"), 4)


def ledger_total(path):
    return round(sum(float(e.get("cost_usd") or 0) for e in read_jsonl(path)), 4)


def cost_summary(run_cost_usd, ledger_usd, run_cap, total_cap, reserve):
    """Numbers for the cost panel. The reserve is display only: it never blocks a run."""
    left = round(total_cap - ledger_usd, 4)
    return {"run_cost": run_cost_usd, "run_cap": run_cap,
            "run_share": min(run_cost_usd / run_cap, 1.0) if run_cap else 0.0,
            "ledger": ledger_usd, "total_cap": total_cap,
            "ledger_share": min(ledger_usd / total_cap, 1.0) if total_cap else 0.0,
            "left": left, "reserve": reserve, "left_after_reserve": round(left - reserve, 4)}


# ---------------------------------------------------------------- verification

def verification_summary(result):
    """What the Verifier found, from result.json (None until the run has ended)."""
    v = (result or {}).get("verification") or {}
    if not v:
        return None
    counts = v.get("claim_counts") or {}
    ordered = {k: counts[k] for k in STATUS_ORDER if k in counts}
    ordered.update({k: n for k, n in counts.items() if k not in ordered})
    review = v.get("model_review")
    return redact({
        "passed": bool(v.get("passed")),
        "counts": ordered,
        "verified": counts.get("verified", 0) + counts.get("verified (echo)", 0),
        "issues": [i.get("message") or f"{i.get('category')}: {i.get('detail')}" for i in v.get("issues") or []],
        "could_not_verify": list(v.get("could_not_verify") or []),
        "ids_failing": list(v.get("ids_failing") or []),
        "ids_cited": v.get("ids_cited", 0),
        "model_review": review if isinstance(review, list) else ([] if review is None else [str(review)]),
        "model_review_ran": review is not None,
        "claims": [{"line": c.get("line"), "claim": c.get("shown"), "status": c.get("status"),
                    "match": c.get("match") or "", "evidence_id": c.get("evidence_id") or "",
                    "nearest": c.get("nearest")}
                   for c in v.get("claims") or []],
    })


def rounds_of(run_dir, events):
    """The verification rounds: from verification_rounds.json, or from the trace when the file is missing.

    source is "file", "trace" (the file is missing: a run from before the audit trail, a run still
    going, or a failed write, whose error is given) or "none" (the run never reached the verifier).
    """
    body = read_json(pathlib.Path(run_dir) / ROUNDS_FILE) if run_dir else None
    not_written = [e.get("error") for e in events if e.get("event") == "rounds_not_written"]
    if body and body.get("rounds"):
        rounds = [{"round": r.get("round"), "sha256": r.get("sha256"), "counts": r.get("claim_counts") or {},
                   "issues": [i.get("reason") or f"line {i.get('line')}: {i.get('claim')} - {i.get('status')}"
                              for i in r.get("issues") or []],
                   "revision": r.get("revision"), "revision_after": r.get("revision_after"),
                   "model_review": r.get("model_review"), "draft": r.get("draft", "")}
                  for r in body["rounds"]]
        return redact({"source": "file", "rounds": rounds, "error": None})
    trace_rounds = [e for e in events if e.get("event") == "verification_round"]
    if not trace_rounds:
        return redact({"source": "none", "rounds": [], "error": not_written[0] if not_written else None})
    rounds = [{"round": n, "sha256": None, "counts": e.get("claim_counts") or {},
               "issues": list(e.get("issues") or []), "revision": None, "revision_after": None,
               "model_review": None, "draft": None}
              for n, e in enumerate(trace_rounds, 1)]
    return redact({"source": "trace", "rounds": rounds, "error": not_written[0] if not_written else None})


def round_changes(old, new):
    """Unified line differences between two drafts (empty when either is unknown or they are equal)."""
    if not old or not new or old == new:
        return ""
    lines = difflib.unified_diff(old.splitlines(), new.splitlines(), "earlier round", "later round",
                                 lineterm="", n=0)
    return redact("\n".join(lines))


# ---------------------------------------------------------------- evidence, citations, hashes

def evidence_rows(evidence):
    """One row per evidence.json item: what it is, without dumping the data."""
    items = (evidence or {}).get("items") or {}
    rows = []
    for evidence_id, item in items.items():
        result = item.get("result") or {}
        tool = item.get("tool")
        if not item.get("ok"):
            what = f"failed: {item.get('error')}"
        elif tool == "gsql":
            what = f"{len(result.get('rows') or [])} rows: {', '.join(result.get('columns') or [])}"
        elif tool == "gpolicy":
            what = "; ".join(s.get("citation", "?") for s in result.get("sections") or [])
        elif tool == "gpython":
            what = f"stdout {len(result.get('stdout') or '')} chars, {len(result.get('files') or [])} file(s)"
        else:
            what = _short(result, 120)
        rows.append({"evidence_id": evidence_id, "tool": tool, "ok": bool(item.get("ok")),
                     "hash_ok": item.get("hash_ok", ""), "content": what})
    return redact(rows)


def citations(text):
    return list(dict.fromkeys(ID_PATTERN.findall(text or "")))


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hash_guard(text, expected):
    """True only when text is known and its SHA-256 equals the expected hash (fail closed)."""
    return isinstance(text, str) and isinstance(expected, str) and bool(expected) and sha256(text) == expected


# ---------------------------------------------------------------- one run folder

def load_run(run_dir):
    run_dir = pathlib.Path(run_dir) if run_dir else None
    if run_dir is None or not run_dir.exists():
        return {"dir": None, "events": [], "result": None, "evidence": None, "files": []}
    events = read_jsonl(run_dir / "trace.jsonl")
    return {"dir": run_dir, "events": events, "result": read_json(run_dir / "result.json"),
            "evidence": read_json(run_dir / "evidence.json"),
            "files": sorted(p.name for p in run_dir.iterdir() if p.is_file())}
