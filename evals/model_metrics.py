"""Step 13: offline metrics of the active model (plain code, no agent, no model call).

    .venv/bin/python evals/model_metrics.py

Reads models/ACTIVE_MODEL.txt (must name risk_model_v2), the model, its feature spec and the
loans_model_24m table through a read-only DuckDB connection. Computes, for the 2016 validate
split and for the monitor split (loans issued January to March 2017, the only later loans with
a complete 24-month window): ROC-AUC, PR-AUC, Brier score, actual 24-month default rate and mean
predicted rate. Writes evals/results/step13_model_metrics_v1.json with "x" (never overwrites).
Boosted rounds used: iteration_range=(0, best_iteration + 1), as everywhere else in the project.
"""
import datetime
import json
import pathlib
import sys

import duckdb
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from xgboost import XGBClassifier

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "db" / "loanlens.duckdb"
MODELS = ROOT / "models"
OUT = ROOT / "evals" / "results" / "step13_model_metrics_v1.json"
TARGET = "default_24m"
LEAKAGE_AUC = 0.90
EXPECTED_2016 = {"roc_auc": 0.7049, "mean_predicted_rate": 0.0896, "actual_default_rate": 0.1207}
LABEL_NOTE = ("Label: Charged Off or Default within 24 months of issue; timing uses the last payment "
              "month plus an ASSUMED 4-month lag (the charge-off date is not in the data).")
MATURITY_NOTE = ("Maturity caveat (Step 4b): the data ends in 2018Q4; loan_status rates for 2016 to 2018 "
                 "come from finished loans only (2016 probably inflated, 2018 likely deflated). The "
                 "24-month label used here gives every loan in these splits a complete window.")
V2_NOTE = ("Model v2 probabilities are chances of default within 24 months of issue, not over the life "
           "of the loan; for loans issued around 2016 they ran about a quarter below what actually "
           "happened; the ranking from safest to riskiest is reliable.")


def load():
    active = (MODELS / "ACTIVE_MODEL.txt").read_text().strip()
    if active != "risk_model_v2":
        sys.exit(f"ACTIVE_MODEL.txt names {active!r}; this script is written for risk_model_v2. Stopping.")
    spec = json.loads((MODELS / "feature_spec_v2.json").read_text())
    stored = json.loads((MODELS / "metrics_v2.json").read_text())
    model = XGBClassifier()
    model.load_model(str(MODELS / "risk_model_v2.json"))
    return active, spec, stored, model


def frame(spec, split):
    cols = ", ".join(spec["features"] + ["issue_year", TARGET])
    con = duckdb.connect(str(DB), read_only=True)
    try:
        df = con.execute(f"SELECT {cols} FROM loans_model_24m WHERE split = ? ORDER BY loan_id",
                         [split]).df()
    finally:
        con.close()
    for c in spec["categorical"]:
        df[c] = pd.Categorical(df[c], categories=spec["category_levels"][c])
    return df


def metrics(model, spec, best, df):
    p = model.predict_proba(df[spec["features"]], iteration_range=(0, best + 1))[:, 1]
    y = df[TARGET].to_numpy()
    auc = float(roc_auc_score(y, p))
    return {"rows": int(len(df)), "issue_years": sorted(int(v) for v in df["issue_year"].unique()),
            "roc_auc": round(auc, 4), "pr_auc": round(float(average_precision_score(y, p)), 4),
            "brier": round(float(brier_score_loss(y, p)), 4),
            "actual_default_rate": round(float(y.mean()), 4),
            "mean_predicted_rate": round(float(p.mean()), 4),
            "gap_points": round(100 * float(y.mean() - p.mean()), 2),
            "gap_share_of_actual": round(float((y.mean() - p.mean()) / y.mean()), 4),
            "leakage_flag": auc > LEAKAGE_AUC}


def main():
    if OUT.exists():
        sys.exit(f"{OUT} exists; stopping so nothing is overwritten.")
    active, spec, stored, model = load()
    best = int(stored["best_iteration"])
    out = {"written": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "model": active, "best_iteration": best, "label": LABEL_NOTE, "maturity_caveat": MATURITY_NOTE,
           "v2_caveat": V2_NOTE, "splits": {}}
    for name, split in (("validate_2016", "validate"), ("monitor_2017q1", "monitor")):
        out["splits"][name] = metrics(model, spec, best, frame(spec, split))
    v = out["splits"]["validate_2016"]
    out["check_against_metrics_v2"] = {k: {"stored": EXPECTED_2016[k], "now": v[k],
                                           "same_to_4_dp": abs(v[k] - EXPECTED_2016[k]) < 5e-5}
                                       for k in EXPECTED_2016}
    if any(s["leakage_flag"] for s in out["splits"].values()):
        sys.exit("ROC-AUC above 0.90: treat as leakage. Nothing written.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
