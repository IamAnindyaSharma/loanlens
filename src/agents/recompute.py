"""Recompute (Step 11): check each number claim against the evidence its unit cites.

Plain code, no model. Never trusts the writer's or a specialist's text: candidates come
only from stored tool results.

  gsql     every numeric cell; cell x 100; column sums; cell / column sum (share of total),
           only for count columns (whole numbers) and dollar-total columns (MONEY_COLUMN:
           funded, volume, amount ...; never avg/mean/median), not for rates or percentages;
           within a row, a/b and a-b between count columns only: whole-number columns
           where one is never larger than the other in any row (finished / loans);
           within a column, a-b between rows (year-on-year, segment gaps) and a/b for count
           columns only, only when the unit names at least two rows (a comparison between
           named rows) and at most MAX_PAIR_ROWS are named. If the unit names a row (a grade
           letter, a year, a purpose, a status, or a table row's first cell), only that row's
           cells are used, which catches swapped labels.
  gpython  every number printed in the stored stdout (and x 100).
  gpolicy  every number in the returned section text, except the paragraph number at the
           start of a line ("3.2 Loans for ..."), which is a label.
  other    every number in the stored result.

Rounding rule: a candidate matches when it is within half a unit of the last digit shown
(so 0.125 shown as 0.12 or 0.13 both match: half-up and half-even rounding). With "about",
"~" and similar, within 1.5 units. "$1.014B" is compared after dividing by 1e9.

Each verified claim records how it matched (Result.match): cell, cell x100, sum, share of total,
within-row ratio/difference, cross-row difference or ratio, python stdout, policy text, or
stored result. The tag is chosen after the match and does not change any status; when several
candidates match, the first in that order is recorded.

Evidence is used only if it is a successful call whose stored result is present and, for
rebuilt SQL rows, whose hash matched the logged result hash (item["hash_ok"] is not False).
"""
import json
import re
from dataclasses import dataclass, field
from itertools import permutations

VERIFIED = "verified"
MISMATCH = "mismatch"                  # a close candidate exists, but the value differs
NOT_RECOMPUTABLE = "not recomputable"  # nothing in the evidence gives this value
NOT_VERIFIABLE = "not verifiable"      # no usable evidence behind the claim

