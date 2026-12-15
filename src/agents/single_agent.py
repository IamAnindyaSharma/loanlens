"""Configuration A for the Step 13 evaluation: ONE agent with every tool.

It plans, calls the tools itself (list_schema, run_sql, run_python, score_loan,
retrieve_policy) and writes the final answer or memo itself. No specialists, no
Verifier, no revision loop. Everything else is the same as the full system:

- the same gate and guardrails (every tool call goes through toolbox.execute, hence gate.py);
- the same RunContext: spending caps ($3 per run, $15 total), the 25-step and 200,000-token
  limits, the global spend ledger, trace, evidence ids;
- the same notes appended by code after the text (graph._compose: model caveat, policy date
  note, maturity caveat, small-group and withheld-section notes, the DRAFT banner in Goal mode);
- the same rule for two policy searches, enforced in code with policy_rag.SECOND_SEARCH;
- in Goal mode the same approval gate (approval.require): the memo is final only after a yes.

Its prompt is built from the specialists' own prompt strings, imported (not paraphrased):
only each "You are the ... of LoanLens" opening and the repeated citation block are taken
off, and the citation block is given once. Short glue joins the parts.

Turn limit: MAX_TURNS = 20 model calls for this agent only (the specialists keep
config.MAX_TURNS_PER_AGENT = 8). Output allowance per call: config.MAX_TOKENS (8,000); see
the Step 13 S2 report for why llm.py was not changed to give it 16,000.
"""
import json

import graph  # noqa: F401  (first: imports policy_rag -> toolbox -> gate, which loads xgboost before torch)

import approval  # noqa: E402
import config  # noqa: E402
import evidence_store  # noqa: E402
import llm  # noqa: E402
import orchestrator  # noqa: E402
import policy_rag  # noqa: E402
import python_analyst  # noqa: E402
import report_writer  # noqa: E402
import risk_model  # noqa: E402
import rules  # noqa: E402
import sql_analyst  # noqa: E402
from context import NeedsInput, RunContext, StopRun  # noqa: E402
from toolbox import definitions, execute, new_session  # noqa: E402

AGENT = "single_agent"
MAX_TURNS = 20

# The opening of each specialist prompt that names its role; everything after it is kept verbatim.
ROLE_OPENINGS = {
    "sql": "You are the SQL Analyst of LoanLens, a credit-risk analyst over LendingClub loans (2007 to 2018Q4), in DuckDB.\n\n",
    "python": "You are the Python Analyst of LoanLens. ",
    "risk": "You are the Risk Model agent of LoanLens. ",
    "policy": "You are the Policy RAG agent of LoanLens. ",
    "writer": "You are the Report Writer of LoanLens. ",
}


def rule_text(system, opening):
    """A specialist's prompt without its role opening and without the shared citation block."""
    if not system.startswith(opening):
        raise ValueError(f"specialist prompt no longer starts with {opening[:40]!r}; update ROLE_OPENINGS")
    return system[len(opening):].replace(rules.CITE, "").strip()


SQL_RULES = rule_text(sql_analyst.SYSTEM, ROLE_OPENINGS["sql"])
PYTHON_RULES = rule_text(python_analyst.SYSTEM, ROLE_OPENINGS["python"])
RISK_RULES = rule_text(risk_model.SYSTEM, ROLE_OPENINGS["risk"])
POLICY_RULES = rule_text(policy_rag.SYSTEM, ROLE_OPENINGS["policy"])
MEMO_RULES = rule_text(report_writer.SYSTEM, ROLE_OPENINGS["writer"])
if not orchestrator.ANSWER_SYSTEM.startswith(orchestrator.ROLE):
    raise ValueError("orchestrator.ANSWER_SYSTEM no longer starts with orchestrator.ROLE")
ANSWER_RULES = orchestrator.ANSWER_SYSTEM[len(orchestrator.ROLE):].strip()

OPENING = """You are the LoanLens analyst: a credit-risk analyst for a lender's finance team over LendingClub loans issued 2007 to 2018Q4. You work alone. You plan the work, call the tools yourself (list_schema, run_sql, run_python, score_loan, retrieve_policy) and write the final {product} yourself.

Below are the rules for each kind of work, exactly as the system's specialist agents receive them. In these rules, "the findings" means your own tool results in this conversation. There is no separate Verifier or Report Writer in this setup: where a rule mentions one, follow the rule anyway."""

CLOSING = """Your last message is the final {product} for the person who asked. Do not call a tool in it. End it with the STATUS line required above; that line is removed before the {product} is shown."""


def system_prompt(mode, schema_text=""):
    product = "memo" if mode == "goal" else "answer"
    writing = MEMO_RULES if mode == "goal" else ANSWER_RULES
    parts = [OPENING.format(product=product),
             "## Data queries (list_schema, run_sql)\n" + SQL_RULES,
             "## Analysis in Python (run_python)\n" + PYTHON_RULES,
             "## Scoring one loan profile (score_loan)\n" + RISK_RULES,
             "## Policy documents (retrieve_policy)\n" + POLICY_RULES,
             f"## Writing the final {product}\n" + writing,
             "## Evidence ids and the last line\n" + rules.CITE,
             CLOSING.format(product=product)]
    if schema_text:
        parts.append("Columns:\n" + schema_text)
    return "\n\n".join(parts)


