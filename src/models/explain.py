"""Step 5: explain the active risk model with SHAP.

explain_loan(features)  -> probability plus the top 5 drivers in plain English
global_importance()     -> mean absolute SHAP per feature, as a table and a chart

TREE COUNT: the model was early-stopped. v2 holds 347 trees but its best
iteration is 296 (0-based), and both predict_proba and shap.TreeExplainer use
only the trees up to there. Any DIRECT booster call (booster.predict, including
pred_contribs or output_margin) must pass
iteration_range=(0, model.best_iteration + 1), or it uses all 347 trees and
disagrees with the scores shown here. Step 8's score_loan must follow this.
"""
import json
import math
import numbers
import pathlib
import sys
from functools import lru_cache

import duckdb
import numpy as np
import pandas as pd
import shap
from xgboost import XGBClassifier

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
DB = ROOT / "db" / "loanlens.duckdb"
IMPORTANCE_TXT = REPORTS / "step5_global_importance_v1.txt"
IMPORTANCE_PNG = REPORTS / "step5_global_importance_v1.png"
RESULTS_TXT = REPORTS / "step5_results_v1.txt"
SAMPLE_SIZE = 20_000
SEED = 42

# feature -> (plain name, value format). Only allow-listed features appear here.
LABELS = {
    "loan_amnt": ("Loan amount", "${:,.0f}"),
    "term_months": ("Loan term", "{:.0f} months"),
    "int_rate": ("Interest rate", "{:.2f}%"),
    "installment": ("Monthly instalment", "${:,.2f}"),
    "grade": ("Credit grade", "{}"),
    "sub_grade": ("Credit sub-grade", "{}"),
    "emp_length_yrs": ("Years in employment (10 means 10 or more)", "{:.0f}"),
    "home_ownership": ("Home ownership", "{}"),
    "annual_inc": ("Annual income", "${:,.0f}"),
    "verification_status": ("Income verification", "{}"),
    "purpose": ("Loan purpose", "{}"),
    "dti": ("Debt-to-income ratio", "{:.1f}%"),
    "delinq_2yrs": ("Delinquencies in the last 2 years", "{:.0f}"),
    "fico_mid": ("FICO score", "{:.0f}"),
    "inq_last_6mths": ("Credit inquiries in the last 6 months", "{:.0f}"),
    "mths_since_last_delinq": ("Months since last delinquency", "{:.0f}"),
    "open_acc": ("Open credit accounts", "{:.0f}"),
    "pub_rec": ("Derogatory public records", "{:.0f}"),
    "revol_bal": ("Revolving balance", "${:,.0f}"),
    "revol_util": ("Revolving credit utilisation", "{:.1f}%"),
    "total_acc": ("Total credit accounts ever", "{:.0f}"),
    "mort_acc": ("Mortgage accounts", "{:.0f}"),
    "pub_rec_bankruptcies": ("Bankruptcies on public record", "{:.0f}"),
    "credit_history_months": ("Length of credit history", "{:.0f} months"),
    "application_type": ("Application type", "{}"),
}

CAVEATS = {
    "risk_model_v2": (
        "This is the chance of default within 24 months of issue, not over the life of the loan. "
        "For loans issued around 2016 these probabilities ran about a quarter below what actually "
        "happened. The ranking from safest to riskiest is reliable. (Default timing in the training "
        "label is last payment + 4 months, which is an assumption.)"),
    "risk_model_v1": (
        "Model v1 was trained on finished loans only. For 2016 loans its probabilities ran below "
        "the observed default rate, and that rate is itself probably inflated. Use it for ranking."),
}


@lru_cache(maxsize=1)
def load_active():
    """Load the model named in ACTIVE_MODEL.txt (v1 if absent) and its feature spec."""
    pointer = MODELS / "ACTIVE_MODEL.txt"
    name = pointer.read_text().strip() if pointer.exists() else "risk_model_v1"
    if name not in CAVEATS:
        raise ValueError(f"Unknown active model: {name!r}")
    version = name.rsplit("_", 1)[1]
    spec = json.loads((MODELS / f"feature_spec_{version}.json").read_text())
    unlabelled = [f for f in spec["features"] if f not in LABELS]
    if unlabelled:
        raise ValueError(f"Features with no approved display name: {unlabelled}")
    model = XGBClassifier()
    model.load_model(str(MODELS / f"{name}.json"))
    return name, spec, model, shap.TreeExplainer(model)


