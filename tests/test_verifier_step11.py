"""Step 11: the claim-level Verifier (verifier.check_draft). No model, no live run."""
import copy
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import evidence_store  # noqa: E402
import policy_check  # noqa: E402
import rules  # noqa: E402
import verifier  # noqa: E402

RUN7 = ROOT / "reports" / "agent_runs" / "run-20261211T145022Z-0febc2"
EVIDENCE = evidence_store.load(RUN7 / "evidence.json")
MEMO = (RUN7 / "memo_draft.md").read_text()
MANIFEST = policy_check.load_manifest()
KNOWN = evidence_store.known_ids()

SQL = "gsql-20261211T145037Z-5dde7a"       # 2016 by grade
TERM = "gsql-20261211T145037Z-b081dc"      # 2016 by term
POL = "gpolicy-20261211T145035Z-5d13cf"    # portfolio_limits §4 among others
PY = "gpython-20261211T145123Z-8125ec"


def check(draft, evidence=EVIDENCE):
    return verifier.check_draft(draft, evidence, KNOWN, MANIFEST)


def issues(report, category=None):
    return [(i["category"], i["detail"]) for i in report["issues"]
            if category is None or i["category"].startswith(category)]


# ---------------------------------------------------------------- run 7's memo as it is

def test_run7_memo_every_claim_gets_a_status():
    report = check(MEMO)
    assert len(report["claims"]) == 140
    # Before change d: verified 133, not recomputable 1 (no "not verifiable"). Change d checks policy
    # limits only against policy sections; line 10 "60% cap" and line 11 "5% cap" cite only the python
    # call, so both are now not verifiable (60% had matched "debt_cons 60.99" in its stdout).
    assert report["claim_counts"] == {"verified": 132, "verified (echo)": 4, "mismatch": 1,
                                      "not verifiable": 2, "no evidence id": 1}


def test_run7_memo_false_alarms_are_the_three_known_cases():
    # 23.3% (line 7) is cited to the status counts and needs (68,242 + 10) / 293,105: writer arithmetic
    # 60% and 5% (lines 10, 11) are policy caps cited only to the python call (change d: not verifiable;
    #   before it, 5% was not recomputable and 60% verified by chance against the printed 60.99)
    # 38 (line 141) has no evidence id and is not stated elsewhere
    assert issues(check(MEMO), "claim") == [("claim: mismatch", "23.3%"), ("claim: not verifiable", "60%"),
                                            ("claim: not verifiable", "5%"), ("claim: no evidence id", "38")]


def test_run7_memo_python_call_is_flagged_for_typed_constants():
    assert issues(check(MEMO), "python") == [("python: typed constants", PY)]


def test_run7_memo_has_no_policy_note_id_or_definition_issue():
    report = check(MEMO)
    assert not issues(report, "policy") and not issues(report, "id") and not issues(report, "note")
    assert not issues(report, "definition")


# ---------------------------------------------------------------- echo rule

def test_a_summary_number_without_an_id_echoes_a_verified_figure():
    draft = f"Grade A finished loans: 48,955 [{SQL}].\n\nIn short, 48,955 grade A loans finished."
    rows = check(draft)["claims"]
    assert [r["status"] for r in rows] == ["verified", "verified (echo)"]


def test_an_echo_may_round_a_more_precise_figure_but_not_the_other_way():
    draft = f"The cap is 5% [{POL}].\n\nRecoveries returned 4.7% of principal."
    assert [r["status"] for r in check(draft)["claims"]][-1] == "no evidence id"


def test_a_number_with_no_id_and_no_echo_is_reported():
    assert issues(check("Recoveries returned 4.7% of principal.")) == [("claim: no evidence id", "4.7%")]


# ---------------------------------------------------------------- id checks

