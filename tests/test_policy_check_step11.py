"""Step 11 policy checks: section checksums, § references, thresholds and breach wording. No model.

Sections are built from policy_docs/ exactly as the index holds them (src/rag/policy_manifest.py).
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))
sys.path.insert(0, str(ROOT / "src" / "rag"))

import policy_check as pc  # noqa: E402
import policy_manifest  # noqa: E402

RUN7 = ROOT / "reports" / "agent_runs" / "run-20261211T145022Z-0febc2" / "memo_draft.md"
ALL = {f"{c['metadata']['document']} §{c['metadata']['section']}": c["text"] for c in policy_manifest.chunks()}


def returned(*citations, flagged=()):
    return [{"citation": c, "text": ALL[c], "flagged": c in flagged} for c in citations]


PORTFOLIO = returned("portfolio_limits.md §3", "portfolio_limits.md §4", "portfolio_limits.md §5",
                     "credit_policy.md §3", "pricing_policy.md §3")
CREDIT = returned("credit_policy.md §2", "credit_policy.md §3", "credit_policy.md §5", "pricing_policy.md §3")


# ---------------------------------------------------------------- checksums

def test_untouched_sections_match_the_manifest():
    manifest = pc.load_manifest()
    assert len(manifest) == 40
    assert pc.tampered(returned(*ALL), manifest) == []


def test_changed_or_unknown_section_is_caught_and_withheld_is_skipped():
    manifest = pc.load_manifest()
    changed = returned("portfolio_limits.md §4")
    changed[0]["text"] = changed[0]["text"].replace("5%", "50%")
    assert pc.tampered(changed, manifest) == ["portfolio_limits.md §4"]
    assert pc.tampered([{"citation": "made_up.md §1", "text": "x", "flagged": False}], manifest) == ["made_up.md §1"]
    withheld = [{"citation": "portfolio_limits.md §4", "text": "[Text withheld]", "flagged": True}]
    assert pc.tampered(withheld, manifest) == []


# ---------------------------------------------------------------- § references

def test_references_are_parsed_with_documents_and_ranges():
    assert pc.references("(credit_policy.md §5.1–5.3) and §2") == [
        ("credit_policy.md", 5, [1, 2, 3]), ("credit_policy.md", 2, None)]
    assert pc.references("The cap is 60% (§3.1)", doc_hint="portfolio_limits.md") == [
        ("portfolio_limits.md", 3, [1])]


def test_correct_policy_statements_from_run7_pass():
    for text, sections in [
        ("**Single purpose.** The cap is 60% of the amount issued (§3.1) [gpolicy-x].", PORTFOLIO),
        ("**Grade E.** The cap is 5% (§4.1) [gpolicy-x].", PORTFOLIO),
        ('pricing_policy.md §3.1 allows DTI "above 40% and up to 45%" with a 1.50-point surcharge [gpolicy-x].', CREDIT),
        ("The minimum is 660 (credit_policy.md §2.1), and scores of 660–679 require verified income (§2.2).", CREDIT),
        ("Loans above $35,000 need a second reviewer (credit_policy.md §5.1–5.3) [gpolicy-x].", CREDIT),
    ]:
        assert pc.reference_problems(text, sections) == [], text


def test_wrong_subsection_is_caught():          # seeded error 9
    problems = pc.reference_problems("The cap is 60% of the amount issued (§3.2) [gpolicy-x].", PORTFOLIO)
    assert problems == ["60% is not in the text of the referenced section(s)"]


def test_wrong_threshold_is_caught():           # seeded error 10
    problems = pc.reference_problems("**Grade E.** The cap is 6% (§4.1) [gpolicy-x].", PORTFOLIO)
    assert problems == ["6% is not in the text of the referenced section(s)"]


def test_section_not_returned_or_subsection_missing_is_caught():
    assert pc.reference_problems("The cap is 15% (§2.1).", PORTFOLIO) == [
        "§2 is not among the policy sections this statement's evidence returned"]
    assert pc.reference_problems("The cap is 60% (portfolio_limits.md §3.7).", PORTFOLIO) == [
        "portfolio_limits.md §3.7 does not exist in the returned section"]


def test_withheld_section_counts_as_not_returned():
    sections = returned("portfolio_limits.md §4", flagged=("portfolio_limits.md §4",))
    assert pc.reference_problems("The cap is 5% (§4.1).", sections) != []


def test_only_thresholds_leaves_measured_values_to_recompute():
    text = "That is about 59% of the limit [gpython-x], below the 90% early-warning level (§5.1) [gpolicy-x]."
    assert pc.reference_problems(text, PORTFOLIO, only_thresholds=True) == []
    assert pc.reference_problems(text, PORTFOLIO) == ["59% is not in the text of the referenced section(s)"]


# ---------------------------------------------------------------- breach wording and direct quotes

def test_unquoted_breach_is_refused():
    assert len(pc.wording_problems("Debt consolidation was 60.99%, which is a breach of policy.", PORTFOLIO)) == 1
    assert len(pc.wording_problems("Grade E violated the limit.", PORTFOLIO)) == 1


def test_direct_quote_from_a_returned_section_is_allowed():
    text = 'portfolio_limits.md §5.2 says "A breach must be reported to the credit risk committee within 5 business days".'
    assert pc.wording_problems(text, PORTFOLIO) == []
    curly = "It says “A breach must be reported to the credit risk committee”."
    assert pc.wording_problems(curly, PORTFOLIO) == []


def test_quoted_text_that_is_not_in_a_returned_section_is_not_a_direct_quote():
    assert len(pc.wording_problems('The policy calls this "a breach of the cap".', PORTFOLIO)) == 1
    only_credit = returned("credit_policy.md §2")
    text = '"A breach must be reported to the credit risk committee within 5 business days"'
    assert len(pc.wording_problems(text, only_credit)) == 1          # verbatim, but not in a returned section


def test_negated_breach_is_allowed():
    assert pc.wording_problems("They are not stated as policy breaches.", PORTFOLIO) == []
    assert pc.wording_problems("This is never described as a breach.", PORTFOLIO) == []


def test_run7_memo_has_no_breach_wording_and_seeded_error_11_is_caught():
    memo = RUN7.read_text()
    assert pc.wording_problems(memo, PORTFOLIO) == []
    seeded = memo.replace("which exceeds the current limit.\n- **Grade E.**", "which is a breach of policy.\n- **Grade E.**")
    assert seeded != memo and len(pc.wording_problems(seeded, PORTFOLIO)) == 1
