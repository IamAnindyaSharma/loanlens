"""Python inputs (Step 11): did a python_analyst call take its figures from stored evidence?

Replay reruns the same code, so it cannot tell whether the code read its inputs from
`data` or had them typed in. Two plain-code checks, no model:

  typed_constants(code, evidence)   numeric literals in the code that match a number in
                                    the run's SQL evidence (a cell or a column total, at the
                                    literal's own precision, with x100, /100 and thousand,
                                    million and billion scales). Not flagged: the frozen
                                    ALLOWED_CONSTANTS, whole numbers below SMALL_INT_LIMIT
                                    in size, whole numbers in YEARS (labels), literals with
                                    fewer than MIN_SIG_FIGURES significant figures (0.6, 0.02:
                                    too coarse to show they were copied), and values given to a
                                    chart-styling keyword in STYLE_KEYWORDS (width=, alpha=, ...).
  data_problems(inputs, evidence)   for each data_from id, the data the code received must
                                    be a successful SQL result of the run, row for row
                                    (compared by digest, row order ignored).

needs_data(code) says whether code that receives no data still holds a literal that looks
like a measured value; the tool layer uses it to refuse such calls.

digest() is a copy of common.digest (agents may import only the gate); a test keeps the
two equal, including the 10-significant-figure rounding.
"""
import ast
import datetime
import decimal
import hashlib
import json
import math
import numbers

ALLOWED_CONSTANTS = frozenset((
    0.1, 0.05, 0.025, 0.01, 0.005, 0.001,
    0.9, 0.95, 0.975, 0.99, 0.995,
    0.5, 0.25, 0.75,
    1.28, 1.282, 1.64, 1.645, 1.96, 2.33, 2.326, 2.58, 2.576, 3.29, 3.291,
    100.0, 1000.0, 1e6, 1e9, 1e-6, 1e-9,
))
SMALL_INT_LIMIT = 1000
YEARS = (1990, 2035)
SCALES = (1.0, 100.0, 0.01, 1e-3, 1e-6, 1e-9)
MIN_SIG_FIGURES = 2
STYLE_KEYWORDS = frozenset((
    "width", "height", "alpha", "framealpha", "linewidth", "lw", "linestyle", "fontsize", "size",
    "markersize", "ms", "s", "pad", "labelpad", "left", "right", "top", "bottom", "wspace", "hspace",
    "figsize", "dpi", "bbox_to_anchor", "rotation", "zorder", "capsize", "shrink", "aspect",
))


# ---------------------------------------------------------------- digest (copy of common.digest)

def plain(value):
    """Convert to JSON-safe Python types."""
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if isinstance(value, numbers.Integral):
        return int(value)
    if isinstance(value, (numbers.Real, decimal.Decimal)):
        f = float(value)
        return f if math.isfinite(f) else str(f)
    if type(value).__name__ == "bool_":
        return bool(value)
    return str(value)


def _rounded(value):
    if isinstance(value, float):
        return float(f"{value:.10g}")
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_rounded(v) for v in value]
    return value


