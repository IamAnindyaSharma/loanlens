"""Step 4c: train model v2 on the fixed 24-month label.

Same features, hyperparameters, categorical handling and time split as v1:
fit on issue_year <= 2014, early-stop on 2015, score on 2016.
The label's default timing rests on an assumed lag (see build_label_24m.py).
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
SPEC_V1 = ROOT / "models" / "feature_spec_v1.json"
METRICS_V1 = ROOT / "models" / "metrics_v1.json"
MODEL_PATH = ROOT / "models" / "risk_model_v2.json"
SPEC_PATH = ROOT / "models" / "feature_spec_v2.json"
METRICS_PATH = ROOT / "models" / "metrics_v2.json"
TARGET = "default_24m"
LEAKAGE_AUC = 0.90

existing = [p for p in (MODEL_PATH, SPEC_PATH, METRICS_PATH) if p.exists()]
if existing:
    sys.exit("Output files already exist, stopping so nothing is overwritten:\n"
             + "\n".join(str(p) for p in existing))

spec_v1 = json.loads(SPEC_V1.read_text())
features, categorical = spec_v1["features"], spec_v1["categorical"]
v1 = json.loads(METRICS_V1.read_text())

con = duckdb.connect(str(DB), read_only=True)
df = con.execute("SELECT * FROM loans_model_24m ORDER BY loan_id").df()
con.close()

# The table must hold exactly the allow-listed features, nothing extra
extra = set(df.columns) - set(features) - {"loan_id", "issue_year", TARGET, "split"}
if extra:
    sys.exit(f"Unexpected columns in loans_model_24m, stopping: {sorted(extra)}")

for c in categorical:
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
model.fit(fit[features], fit[TARGET],
          eval_set=[(stop[features], stop[TARGET])], verbose=False)

p_stop = model.predict_proba(stop[features])[:, 1]
p = model.predict_proba(val[features])[:, 1]
y = val[TARGET].to_numpy()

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
    "actual_default_rate_2015": round(float(stop[TARGET].mean()), 4),
    "mean_predicted_rate_2015": round(float(p_stop.mean()), 4),
}

# Band 1 = lowest predicted risk, band 10 = highest
band = pd.qcut(p, 10, labels=False, duplicates="drop") + 1
bands = (pd.DataFrame({"band": band, "actual": y, "predicted": p})
         .groupby("band")
         .agg(loans=("actual", "size"),
              actual_rate=("actual", "mean"),
              predicted_rate=("predicted", "mean")))

leakage = metrics["roc_auc"] > LEAKAGE_AUC

print("LoanLens step 4c, part 2: risk model v2 (target default_24m), scored on 2016")
print("ASSUMPTION: default timing = last payment month + 4 months; the charge-off date is not in the data.")
print()
for k, v in metrics.items():
    print(f"{k:26s} {v}")
print("\n10 bands by predicted risk (1 = lowest)")
print(bands.to_string(float_format=lambda v: f"{v:.4f}"))
print("Actual rate rises in every band:",
      "yes" if bands["actual_rate"].is_monotonic_increasing else "NO")

print("\nMean predicted vs actual default rate (%)")
rows = [("v2, 2015 (used for early stopping)", metrics["mean_predicted_rate_2015"],
         metrics["actual_default_rate_2015"]),
        ("v2, 2016", metrics["mean_predicted_rate"], metrics["actual_default_rate"]),
        ("v1, 2016 (old label)", v1["mean_predicted_rate"], v1["actual_default_rate"])]
for name, pred, actual in rows:
    print(f"  {name:36s} predicted {100 * pred:6.2f}  actual {100 * actual:6.2f}  "
          f"gap (actual - predicted) {100 * (actual - pred):+.2f} points")
print("v1 and v2 use different labels, so their rates and scores are not like for like.")

if leakage:
    print(f"\nWARNING: ROC-AUC above {LEAKAGE_AUC} means leakage. Model NOT saved.")
    sys.exit(1)

spec = {
    "features": features,
    "categorical": categorical,
    "category_levels": {c: df[c].cat.categories.tolist() for c in categorical},
    "target": TARGET,
    "label": "Charged Off or Default within 24 months of issue. Timing = last payment month "
             "+ 4 months; the lag is an assumption because the charge-off date is not in the data.",
    "table": "loans_model_24m",
    "split": spec_v1["split"],
}
with open(SPEC_PATH, "x") as f:
    json.dump(spec, f, indent=2)
with open(METRICS_PATH, "x") as f:
    json.dump(metrics, f, indent=2)
if MODEL_PATH.exists():
    sys.exit(f"{MODEL_PATH} appeared during the run, not overwriting")
model.save_model(str(MODEL_PATH))
print("\nSaved:", MODEL_PATH.name, SPEC_PATH.name, METRICS_PATH.name)
