"""Tool: default probability for one loan, with the top 5 SHAP drivers.

Reuses explain_loan from Step 5. Every model feature is required except
mths_since_last_delinq and emp_length_yrs. Missing fields badly inflate the
score: with only seven fields the average was 53% against 9% with all of them.

Rule (Step 8b, written before measuring): a field may be empty only if it is
empty in at least 2% of training loans (fit split of loans_model_24m). One
stated exception: mort_acc passes that test (10.2%) but is REQUIRED, because it
is blank only in loans issued up to 2012 and never from 2013 on.

Every result carries the model's caveat. This tool never approves or declines a loan.

No direct booster call is made here. Any that is added must pass
iteration_range=(0, best_iteration + 1); see explain.py.
"""
import math
import numbers
import sys

from common import HIDDEN_FIELDS, ROOT, Refusal, call

sys.path.insert(0, str(ROOT / "src" / "models"))
from explain import explain_loan, load_active  # noqa: E402

OPTIONAL_FIELDS = ("mths_since_last_delinq", "emp_length_yrs")
OUTCOME_FIELDS = {
    "total_pymnt", "total_pymnt_inv", "total_rec_prncp", "total_rec_int", "total_rec_late_fee",
    "recoveries", "collection_recovery_fee", "out_prncp", "out_prncp_inv", "last_pymnt_d",
    "last_pymnt_amnt", "next_pymnt_d", "last_credit_pull_d", "last_fico_range_high",
    "last_fico_range_low", "loan_status", "debt_settlement_flag", "default_flag", "default_24m",
}
# Values outside these limits are impossible, so they are refused
RANGES = {
    "loan_amnt": (500, 100_000), "int_rate": (1, 40), "installment": (0, 10_000),
    "emp_length_yrs": (0, 10), "annual_inc": (0, 200_000_000), "dti": (0, 1000),
    "delinq_2yrs": (0, 100), "fico_mid": (300, 850), "inq_last_6mths": (0, 100),
    "mths_since_last_delinq": (0, 1000), "open_acc": (0, 200), "pub_rec": (0, 100),
    "revol_bal": (0, 10_000_000), "revol_util": (0, 1000), "total_acc": (0, 300),
    "mort_acc": (0, 100), "pub_rec_bankruptcies": (0, 50), "credit_history_months": (0, 1200),
}
TERMS = (36, 60)


def _empty(v):
    return v is None or (isinstance(v, numbers.Real) and math.isnan(v))


def score_loan(features):
    def work(_):
        if not isinstance(features, dict):
            raise Refusal("features must be a dictionary of field name to value")
        _, spec, _, _ = load_active()
        allowed = spec["features"]
        extra = [k for k in features if k not in allowed]
        if extra:
            outcome = [k for k in extra if k in OUTCOME_FIELDS
                       or str(k).startswith(("hardship_", "settlement_"))]
            hidden = [k for k in extra if k in HIDDEN_FIELDS]
            unknown = [k for k in extra if k not in outcome and k not in hidden]
            parts = []
            if outcome:
                parts.append(f"banned outcome fields (known only after the loan starts): {outcome}")
            if hidden:
                parts.append(f"hidden personal fields: {hidden}")
            if unknown:
                parts.append(f"unknown fields: {unknown}")
            raise Refusal("Refused " + "; ".join(parts))
        missing = [k for k in allowed
                   if k not in OPTIONAL_FIELDS and _empty(features.get(k))]
        if missing:
            raise Refusal(f"Cannot score: missing required fields {missing}. "
                          f"Only these may be left empty: {list(OPTIONAL_FIELDS)}")
        for name, value in features.items():
            if _empty(value) or name in spec["categorical"]:
                continue
            if isinstance(value, bool) or not isinstance(value, numbers.Real):
                raise Refusal(f"{name} must be a number, got {value!r}")
            if name == "term_months":
                if value not in TERMS:
                    raise Refusal(f"term_months must be 36 or 60, got {value}")
            elif name in RANGES:
                low, high = RANGES[name]
                if not low <= value <= high:
                    raise Refusal(f"Impossible value for {name}: {value} "
                                  f"(must be between {low:,} and {high:,})")
        full = {name: features.get(name) for name in allowed}
        try:
            explained = explain_loan(full)
        except ValueError as e:
            raise Refusal(str(e))
        explained["fields_left_empty"] = [n for n in allowed if _empty(full[n])]
        explained["decision"] = ("Not given. Approving or declining an individual loan "
                                 "must be done by a person.")
        return explained, explained

    return call("score", {"features": features}, work)