def test_unknown_id_and_id_from_another_run():
    draft = ("Rate 7.2% [gsql-20261211T145037Z-000000]. "
             "Rate 19.7% [gsql-20261211T142351Z-e97002].")
    found = issues(check(draft), "id")
    assert ("id: unknown", "gsql-20261211T145037Z-000000") in found
    assert ("id: from another run", "gsql-20261211T142351Z-e97002") in found


def test_failed_call_and_hash_mismatch_are_not_evidence():
    evidence = copy.deepcopy(EVIDENCE)
    evidence[SQL]["hash_ok"] = False
    report = check(f"Grade A: 7.2% [{SQL}]. Again [gsql-20261211T145056Z-14b368] 5.0%.", evidence)
    assert ("id: hash differs", SQL) in issues(report) and ("id: failed call", "gsql-20261211T145056Z-14b368") \
        in issues(report)
    assert {r["status"] for r in report["claims"]} == {"not verifiable"}


# ---------------------------------------------------------------- notes and definition

def test_maturity_caveat_is_required_for_2016_to_2018():
    report = check(f"In 2016 grade A finished 48,955 loans [{SQL}].")
    assert ("note missing", "maturity caveat") in issues(report)
    assert ("note missing", "maturity caveat") not in issues(check(
        f"In 2016 grade A finished 48,955 loans [{SQL}].\n\n{rules.MATURITY_CAVEAT}"))


def test_policy_date_note_is_required_with_policy_evidence():
    draft = f"The grade E cap is 5% (portfolio_limits.md §4.1) [{POL}]."
    assert ("note missing", "policy date note") in issues(check(draft))
    assert not issues(check(draft + "\n\n" + rules.POLICY_DATE_NOTE), "note")


def test_rate_needs_its_definition():
    assert ("definition missing", "outcome definition") in issues(check(f"The charge-off rate was 7.2% [{SQL}]."))
    assert not issues(check(f"The charge-off rate (default_flag) was 7.2% [{SQL}]."), "definition")


# ---------------------------------------------------------------- policy: manifest, references, wording

def test_section_text_that_differs_from_the_manifest_is_treated_as_unread():
    evidence = copy.deepcopy(EVIDENCE)
    for s in evidence[POL]["result"]["sections"]:
        if s["citation"] == "portfolio_limits.md §4":
            s["text"] = s["text"].replace("5%", "9%")
    draft = f"The grade E cap is 9% (portfolio_limits.md §4.1) [{POL}].\n\n{rules.POLICY_DATE_NOTE}"
    report = check(draft, evidence)
    assert ("policy: text differs from manifest", "portfolio_limits.md §4") in issues(report)
    assert "not recomputable" in {r["status"] for r in report["claims"]}
    assert issues(report, "policy: reference")


def test_threshold_must_be_in_the_referenced_subsection():
    good = f"The grade E cap is 5% (portfolio_limits.md §4.1) [{POL}]."
    bad = f"The grade E cap is 6% (portfolio_limits.md §4.1) [{POL}]."
    assert not issues(check(good), "policy")
    assert issues(check(bad), "policy: reference")


def test_breach_wording_is_reported():
    draft = f"Grade E was 7.25% [{PY}], which is a breach of policy."
    assert issues(check(draft), "policy: wording")


def test_known_false_pass_negation_before_breach():
    # Known limit of the negation allowance: "not" within five words before the word lets it through,
    # even when the sentence still asserts a breach.
    assert policy_check.wording_problems("Grade E not only exceeds the limit, it breached it.", []) == []


# ---------------------------------------------------------------- verify() keeps the Step 10 report

def test_verify_report_has_step10_fields_and_claims():
    class Ctx:
        evidence = EVIDENCE

        def trace(self, *a, **k):
            pass

    report = verifier.verify(Ctx(), MEMO, use_model=False)
    for key in ("id_checks", "ids_failing", "numbers_without_evidence_id", "rate_definition_stated",
                "claims", "claim_counts", "issues", "model_review", "passed"):
        assert key in report
    assert not report["passed"]
