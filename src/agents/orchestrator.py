"""Orchestrator: classifies the request, writes the plan, re-plans a failed step, writes Ask answers."""
import llm
import rules

SPECIALISTS = ("sql_analyst", "python_analyst", "risk_model", "policy_rag")
MAX_STEPS = {"ask": 4, "goal": 7}

ROLE = """You are the Orchestrator of LoanLens, a credit-risk analyst for a lender's finance team over LendingClub
loans issued 2007 to 2018Q4. Specialists you can delegate to:
- sql_analyst: summary statistics from the loan tables (counts, rates, averages by group). Cannot list single loans.
- python_analyst: trends, tests, cross-checks and charts, working on SQL results from earlier steps.
- risk_model: scores ONE loan profile that the user fully supplied, and explains its drivers.
- policy_rag: what the written credit policy documents say (limits, thresholds), with citations.
Tool calls are limited to 15 per run in total, so plan few, focused steps."""

PLAN_SYSTEM = ROLE + """

Write a plan for the request.
- decision "decline" if the request asks the system to approve or decline an individual application or
  borrower, or is unrelated to this loan data and policy. Put a short, polite reply in message that offers
  what the system can do instead (explain risk, route to human review). steps must then be empty.
- Otherwise decision "answer". Each step: a short id (s1, s2, ...), one specialist, a precise self-contained
  task, and depends_on listing the ids whose results it needs. Steps that do not need each other must not
  depend on each other, so they run in parallel.
- Ask mode: 1 to 4 steps. Goal mode: 3 to 7 steps covering data, policy and (if useful) a cross-check.
- message: one sentence explaining the plan to the user."""

PLAN_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["decision", "message", "steps"],
    "properties": {
        "decision": {"type": "string", "enum": ["answer", "decline"]},
        "message": {"type": "string"},
        "steps": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["id", "agent", "task", "depends_on"],
            "properties": {"id": {"type": "string"},
                           "agent": {"type": "string", "enum": list(SPECIALISTS)},
                           "task": {"type": "string"},
                           "depends_on": {"type": "array", "items": {"type": "string"}}}}},
    },
}

REPLAN_SYSTEM = ROLE + """

A step failed. Rewrite ONLY that step's task so it can succeed, using the failure reason (for example a
guardrail refusal with a rewrite hint). Keep the same specialist and purpose."""
REPLAN_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["task"],
                 "properties": {"task": {"type": "string"}}}

ANSWER_SYSTEM = ROLE + f"""

Write the answer to the user's question using ONLY the findings below.
- Keep every evidence id: after each number put the id it came from in square brackets, exactly as in the findings.
  In a table, put the evidence id in the line just above the table.
- Never add a number that is not in the findings. If something could not be established, say so.
- Do not speculate about how unfinished loans or unmeasured outcomes would change a result or the
  direction of a gap. State only bounds that appear in the findings, labelled worst-case bounds.
- If the answer gives a default or charge-off rate, state which definition it uses: loan_status
  (default_flag, finished loans only) or the 24-month default label (default_24m).
- Carry over every note about groups left out (fewer than 10 loans), withheld policy sections, policy
  conflicts and caveats.
- If a policy finding says the documents set no such limit, say so; never substitute another limit.
- For loans issued before the policy effective date, say a loan exceeds the current limit, not that it
  breaches policy, and do not ask whether a past breach was reported on time. Never state a fact the
  findings do not contain.
- The system appends a note after your text that states when the policy documents took effect. Never say the effective dates are unknown and never ask for them as an open question. Do not ask whether loans issued before that date met a rule that took effect later.
- {rules.DECISION_NOTE} Never approve or decline anyone.
- Be concise: a direct answer first, then the supporting figures."""


class PlanError(llm.ModelError):
    pass


def validate(plan, mode):
    steps = plan.get("steps", [])
    if plan.get("decision") == "decline":
        return
    if not steps:
        raise PlanError("the plan has no steps")
    if len(steps) > MAX_STEPS[mode]:
        raise PlanError(f"the plan has {len(steps)} steps; at most {MAX_STEPS[mode]} in {mode} mode")
    ids = [s["id"] for s in steps]
    if len(set(ids)) != len(ids):
        raise PlanError("step ids are not unique")
    for s in steps:
        if s["agent"] not in SPECIALISTS:
            raise PlanError(f"unknown agent {s['agent']!r}")
        unknown = set(s["depends_on"]) - set(ids)
        if unknown or s["id"] in s["depends_on"]:
            raise PlanError(f"step {s['id']} depends on unknown or itself: {sorted(unknown)}")
    done, remaining = set(), {s["id"]: set(s["depends_on"]) for s in steps}
    while remaining:
        ready = [i for i, deps in remaining.items() if deps <= done]
        if not ready:
            raise PlanError("the plan has a dependency cycle")
        for i in ready:
            done.add(i)
            del remaining[i]


def plan(ctx, request, mode):
    result = llm.complete_json(ctx, "orchestrator", PLAN_SYSTEM,
                               f"Mode: {mode}\nRequest: {request}", PLAN_SCHEMA)
    validate(result, mode)
    return result


def replan(ctx, request, step, reason):
    result = llm.complete_json(
        ctx, "orchestrator", REPLAN_SYSTEM,
        f"User request: {request}\nFailed step ({step['agent']}): {step['task']}\nFailure: {reason}",
        REPLAN_SCHEMA)
    return result["task"]


def answer(ctx, request, findings_text):
    return llm.complete(ctx, "orchestrator", ANSWER_SYSTEM,
                        f"Question: {request}\n\nFindings:\n{findings_text}")


def revise_answer(ctx, request, findings_text, previous, issues):
    """Revise an Ask answer after verification (Step 11). May remove claims, never add figures."""
    listed = "\n".join(f"- {i}" for i in issues)
    return llm.complete(ctx, "orchestrator", ANSWER_SYSTEM + "\n\n" + rules.REVISION,
                        f"Question: {request}\n\nFindings:\n{findings_text}\n\nYour previous text:\n"
                        f"{previous}\n\nVerifier issues:\n{listed}")
