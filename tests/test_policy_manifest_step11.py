"""Step 11: the policy manifest. Same sections as build_index.py; no model, no vector index."""
import ast
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "rag"))

import policy_manifest as pm  # noqa: E402

BUILD_INDEX = ROOT / "src" / "rag" / "build_index.py"


def build_index_chunks():
    """build_index.chunks(), run on its own: read from the source file, without importing torch or chromadb."""
    tree = ast.parse(BUILD_INDEX.read_text())
    namespace = {"re": re, "sys": sys, "pathlib": pathlib, "POLICY_DIR": ROOT / "policy_docs"}
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) in ("EXPECTED_DOCS", "SECTION"):
            exec(compile(ast.Module([node], []), str(BUILD_INDEX), "exec"), namespace)
        if isinstance(node, ast.FunctionDef) and node.name == "chunks":
            exec(compile(ast.Module([node], []), str(BUILD_INDEX), "exec"), namespace)
            original = node
    return namespace["chunks"](), original


def test_copied_chunker_gives_identical_sections():
    theirs, _ = build_index_chunks()
    assert pm.chunks() == theirs and len(theirs) == 40


def test_copied_chunker_code_is_identical():
    _, original = build_index_chunks()
    copy = next(n for n in ast.parse(pathlib.Path(pm.__file__).read_text()).body
                if isinstance(n, ast.FunctionDef) and n.name == "chunks")
    assert ast.dump(copy) == ast.dump(original)
    assert pm.EXPECTED_DOCS == {"collections_policy.md", "credit_policy.md", "data_privacy_policy.md",
                                "model_governance.md", "portfolio_limits.md", "pricing_policy.md",
                                "reporting_standards.md"}


def test_manifest_script_loads_no_model_and_no_index():
    imported = {a.name.split(".")[0] for n in ast.walk(ast.parse(pathlib.Path(pm.__file__).read_text()))
                if isinstance(n, (ast.Import, ast.ImportFrom))
                for a in (n.names if isinstance(n, ast.Import) else [ast.alias(n.module or "")])}
    assert not imported & {"chromadb", "sentence_transformers", "torch", "build_index", "retrieve"}
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'src/rag'); import policy_manifest; "
                          "print(any(m in sys.modules for m in ('torch', 'chromadb', 'sentence_transformers')))"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_manifest_file_matches_the_policy_documents():
    stored = json.loads(pm.OUT.read_text())
    assert len(stored["sections"]) == 40
    by_citation = {s["citation"]: s["text_sha256"] for s in stored["sections"]}
    for chunk in pm.chunks():
        citation = f"{chunk['metadata']['document']} §{chunk['metadata']['section']}"
        assert by_citation[citation] == hashlib.sha256(chunk["text"].encode()).hexdigest()
    for name, digest in stored["documents"].items():
        assert hashlib.sha256((pm.POLICY_DIR / name).read_bytes()).hexdigest() == digest


def test_manifest_script_refuses_to_overwrite():
    out = subprocess.run([sys.executable, "src/rag/policy_manifest.py"], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode != 0 and "already exists" in out.stderr
