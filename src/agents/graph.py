"""The LangGraph graph: plan -> (approval in Goal mode) -> parallel steps -> assemble -> verify.

    plan ──> approve ──> collect ──┬──> run_step (one per ready step, in parallel) ──> collect
                                   └──> assemble ──> verify ──┬──> revise ──> verify (at most 2 retries)
                                                              └──> finalize ──> approve_report ──> END

A failed step is re-planned on its own, up to the retry cap (2). Caps, limits and
questions for the user stop the run with a StopRun exception, handled by run.py.

Step 11: verify checks the full answer (body plus the notes the code appends) claim by
claim, in code. While issues remain, the writer (Goal) or the orchestrator (Ask) revises,
using the run's retry counter for "verification" (at most 2 retries); a revision that adds
a figure is rejected. finalize runs the full verification once with the model review of
policy statements, and appends a "Could not verify" section listing every remaining issue.
approve_report (Goal mode) pauses for a human decision on the memo; memo_final.md is
written only after a yes (approval.require). --yes skips only the plan pause, never this one.
"""
import datetime
import json
import operator  # noqa: F401
from typing import Annotated, TypedDict

import policy_rag  # noqa: F401  (imports toolbox, hence the gate, before langgraph)
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send, interrupt

import approval
import llm
import orchestrator
import python_analyst
import report_writer
import risk_model
import rules
import sql_analyst
import verifier
from toolbox import gate

SPECIALIST_MODULES = {"sql_analyst": sql_analyst, "python_analyst": python_analyst,
                      "risk_model": risk_model, "policy_rag": policy_rag}
CONTEXTS = {}  # run id -> RunContext (kept out of the graph state, which must stay plain data)
ROUNDS = {}    # run id -> {"rounds": [...], "pending": revision or None}: audit trail, see write_rounds


def _merge(old, new):
    return {**(old or {}), **(new or {})}


class RunState(TypedDict, total=False):
    run_id: str
    request: str
    mode: str
    auto_approve: bool
    plan: dict
    results: Annotated[dict, _merge]
    body: str
    answer: str
    verification: dict
    status: str
    message: str
    notes: list
    check: dict
    next_step: str
    approval: dict


def _ctx(state):
    return CONTEXTS[state["run_id"]]


def plan_node(state):
    ctx = _ctx(state)
    plan = orchestrator.plan(ctx, state["request"], state["mode"])
    ctx.trace("plan", plan=plan)
    if plan["decision"] == "decline":
        return {"plan": plan, "status": "declined",
                "answer": plan["message"] + "\n\n" + rules.DECISION_NOTE}
    return {"plan": plan, "status": "running"}


def approve_node(state):
    if state.get("status") != "running" or state["mode"] != "goal" or state.get("auto_approve"):
        return {}
    decision = interrupt({"kind": "plan", "plan": state["plan"], "question": "Run this plan?"})
    _ctx(state).trace("plan_decision", approved=bool(decision))
    return {} if decision else {"status": "cancelled", "answer": "Plan not approved; nothing was run."}


def collect_node(state):
    """Mark steps that cannot run because a step they depend on failed."""
    results = state.get("results") or {}
    skipped = {}
    for step in state["plan"].get("steps", []):
        if step["id"] in results or step["id"] in skipped:
            continue
        bad = [d for d in step["depends_on"]
               if (results.get(d) or skipped.get(d) or {}).get("status") in ("failed", "skipped")]
        if bad:
            skipped[step["id"]] = {"agent": step["agent"], "status": "skipped", "text": "",
                                   "reason": f"depends on failed step(s) {bad}", "evidence_ids": [],
                                   "dropped": [], "withheld": [], "task": step["task"]}
    return {"results": skipped} if skipped else {}


def _context_for(step, results):
    return "\n\n".join(f"[{d}] {results[d]['text']}" for d in step["depends_on"] if d in results)


def route(state):
    if state.get("status") != "running":
        return END
    results = state.get("results") or {}
    ready = [s for s in state["plan"]["steps"] if s["id"] not in results
             and all(results.get(d, {}).get("status") == "done" for d in s["depends_on"])]
    if ready:
        return [Send("run_step", {"run_id": state["run_id"], "request": state["request"],
                                  "step": s, "context": _context_for(s, results)}) for s in ready]
    return "assemble"


