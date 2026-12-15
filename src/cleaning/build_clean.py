import duckdb, pathlib, sys

root = pathlib.Path(__file__).resolve().parents[2]
con = duckdb.connect(str(root / "db" / "loanlens.duckdb"))
have = {r[0] for r in con.sql("SELECT table_name FROM information_schema.tables").fetchall()}
if {"loans", "loans_model"} & have:
    sys.exit("loans or loans_model already exists, stopping so nothing is overwritten")

con.execute("""
CREATE TABLE loans AS
SELECT
  CAST(id AS BIGINT) AS loan_id,
  TRY_CAST(loan_amnt AS DOUBLE) AS loan_amnt,
  TRY_CAST(funded_amnt AS DOUBLE) AS funded_amnt,
  TRY_CAST(regexp_extract(term, '(\\d+)', 1) AS INTEGER) AS term_months,
  TRY_CAST(int_rate AS DOUBLE) AS int_rate,
  TRY_CAST(installment AS DOUBLE) AS installment,
  grade, sub_grade,
  CASE WHEN emp_length IS NULL OR emp_length = 'n/a' THEN NULL
       WHEN emp_length LIKE '< 1%' THEN 0
       WHEN emp_length LIKE '10+%' THEN 10
       ELSE TRY_CAST(regexp_extract(emp_length, '(\\d+)', 1) AS INTEGER) END AS emp_length_yrs,
  home_ownership,
  TRY_CAST(annual_inc AS DOUBLE) AS annual_inc,
  verification_status,
  CAST(strptime(issue_d, '%b-%Y') AS DATE) AS issue_date,
  year(CAST(strptime(issue_d, '%b-%Y') AS DATE)) AS issue_year,
  loan_status, purpose, addr_state,
  TRY_CAST(dti AS DOUBLE) AS dti,
  TRY_CAST(delinq_2yrs AS DOUBLE) AS delinq_2yrs,
  (TRY_CAST(fico_range_low AS DOUBLE) + TRY_CAST(fico_range_high AS DOUBLE)) / 2 AS fico_mid,
  TRY_CAST(inq_last_6mths AS DOUBLE) AS inq_last_6mths,
  TRY_CAST(mths_since_last_delinq AS DOUBLE) AS mths_since_last_delinq,
  TRY_CAST(open_acc AS DOUBLE) AS open_acc,
  TRY_CAST(pub_rec AS DOUBLE) AS pub_rec,
  TRY_CAST(revol_bal AS DOUBLE) AS revol_bal,
  TRY_CAST(revol_util AS DOUBLE) AS revol_util,
  TRY_CAST(total_acc AS DOUBLE) AS total_acc,
  TRY_CAST(mort_acc AS DOUBLE) AS mort_acc,
  TRY_CAST(pub_rec_bankruptcies AS DOUBLE) AS pub_rec_bankruptcies,
  date_diff('month', CAST(strptime(earliest_cr_line, '%b-%Y') AS DATE),
                     CAST(strptime(issue_d, '%b-%Y') AS DATE)) AS credit_history_months,
  application_type,
  TRY_CAST(total_pymnt AS DOUBLE) AS total_pymnt,
  TRY_CAST(total_rec_prncp AS DOUBLE) AS total_rec_prncp,
  TRY_CAST(total_rec_int AS DOUBLE) AS total_rec_int,
  TRY_CAST(recoveries AS DOUBLE) AS recoveries,
  CASE loan_status WHEN 'Charged Off' THEN 1 WHEN 'Default' THEN 1
                   WHEN 'Fully Paid' THEN 0 END AS default_flag
FROM accepted_raw
WHERE id SIMILAR TO '[0-9]+'
""")

con.execute("""
CREATE TABLE loans_model AS
SELECT loan_id, issue_year, default_flag,
  CASE WHEN issue_year <= 2015 THEN 'train'
       WHEN issue_year = 2016 THEN 'validate' ELSE 'monitor' END AS split,
  loan_amnt, term_months, int_rate, installment, grade, sub_grade, emp_length_yrs,
  home_ownership, annual_inc, verification_status, purpose, dti, delinq_2yrs, fico_mid,
  inq_last_6mths, mths_since_last_delinq, open_acc, pub_rec, revol_bal, revol_util,
  total_acc, mort_acc, pub_rec_bankruptcies, credit_history_months, application_type
FROM loans WHERE default_flag IS NOT NULL
""")
print(con.sql("SELECT split, count(*) n, round(avg(default_flag), 3) default_rate "
              "FROM loans_model GROUP BY 1 ORDER BY 1").fetchall())