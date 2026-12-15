"""Step 4c: fixed-window default label.

default_24m = 1 if a loan was Charged Off or Default within 24 months of issue.
The charge-off date is NOT in the data. Timing is last_pymnt_d plus LAG months,
and LAG is an assumption.

Creates two NEW tables, loans_model_24m and loans_label_audit, and stops if
either exists. last_pymnt_d is used only to build the label.
"""
import json
import pathlib
import sys

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[2]
DB = ROOT / "db" / "loanlens.duckdb"
SPEC_V1 = ROOT / "models" / "feature_spec_v1.json"

LAG = 4
WINDOW = 24
DEFAULTED = "('Charged Off', 'Default')"
INCLUDED = "('Charged Off', 'Default', 'Fully Paid', 'Current')"
LATE_GRACE = "('Late (31-120 days)', 'Late (16-30 days)', 'In Grace Period')"

features = json.loads(SPEC_V1.read_text())["features"]
assert "last_pymnt_d" not in features

con = duckdb.connect(str(DB))
have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
if {"loans_model_24m", "loans_label_audit"} & have:
    sys.exit("loans_model_24m or loans_label_audit already exists, stopping so nothing is overwritten")


def show(title, sql):
    print(f"\n{title}")
    print(con.execute(sql).df().to_string(index=False))


cutoff = con.execute(
    "SELECT CAST(max(strptime(last_pymnt_d, '%b-%Y')) AS DATE) FROM accepted_raw").fetchone()[0]

# Temporary: one row per loan with the last payment month, for labelling only
con.execute("""
CREATE TEMP TABLE base AS
SELECT l.loan_id, l.issue_date, l.issue_year, l.term_months, l.loan_status, l.default_flag,
       CAST(strptime(a.last_pymnt_d, '%b-%Y') AS DATE) AS last_pymnt
FROM loans l
JOIN (SELECT CAST(id AS BIGINT) AS loan_id, last_pymnt_d
      FROM accepted_raw WHERE id SIMILAR TO '[0-9]+') a USING (loan_id)
""")
n_loans = con.execute("SELECT count(*) FROM loans").fetchone()[0]
n_base = con.execute("SELECT count(*) FROM base").fetchone()[0]
if n_base != n_loans:
    sys.exit(f"Join changed the row count ({n_base} vs {n_loans}), stopping")


def labelled(window, lag):
    """All eligible loans with an unambiguous status, labelled for one window and lag."""
    months = (f"CASE WHEN last_pymnt IS NOT NULL THEN date_diff('month', issue_date, last_pymnt) + {lag} "
              f"WHEN loan_status IN {DEFAULTED} THEN {lag} END")
    return f"""(SELECT *, {months} AS months_to_event,
        CASE WHEN loan_status IN {DEFAULTED} AND ({months}) <= {window} THEN 1 ELSE 0 END AS y
      FROM base
      WHERE issue_date + INTERVAL {window} MONTH <= DATE '{cutoff}'
        AND loan_status IN {INCLUDED})"""


con.execute(f"CREATE TEMP TABLE lab AS SELECT * FROM {labelled(WINDOW, LAG)}")

con.execute("BEGIN")
con.execute(f"""
CREATE TABLE loans_model_24m AS
SELECT l.loan_id, l.issue_year, lab.y AS default_24m,
       CASE WHEN l.issue_year <= 2015 THEN 'train'
            WHEN l.issue_year = 2016 THEN 'validate' ELSE 'monitor' END AS split,
       {", ".join("l." + f for f in features)}
FROM loans l JOIN lab USING (loan_id)
""")
con.execute("""
CREATE TABLE loans_label_audit AS
SELECT loan_id, months_to_event, loan_status FROM lab
""")
con.execute("COMMIT")

print("LoanLens step 4c, part 1: fixed 24-month label")
print(f"ASSUMPTION: the charge-off date is not in the data. Default timing = last payment month + "
      f"{LAG} months (LAG is assumed, not measured).")
print(f"\nCutoff (latest last_pymnt_d): {cutoff}")
show("Rows in new tables",
     "SELECT 'loans_model_24m' AS table_name, count(*) AS n FROM loans_model_24m "
     "UNION ALL SELECT 'loans_label_audit', count(*) FROM loans_label_audit")

show("Eligibility by issue year (eligible = issue date + 24 months <= cutoff)", f"""
SELECT issue_year, count(*) AS all_loans,
  count(*) FILTER (WHERE issue_date + INTERVAL {WINDOW} MONTH <= DATE '{cutoff}') AS eligible_by_date,
  count(*) FILTER (WHERE issue_date + INTERVAL {WINDOW} MONTH <= DATE '{cutoff}'
                   AND loan_status NOT IN {INCLUDED}) AS excluded_status,
  count(*) FILTER (WHERE issue_date + INTERVAL {WINDOW} MONTH <= DATE '{cutoff}'
                   AND loan_status IN {INCLUDED}) AS in_table
FROM base GROUP BY 1 ORDER BY 1""")