def _frame(df):
    """Order the columns and apply the training-time category levels."""
    _, spec, _, _ = load_active()
    X = df[spec["features"]].copy()
    for c in spec["features"]:
        if c in spec["categorical"]:
            X[c] = pd.Categorical(X[c], categories=spec["category_levels"][c])
        else:
            X[c] = pd.to_numeric(X[c]).astype("float64")
    return X


def _is_missing(v):
    return v is None or v is pd.NA or (isinstance(v, numbers.Real) and math.isnan(v))


def _validate(features):
    _, spec, _, _ = load_active()
    if not isinstance(features, dict):
        raise ValueError("features must be a dict of feature name to value")
    extra = sorted(set(features) - set(spec["features"]))
    if extra:
        raise ValueError(f"Refused: not on the model's allow-list: {extra}")
    missing = sorted(set(spec["features"]) - set(features))
    if missing:
        raise ValueError(f"Missing features (use None for an unknown value): {missing}")
    clean = {}
    for name, v in features.items():
        if _is_missing(v):
            clean[name] = None
        elif name in spec["categorical"]:
            if v not in spec["category_levels"][name]:
                raise ValueError(f"Unknown value for {name}: {v!r}. "
                                 f"Allowed: {spec['category_levels'][name]}")
            clean[name] = v
        else:
            if isinstance(v, bool) or not isinstance(v, numbers.Real) or math.isinf(v):
                raise ValueError(f"{name} must be a finite number or None, got {v!r}")
            clean[name] = float(v)
    return clean


def _display(name, v):
    if v is None:
        return "none on record" if name == "mths_since_last_delinq" else "not reported"
    return LABELS[name][1].format(v)


def explain_loan(features: dict) -> dict:
    """Score one loan and give the five features that moved its score most."""
    clean = _validate(features)
    model_name, spec, model, explainer = load_active()
    X = _frame(pd.DataFrame([clean]))
    probability = float(model.predict_proba(X)[0, 1])
    contrib = explainer.shap_values(X)[0]
    drivers = []
    for i in np.argsort(-np.abs(contrib))[:5]:
        name = spec["features"][i]
        direction = "raises" if contrib[i] > 0 else "lowers"
        value = _display(name, clean[name])
        drivers.append({
            "feature": name,
            "value": value,
            "direction": f"{direction} risk",
            "shap": round(float(contrib[i]), 4),
            "sentence": f"{LABELS[name][0]} ({value}) {direction} the estimated risk.",
        })
    return {"model": model_name, "probability": probability,
            "drivers": drivers, "caveat": CAVEATS[model_name]}


@lru_cache(maxsize=1)
def _validate_sample():
    """A fixed random sample of the 2016 validate split, with its SHAP values."""
    model_name, spec, model, explainer = load_active()
    table, target = (("loans_model_24m", "default_24m") if model_name == "risk_model_v2"
                     else ("loans_model", "default_flag"))
    con = duckdb.connect(str(DB), read_only=True)
    df = con.execute(f"SELECT * FROM {table} WHERE split = 'validate' ORDER BY loan_id").df()
    con.close()
    df = df.sample(SAMPLE_SIZE, random_state=SEED).reset_index(drop=True)
    X = _frame(df)
    return df, X, explainer.shap_values(X), target


