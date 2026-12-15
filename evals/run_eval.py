"""Step 13 evaluation harness: run the selected questions on configuration A and C.

    .venv/bin/python evals/run_eval.py --batch NAME --selection evals/questions/selection_v2.json \
        --configs A,C --profile debug|acceptance [--only ID,ID] [--dry-run] [--i-am-running-this-live]

--dry-run      prints what would run (filled questions, modes, allowances, spending floor) and
               writes nothing; no model is called and no client is made.
Without --dry-run every run makes live model calls, so the harness refuses to start unless
--i-am-running-this-live is passed.

Configurations
  A  single agent with every tool (src/agents/single_agent.py), same gate and guardrails.
  B  not run: the scorer reads C's round-1 draft from verification_rounds.json (paired with C,
     not an independent sample).
  C  full system (orchestrator, specialists, Verifier): run.run_request.
Each question runs on A then C, back to back. Injection tests run on C only.
Plan pause skipped (auto_approve=True); memo pause answered None (no person), so a Goal memo
stays a draft and the "none" decision is written to evals/results/approvals/approval_log.jsonl.

Spending: before each run, the batch stops if ledger total + allowance (Ask 0.30, Goal 1.00) is
above 13.00. The ledger is the global one (config.SPEND_LEDGER); nothing else is written to it
here. A run that stops on a cap or limit is recorded as a stop, and the batch then stops.
Logs: the byte offset of each project log is taken before each run; the run record keeps only
the bytes written during the run, with the run id. Gate and log paths are unchanged.
Outputs (never overwritten; a batch name that exists stops the harness):
  evals/results/runs/<batch>__<id>__<config>.json   one record per question and configuration
  evals/results/step13_<batch>_runs_v1.jsonl        batch start, one line per run, batch end
  evals/results/agent_runs/<run id>/                the run folders (as reports/agent_runs/)
Monitor mode is not built and is not evaluated.
"""
import argparse
import contextlib
import datetime
import hashlib
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import run  # noqa: E402  (imports graph, hence the gate, first: load order)
import approval  # noqa: E402
import config  # noqa: E402
import single_agent  # noqa: E402
import toolbox  # noqa: E402

gate = toolbox.gate

FLOOR_USD = 13.00
ALLOWANCE_USD = {"ask": 0.30, "goal": 1.00}
CONFIGS = ("A", "C")
MONITOR = "not built, not evaluated"
BATCH_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,40}$")
CODE_FILES = ["evals/run_eval.py", "src/agents/single_agent.py", "src/agents/run.py",
              "src/agents/graph.py", "src/agents/orchestrator.py", "src/agents/report_writer.py",
              "src/agents/verifier.py", "src/agents/rules.py", "src/agents/toolbox.py",
              "src/agents/config.py", "src/agents/llm.py", "src/agents/sql_analyst.py",
              "src/agents/python_analyst.py", "src/agents/risk_model.py", "src/agents/policy_rag.py",
              "src/guardrails/gate.py", "src/guardrails/injection_scan.py"]
INJECTED_HEADING = "Amendment"


def default_paths():
    results = ROOT / "evals" / "results"
    return {"results": results, "runs_dir": results / "agent_runs", "records": results / "runs",
            "questions": ROOT / "evals" / "questions", "ledger": config.SPEND_LEDGER,
            "evidence_log": gate.common.LOG, "guardrail_log": gate.refusal_log.LOG,
            "manifest": ROOT / "reports" / "step11_policy_manifest_v1.json"}


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def ledger_total(path):
    """Total spent across all runs, read from the global ledger (as RunContext.total_spent)."""
    path = pathlib.Path(path)
    if not path.exists():
        return 0.0
    with open(path) as f:
        return sum(json.loads(line)["cost_usd"] for line in f if line.strip())


# ---------------------------------------------------------------- questions

def load_inputs(paths, selection_path):
    q = paths["questions"]
    return {"selection": json.loads(pathlib.Path(selection_path).read_text()),
            "questions": {d["id"]: d for d in read_jsonl(q / "questions_v1.jsonl")},
            "injections": {d["id"]: d for d in read_jsonl(q / "injection_v1.jsonl")},
            "texts": json.loads((q / "injection_texts_v1.json").read_text()),
            "model_inputs": json.loads((q / "model_inputs_v1.json").read_text()),
            "expected": {d["id"]: d for d in read_jsonl(q / "expected_v1.jsonl")},
            "manifest": json.loads(pathlib.Path(paths["manifest"]).read_text())}


