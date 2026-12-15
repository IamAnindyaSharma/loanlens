"""Per-run limits, so an agent cannot loop or spend without end. The numbers live here only."""
from refusal_log import refuse

MAX_STEPS = 25          # tool calls in one run
MAX_RETRIES = 2         # retries of any one step
MAX_TOKENS = 200_000    # language-model tokens in one run


class RunLimits:
    """Create one per run. Each method refuses once its limit would be passed."""

    def __init__(self):
        self.steps = 0
        self.tokens = 0
        self.retries = {}

    def step(self):
        if self.steps >= MAX_STEPS:
            refuse("limits", f"Step limit reached: a run may take at most {MAX_STEPS} steps. "
                             "Stop and report what has been established so far.")
        self.steps += 1

    def retry(self, step_name):
        used = self.retries.get(step_name, 0)
        if used >= MAX_RETRIES:
            refuse("limits", f"Retry limit reached for {step_name!r}: at most {MAX_RETRIES} retries. "
                             "Report that this step could not be completed.")
        self.retries[step_name] = used + 1

    def add_tokens(self, count):
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            refuse("limits", "Token count must be a whole number of zero or more", count)
        self.tokens += count
        if self.tokens > MAX_TOKENS:
            refuse("limits", f"Token budget exceeded: {self.tokens:,} used, limit {MAX_TOKENS:,}. "
                             "Stop the run.")
