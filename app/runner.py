"""LoanLens app, Step 12: one background run at a time, driven by the screen.

The worker thread calls run.run_request(...) exactly as the command line does. The screen never
touches the graph: it answers the two pauses through threading events.
  - plan pause  (Goal): confirm() waits for Run plan / Decline. Timeout or cancel -> False.
  - memo pause  (Goal): approve(info) waits for Approve / Do not approve and returns True, False
    or None (timeout or cancel -> None, logged by approval.require as "none"). The app only returns
    that value: graph.approve_report_node and approval.require stay the only way memo_final.md
    is written and the decision logged.
  - Cancel: before the next model call the wrapped client raises StopRun (status "stopped");
    a waiting pause is released as above.
The app reads run files only; it never writes under the runs folder and never opens the key file.

Module attributes tests may swap: CLIENT_FACTORY (None -> llm.make_client), RUNS_DIR, LEDGER,
ENV_FILE (checked for existence only), APPROVAL_TIMEOUT_S.
"""
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))
sys.path.insert(0, str(ROOT / "app"))

import run  # noqa: E402  (first: graph imports the gate before anything loads torch)
import config  # noqa: E402
import llm  # noqa: E402
from context import StopRun  # noqa: E402

import streamlit as st  # noqa: E402
import views  # noqa: E402

CLIENT_FACTORY = None
RUNS_DIR = config.RUNS_DIR
LEDGER = config.SPEND_LEDGER
ENV_FILE = config.ENV_FILE
APPROVAL_TIMEOUT_S = 30 * 60
CANCELLED = "Run cancelled by the user before the next model call."


class Busy(RuntimeError):
    """Another run is still active."""


class _Cancellable:
    """Wraps the model client: once cancel is asked, the next call stops the run."""

    def __init__(self, client, current):
        self._client = client
        self._run = current
        self.messages = self

    def create(self, **kwargs):
        if self._run.cancel_requested.is_set():
            raise StopRun(CANCELLED)
        return self._client.messages.create(**kwargs)


class Run:
    """State of one run, shared between the worker thread and the screen."""

    def __init__(self, request, mode, profile, before):
        self.request, self.mode, self.profile = request, mode, profile
        self.before = before                  # run folders that existed before this run
        self.started = time.time()
        self.phase = "starting"               # starting, running, plan_pause, memo_pause, finished
        self.run_dir = None
        self.pause = None                     # memo pause info: sha256, counts
        self.draft = None                     # the memo text shown at the memo pause
        self.plan_text = None
        self.last_shown = ""
        self.answers = []                     # what the screen answered, one entry per pause
        self.timed_out = []
        self.status = None
        self.error = None
        self.cancel_requested = threading.Event()
        self._event = threading.Event()
        self._decision = None
        self._lock = threading.Lock()

    @property
    def finished(self):
        return self.phase == "finished"

    def hash_ok(self):
        return bool(self.pause) and views.hash_guard(self.draft, self.pause.get("sha256"))

    def can_answer(self, kind):
        return self.phase == f"{kind}_pause" and not self._event.is_set()


class Runner:
    def __init__(self):
        self._active = threading.Lock()       # held for the whole life of a run
        self.current = None
        self.thread = None

    # ---- starting
    def busy(self):
        return self._active.locked()

    def start(self, request, mode="ask", profile=config.DEFAULT_PROFILE):
        if mode not in ("ask", "goal") or profile not in config.PROFILES:
            raise ValueError("mode must be ask or goal, and profile one of " + ", ".join(config.PROFILES))
        if not self._active.acquire(blocking=False):
            raise Busy("A run is already active. Wait for it to finish or cancel it.")
        try:
            current = Run(request, mode, profile, _run_folders())
            self.current = current
            self.thread = threading.Thread(target=self._work, args=(current,), daemon=True,
                                           name="loanlens-run")
            self.thread.start()
        except BaseException:
            self._active.release()
            raise
        return current

    def _work(self, current):
        try:
            current.phase = "running"
            client = _Cancellable((CLIENT_FACTORY or llm.make_client)(), current)
            out = run.run_request(current.request, current.mode, profile=current.profile,
                                  client=client, runs_dir=RUNS_DIR, ledger=LEDGER,
                                  show=lambda text: _shown(current, text),
                                  confirm=lambda: _wait(current, "plan") is True,
                                  approve=lambda info: _memo(current, info))
            current.status = out.get("status")
            current.run_dir = pathlib.Path(out["run_dir"]) if out.get("run_dir") else current.run_dir
        except Exception as e:  # noqa: BLE001  (shown on screen, redacted; never re-raised in a thread)
            current.status = "error"
            current.error = views.redact(f"{type(e).__name__}: {str(e)[:300]}")
        finally:
            current.phase = "finished"
            self._active.release()

    # ---- the screen's controls
    def answer(self, kind, decision):
        """Answer the plan ("plan") or memo ("memo") pause. Returns True if the answer was taken."""
        current = self.current
        if current is None or decision not in (True, False):
            return False
        with current._lock:
            if not current.can_answer(kind):
                return False
            if kind == "memo" and decision is True and not current.hash_ok():
                return False                  # the draft shown is not the draft that would be approved
            current._decision = decision
            current.answers.append({"kind": kind, "decision": decision})
            current._event.set()
        return True

    def cancel(self):
        current = self.current
        if current is None or current.finished:
            return False
        current.cancel_requested.set()
        current._event.set()                  # releases a waiting pause: plan -> False, memo -> None
        return True

    def run_dir(self):
        """The current run's folder, found by listing the runs folder (read only)."""
        current = self.current
        if current is None:
            return None
        if current.run_dir is None:
            new = sorted(set(_run_folders()) - set(current.before))
            if len(new) > 1:
                new = [d for d in new if _start_request(d) == current.request]
            if len(new) == 1:
                current.run_dir = new[0]
        return current.run_dir

    def wait(self, timeout=None):
        """Tests and shutdown: wait for the worker thread."""
        if self.thread is not None:
            self.thread.join(timeout)
        return self.current


# ---- helpers used by the worker thread (never call Streamlit from here)

def _run_folders():
    root = pathlib.Path(RUNS_DIR)
    return sorted(p for p in root.glob("run-*") if p.is_dir()) if root.exists() else []


def _start_request(run_dir):
    for e in views.read_jsonl(pathlib.Path(run_dir) / "trace.jsonl"):
        if e.get("event") == "start":
            return e.get("request")
    return None


def _shown(current, text):
    if text.startswith("Plan:"):
        current.plan_text = text
    current.last_shown = text


def _wait(current, kind):
    """Block the worker until the screen answers, cancel is asked, or the timeout passes."""
    with current._lock:
        current._decision = None
        current._event.clear()
        current.phase = f"{kind}_pause"
    if current.cancel_requested.is_set():
        got = True
    else:
        got = current._event.wait(APPROVAL_TIMEOUT_S)
    with current._lock:
        current._event.set()                  # no later click is taken for this pause
        current.phase = "running"
        if not got:
            current.timed_out.append(kind)
            return None
        if current.cancel_requested.is_set() and current._decision is None:
            return None
        return current._decision


def _memo(current, info):
    shown = current.last_shown or ""
    suffix = run.show_draft(info, "")
    current.draft = shown[:-len(suffix)] if shown.endswith(suffix) else None
    current.pause = {"sha256": info.get("sha256"), "counts": info.get("counts") or {}}
    return _wait(current, "memo")


@st.cache_resource
def get_runner():
    """One Runner per server process, shared by every browser tab."""
    return Runner()