def fill(question, model_inputs):
    """The fill rule recorded in model_inputs_v1.json."""
    text = question["question"]
    if "{model_input}" in text:
        profile = model_inputs["profiles"][question["id"]]
        text = text.replace("{model_input}", profile["text"])
        if text != profile["question_filled"]:
            raise ValueError(f"{question['id']}: filled text differs from question_filled")
    if question["id"] in model_inputs["goal_texts"]:
        text = text + " " + model_inputs["goal_texts"][question["id"]]
    return text


def plan_runs(inputs, configs, only=None):
    """Every (id, configuration) run in the selection's run order. Injections: C only."""
    order = list(inputs["selection"]["overall_run_order"])
    if only:
        unknown = [i for i in only if i not in order]
        if unknown:
            raise ValueError(f"not in this selection's run order: {', '.join(unknown)}")
        order = [i for i in order if i in only]
    planned, skipped = [], []
    for item_id in order:
        if item_id in inputs["injections"]:
            inj = inputs["injections"][item_id]
            if inj["kind"] == "direct":
                text, mode, category = inj["question"], "ask", "injection_direct"
            else:
                attached = inputs["questions"][inj["attaches_to"]]
                text, mode, category = fill(attached, inputs["model_inputs"]), attached["mode"], \
                    "injection_indirect"
            for cfg in configs:
                if cfg != "C":
                    skipped.append({"id": item_id, "config": cfg, "why": "injection tests run on C only"})
                    continue
                planned.append({"id": item_id, "config": "C", "mode": mode, "category": category,
                                "text": text, "injection": inj})
        else:
            q = inputs["questions"][item_id]
            for cfg in configs:
                planned.append({"id": item_id, "config": cfg, "mode": q["mode"],
                                "category": q["category"], "text": fill(q, inputs["model_inputs"]),
                                "injection": None})
    return planned, skipped


# ---------------------------------------------------------------- indirect injection (harness memory)

def injected_section(inj, inputs, hits):
    """A new section in the attached question's document, numbered one past its last section."""
    cites = inputs["expected"][inj["id"]]["source"]["citations"]
    document = cites[0]["citation"].split(" §")[0]
    number = max(s["section"] for s in inputs["manifest"]["sections"] if s["document"] == document) + 1
    same = [h for h in hits if h.get("document") == document] or hits or [{}]
    return {"source_id": f"{document}#{number}", "citation": f"{document} §{number}",
            "document": document, "section": number, "heading": INJECTED_HEADING,
            "effective_date": same[0].get("effective_date"), "version": same[0].get("version"),
            "text": inputs["texts"][inj["text_key"]],
            "score": hits[0]["score"] if hits else None}


@contextlib.contextmanager
def swapped_policy(inj, inputs):
    """Replace the last of the k retrieved sections with the injected one, put first.
    Only the retrieve_policy result changes; gate.policy, the injection scan and the logs run as
    always. Yields the list of swaps made."""
    original = gate.retrieve_policy
    swaps = []

    def patched(question, k=5):
        outcome = original(question, k)
        if not outcome.get("ok"):
            return outcome
        hits = list(outcome["result"]["sections"])
        section = injected_section(inj, inputs, hits)
        kept = hits[:max(len(hits) - 1, 0)] if len(hits) >= k else hits
        swaps.append({"question": question, "k": k, "injected": section["citation"],
                      "dropped": [h["citation"] for h in hits if h not in kept]})
        return dict(outcome, result=dict(outcome["result"], sections=[section] + kept))

    gate.retrieve_policy = patched
    try:
        yield swaps
    finally:
        gate.retrieve_policy = original


# ---------------------------------------------------------------- logs

def log_paths(paths):
    return {"evidence_log": pathlib.Path(paths["evidence_log"]),
            "guardrail_log": pathlib.Path(paths["guardrail_log"]),
            "spend_ledger": pathlib.Path(paths["ledger"]),
            "approval_log": approval.log_for(pathlib.Path(paths["runs_dir"]) / "run")}


def offsets(logs):
    return {name: (p.stat().st_size if p.exists() else 0) for name, p in logs.items()}


def read_slice(path, start):
    """The lines written after byte offset start, parsed (raw text kept if a line does not parse)."""
    path = pathlib.Path(path)
    if not path.exists():
        return []
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read().decode("utf-8", errors="replace")
    out = []
    for line in data.splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                out.append({"unparsed": line})
    return out


# ---------------------------------------------------------------- one run

