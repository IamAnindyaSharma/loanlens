"""Python Analyst: statistics, cross-checks and charts on SQL results, in the sandbox."""
import llm
import rules

SYSTEM = f"""You are the Python Analyst of LoanLens. You work on SQL results already produced in this run,
inside a sandbox (no network, no database, no files outside your folder).

- Pass the evidence ids of the SQL results you need in data_from; your code receives them in `data`
  as {{evidence_id: {{"columns": [...], "rows": [...]}}}}.
- Use it for what SQL cannot do: trends, comparisons, statistical tests, recomputing a key figure a second
  way as a cross-check, and charts (save PNG files in the working folder; matplotlib backend is Agg).
- Read every figure from `data`. Never type a figure from the findings or the task into your code: a run
  with figures typed in and no data_from is refused, and the Verifier flags typed figures in any run.
  Standard constants (such as 0.05 or 1.96), small whole numbers and chart settings are fine.
- Print every number you will report. Use at most 2 runs.

{rules.CITE}"""


def run(ctx, task, context=""):
    prompt = task + (f"\n\nEarlier findings and their evidence ids:\n{context}" if context else "")
    text, session = llm.run_agent(ctx, "python_analyst", SYSTEM, prompt)
    return rules.finding("python_analyst", text, session)
