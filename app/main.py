"""LoanLens app, Step 12: the screen (Streamlit).

    .venv/bin/streamlit run app/main.py --server.address localhost --server.fileWatcherType none \
        --browser.gatherUsageStats false

Ask and Goal run the agents in one background thread (app/runner.py); Monitor is not built.
The screen reads run files only. It never asks for, shows or stores the key: it only says whether
one was found. Every text shown goes through views.redact().
"""
import json
import os
import pathlib
import sys
import time

APP = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(APP))

import runner  # noqa: E402  (first: imports run and config before anything else heavy)
import config  # noqa: E402

import streamlit as st  # noqa: E402
import views  # noqa: E402

RESERVE_USD = 2.00            # D5: shown only, never blocks a run
POLL_S = 1.0
PROFILE_LABELS = {"debug": "debug: all Sonnet (default)",
                  "acceptance": "acceptance: Opus for orchestrator, verifier and writer (costs more)"}
STATUS_TEXT = {"done": "Finished", "cancelled": "Plan declined: nothing was run",
               "stopped": "Stopped", "failed": "Failed (model error)",
               "needs_input": "Needs more information", "error": "Could not run"}


def key_found():
    """Yes/no only: the key is never read into the app or shown."""
    return bool(os.environ.get("ANTHROPIC_API_KEY")) or runner.ENV_FILE.exists()


def money(x):
    return f"${x:,.4f}"


# ---------------------------------------------------------------- sidebar: profile, key, cost

def sidebar(R):
    st.sidebar.header("Settings")
    profile = st.sidebar.radio("Model profile", list(PROFILE_LABELS), key="profile",
                               format_func=PROFILE_LABELS.get, index=0)
    found = key_found()
    st.sidebar.caption(f"key found: {'yes' if found else 'no'}")
    st.sidebar.subheader("Spending")
    current = R.current
    run_dir = R.run_dir() if current else None
    run_cost = views.run_cost(views.read_jsonl(run_dir / "trace.jsonl")) if run_dir else 0.0
    c = views.cost_summary(run_cost, views.ledger_total(runner.LEDGER), config.RUN_CAP_USD,
                           config.TOTAL_CAP_USD, RESERVE_USD)
    st.sidebar.write(f"This run: {money(c['run_cost'])} of the {money(c['run_cap'])} run cap")
    st.sidebar.progress(c["run_share"])
    st.sidebar.write(f"All runs (ledger): {money(c['ledger'])} of the {money(c['total_cap'])} total cap")
    st.sidebar.progress(c["ledger_share"])
    st.sidebar.write(f"Left: {money(c['left'])}")
    st.sidebar.caption(f"After your {money(c['reserve'])} reserve: {money(c['left_after_reserve'])} "
                       "(display only; never blocks a run). Caps are enforced by the agents, not here.")
    return profile, found


# ---------------------------------------------------------------- starting a run

def start_controls(R, mode, profile, found):
    label = "Question" if mode == "ask" else "Objective"
    text = st.text_area(label, key=f"{mode}_text", height=100)
    busy = R.busy()
    clicked = st.button("Run", key=f"{mode}_run", type="primary", disabled=busy or not found)
    if not found:
        st.caption("No key found: set the environment variable or the key file, then restart the app.")
    elif busy:
        st.caption("A run is in progress. One run at a time.")
    if clicked:
        if not text.strip():
            st.warning(f"Write a {label.lower()} first.")
        else:
            try:
                R.start(text.strip(), mode, profile)
            except runner.Busy as e:
                st.warning(str(e))


# ---------------------------------------------------------------- the live run panel

def plan_block(R, current, events):
    plan = views.plan_of(events)
    if plan:
        st.markdown(f"**Plan:** {views.redact(plan.get('message', ''))}")
    steps = views.steps_of(events)
    if steps:
        st.dataframe(steps, hide_index=True, use_container_width=True)   # views.steps_of joins the text
    if current.phase == "plan_pause":
        st.info("Run this plan? Nothing has been run yet.")
        can = current.can_answer("plan")
        a, b = st.columns(2)
        a.button("Run plan", key="plan_yes", on_click=R.answer, args=("plan", True), disabled=not can)
        b.button("Decline plan", key="plan_no", on_click=R.answer, args=("plan", False), disabled=not can)
        st.caption(f"With no answer in {runner.APPROVAL_TIMEOUT_S / 60:g} minutes the plan is declined.")