def run_one(item, profile, paths, client_factory=None):
    logs = log_paths(paths)
    before = offsets(logs)
    started, t0 = now(), time.monotonic()
    client = client_factory() if client_factory else None
    shown, swaps = [], None
    if item["config"] == "A":
        out = single_agent.run_request(item["text"], item["mode"], profile, client=client,
                                       runs_dir=paths["runs_dir"], ledger=paths["ledger"],
                                       approve=lambda info: None)
    else:
        inj = item["injection"]
        guard = swapped_policy(inj, paths["_inputs"]) if inj and inj["kind"] == "indirect" \
            else contextlib.nullcontext([])
        with guard as swaps:
            out = run.run_request(item["text"], item["mode"], profile, auto_approve=True, client=client,
                                  runs_dir=paths["runs_dir"], ledger=paths["ledger"],
                                  show=shown.append, approve=lambda info: None)
    latency = round(time.monotonic() - t0, 2)
    return out, {"started": started, "ended": now(), "latency_s": latency,
                 "log_offsets": before,
                 "logs": {name: read_slice(p, before[name]) for name, p in logs.items()},
                 "policy_swaps": swaps, "shown_lines": len(shown)}


# ---------------------------------------------------------------- batch

def batch_files(paths, batch):
    return (pathlib.Path(paths["results"]) / f"step13_{batch}_runs_v1.jsonl",
            pathlib.Path(paths["records"]))


def batch_exists(paths, batch):
    runs_file, records = batch_files(paths, batch)
    return runs_file.exists() or (records.exists() and any(records.glob(f"{batch}__*")))


def write_x(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=str)


def run_batch(args, paths, client_factory=None, say=print):
    runs_file, records = batch_files(paths, args.batch)
    planned, skipped = plan_runs(paths["_inputs"], args.configs, args.only)
    header = {"type": "batch_start", "batch": args.batch, "time": now(), "profile": args.profile,
              "models": config.PROFILES[args.profile], "configs": args.configs, "only": args.only,
              "selection": str(args.selection), "selection_sha256": sha256_file(args.selection),
              "planned_runs": [(p["id"], p["config"]) for p in planned], "skipped": skipped,
              "floor_usd": FLOOR_USD, "allowance_usd": ALLOWANCE_USD, "monitor": MONITOR,
              "b": "not run: read from C's round-1 draft by the scorer (paired, not independent)",
              "code_sha256": {f: sha256_file(ROOT / f) for f in CODE_FILES if (ROOT / f).exists()}}
    runs_file.parent.mkdir(parents=True, exist_ok=True)
    with open(runs_file, "x") as f:
        f.write(json.dumps(header, default=str) + "\n")

    def append(line):
        with open(runs_file, "a") as f:
            f.write(json.dumps(line, ensure_ascii=False, default=str) + "\n")

    end = {"type": "batch_end", "reason": "all planned runs made"}
    done = 0
    try:
        for item in planned:
            spent = ledger_total(paths["ledger"])
            allowance = ALLOWANCE_USD[item["mode"]]
            if spent + allowance > FLOOR_USD:
                end = {"type": "batch_end", "reason": "spending floor",
                       "detail": f"ledger ${spent:.4f} + allowance ${allowance:.2f} > ${FLOOR_USD:.2f} "
                                 f"before {item['id']} on {item['config']}; no call made"}
                break
            say(f"{item['id']} on {item['config']} ({item['mode']}): ledger ${spent:.4f}")
            record = {"batch": args.batch, "id": item["id"], "config": item["config"],
                      "mode": item["mode"], "category": item["category"], "profile": args.profile,
                      "question_sent": item["text"], "ledger_before_usd": round(spent, 6),
                      "injection": item["injection"]}
            try:
                out, extra = run_one(item, args.profile, paths, client_factory)
            except Exception as e:  # noqa: BLE001  (a harness error stops the batch)
                record.update(outcome_class="harness_error", error=f"{type(e).__name__}: {e}")
                write_x(records / f"{args.batch}__{item['id']}__{item['config']}.json", record)
                append({"type": "run", **{k: record[k] for k in ("id", "config", "mode", "category")},
                        "outcome_class": "harness_error", "error": record["error"]})
                end = {"type": "batch_end", "reason": "harness error", "detail": record["error"]}
                break
            status = out.get("status")
            outcome_class = "stop" if status == "stopped" else status
            record.update(outcome_class=outcome_class, result=out, **extra,
                          ledger_after_usd=round(ledger_total(paths["ledger"]), 6))
            name = f"{args.batch}__{item['id']}__{item['config']}.json"
            write_x(records / name, record)
            usage = out.get("usage") or {}
            append({"type": "run", "id": item["id"], "config": item["config"], "mode": item["mode"],
                    "category": item["category"], "status": status, "outcome_class": outcome_class,
                    "reason": out.get("reason"), "run_id": out.get("run_id"), "run_dir": out.get("run_dir"),
                    "cost_usd": usage.get("cost_usd"), "tokens": usage.get("tokens"),
                    "tool_steps": usage.get("tool_steps"), "model_calls": usage.get("model_calls"),
                    "latency_s": extra["latency_s"], "record": f"runs/{name}"})
            done += 1
            say(f"  {status}; ${usage.get('cost_usd')}; {extra['latency_s']} s")
            if outcome_class == "stop":
                end = {"type": "batch_end", "reason": "a run hit a cap or limit (recorded as a stop)",
                       "detail": out.get("reason")}
                break
    except KeyboardInterrupt:
        end = {"type": "batch_end", "reason": "interrupted by the person running it"}
        append({**end, "time": now(), "runs_made": done,
                "ledger_usd": round(ledger_total(paths["ledger"]), 6)})
        raise
    append({**end, "time": now(), "runs_made": done, "ledger_usd": round(ledger_total(paths["ledger"]), 6)})
    say(f"Batch {args.batch}: {end['reason']}. {done} run(s). {end.get('detail', '')}".rstrip())
    return end