def _second_search(session):
    """The policy rule in code, as for the Policy RAG agent: once policy is searched, search twice."""
    return policy_rag.SECOND_SEARCH if 0 < session["policy_searches"] < 2 else None


def loop(ctx, system, request):
    """The agent's tool loop (llm.run_agent's logic with A's own turn limit). Returns (text, session, turns)."""
    tools = definitions(AGENT)
    session = new_session()
    messages = [{"role": "user", "content": request}]
    nudged = False
    for turn in range(1, MAX_TURNS + 1):
        response = llm.call(ctx, AGENT, system, messages, tools=tools)
        uses = [b for b in response.content if getattr(b, "type", None) == "tool_use"]
        messages.append({"role": "assistant", "content": response.content})
        if not uses:
            follow_up = _second_search(session) if not nudged else None
            if follow_up:
                nudged = True
                messages.append({"role": "user", "content": follow_up})
                continue
            return llm.text_of(response), session, turn
        results = []
        for use in uses:
            content, is_error = execute(ctx, AGENT, session, use.name, use.input)
            block = {"type": "tool_result", "tool_use_id": use.id, "content": content}
            if is_error:
                block["is_error"] = True
            results.append(block)
        messages.append({"role": "user", "content": results})
    return None, session, MAX_TURNS


def _compose(ctx, request, mode, body, session):
    """The same code-appended notes as the full system (graph._compose), from A's own session."""
    state = {"run_id": ctx.run_id, "request": request, "mode": mode,
             "results": {"a": {"agent": AGENT, "status": "done", "evidence_ids": session["evidence_ids"],
                               "dropped": session["dropped"], "withheld": session["withheld"]}}}
    graph.CONTEXTS[ctx.run_id] = ctx
    try:
        return graph._compose(state, body)
    finally:
        graph.CONTEXTS.pop(ctx.run_id, None)


def _approve(ctx, answer, approve):
    """Goal mode: the memo is final only after a human yes (the same approval.require as the full system)."""
    info = {"kind": "report", "question": "Approve this memo as final?", "sha256": approval.sha256(answer),
            "counts": {}}
    said = approve(info) if approve else None
    decision = said if said in (True, False) else None
    try:
        entry = approval.require("report", answer, decision, ctx.run_id, {}, log=approval.log_for(ctx.dir))
    except approval.NotApproved as e:
        result = {"decision": "pending" if decision is None else "declined", "reason": str(e)}
        ctx.trace("report_approval", **result)
        return result
    final = answer.replace(report_writer.DRAFT_BANNER, f"**Approved** by a person at {entry['time']} "
                           f"(SHA-256 of the approved draft: {entry['sha256']}).", 1)
    ctx.write("memo_final.md", final)
    result = {"decision": "approved", "time": entry["time"], "sha256": entry["sha256"]}
    ctx.trace("report_approval", **result)
    return result


def run_request(request, mode="ask", profile=config.DEFAULT_PROFILE, client=None, runs_dir=None,
                ledger=None, approve=None):
    """Run one request with the single agent. Returns a result dict like run.run_request's;
    never raises for caps or limits. approve(info) -> True/False/None answers the memo pause."""
    ctx = RunContext(client or llm.make_client(), profile, runs_dir=runs_dir, ledger=ledger)
    ctx.trace("start", mode=mode, profile=profile, models={AGENT: ctx.models[AGENT]}, request=request,
              configuration="A", max_turns=MAX_TURNS)
    outcome = {"run_id": ctx.run_id, "mode": mode, "request": request, "configuration": "A",
               "verification": None, "approval": None}
    try:
        system = system_prompt(mode, sql_analyst._schema(ctx))
        text, session, turns = loop(ctx, system, request)
        outcome["turns"] = turns
        if text is None:
            outcome.update(status="failed", reason=f"the agent used all {MAX_TURNS} turns without finishing")
        else:
            agent_status, body, reason = rules.split_status(text)
            answer, notes = _compose(ctx, request, mode, body, session)
            outcome.update(status="done", agent_status=agent_status, agent_reason=reason,
                           answer=answer, notes=notes)
            if mode == "goal":
                outcome["approval"] = _approve(ctx, answer, approve)
    except NeedsInput as e:
        outcome.update(status="needs_input", question=str(e))
    except StopRun as e:
        outcome.update(status="stopped", reason=str(e))
    except llm.ModelError as e:
        outcome.update(status="failed", reason=str(e))
    outcome["usage"] = ctx.usage()
    outcome["evidence_ids"] = sorted(i for i, e in ctx.evidence.items() if e["ok"])
    outcome["run_dir"] = str(ctx.dir)
    evidence_store.save(ctx.dir, ctx.evidence, ctx.run_id, source="live")
    ctx.trace("end", status=outcome["status"], usage=outcome["usage"], reason=outcome.get("reason"))
    if outcome.get("answer"):
        ctx.write("memo_draft.md" if mode == "goal" else "answer.md", outcome["answer"])
    ctx.write("result.json", json.dumps(outcome, indent=2, default=str))
    return outcome
