"""Step 4: train the risk model.

Fit on issue_year <= 2014, early-stop on 2015, score on the validate split (2016).
Never overwrites an output file. Saves no model if ROC-AUC > 0.90 (leakage).
"""
import json
import pathlib
import sys

import duckdb
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from xgboost import XGBClassifier

ROOT = pathlib.Path(__file__).resolve().parents[2]
DB = ROOT / "db" / "loanlens.duckdb"
MODEL_PATH = ROOT / "models" / "risk_model_v1.json"
SPEC_PATH = ROOT / "models" / "feature_spec_v1.json"
METRICS_PATH = ROOT / "models" / "metrics_v1.json"
REPORT_PATH = ROOT / "reports" / "step4_results_v1.txt"

CATEGORICAL = ["grade", "sub_grade", "home_ownership", "verification_status",
               "purpose", "application_type"]
NOT_FEATURES = ["loan_id", "default_flag", "split", "issue_year"]
# Leakage and never-use columns from CLAUDE.md
BANNED = {
    "total_pymnt", "total_pymnt_inv", "total_rec_prncp", "total_rec_int",
    "total_rec_late_fee", "recoveries", "collection_recovery_fee", "out_prncp",
    "out_prncp_inv", "last_pymnt_d", "last_pymnt_amnt", "next_pymnt_d",
    "last_credit_pull_d", "last_fico_range_high", "last_fico_range_low",
    "loan_status", "debt_settlement_flag", "member_id", "emp_title", "url",
    "desc", "title", "zip_code", "addr_state",
}
BANNED_PREFIXES = ("hardship_", "settlement_")
LEAKAGE_AUC = 0.90

existing = [p for p in (MODEL_PATH, SPEC_PATH, METRICS_PATH, REPORT_PATH) if p.exists()]
if existing:
    sys.exit("Output files already exist, stopping so nothing is overwritten:\n"
             + "\n".join(str(p) for p in existing))

con = duckdb.connect(str(DB), read_only=True)
df = con.execute("SELECT * FROM loans_model ORDER BY loan_id").df()
con.close()

features = [c for c in df.columns if c not in NOT_FEATURES]
leaked = [c for c in features if c in BANNED or c.startswith(BANNED_PREFIXES)]
if leaked:
    sys.exit(f"Banned columns in loans_model, stopping: {leaked}")

# Cast before splitting so all sets share the same category levels
for c in CATEGORICAL:
    df[c] = df[c].astype("category")

train = df[df["split"] == "train"]
fit = train[train["issue_year"] <= 2014]
stop = train[train["issue_year"] == 2015]
val = df[df["split"] == "validate"]

model = XGBClassifier(
    n_estimators=2000, learning_rate=0.05, max_depth=5,
    min_child_weight=20, subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
    eval_metric="auc", early_stopping_rounds=50,
    enable_categorical=True, tree_method="hist", n_jobs=-1, random_state=42,
)
model.fit(fit[features], fit["default_flag"],
          eval_set=[(stop[features], stop["default_flag"])], verbose=False)

p = model.predict_proba(val[features])[:, 1]
y = val["default_flag"].to_numpy()

metrics = {
    "rows_fit": len(fit),
    "rows_early_stop": len(stop),
    "rows_validate": len(val),
    "best_iteration": int(model.best_iteration),
    "roc_auc": round(float(roc_auc_score(y, p)), 4),
    "pr_auc": round(float(average_precision_score(y, p)), 4),
    "brier": round(float(brier_score_loss(y, p)), 4),
    "actual_default_rate": round(float(y.mean()), 4),
    "mean_predicted_rate": round(float(p.mean()), 4),
}

# Band 1 = lowest predicted risk, band 10 = highest
band = pd.qcut(p, 10, labels=False, duplicates="drop") + 1
bands = (pd.DataFrame({"band": band, "actual": y, "predicted": p})
         .groupby("band")
         .agg(loans=("actual", "size"),
              actual_rate=("actual", "mean"),
              predicted_rate=("predicted", "mean")))

leakage = metrics["roc_auc"] > LEAKAGE_AUC

lines = ["LoanLens step 4: risk model v1, scored on the validate split (2016)", ""]
lines += [f"{k:22s} {v}" for k, v in metrics.items()]
lines += ["", "10 bands by predicted risk (1 = lowest)",
          bands.to_string(float_format=lambda v: f"{v:.4f}")]
if leakage:
    lines += ["", f"WARNING: ROC-AUC above {LEAKAGE_AUC} means leakage. Model NOT saved."]
report = "\n".join(lines) + "\n"
print(report, end="")

REPORT_PATH.parent.mkdir(exist_ok=True)
with open(REPORT_PATH, "x") as f:
    f.write(report)

if leakage:
    sys.exit(1)

MODEL_PATH.parent.mkdir(exist_ok=True)
spec = {
    "features": features,
    "categorical": CATEGORICAL,
    "category_levels": {c: df[c].cat.categories.tolist() for c in CATEGORICAL},
    "target": "default_flag",
    "split": {
        "fit": "split = 'train' and issue_year <= 2014",
        "early_stop": "split = 'train' and issue_year = 2015",
        "validate": "split = 'validate' (issue_year = 2016)",
    },
}
with open(SPEC_PATH, "x") as f:
    json.dump(spec, f, indent=2)
with open(METRICS_PATH, "x") as f:
    json.dump(metrics, f, indent=2)
# save_model has no exclusive mode, so check again right before writing
if MODEL_PATH.exists():
    sys.exit(f"{MODEL_PATH} appeared during the run, not overwriting")
model.save_model(str(MODEL_PATH))
print("\nSaved:", MODEL_PATH.name, SPEC_PATH.name, METRICS_PATH.name, REPORT_PATH.name)
