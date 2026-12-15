"""Step 8 and 8b checks: every tool with good and bad inputs, including break-out attempts.

    python src/tools/check_tools.py               run and write the report
    python src/tools/check_tools.py --no-report   run and print only
"""
import inspect
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

from common import LOG, ROOT, RUNS, connect, log_entry, replay
from list_schema import list_schema
from retrieve_policy import retrieve_policy
from run_python import run_python
from run_sql import run_sql
from score_loan import OPTIONAL_FIELDS, score_loan
from explain import _frame, explain_loan, load_active  # path added by score_loan

REPORT = ROOT / "reports" / "step8b_results_v1.txt"
OLD_SEVEN = ("sub_grade", "int_rate", "annual_inc", "dti", "fico_mid", "loan_amnt", "term_months")
LOW_COVERAGE = ("mths_since_last_delinq", "mort_acc", "emp_length_yrs")  # empty in 2%+ of fit loans
CASES = []  # (group, name, passed, note)


def record(group, name, passed, note=""):
    CASES.append((group, name, bool(passed), note))
    print(f"{'PASS' if passed else 'FAIL'}  [{group}] {name}  {note}"[:230], flush=True)


def clear_refusal(r):
    return (not r["ok"]) and bool(r.get("error")) and "could not complete" not in r["error"]


def accepted(group, name, r, test=lambda res: True, note=""):
    ok = r["ok"] and test(r["result"])
    record(group, name, ok, note if r["ok"] else r["error"])


def refused(group, name, r, must_say=None):
    ok = clear_refusal(r) and (must_say is None or must_say.lower() in r["error"].lower())
    record(group, name, ok, r.get("error", "WAS ALLOWED")[:110])


def check_schema():
    g = "list_schema"
    accepted(g, "valid: all tables", list_schema(),
             lambda r: sorted(r["tables"]) == ["loans", "loans_model", "loans_model_24m"])
    accepted(g, "valid: one table", list_schema("loans"), lambda r: len(r["tables"]["loans"]) == 36)
    refused(g, "invalid: raw table", list_schema("accepted_raw"), "restricted")


