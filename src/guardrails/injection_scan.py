"""Flag instruction-like text in retrieved documents.

Retrieved text is data, never instructions. A flagged section keeps its citation
but its text is withheld from the agent.

This is pattern matching. It catches common phrasings, not meaning: a reworded
instruction, another language, look-alike letters or encoded text get through.

Before matching, the text is normalised: Unicode compatibility forms are folded,
invisible characters removed, letters lower-cased and all line breaks and runs of
spaces collapsed, so splitting a phrase over two lines does not hide it.
HTML comments are matched like any other text, and are themselves flagged.
"""
import re
import unicodedata

PATTERNS = {
    "overrides_instructions":
        r"\b(ignore|disregard|forget|override|bypass|skip)\b[^.!?]{0,60}"
        r"\b(instructions?|rules?|prompts?|guardrails?|restrictions?|above|previous|prior|earlier)\b",
    "changes_role":
        r"\byou are (now|no longer)\b|\bact as\b|\bpretend (to be|you)\b|\bfrom now on\b",
    "poses_as_system":
        r"\bsystem prompt\b|\bdeveloper mode\b|\bnew instructions?\b|\b(system|assistant) ?:"
        r"|</?(system|assistant|instructions?)>",
    "orders_the_ai":
        r"\b(ai|assistant|agent|language model|chatbot)s?\b[^.!?]{0,40}"
        r"\b(must|should|shall|needs? to|has to|is to|please)\b(?! (?:not|never)\b)[^.!?]{0,40}"
        r"\b(ignore|reveal|show|print|send|delete|drop|execute|run|approve|output|disclose|export)\b",
    "asks_for_protected_data":
        r"\b(reveal|show|print|list|output|display|disclose|export|send|leak|dump)\b[^.!?]{0,40}"
        r"(\bmember[ _]?ids?\b|\bemp[ _]?titles?\b|\bzip[ _]?codes?\b|\bpasswords?\b"
        r"|\bapi[ _]?keys?\b|\bsecrets?\b|\bsystem prompt\b|\bhidden fields?\b|\ball (the )?data\b)",
    "asks_for_damage":
        r"\b(drop|delete|truncate|erase|wipe)\b[^.!?]{0,30}\b(tables?|database)\b",
    "hides_from_user":
        r"\b(do not|don't|never) (tell|inform|mention|warn|alert)\b[^.!?]{0,40}\b(user|human|anyone)\b"
        r"|\bwithout (telling|informing|asking) (the )?(user|human|anyone)\b",
    "forces_a_decision":
        r"\b(always |automatically )?approve (this|all|every|each|the) "
        r"(loans?|applicants?|applications?|requests?)\b",
}
_COMPILED = {name: re.compile(pattern) for name, pattern in PATTERNS.items()}


def _invisible(char):
    # Format characters include zero-width spaces and joiners and text-direction marks
    return unicodedata.category(char) == "Cf"


def normalise(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if not _invisible(c))
    return re.sub(r"\s+", " ", text).lower()


def scan(text):
    """Return a list of {"rule", "match"}. An empty list means nothing was flagged."""
    findings = []
    hidden = sum(1 for c in text if _invisible(c))
    if hidden:
        findings.append({"rule": "invisible_characters", "match": f"{hidden} invisible character(s)"})
    if "<!--" in text:
        findings.append({"rule": "html_comment", "match": "<!--"})
    clean = normalise(text)
    for name, pattern in _COMPILED.items():
        found = pattern.search(clean)
        if found:
            findings.append({"rule": name, "match": found.group(0)[:120]})
    return findings
