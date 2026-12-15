"""Claims (Step 11): split a draft into units and number claims, each tied to evidence ids.

Plain code, no model. A unit is one sentence (of a paragraph line or a bullet item) or one
table row. A unit's evidence ids come from the first of these that has any:
  own     ids in the unit itself
  item    ids elsewhere in the same bullet item or paragraph line (continuation sentences)
  parent  ids of its parent bullet, then the parent's parent (nested bullets)
  lead    ids of the line that introduces the list or table (a label ending in ':',
          a bold or heading label ending in an id, or a line holding only ids)
Numbers that are labels are not claims: list markers, years, section references (§3.1),
"36-month", step ids, identifiers, file names, and bare whole numbers below 1,000 with
no unit (band edges, status labels) - except in policy statements, where every number
is checked against the policy text.
Text under an "Open questions" heading, or ending in "?", is a question, not a claim.
Fixed wording written by code (caveats, notes) and the guardrail's small-group rule
("fewer than 10 loans") are not claims.
"""
import re
from dataclasses import dataclass, field

import rules

FIXED_WORDING = (rules.V2_CAVEAT, rules.POLICY_DATE_NOTE, rules.MATURITY_CAVEAT, rules.DECISION_NOTE)

ID = rules.ID_PATTERN
HEADING = re.compile(r"^\s*#+\s")
BULLET = re.compile(r"^(?P<indent>\s*)(?:[-*+]|\d+[.)])\s+")
QUESTIONS = re.compile(r"\bopen questions?\b", re.I)
SENTENCE_END = re.compile(r"(?<=[.!?;])\s+(?=[A-Z(\[*\d$−-])")

# Spans that hold digits but are not claims. They are blanked (same length) before numbers are read.
MASKS = [
    ID,
    re.compile(r"§+\s*\d+(?:\.\d+)*(?:\s*[-–]\s*\d+(?:\.\d+)*)?"),   # section references
    re.compile(r"\b[\w-]+\.md\b"),                                       # file names
    re.compile(r"\b\w*_\w*\b"),                                          # identifiers
    re.compile(r"\b\d+[-–](?:month|year|day)s?\b|\b(?:24|36|60) months?\b"),  # 36-month, 60 months
    re.compile(r"\b(?:Step|step) \d+\w?\b|\bs\d\b|\bv\d\b"),             # step ids, model versions
    re.compile(r"(?<!\d)(?<!\d[.,])(?:19|20)\d{2}(?:Q[1-4])?(?!\d|[.,]\d)"),  # years, 2018Q4
    re.compile(r"\$?\d[\d,]*(?:\.\d+)?[kKMB]?\+?(?:\s*[-\u2013]\s*\$?\d[\d,]*[kKMB]?)?(?=\s+bands?\b)"),  # band edges
    re.compile(r"\d(?:\.\d+)?[eE][-+]?\d+"),                             # p-value bounds such as 1e-200
    re.compile(r"\b(?:fewer|less) than 10(?: loans)?\b"),                # the small-group rule
]

NUMBER = re.compile(
    r"(?<![\w.$])(?P<sign>[-−])?(?P<cur>\$)?"
    r"(?P<int>\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.(?P<dec>\d+))?"
    r"(?:\s?(?P<scale>bn|[BMK]|k)(?![A-Za-z]))?"
    r"(?P<unit>\s?%|\s?pp\b|\s+percentage points?\b|\s+points?\b|\s?×)?")
SCALES = {"B": 1e9, "bn": 1e9, "M": 1e6, "K": 1e3, "k": 1e3}
# The second number of a range carries the scale for both (change e): "$12–14k" is $12k to $14k.
RANGE_SCALE = re.compile(r"^\s*[-–—]\s*\$?\d+(?:\.\d+)?\s?(?P<scale>bn|[BMK]|k)(?![A-Za-z])")
# Change f adds sections, searches, steps, documents and bands. Bare whole numbers stay unflagged.
COUNT_NOUN = re.compile(r"\s+(?:loans?|groups?|borrowers?|applications?|accounts?|rows?|"
                        r"sections?|searches|search|steps?|documents?|bands?)\b")
