"""Run LoanLens agents from the command line.

    .venv/bin/python src/agents/run.py ask  "question"  [--profile debug|acceptance]
    .venv/bin/python src/agents/run.py goal "objective" [--profile ...] [--yes]

Goal mode shows the plan and waits for a yes before running it (--yes skips that pause only).
After verification, Goal mode shows the draft memo and asks whether to approve it as final;
--yes never skips this. memo_final.md is written only after a yes (Step 11).
Every run writes reports/agent_runs/<run id>/: trace.jsonl, result.json, evidence.json, and
answer.md or memo_draft.md. Spending is capped per run and in total (config.py).
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import graph  # noqa: E402  (imports the gate first)
from langgraph.types import Command  # noqa: E402

import config  # noqa: E402
import evidence_store  # noqa: E402
import llm  # noqa: E402
from context import RunContext, StopRun, NeedsInput  # noqa: E402


def show_plan(plan):
    lines = [f"Plan: {plan['message']}"]
    for s in plan["steps"]:
        after = f" (after {', '.join(s['depends_on'])})" if s["depends_on"] else " (parallel)"
        lines.append(f"  {s['id']} {s['agent']}{after}: {s['task']}")
    return "\n".join(lines)


def show_draft(info, answer):
    c = info.get("counts") or {}
    return (f"{answer}\n\nVerification counts: {c}\nSHA-256 of this draft: {info.get('sha256')}")


def run_request(request, mode="ask", profile=config.DEFAULT_PROFILE, auto_approve=False,
                client=None, confirm=None, runs_dir=None, ledger=None, show=print, approve=None):
    """Run one request end to end. Returns a result dict; never raises for caps or limits.

    confirm() -> bool answers the plan pause (skipped by auto_approve).
    approve(info) -> bool answers the final memo pause (Goal mode). auto_approve never answers it;
    with no approve function the memo stays a draft (approval "pending").
    """
    ctx = RunContext(client or llm.make_client(), profile, runs_dir=runs_dir, ledger=ledger)
    graph.CONTEXTS[ctx.run_id] = ctx
    app = graph.build()
    cfg = {"configurable": {"thread_id": ctx.run_id}}
    ctx.trace("start", mode=mode, profile=profile, models=ctx.models, request=request)
    state = {"run_id": ctx.run_id, "request": request, "mode": mode, "auto_approve": auto_approve}
    outcome = {"run_id": ctx.run_id, "mode": mode, "request": request}
    try:
        state = app.invoke(state, cfg)
        plan_shown = False
        while "__interrupt__" in state:
            pause = state["__interrupt__"][0].value
            if pause.get("kind") == "report":
                show(show_draft(pause, state.get("answer", "")))
                said = approve(pause) if approve else None
                decision = "none" if said is None else ("yes" if said is True else "no")
            else:
                show(show_plan(state["plan"]))
                plan_shown = True
                decision = (confirm or (lambda: input("Run this plan? [y/N] ").strip().lower() == "y"))()
            state = app.invoke(Command(resume=decision), cfg)
        if state.get("plan") and not plan_shown:
            show(show_plan(state["plan"]) if state["plan"].get("steps") else "Plan: declined")
        outcome.update(status=state.get("status"), plan=state.get("plan"),
                       answer=state.get("answer"), verification=state.get("verification"),
                       approval=state.get("approval"),
                       steps={k: {kk: v.get(kk) for kk in ("agent", "status", "reason", "evidence_ids")}
                              for k, v in (state.get("results") or {}).items()})
    except NeedsInput as e:
        outcome.update(status="needs_input", question=str(e))
    except StopRun as e:
        outcome.update(status="stopped", reason=str(e))
    except llm.ModelError as e:
        outcome.update(status="failed", reason=str(e))
    finally:
        graph.CONTEXTS.pop(ctx.run_id, None)
    outcome["usage"] = ctx.usage()
    outcome["evidence_ids"] = sorted(i for i, e in ctx.evidence.items() if e["ok"])
    outcome["run_dir"] = str(ctx.dir)
    evidence_store.save(ctx.dir, ctx.evidence, ctx.run_id, source="live")
    try:                                   # audit trail only: a failure never changes the run
        graph.write_rounds(ctx)
    except Exception as e:  # noqa: BLE001
        ctx.trace("rounds_not_written", error=f"{type(e).__name__}: {e}")
        show(f"verification_rounds.json not written ({type(e).__name__}: {e}); the run is unchanged.")
    ctx.trace("end", status=outcome["status"], usage=outcome["usage"], reason=outcome.get("reason"))
    if outcome.get("answer"):
        ctx.write("memo_draft.md" if mode == "goal" else "answer.md", outcome["answer"])
    ctx.write("result.json", json.dumps(outcome, indent=2, default=str))
    return outcome


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["ask", "goal"])
    parser.add_argument("request")
    parser.add_argument("--profile", choices=sorted(config.PROFILES), default=config.DEFAULT_PROFILE)
    parser.add_argument("--yes", action="store_true", help="run a Goal plan without asking")
    args = parser.parse_args()
    out = run_request(args.request, args.mode, args.profile, auto_approve=args.yes,
                      approve=lambda info: input("Approve this memo as final? [y/N] ").strip().lower() == "y")
    print(f"\nStatus: {out['status']}")
    for key in ("reason", "question", "answer"):
        if out.get(key):
            print(f"\n{out[key]}")
    if out.get("verification"):
        v = out["verification"]
        print(f"\nVerification: passed={v['passed']}, ids cited {v['ids_cited']}, failing "
              f"{v['ids_failing']}, claims {v.get('claim_counts')}, issues {len(v.get('issues') or [])}, "
              f"could not verify {len(v.get('could_not_verify') or [])}")
    if out.get("approval"):
        print(f"\nApproval: {out['approval']}")
    print(f"\nUsage: {out['usage']}\nRun folder: {out['run_dir']}")


if __name__ == "__main__":
    main()
