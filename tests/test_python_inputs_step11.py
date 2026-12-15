"""Step 11: python_analyst inputs must come from stored evidence. No model."""
import datetime
import decimal
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "agents"))

import common  # noqa: E402  (src/tools, on the path from conftest; tests may import it)
import python_inputs as pi  # noqa: E402
from test_recompute_step11 import EVIDENCE, GRADE, TERM, PY  # noqa: E402

RUNS = ROOT / "reports" / "agent_runs"


def python_calls(run):
    trace = [json.loads(line) for line in open(RUNS / run / "trace.jsonl")]
    return [e["inputs"] for e in trace if e["event"] == "tool_call" and e["tool"] == "run_python"]


RUN7_CODE = python_calls("run-20261211T145022Z-0febc2")[0]["code"]          # typed constants, no data_from
RUN5_CODE = python_calls("run-20261211T043052Z-8ab9b6")[1]["code"]          # reads from data


# ---------------------------------------------------------------- digest copy equals common.digest

SAMPLES = [
    0.1 + 0.2, 1 / 3, 2 / 3 * 1e-12, 123456789012.345678, 0.12345678901234567, -98765.4321098765,
    12345678901, 0, 1, -1, True, False, None, "text", "ünïcode", [],
    {"columns": ["grade", "rate"], "rows": [["A", 0.072345678901234], ["B", 0.16112345678912]]},
    {"b": [1.00000000049, 1.00000000051], "a": {"nested": (1.5, 2.5)}},
    decimal.Decimal("0.123456789012345"), datetime.date(2016, 1, 31), float("inf"), float("nan"),
]


def test_digest_copy_equals_common_digest():
    for value in SAMPLES:
        assert pi.digest(value) == common.digest(value), value


def test_ten_significant_figures_rounding_is_shared():
    assert pi.digest(1.00000000049) == pi.digest(1.0) == common.digest(1.00000000049)
    assert pi.digest(1.00000000051) != pi.digest(1.0)
    assert common.digest(1.00000000051) == pi.digest(1.00000000051)


def test_table_digest_ignores_row_order():
    rows = [["A", 1, 0.5], ["B", 2, 0.25]]
    assert pi.table_digest(["g", "n", "r"], rows) == pi.table_digest(["g", "n", "r"], rows[::-1])
    assert pi.table_digest(["g", "n", "r"], rows) != pi.table_digest(["g", "n", "r"], [["A", 1, 0.5], ["B", 2, 0.26]])


# ---------------------------------------------------------------- literals and what is ignored

def test_literals_include_negative_signs_and_lines():
    assert pi.literals("x = -0.072\ny = 48955") == [(-0.072, "0.072", 1), (48955, "48955", 2)]


def test_allow_list_small_whole_numbers_and_years_are_ignored():
    for value in (0.05, 1.96, -1.96, 100, 1e9, 7, 999, 2016, 1990, 2035):
        assert pi.ignored(value), value
    for value in (1000.5, 1001, 2036, 0.072, 1.6):
        assert not pi.ignored(value), value


# ---------------------------------------------------------------- typed-constant scan

def test_run7_code_is_flagged_as_typed_constants():
    flagged = {text for text, _, _ in pi.typed_constants(RUN7_CODE, EVIDENCE)}
    assert {".072", ".161", ".443", "48955", "18539", "293105", "60744", ".364", "6.401", ".464"} <= flagged
    assert pi.needs_data(RUN7_CODE)


def test_run5_code_reads_from_data_and_is_not_flagged():
    assert pi.typed_constants(RUN5_CODE, EVIDENCE) == []
    assert not pi.needs_data(RUN5_CODE)


def test_standard_statistics_code_is_not_flagged():
    code = ("from scipy.stats import norm\nalpha = 0.05\nz_crit = 1.96\nq = norm.ppf(0.975)\n"
            "ci = (p - 1.96 * se, p + 1.96 * se)\nprint(round(100 * p, 2), alpha / 2)\n")
    assert pi.typed_constants(code, EVIDENCE) == []
    assert not pi.needs_data(code)


PLOT_CODE = """
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
rows = data[key]["rows"]
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
ax.bar([r[0] for r in rows], [r[2] for r in rows], width=0.6, alpha=0.8, color="#3366cc")
ax.set_ylim(0, 35)
ax.text(0.02, 0.95, "note", transform=ax.transAxes, fontsize=9)
ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), framealpha=0.3)
plt.subplots_adjust(left=0.12, right=0.85, top=0.9, bottom=0.15)
plt.tight_layout(pad=1.5)
fig.savefig("chart.png", bbox_inches="tight")
"""


def test_realistic_plotting_code_has_no_chance_match():
    # Before the two rules below, 0.6, 0.02, 0.3 and 0.12 matched evidence values by chance.
    assert pi.typed_constants(PLOT_CODE, EVIDENCE) == []


def test_significant_figures():
    for text, n in (("0.072", 2), (".072", 2), ("48955", 5), ("0.60", 2), ("6.401", 4), ("0.02", 1), ("1.5e-3", 2)):
        assert pi.significant_figures(text) == n, text


def test_a_measured_value_in_a_plot_is_still_flagged_outside_styling_keywords():
    code = "ax.axhline(12.07)\nax.bar(x, h, width=12.07)\n"
    evidence = {GRADE: {"tool": "gsql", "ok": True, "result": {"columns": ["r"], "rows": [[12.07]]}}}
    assert [(t, line) for t, line, _ in pi.typed_constants(code, evidence)] == [("12.07", 1)]


def test_allow_listed_value_is_not_flagged_even_when_it_is_in_the_evidence():
    evidence = {GRADE: {"tool": "gsql", "ok": True, "result": {"columns": ["x"], "rows": [[0.05], [1.96]]}}}
    assert pi.typed_constants("a = 0.05\nb = 1.96", evidence) == []


def test_needs_data():
    assert not pi.needs_data("print(1)")
    assert pi.needs_data("rate = 0.233")
    assert pi.needs_data("n = 293105")


# ---------------------------------------------------------------- data received from evidence

def test_data_equal_to_the_stored_rows_has_no_problem_in_any_row_order():
    result = EVIDENCE[GRADE]["result"]
    data = {GRADE: {"columns": result["columns"], "rows": result["rows"][::-1]}}
    assert pi.data_problems({"code": "", "data": data}, EVIDENCE) == []


def test_changed_row_is_a_problem():
    result = EVIDENCE[TERM]["result"]
    rows = [list(r) for r in result["rows"]]
    rows[0][6] = 0.2
    problems = pi.data_problems({"data": {TERM: {"columns": result["columns"], "rows": rows}}}, EVIDENCE)
    assert problems == [f"{TERM}: data differs from the stored SQL result"]


def test_data_not_from_a_successful_sql_result_is_a_problem():
    data = {"gsql-20991231T000000Z-000000": {"columns": [], "rows": []}, PY: {"columns": [], "rows": []}}
    assert len(pi.data_problems({"data": data}, EVIDENCE)) == 2