MAX_PAIR_ROWS = 30
MONEY_COLUMN = re.compile(r"funded|volume|amount|amnt|dollars|balance|principal|pymnt|recover", re.I)
NOT_A_TOTAL = re.compile(r"^(?:avg|mean|median)", re.I)
MISMATCH_WITHIN = 0.10                 # relative distance that still counts as "close"
NUMBER_IN_TEXT = re.compile(r"[-−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|[-−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
SECTION_NUMBER = re.compile(r"(?m)^[ \t]*\d+(?:\.\d+)*(?=[ \t])")
GRADES = re.compile(r"\bgrades?\s+([a-g](?:\s*(?:,|and|or|&|to|-|/)\s*[a-g])*)\b")


@dataclass
class Result:
    status: str
    evidence_id: str = None
    nearest: float = None
    tried: list = field(default_factory=list)
    match: str = None          # how a verified claim matched (see MATCH_ORDER)


CELL, CELL_X100, SUM, SHARE = "cell", "cell x100", "sum", "share of total"
WITHIN_ROW, CROSS_ROW = "within-row ratio/difference", "cross-row difference or ratio"
STDOUT, POLICY_TEXT, STORED = "python stdout", "policy text", "stored result"
MATCH_ORDER = (CELL, CELL_X100, SUM, SHARE, WITHIN_ROW, CROSS_ROW, STDOUT, POLICY_TEXT, STORED)


def number(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return None


def _norm(text):
    text = str(text).translate(str.maketrans({"–": "-", "—": "-", "−": "-", "_": " "}))
    return re.sub(r"\s+", " ", text).strip().lower()


def _grades_named(text):
    """Grade letters a unit names: "grade E", "grades F and G", "grades C to G"."""
    found = set()
    for m in GRADES.finditer(_norm(text)):
        part = m.group(1)
        found.update(x.upper() for x in re.findall(r"\b[a-g]\b", part))
        for a, b in re.findall(r"\b([a-g])\s*(?:to|-)\s*([a-g])\b", part):
            found.update(chr(c).upper() for c in range(ord(a), ord(b) + 1))
    return found


def _key(cell):
    v = number(cell)
    return str(int(v)) if v is not None and v.is_integer() else _norm(cell)


def _row_named(row, text, row_key):
    """Does the unit name this row? Rows are named by their text cells or a year in the first cell."""
    if not row:
        return False
    if row_key is not None:
        return _key(row[0]) == _key(row_key)
    norm = _norm(text)
    for cell in row:
        if isinstance(cell, str) and number(cell) is None and cell.strip():
            key = _norm(cell)
            if len(key) == 1:
                if key.upper() in _grades_named(text):
                    return True
            elif re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", norm):
                return True
    first = number(row[0])
    if first is not None and first.is_integer() and 1990 <= first <= 2035:
        return bool(re.search(rf"(?<!\d){int(first)}(?!\d)", text))
    return False


def sql_candidates(result, text="", row_key=None):
    return {v for v, _ in sql_tagged(result, text, row_key)}


def sql_tagged(result, text="", row_key=None):
    """[(value, tag)]: the same values as sql_candidates, each with how it was built."""
    rows = result.get("rows") or []
    named = [r for r in rows if _row_named(r, text, row_key)]
    chosen = named or rows
    sums = {}
    for r in rows:
        for j, cell in enumerate(r):
            v = number(cell)
            if v is not None:
                sums[j] = sums.get(j, 0.0) + v
    out = [(v, SUM) for v in sums.values()]
    counts = [j for j in sums if all(j < len(r) and isinstance(r[j], int) and not isinstance(r[j], bool)
                                     for r in rows)]
    nested = {(j, k) for j in counts for k in counts if j != k and all(r[j] <= r[k] for r in rows)}
    columns = result.get("columns") or []
    money = {j for j in sums if j < len(columns) and MONEY_COLUMN.search(str(columns[j]))
             and not NOT_A_TOTAL.match(str(columns[j]))}
    shareable = set(counts) | money
    for r in chosen:
        cells = [(j, number(c)) for j, c in enumerate(r) if number(c) is not None]
        for j, v in cells:
            out.append((v, CELL))
            if sums.get(j) and j in shareable:
                out.append((v / sums[j], SHARE))
        for (j, a), (k, b) in permutations(cells, 2):
            if (j, k) in nested:
                out.append((b - a, WITHIN_ROW))
                if b:
                    out.append((a / b, WITHIN_ROW))
    if 2 <= len(named) <= MAX_PAIR_ROWS:
        for r1, r2 in permutations(named, 2):
            for j in range(min(len(r1), len(r2))):
                a, b = number(r1[j]), number(r2[j])
                if a is not None and b is not None:
                    out.append((a - b, CROSS_ROW))
                    if b and j in counts:
                        out.append((a / b, CROSS_ROW))
    return out


def text_candidates(text):
    return {float(m.group(0).replace(",", "").replace("−", "-")) for m in NUMBER_IN_TEXT.finditer(text)}


def policy_text_candidates(text):
    """Numbers in policy text, without the paragraph number that starts a line."""
    return text_candidates(SECTION_NUMBER.sub(" ", text))


def candidates_tagged(item, text="", row_key=None):
    """[(value, tag)] with the same values as candidates()."""
    tool, result = item["tool"], item["result"]
    if tool == "gsql":
        return sql_tagged(result, text, row_key)
    if tool == "gpython":
        return [(v, STDOUT) for v in text_candidates(result.get("stdout", ""))]
    if tool == "gpolicy":
        return [(v, POLICY_TEXT) for v in policy_text_candidates(
            "\n".join(s.get("text", "") for s in result.get("sections", []) if not s.get("flagged")))]
    return [(v, STORED) for v in text_candidates(json.dumps(result, default=str))]


def match_tag(claim, tagged):
    """How a claim matched: the first tag in MATCH_ORDER among candidates within tolerance."""
    step = 10 ** -claim.decimals
    tolerance = step * (1.5 if claim.approx else 0.5) * (1 + 1e-9) + 1e-12
    found = set()
    for c, tag in tagged:
        for i, v in enumerate(_variants(c, claim)):
            if abs(v - claim.value) <= tolerance:
                found.add(CELL_X100 if tag == CELL and i == 1 else tag)
    return next((t for t in MATCH_ORDER if t in found), None)


def candidates(item, text="", row_key=None):
    tool, result = item["tool"], item["result"]
    if tool == "gsql":
        return sql_candidates(result, text, row_key)
    if tool == "gpython":
        return text_candidates(result.get("stdout", ""))
    if tool == "gpolicy":
        return policy_text_candidates("\n".join(s.get("text", "") for s in result.get("sections", [])
                                                if not s.get("flagged")))
    return text_candidates(json.dumps(result, default=str))


def _variants(c, claim):
    if claim.kind == "money":
        return [c / claim.scale]
    if claim.kind == "count":
        return [c / claim.scale] if claim.scale != 1 else [c]
    return [c, c * 100]


def match(claim, cands):
    """(matched, nearest candidate in the claim's units)."""
    step = 10 ** -claim.decimals
    tolerance = step * (1.5 if claim.approx else 0.5) * (1 + 1e-9) + 1e-12
    nearest, gap = None, None
    for c in cands:
        for v in _variants(c, claim):
            d = abs(v - claim.value)
            if gap is None or d < gap:
                nearest, gap = v, d
            if d <= tolerance:
                return True, v
    return False, nearest


def usable(item):
    return bool(item) and item.get("ok") and item.get("result") is not None and item.get("hash_ok") is not False


def check(claim, ids, evidence, text="", row_key=None):
    """Check one claim against the evidence ids that cover it. Any one id verifying is enough."""
    tried, best = [], None
    for evidence_id in ids:
        item = evidence.get(evidence_id)
        if not usable(item):
            continue
        tried.append(evidence_id)
        hit, near = match(claim, candidates(item, text, row_key))
        if hit:
            return Result(VERIFIED, evidence_id, near, tried,
                          match_tag(claim, candidates_tagged(item, text, row_key)))
        if near is not None and (best is None or abs(near - claim.value) < abs(best - claim.value)):
            best = near
    if not tried:
        return Result(NOT_VERIFIABLE, tried=list(ids))
    close = best is not None and abs(best - claim.value) <= MISMATCH_WITHIN * max(abs(claim.value), 1e-9)
    return Result(MISMATCH if close else NOT_RECOMPUTABLE, None, best, tried)


def check_unit(unit, evidence):
    """[(claim, Result)] for every claim in one unit, using the unit's own evidence ids."""
    return [(c, check(c, unit.ids, evidence, unit.text, unit.row_key)) for c in unit.claims]
