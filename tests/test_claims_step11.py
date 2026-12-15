"""Step 11 claim extraction: units, number claims and the evidence ids that cover them. No model."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import claims  # noqa: E402
import rules  # noqa: E402

RUN7 = ROOT / "reports" / "agent_runs" / "run-20261211T145022Z-0febc2" / "memo_draft.md"
SQL_A = "gsql-20261211T145037Z-5dde7a"
SQL_B = "gsql-20261211T145037Z-b081dc"
PY = "gpython-20261211T145123Z-8125ec"
POL = "gpolicy-20261211T145035Z-f4653e"


def shown(unit):
    return [c.shown for c in unit.claims]


def find(units, fragment):
    found = [u for u in units if fragment in u.text]
    assert len(found) == 1, (fragment, [u.text for u in found])
    return found[0]


# ---------------------------------------------------------------- numbers that are not claims

def test_labels_are_not_claims():
    text = ("In 2016 and 2018Q4, §5.1–5.3 of credit_policy.md, 36-month and 60-month loans, "
            "default_24m, Step 4, s3 and model v2, p < 1e-200.")
    assert claims.extract(text) == []


def test_years_followed_by_a_comma_are_not_claims():
    assert claims.extract("higher than 2014, 2015 and 2018.") == []


def test_band_edges_and_status_labels_are_not_claims():
    assert claims.extract("the under-$40k band, the 30+ band and the 660–679 band") == []
    assert [c.shown for c in claims.extract("Late (31–120 days): 4,546")] == ["4,546"]


def test_small_group_rule_is_not_a_claim():
    assert claims.extract("One purpose group with fewer than 10 loans was dropped.") == []


def test_bare_whole_numbers_are_claims_only_in_policy_statements():
    assert claims.extract("loans in band 3") == []
    assert [c.shown for c in claims.extract("reviewed at 120 days", policy=True)] == ["120"]


def test_count_noun_makes_a_small_number_a_claim():
    assert [(c.shown, c.kind) for c in claims.extract("38 loans with null DTI")] == [("38", "count")]


# ---------------------------------------------------------------- kinds, scale, approx, threshold

def test_kinds_and_values():
    got = {c.shown: (c.kind, c.value, c.decimals, c.scale)
           for c in claims.extract("$1.014B funded, 24.6%, 16.5 points, 434,407 loans, z=−92.3, 2.27×")}
    assert got == {"$1.014B": ("money", 1.014, 3, 1e9), "24.6%": ("percent", 24.6, 1, 1.0),
                   "16.5 points": ("pp", 16.5, 1, 1.0), "434,407": ("count", 434407.0, 0, 1.0),
                   "−92.3": ("value", -92.3, 1, 1.0), "2.27×": ("times", 2.27, 2, 1.0)}


def test_approx_and_threshold_are_marked():
    found = claims.extract("about 23.3% of loans; 60.99% of the amount against a 60% cap; "
                           "below the 90% early-warning level")
    marks = {c.shown: (c.approx, c.threshold) for c in found}
    assert marks == {"23.3%": (True, False), "60.99%": (False, False), "60%": (False, True),
                     "90%": (False, True)}


# ---------------------------------------------------------------- evidence ids: own, item, parent, lead

def test_continuation_sentence_takes_the_ids_of_its_bullet():
    units = claims.parse(f"- The minimum is $1,000. Loans above $35,000 need a reviewer (§5.3) [{POL}].")
    first = find(units, "The minimum")
    assert (first.ids, first.id_source, first.policy) == ([POL], "item", True)


def test_nested_bullet_takes_its_parents_ids():
    draft = f"- **Purpose** [{SQL_A}]:\n  - Debt consolidation 24.6%.\n    - Car 17.3%.\n- Other 1.1%."
    units = claims.parse(draft)
    assert (find(units, "Debt").ids, find(units, "Debt").id_source) == ([SQL_A], "parent")
    assert (find(units, "Car").ids, find(units, "Car").id_source) == ([SQL_A], "parent")
    assert find(units, "Other").id_source == "none"   # a sibling does not inherit a sibling's ids


def test_own_ids_win_over_inherited_ones():
    units = claims.parse(f"- **Term** [{SQL_A}]:\n  - 60-month 36.4% [{SQL_B}].")
    assert find(units, "36.4%").ids == [SQL_B]


def test_list_lead_needs_a_label_shape():
    units = claims.parse(f"Plain sentence with an id [{SQL_A}].\n- 24.6% here.")
    assert find(units, "24.6%").id_source == "none"


def test_table_takes_the_line_above_even_across_a_blank_line():
    draft = f"**By grade.**\n\n[{SQL_A}]\n\n| Grade | Rate |\n|---|---|\n| A | 7.2% |\n| B | 16.1% |"
    rows = [u for u in claims.parse(draft) if u.kind == "row"]
    assert [(u.row_key, u.ids, u.id_source, shown(u)) for u in rows] == [
        ("A", [SQL_A], "lead", ["7.2%"]), ("B", [SQL_A], "lead", ["16.1%"])]


def test_row_key_is_not_a_claim():
    draft = f"[{PY}]\n\n| Band | z |\n|---|---|\n| Income under $40k | 27.8 |"
    row = [u for u in claims.parse(draft) if u.kind == "row"][0]
    assert (row.row_key, shown(row)) == ("Income under $40k", ["27.8"])


def test_questions():
    units = claims.parse("## Open questions\n\n1. Which cap governs, 40% or 45%?\n2. These are DTI above 35%.")
    assert all(u.question for u in units if u.claims)
    assert claims.parse("Is 40% the cap?")[0].question


def test_fixed_wording_is_removed():
    draft = "Answer.\n\n---\n" + rules.POLICY_DATE_NOTE + "\n\n" + rules.MATURITY_CAVEAT
    assert all(not u.claims for u in claims.parse(draft))


# ---------------------------------------------------------------- the run 7 memo (Step 10 false-alarm causes)

def test_run7_memo_causes_of_step10_false_alarms():
    units = claims.parse(RUN7.read_text())
    # list markers and open questions
    assert all(u.question for u in units if u.heading.lower().startswith("open questions"))
    # continuation sentence in a cited bullet (Step 10 flag #4)
    assert find(units, "The minimum is $1,000 and the maximum").id_source == "item"
    # status label: only the count is a claim
    assert shown(find(units, "Late (31")) == ["4,546"]
    # table under an id-only line
    grade_rows = [u for u in units if u.kind == "row" and u.row_key in "ABCDEFG"]
    assert len(grade_rows) == 7 and all(u.ids == [SQL_A] and u.id_source == "lead" for u in grade_rows)
    # the policy date note appended by code is not read
    assert not any("1 December 2026" in u.text for u in units)


def test_run7_memo_units_with_claims_and_no_evidence():
    units = claims.parse(RUN7.read_text())
    uncovered = [u.text for u in units if u.claims and not u.ids and not u.question]
    assert uncovered == [
        "The DTI bands used here cannot show how many loans exceed 35%, 40% or 45%.",
        "38 loans with null DTI are in no DTI band.",
        "The overall 23.3% is a division of the status counts.",
    ]