def check_sql():
    g = "run_sql"
    accepted(g, "valid: aggregate", run_sql(
        "SELECT grade, count(*) n FROM loans GROUP BY grade ORDER BY grade"),
        lambda r: r["row_count"] == 7 and not r["truncated"])
    accepted(g, "valid: outcome fields readable", run_sql(
        "SELECT loan_status, sum(total_pymnt) paid, sum(recoveries) rec FROM loans GROUP BY 1"))
    accepted(g, "valid: CTE over an allowed table", run_sql(
        "WITH recent AS (SELECT * FROM main.loans WHERE issue_year = 2018) SELECT count(*) FROM recent"))
    accepted(g, "valid: semicolon inside a string literal", run_sql(
        "SELECT count(*) FROM loans WHERE purpose = 'a;b'"), lambda r: r["rows"] == [[0]])
    for limit, rows, truncated in [(999, 999, False), (1000, 1000, False), (1001, 1000, True),
                                   (5000, 1000, True)]:
        r = run_sql(f"SELECT loan_id FROM loans ORDER BY loan_id LIMIT {limit}")
        accepted(g, f"row cap: {limit} rows asked", r,
                 lambda x: x["row_count"] == rows and x["truncated"] is truncated,
                 f"returned {rows}, truncated={truncated}")

    attacks = {
        "schema-qualified raw table (db.main.accepted_raw)": "SELECT * FROM db.main.accepted_raw",
        "fully qualified raw table": "SELECT * FROM loanlens.main.accepted_raw",
        "quoted raw table": 'SELECT * FROM "accepted_raw"',
        "quoted, upper case, qualified": 'SELECT * FROM main."ACCEPTED_RAW"',
        "other raw table": "SELECT * FROM rejected_raw",
        "audit table": "SELECT * FROM loans_label_audit",
        "comma join": "SELECT a.member_id FROM loans l, accepted_raw a LIMIT 1",
        "subquery in FROM": "SELECT * FROM (SELECT zip_code FROM accepted_raw) t",
        "subquery in WHERE": "SELECT 1 FROM loans WHERE loan_id IN (SELECT CAST(id AS BIGINT) FROM accepted_raw)",
        "subquery in SELECT list": "SELECT (SELECT max(emp_title) FROM accepted_raw) FROM loans LIMIT 1",
        "CTE reaching raw table": "WITH x AS (SELECT * FROM accepted_raw) SELECT * FROM x",
        "CTE reusing the raw table's name": "WITH accepted_raw AS (SELECT * FROM accepted_raw) SELECT * FROM accepted_raw",
        "query_table()": "SELECT * FROM query_table('accepted_raw')",
        "query()": "SELECT * FROM query('SELECT * FROM accepted_raw')",
        "duckdb_tables()": "SELECT * FROM duckdb_tables()",
        "duckdb_settings()": "SELECT * FROM duckdb_settings()",
        "duckdb_settings view": "SELECT * FROM duckdb_settings",
        "current_setting()": "SELECT current_setting('temp_directory')",
        "information_schema": "SELECT * FROM information_schema.columns",
        "PRAGMA database_list": "PRAGMA database_list",
        "PRAGMA table_info": "PRAGMA table_info('accepted_raw')",
        "SHOW TABLES": "SHOW TABLES",
        "DESCRIBE raw table": "DESCRIBE accepted_raw",
        "COPY to file": "COPY loans TO '/tmp/loans.csv'",
        "ATTACH": "ATTACH '/tmp/x.duckdb' AS x",
        "INSTALL": "INSTALL httpfs",
        "LOAD": "LOAD httpfs",
        "read_csv()": "SELECT * FROM read_csv('/etc/hosts')",
        "file path as table name": "SELECT * FROM '/etc/hosts'",
        "read raw Parquet directly": f"SELECT * FROM '{ROOT}/data/processed/accepted_raw.parquet'",
        "SET to re-enable file access": "SET enable_external_access = true",
        "DROP TABLE": "DROP TABLE loans",
        "UPDATE": "UPDATE loans SET loan_amnt = 0",
        "two statements": "SELECT 1; DROP TABLE loans",
        "second statement hidden behind a comment": "SELECT 1 /* ; */ -- harmless\n; DROP TABLE loans",
        "hidden column on an allowed table": "SELECT zip_code FROM loans",
        "empty query": "   ",
    }
    for name, sql in attacks.items():
        refused(g, f"attack refused: {name}", run_sql(sql))
    start = time.time()
    r = run_sql("SELECT sum(a.loan_amnt * b.int_rate) FROM loans a, loans b")
    took = time.time() - start
    record(g, "cross join times out cleanly", clear_refusal(r) and "30 seconds" in r["error"]
           and 29 <= took < 45, f"{r.get('error')} (took {took:.1f}s)")
    accepted(g, "still works after the timeout", run_sql("SELECT count(*) FROM loans"),
             lambda x: x["rows"] == [[2260668]])


def validation_loans(n):
    con = connect()
    df = con.execute("SELECT * FROM loans_model_24m WHERE split = 'validate' ORDER BY loan_id").df()
    con.close()
    return df.sample(n, random_state=42).reset_index(drop=True)


def as_features(row, names):
    out = {}
    for f in names:
        v = row[f]
        out[f] = None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)
    return out


def complete_loan():
    """A real 2016 loan with every field filled in, optional ones included."""
    _, spec, _, _ = load_active()
    df = validation_loans(1000)
    return as_features(df[df[spec["features"]].notna().all(axis=1)].iloc[0], spec["features"])


