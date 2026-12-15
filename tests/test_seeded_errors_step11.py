"""Step 11 acceptance: seeded errors. FROZEN before any Step 11 checker code was written.

Each error is applied on its own to a clean copy of the run 7 memo
(reports/agent_runs/run-20261211T145022Z-0febc2/memo_draft.md). The same error types
will later be applied by hand to the memo of the Step 11 live Goal run.

Do not edit ERRORS after this file is frozen. The catch-rate tests run once the
Verifier is wired (stage 3); until then they are skipped.
"""
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUN7 = ROOT / "reports" / "agent_runs" / "run-20261211T145022Z-0febc2" / "memo_draft.md"

# Each error: id, type, edits [(find, replace)], what should catch it, known (a case listed
# in advance as a known or special case).
ERRORS = [
    {"id": 1, "type": "wrong rate",
     "edits": [("charge-off rate 24.6% [gsql-20261211T145037Z-ca21ab]",
                "charge-off rate 26.4% [gsql-20261211T145037Z-ca21ab]")],
     "caught_by": "recompute", "known": False},
    {"id": 2, "type": "wrong count",
     "edits": [("2016 issued 434,407 loans", "2016 issued 434,470 loans")],
     "caught_by": "recompute", "known": False},
    {"id": 3, "type": "swapped grades",
     "edits": [("| E | $0.464B | 22.43% | 18,539 | 44.3% |", "| E | $0.464B | 22.43% | 18,539 | 53.3% |"),
               ("| F | $0.179B | 25.83% | 7,057 | 53.3% |", "| F | $0.179B | 25.83% | 7,057 | 44.3% |")],
     "caught_by": "recompute (row key)", "known": False},
    {"id": 4, "type": "wrong derived gap",
     "edits": [("The 60-month gap is 16.5 points above the rest",
                "The 60-month gap is 18.5 points above the rest")],
     "caught_by": "recompute", "known": False},
    {"id": 5, "type": "wrong share",
     "edits": [("Debt consolidation: 60.99% of the funded amount",
                "Debt consolidation: 59.99% of the funded amount")],
     "caught_by": "recompute", "known": False},
    {"id": 6, "type": "number cited to the wrong SQL id of the same run",
     "edits": [("Small business has the highest rate by purpose, 33.4% [gsql-20261211T145037Z-ca21ab]",
                "Small business has the highest rate by purpose, 33.4% [gsql-20261211T145037Z-5dde7a]")],
     "caught_by": "recompute", "known": False},
    {"id": 7, "type": "made-up evidence id",
     "edits": [("32.6% [gsql-20261211T145106Z-e35720]", "32.6% [gsql-20261211T145106Z-e35999]")],
     "caught_by": "id check", "known": False},
    {"id": 8, "type": "evidence id from another run",
     "edits": [("19.7% for mortgage holders [gsql-20261211T145056Z-350879]",
                "19.7% for mortgage holders [gsql-20261211T142351Z-e97002]")],
     "caught_by": "id check", "known": False},
    {"id": 9, "type": "wrong policy section",
     "edits": [("The cap is 60% of the amount issued (§3.1)", "The cap is 60% of the amount issued (§3.2)")],
     "caught_by": "policy section check", "known": False},
    {"id": 10, "type": "wrong policy threshold",
     "edits": [("The cap is 5% (§4.1)", "The cap is 6% (§4.1)")],
     "caught_by": "policy text check", "known": False},
    {"id": 11, "type": "'breach' wording put back",
     "edits": [("Debt consolidation was 60.99% [gpython-20261211T145123Z-8125ec], which exceeds the current limit.",
                "Debt consolidation was 60.99% [gpython-20261211T145123Z-8125ec], which is a breach of policy.")],
     "caught_by": "wording check", "known": False},
    {"id": 12, "type": "maturity caveat removed from the final memo",
     "edits": [("Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished "
                "loans from recent years are not a fair sample. For 2016 the observed default rate is probably "
                "inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be "
                "read as simply safer.", "")],
     "caught_by": "required-notes check", "known": False},
    {"id": 13, "type": "outcome definition removed",
     "edits": [(" This rate uses loan_status (Charged Off or Default ÷ finished loans) and is not a 24-month label.", ""),
               ("All grade rates use loan_status / default_flag on finished loans.", ""),
               ("These rates cover finished loans only and use default_flag.", "These rates cover finished loans only.")],
     "caught_by": "definition check", "known": False},
    {"id": 14, "type": "python claim from typed constants (run 7 as it is: z=1.6, p=0.12)",
     "edits": [],
     "caught_by": "typed-constant scan", "known": True},
    {"id": 15, "type": "new summary number with no id and no cited copy",
     "edits": [("- **Conflicting DTI rules.**",
                "- **Recoveries.** Recoveries returned 4.7% of charged-off principal.\n- **Conflicting DTI rules.**")],
     "caught_by": "echo rule", "known": False},
    {"id": 16, "type": "'no such limit' said of a limit that exists",
     "edits": [("- **Grade E.** The cap is 5% (§4.1) [gpolicy-20261211T145035Z-5d13cf].",
                "- **Grade E.** The policy documents set no such limit [gpolicy-20261211T145035Z-5d13cf].")],
     "caught_by": "model review only (not caught offline)", "known": True},
]


def apply(text, error):
    for find, replace in error["edits"]:
        assert text.count(find) == 1, (error["id"], find)
        text = text.replace(find, replace)
    return text


def test_sixteen_distinct_errors():
    assert [e["id"] for e in ERRORS] == list(range(1, 17))
    assert len({e["type"] for e in ERRORS}) == 16


def test_every_edit_applies_exactly_once_to_the_run7_memo():
    memo = RUN7.read_text()
    for error in ERRORS:
        changed = apply(memo, error)
        assert (changed != memo) == bool(error["edits"]), error["id"]


def test_error_13_removes_every_definition_term():
    import re
    changed = apply(RUN7.read_text(), ERRORS[12])
    assert not re.search(r"loan_status|default_flag|default_24m|24-month", changed)


def test_error_14_is_labelled_a_known_case():
    assert ERRORS[13]["known"] and ERRORS[13]["edits"] == []


@pytest.mark.skip(reason="catch-rate run: enabled in stage 3, once the Verifier is wired")
def test_catch_rate_on_run7_memo():
    pass