def global_importance() -> pd.Series:
    """Mean absolute SHAP per feature (log-odds units); saves a table and a chart."""
    for path in (IMPORTANCE_TXT, IMPORTANCE_PNG):
        if path.exists():
            raise FileExistsError(f"{path} already exists, not overwriting")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    model_name, spec, _, _ = load_active()
    _, _, values, _ = _validate_sample()
    imp = pd.Series(np.abs(values).mean(axis=0), index=spec["features"]).sort_values(ascending=False)

    lines = [f"Global importance, {model_name}: mean absolute SHAP value (log-odds)",
             f"Sample: {SAMPLE_SIZE:,} loans from the 2016 validate split, seed {SEED}", "",
             f"{'rank':>4}  {'feature':24s} {'mean |SHAP|':>11}  {'share':>6}"]
    lines += [f"{r:4d}  {f:24s} {v:11.4f}  {100 * v / imp.sum():5.1f}%"
              for r, (f, v) in enumerate(imp.items(), 1)]
    with open(IMPORTANCE_TXT, "x") as f:
        f.write("\n".join(lines) + "\n")

    fig, ax = plt.subplots(figsize=(9, 8))
    ax.barh([LABELS[f][0] for f in imp.index][::-1], imp.values[::-1], color="#2f6f9f")
    ax.set_xlabel("Mean absolute SHAP value (log-odds)")
    ax.set_title(f"What moves the score most: {model_name}, {SAMPLE_SIZE:,} loans from 2016")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    with open(IMPORTANCE_PNG, "xb") as f:
        fig.savefig(f, format="png", dpi=150)
    plt.close(fig)
    return imp


def main():
    existing = [p for p in (IMPORTANCE_TXT, IMPORTANCE_PNG, RESULTS_TXT) if p.exists()]
    if existing:
        sys.exit("Output files already exist, stopping: " + ", ".join(map(str, existing)))

    model_name, spec, model, explainer = load_active()
    df, X, values, target = _validate_sample()
    probs = model.predict_proba(X)[:, 1]
    base = float(np.ravel(explainer.expected_value)[0])
    rebuilt = 1 / (1 + np.exp(-(base + values.sum(axis=1))))
    max_diff = float(np.abs(rebuilt - probs).max())
    n_trees = model.get_booster().num_boosted_rounds()

    out = [f"LoanLens step 5: explaining {model_name}", "",
           "SHAP reconstruction check",
           f"  loans checked: {len(df):,}",
           f"  max |probability rebuilt from SHAP - predict_proba|: {max_diff:.2e}", "",
           f"Trees: SHAP and predict_proba use the best iteration ({model.best_iteration} of "
           f"{n_trees} trees). Any direct booster call must pass "
           "iteration_range=(0, best_iteration + 1).", ""]

    imp = global_importance()
    ranks = {f: r for r, f in enumerate(imp.index, 1)}
    out += ["Global importance, top 10 (mean absolute SHAP, log-odds)"]
    out += [f"  {r:2d}. {f:24s} {v:.4f}" for r, (f, v) in enumerate(imp.head(10).items(), 1)]
    out += ["", "Expected drivers, rank out of " + str(len(imp))]
    out += [f"  {f:12s} {ranks[f]}" for f in
            ["fico_mid", "int_rate", "grade", "sub_grade", "dti", "term_months"]]
    out += ["", f"term_months ranks {ranks['term_months']} of {len(imp)}.",
            f"annual_inc ranks {ranks['annual_inc']}: "
            f"{'in' if ranks['annual_inc'] <= 5 else 'NOT in'} the top 5.", ""]

    # Loans at the 10th, 50th and 90th percentile of predicted risk, picked without outcomes
    order = np.argsort(probs, kind="stable")
    out.append("Three sample loans from the 2016 validate split")
    for title, q in [("Low risk (10th percentile)", 0.10), ("Middle (50th percentile)", 0.50),
                     ("High risk (90th percentile)", 0.90)]:
        row = df.iloc[order[int(q * (len(order) - 1))]]
        loan = {f: (None if pd.isna(row[f]) else row[f]) for f in spec["features"]}
        result = explain_loan(loan)
        outcome = "defaulted" if row[target] == 1 else "did not default"
        out += ["", f"{title}: loan {int(row['loan_id'])}",
                f"  predicted 24-month default probability: {100 * result['probability']:.2f}%",
                f"  actual 24-month outcome (information only): {outcome}",
                "  top 5 drivers:"]
        out += [f"    {n}. {d['sentence']}  [SHAP {d['shap']:+.3f}]"
                for n, d in enumerate(result["drivers"], 1)]
    out += ["", "Note: " + CAVEATS[model_name],
            "Drivers show what moved the model's score compared with its average. "
            "They are not proof of what causes default."]

    report = "\n".join(out) + "\n"
    print(report, end="")
    with open(RESULTS_TXT, "x") as f:
        f.write(report)


if __name__ == "__main__":
    main()
