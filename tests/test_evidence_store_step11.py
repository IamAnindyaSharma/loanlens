"""Step 11: evidence.json per run, and rebuilding a past run's evidence from the evidence log."""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import common  # noqa: E402  (tests may import it; agents may not)
import evidence_store  # noqa: E402
import recompute  # noqa: E402
from toolbox import gate  # noqa: E402

RUN7 = ROOT / "reports" / "agent_runs" / "run-20261211T145022Z-0febc2"
QUERY = "SELECT grade, count(*) AS n FROM loans WHERE issue_year = 2016 GROUP BY grade"


def test_log_path_is_the_gate_log():
    assert evidence_store.EVIDENCE_LOG == common.LOG


def test_run7_evidence_file_was_rebuilt_with_matching_hashes():
    items = evidence_store.load(RUN7 / "evidence.json")
    assert set(items) == set(evidence_store.run_evidence_ids(RUN7))
    assert len(items) == 13
    failed = [i for i, x in items.items() if not x["ok"]]
    assert failed == ["gsql-20261211T145056Z-14b368"] and "result" not in items[failed[0]]
    assert all(x["hash_ok"] for x in items.values() if x["ok"])


def test_snapshot_keeps_only_aggregate_rows_code_stdout_and_section_text():
    items = evidence_store.load(RUN7 / "evidence.json")
    sql = items["gsql-20261211T145037Z-5dde7a"]
    assert set(sql["result"]) <= set(evidence_store.SQL_KEYS) and "inputs" not in sql
    py = items["gpython-20261211T145123Z-8125ec"]
    assert set(py["inputs"]) == {"code", "data"} and set(py["result"]) == {"stdout", "files"}
    pol = items["gpolicy-20261211T145035Z-f4653e"]
    assert all(set(s) <= set(evidence_store.SECTION_KEYS) for s in pol["result"]["sections"])


def test_save_refuses_to_overwrite(tmp_path):
    evidence_store.save(tmp_path, {})
    with pytest.raises(FileExistsError):
        evidence_store.save(tmp_path, {})


def test_failed_call_keeps_only_its_error():
    item = {"tool": "gsql", "ok": False, "inputs": {"query": "x"}, "error": "refused"}
    assert evidence_store.snapshot_item(item) == {"tool": "gsql", "ok": False, "error": "refused"}


def test_rebuilt_rows_are_evidence_only_when_the_hash_matches(tmp_path):
    out = gate.sql(QUERY)
    assert out["ok"]
    good = evidence_store.rebuild([out["id"]])[out["id"]]
    assert good["hash_ok"] and recompute.usable(good)

    entry = common.log_entry(out["id"])
    fake_log = tmp_path / "log.jsonl"
    fake_log.write_text(json.dumps(dict(entry, result_hash="0" * 64)) + "\n")
    bad = evidence_store.rebuild([out["id"]], path=fake_log)[out["id"]]
    assert bad["hash_ok"] is False and not recompute.usable(bad)
