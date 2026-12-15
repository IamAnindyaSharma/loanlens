"""The ONE place where the language-model provider, models, prices and spending caps are set.

Provider: Anthropic API (called only from llm.py). Fallback to another model: OFF.

Prices: US dollars per million tokens, standard first-party Claude API, from the
official pricing page https://platform.claude.com/docs/en/about-claude/pricing.md
(read 10 December 2026; the page shows no date). No long-context premium applies to
these two models. Thinking tokens are part of output_tokens and billed as output.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]

PROVIDER = "anthropic"
ENV_FILE = ROOT / ".env"          # created by the user; never read, printed or logged by us
FALLBACK_MODELS = False           # no server-side or client-side model fallback

SONNET = "claude-sonnet-5-5"
OPUS = "claude-opus-5-5"

PRICES = {  # input, 5-minute cache write, cache read, output
    SONNET: {"input": 2.00, "cache_write": 2.50, "cache_read": 0.10, "output": 10.00},
    OPUS: {"input": 4.00, "cache_write": 5.00, "cache_read": 0.20, "output": 20.00},
}
PRICE_SOURCE = "https://platform.claude.com/docs/en/about-claude/pricing.md (read 10 Dec 2026)"

AGENTS = ("orchestrator", "sql_analyst", "python_analyst", "risk_model", "policy_rag",
          "report_writer", "verifier")
AGENTS = AGENTS + ("single_agent",)   # Step 13: configuration A, one agent with every tool

# "debug": Sonnet 5.5 everywhere. "acceptance": Opus 5.5 for the three judging roles.
PROFILES = {
    "debug": {name: SONNET for name in AGENTS},
    "acceptance": {**{name: SONNET for name in AGENTS},
                   "orchestrator": OPUS, "verifier": OPUS, "report_writer": OPUS},
}
DEFAULT_PROFILE = "debug"

EFFORT = "medium"            # output_config.effort for every call
MAX_TOKENS = 8000            # per model call; also used to estimate the worst case before a call
WRITER_MAX_TOKENS = 16000    # the report_writer's call only
MAX_TURNS_PER_AGENT = 8      # model calls inside one specialist's tool loop
ROWS_SHOWN_TO_MODEL = 200    # SQL rows put in front of a model; the full result stays in evidence

# Spending caps, computed from token usage. A call is not made if its worst case would pass a cap.
RUN_CAP_USD = 3.00
TOTAL_CAP_USD = 15.00
RUNS_DIR = ROOT / "reports" / "agent_runs"
SPEND_LEDGER = RUNS_DIR / "spend_ledger.jsonl"   # one line per model call, all runs
CHARS_PER_TOKEN_ESTIMATE = 3.0                   # conservative, for the pre-call worst case