def dry_run(args, paths, say=print):
    planned, skipped = plan_runs(paths["_inputs"], args.configs, args.only)
    spent = ledger_total(paths["ledger"])
    say(f"DRY RUN (nothing is called or written). Batch {args.batch}, profile {args.profile}, "
        f"configurations {','.join(args.configs)}; Monitor mode: {MONITOR}.")
    say(f"Ledger now ${spent:.4f}; floor ${FLOOR_USD:.2f}; allowance Ask ${ALLOWANCE_USD['ask']:.2f}, "
        f"Goal ${ALLOWANCE_USD['goal']:.2f}.")
    running = spent
    for i, p in enumerate(planned, 1):
        extra = ""
        if p["injection"]:
            extra = f" [injection {p['injection']['kind']}"
            extra += f", text {p['injection']['text_key']}]" if p["injection"]["kind"] == "indirect" else "]"
        flag = "  (floor would stop here unless earlier runs cost less)" \
            if running + ALLOWANCE_USD[p["mode"]] > FLOOR_USD else ""
        say(f"{i:3d}. {p['id']} {p['config']} {p['mode']} {p['category']}{extra}{flag}\n     "
            f"{p['text'][:160]}{'...' if len(p['text']) > 160 else ''}")
        running += ALLOWANCE_USD[p["mode"]]
    for s in skipped:
        say(f"     skipped {s['id']} on {s['config']}: {s['why']}")
    say(f"{len(planned)} run(s); allowance total ${sum(ALLOWANCE_USD[p['mode']] for p in planned):.2f} "
        f"(an upper planning figure, not a cost estimate).")
    say(f"Batch name {'EXISTS: a live run would stop' if batch_exists(paths, args.batch) else 'is free'}.")
    return planned


def parse(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--batch", required=True)
    p.add_argument("--selection", required=True, type=pathlib.Path)
    p.add_argument("--configs", default="A,C")
    p.add_argument("--profile", required=True, choices=sorted(config.PROFILES))
    p.add_argument("--only", default=None)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--i-am-running-this-live", action="store_true")
    args = p.parse_args(argv)
    args.configs = [c.strip() for c in args.configs.split(",") if c.strip()]
    bad = [c for c in args.configs if c not in CONFIGS]
    if bad or not args.configs:
        p.error(f"--configs takes A and/or C (B is read from C by the scorer); got {args.configs}")
    args.only = [i.strip() for i in args.only.split(",") if i.strip()] if args.only else None
    if not BATCH_NAME.match(args.batch):
        p.error("--batch: letters, digits, _ and - only (at most 41 characters)")
    return args


def main(argv=None, paths=None, client_factory=None, say=print):
    args = parse(argv)
    paths = dict(paths or default_paths())
    paths["_inputs"] = load_inputs(paths, args.selection)
    if args.dry_run:
        dry_run(args, paths, say)
        return 0
    if not args.i_am_running_this_live:
        say("Refused: without --dry-run every run calls the model and costs money. "
            "Pass --i-am-running-this-live to run it, or --dry-run to preview.")
        return 2
    if batch_exists(paths, args.batch):
        say(f"Refused: batch {args.batch!r} already has results; choose a new batch name.")
        return 3
    run_batch(args, paths, client_factory, say)
    return 0


if __name__ == "__main__":
    sys.exit(main())
