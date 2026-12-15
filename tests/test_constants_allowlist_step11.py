"""Step 11: the constants a python_analyst may type into code. FROZEN before the scan was written.

A numeric literal in python_analyst code is never flagged as a typed constant when it is:
  - in ALLOWED_CONSTANTS (standard statistical constants and unit scales), or
  - a whole number below SMALL_INT_LIMIT in size (indexes, bins, rounding digits, terms), or
  - a whole number from YEARS[0] to YEARS[1] (issue years used as labels).
Any other literal is compared with the run's SQL evidence; a match is a typed constant.

Do not edit after it is frozen.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

ALLOWED_CONSTANTS = (
    # significance levels
    0.1, 0.05, 0.025, 0.01, 0.005, 0.001,
    # confidence levels and quantiles
    0.9, 0.95, 0.975, 0.99, 0.995,
    # halves and quartiles
    0.5, 0.25, 0.75,
    # normal critical values
    1.28, 1.282, 1.64, 1.645, 1.96, 2.33, 2.326, 2.58, 2.576, 3.29, 3.291,
    # unit scales
    100.0, 1000.0, 1e6, 1e9, 1e-6, 1e-9,
)
SMALL_INT_LIMIT = 1000
YEARS = (1990, 2035)


def test_scan_uses_the_frozen_allow_list():
    import python_inputs
    assert python_inputs.ALLOWED_CONSTANTS == frozenset(ALLOWED_CONSTANTS)
    assert python_inputs.SMALL_INT_LIMIT == SMALL_INT_LIMIT
    assert python_inputs.YEARS == YEARS
