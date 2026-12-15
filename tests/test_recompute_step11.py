"""Step 11 recompute: numbers checked against stored evidence, never against the writer's text. No model.

The SQL rows below follow run 7's grade and term results (2016 loans). Averages are decimals,
as avg() returns them; their decimal digits are illustrative.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import claims  # noqa: E402
import recompute as rc  # noqa: E402

GRADE = "gsql-20261211T145037Z-5dde7a"
TERM = "gsql-20261211T145037Z-b081dc"
PY = "gpython-20261211T145123Z-8125ec"
POL = "gpolicy-20261211T145035Z-f4653e"

EVIDENCE = {
    GRADE: {"tool": "gsql", "ok": True, "result": {
        "columns": ["grade", "n", "funded", "avg_amt", "avg_rate", "finished", "co_rate"],
        "rows": [["A", 70847, 1013576825, 14307.4, 6.89, 48955, 0.0723],
                 ["B", 134512, 1802751150, 13402.2, 10.24, 89003, 0.1611],
                 ["C", 132178, 1941531800, 14689.1, 13.80, 86786, 0.2607],
                 ["D", 59178, 949776950, 16049.5, 18.27, 40768, 0.3586],
                 ["E", 25807, 463902725, 17975.8, 22.43, 18539, 0.4432],
                 ["F", 9334, 179261450, 19204.9, 25.83, 7057, 0.5334],
                 ["G", 2551, 49740800, 19498.7, 28.84, 1997, 0.5754]]}},
    TERM: {"tool": "gsql", "ok": True, "result": {
        "columns": ["term_months", "n", "funded", "avg_amt", "avg_rate", "finished", "co_rate"],
        "rows": [[36, 323495, 4130282550, 12767.8, 11.94, 232361, 0.1985],
                 [60, 110912, 2270259150, 20469.3, 16.25, 60744, 0.3643]]}},
    PY: {"tool": "gpython", "ok": True, "result": {
        "stdout": "A (-92.3, np.float64(0.0))\n16v17 (1.6, np.float64(0.12076))\nx 0.125\ndebt_cons 60.99\n"}},
    POL: {"tool": "gpolicy", "ok": True, "result": {"sections": [
        {"citation": "portfolio_limits.md §3", "flagged": False,
         "text": "3.1 Loans for any single purpose must not exceed **60%** of the amount issued."}]}},
}


def statuses(draft, evidence=EVIDENCE):
    return [(c.shown, r.status) for u in claims.parse(draft) for c, r in rc.check_unit(u, evidence)]


def status(draft, evidence=EVIDENCE):
    found = statuses(draft, evidence)
    assert len(found) == 1, found
    return found[0][1]


V, MIS, NR, NV = rc.VERIFIED, rc.MISMATCH, rc.NOT_RECOMPUTABLE, rc.NOT_VERIFIABLE


# ---------------------------------------------------------------- direct cells and simple derivations

def test_cell_and_rate_as_percent():
    assert status(f"Grade E charged off at 44.3% [{GRADE}].") == V


def test_wrong_rate_fails():
    assert status(f"Grade C charged off at 28.1% [{GRADE}].") != V


def test_swapped_grade_in_a_sentence_fails():
    assert status(f"Grade E charged off at 53.3% [{GRADE}].") != V


def test_swapped_grade_in_a_table_row_fails():
    draft = f"[{GRADE}]\n\n| Grade | Funded | Rate |\n|---|---|---|\n| E | $0.464B | 53.3% |\n| F | $0.179B | 44.3% |"
    found = statuses(draft)
    assert [x for x, _ in found] == ["$0.464B", "53.3%", "$0.179B", "44.3%"]
    assert [st == V for _, st in found] == [True, False, True, False]


def test_correct_table_rows_verify():
    draft = (f"[{GRADE}]\n\n| Grade | Funded | Rate % | Finished | Rate |\n|---|---|---|---|---|\n"
             "| E | $0.464B | 22.43% | 18,539 | 44.3% |\n| G | $0.050B | 28.84% | 1,997 | 57.5% |")
    assert {s for _, s in statuses(draft)} == {V}


def test_column_sum_and_share_of_total():
    assert status(f"2016 issued 434,407 loans [{TERM}].") == V
    assert status(f"Grade E was 7.25% of the funded amount [{GRADE}].") == V


def test_wrong_count_is_a_mismatch_with_the_nearest_value():
    result = rc.check(claims.extract("434,470 loans")[0], [TERM], EVIDENCE, "434,470 loans")
    assert (result.status, result.nearest) == (MIS, 434407.0)


def test_ratio_within_a_row():
    assert status(f"Of 60-month loans, 54.8% had finished [{TERM}].") == V


def test_difference_between_rows():
    # Change a (Step 11 revision): cross-row candidates only when the unit names at least two rows.
    # Before it, "60-month loans charged off 16.6 points more [TERM]" verified (36.43 - 19.85).
    # Term rows (first cell 36 / 60, not text, not a year) cannot be named, so this is now a
    # mismatch even when both terms are written out: a known recall loss of change a.
    assert status(f"60-month loans charged off 16.6 points more [{TERM}].") != V
    assert status(f"60-month loans charged off 16.6 points more than 36-month loans [{TERM}].") != V
    # Two named grade rows still give cross-row differences.
    assert status(f"Grade G charged off 50.3 points more than grade A [{GRADE}].") == V
    assert status(f"Grade G charged off 49.3 points more than grade A [{GRADE}].") != V


def test_money_scale():
    assert status(f"Grade A funded $1.014B [{GRADE}].") == V
    assert status(f"Grade A funded $1.104B [{GRADE}].") != V


def test_approx_widens_the_tolerance_to_one_and_a_half_units():
    assert status(f"Grade C charged off at about 26.2% [{GRADE}].") == V
    assert status(f"Grade C charged off at 26.2% [{GRADE}].") != V


# ---------------------------------------------------------------- rounding rule

def test_half_up_and_half_even_both_accepted():
    assert status(f"x was 0.12 [{PY}].") == V
    assert status(f"x was 0.13 [{PY}].") == V
    assert status(f"x was 0.14 [{PY}].") != V


def test_tolerance_is_half_a_unit_of_the_last_digit_shown():
    claim = claims.extract("23.3%")[0]
    assert rc.match(claim, {0.23349})[0] and rc.match(claim, {0.23251})[0]
    assert not rc.match(claim, {0.2336})[0] and not rc.match(claim, {0.2324})[0]


# ---------------------------------------------------------------- python and policy evidence

def test_python_stdout():
    assert status(f"2016 vs 2017 gave z=1.6 [{PY}].") == V
    assert status(f"2016 vs 2017 gave z=1.24 [{PY}].") != V
    assert status(f"Grade A has z=−92.3 [{PY}].") == V


def test_policy_text():
    assert status(f"The cap is 60% of the amount issued (§3.1) [{POL}].") == V
    assert status(f"The cap is 65% of the amount issued (§3.1) [{POL}].") != V


def test_withheld_policy_section_gives_no_numbers():
    withheld = {POL: {"tool": "gpolicy", "ok": True, "result": {"sections": [
        {"citation": "x.md §1", "flagged": True, "text": "60%"}]}}}
    assert status(f"The cap is 60% (§3.1) [{POL}].", withheld) != V


# ---------------------------------------------------------------- unusable evidence

def test_unknown_failed_or_unmatched_hash_is_not_verifiable():
    claim = claims.extract("44.3%")[0]
    assert rc.check(claim, ["gsql-20991231T000000Z-000000"], EVIDENCE).status == NV
    failed = {GRADE: {"tool": "gsql", "ok": False, "error": "refused"}}
    assert rc.check(claim, [GRADE], failed).status == NV
    rebuilt_wrong = {GRADE: {**EVIDENCE[GRADE], "hash_ok": False}}
    assert rc.check(claim, [GRADE], rebuilt_wrong, "grade E").status == NV
    assert rc.check(claim, [], EVIDENCE).status == NV


def test_any_one_cited_id_verifying_is_enough():
    claim = claims.extract("44.3%")[0]
    assert rc.check(claim, [TERM, GRADE], EVIDENCE, "grade E").evidence_id == GRADE


def test_number_cited_to_the_wrong_query_fails():
    assert status(f"Small business has the highest rate, 33.4% [{GRADE}].") != V


def test_meaningless_ratio_of_an_average_to_a_count_is_not_a_candidate():
    # avg_amt / n in the 60-month row is 0.1846: it must not verify a claimed 18.5-point gap
    assert status(f"60-month loans charged off 18.5 points more [{TERM}].") != V
    assert status(f"Of 60-month loans, 54.8% had finished [{TERM}].") == V
