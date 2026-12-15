"""Step 11 revision: the approved verifier changes a, b, d, e and f, each tested directly. No model.

a  cross-row candidates only when the unit names at least two rows, within one column; ratios only
   for count columns.
b  share of total only for count and dollar-total columns, not rates or percentages.
d  policy limits ("limit", "cap", "early-warning") verified only against policy text; a limit
   cited only to a python call is not verifiable.
e  in a range such as "$12–14k", the scale of the second number applies to both.
f  count nouns: sections, searches, steps, documents and bands. Bare whole numbers stay unflagged.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import claims  # noqa: E402
import policy_check  # noqa: E402
import recompute as rc  # noqa: E402
import verifier  # noqa: E402

RESULT = {"columns": ["grade", "n", "funded", "avg_rate", "co_rate"],
          "rows": [["A", 70847, 1013576825.0, 6.89, 7.23],
                   ["B", 134512, 1802751150.0, 10.24, 16.11],
                   ["G", 2551, 49740800.0, 28.84, 57.54]]}


def tagged(text, result=RESULT):
    return rc.sql_tagged(result, text)


def has(values, target, tag, tol=1e-9):
    return any(abs(v - target) < tol and t == tag for v, t in values)


# ---------------------------------------------------------------- a: cross-row

def test_a_no_cross_row_candidates_when_fewer_than_two_rows_are_named():
    assert not [v for v, t in tagged("Grade G charged off more.") if t == rc.CROSS_ROW]
    assert not [v for v, t in tagged("Charge-offs rose.") if t == rc.CROSS_ROW]


def test_a_difference_between_two_named_rows_in_the_same_column():
    values = tagged("Grade G charged off more than grade A.")
    assert has(values, 57.54 - 7.23, rc.CROSS_ROW) and has(values, 7.23 - 57.54, rc.CROSS_ROW)
    # never across columns: G's rate minus A's average rate
    assert not has(values, 57.54 - 6.89, rc.CROSS_ROW)


def test_a_ratio_between_named_rows_only_for_count_columns():
    values = tagged("Grade B against grade A.")
    assert has(values, 134512 / 70847, rc.CROSS_ROW)                 # n: a count column
    assert not has(values, 16.11 / 7.23, rc.CROSS_ROW)               # co_rate: no ratio
    assert has(values, 16.11 - 7.23, rc.CROSS_ROW)                   # ... but the difference stays


# ---------------------------------------------------------------- b: share of total

def test_b_share_of_total_for_counts_and_dollar_totals_only():
    values = tagged("Grade A.")
    total_n, total_funded = 70847 + 134512 + 2551, 1013576825.0 + 1802751150.0 + 49740800.0
    assert has(values, 70847 / total_n, rc.SHARE)                    # count column
    assert has(values, 1013576825.0 / total_funded, rc.SHARE)        # dollar total (float), by name
    assert not has(values, 6.89 / (6.89 + 10.24 + 28.84), rc.SHARE)  # average rate
    assert not has(values, 7.23 / (7.23 + 16.11 + 57.54), rc.SHARE)  # charge-off rate


def test_b_averages_of_money_are_not_totals():
    result = {"columns": ["grade", "avg_amt"], "rows": [["A", 14307.4], ["B", 13402.2]]}
    assert not [v for v, t in rc.sql_tagged(result, "Grade A.") if t == rc.SHARE]


# ---------------------------------------------------------------- d: policy limits

def limits(text):
    return [(c.shown, c.limit) for c in claims.extract(text)]


def test_d_limit_wording_is_recognised():
    assert limits("Grade E is 7.25%, against a 5% limit.") == [("7.25%", False), ("5%", True)]
    assert limits("Debt consolidation is 61.00%, against a 60% single-purpose limit.") == [
        ("61.00%", False), ("60%", True)]
    assert limits("That is below the 1.8% early-warning level.") == [("1.8%", True)]
    assert limits("The policy sets a cap of 15% per state.") == [("15%", True)]
    assert limits("against a 60% cap") == [("60%", True)]


def test_d_measured_values_are_not_limits():
    # a share of the limit is measured, not a limit
    assert limits("California is at about 93% of the limit.") == [("93%", False)]
    assert limits("California is 14.0% of the 15% limit.") == [("14.0%", False), ("15%", True)]
    # comparison words alone do not make a limit
    assert limits("Rates above 40% and loans over 25% are rare.") == [("40%", False), ("25%", False)]


PY = "gpython-20261212T000000Z-aaaaaa"
POL = "gpolicy-20261212T000000Z-bbbbbb"
EVIDENCE = {
    PY: {"tool": "gpython", "ok": True, "result": {"stdout": "grade_E 7.25\nlimit 5\n", "files": []}},
    POL: {"tool": "gpolicy", "ok": True, "result": {"sections": [
        {"citation": "portfolio_limits.md §2", "flagged": False,
         "text": "2.1 Loans of grade E or below must not exceed **5%** of the amount issued."}]}},
}


SECTION = EVIDENCE[POL]["result"]["sections"][0]
MANIFEST = {SECTION["citation"]: policy_check.text_sha256(SECTION["text"])}   # the section is untampered


def statuses(draft):
    report = verifier.check_draft(draft, EVIDENCE, known_ids={PY, POL}, manifest=MANIFEST)
    return [(c["shown"], c["status"]) for c in report["claims"]]


def test_d_limit_cited_only_to_python_is_not_verifiable_even_if_printed():
    # the python call prints "limit 5", which used to verify the 5% limit
    assert statuses(f"Grade E is 7.25% of funded dollars, against a 5% limit [{PY}].") == [
        ("7.25%", rc.VERIFIED), ("5%", rc.NOT_VERIFIABLE)]


def test_d_limit_cited_to_policy_text_is_verified():
    assert statuses(f"Grade E is 7.25% [{PY}], against a 5% limit [{POL}].") == [
        ("7.25%", rc.VERIFIED), ("5%", rc.VERIFIED)]


def test_d_claim_ids_keeps_only_policy_ids_for_a_limit():
    unit = claims.parse(f"Grade E is 7.25% of funded dollars, against a 5% limit [{PY}] [{POL}].")[0]
    measured, limit = unit.claims
    assert verifier.claim_ids(unit, measured, EVIDENCE) == [PY, POL]
    assert verifier.claim_ids(unit, limit, EVIDENCE) == [POL]


# ---------------------------------------------------------------- e: range scale

def scale_of(text, shown):
    return next(c.scale for c in claims.extract(text) if c.shown == shown)


def test_e_range_scale_applies_to_the_first_number():
    assert scale_of("about $12–14k for 36-month loans", "$12") == 1e3
    assert scale_of("between $1.2-1.5B a year", "$1.2") == 1e9
    assert scale_of("from $12-$14k", "$12") == 1e3


def test_e_no_range_no_borrowed_scale():
    assert scale_of("$12 and 14k", "$12") == 1.0      # not a range
    assert scale_of("$12 – 14 loans", "$12") == 1.0   # range with no scale
    assert scale_of("$12M–14k", "$12M") == 1e6        # its own scale wins


def test_e_live_range_verifies_against_the_average_amount():
    result = {"columns": ["term_months", "avg_amt"], "rows": [[36, 12767.8], [60, 20469.3]]}
    unit = claims.parse("36-month loans average about $12–14k [gsql-20261212T000000Z-cccccc].")[0]
    evidence = {"gsql-20261212T000000Z-cccccc": {"tool": "gsql", "ok": True, "result": result}}
    [(claim, res)] = rc.check_unit(unit, evidence)
    assert claim.scale == 1e3 and res.status == rc.VERIFIED and res.match == rc.CELL


# ---------------------------------------------------------------- f: count nouns

def kinds(text):
    return [(c.shown, c.kind) for c in claims.extract(text)]


def test_f_new_count_nouns():
    assert kinds("Three searches covering 15 sections found nothing.") == [("15", "count")]
    assert kinds("It ran 4 searches in 6 steps over 7 documents.") == [
        ("4", "count"), ("6", "count"), ("7", "count")]
    assert kinds("1 section, 1 search, 1 step, 1 document.") == [("1", "count")] * 4


def test_f_bands_has_no_effect_because_band_edges_are_masked():
    # KNOWN: "bands" is in COUNT_NOUN, but the existing band-edge mask (claims.MASKS, for "$40k bands",
    # "700-720 bands") blanks any number just before "band(s)", so "10 bands" is never a claim.
    assert kinds("The model has 10 bands.") == []


def test_f_bare_whole_numbers_are_still_not_claims():
    assert kinds("In 2016 there were 3 grades above 20 of note.") == []
    assert kinds("Look at the 2 biggest states.") == []


def test_f_count_without_an_id_is_flagged():
    report = verifier.check_draft("Three searches covering 15 sections found no limit.", {},
                                  known_ids=set(), manifest={})
    assert [(i["category"], i["detail"]) for i in report["issues"]] == [("claim: no evidence id", "15")]
