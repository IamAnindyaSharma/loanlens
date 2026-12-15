"""Step 11: known gaps of the claim-level Verifier, kept visible as tests.

Uses the same query and answer wording as tests/test_agents.py::
test_ask_end_to_end_runs_steps_in_parallel_and_verifies (whose 'passed is False' assertion was
removed in Step 11; copy in tests/test_agents_step11_v1.py.txt). No model.
"""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import evidence_store  # noqa: E402
import recompute  # noqa: E402
import verifier  # noqa: E402
from toolbox import gate  # noqa: E402

QUERY = ("SELECT grade, count(*) AS n, round(100 * avg(default_flag), 2) "
         "AS rate FROM loans WHERE issue_year = 2015 GROUP BY grade")


@pytest.fixture(scope="module")
def sql():
    out = gate.sql(QUERY)
    assert out["ok"]
    return out["id"], {out["id"]: {"tool": "gsql", "ok": True, "result": out["result"]}}


def draft(evidence_id, sentence):
    return (f"Grade G had the highest charge-off rate (loan_status, default_flag) [{evidence_id}]. "
            f"{sentence}")


def check(text, evidence):
    return verifier.check_draft(text, evidence, evidence_store.known_ids())


def test_unsupported_figure_that_matches_nothing_is_flagged(sql):
    evidence_id, evidence = sql
    report = check(draft(evidence_id, "In 2015 rates rose 7.77 points."), evidence)
    row = next(c for c in report["claims"] if c["shown"] == "7.77 points")
    # Flagged as a mismatch. Before change a the nearest candidate was the cross-row ratio of the
    # grade E and grade A rates (41.9 / 5.54 = 7.563). Change a drops cross-row ratios of rate columns
    # and needs two named rows, so the nearest is now grade E's share of all loans,
    # 34,948 / 421,095 = 8.299% (share of total), within 10% of 7.77 but outside the tolerance.
    assert row["status"] == recompute.MISMATCH and abs(row["nearest"] - 100 * 34948 / 421095) < 1e-6
    assert not report["passed"]


def test_former_chance_match_5_points_is_no_longer_verified(sql):
    # Before change a this was a KNOWN GAP: "5 points" (no decimals, tolerance 0.5) matched the
    # cross-row ratio of the grade F and grade G loan counts, 9,817 / 2,167 = 4.53, and the draft
    # passed. Change a builds cross-row candidates only between rows the unit names (here only
    # grade G), so the chance match is gone and the figure is flagged as not recomputable.
    evidence_id, evidence = sql
    report = check(draft(evidence_id, "In 2015 rates rose 5 points."), evidence)
    row = next(c for c in report["claims"] if c["shown"] == "5 points")
    assert row["status"] == recompute.NOT_RECOMPUTABLE and row["id_source"] == "item"
    assert row["match"] is None
    assert not report["passed"]