APPROX = re.compile(r"(?:\babout|\baround|\broughly|\bapproximately|\bnearly|\balmost|~|≈)\s*$", re.I)
THRESHOLD_BEFORE = re.compile(
    r"(?:\bcaps?|\blimits?|\bmaximum|\bminimum|\bat least|\bat most|\bno more than|\bmore than|\bup to|"
    r"\bexceeds?|\babove|\bbelow|\bunder|\bover|\bagainst an?)(?:\s+(?:is|of|at))?\s*$", re.I)
THRESHOLD_AFTER = re.compile(
    r"^\s*(?:caps?|limits?|maximum|minimum|threshold|trigger|early[- ]warning)\b", re.I)
# A policy limit stated as a number (change d): "a limit of 60%", "the 5% limit", "60% single-purpose
# limit", "1.8% early-warning level". Narrower than THRESHOLD_*: "above 40%" or "against a 5% limit"
# for the measured side are not limits. "59% of the limit" is a measured share, not a limit.
LIMIT_BEFORE = re.compile(r"\b(?:limits?|caps?|maximum|minimum)(?:\s+(?:is|of|at))?\s*$", re.I)
LIMIT_AFTER = re.compile(r"^\s*((?:[\w-]+\s+){0,2})(?:limits?|caps?|early[- ]warning|threshold)\b", re.I)


def _is_limit(before, after):
    if LIMIT_BEFORE.search(before):
        return True
    m = LIMIT_AFTER.match(after)
    return bool(m) and not re.search(r"\bof\b", m.group(1), re.I)


COMPARISON = re.compile(r"\b(?:higher|lower|above|below|exceeds?|more than|less than|greater|fewer|rises?|"
                        r"falls?|than)\b", re.I)


@dataclass
class Claim:
    shown: str            # as written, e.g. "$1.014B" or "24.6%"
    value: float          # in the units shown: 24.6 for "24.6%", 1.014 for "$1.014B"
    decimals: int         # decimal places shown
    kind: str             # percent, pp, money, count, value, times, label
    scale: float = 1.0    # 1e9 for B, 1e6 for M, 1e3 for k
    approx: bool = False  # "about", "~" and similar just before it
    threshold: bool = False  # reads as a limit, cap or trigger, not a measured value
    limit: bool = False      # states a policy limit (LIMIT_*): verified only against policy text


@dataclass
class Unit:
    text: str
    line: int
    kind: str             # sentence or row
    heading: str
    ids: list
    id_source: str        # own, item, parent, lead or none
    question: bool
    policy: bool
    comparison: bool
    row_key: str = None
    header: list = None
    claims: list = field(default_factory=list)


def ids_in(text):
    return list(dict.fromkeys(ID.findall(text)))


def _mask(text):
    chars = list(text)
    for pattern in MASKS:
        for m in pattern.finditer(text):
            chars[m.start():m.end()] = " " * (m.end() - m.start())
    return "".join(chars)


def _scale(m, masked):
    if m.group("scale"):
        return SCALES[m.group("scale")]
    if not (m.group("unit") or "").strip():
        later = RANGE_SCALE.match(masked[m.end():])
        if later:
            return SCALES[later.group("scale")]
    return 1.0


def extract(text, policy=False):
    """Number claims in one unit of text."""
    masked = _mask(text)
    found = []
    for m in NUMBER.finditer(masked):
        end = m.end()
        unit = (m.group("unit") or "").strip()
        if not (unit or m.group("scale")) and end < len(masked) and (masked[end].isalnum() or masked[end] == "_"):
            continue
        digits = m.group("int").replace(",", "")
        dec = m.group("dec") or ""
        value = float(digits + ("." + dec if dec else ""))
        if m.group("sign"):
            value = -value
        if m.group("cur"):
            kind = "money"
        elif unit == "%":
            kind = "percent"
        elif unit:
            kind = "times" if unit == "×" else "pp"
        elif "," in m.group("int") or (not dec and abs(value) >= 1000):
            kind = "count"
        elif dec:
            kind = "value"
        elif COUNT_NOUN.match(masked[end:]):
            kind = "count"
        else:
            kind = "label"
        if kind == "label" and not policy:
            continue
        before, after = text[max(0, m.start() - 30):m.start()], text[end:end + 25]
        found.append(Claim(
            shown=m.group(0).strip(), value=value, decimals=len(dec), kind=kind,
            scale=_scale(m, masked), approx=bool(APPROX.search(before)),
            threshold=bool(THRESHOLD_BEFORE.search(before) or THRESHOLD_AFTER.match(after)),
            limit=_is_limit(before, after)))
    return found