def run_step(payload):
    ctx = CONTEXTS[payload["run_id"]]
    step, task = payload["step"], payload["step"]["task"]
    module = SPECIALIST_MODULES[step["agent"]]
    while True:
        ctx.trace("step_start", step=step["id"], agent=step["agent"], task=task)
        try:
            found = module.run(ctx, task, payload["context"])
        except llm.ModelError as e:
            found = {"agent": step["agent"], "status": "failed", "reason": str(e), "text": "",
                     "evidence_ids": [], "dropped": [], "withheld": []}
        found["task"] = task
        ctx.trace("step_end", step=step["id"], status=found["status"], reason=found.get("reason"),
                  evidence_ids=found["evidence_ids"], text=found["text"])
        if found["status"] == "done":
            return {"results": {step["id"]: found}}
        try:
            ctx.budget.retry(step["id"])
        except gate.refusal_log.GuardrailRefusal as e:
            found["reason"] = f"{found.get('reason')} ({e.reason})"
            return {"results": {step["id"]: found}}
        try:
            task = orchestrator.replan(ctx, payload["request"], {**step, "task": task},
                                       found.get("reason") or "no reason given")
        except llm.ModelError as e:
            found["reason"] = f"{found.get('reason')}; re-planning failed: {e}"
            return {"results": {step["id"]: found}}
        ctx.trace("step_replanned", step=step["id"], task=task)


def findings_text(state):
    parts = []
    for step in state["plan"]["steps"]:
        r = state["results"].get(step["id"], {})
        head = f"## Step {step['id']} ({step['agent']}): {step['task']}\nStatus: {r.get('status')}"
        if r.get("status") != "done":
            head += f" - {r.get('reason')}"
        parts.append(head + "\n" + (r.get("text") or ""))
    return "\n\n".join(parts)


def _caveats(state, body):
    ctx = _ctx(state)
    notes = []
    used = [i for r in state["results"].values() for i in r.get("evidence_ids", [])]
    if any(ctx.evidence[i]["tool"] == "gscore" for i in used if i in ctx.evidence) \
            and rules.V2_CAVEAT not in body:
        notes.append(rules.V2_CAVEAT)
    if any(ctx.evidence[i]["tool"] == "gpolicy" for i in used if i in ctx.evidence) \
            and rules.POLICY_DATE_NOTE not in body:
        notes.append(rules.POLICY_DATE_NOTE)
    text = state["request"] + body
    if any(y in text for y in ("2014", "2015", "2016", "2017", "2018")) \
            and rules.MATURITY_CAVEAT not in body:
        notes.append(rules.MATURITY_CAVEAT)
    for r in state["results"].values():
        for evidence_id, n in r.get("dropped", []):
            if evidence_id not in body or "fewer than 10" not in body:
                notes.append(f"Query [{evidence_id}] left out {n} group(s) with fewer than 10 loans, "
                             "so its rows may not add up to a total.")
        for citation in r.get("withheld", []):
            notes.append(f"Unread: {citation} was withheld because it looked like it contained "
                         "instructions; a person must check that document.")
    failed = [f"{k} ({r['status']}: {r.get('reason')})" for k, r in state["results"].items()
              if r.get("status") != "done"]
    if failed:
        notes.append("Steps that did not complete: " + "; ".join(failed))
    return notes


def assemble_node(state):
    ctx = _ctx(state)
    findings = findings_text(state)
    agent = "report_writer" if state["mode"] == "goal" else "orchestrator"
    try:
        if state["mode"] == "goal":
            body = report_writer.memo(ctx, state["request"], findings)
        else:
            body = orchestrator.answer(ctx, state["request"], findings)
    except llm.ModelError as e:
        ctx.write("findings_failed.md", findings)
        ctx.trace("assemble_failed", agent=agent, error=str(e))
        raise
    answer, notes = _compose(state, body)
    ctx.trace("assembled", mode=state["mode"], chars=len(answer))
    return {"body": body, "answer": answer, "notes": notes}


