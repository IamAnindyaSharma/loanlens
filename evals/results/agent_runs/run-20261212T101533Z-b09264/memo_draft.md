**DRAFT - not approved.** Written by LoanLens agents from the evidence below. It is not final until a person approves it.

# Grade E lending in 2017: concentration against the limit and charge-off performance

## Summary

- Grade E was 5.17% of the 2017 amount issued [gsql-20261212T101543Z-910029], which exceeds the current 5% limit in the written policy [gpolicy-20261212T101540Z-acbdcb].
- Grade E's share fell through the year, from 6.09% in Q1 to 4.38% in Q4 [gsql-20261212T101543Z-bff589]. Q1 to Q3 each exceed the limit, and Q4 is within it.
- Grade E charges off at roughly twice the rate of all grades in every vintage from 2013 to 2017. The difference is statistically significant in every vintage (p<0.001 [gsql-20261212T101543Z-2fd7be]).
- The 2017 vintage is immature, so its charge-off rate is a weak guide.
- The policy documents set no charge-off limit for grade E.

## Findings

**Concentration.** The figures cover all 2017 loans by funded amount, including loans still running. No groups were left out. Grade E funded $340,651,725 of $6,584,957,075 [gsql-20261212T101543Z-910029].

Evidence for the quarterly shares: [gsql-20261212T101543Z-bff589].

| Quarter | Grade E share |
|---|---|
| Q1 | 6.09% |
| Q2 | 5.38% |
| Q3 | 5.06% |
| Q4 | 4.38% |

- Q1 to Q3 exceed the current limit. Q4 is below it, and also below the early-warning level, which is 90% of the limit [gpolicy-20261212T101540Z-acbdcb].
- The policy measures the limit per calendar year, so the full-year figure is the relevant test. Q4 alone does not offset the earlier quarters.

**Charge-off performance.** The outcome definition is loan_status. A loan counts as charged off if its status is Charged Off or Default. Rates are over finished loans only (Fully Paid, Charged Off or Default), and loans still running are excluded. No small groups were dropped. Evidence for all figures in this section: [gsql-20261212T101543Z-2fd7be].

| Vintage | Grade E rate by count | All grades rate by count |
|---|---|---|
| 2013 | 28.5% | 15.6% |
| 2016 | 44.3% | 23.3% |
| 2017 | 41.1% | 23.1% |

- The grade E rate by count was 35.6% for 2014 and 41.9% for 2015 [gsql-20261212T101543Z-2fd7be].
- Rates by amount run slightly above rates by count. For 2017 the rate by amount is 42.9% for grade E against 25.6% for all grades [gsql-20261212T101543Z-2fd7be].
- A two-proportion z-test of grade E against non-E loans gives p<0.001 in every vintage [gsql-20261212T101543Z-2fd7be]. These intervals compare grade E with non-E loans, not with all grades.
- The 2013 vintage is essentially complete, with 10 unresolved loans overall [gsql-20261212T101543Z-2fd7be]. It is the cleanest benchmark.
- The dip from 2016 to 2017 should not be read as an improvement.

**Immaturity of 2017.** Of 443,579 loans issued in 2017, 274,258 are unresolved, and 9,953 of those are grade E [gsql-20261212T101543Z-2fd7be]. For grade E, 49.4% of 2017 loans are unresolved, against 61.8% for all grades [gsql-20261212T101543Z-2fd7be].

Worst-case bounds for 2017, treating every unresolved loan as fully paid (low) or charged off (high):
- Grade E: 20.8% to 70.2% [gsql-20261212T101543Z-2fd7be].
- All grades: 8.8% to 70.7% [gsql-20261212T101543Z-2fd7be].

These bounds are too wide to support a conclusion. Unresolved loans in 2016 number 141,302 overall and 7,268 for grade E. In 2015 they number 45,549 overall and 6,412 for grade E [gsql-20261212T101543Z-2fd7be].

## Policy check

- **Limit:** "Grade E loans must not exceed 5% of the amount issued." (portfolio_limits.md §4.1) [gpolicy-20261212T101540Z-acbdcb]
- **Measurement:** "Each limit is a share of the total loan amount issued in one calendar year." (portfolio_limits.md §1.1) [gpolicy-20261212T101540Z-acbdcb]
- **Result:** The 2017 grade E share of 5.17% [gsql-20261212T101543Z-910029] exceeds the current limit of 5% [gpolicy-20261212T101540Z-acbdcb].
- **Early warning:** "A portfolio measure that reaches 90% of its limit is reported as an early warning." (§5.1) [gpolicy-20261212T101540Z-acbdcb]. The grade E level this implies is my calculation and is not stated in the policy.
- **Reporting rule:** "A breach must be reported to the credit risk committee within 5 business days." (§5.2) [gpolicy-20261212T101540Z-acbdcb]
- **Charge-off thresholds and monitoring:** The policy documents set no such limit. They also give no grade E monitoring requirement beyond the early-warning and reporting rules above.
- **Other sections:** The state limit of 15% (§2.1) and the purpose limits of 60% and 2% (§3.1 and §3.2) do not apply to grade E [gpolicy-20261212T101540Z-acbdcb].
- **Sub-prime grades:** The policy sets no separate limit for sub-prime grades as a group.
- No conflicts were found between sections, and no section was withheld.

## Limits and caveats

- The data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated, because defaults finish early. For 2018 it is likely deflated. Recent loans should not be read as simply safer. This applies to default rates and not to the issued amounts, which cover all 2017 loans.
- All charge-off rates use the loan_status definition. No 24-month label was used.
- The charge-off results are for monitoring. The policy sets no charge-off limit against which to test them.
- The early-warning level for grade E is a derived figure.
- Charts produced: `e_share_q.png` (grade E share by quarter against the limit and the early-warning line) and `co_vintage.png` (charge-off rate by vintage, grade E against all grades).

## Open questions for a person

- Should the committee set a charge-off monitoring threshold for grade E, given that the policy has none and grade E runs at roughly twice the all-grade rate?
- How should the committee review the grade E concentration limit, given the early-year overage and the Q4 share below the limit?
- How and when should the committee revisit the 2017 vintage's charge-off results, given how many of its loans are unresolved?
- Individual applications are not decided by this system. Any case-level grade E decision goes to a credit officer for human review.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

## Could not verify
- line 9: 0.001 - not recomputable
- line 39: 0.001 - not recomputable
- line 43: 49.4% - mismatch (nearest 48.0124)
- line 46: 20.8% - mismatch (nearest 20.19)
- line 46: 70.2% - mismatch (nearest 67.4724)
- line 47: 70.7% - mismatch (nearest 67.4724)