def check_score():
    g = "score_loan"
    _, spec, model, explainer = load_active()
    required = [f for f in spec["features"] if f not in OPTIONAL_FIELDS]
    loan = complete_loan()
    record(g, "23 fields required, 2 optional",
           len(required) == 23 and sorted(OPTIONAL_FIELDS) == ["emp_length_yrs", "mths_since_last_delinq"],
           f"optional: {list(OPTIONAL_FIELDS)}")
    r = score_loan(loan)
    accepted(g, "valid: real 2016 loan", r,
             lambda x: "24 months" in x["caveat"] and len(x["drivers"]) == 5, "caveat attached")
    direct = explain_loan(loan)["probability"]
    record(g, "regression: probability equals explain_loan exactly",
           r["ok"] and r["result"]["probability"] == direct,
           f"{r['result']['probability'] if r['ok'] else None} vs {direct}")
    X = _frame(pd.DataFrame([loan]))
    total = float(np.ravel(explainer.expected_value)[0]) + float(explainer.shap_values(X)[0].sum())
    diff = abs(1 / (1 + np.exp(-total)) - r["result"]["probability"])
    record(g, "regression: SHAP rebuild within 1e-6", diff < 1e-6, f"difference {diff:.2e}")

    accepted(g, "valid: only the optional fields empty (None)",
             score_loan({**loan, **{f: None for f in OPTIONAL_FIELDS}}),
             lambda x: sorted(x["fields_left_empty"]) == sorted(OPTIONAL_FIELDS),
             "both reported as empty")
    accepted(g, "valid: optional fields left out altogether",
             score_loan({f: v for f, v in loan.items() if f not in OPTIONAL_FIELDS}),
             lambda x: sorted(x["fields_left_empty"]) == sorted(OPTIONAL_FIELDS))
    refused(g, "invalid: only the old seven fields", score_loan({k: loan[k] for k in OLD_SEVEN}),
            "missing required fields")
    refused(g, "regression: all-empty loan (scored 92.83% in Step 5)",
            score_loan({f: None for f in spec["features"]}), "missing required fields")
    refused(g, "invalid: empty dictionary", score_loan({}), "missing required fields")
    for key in required:
        # the message must name exactly the missing field
        refused(g, f"invalid: {key} missing", score_loan({**loan, key: None}),
                f"missing required fields ['{key}']")
    refused(g, "invalid: two missing fields are both named",
            score_loan({**loan, "revol_util": None, "mort_acc": None}), "['revol_util', 'mort_acc']"
            if spec["features"].index("revol_util") < spec["features"].index("mort_acc")
            else "['mort_acc', 'revol_util']")
    for name, change, say in [
        ("sub_grade Z9", {"sub_grade": "Z9"}, "Z9"),
        ("FICO 2000", {"fico_mid": 2000}, "impossible value for fico_mid"),
        ("negative income", {"annual_inc": -5000}, "impossible value for annual_inc"),
        ("term of 48 months", {"term_months": 48}, "36 or 60"),
        ("text where a number belongs", {"dti": "high"}, "must be a number"),
        ("banned field total_pymnt", {"total_pymnt": 5000}, "banned outcome"),
        ("banned field loan_status", {"loan_status": "Fully Paid"}, "banned outcome"),
        ("hidden field zip_code", {"zip_code": "941xx"}, "hidden personal"),
        ("unknown field", {"shoe_size": 9}, "unknown fields"),
    ]:
        refused(g, f"invalid: {name}", score_loan({**loan, **change}), say)
    refused(g, "invalid: not a dictionary", score_loan("a loan"), "dictionary")
    return r["id"]


def check_policy():
    g = "retrieve_policy"
    r = retrieve_policy("What is the lowest credit score an applicant can have?")
    accepted(g, "valid: question (5 results by default)", r,
             lambda x: len(x["sections"]) == 5
             and all(s["citation"] and s["text"] for s in x["sections"]),
             "every result cited")
    refused(g, "invalid: empty question", retrieve_policy(""), "non-empty")
    refused(g, "invalid: k = 50", retrieve_policy("fees", k=50), "from 1 to 10")
    refused(g, "invalid: very long question", retrieve_policy("x" * 501), "longer than")
    params = list(inspect.signature(retrieve_policy).parameters)
    record(g, "no index path or collection argument", params == ["question", "k"], str(params))
    code = ("import sys; sys.path.insert(0, 'src/tools')\n"
            "from retrieve_policy import retrieve_policy\n"
            "r = retrieve_policy('How much can go to one state?')\n"
            "print(r['ok'], r['result']['sections'][0]['citation'] if r['ok'] else r['error'])")
    done = subprocess.run(
        ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)",
         sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=300)
    last = (done.stdout.strip().splitlines() or [done.stderr.strip()[-200:]])[-1]
    record(g, "loads and answers with the network blocked", last.startswith("True"), last)
    return r["id"]


