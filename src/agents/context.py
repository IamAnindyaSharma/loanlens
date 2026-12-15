"""Everything one run shares: budget, spend, evidence, trace. Not part of the graph state."""
import datetime
import json
import secrets
import threading

from toolbox import NeedsInput, StopRun, gate  # noqa: F401  (imports the gate first: load order)

import config  # noqa: E402


class SafeLimits(gate.RunLimits):
    """The per-run limits from the guardrails, safe to share between parallel agents."""

    def __init__(self):
        super().__init__()
        self._lock = threading.Lock()

    def step(self):
        with self._lock:
            super().step()

    def retry(self, step_name):
        with self._lock:
            super().retry(step_name)

    def add_tokens(self, count):
        with self._lock:
            super().add_tokens(count)


class RunContext:
    def __init__(self, client, profile=config.DEFAULT_PROFILE, runs_dir=None, ledger=None):
        now = datetime.datetime.now(datetime.timezone.utc)
        self.run_id = f"run-{now:%Y%m%dT%H%M%SZ}-{secrets.token_hex(3)}"
        self.client = client
        self.profile = profile
        self.models = config.PROFILES[profile]
        self.budget = SafeLimits()
        self.dir = (runs_dir or config.RUNS_DIR) / self.run_id
        self.dir.mkdir(parents=True, exist_ok=False)
        self.ledger = ledger or config.SPEND_LEDGER
        self.lock = threading.Lock()
        self.policy_lock = threading.Lock()   # one Chroma client, opened by one agent at a time
        self.evidence = {}                    # evidence id -> {tool, ok, inputs, result|error}
        self.tokens = 0
        self.cost = 0.0
        self.calls = 0
        self.schema_text = None

    # ---- trace
    def trace(self, event, **fields):
        entry = {"t": datetime.datetime.now(datetime.timezone.utc).isoformat(), "event": event,
                 **fields}
        with self.lock, open(self.dir / "trace.jsonl", "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    def write(self, name, text):
        with open(self.dir / name, "x") as f:
            f.write(text)

    # ---- spending
    def total_spent(self):
        if not self.ledger.exists():
            return 0.0
        with open(self.ledger) as f:
            return sum(json.loads(line)["cost_usd"] for line in f if line.strip())

    def check_before_call(self, model, estimated_input_tokens, max_tokens):
        price = config.PRICES[model]
        worst = (estimated_input_tokens * price["input"] + max_tokens * price["output"]) / 1e6
        with self.lock:
            if self.cost + worst > config.RUN_CAP_USD:
                raise StopRun(f"Run spending cap reached: ${self.cost:.4f} spent, the next call "
                              f"could cost up to ${worst:.4f}, cap ${config.RUN_CAP_USD:.2f} per run")
            total = self.total_spent()
            if total + worst > config.TOTAL_CAP_USD:
                raise StopRun(f"Total spending cap reached: ${total:.4f} spent across runs, the next "
                              f"call could cost up to ${worst:.4f}, cap ${config.TOTAL_CAP_USD:.2f}")

    def record_usage(self, agent, model, usage):
        price = config.PRICES[model]
        parts = {
            "input_tokens": getattr(usage, "input_tokens", 0) or 0,
            "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", 0) or 0,
            "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0) or 0,
            "output_tokens": getattr(usage, "output_tokens", 0) or 0,
        }
        cost = (parts["input_tokens"] * price["input"]
                + parts["cache_creation_input_tokens"] * price["cache_write"]
                + parts["cache_read_input_tokens"] * price["cache_read"]
                + parts["output_tokens"] * price["output"]) / 1e6
        tokens = sum(parts.values())
        with self.lock:
            self.cost += cost
            self.tokens += tokens
            self.calls += 1
            self.ledger.parent.mkdir(parents=True, exist_ok=True)
            with open(self.ledger, "a") as f:
                f.write(json.dumps({"run_id": self.run_id, "agent": agent, "model": model,
                                    **parts, "cost_usd": round(cost, 6)}) + "\n")
        self.trace("llm_usage", agent=agent, model=model, **parts, cost_usd=round(cost, 6))
        try:
            self.budget.add_tokens(tokens)
        except gate.refusal_log.GuardrailRefusal as e:
            raise StopRun(f"{e.reason} Usage so far: {self.tokens:,} tokens, ${self.cost:.4f}.")

    def usage(self):
        return {"model_calls": self.calls, "tokens": self.tokens, "cost_usd": round(self.cost, 4),
                "tool_steps": self.budget.steps, "total_spent_all_runs_usd": round(self.total_spent(), 4)}
