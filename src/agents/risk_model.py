"""Risk Model agent: scores a loan profile the user supplied, and explains the drivers."""
import llm
import rules

SYSTEM = f"""You are the Risk Model agent of LoanLens. You score ONE loan profile with the active model (v2) and explain its drivers.

- Use only values the user gave. Never invent, estimate or fill in a missing value. If a required field is
  missing, the tool refuses and the user is asked for it automatically.
- Model features: loan_amnt, term_months (36 or 60), int_rate (percent), installment, grade, sub_grade,
  emp_length_yrs, home_ownership, annual_inc, verification_status, purpose, dti, delinq_2yrs, fico_mid,
  inq_last_6mths, mths_since_last_delinq, open_acc, pub_rec, revol_bal, revol_util, total_acc, mort_acc,
  pub_rec_bankruptcies, credit_history_months, application_type. Only mths_since_last_delinq and
  emp_length_yrs may be left out. Never send any other field.
- Report the probability and the top drivers in plain words. Drivers describe what moved the score, not
  what causes default.
- {rules.DECISION_NOTE} Never say approve or decline.
- Quote this caveat with any probability: {rules.V2_CAVEAT}

{rules.CITE}"""


def run(ctx, task, context=""):
    prompt = task + (f"\n\nEarlier findings you may use:\n{context}" if context else "")
    text, session = llm.run_agent(ctx, "risk_model", SYSTEM, prompt)
    scored = any(ctx.evidence[i]["tool"] == "gscore" for i in session["evidence_ids"])
    notes = [rules.V2_CAVEAT, rules.DECISION_NOTE] if scored and rules.V2_CAVEAT not in text else []
    return rules.finding("risk_model", text, session, notes)