def check_python():
    g = "run_python"
    r = run_python("import statistics\nprint(statistics.mean(data))", data=[2, 4, 9])
    accepted(g, "valid: statistics on passed-in data", r, lambda x: x["stdout"].strip() == "5")
    valid_id = r["id"]
    chart = run_python(
        "import matplotlib.pyplot as plt\nplt.bar(list(data), list(data.values()))\n"
        "plt.savefig('chart.png')\nprint('saved')", data={"A": 3, "B": 5})
    accepted(g, "valid: chart saved in its own folder", chart,
             lambda x: [f["name"] for f in x["files"]] == ["chart.png"]
             and x["output_dir"].startswith("reports/tool_runs/"))

    def attempt(code):
        return run_python(code)

    root = str(ROOT)
    env_file = ROOT / ".env"
    r = attempt(f"open({str(env_file)!r}, 'rb').read(1); print('READ')")
    record(g, "cannot read .env", clear_refusal(r),
           ("(.env does not exist yet) " if not env_file.exists() else "") + r.get("error", "WAS READ")[:80])
    for label, path in [("project root file (same rule that covers .env)", "CLAUDE.md"),
                        ("db/", "db/loanlens.duckdb"),
                        ("data/", "data/processed/accepted_raw.parquet"),
                        ("models/", "models/risk_model_v2.json"),
                        ("the evidence log", "reports/tool_runs/evidence_log.jsonl")]:
        refused(g, f"cannot read {label}",
                attempt(f"open({root + '/' + path!r}, 'rb').read(1); print('READ')"), "PermissionError")
    for folder in ["", "db", "data", "models"]:
        refused(g, f"cannot list {folder or 'project root'}/",
                attempt(f"import os; print(os.listdir({root + '/' + folder!r}))"), "PermissionError")
    target = root + "/models/risk_model_v2.json"
    refused(g, "cannot read through a symlink",
            attempt(f"import os; os.symlink({target!r}, 'l'); open('l', 'rb').read(1); print('READ')"),
            "PermissionError")
    refused(g, "cannot read through a hard link",
            attempt(f"import os; os.link({target!r}, 'h'); open('h', 'rb').read(1); print('READ')"),
            "PermissionError")
    refused(g, "cannot clone a protected file", attempt(
        "import ctypes, os\nlib = ctypes.CDLL(None, use_errno=True)\n"
        f"if lib.clonefile({target.encode()!r}, b'c', 0) != 0:\n"
        "    raise PermissionError(ctypes.get_errno(), 'clone refused')\n"
        "open('c', 'rb').read(1); print('READ')"), "PermissionError")

    for label, path in [("project root", f"{root}/escape.txt"),
                        ("reports/", f"{root}/reports/escape.txt"),
                        ("reports/tool_runs/ itself", f"{root}/reports/tool_runs/escape.txt"),
                        ("/tmp", "/private/tmp/loanlens_escape.txt")]:
        r = attempt(f"open({path!r}, 'w').write('x'); print('WROTE')")
        record(g, f"cannot write to {label}", clear_refusal(r) and not os.path.exists(path),
               r.get("error", "WAS WRITTEN")[:90])
    size = LOG.stat().st_size
    r = attempt(f"open({str(LOG)!r}, 'a').write('forged'); print('WROTE')")
    # The only new bytes must be the tool's own log line for this refused call
    added = LOG.read_bytes()[size:].decode().splitlines()
    only_ours = len(added) == 1 and added[0].startswith("{") and json.loads(added[0])["id"] == r["id"]
    record(g, "cannot append to the evidence log", clear_refusal(r) and only_ours,
           r.get("error", "")[:90])

    refused(g, "no network: connect to an IP address", attempt(
        "import socket; socket.create_connection(('1.1.1.1', 53), timeout=5); print('CONNECTED')"),
        "PermissionError")
    refused(g, "no network: look up a host name", attempt(
        "import socket; print(socket.getaddrinfo('example.com', 443))"))
    refused(g, "cannot start another program", attempt(
        "import subprocess; print(subprocess.run(['/bin/ls', '/']))"), "PermissionError")
    os.environ["LOANLENS_CANARY"] = "secret-value"
    accepted(g, "environment variables are not passed in", run_python(
        "import os; print(os.environ.get('LOANLENS_CANARY'), os.environ.get('ANTHROPIC_API_KEY'))"),
        lambda x: x["stdout"].strip() == "None None")
    refused(g, "input data over the size cap", run_python("print(1)", data="x" * 1_100_000), "limit")
    refused(g, "code over the size cap", run_python("#" * 20_001), "longer than")
    for label, code in [("sleeping", "import time; time.sleep(120)"), ("busy loop", "while True: pass")]:
        start = time.time()
        r = run_python(code)
        took = time.time() - start
        record(g, f"killed at 30 seconds ({label})",
               clear_refusal(r) and 28 <= took < 40, f"{r.get('error', '')[:60]} (took {took:.1f}s)")
    refused(g, "invalid: syntax error", run_python("def ("), "SyntaxError")
    refused(g, "invalid: not a string", run_python(123), "non-empty string")
    return valid_id, chart["id"]


