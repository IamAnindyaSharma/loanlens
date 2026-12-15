import duckdb, pandas as pd, numpy as np, json, pathlib, sys
from xgboost import XGBClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss

root = pathlib.Path(__file__).resolve().parents[2]
mdir = root / "models"; mdir.mkdir(exist_ok=True)
paths = [mdir / n for n in ["risk_model_v1.json", "feature_spec_v1.json", "metrics_v1.json"]]
if any(p.exists() for p in paths):
    sys.exit("model v1 files already exist, stopping so nothing is overwritten")

con = duckdb.connect(str(root / "db" / "loanlens.duckdb"), read_only=True)
df = con.sql("SELECT * FROM loans_model").df()

CAT = ["grade", "sub_grade", "home_ownership", "verification_status",
       "purpose", "application_type"]
NOT_FEATURES = ["loan_id", "default_flag", "split", "issue_year"]
feats = [c for c in df.columns if c not in NOT_FEATURES]
for c in CAT:
    df[c] = df[c].astype("category")

train = df[df.split == "train"]
fit   = train[train.issue_year <= 2014]       # learns from these
stop  = train[train.issue_year == 2015]       # decides when to stop
val   = df[df.split == "validate"]            # 2016, never seen until scoring
print({k: len(v) for k, v in [("fit", fit), ("stop", stop), ("validate", val)]})

model = XGBClassifier(
    n_estimators=2000, learning_rate=0.05, max_depth=5,
    min_child_weight=20, subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
    eval_metric="auc", early_stopping_rounds=50,
    enable_categorical=True, tree_method="hist", n_jobs=-1, random_state=42)
model.fit(fit[feats], fit.default_flag,
          eval_set=[(stop[feats], stop.default_flag)], verbose=False)

p = model.predict_proba(val[feats])[:, 1]
y = val.default_flag.values
metrics = {
    "rows_fit": len(fit), "rows_validate": len(val),
    "best_iteration": int(model.best_iteration),
    "roc_auc": round(float(roc_auc_score(y, p)), 4),
    "pr_auc": round(float(average_precision_score(y, p)), 4),
    "brier": round(float(brier_score_loss(y, p)), 4),
    "actual_default_rate": round(float(y.mean()), 4),
    "mean_predicted_rate": round(float(p.mean()), 4),
}

band = pd.qcut(p, 10, labels=False, duplicates="drop")
gains = (pd.DataFrame({"band": band, "actual": y, "pred": p})
         .groupby("band").agg(loans=("actual", "size"),
                              actual_rate=("actual", "mean"),
                              predicted_rate=("pred", "mean")).round(4))

if metrics["roc_auc"] > 0.90:
    print("WARNING: AUC above 0.90 strongly suggests a leakage column got through")

model.save_model(str(paths[0]))
paths[1].write_text(json.dumps(
    {"features": feats, "categorical": CAT, "target": "default_flag",
     "trained_on": "issue_year <= 2014", "validated_on": "issue_year == 2016",
     "banned_reason": "only origination-time fields are permitted"}, indent=2))
paths[2].write_text(json.dumps(metrics, indent=2))
print(metrics); print(gains)