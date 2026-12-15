"""Step 11 acceptance: catch rate of the frozen seeded errors on run 7's memo, plus the sweep.

The errors come from tests/test_seeded_errors_step11.py (frozen; its own catch-rate placeholder
stays skipped). An error counts as caught when the Verifier reports an issue on the seeded memo
that it does not report on the unchanged memo. Error 14 has no edits (run 7's python call as it
is): it counts as caught when the typed-constant issue is reported. Error 16 needs the model
review and is expected NOT to be caught offline.

Sweep: every cited number that verifies on the unchanged memo is changed on its own, by +1 in
its last digit and by +10%, and checked again. A change that still verifies is a chance match.
Numbers written with "about" have a tolerance of 1.5 units of the last digit, so +1 is inside it
by design; they are counted separately.
"""
import collections
import dataclasses
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import claims  # noqa: E402
import evidence_store  # noqa: E402
import policy_check  # noqa: E402
import recompute  # noqa: E402
import verifier  # noqa: E402
from test_seeded_errors_step11 import ERRORS, RUN7, apply  # noqa: E402

EVIDENCE = evidence_store.load(RUN7.parent / "evidence.json")
MEMO = RUN7.read_text()
MANIFEST = policy_check.load_manifest()
KNOWN = evidence_store.known_ids()


def keys(report):
    return collections.Counter((i["category"], i["detail"]) for i in report["issues"])


def check(draft):
    return verifier.check_draft(draft, EVIDENCE, KNOWN, MANIFEST)


def caught_by(error, clean):
    report = check(apply(MEMO, error))
    if not error["edits"]:
        return sorted(k for k in keys(report) if k[0] == "python: typed constants")
    return sorted(keys(report) - clean)


def catch_table():
    clean = keys(check(MEMO))
    return {e["id"]: caught_by(e, clean) for e in ERRORS}


EXPECTED_CATEGORY = {
    1: "claim: mismatch", 2: "claim: mismatch", 3: "claim: not recomputable", 4: "claim: mismatch",
    5: "claim: mismatch", 6: "claim: mismatch", 7: "id: unknown", 8: "id: from another run",
    9: "policy: reference", 10: "policy: reference", 11: "policy: wording", 12: "note missing",
    13: "definition missing", 14: "python: typed constants", 15: "claim: no evidence id",
}


def test_catch_rate_on_run7_memo():
    table = catch_table()
    for error_id, category in EXPECTED_CATEGORY.items():
        assert category in {c for c, _ in table[error_id]}, (error_id, table[error_id])
    assert table[16] == []                                   # model review only: not caught offline
    caught = sum(1 for found in table.values() if found)
    assert caught == 15 and len(table) == 16


# ---------------------------------------------------------------- sweep

DIGITS = re.compile(r"\d[\d,]*(?:\.\d+)?|\.\d+")


def changed_shown(claim, value):
    m = DIGITS.search(claim.shown)
    text = m.group(0)
    body = f"{abs(value):,.{claim.decimals}f}" if "," in text else f"{abs(value):.{claim.decimals}f}"
    if text.startswith("."):
        body = body.lstrip("0")
    return claim.shown[:m.start()] + body + claim.shown[m.end():]


def sweep(how):
    evidence, _ = verifier.screened_evidence(EVIDENCE, MANIFEST)
    lines = MEMO.splitlines()
    counts, chance = collections.Counter(), []
    for unit in claims.parse(MEMO):
        if unit.question or not unit.ids:
            continue
        hint = verifier.doc_hint(lines, unit)
        before = set(verifier.reference_issues(unit, unit.text, evidence, hint))
        for claim in unit.claims:
            if recompute.check(claim, verifier.claim_ids(unit, claim, evidence), evidence, unit.text, unit.row_key).status != recompute.VERIFIED:
                continue
            step = 10 ** -claim.decimals
            sign = -1 if claim.value < 0 else 1           # move away from zero, as written
            value = claim.value + sign * step if how == "+1" else round(claim.value * 1.1, claim.decimals)
            if abs(value - claim.value) < step / 2:
                counts["unchanged"] += 1
                continue
            shown = changed_shown(claim, value)
            text = unit.text.replace(claim.shown, shown, 1)
            changed = dataclasses.replace(claim, value=value, shown=shown)
            status = recompute.check(changed, verifier.claim_ids(unit, changed, evidence), evidence, text, unit.row_key).status
            new_refs = set(verifier.reference_issues(unit, text, evidence, hint)) - before
            group = "about" if claim.approx else "exact"
            counts[group] += 1
            if status == recompute.VERIFIED and not new_refs:
                counts[group + " chance"] += 1
                chance.append((unit.line, claim.shown, shown))
    return counts, chance


def test_sweep_plus_one_last_digit():
    counts, chance = sweep("+1")
    # Change d: line 10 "60% cap" is no longer verified (a limit cited only to python), so it is not swept.
    assert counts["exact"] == 130 and counts["about"] == 2
    # Stage 3a (before policy paragraph numbers were dropped from candidates): 5 exact chance matches,
    # the four below plus (96, "2%", "3%"), which matched the paragraph number "3.2".
    # Stage 3b: the list also held (80, "20.2%", "20.3%"), 4 exact chance matches. Change b (share of
    # total only for count and dollar-total columns) removed it: it matched a rate column's share.
    # Change d also removed (10, "60%", "61%"), which matched "debt_cons 60.99" in python stdout.
    assert chance == [(7, "$6.40B", "$6.41B"), (70, "27.8", "27.9"),
                      (96, "59%", "60%"), (128, "2 points", "3 points")]
    assert counts["exact chance"] == 2 and counts["about chance"] == 2


def test_sweep_plus_ten_percent():
    counts, chance = sweep("+10%")
    # Before change d: 129 exact (line 10 "60% cap" was swept; it did not match at 66%).
    assert counts["exact"] == 128 and counts["about"] == 2 and counts["unchanged"] == 2
    # Stage 3a: the same list and counts (unchanged by dropping policy paragraph numbers).
    assert chance == [(55, "13.6", "15.0"), (62, "19.7%", "21.7%"), (70, "27.8", "30.6"), (96, "59%", "65%")]
    assert counts["exact chance"] == 3 and counts["about chance"] == 1
