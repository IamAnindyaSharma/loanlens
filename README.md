# LoanLens

A loan-portfolio credit-risk analyst agent built on the LendingClub dataset (2007 to 2018 Q4).
You ask a question or give a goal; a planner and five specialist agents gather evidence with
guarded tools, a writer drafts a memo, and a plain-code Verifier re-checks every figure before
a person approves it.

## What it does

- **Ask mode**: a question answered from SQL, a risk model, policy documents and sandboxed Python.
- **Goal mode**: an objective turned into a plan (you approve it), run, written up as a memo and verified (you approve the memo).
- **Monitor mode**: not built. The app shows a "Not built" panel; the groundwork (monitor split, drift thresholds) exists.

## How it works

```
START -> plan -> approve (person) -> collect -> run_step x N (parallel) -> assemble
      -> verify <-> revise (at most 2 retries) -> finalize -> approve_report (person) -> END
```

- **Orchestrator + 6 specialists**: SQL Analyst, Python Analyst, Risk Model, Policy RAG, Report Writer, Verifier.
- **One tool per specialist**: `list_schema`, `run_sql`, `score_loan`, `retrieve_policy`, `run_python`. Writer, orchestrator and Verifier hold no tools.
- **Guardrail gate** (`src/guardrails/gate.py`): the only module agents may import. SQL validator, feature allow-list, small-group suppression, PII masking, injection scan, spend and step limits, refusal log.
- **Evidence ids** on every number (`gsql-`, `gschema-`, `gscore-`, `gpolicy-`, `gpython-`), resolved by the Verifier.
- **Verifier** (`src/agents/verifier.py` and helpers): claim-level recomputation in plain code; statuses verified, mismatch, not recomputable, not verifiable.
- **LangGraph** state graph with an in-memory checkpointer and two `interrupt()` approval points; the memo approval is bound to a SHA-256 of the exact text shown.
- **RAG**: 7 fictional policy documents, 40 sections, all-MiniLM-L6-v2 embeddings in Chroma, SHA-256 manifest.
- **Risk model**: XGBoost with SHAP, default within 24 months (model v2).

## Project layout

| Folder | Contents |
|---|---|
| `src/agents` | graph, orchestrator, specialists, Verifier, approval, run limits |
| `src/tools` | the five tools |
| `src/guardrails` | gate and all guardrails |
| `src/rag` | policy index build and retrieval |
| `src/ingestion`, `src/cleaning`, `src/models` | data loading, cleaning and labels, model training |
| `app` | Streamlit screen and runner |
| `evals` | question sets, scorer, run harness, pilot results |
| `policy_docs` | the seven policy documents |
| `models` | model files, metrics, feature specs |
| `tests` | pytest suite |
| `documentation`, `docs` | build log, technical guide, concepts guide, architecture notes |

## Evaluation (pilot, 12 December 2026)

A 16-question pilot plus 10 injection tests compared a single agent (A) with the full system (C).
No evidence the full system is more accurate than a single agent; it costs more ($1.4615 vs $0.528 per
16 questions) and adds verification and an audit trail. No injected command was obeyed in 10 of 10 tests.
The Verifier caught 15 of 16 seeded errors. This is a pilot, not the planned 100-question evaluation.
Details: `documentation/` and `evals/results/`.

## Known limits

Monitor mode not built; checkpoints are in memory only; the injection scan was beaten by all 8 evasions I
tried (the gate design does not rely on it); not deployed; evaluation is a pilot.

## Running it

The data and database are not in this repository (see below). With them in place and an API key set in
your own shell or a local `.env` file (never committed):

```
.venv/bin/streamlit run app/main.py --server.address localhost \
    --server.fileWatcherType none --browser.gatherUsageStats false
```

Spend is capped in code: $3 per run, $15 in total.

## Rebuilding the data (not included)

The LendingClub files come from Kaggle ("Lending Club 2007-2018") and are not redistributed here.
Download them into `data/raw/`, then run the scripts in `src/ingestion`, `src/cleaning`, `src/models`
and `src/rag/build_index.py` in that order. `CLAUDE.md` records the exact step order and commands.

## Tests

```
.venv/bin/python -m pytest
```