def _compose(state, body):
    """The answer as the reader sees it: banner (Goal), body, then the notes the code appends."""
    notes = _caveats(state, body)
    answer = body + ("\n\n---\n" + "\n\n".join(notes) if notes else "")
    if state["mode"] == "goal":
        answer = report_writer.DRAFT_BANNER + "\n\n" + answer
    return answer, notes


def _fixed(state):
    return [report_writer.DRAFT_BANNER] + list(state.get("notes") or [])


def _round_issues(check):
    """Issues as {line, claim, status, nearest, reason}; nearest is read from the claim row, else None."""
    rows = {(c["line"], c["shown"]): c for c in check["claims"]}
    out = []
    for i in check["issues"]:
        row = rows.get((i.get("line"), i.get("detail")))
        is_claim = i["category"].startswith("claim")
        out.append({"line": i.get("line"), "claim": i.get("detail"),
                    "status": row["status"] if row and is_claim else i["category"],
                    "nearest": row.get("nearest") if row and is_claim else None,
                    "reason": i.get("message", "")})
    return out


def _record_round(state, check):
    """Audit trail only (verification_rounds.json): nothing here is read by the run or hashed."""
    trail = ROUNDS.setdefault(state["run_id"], {"rounds": [], "pending": None})
    trail["rounds"].append({
        "round": len(trail["rounds"]) + 1, "draft": state["answer"],
        "sha256": approval.sha256(state["answer"]), "claim_counts": check["claim_counts"],
        "issues": _round_issues(check), "revision": trail["pending"], "model_review": None})
    trail["pending"] = None


def _record_revision(state, outcome, added=(), removed=()):
    trail = ROUNDS.get(state["run_id"])
    if trail is not None:
        trail["pending"] = {"outcome": outcome, "removed": list(removed), "added": list(added)}


def write_rounds(ctx):
    """Write <run dir>/verification_rounds.json once ("x": never overwrites). None if the run never
    reached verify. Audit only: not part of any hash, evidence.json or the approval record."""
    trail = ROUNDS.pop(ctx.run_id, None)
    if not trail or not trail["rounds"]:
        return None
    if trail["pending"]:                      # a revision that failed: no round followed it
        trail["rounds"][-1]["revision_after"] = trail["pending"]
    body = {"run_id": ctx.run_id, "written": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "note": "Audit only. Not part of any hash or approval record.", "rounds": trail["rounds"]}
    path = ctx.dir / "verification_rounds.json"
    with open(path, "x") as f:
        json.dump(body, f, ensure_ascii=False, indent=1, default=str)
    return path


def verify_node(state):
    """Claim-level check of the full answer, in code (no model). Decides: revise or finalize."""
    ctx = _ctx(state)
    check = verifier.check_draft(state["answer"], ctx.evidence, fixed=_fixed(state))
    _record_round(state, check)
    ctx.trace("verification_round", claim_counts=check["claim_counts"],
              issues=[i["message"] for i in check["issues"]])
    next_step = "finalize"
    if check["issues"]:
        try:
            ctx.budget.retry("verification")
            next_step = "revise"
        except gate.refusal_log.GuardrailRefusal:
            next_step = "finalize"
    return {"check": {"issues": [i["message"] for i in check["issues"]]}, "next_step": next_step}


def revise_node(state):
    """The writer (Goal) or orchestrator (Ask) revises; a revision may not add any figure."""
    ctx = _ctx(state)
    issues = state["check"]["issues"]
    previous = state["body"]
    try:
        if state["mode"] == "goal":
            revised = report_writer.revise(ctx, state["request"], findings_text(state), previous, issues)
        else:
            revised = orchestrator.revise_answer(ctx, state["request"], findings_text(state), previous, issues)
    except llm.ModelError as e:
        ctx.trace("revision_failed", error=str(e))
        _record_revision(state, "failed (model error)")
        return {"next_step": "finalize"}
    added = verifier.new_figures(previous, revised)
    if added:
        ctx.trace("revision_rejected", reason="the revision added figures", added=added)
        _record_revision(state, "rejected (added figures)", added=added)
        return {"next_step": "verify"}
    answer, notes = _compose(state, revised)
    _record_revision(state, "applied", added=added, removed=verifier.new_figures(revised, previous))
    ctx.trace("revised", chars=len(answer))
    return {"body": revised, "answer": answer, "notes": notes, "next_step": "verify"}


