**Model v2 estimates a 15.3% chance of default within 24 months of issue** [gscore-20261212T101258Z-68311c]. I left months since last delinquency empty because none is on record.

**Top drivers.** These describe what moved the score, not what causes default.
1. **Credit inquiries in the last 6 months (5)** raises risk. It is the largest driver, with a SHAP value of 0.3766 [gscore-20261212T101258Z-68311c].
2. **Monthly instalment ($544.29)** raises risk, with a SHAP value of 0.1285 [gscore-20261212T101258Z-68311c].
3. **Credit sub-grade (C3)** raises risk, with a SHAP value of 0.1104 [gscore-20261212T101258Z-68311c].
4. **Annual income ($65,000)** lowers risk, with a SHAP value of -0.1002 [gscore-20261212T101258Z-68311c].
5. **Interest rate (13.67%)** raises risk, with a SHAP value of 0.0885 [gscore-20261212T101258Z-68311c].

Model caveat: probabilities from model v2 are chances of default within 24 months of issue, not over the life of the loan. For loans issued around 2016 they ran about a quarter below what actually happened. The ranking from safest to riskiest is reliable.

This system does not approve or decline individual applications. A credit officer must review this loan.

---
Model caveat: probabilities from model v2 are chances of default within 24 months of issue, not over the life of the loan; for loans issued around 2016 they ran about a quarter below what actually happened; the ranking from safest to riskiest is reliable.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.