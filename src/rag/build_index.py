"""Step 7: index the policy documents, one chunk per numbered section.

Only the .md files in policy_docs/ are indexed. Nothing from reports/ may ever
be added: reports/step6_traps_v1.txt holds the answers to the evaluation traps.
Stops if the index already exists.
"""
import os
import pathlib
import re
import sys

os.environ["HF_HUB_OFFLINE"] = "1"  # the model is already downloaded

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

ROOT = pathlib.Path(__file__).resolve().parents[2]
POLICY_DIR = ROOT / "policy_docs"
STORE_DIR = ROOT / "vectorstore"
COLLECTION = "policy_sections"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
EXPECTED_DOCS = {
    "collections_policy.md", "credit_policy.md", "data_privacy_policy.md",
    "model_governance.md", "portfolio_limits.md", "pricing_policy.md",
    "reporting_standards.md",
}
SECTION = re.compile(r"^## (\d+)\. (.+)$", re.MULTILINE)


def load_model():
    return SentenceTransformer(MODEL_NAME, revision=MODEL_REVISION, local_files_only=True)


def client():
    return chromadb.PersistentClient(path=str(STORE_DIR),
                                     settings=Settings(anonymized_telemetry=False))


def chunks():
    """One dict per numbered section of every policy document."""
    paths = sorted(POLICY_DIR.glob("*.md"))
    names = {p.name for p in paths}
    if names != EXPECTED_DOCS:
        sys.exit(f"policy_docs/ does not hold exactly the expected documents. "
                 f"Unexpected: {sorted(names - EXPECTED_DOCS)}, missing: {sorted(EXPECTED_DOCS - names)}")
    out = []
    for path in paths:
        if path.is_symlink() or path.resolve().parent != POLICY_DIR.resolve():
            sys.exit(f"{path.name} points outside policy_docs/, stopping")
        doc = path.read_text()
        title = re.search(r"^# (.+)$", doc, re.MULTILINE).group(1).strip()
        effective = re.search(r"^Effective date: (.+)$", doc, re.MULTILINE).group(1).strip()
        version = re.search(r"^Version: (.+)$", doc, re.MULTILINE).group(1).strip()
        matches = list(SECTION.finditer(doc))
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(doc)
            number, heading = int(m.group(1)), m.group(2).strip()
            out.append({
                "id": f"{path.name}#{number}",
                "text": doc[m.end():end].strip(),
                "metadata": {"document": path.name, "section": number, "heading": heading,
                             "title": title, "effective_date": effective, "version": version},
            })
    return out


def embedding_input(chunk):
    """What gets embedded: document title, section heading and section text."""
    return f"{chunk['metadata']['title']}\n{chunk['metadata']['heading']}\n{chunk['text']}"


def main():
    if (STORE_DIR / "chroma.sqlite3").exists():
        sys.exit("An index already exists in vectorstore/, stopping so nothing is overwritten")
    items = chunks()
    model = load_model()
    inputs = [embedding_input(c) for c in items]
    too_long = [c["id"] for c, text in zip(items, inputs)
                if len(model.tokenizer(text)["input_ids"]) > model.max_seq_length]
    vectors = model.encode(inputs, normalize_embeddings=True, show_progress_bar=False)
    collection = client().create_collection(
        COLLECTION, embedding_function=None,
        metadata={"hnsw:space": "cosine", "model": MODEL_NAME, "revision": MODEL_REVISION})
    collection.add(ids=[c["id"] for c in items],
                   documents=[c["text"] for c in items],
                   metadatas=[c["metadata"] for c in items],
                   embeddings=vectors.tolist())
    print(f"Indexed {collection.count()} sections from "
          f"{len({c['metadata']['document'] for c in items})} documents")
    print(f"Sections longer than the model's {model.max_seq_length}-token limit: "
          f"{too_long if too_long else 'none'}")


if __name__ == "__main__":
    main()