def finalize_node(state):
    """Full verification once, with the model review of policy statements; list what could not be verified."""
    ctx = _ctx(state)
    report = verifier.verify(ctx, state["answer"], fixed=_fixed(state))
    ctx.trace("verification", **{k: v for k, v in report.items() if k not in ("id_checks", "claims")})
    remaining = [i["message"] for i in report["issues"]]
    remaining += [f"id {i}: the call did not replay with the same result" for i in report["ids_failing"]]
    if isinstance(report["model_review"], list):
        remaining += [f"model review: {r['claim']} - {r['reason']}" for r in report["model_review"]]
    elif report["model_review"]:
        remaining.append(f"model review {report['model_review']}")
    answer = state["answer"]
    if remaining:
        answer += f"\n\n{rules.COULD_NOT_VERIFY}\n" + "\n".join(f"- {r}" for r in remaining)
    report["could_not_verify"] = remaining
    trail = ROUNDS.get(state["run_id"])
    if trail and trail["rounds"]:
        trail["rounds"][-1]["model_review"] = report["model_review"]
    return {"verification": report, "answer": answer, "status": "done"}


def counts(report):
    review = report.get("model_review")
    return {**(report.get("claim_counts") or {}), "issues": len(report.get("issues") or []),
            "model_review_items": len(review) if isinstance(review, list) else None,
            "could_not_verify": len(report.get("could_not_verify") or [])}


def approve_report_node(state):
    """Goal mode: the memo is final only after a human yes. Never skipped by --yes."""
    if state["mode"] != "goal" or not state.get("answer"):
        return {}
    ctx = _ctx(state)
    found = counts(state.get("verification") or {})
    answer = interrupt({"kind": "report", "question": "Approve this memo as final?",
                        "sha256": approval.sha256(state["answer"]), "counts": found})
    decision = {"yes": True, "no": False}.get(answer)          # "none": no person answered
    try:
        entry = approval.require("report", state["answer"], decision, ctx.run_id, found,
                                 log=approval.log_for(ctx.dir))
    except approval.NotApproved as e:
        result = {"decision": "pending" if decision is None else "declined", "reason": str(e)}
        ctx.trace("report_approval", **result)
        return {"approval": result}
    final = state["answer"].replace(
        report_writer.DRAFT_BANNER,
        f"**Approved** by a person at {entry['time']} (SHA-256 of the approved draft: {entry['sha256']}).", 1)
    ctx.write("memo_final.md", final)
    result = {"decision": "approved", "time": entry["time"], "sha256": entry["sha256"]}
    ctx.trace("report_approval", **result)
    return {"approval": result}


def build():
    g = StateGraph(RunState)
    g.add_node("plan", plan_node)
    g.add_node("approve", approve_node)
    g.add_node("collect", collect_node)
    g.add_node("run_step", run_step)
    g.add_node("assemble", assemble_node)
    g.add_node("verify", verify_node)
    g.add_node("revise", revise_node)
    g.add_node("finalize", finalize_node)
    g.add_node("approve_report", approve_report_node)
    g.add_edge(START, "plan")
    g.add_edge("plan", "approve")
    g.add_edge("approve", "collect")
    g.add_conditional_edges("collect", route, ["run_step", "assemble", END])
    g.add_edge("run_step", "collect")
    g.add_edge("assemble", "verify")
    g.add_conditional_edges("verify", lambda s: s["next_step"], ["revise", "finalize"])
    g.add_conditional_edges("revise", lambda s: s["next_step"], ["verify", "finalize"])
    g.add_edge("finalize", "approve_report")
    g.add_edge("approve_report", END)
    return g.compile(checkpointer=InMemorySaver())
