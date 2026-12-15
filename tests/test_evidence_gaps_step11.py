"""Step 11: evidence.json keeps what the gate hashed (policy section fields, python input data).

Gap 1: sections were stored without source_id, effective_date and version, so stored policy
evidence could not be re-hashed. Gap 2: live python calls are recorded by the toolbox with
data_from only, so evidence.json stored data: null. No model calls.
"""
import collections
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import common  # noqa: E402  (tests may import it; agents may not)
import evidence_store  # noqa: E402
import report_writer  # noqa: E402
import verifier  # noqa: E402
from toolbox import gate  # noqa: E402

RUNS = ROOT / "reports" / "agent_runs"
ASK = RUNS / "run-20261211T175951Z-c9c345"
GOAL = RUNS / "run-20261211T180212Z-993e8f"
QUERY = "SELECT grade, count(*) AS n FROM loans WHERE issue_year = 2016 GROUP BY grade"


def gate_hashed(item):
    """What the gate hashed for each tool (see gate.py)."""
    r = item["result"]
    if item["tool"] == "gsql":
        return {"columns": r["columns"], "rows": sorted(r["rows"], key=repr), "truncated": r["truncated"],
                "dropped_small_groups": r["dropped_small_groups"]}
    if item["tool"] == "gpython":
        return {"stdout": r["stdout"], "files": [(f["name"], f["sha256"]) for f in r["files"]]}
    if item["tool"] == "gpolicy":
        return r["sections"]
    return r.get("tables", r)


def test_stored_policy_sections_rehash_to_the_logged_hash():
    out = gate.policy("maximum share of grade E loans", k=5)
    stored = evidence_store.snapshot({out["id"]: {"tool": "gpolicy", "ok": True, "inputs": {},
                                                  "result": out["result"]}})[out["id"]]
    section = stored["result"]["sections"][0]
    assert {"source_id", "effective_date", "version"} <= set(section)
    assert common.digest(gate_hashed(stored)) == common.log_entry(out["id"])["result_hash"]


def test_python_data_is_rebuilt_from_data_from_as_the_gate_received_it():
    sql = gate.sql(QUERY)
    evidence = {sql["id"]: {"tool": "gsql", "ok": True, "inputs": {"query": QUERY}, "result": sql["result"]}}
    data = {sql["id"]: {"columns": sql["result"]["columns"], "rows": sql["result"]["rows"]}}   # as the toolbox
    py = gate.python("print(sum(r[1] for r in data[list(data)[0]]['rows']))", data)
    evidence[py["id"]] = {"tool": "gpython", "ok": True, "result": py["result"],
                          "inputs": {"code": "x", "data_from": [sql["id"]]}}                  # as recorded live
    stored = evidence_store.snapshot(evidence)[py["id"]]
    assert stored["inputs"]["data_from"] == [sql["id"]]
    assert common.digest(stored["inputs"]["data"]) == common.digest(common.log_entry(py["id"])["inputs"]["data"])


def test_python_data_that_cannot_be_rebuilt_is_none_not_guessed():
    inputs = {"code": "x", "data_from": ["gsql-20991231T000000Z-000000"]}
    assert evidence_store.python_data(inputs, {}) is None
    assert evidence_store.python_data({"code": "x", "data": {"a": 1}}, {}) == {"a": 1}


def test_save_with_another_name_refuses_to_overwrite(tmp_path):
    evidence_store.save(tmp_path, {}, name="evidence_rebuilt.json")
    with pytest.raises(FileExistsError):
        evidence_store.save(tmp_path, {}, name="evidence_rebuilt.json")


# ---------------------------------------------------------------- the two live Step 11 runs

@pytest.mark.parametrize("run", [ASK, GOAL])
def test_live_rebuilt_evidence_rehashes_without_any_field_restored(run):
    log = evidence_store.log_entries()
    items = json.loads((run / "evidence_rebuilt.json").read_text())["items"]
    good = [(i, x) for i, x in items.items() if x["ok"]]
    assert good and all(x["hash_ok"] for _, x in good)
    for evidence_id, x in good:
        assert common.digest(gate_hashed(x)) == log[evidence_id]["result_hash"], evidence_id
        if x["tool"] == "gpython":
            assert common.digest(x["inputs"]["data"]) == common.digest(log[evidence_id]["inputs"]["data"])


def test_live_runs_have_19_successful_calls():
    assert sum(x["ok"] for run in (ASK, GOAL)
               for x in json.loads((run / "evidence_rebuilt.json").read_text())["items"].values()) == 19


# The live runs were verified with the verifier as it stood then. Claims whose result has changed
# since, by a later approved verifier change, are listed here as (line, shown): (status, match).
# Change a (cross-row only between two named rows, ratios only for count columns): Goal line 21
# "$12" (in "$12–14k") was verified by a cross-row difference, now not recomputable.
# Before change a the Goal counts held "cross-row difference or ratio": 1 and issues were [].
CHANGED_SINCE_LIVE = {
    "ask": {},
    # Change e (a range's scale applies to both numbers): "$12" in "$12–14k" is read as $12k and
    # verifies against the 36-month average amount cell (about, 12.77k); after change a alone it was
    # ("not recomputable", None).
    "goal": {(21, "$12"): ("verified", "cell"),
             # Change d (policy limits checked only against policy sections): both cite only python.
             (10, "5%"): ("not verifiable", None), (82, "1.8%"): ("not verifiable", None)},
}


# Claims the live verifier did not extract at all, added by a later approved change:
# change f (count nouns: sections, searches, steps, documents, bands) makes Ask line 26 "15" in
# "Three searches covering 15 sections" a count claim; it carries no evidence id.
ADDED_SINCE_LIVE = {
    "ask": [(26, "15", "no evidence id", None)],
    "goal": [],
}


@pytest.mark.parametrize("run, name, counts", [
    (ASK, "ask", {"cell": 21, "cell x100": 7, "policy text": 7}),
    # Goal "python stdout" was 19 before change d; "cell" was 26 before change e.
    (GOAL, "goal", {"cell x100": 29, "cell": 27, "policy text": 24, "python stdout": 17,
                    "share of total": 1}),
])
def test_verifier_with_rebuilt_evidence_matches_the_live_run(run, name, counts):
    result = json.loads((run / "result.json").read_text())
    answer = result["answer"]
    tail = answer.partition("\n\n---\n")[2]
    fixed = [report_writer.DRAFT_BANNER] + (tail.split("\n\n") if tail else [])
    report = verifier.check_draft(answer, evidence_store.load(run / "evidence_rebuilt.json"), fixed=fixed)
    changed = CHANGED_SINCE_LIVE[name]

    def key(c, live=False):
        at = (c["line"], c["shown"])
        if live and at in changed:
            return at + changed[at]
        return at + (c["status"], c.get("match"))

    added = ADDED_SINCE_LIVE[name]
    assert [key(c) for c in report["claims"] if key(c) not in added] == [
        key(c, True) for c in result["verification"]["claims"]]
    assert [key(c) for c in report["claims"] if key(c) in added] == added
    assert collections.Counter(c["match"] for c in report["claims"] if c["status"] == "verified") == counts
    assert sorted((i["line"], i["detail"]) for i in report["issues"]) == sorted(
        [at for at, (status, _) in changed.items() if status != "verified"] + [a[:2] for a in added])
