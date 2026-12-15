"""Evidence store (Step 11): keep a run's evidence so its numbers can be checked later.

During a run the tool results live only in memory (ctx.evidence); the evidence log keeps the
inputs and a result hash, not the results. This module:

  snapshot(evidence)            JSON-safe copy of a run's evidence, for evidence.json:
                                  gsql     columns, aggregate rows after small-group suppression,
                                           truncated, dropped_small_groups, the SQL
                                  gpython  the code, data_from and the data it received (rebuilt
                                           from this run's SQL results when the live record keeps
                                           only data_from, as the toolbox does), stdout, file names
                                           and hashes
                                  gpolicy  the returned sections with every field the gate hashed
                                           (source_id, citation, document, section, heading,
                                           effective_date, version, text, score, flagged)
                                  gscore   the result as the gate returned it (hidden fields masked)
                                  gschema  the table and column list
                                  a failed call keeps its error only
  save(run_dir, evidence, ...)  writes run_dir/evidence.json (never overwrites).
  load(path)                    the evidence dict back from evidence.json.
  rebuild(evidence_ids)         reruns each logged call through the gate and keeps its result
                                only if the rerun's hash equals the logged result_hash
                                (hash_ok True); otherwise the item is kept with hash_ok False
                                and recompute treats it as unusable ("not verifiable").
  run_evidence_ids(run_dir)     evidence ids of the tool calls in a run's trace.

Rebuilding appends new lines to the evidence and guardrail logs (each rerun is a gated call).
"""
import datetime
import json
import pathlib

from toolbox import gate

ROOT = pathlib.Path(__file__).resolve().parents[2]
EVIDENCE_LOG = ROOT / "reports" / "tool_runs" / "evidence_log.jsonl"
FILE_NAME = "evidence.json"

SQL_KEYS = ("columns", "rows", "row_count", "truncated", "dropped_small_groups", "note",
            "original_sql", "executed_sql")
SECTION_KEYS = ("source_id", "citation", "document", "section", "heading", "effective_date", "version",
                "text", "flagged", "flags", "score")


def _section(s):
    return {k: s[k] for k in SECTION_KEYS if k in s}


def python_data(inputs, evidence):
    """The data a python call received: as stored, or rebuilt from data_from exactly as the toolbox
    builds it ({id: {"columns", "rows"}} of this run's SQL results). None if it cannot be rebuilt."""
    if inputs.get("data") is not None:
        return inputs["data"]
    ids = inputs.get("data_from")
    if ids is None or evidence is None:
        return None
    data = {}
    for evidence_id in ids:
        item = evidence.get(evidence_id)
        if not item or item.get("tool") != "gsql" or not item.get("ok") or item.get("result") is None:
            return None
        data[evidence_id] = {"columns": item["result"]["columns"], "rows": item["result"]["rows"]}
    return data


def snapshot_item(item, evidence=None):
    out = {"tool": item["tool"], "ok": bool(item.get("ok"))}
    for key in ("hash_ok", "rebuilt_id", "logged_hash"):
        if key in item:
            out[key] = item[key]
    if not out["ok"] or item.get("result") is None:
        out["error"] = item.get("error")
        return out
    result, inputs = item["result"], item.get("inputs") or {}
    tool = item["tool"]
    if tool == "gsql":
        out["result"] = {k: result[k] for k in SQL_KEYS if k in result}
    elif tool == "gpython":
        out["inputs"] = {"code": inputs.get("code"), "data_from": inputs.get("data_from"),
                         "data": python_data(inputs, evidence)}
        out["result"] = {"stdout": result.get("stdout", ""),
                         "files": [{"name": f.get("name"), "sha256": f.get("sha256")}
                                   for f in result.get("files", [])]}
    elif tool == "gpolicy":
        out["inputs"] = {"question": inputs.get("question"), "k": inputs.get("k")}
        out["result"] = {"sections": [_section(s) for s in result.get("sections", [])],
                         "withheld": result.get("withheld", [])}
    else:
        out["result"] = result
    return out


def snapshot(evidence):
    return {evidence_id: snapshot_item(item, evidence) for evidence_id, item in sorted(evidence.items())}


def save(run_dir, evidence, run_id=None, source="live", name=FILE_NAME):
    """Write run_dir/<name> (evidence.json by default). Refuses to overwrite."""
    path = pathlib.Path(run_dir) / name
    body = {"run_id": run_id or pathlib.Path(run_dir).name, "source": source,
            "written": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "items": snapshot(evidence)}
    with open(path, "x") as f:
        json.dump(body, f, ensure_ascii=False, indent=1, default=str)
    return path


def load(path):
    with open(path) as f:
        return json.load(f)["items"]


# ---------------------------------------------------------------- rebuild from the evidence log

def log_entries(ids=None, path=EVIDENCE_LOG):
    wanted = set(ids) if ids is not None else None
    found = {}
    with open(path) as f:
        for line in f:
            entry = json.loads(line)
            if wanted is None or entry["id"] in wanted:
                found[entry["id"]] = entry
    return found


def known_ids(path=EVIDENCE_LOG):
    with open(path) as f:
        return {json.loads(line)["id"] for line in f if line.strip()}


def run_evidence_ids(run_dir):
    ids = []
    with open(pathlib.Path(run_dir) / "trace.jsonl") as f:
        for line in f:
            event = json.loads(line)
            if event.get("event") == "tool_call" and event.get("evidence_id"):
                ids.append(event["evidence_id"])
    return list(dict.fromkeys(ids))


_RERUN = {
    "gsql": lambda i: gate.sql(i["query"]),
    "gpolicy": lambda i: gate.policy(i["question"], i.get("k", 5)),
    "gpython": lambda i: gate.python(i.get("code"), i.get("data")),
    "gschema": lambda i: gate.schema(i.get("table")),
    "gscore": lambda i: gate.score(i.get("features")),
}


def rebuild(evidence_ids, path=EVIDENCE_LOG):
    """Evidence items rebuilt by rerunning each logged call; usable only when the hash matches."""
    logged = log_entries(evidence_ids, path)
    evidence = {}
    for evidence_id in evidence_ids:
        entry = logged.get(evidence_id)
        if entry is None:
            continue
        item = {"tool": entry["tool"], "ok": bool(entry["ok"]), "inputs": entry.get("inputs") or {},
                "logged_hash": entry.get("result_hash")}
        if not entry["ok"]:
            item["error"] = entry.get("error")
            evidence[evidence_id] = item
            continue
        rerun = _RERUN[entry["tool"]](item["inputs"])
        new = log_entries([rerun["id"]]).get(rerun["id"], {})      # the gate always logs here
        item["rebuilt_id"] = rerun["id"]
        item["hash_ok"] = bool(rerun["ok"]) and new.get("result_hash") == entry.get("result_hash")
        if rerun["ok"]:
            item["result"] = rerun["result"]
        else:
            item["error"] = rerun.get("error")
        evidence[evidence_id] = item
    return evidence