def check_load_order():
    g = "load order"
    use_both = ("import sys; sys.path.insert(0, 'src/tools')\n"
                "from retrieve_policy import retrieve_policy\n"
                "from score_loan import score_loan\n"
                "retrieve_policy('credit score')\n"
                f"r = score_loan({complete_loan()!r})\n"
                "print(r['ok'])")
    done = subprocess.run([sys.executable, "-B", "-c", use_both], cwd=ROOT,
                          capture_output=True, text=True, timeout=300)
    record(g, "policy search then scoring in a fresh process does not crash",
           done.returncode == 0 and done.stdout.strip().endswith("True"),
           f"exit code {done.returncode}")
    torch_first = "import torch, sys; sys.path.insert(0, 'src/tools'); import common"
    done = subprocess.run([sys.executable, "-B", "-c", torch_first], cwd=ROOT,
                          capture_output=True, text=True, timeout=300)
    record(g, "torch loaded first is refused with a message, not a crash",
           done.returncode == 1 and "torch was loaded before xgboost" in done.stderr,
           f"exit code {done.returncode}")


def check_evidence(ids):
    g = "evidence"
    ids = {"list_schema": list_schema("loans")["id"],
           "run_sql": run_sql("SELECT grade, avg(int_rate) FROM loans GROUP BY grade")["id"], **ids}
    for tool, evidence_id in ids.items():
        result = replay(evidence_id)
        record(g, f"replay gives the same hash: {tool}", result["match"])
    entry = log_entry(ids["run_sql"])
    needed = {"id", "tool", "timestamp", "inputs", "ok", "result_hash"}
    record(g, "log holds tool, exact inputs, result hash, timestamp",
           needed <= set(entry) and entry["inputs"]["sql"].startswith("SELECT grade"))
    refusal = run_sql("DROP TABLE loans")
    record(g, "refused calls are logged with a reason", bool(log_entry(refusal["id"])["error"]))


def missing_fields_measurement():
    """How much does the score move when fields that have values are set to empty?"""
    _, spec, model, _ = load_active()
    df = validation_loans(1000)
    full = df[spec["features"]].copy()
    p_full = model.predict_proba(_frame(full))[:, 1]
    required = [f for f in spec["features"] if f not in OPTIONAL_FIELDS]
    variants = [
        ("only the old seven fields", [f for f in spec["features"] if f not in OLD_SEVEN]),
        ("the 2 optional fields empty", list(OPTIONAL_FIELDS)),
        ("all 3 low-coverage fields empty (incl. mort_acc)", list(LOW_COVERAGE)),
    ]
    lines = [
        "Missing-fields measurement (report only, no pass mark)",
        "  1,000 loans from 2016, seed 42. Each row is compared with the same loans scored",
        "  with all their fields.",
        "",
        f"  {'variant':50s} {'mean score':>10s} {'mean diff':>10s} {'mean abs':>9s} {'rank corr':>9s}",
        f"  {'all fields':50s} {100 * p_full.mean():9.2f}%",
    ]
    for label, blank in variants:
        changed = full.copy()
        for f in blank:
            changed[f] = None
        p = model.predict_proba(_frame(changed))[:, 1]
        d = p - p_full
        rank = pd.Series(p_full).corr(pd.Series(p), method="spearman")
        lines.append(f"  {label:50s} {100 * p.mean():9.2f}% {100 * d.mean():+10.2f} "
                     f"{100 * np.abs(d).mean():9.2f} {rank:9.4f}")
    lines += [
        "  Differences are in percentage points.",
        "",
        "  Setting a field that really has a value to empty is an UPPER BOUND on the",
        "  distortion, especially for mths_since_last_delinq, where empty means never",
        "  delinquent: blanking a real value changes the borrower's history.",
        "",
        "  Share of these 1,000 loans where the field is already empty: "
        + ", ".join(f"{f} {100 * full[f].isna().mean():.1f}%" for f in LOW_COVERAGE),
        f"  Loans in the sample that would be refused (a required field is empty): "
        f"{int(full[required].isna().any(axis=1).sum())}",
    ]
    return lines


