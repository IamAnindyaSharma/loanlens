**Direct answer:** For a default rate on loans issued in 2017 that is computed from finished loans (loan_status), the reporting standard requires the report to state that many of these loans had not finished when the data ends, so finished loans are not a fair sample of those years [gpolicy-20261212T102428Z-baa5a4, reporting_standards.md §3.1]. The report should also say which default definition it uses: loan_status (default_flag, finished loans only) or the 24-month default label (default_24m).

**Cohort caveat (reporting_standards.md)**
- The caveat applies to loans issued from 2016 to 2018, which includes 2017 [gpolicy-20261212T102428Z-baa5a4].
- It does not apply to origination amounts, portfolio shares, or the 24-month default label for loans with a complete 24-month window [gpolicy-20261212T102428Z-baa5a4].

**Definition and window (model_governance.md)**
- A loan counts as a default if it was Charged Off or in Default within 24 months of issue. It is measured only on loans with a complete 24-month window [gpolicy-20261212T102428Z-baa5a4].
- Default timing is the last payment month plus 4 months. This is an assumption because the charge-off date is not recorded [gpolicy-20261212T102428Z-baa5a4].
- This definition is documented for the predicted-versus-actual test. The documents do not say whether it governs every quoted default rate, and I found no general rule on this.

**Model caveat (model_governance.md), if model probabilities are reported**
- The probabilities are chances of default within 24 months of issue, not over the life of the loan [gpolicy-20261212T102428Z-baa5a4].
- For loans issued around 2016 they ran about a quarter below what actually happened. The ranking from safest to riskiest is reliable [gpolicy-20261212T102428Z-baa5a4].

**Evidence and verification (reporting_standards.md)**
- Every number must carry the id of the query or source that produced it (§1.1), and every statement about policy must cite the document and section (§1.2) [gpolicy-20261212T102428Z-baa5a4].
- A reported percentage must match its recomputed value within the tolerance the standard sets. A failed draft may be retried at most 2 times. Anything still unverified must be listed in the report [gpolicy-20261212T102428Z-5b997b].

**Year-to-year changes**
- A change of more than 10% in a portfolio measure from one issue year to the next must be explained in the report (§6.1) [gpolicy-20261212T102428Z-5b997b]. The text does not say whether a default rate counts as a "portfolio measure".
- pricing_policy.md requires an off-cycle pricing review if the observed default rate of any grade rises by more than 2 percentage points from one issue year to the next [gpolicy-20261212T102428Z-5b997b].

**Not established**
- The policy documents set no rule on the denominator beyond the restriction to loans with a complete 24-month window. They set no minimum seasoning for a general default rate and no other required disclosure.
- If a report needs a rule on any of these, a person must decide.
- No sections conflict, and none were withheld.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

## Could not verify
- model review: The report should also say which default definition it uses: loan_status (default_flag, finished loans only) or the 24-month default label (default_24m). - None of the returned sections requires stating which default definition is used. reporting_standards §3.1 only requires the maturity caveat. The requirement comes from the project rules, not from the policy text.
- model review: A reported percentage must match its recomputed value within the tolerance the standard sets. - This is supported by §4.1, but the draft cites gpolicy id 5b997b without the section. The tolerance is 0.01 percentage points, and the draft does not state it. Minor: the citation lacks the document and section as §1.2 requires.