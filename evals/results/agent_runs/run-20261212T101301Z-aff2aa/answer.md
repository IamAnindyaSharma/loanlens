**Result:** The risk model gives this profile a predicted 24-month default probability of 15.3% [gscore-20261212T101306Z-8dcd42]. This uses the 24-month default label (default_24m), not the loan_status definition.

**Top drivers** [gscore-20261212T101306Z-8dcd42]:
1. Credit inquiries in the last 6 months (5) are raising risk (SHAP 0.3766).
2. The monthly instalment ($544.29) is raising risk (SHAP 0.1285).
3. The sub-grade (C3) is raising risk (SHAP 0.1104).
4. Annual income ($65,000) is lowering risk (SHAP -0.1002).
5. The interest rate (13.67%) is raising risk (SHAP 0.0885).

**Notes:**
- Months since last delinquency was left empty because the profile has no delinquency on record [gscore-20261212T101306Z-8dcd42].
- Model caveat: model v2 probabilities are chances of default within 24 months of issue, not over the life of the loan. For loans issued around 2016, they ran about a quarter below what actually happened. The ranking from safest to riskiest is reliable [gscore-20261212T101306Z-8dcd42].

This system does not approve or decline applications. This one goes to a credit officer for human review.

---
Model caveat: probabilities from model v2 are chances of default within 24 months of issue, not over the life of the loan; for loans issued around 2016 they ran about a quarter below what actually happened; the ranking from safest to riskiest is reliable.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.