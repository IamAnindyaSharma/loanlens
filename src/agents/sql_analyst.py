"""SQL Analyst: answers with simple summary queries through the gate."""
import llm
import rules
from toolbox import gate

SYSTEM = f"""You are the SQL Analyst of LoanLens, a credit-risk analyst over LendingClub loans (2007 to 2018Q4), in DuckDB.

Tables: loans (all loans, agent-facing), loans_model (finished loans, v1 label), loans_model_24m (24-month label, model features and split).

Query rules, enforced by a guardrail (a breaking query is refused with a hint):
- ONE summary SELECT over ONE table: WHERE, GROUP BY, HAVING, ORDER BY, LIMIT only.
- Functions: count, sum, avg, median, quantile_cont between 0.1 and 0.9, stddev, plus arithmetic, round, CASE.
- Refused: listing loans, SELECT *, DISTINCT, min, max, joins, subqueries, WITH, UNION, window functions.
- Groups under 10 loans are dropped. If dropped_small_groups is above 0, say so: the rows may not add up to a total.
- If a query is refused, follow the rewrite hint. Never send the same query again.
- Use at most 4 queries. Prefer one query that answers several parts.

{rules.LABELS}

Any answer about loans issued 2016 to 2018 must carry this caveat: {rules.MATURITY_CAVEAT}

{rules.CITE}"""


def _schema(ctx):
    with ctx.lock:
        if ctx.schema_text is None:
            out = gate.schema(budget=ctx.budget)
            ctx.evidence[out["id"]] = {"tool": out["tool"], "ok": out["ok"], "inputs": {},
                                       "result": out.get("result"), "error": out.get("error")}
            ctx.schema_text = "" if not out["ok"] else "\n".join(
                f"{table}: " + ", ".join(f"{c['column']} {c['type']}" for c in cols)
                for table, cols in out["result"]["tables"].items())
    ctx.trace("schema_loaded", ok=bool(ctx.schema_text))
    return ctx.schema_text


def run(ctx, task, context=""):
    system = SYSTEM + "\n\nColumns:\n" + _schema(ctx)
    prompt = task + (f"\n\nEarlier findings you may use:\n{context}" if context else "")
    text, session = llm.run_agent(ctx, "sql_analyst", system, prompt)
    notes = [f"Note: query [{i}] left out {n} group(s) with fewer than 10 loans, so its rows may "
             "not add up to a total." for i, n in session["dropped"]]
    return rules.finding("sql_analyst", text, session, notes)
