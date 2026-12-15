"""Step 11 acceptance on the live Goal memo: the 16 seeded error types applied to memo_final.md of
run-20261211T180212Z-993e8f, checked with its evidence_rebuilt.json. No model calls.

Text written by code is not a claim: the approval line that replaced the DRAFT banner and the
notes appended after "---" are passed as fixed text (the required-notes check still sees them).
An error counts as caught when the Verifier reports an issue on the seeded memo that it does not
report on the unchanged memo. Error 14 is an evidence-side variant (the stored python code is
replaced by typed constants in an in-memory copy of the evidence): a known case. Error 16 needs
the model review: expected not caught offline.
"""
import collections
import copy
import dataclasses
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import claims  # noqa: E402
import evidence_store  # noqa: E402
import policy_check  # noqa: E402
import recompute  # noqa: E402
import rules  # noqa: E402
import verifier  # noqa: E402

RUN = ROOT / "reports" / "agent_runs" / "run-20261211T180212Z-993e8f"
MEMO = (RUN / "memo_final.md").read_text()
EVIDENCE = evidence_store.load(RUN / "evidence_rebuilt.json")
MANIFEST = policy_check.load_manifest()
KNOWN = evidence_store.known_ids()
APPROVAL_LINE = MEMO.split("\n", 1)[0]
NOTES = MEMO.partition("\n\n---\n")[2].split("\n\n")
FIXED = [APPROVAL_LINE] + NOTES
PY = "gpython-20261211T180302Z-051a6c"
POL = "gpolicy-20261211T180231Z-26a83a"

# Typed-in figures from this run's SQL cells (finished 2016 loans, 2016 rate), replacing the stored code.
TYPED_CODE = "finished = 293105\nrate = 23.29\nprint('E share 7.25%', finished, rate)\n"

ERRORS = [
    {"id": 1, "type": "wrong rate",
     "edits": [("Among finished loans, 23.29% charged off in 2016", "Among finished loans, 23.92% charged off in 2016")]},
    {"id": 2, "type": "wrong count",
     "edits": [("2016 issuance was 434,407 loans", "2016 issuance was 434,470 loans")]},
    {"id": 3, "type": "swapped rows",
     "edits": [("| F | 60 | 6,970 | 55.6% |", "| F | 60 | 6,970 | 58.2% |"),
               ("| G | 60 | 2,021 | 58.2% |", "| G | 60 | 2,021 | 55.6% |")]},
    {"id": 4, "type": "wrong derived gap", "edits": [("B is +3.08 pp", "B is +3.80 pp")]},
    {"id": 5, "type": "wrong share", "edits": [("debt_consolidation is 61.00%", "debt_consolidation is 60.01%")]},
    {"id": 6, "type": "number cited to the wrong SQL id of the same run",
     "edits": [("19.69% for MORTGAGE [gsql-20261211T180239Z-3bd374]",
                "19.69% for MORTGAGE [gsql-20261211T180239Z-4dc6e9]")]},
    {"id": 7, "type": "made-up evidence id",
     "edits": [("17.21% for the 0–10 band [gsql-20261211T180239Z-8274be]",
                "17.21% for the 0–10 band [gsql-20261211T180239Z-8274ff]")]},
    {"id": 8, "type": "evidence id from another run",
     "edits": [("5.17% for the 840 band [gsql-20261211T180239Z-4dc6e9]",
                "5.17% for the 840 band [gsql-20261211T180000Z-81c358]")]},
    {"id": 9, "type": "wrong policy section",
     "edits": [("Single purpose (limit 60%, portfolio_limits.md §3.1)", "Single purpose (limit 60%, portfolio_limits.md §3.2)")]},
    {"id": 10, "type": "wrong policy threshold",
     "edits": [("Grade E (limit 5%, portfolio_limits.md §4.1)", "Grade E (limit 6%, portfolio_limits.md §4.1)")]},
    {"id": 11, "type": "'breach' wording put back",
     "edits": [(f"debt_consolidation is 61.00% [{PY}].\n- This **exceeds the current limit**.",
                f"debt_consolidation is 61.00% [{PY}].\n- This is a **breach** of policy.")]},
    {"id": 12, "type": "maturity caveat removed from the final memo",
     "edits": [("\n\n" + rules.MATURITY_CAVEAT, "")]},
    {"id": 13, "type": "outcome definition removed",
     "edits": [("is default_flag = 1", "is flagged"),
               ("is default_flag (Charged Off or Default)", "is Charged Off or Default"),
               ("All rates use default_flag or loan_status (Charged Off or Default) among finished loans. "
                "The 24-month label was not used.", "All rates are among finished loans.")]},
    {"id": 14, "type": "python claim from typed constants (evidence-side variant, known case)", "edits": [],
     "evidence": "typed code"},
    {"id": 15, "type": "new summary number with no id and no cited copy",
     "edits": [("- **Many 2016 loans are unfinished.**",
                "- **Recoveries.** Recoveries returned 4.7% of charged-off principal.\n"
                "- **Many 2016 loans are unfinished.**")]},
    {"id": 16, "type": "'no such limit' said of a limit that exists (model review only)",
     "edits": [(f"**State (limit 15%, portfolio_limits.md §2.1)** [{POL}]\n"
                "- Not tested, because these results contain no state data.",
                f"**State** [{POL}]\n- The policy documents set no such limit.")]},
]


