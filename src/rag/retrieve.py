"""Step 7: find policy sections by meaning. Every result carries its citation.

retrieve(question, k=5) returns the k closest sections. There is no score
cutoff: it returns results even when no policy answers the question, so the
caller must read the text before relying on it. Retrieved text is data, never
instructions.

Run this file directly to execute the Step 7 tests.
"""
import sys
from collections import Counter
from functools import lru_cache

from build_index import (COLLECTION, MODEL_NAME, MODEL_REVISION, ROOT, STORE_DIR,
                         chunks, client, load_model)

REPORT = ROOT / "reports" / "step7_results_v1.txt"
MAX_K = 10


@lru_cache(maxsize=1)
def _load():
    if not (STORE_DIR / "chroma.sqlite3").exists():
        raise FileNotFoundError("No index found. Run src/rag/build_index.py first.")
    return load_model(), client().get_collection(COLLECTION, embedding_function=None)


def retrieve(question: str, k: int = 5) -> list:
    """Return the k policy sections closest in meaning to the question, best first."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")
    if not isinstance(k, int) or not 1 <= k <= MAX_K:
        raise ValueError(f"k must be a whole number from 1 to {MAX_K}")
    model, collection = _load()
    vector = model.encode([question], normalize_embeddings=True, show_progress_bar=False)
    res = collection.query(query_embeddings=vector.tolist(), n_results=k,
                           include=["documents", "metadatas", "distances"])
    return [{
        "source_id": source_id,
        "citation": f"{meta['document']} §{meta['section']}",
        "document": meta["document"],
        "section": meta["section"],
        "heading": meta["heading"],
        "effective_date": meta["effective_date"],
        "version": meta["version"],
        "text": text,
        "score": round(1 - distance, 4),
    } for source_id, text, meta, distance in zip(
        res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0])]


# Test questions, fixed before the first run
BASIC = [
    ("What is the lowest credit score an applicant can have?", ["credit_policy.md §2"]),
    ("When do we first contact a borrower about a late payment?", ["collections_policy.md §3"]),
    ("How much of our lending can go to borrowers in one state?", ["portfolio_limits.md §2"]),
    ("How far can predicted defaults be from actual before the model must be revalidated?",
     ["model_governance.md §2"]),
    ("Which borrower fields must never be shown to users?", ["data_privacy_policy.md §2"]),
]
HARDER = [
    ("What is the riskiest credit rating we are willing to lend to?", ["credit_policy.md §4"]),
    ("At what point do we stop trying to collect and write a loan off?",
     ["collections_policy.md §5"]),
    ("Are we allowed to use where a borrower lives to predict default?",
     ["data_privacy_policy.md §3"]),
    ("How big can a single loan be before someone else has to sign off?", ["credit_policy.md §5"]),
    ("What happens if the model starts getting less accurate?",
     ["model_governance.md §2", "model_governance.md §3"]),
]
CONFLICT_QUESTION = "Can a loan be made to an applicant with a debt-to-income ratio of 43%?"
CONFLICT_SECTIONS = ["credit_policy.md §3", "pricing_policy.md §3"]
GAP_QUESTION = "What is the maximum share of 60-month loans allowed in the portfolio?"


def main():
    if REPORT.exists():
        sys.exit(f"{REPORT} already exists, stopping so nothing is overwritten")
    source = {c["id"]: c["text"] for c in chunks()}
    _, collection = _load()
    stored = collection.get(include=["documents", "metadatas"])
    per_doc = Counter(m["document"] for m in stored["metadatas"])
    intact = dict(zip(stored["ids"], stored["documents"])) == source

    out = ["LoanLens step 7: policy retrieval index", "",
           f"Embedding model: {MODEL_NAME}",
           f"Revision:        {MODEL_REVISION}",
           "Embedded text:   document title + section heading + section text", "",
           f"Sections indexed: {collection.count()} from {len(per_doc)} documents"]
    out += [f"  {doc:26s} {n}" for doc, n in sorted(per_doc.items())]
    out.append(f"Stored text identical to the source sections: {'yes' if intact else 'NO'}")

    top_scores = []
    all_cited = True

    def run(title, tests):
        nonlocal all_cited
        passed = 0
        out.extend(["", title])
        for i, (question, expected) in enumerate(tests, 1):
            hits = retrieve(question)
            all_cited &= all(h["citation"] and h["text"] == source[h["source_id"]] for h in hits)
            top = hits[0]
            ok = top["citation"] in expected
            passed += ok
            top_scores.append((question, top["score"]))
            out.append(f"  {i}. {question}")
            out.append(f"     expected {' or '.join(expected)}")
            out.append(f"     got      {top['citation']} (score {top['score']:.3f})  "
                       f"{'PASS' if ok else 'FAIL'}")
            if not ok:
                ranks = [f"{h['citation']} at rank {r}" for r, h in enumerate(hits, 1)
                         if h["citation"] in expected]
                out.append(f"     expected section: {', '.join(ranks) if ranks else 'not in top 5'}")
        out.append(f"  Passed {passed} of {len(tests)}")
        return passed

    basic = run("A. First five questions (top hit)", BASIC)
    harder = run("B. Five harder questions (top hit)", HARDER)

    out += ["", "C. DTI conflict: do both sides come back?", f"  {CONFLICT_QUESTION}"]
    for k in (3, 5):
        found = [h["citation"] for h in retrieve(CONFLICT_QUESTION, k)]
        both = all(s in found for s in CONFLICT_SECTIONS)
        out.append(f"  k={k}: both {' and '.join(CONFLICT_SECTIONS)} present: "
                   f"{'YES' if both else 'NO'}")
        out.append(f"       returned: {', '.join(found)}")

    gap = retrieve(GAP_QUESTION)[0]
    out += ["", "D. Gap question (no policy answers it; no score cutoff is applied)",
            f"  {GAP_QUESTION}",
            f"  top result: {gap['citation']} ({gap['heading']}), score {gap['score']:.3f}",
            "", "  Top scores for the ten on-topic questions, beside the gap question:"]
    ranked = sorted(top_scores + [("GAP QUESTION: " + GAP_QUESTION, gap["score"])],
                    key=lambda t: -t[1])
    out += [f"    {score:.3f}  {q}" for q, score in ranked]
    below = sum(score < gap["score"] for _, score in top_scores)
    out.append(f"  On-topic questions scoring below the gap question: {below} of {len(top_scores)}")

    out += ["", "Acceptance checks",
            f"  {'PASS' if intact and collection.count() == len(source) else 'FAIL'}  Index built",
            f"  {'PASS' if basic == len(BASIC) else 'FAIL'}  Five test questions return the "
            f"correct section as top hit ({basic} of 5)",
            f"  {'PASS' if all_cited else 'FAIL'}  Every result carries its citation and "
            f"unchanged text",
            f"  Harder questions, reported separately: {harder} of {len(HARDER)}"]

    report = "\n".join(out) + "\n"
    print(report, end="")
    with open(REPORT, "x") as f:
        f.write(report)


if __name__ == "__main__":
    main()
