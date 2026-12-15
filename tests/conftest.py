"""Put the guardrails and tools on the path, loading xgboost before torch."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
for folder in ("src/tools", "src/guardrails"):
    sys.path.insert(0, str(ROOT / folder))

import common  # noqa: E402,F401  (load order: see common.py)