def digest(value):
    text = json.dumps(_rounded(plain(value)), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def table_digest(columns, rows):
    """Digest of a table with row order ignored."""
    rows = [plain(r) for r in rows]
    return digest({"columns": plain(columns), "rows": sorted(rows, key=lambda r: json.dumps(_rounded(r)))})


# ---------------------------------------------------------------- literals in code

def literals(code):
    """[(value, text, line)] for every numeric literal; a leading minus sign is included."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    found, negated = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
            negated.add(id(node.operand))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            text = ast.get_source_segment(code, node) or repr(node.value)
            sign = -1 if id(node) in negated else 1
            found.append((node.lineno, node.col_offset, sign * node.value, text))
    return [(value, text, line) for line, _, value, text in sorted(found)]


def ignored(value):
    if float(value) in ALLOWED_CONSTANTS or float(-value) in ALLOWED_CONSTANTS:
        return True
    if float(value).is_integer():
        v = abs(int(value))
        return v < SMALL_INT_LIMIT or YEARS[0] <= v <= YEARS[1]
    return False


def significant_figures(text):
    """Significant figures of a literal as written: '0.072' -> 2, '48955' -> 5, '0.60' -> 2."""
    mantissa = text.lower().lstrip("-").split("e")[0]
    digits = mantissa.replace(".", "").lstrip("0")
    return len(digits) if "." in mantissa else len(digits.rstrip("0"))


def style_literals(code):
    """{(line, text)} of literals given to a chart-styling keyword argument (STYLE_KEYWORDS)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg in STYLE_KEYWORDS:
            for sub in ast.walk(node.value):
                if isinstance(sub, ast.Constant) and isinstance(sub.value, (int, float)):
                    found.add((sub.lineno, ast.get_source_segment(code, sub) or repr(sub.value)))
    return found


def _decimals(text):
    text = text.lower().lstrip("-")
    if "e" in text:
        return None
    return len(text.split(".")[1]) if "." in text else 0


def evidence_numbers(evidence):
    """Every numeric cell and column total of the run's successful SQL results."""
    out = set()
    for item in evidence.values():
        if item.get("tool") != "gsql" or not item.get("ok") or not item.get("result"):
            continue
        sums = {}
        for row in item["result"].get("rows", []):
            for j, cell in enumerate(row):
                if isinstance(cell, bool):
                    continue
                try:
                    v = float(cell)
                except (TypeError, ValueError):
                    continue
                out.add(v)
                sums[j] = sums.get(j, 0.0) + v
        out.update(sums.values())
    return out


def typed_constants(code, evidence):
    """[(literal text, line, matching evidence value)] for literals that look typed in from evidence."""
    numbers_ = evidence_numbers(evidence)
    flagged, styling = [], style_literals(code)
    for value, text, line in literals(code):
        if ignored(value) or significant_figures(text) < MIN_SIG_FIGURES or (line, text) in styling:
            continue
        places = _decimals(text)
        tolerance = 0.5 * 10 ** -places * (1 + 1e-9) if places is not None else abs(value) * 5e-4
        for n in numbers_:
            hit = next((n * s for s in SCALES if abs(n * s - value) <= tolerance), None)
            if hit is not None:
                flagged.append((text, line, n))
                break
    return flagged


def typed_literals(code):
    """[(text, line)] of literals the scan would treat as figures: not allowed, not a small whole number or
    year, at least MIN_SIG_FIGURES significant figures, not a chart-styling keyword value. No evidence is
    needed: the tool layer uses this to refuse code that holds such figures but reads no data."""
    styling = style_literals(code)
    return [(text, line) for value, text, line in literals(code)
            if not ignored(value) and significant_figures(text) >= MIN_SIG_FIGURES
            and (line, text) not in styling]


def needs_data(code):
    """True if code holds a literal that looks like a measured value (not allowed, not a small label)."""
    return any(not ignored(value) for value, _, _ in literals(code))


# ---------------------------------------------------------------- data received from evidence

def data_problems(inputs, evidence):
    """Problems with the data a python call received. inputs = {"code", "data", ...} as logged."""
    problems = []
    for evidence_id, given in (inputs.get("data") or {}).items():
        item = evidence.get(evidence_id)
        if not item or item.get("tool") != "gsql" or not item.get("ok") or not item.get("result"):
            problems.append(f"{evidence_id}: not a successful SQL result of this run")
            continue
        result = item["result"]
        if not isinstance(given, dict) or "rows" not in given:
            problems.append(f"{evidence_id}: data is not a table")
        elif table_digest(given.get("columns"), given["rows"]) != table_digest(result["columns"], result["rows"]):
            problems.append(f"{evidence_id}: data differs from the stored SQL result")
    return problems
