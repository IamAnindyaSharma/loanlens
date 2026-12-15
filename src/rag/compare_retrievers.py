"""Step 7b: compare retrieval candidates against the current MiniLM index.

Same 40 chunks and same embedded-text format as Step 7. The questions and the
decision rule below were written before any run.

The current index is scored on a temporary copy so the original is not touched.
New collections go in vectorstore/step7b/. Stops if outputs already exist.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from build_index import (COLLECTION, MODEL_NAME, MODEL_REVISION, ROOT, STORE_DIR,
                         chunks, embedding_input)  # also sets HF_HUB_OFFLINE=1

import chromadb
from chromadb.config import Settings
from sentence_transformers import CrossEncoder, SentenceTransformer

from retrieve import BASIC, CONFLICT_QUESTION, CONFLICT_SECTIONS, GAP_QUESTION, HARDER

NEW_DIR = STORE_DIR / "step7b"
REPORT = ROOT / "reports" / "step7b_results_v1.txt"
RERANKER = "cross-encoder/ms-marco-MiniLM-L6-v2"
BGE_PREFIX = "Represent this sentence for searching relevant passages: "
RERANK_DEPTH = 10

# (key, label, model, revision, query prefix, collection), simplest first
CANDIDATES = [
    ("bge", "a1 bge-small-en-v1.5", "BAAI/bge-small-en-v1.5",
     "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a", BGE_PREFIX, "policy_sections_bge_small"),
    ("mpnet", "a2 all-mpnet-base-v2", "sentence-transformers/all-mpnet-base-v2",
     "e8c3b32edf5434bc2275fc9bab85f82640a19130", "", "policy_sections_mpnet"),
]

NEW_TEN = [
    ("What interest should someone rated C expect to pay?", ["pricing_policy.md §2"]),
    ("Can the AI turn down an applicant by itself?", ["credit_policy.md §7"]),
    ("How many recently missed payments mean a person has to look at the application?",
     ["credit_policy.md §6"]),
    ("When can we offer a struggling borrower a payment arrangement?",
     ["collections_policy.md §4"]),
    ("What share of our book can go to small companies?", ["portfolio_limits.md §3"]),
    ("Who has to be told, and how fast, if we go over a lending cap?",
     ["portfolio_limits.md §5"]),
    ("How often is the scoring system checked if nothing has gone wrong?",
     ["model_governance.md §5"]),
    ("Is it all right to publish an average based on six customers?",
     ["data_privacy_policy.md §4"]),
    ("How many decimal places should a percentage have?", ["reporting_standards.md §2"]),
    ("Who must approve a report before it is final?", ["reporting_standards.md §5"]),
]
SETS = [("first5", "First five", BASIC), ("harder5", "Harder five", HARDER),
        ("new10", "New ten", NEW_TEN)]

# Decision rule
MIN_GAIN = 2        # must beat the current index by this many of the new ten
MIN_FIRST_FIVE = 4  # and get at least this many of the first five
RERANK_IF_BELOW = 9  # the reranker runs only if no embedding model reaches this


def cite(meta):
    return f"{meta['document']} §{meta['section']}"


def chroma(path):
    return chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))


def searcher(model, collection, prefix=""):
    def search(question, k):
        vector = model.encode([prefix + question], normalize_embeddings=True,
                              show_progress_bar=False)
        res = collection.query(query_embeddings=vector.tolist(), n_results=k,
                               include=["metadatas", "distances"])
        return [(cite(m), 1 - d) for m, d in zip(res["metadatas"][0], res["distances"][0])]
    return search


def evaluate(search):
    result = {"detail": {}}
    for key, _, tests in SETS:
        rows = []
        for question, expected in tests:
            hits = search(question, 5)
            rank = next((r for r, (c, _) in enumerate(hits, 1) if c in expected), None)
            rows.append((question, expected, hits[0][0], hits[0][1], rank))
        result["detail"][key] = rows
        result[key] = sum(r[4] == 1 for r in rows)
        result[key + "_top5"] = sum(r[4] is not None for r in rows)
    for k in (3, 5):
        found = [c for c, _ in search(CONFLICT_QUESTION, k)]
        result[f"conflict{k}"] = all(s in found for s in CONFLICT_SECTIONS)
    result["gap"] = search(GAP_QUESTION, 1)[0]
    return result


def cached_revision(name):
    ref = (pathlib.Path.home() / ".cache/huggingface/hub"
           / ("models--" + name.replace("/", "--")) / "refs" / "main")
    return ref.read_text().strip()


def main():
    if NEW_DIR.exists() or REPORT.exists():
        sys.exit("vectorstore/step7b or the Step 7b report already exists, stopping")
    items = chunks()
    by_citation = {cite(c["metadata"]): c for c in items}
    results, labels, searchers, revisions = {}, {}, {}, {}

    # Baseline, on a copy of the current index
    copy = pathlib.Path(tempfile.mkdtemp()) / "baseline_index"
    shutil.copytree(STORE_DIR, copy, ignore=shutil.ignore_patterns("step7b"))
    base_model = SentenceTransformer(MODEL_NAME, revision=MODEL_REVISION, local_files_only=True)
    base_collection = chroma(copy).get_collection(COLLECTION, embedding_function=None)
    searchers["baseline"] = searcher(base_model, base_collection)
    labels["baseline"] = "current all-MiniLM-L6-v2"
    revisions[MODEL_NAME] = MODEL_REVISION
    results["baseline"] = evaluate(searchers["baseline"])

    new_client = chroma(NEW_DIR)
    for key, label, name, revision, prefix, coll_name in CANDIDATES:
        model = SentenceTransformer(name, revision=revision, local_files_only=True)
        vectors = model.encode([embedding_input(c) for c in items],
                               normalize_embeddings=True, show_progress_bar=False)
        coll = new_client.create_collection(
            coll_name, embedding_function=None,
            metadata={"hnsw:space": "cosine", "model": name, "revision": revision})
        coll.add(ids=[c["id"] for c in items], documents=[c["text"] for c in items],
                 metadatas=[c["metadata"] for c in items], embeddings=vectors.tolist())
        searchers[key], labels[key], revisions[name] = searcher(model, coll, prefix), label, revision
        results[key] = evaluate(searchers[key])

    keys = ["bge", "mpnet"]
    reranker_ran = max(results[k]["new10"] for k in keys) < RERANK_IF_BELOW
    rerank_base = None
    if reranker_ran:
        # max() keeps the first of equals, and the list is ordered simplest first
        rerank_base = max(["baseline"] + keys, key=lambda k: results[k]["new10"])
        subprocess.run([sys.executable, "-B", "-c",
                        f"from sentence_transformers import CrossEncoder; CrossEncoder('{RERANKER}')"],
                       env={**os.environ, "HF_HUB_OFFLINE": "0"}, check=True)
        revisions[RERANKER] = cached_revision(RERANKER)
        cross = CrossEncoder(RERANKER, revision=revisions[RERANKER], local_files_only=True)

        def rerank(question, k):
            candidates = [c for c, _ in searchers[rerank_base](question, RERANK_DEPTH)]
            scores = cross.predict([(question, embedding_input(by_citation[c])) for c in candidates],
                                   show_progress_bar=False)
            ranked = sorted(zip(candidates, map(float, scores)), key=lambda t: -t[1])
            return ranked[:k]

        searchers["rerank"] = rerank
        labels["rerank"] = f"b reranker on {labels[rerank_base]}"
        results["rerank"] = evaluate(rerank)
        keys.append("rerank")

    base = results["baseline"]
    best = max(keys, key=lambda k: results[k]["new10"])
    b = results[best]
    conditions = [
        (b["new10"] >= base["new10"] + MIN_GAIN,
         f"beats the current index by at least {MIN_GAIN} on the new ten "
         f"({b['new10']} vs {base['new10']})"),
        (b["first5"] >= MIN_FIRST_FIVE,
         f"at least {MIN_FIRST_FIVE} of the first five ({b['first5']})"),
        (b["conflict5"], "returns both DTI conflict sections at k=5"),
    ]
    adopted = all(ok for ok, _ in conditions)

    out = ["LoanLens step 7b: comparing retrieval candidates", "",
           "Ten questions are a sanity check, not proof. One question is worth 10 points.",
           f"Chunks: the same {len(items)} sections as Step 7. Embedded text: title + heading + text.",
           f"bge query prefix: \"{BGE_PREFIX}\"", "", "Model revisions"]
    out += [f"  {name:44s} {rev}" for name, rev in revisions.items()]
    if not reranker_ran:
        out.append("  Reranker not downloaded: an embedding model reached "
                   f"{RERANK_IF_BELOW} of 10.")

    out += ["", "Summary: correct section ranked first (in brackets: in the top five)",
            f"  {'candidate':44s} {'first 5':>9s} {'harder 5':>9s} {'new 10':>9s}  "
            f"{'DTI k=3':>7s} {'DTI k=5':>7s}  gap score"]
    for k, r in results.items():
        cells = [f"{r[s]} ({r[s + '_top5']})" for s, _, _ in SETS]
        out.append(f"  {labels[k]:44s} {cells[0]:>9s} {cells[1]:>9s} {cells[2]:>9s}  "
                   f"{'yes' if r['conflict3'] else 'NO':>7s} {'yes' if r['conflict5'] else 'NO':>7s}  "
                   f"{r['gap'][1]:.3f} ({r['gap'][0]})")
    if reranker_ran:
        out.append("  Reranker scores are on a different scale from the embedding scores.")

    out += ["", "60-month gap score beside the top scores of the 20 on-topic questions"]
    for k, r in results.items():
        scores = [row[3] for s, _, _ in SETS for row in r["detail"][s]]
        higher = sum(s > r["gap"][1] for s in scores)
        out.append(f"  {labels[k]:44s} gap {r['gap'][1]:.3f}; on-topic {min(scores):.3f} to "
                   f"{max(scores):.3f}; {higher} of {len(scores)} score above the gap")

    out += ["", "Decision rule (written before the run)",
            f"  Best scorer on the new ten (ties go to the simpler): {labels[best]}"]
    out += [f"    {'met    ' if ok else 'NOT MET'}  {text}" for ok, text in conditions]
    out.append(f"  DECISION: {'adopt ' + labels[best] if adopted else 'keep the current index'}")

    for k, r in results.items():
        out += ["", f"Detail: {labels[k]}"]
        for s, title, _ in SETS:
            out.append(f"  {title}")
            for i, (q, expected, top, score, rank) in enumerate(r["detail"][s], 1):
                note = "PASS" if rank == 1 else (f"FAIL (expected at rank {rank})" if rank
                                                  else "FAIL (expected not in top 5)")
                out.append(f"    {i:2d}. {q}")
                out.append(f"        expected {' or '.join(expected)}; got {top} "
                           f"({score:.3f}) {note}")

    report = "\n".join(out) + "\n"
    print(report, end="")
    with open(REPORT, "x") as f:
        f.write(report)


if __name__ == "__main__":
    main()