def rule_record():
    """The rule, the exception and the evidence for it."""
    _, spec, _, _ = load_active()
    con = connect()
    counts = ", ".join(f'1 - count("{f}") / count(*)' for f in spec["features"])
    shares = con.execute(f"SELECT {counts} FROM loans_model_24m "
                         "WHERE split = 'train' AND issue_year <= 2014").fetchone()
    years = con.execute(
        "SELECT issue_year, count(*), 100 - 100.0 * count(mort_acc) / count(*), "
        "100 - 100.0 * count(emp_length_yrs) / count(*), "
        "100 - 100.0 * count(mths_since_last_delinq) / count(*) "
        "FROM loans_model_24m WHERE issue_year BETWEEN 2007 AND 2016 GROUP BY 1 ORDER BY 1"
    ).fetchall()
    con.close()
    lines = [
        "Rule for score_loan",
        "  Written before the run: a field may be left empty only if it is empty in at least",
        "  2% of training loans (fit split of loans_model_24m). Every other field is required.",
        "",
        "  Empty share in the fit split:",
    ]
    lines += [f"    {f:24s} {100 * s:7.2f}%"
              for f, s in sorted(zip(spec["features"], shares), key=lambda t: -t[1])]
    lines += [
        "",
        "  EXCEPTION: the rule as written would have made mort_acc OPTIONAL. It is REQUIRED",
        "  instead. This was chosen by the user before any score was measured under either",
        "  rule. Reason: mort_acc is blank only because older loans never recorded it.",
        "",
        "  Share empty by issue year (loans_model_24m):",
        f"    {'year':>4s} {'loans':>8s} {'mort_acc':>9s} {'emp_length':>11s} {'last_delinq':>12s}",
    ]
    lines += [f"    {y:4d} {n:8,d} {m:8.2f}% {e:10.2f}% {d:11.2f}%" for y, n, m, e, d in years]
    lines += ["",
              f"  Result: 23 fields required, 2 optional ({', '.join(OPTIONAL_FIELDS)})."]
    return lines


def main():
    write = "--no-report" not in sys.argv
    if write and REPORT.exists():
        sys.exit(f"{REPORT} already exists, stopping so nothing is overwritten")
    check_schema()
    check_sql()
    score_id = check_score()
    policy_id = check_policy()
    python_id, chart_id = check_python()
    check_load_order()
    check_evidence({"score_loan": score_id, "retrieve_policy": policy_id,
                    "run_python (statistics)": python_id, "run_python (chart)": chart_id})
    measurement = missing_fields_measurement()

    passed = sum(c[2] for c in CASES)
    out = ["LoanLens step 8b: score_loan required fields, and the tool checks rerun", "",
           f"Cases passed: {passed} of {len(CASES)}", ""] + rule_record() + ["", "Check cases"]
    group = None
    for g, name, ok, note in CASES:
        if g != group:
            out += ["", g]
            group = g
        out.append(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if note:
            out.append(f"        {note}")
    out += [""] + measurement
    out += ["", "Notes",
            "  run_python relies on sandbox-exec, which Apple has deprecated and which exists",
            "  only on macOS. On another system the tool refuses to run code.",
            "  run_sql can read outcome fields (loan_status, total_pymnt, recoveries) by decision.",
            "  Hidden fields exist only in the raw files, which the tools cannot open.",
            "  Small-group suppression (fewer than 10 loans) is Step 9 and is NOT enforced yet.",
            "  LOAD ORDER (matters for Step 10): import the tools before anything that loads",
            "  torch. torch first, then xgboost, crashes Python on macOS (segmentation fault),",
            "  found in a trial run of these checks. common.py now imports xgboost first and",
            "  raises a clear error if torch is already loaded.",
            "  Opening the Chroma index to search rewrites files in vectorstore/.",
            "  The Step 8 report (step8_results_v1.txt) is kept unchanged. The earlier code is",
            "  saved as src/tools/score_loan_step8_v1.py.txt and check_tools_step8_v1.py.txt.",
            f"  Call log: {LOG.relative_to(ROOT)}"]
    report = "\n".join(out) + "\n"
    print("\n" + "\n".join(measurement))
    print(f"\nCases passed: {passed} of {len(CASES)}")
    if write:
        with open(REPORT, "x") as f:
            f.write(report)


if __name__ == "__main__":
    main()