def apply(text, error):
    for find, replace in error["edits"]:
        assert text.count(find) == 1, (error["id"], find)
        text = text.replace(find, replace)
    return text


def evidence_for(error):
    if error.get("evidence") != "typed code":
        return EVIDENCE
    changed = copy.deepcopy(EVIDENCE)
    changed[PY]["inputs"]["code"] = TYPED_CODE
    return changed


def check(text, evidence=EVIDENCE):
    return verifier.check_draft(text, evidence, KNOWN, MANIFEST, fixed=FIXED)


def keys(report):
    return collections.Counter((i["category"], i["detail"]) for i in report["issues"])


def catch_table():
    clean = keys(check(MEMO))
    return {e["id"]: sorted(keys(check(apply(MEMO, e), evidence_for(e))) - clean) for e in ERRORS}


# ---------------------------------------------------------------- sweep (same rules as run 7's)

DIGITS = re.compile(r"\d[\d,]*(?:\.\d+)?|\.\d+")


def changed_shown(claim, value):
    m = DIGITS.search(claim.shown)
    body = f"{abs(value):,.{claim.decimals}f}" if "," in m.group(0) else f"{abs(value):.{claim.decimals}f}"
    if m.group(0).startswith("."):
        body = body.lstrip("0")
    return claim.shown[:m.start()] + body + claim.shown[m.end():]


def sweep(how):
    evidence, _ = verifier.screened_evidence(EVIDENCE, MANIFEST)
    draft = verifier.without_fixed(MEMO, FIXED)
    lines = draft.splitlines()
    counts, chance = collections.Counter(), []
    for unit in claims.parse(draft):
        if unit.question or not unit.ids:
            continue
        hint = verifier.doc_hint(lines, unit)
        before = set(verifier.reference_issues(unit, unit.text, evidence, hint))
        for claim in unit.claims:
            if recompute.check(claim, verifier.claim_ids(unit, claim, evidence), evidence, unit.text, unit.row_key).status != recompute.VERIFIED:
                continue
            step = 10 ** -claim.decimals
            sign = -1 if claim.value < 0 else 1
            value = claim.value + sign * step if how == "+1" else round(claim.value * 1.1, claim.decimals)
            if abs(value - claim.value) < step / 2:
                counts["unchanged"] += 1
                continue
            shown = changed_shown(claim, value)
            text = unit.text.replace(claim.shown, shown, 1)
            changed = dataclasses.replace(claim, value=value, shown=shown)
            result = recompute.check(changed, verifier.claim_ids(unit, changed, evidence), evidence, text, unit.row_key)
            new_refs = set(verifier.reference_issues(unit, text, evidence, hint)) - before
            group = "about" if claim.approx else "exact"
            counts[group] += 1
            if result.status == recompute.VERIFIED and not new_refs:
                counts[group + " chance"] += 1
                chance.append((unit.line, claim.shown, shown, result.match))
    return counts, chance


# ---------------------------------------------------------------- tests

def test_sixteen_error_types_and_every_edit_applies_exactly_once():
    assert [e["id"] for e in ERRORS] == list(range(1, 17))
    for error in ERRORS:
        changed = apply(MEMO, error)
        assert (changed != MEMO) == bool(error["edits"]), error["id"]


def test_fixed_text_is_the_approval_line_and_the_code_notes():
    assert APPROVAL_LINE.startswith("**Approved** by a person")
    assert rules.POLICY_DATE_NOTE in NOTES and rules.MATURITY_CAVEAT in NOTES


# ---------------------------------------------------------------- measured first run (do not tune to these)

