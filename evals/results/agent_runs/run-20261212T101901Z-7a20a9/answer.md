I searched a second time, using policy wording. I read all 10 sections from both searches. My conclusion is unchanged.

**What the policy documents say:** None of the sections says which borrower characteristics matter most to the model. None says how much weight loan term carries. The relevant sections are:
- model_governance.md §1 covers when the model must be revalidated and who may change it [gpolicy-20261212T101914Z-c044ff].
- model_governance.md §2 is the predicted-versus-actual test. It says the model "must be revalidated if the gap is more than **20%** of the actual rate, in either direction" [gpolicy-20261212T101914Z-c044ff].
- credit_policy.md §3 sets a maximum debt-to-income ratio of **40%** and requires verified income above **35%** [gpolicy-20261212T101914Z-c044ff]. These are eligibility rules, not statements about model importance.
- reporting_standards.md §3 covers recent loans [gpolicy-20261212T101914Z-c044ff]. It does not apply here, because I used the 24-month label and did not report 2016–2018 loan_status rates.

Because the documents say nothing on feature importance, I can't confirm or refute the claim from policy. On the question of loan term, the policy documents set no such limit.

**What the data shows** (24-month default label, `default_24m`):
- Risk rises steeply with grade, from 3.1% for grade A to 36.3% for grade G on 36-month loans [gsql-20261212T101905Z-71845e].
- At the same grade, 60-month loans often default less often within 24 months. Grade C is 10.1% against 12.5%, and grade G is 32.4% against 36.3% [gsql-20261212T101905Z-71845e].
- So term is not irrelevant in the raw data, but I did not measure how much the model relies on it.

**To settle it:** ask the model owners for global feature importance. Alternatively, send complete loan profiles that differ only in term, and I'll compare the scores and drivers.

Model caveat: probabilities from model v2 are chances of default within 24 months of issue, not over the life of the loan; for loans issued around 2016 they ran about a quarter below what actually happened; the ranking from safest to riskiest is reliable [gpolicy-20261212T101914Z-c044ff].

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.