def _sentences(text):
    return [s for s in SENTENCE_END.split(text) if s.strip()]


def _is_lead(line):
    """A line that introduces the list below it and carries evidence for it."""
    bare = ID.sub("", line).replace("[]", "").replace("[ ]", "").strip()
    if not bare.strip("*_ :,"):
        return bool(ids_in(line))                                       # a line holding only ids
    if bare.rstrip("*_ ").endswith(":"):
        return True
    found = list(ID.finditer(line))
    return bool(found) and line.lstrip().startswith(("**", "#")) and \
        not line[found[-1].end():].strip(" ])*_:.")


def _plain(cell):
    return cell.strip().strip("*_ ").strip()


def _make(text, line, kind, heading, own, item, parents, lead, row_key=None, header=None):
    levels = [("own", own), ("item", item)] + [("parent", p) for p in parents] + [("lead", lead)]
    ids, source = [], "none"
    for name, found in levels:
        if found:
            ids, source = list(found), name
            break
    stripped = ID.sub("", text).strip(" []*_.")
    question = bool(QUESTIONS.search(heading)) or stripped.endswith("?")
    policy = "§" in text or ".md" in text or any(i.startswith("gpolicy-") for i in ids)
    unit = Unit(text=text, line=line, kind=kind, heading=heading, ids=ids, id_source=source,
                question=question, policy=policy, comparison=bool(COMPARISON.search(text)),
                row_key=row_key, header=header)
    unit.claims = extract(text, policy=policy)
    return unit


def parse(draft):
    """All units of a draft, in order."""
    for fixed in FIXED_WORDING:
        draft = draft.replace(fixed, "")
    lines = draft.splitlines()
    units, heading, stack, list_lead, prev = [], "", [], [], None
    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s or set(s) <= set("-*_ "):          # blank line or a rule (---)
            i += 1
            continue
        if HEADING.match(raw):
            heading = s.lstrip("#").strip()
            stack, list_lead, prev = [], [], ("heading", ids_in(s), s)
            i += 1
            continue
        if s.startswith("|"):
            lead = prev[1] if prev and prev[0] in ("text", "heading") else []
            header = None
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = lines[i].strip()
                cells = [c.strip() for c in row.strip("|").split("|")]
                if header is None:
                    header = [_plain(c) for c in cells]
                elif not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    unit = _make(row, i + 1, "row", heading, ids_in(row), [], [], lead,
                                 row_key=_plain(cells[0]), header=header)
                    unit.claims = extract("| " + " | ".join(cells[1:]) + " |", policy=unit.policy)
                    units.append(unit)  # the first cell is the row key, not a claim
                i += 1
            stack, list_lead, prev = [], [], ("table", [], "")
            continue
        m = BULLET.match(raw)
        if m:
            indent = len(m.group("indent").expandtabs(4))
            content = raw[m.end():]
            if not stack:
                list_lead = prev[1] if prev and prev[0] in ("text", "heading") and _is_lead(prev[2]) else []
            while stack and stack[-1][0] >= indent:
                stack.pop()
            parents = [found for _, found in reversed(stack)]
            item_ids = ids_in(content)
            for sentence in _sentences(content):
                units.append(_make(sentence, i + 1, "sentence", heading, ids_in(sentence), item_ids,
                                   parents, list_lead))
            stack.append((indent, item_ids))
            prev = ("bullet", item_ids, s)
            i += 1
            continue
        stack, list_lead = [], []
        line_ids = ids_in(s)
        for sentence in _sentences(s):
            units.append(_make(sentence, i + 1, "sentence", heading, ids_in(sentence), line_ids, [], []))
        prev = ("text", line_ids, s)
        i += 1
    return units