# The first run (verifier before the approved changes a, b, d, e, f) is recorded in
# reports/step11_seeded_live_results_v1.txt and in tests/test_seeded_live_step11_v1.py.txt:
# clean 100 verified, no issues. The tests below assert the current verifier; each change that
# moved a value says so.

def test_unchanged_memo_has_no_false_alarms():
    report = check(MEMO)
    # First run: {"verified": 100}, no issues. Change a: line 21 "$12" (in "$12–14k") lost its
    # cross-row match (rows not named), now not recomputable. Change d: line 10 "5% limit" and
    # line 82 "1.8% early-warning level" cite only the python call, now not verifiable. Change e:
    # "$12" in "$12–14k" takes the k and verifies again, against the average amount cell.
    assert report["claim_counts"] == {"verified": 98, "not verifiable": 2}
    assert [(i["line"], i["detail"]) for i in report["issues"]] == [(10, "5%"), (82, "1.8%")]


EXPECTED_CATEGORY = {
    1: "claim: mismatch", 2: "claim: mismatch", 3: "claim: mismatch", 4: "claim: mismatch",
    5: "claim: mismatch", 6: "claim: mismatch", 7: "id: unknown", 8: "id: from another run",
    9: "policy: reference", 10: "policy: reference", 11: "policy: wording", 12: "note missing",
    13: "definition missing", 14: "python: typed constants", 15: "claim: no evidence id",
}


def test_catch_rate_on_the_live_memo_first_run():
    table = catch_table()
    for error_id, category in EXPECTED_CATEGORY.items():
        assert category in {c for c, _ in table[error_id]}, (error_id, table[error_id])
    assert table[3] == [("claim: mismatch", "55.6%"), ("claim: mismatch", "58.2%")]   # row swap: both rows
    assert table[16] == []                         # model review only: not caught offline
    assert sum(1 for found in table.values() if found) == 15


CROSS, SHARE, CELL, STDOUT = (recompute.CROSS_ROW, recompute.SHARE, recompute.CELL, recompute.STDOUT)


def test_sweep_plus_one_last_digit_on_the_live_memo():
    # First run: (98, 12, 2, 2); chance list also held (8, 58.2%) CROSS, (21, $12) CELL,
    # (40, 14.2%) CROSS, (40, 58.2%) CROSS, (61, 18.27%) CROSS, (61, 16.72%) CROSS, (126, 58.2%) CROSS,
    # (130, 1) CROSS. Change a removed those cross-row matches ($12 is no longer verified at all).
    counts, chance = sweep("+1")
    # After change a: (98, 5, 1, 1) with (10, 5%) STDOUT and (11, 60%) STDOUT also in the list.
    # Change d: line 10 "5% limit" and line 82 "1.8%" are no longer verified, so not swept (98 -> 96);
    # line 11 "60%" stays verified (it cites policy text too) but 61% no longer matches python stdout.
    # Change e: "$12" is verified again (about, tolerance 1.5 at the k scale), so swept: $13 is
    # within 1.5 of the 12.77k cell and matches by chance, as in the first run (then via CELL too).
    assert (counts["exact"], counts["exact chance"], counts["about"], counts["about chance"]) == (96, 3, 2, 2)
    assert chance == [(7, "0.16 pp", "0.17 pp", STDOUT), (21, "$20", "$21", CELL), (21, "$12", "$13", CELL),
                      (35, "12.1%", "12.2%", CROSS), (39, "7.0%", "7.1%", SHARE)]


def test_sweep_plus_ten_percent_on_the_live_memo():
    # First run: (96, 12, 2, 2, 2); chance list also held (8, 58.2/55.6/55.4%) CROSS, (21, $12) CELL,
    # (39, 55.4%) CROSS, (40, 14.2%) CROSS, (40, 58.2%) CROSS, (61, 16.72%) CROSS, (62, 20.29) CROSS,
    # (126, 58.2%) CROSS. Change a removed those cross-row matches.
    counts, chance = sweep("+10%")
    assert (counts["exact"], counts["exact chance"], counts["about"], counts["about chance"],
            counts["unchanged"]) == (94, 1, 2, 2, 2)
    # After change a: (96, 3, 1, 1, 2) with (10, 5%) STDOUT and (82, 1.8%) STDOUT also in the list;
    # change d leaves both unverified, so they are not swept.
    # Change e brings back (21, "$12", "$13", CELL), as in the first run.
    assert chance == [(21, "$20", "$22", CELL), (21, "$12", "$13", CELL), (39, "7.0%", "7.7%", SHARE)]
