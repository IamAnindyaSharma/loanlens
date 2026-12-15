"""Policy checks (Step 11): plain code, no model.

  tampered(sections, manifest)          returned section texts whose SHA-256 differs from the
                                        manifest written from policy_docs/ (or is unknown).
                                        Such a section must be treated as unread.
  reference_problems(text, sections)    every "§N" or "§N.M" in a policy statement must be
                                        among the sections its evidence returned (and the
                                        subsection must exist), and its thresholds must appear
                                        in the text of the referenced subsections.
  wording_problems(text, sections)      "breach" or "violation" wording is refused (the policy
                                        documents took effect on 1 December 2026, after every
                                        loan in the data). Allowed only in a direct quote - text
                                        in quotation marks that appears verbatim in a returned
                                        policy section - or when negated ("not a breach").

sections: the non-withheld sections of the unit's gpolicy evidence, as the gate returns them
({"citation": "doc.md §N", "text": ..., "flagged": bool}).
Whether a section supports the meaning of a claim is left to the model review.
"""
import hashlib
import json
import pathlib
import re

import claims
import recompute

ROOT = pathlib.Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "reports" / "step11_policy_manifest_v1.json"

REFERENCE = re.compile(r"§\s*(\d+)(?:\.(\d+))?(?:\s*[-–]\s*(?:(\d+)\.)?(\d+))?")
DOCUMENT = re.compile(r"\b([a-z][a-z_]*\.md)\b")
CITATION = re.compile(r"^(?P<doc>\S+\.md) §(?P<n>\d+)$")
SUBSECTION = re.compile(r"(?m)^(\d+)\.(\d+)\s")
BREACH = re.compile(r"\b(?:breach(?:es|ed|ing)?|violat(?:e|es|ed|ing|ion|ions))\b", re.I)
QUOTE = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')
NEGATION = re.compile(r"\b(?:not|no|never|nor|without)\b(?:\W+\w+){0,5}\W*$", re.I)


def load_manifest(path=MANIFEST):
    with open(path) as f:
        return {s["citation"]: s["text_sha256"] for s in json.load(f)["sections"]}


def text_sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def readable(sections):
    return [s for s in sections if not s.get("flagged")]


def tampered(sections, manifest):
    """Citations of returned (not withheld) sections whose text does not match the manifest."""
    return [s.get("citation") for s in readable(sections)
            if manifest.get(s.get("citation")) != text_sha256(s.get("text", ""))]


# ---------------------------------------------------------------- section references and thresholds

def references(text, doc_hint=None):
    """[(document or None, section, [subsections] or None)] for each § reference in the text."""
    found = []
    for m in REFERENCE.finditer(text):
        before = DOCUMENT.findall(text[:m.start()])
        doc = before[-1] if before else doc_hint
        number, sub, end_number, end = int(m.group(1)), m.group(2), m.group(3), m.group(4)
        if sub is None:
            subs = None
        elif end is None:
            subs = [int(sub)]
        elif end_number is None or int(end_number) == number:
            subs = list(range(int(sub), int(end) + 1))
        else:
            subs = [int(sub)]                                      # a range across sections: first only
        found.append((doc, number, subs))
    return found


def subsection_text(section_text, number, sub):
    """The paragraph that starts "N.M " up to the next numbered paragraph, or None."""
    starts = [(m.start(), int(m.group(1)), int(m.group(2))) for m in SUBSECTION.finditer(section_text)]
    for i, (pos, n, s) in enumerate(starts):
        if (n, s) == (number, sub):
            end = starts[i + 1][0] if i + 1 < len(starts) else len(section_text)
            return section_text[pos:end]
    return None


def _parts(citation):
    m = CITATION.match(citation or "")
    return (m.group("doc"), int(m.group("n"))) if m else (None, None)


def reference_problems(text, sections, doc_hint=None, only_thresholds=False):
    """Problems with the § references and thresholds of one policy statement."""
    refs = references(text, doc_hint)
    if not refs:
        return []
    problems, texts = [], []
    for doc, number, subs in refs:
        matching = [s for s in readable(sections)
                    if _parts(s.get("citation"))[1] == number and doc in (None, _parts(s.get("citation"))[0])]
        label = f"{doc + ' ' if doc else ''}§{number}"
        if not matching:
            problems.append(f"{label} is not among the policy sections this statement's evidence returned")
            continue
        if subs is None:
            texts += [s["text"] for s in matching]
            continue
        for sub in subs:
            found = [t for t in (subsection_text(s["text"], number, sub) for s in matching) if t]
            if found:
                texts += found
            else:
                problems.append(f"{label}.{sub} does not exist in the returned section")
    if texts:
        cands = recompute.policy_text_candidates("\n".join(texts))
        for claim in claims.extract(text, policy=True):
            if only_thresholds and not claim.threshold:
                continue
            if not recompute.match(claim, cands)[0]:
                problems.append(f"{claim.shown} is not in the text of the referenced section(s)")
    return problems


# ---------------------------------------------------------------- breach wording

def _normal(text):
    return re.sub(r"\s+", " ", text.replace("**", "").replace("*", "")).strip().lower()


def is_direct_quote(quoted, sections):
    """Quoted text counts as a direct quote only if it appears verbatim in a returned section."""
    q = _normal(quoted)
    return bool(q) and any(q in _normal(s.get("text", "")) for s in readable(sections))


def wording_problems(text, sections):
    """Each 'breach' or 'violation' word that is neither in a direct quote nor negated."""
    quotes = [(m.start(), m.end(), m.group(1) or m.group(2)) for m in QUOTE.finditer(text)]
    problems = []
    for m in BREACH.finditer(text):
        inside = [q for a, b, q in quotes if a < m.start() < b]
        if inside and is_direct_quote(inside[0], sections):
            continue
        before = re.split(r"[.!?\n]", text[max(0, m.start() - 80):m.start()])[-1]
        if NEGATION.search(before):
            continue
        problems.append(f"'{m.group(0)}' used for loans issued before the policy took effect: "
                        "say the figure exceeds the current limit")
    return problems