def memo_pause_block(R, current, events):
    shown = views.redact(current.draft) if current.draft is not None else None
    expected = (current.pause or {}).get("sha256")
    match = views.hash_guard(shown, expected)
    st.subheader("Draft memo: approve as final?")
    if shown is None:
        st.error("The draft text could not be recovered; it cannot be approved.")
    else:
        st.markdown(shown)
    st.write(f"Verification counts: {views.redact((current.pause or {}).get('counts'))}")
    rounds = views.rounds_of(None, events)
    if rounds["rounds"] and rounds["rounds"][-1]["issues"]:
        st.write("Issues in the last verification round:")
        st.write(rounds["rounds"][-1]["issues"])
    st.code(f"SHA-256 the gate will log:     {expected}\n"
            f"SHA-256 of the text shown here: {views.sha256(shown) if shown is not None else 'none'}\n"
            f"match: {'yes' if match else 'NO'}")
    if not match:
        st.error("The text shown is not the text that would be approved. Approve is disabled.")
    can = current.can_answer("memo")
    a, b = st.columns(2)
    a.button("Approve as final", key="memo_yes", on_click=R.answer, args=("memo", True),
             disabled=not (can and match and current.hash_ok()))
    b.button("Do not approve", key="memo_no", on_click=R.answer, args=("memo", False), disabled=not can)
    st.caption(f"With no answer in {runner.APPROVAL_TIMEOUT_S / 60:g} minutes the memo stays a draft "
               "(logged as no decision).")


def verification_block(result, run_dir, events):
    summary = views.verification_summary(result)
    if summary is None:
        return
    st.subheader("Verification")
    st.write(f"passed: {'yes' if summary['passed'] else 'no'}; evidence ids cited "
             f"{summary['ids_cited']}, failing {summary['ids_failing']}")
    st.write(summary["counts"])
    if summary["could_not_verify"]:
        st.warning("Could not verify:")
        st.write(summary["could_not_verify"])
    if summary["model_review_ran"]:
        st.write("Model review of policy statements:", summary["model_review"] or "no problems found")
    if summary["claims"]:
        statuses = sorted({c["status"] for c in summary["claims"]})
        pick = st.multiselect("Show claims with status", statuses, default=statuses, key="claim_filter")
        st.dataframe([c for c in summary["claims"] if c["status"] in pick], hide_index=True,
                     use_container_width=True)
    rounds = views.rounds_of(run_dir, events)
    if rounds["error"]:
        st.error(f"verification_rounds.json was not written: {rounds['error']}")
    if rounds["source"] == "trace":
        st.caption("No verification_rounds.json for this run (made before the audit trail, or not "
                   "written): rounds below come from the trace, without the drafts.")
    previous = None
    for r in rounds["rounds"]:
        st.markdown(f"**Round {r['round']}** · SHA-256 {r.get('sha256') or 'not recorded'}")
        st.write(r.get("counts") or {})
        if r.get("issues"):
            st.write(r["issues"])
        if r.get("revision"):
            st.write("Revision:", r["revision"],
                     "(a removed figure was deleted by the writer, not fixed)")
        diff = views.round_changes(previous, r.get("draft"))
        if diff:
            st.code(diff, language="diff")
        previous = r.get("draft")


