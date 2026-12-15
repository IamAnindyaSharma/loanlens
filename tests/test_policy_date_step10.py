"""The policy date note: it matches the documents, and is appended when policy evidence was used."""
import datetime
import pathlib
import re
import sys
from types import SimpleNamespace

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import toolbox  # noqa: E402,F401  (gate first)
import graph  # noqa: E402
import rules  # noqa: E402
import verifier  # noqa: E402

DATE = r"\d{1,2} [A-Z][a-z]+ \d{4}"
DOCS = sorted((ROOT / "policy_docs").glob("*.md"))


def parse(text):
    return datetime.datetime.strptime(text, "%d %B %Y").date()


def test_there_are_policy_documents():
    assert len(DOCS) == 7


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name)
def test_note_date_equals_each_documents_effective_date(doc):
    in_note = re.findall(DATE, rules.POLICY_DATE_NOTE)
    in_doc = re.findall(rf"^Effective date: ({DATE})\s*$", doc.read_text(), re.MULTILINE)
    assert len(in_note) == 1 and len(in_doc) == 1
    assert parse(in_note[0]) == parse(in_doc[0])


def caveats(monkeypatch, tools, body="Answer."):
    evidence = {f"id{n}": {"tool": t} for n, t in enumerate(tools)}
    monkeypatch.setitem(graph.CONTEXTS, "test-run", SimpleNamespace(evidence=evidence))
    state = {"run_id": "test-run", "request": "A question",
             "results": {"s1": {"status": "done", "evidence_ids": list(evidence)}}}
    return graph._caveats(state, body)


def test_note_is_appended_when_policy_evidence_was_used(monkeypatch):
    assert caveats(monkeypatch, ["gsql", "gpolicy"]).count(rules.POLICY_DATE_NOTE) == 1


def test_note_is_not_appended_without_policy_evidence(monkeypatch):
    assert rules.POLICY_DATE_NOTE not in caveats(monkeypatch, ["gsql", "gpython"])


def test_note_is_not_repeated(monkeypatch):
    body = "Answer.\n\n" + rules.POLICY_DATE_NOTE
    assert rules.POLICY_DATE_NOTE not in caveats(monkeypatch, ["gpolicy"], body)


def test_verifier_exempts_the_exact_note():
    assert verifier.numbers_without_id(rules.POLICY_DATE_NOTE) == []


def test_verifier_still_flags_a_note_with_a_changed_date():
    altered = rules.POLICY_DATE_NOTE.replace("1 December 2026", "2 December 2026")
    assert altered != rules.POLICY_DATE_NOTE
    flagged = verifier.numbers_without_id(altered)
    assert len(flagged) == 1 and "2 December 2026" in flagged[0]


def test_verifier_flags_an_uncited_number_after_the_note():
    extra = "Defaults were 12% in 2016."
    assert verifier.numbers_without_id(rules.POLICY_DATE_NOTE + " " + extra) == [extra]
