"""Step 11: record a SHA-256 for every policy section, chunked exactly as build_index.py does.

    .venv/bin/python src/rag/policy_manifest.py

Writes reports/step11_policy_manifest_v1.json and refuses to overwrite it. Reads only the
.md files in policy_docs/. Does not open the vector index and loads no model: chunks() is a
copy of build_index.chunks(), because importing build_index loads sentence-transformers
(torch) and chromadb. A test checks that both give identical sections.

The Verifier hashes the text of every policy section a retrieval returns and refuses any
section whose hash differs from this manifest. That catches a changed index, and policy
files changed after the index was built.
"""
import datetime
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
POLICY_DIR = ROOT / "policy_docs"
OUT = ROOT / "reports" / "step11_policy_manifest_v1.json"
EXPECTED_DOCS = {
    "collections_policy.md", "credit_policy.md", "data_privacy_policy.md",
    "model_governance.md", "portfolio_limits.md", "pricing_policy.md",
    "reporting_standards.md",
}
SECTION = re.compile(r"^## (\d+)\. (.+)$", re.MULTILINE)


# ---- copied from build_index.chunks(); keep identical (tests/test_policy_manifest_step11.py)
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
# ---- end of copy


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def manifest():
    sections = [{"citation": f"{c['metadata']['document']} §{c['metadata']['section']}",
                 "source_id": c["id"], "document": c["metadata"]["document"],
                 "section": c["metadata"]["section"], "heading": c["metadata"]["heading"],
                 "text_sha256": sha256(c["text"])} for c in chunks()]
    documents = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(POLICY_DIR.glob("*.md"))}
    return {"built": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "hash": "SHA-256 of the section text as indexed (UTF-8)",
            "documents": documents, "sections": sections}


def main():
    if OUT.exists():
        sys.exit(f"{OUT.relative_to(ROOT)} already exists, stopping so nothing is overwritten")
    found = manifest()
    with open(OUT, "x") as f:
        json.dump(found, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(found['sections'])} sections from "
          f"{len(found['documents'])} documents")


if __name__ == "__main__":
    main()