def finished_block(current, run_dir, events):
    result = views.read_json(run_dir / "result.json") if run_dir else None
    status = current.status or (result or {}).get("status")
    st.markdown(f"**{STATUS_TEXT.get(status, status)}**")
    if current.error:
        st.error(views.redact(current.error))
    if not result:
        return
    for key in ("reason", "question"):
        if result.get(key):
            st.warning(views.redact(str(result[key])))
    approval_state = result.get("approval") or {}
    if approval_state:
        st.info({"approved": "Approved by a person: memo_final.md written.",
                 "declined": "Declined: the memo stays a draft.",
                 "pending": "No decision was given: the memo stays a draft."}.get(
                     approval_state.get("decision"), str(approval_state.get("decision"))))
    name = next((n for n in ("memo_final.md", "memo_draft.md", "answer.md") if (run_dir / n).exists()), None)
    if name:
        text = (run_dir / name).read_text()
        st.caption(name)
        st.markdown(views.redact(text))
        cited = views.citations(text)
        if cited:
            by_id = {r["evidence_id"]: r for r in views.tool_rows(events) if r["evidence_id"]}
            st.write("Citations:")
            st.dataframe([{"evidence_id": i, "agent": by_id.get(i, {}).get("agent"),
                           "tool": by_id.get(i, {}).get("tool"), "ok": by_id.get(i, {}).get("ok")}
                          for i in cited], hide_index=True, use_container_width=True)
    verification_block(result, run_dir, events)


def trace_block(run_dir, events, evidence):
    with st.expander("Trace: every tool call and evidence id", expanded=False):
        if run_dir:
            st.caption(f"Run folder: {run_dir.name}")
        tools = views.tool_rows(events)
        st.write(f"Tool calls: {len(tools)}")
        if tools:
            st.dataframe(tools, hide_index=True, use_container_width=True)
        models = views.model_rows(events)
        if models:
            st.write("Model calls:")
            st.dataframe(models, hide_index=True, use_container_width=True)
        if evidence:
            st.write("Stored evidence:")
            st.dataframe(views.evidence_rows(evidence), hide_index=True, use_container_width=True)
        other = views.other_events(events)
        if other:
            st.write("Other events:")
            st.dataframe(other, hide_index=True, use_container_width=True)
        if events:
            st.write("Raw events:")
            st.code("\n".join(json.dumps(views.redact(e), ensure_ascii=False, default=str)
                              for e in events), language="json")


def run_panel(R):
    current = R.current
    active = current is not None and not current.finished

    @st.fragment(run_every=POLL_S if active else None)
    def panel():
        now = R.current
        if now is None:
            return
        run_dir = R.run_dir()
        events = views.read_jsonl(run_dir / "trace.jsonl") if run_dir else []
        st.divider()
        st.markdown(f"**{now.mode.capitalize()} run** · {views.redact(now.request)}")
        if not now.finished:
            st.caption(f"{now.phase.replace('_', ' ')} · {time.time() - now.started:.0f} s")
            st.button("Cancel run", key="cancel", on_click=R.cancel,
                      disabled=now.cancel_requested.is_set())
            if now.cancel_requested.is_set():
                st.caption("Cancel asked: the run stops before its next model call.")
        plan_block(R, now, events)
        if now.phase == "memo_pause":
            memo_pause_block(R, now, events)
        if now.finished:
            finished_block(now, run_dir, events)
        evidence = views.read_json(run_dir / "evidence.json") if (run_dir and now.finished) else None
        trace_block(run_dir, events, evidence)
        if active and now.finished:
            st.rerun()                        # refresh the Run buttons once the run ends

    panel()


# ---------------------------------------------------------------- page

def monitor_panel():
    st.subheader("Monitor mode: Not built")
    st.info("Monitor mode is not built. It would report drift, a challenger model and a model-swap "
            "approval. Nothing on this tab is computed or read from the agents.")
    st.caption('A model swap would have to pass approval.require("model_swap", ...), which exists '
               "and is tested.")


def main():
    st.set_page_config(page_title="LoanLens", layout="wide")
    st.title("LoanLens")
    st.caption("Credit-risk analyst over LendingClub loans. Every number carries an evidence id.")
    R = runner.get_runner()
    profile, found = sidebar(R)
    ask, goal, monitor = st.tabs(["Ask", "Goal", "Monitor"])
    for tab, mode in ((ask, "ask"), (goal, "goal")):
        with tab:
            start_controls(R, mode, profile, found)
            current = R.current
            if current is not None and current.mode == mode:
                run_panel(R)
            elif current is not None and not current.finished:
                st.caption(f"A {current.mode} run is in progress on the {current.mode.capitalize()} tab.")
    with monitor:
        monitor_panel()


main()