show("New label: default_24m rate (%) by issue year", """
SELECT issue_year, count(*) AS loans, round(100 * avg(y), 2) AS default_24m_rate
FROM lab WHERE issue_year BETWEEN 2013 AND 2016 GROUP BY 1 ORDER BY 1""")
show("Old v1 label (finished loans only): default rate (%) by issue year", """
SELECT issue_year, count(default_flag) AS loans, round(100 * avg(default_flag), 2) AS v1_default_rate
FROM base WHERE issue_year BETWEEN 2013 AND 2016 GROUP BY 1 ORDER BY 1""")
show("New label by issue year and term", """
SELECT issue_year, term_months, count(*) AS loans, round(100 * avg(y), 2) AS default_24m_rate
FROM lab WHERE issue_year BETWEEN 2013 AND 2016 GROUP BY 1, 2 ORDER BY 1, 2""")
show("Old v1 label by issue year and term", """
SELECT issue_year, term_months, count(default_flag) AS loans,
       round(100 * avg(default_flag), 2) AS v1_default_rate
FROM base WHERE issue_year BETWEEN 2013 AND 2016 GROUP BY 1, 2 ORDER BY 1, 2""")

show("2016 by issue quarter", """
SELECT 'Q' || quarter(issue_date) AS quarter_2016, count(*) AS eligible_loans,
       round(100 * avg(y), 2) AS default_24m_rate
FROM lab WHERE issue_year = 2016 GROUP BY 1 ORDER BY 1""")

show("Eligible loans excluded for Late / Grace Period status, by issue year", f"""
SELECT issue_year,
  count(*) FILTER (WHERE loan_status = 'Late (31-120 days)') AS late_31_120,
  count(*) FILTER (WHERE loan_status = 'Late (16-30 days)') AS late_16_30,
  count(*) FILTER (WHERE loan_status = 'In Grace Period') AS grace,
  count(*) AS total_excluded
FROM base
WHERE issue_year BETWEEN 2013 AND 2016 AND loan_status IN {LATE_GRACE}
  AND issue_date + INTERVAL {WINDOW} MONTH <= DATE '{cutoff}'
GROUP BY 1 ORDER BY 1""")

show("2016 bound: every excluded Late (31-120 days) loan counted as a default "
     "(a bound only, not used for training)", f"""
WITH a AS (SELECT count(*) AS n, sum(y) AS d FROM lab WHERE issue_year = 2016),
     b AS (SELECT count(*) AS late FROM base
           WHERE issue_year = 2016 AND loan_status = 'Late (31-120 days)'
             AND issue_date + INTERVAL {WINDOW} MONTH <= DATE '{cutoff}')
SELECT round(100.0 * d / n, 2) AS actual_rate, late AS late_31_120_loans,
       round(100.0 * (d + late) / (n + late), 2) AS rate_if_all_late_defaulted
FROM a, b""")

show("Charged Off loans with no last_pymnt_d", f"""
SELECT count(*) AS total,
  count(*) FILTER (WHERE issue_date + INTERVAL {WINDOW} MONTH <= DATE '{cutoff}') AS eligible,
  (SELECT count(*) FROM lab WHERE loan_status = 'Charged Off' AND last_pymnt IS NULL AND y = 1)
    AS labelled_default_24m
FROM base WHERE loan_status = 'Charged Off' AND last_pymnt IS NULL""")

# Sensitivity: query only, nothing stored
parts = []
for window in (18, 24, 30):
    for lag in (0, 4, 6):
        parts.append(f"SELECT {window} AS window_m, {lag} AS lag_m, issue_year, count(*) AS n, "
                     f"100 * avg(y) AS rate FROM {labelled(window, lag)} "
                     f"WHERE issue_year BETWEEN 2013 AND 2016 GROUP BY issue_year")
sens = con.execute(" UNION ALL ".join(parts)).df()
rates = sens.pivot(index=["window_m", "lag_m"], columns="issue_year", values="rate")
counts = sens.pivot(index=["window_m", "lag_m"], columns="issue_year", values="n")
print("\nSensitivity: default rate (%) by issue year, for each window and lag (months)")
print(rates.to_string(float_format=lambda v: f"{v:.2f}"))
print("\nSensitivity: eligible loans behind each rate")
print(counts.to_string())
orders = {key: " < ".join(str(y) for y in row.sort_values().index) for key, row in rates.iterrows()}
print("\nYears ordered from lowest to highest rate:")
for (window, lag), order in orders.items():
    print(f"  window {window}, lag {lag}: {order}")
print("Same year order in all nine cases:", "yes" if len(set(orders.values())) == 1 else "NO")
full_2016 = con.execute("SELECT count(*) FROM base WHERE issue_year = 2016").fetchone()[0]
print(f"Note: at a 30-month window only part of 2016 is eligible (of {full_2016} loans issued).")
con.close()
