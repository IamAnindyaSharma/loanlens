"""Only the active model's features may be sent to the model.

The list is read from the spec of the model named in models/ACTIVE_MODEL.txt
(feature_spec_v2.json while risk_model_v2 is active).
"""
import json

from refusal_log import ROOT, refuse

from common import HIDDEN_FIELDS

MODELS = ROOT / "models"
# Known only after the loan starts, so using them would be leakage
BANNED = {
    "total_pymnt", "total_pymnt_inv", "total_rec_prncp", "total_rec_int", "total_rec_late_fee",
    "recoveries", "collection_recovery_fee", "out_prncp", "out_prncp_inv", "last_pymnt_d",
    "last_pymnt_amnt", "next_pymnt_d", "last_credit_pull_d", "last_fico_range_high",
    "last_fico_range_low", "loan_status", "debt_settlement_flag", "default_flag", "default_24m",
}
BANNED_PREFIXES = ("hardship_", "settlement_")


def active_features():
    marker = MODELS / "ACTIVE_MODEL.txt"
    name = marker.read_text().strip() if marker.exists() else "risk_model_v1"
    spec = MODELS / f"feature_spec_{name.rsplit('_', 1)[-1]}.json"
    return json.loads(spec.read_text())["features"], spec.name


def check(features):
    """Refuse any input that is not on the active model's feature list."""
    if not isinstance(features, dict):
        refuse("feature_allowlist", "features must be a dictionary of field name to value")
    allowed, spec_name = active_features()
    extra = [str(k) for k in features if k not in allowed]
    if not extra:
        return
    banned = [k for k in extra if k.lower() in BANNED or k.lower().startswith(BANNED_PREFIXES)]
    hidden = [k for k in extra if k.lower() in HIDDEN_FIELDS]
    other = [k for k in extra if k not in banned and k not in hidden]
    parts = []
    if banned:
        parts.append(f"banned outcome fields (known only after the loan starts): {banned}")
    if hidden:
        parts.append(f"hidden personal fields: {hidden}")
    if other:
        parts.append(f"fields not in the model: {other}")
    refuse("feature_allowlist",
           f"Refused {'; '.join(parts)}. Send only the features listed in {spec_name}.", extra)
