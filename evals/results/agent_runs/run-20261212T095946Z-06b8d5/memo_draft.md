**DRAFT - not approved.** Written by LoanLens agents from the evidence below. It is not final until a person approves it.

# Small business lending in 2016: share of issuance against the policy limit, and charge-off performance

## Summary

- Small business was 1.170% of 2016 issued amount [gpython-20261212T100013Z-4e0ad8], against a policy limit of 2% [gpolicy-20261212T095954Z-950b4f]. That leaves 0.83 percentage points of headroom [gpython-20261212T100013Z-4e0ad8].
- The share is also below the early-warning level that follows from the policy's early-warning rule. That level is our calculation, not a quoted figure [gpython-20261212T100013Z-4e0ad8].
- Small business had the highest charge-off rate of any purpose on every measure in the findings [gsql-20261212T100001Z-57d8b5].
- On the resolved base, the small business charge-off rate by count was 33.37% against 23.17% for all other purposes, a gap of 10.20 percentage points [gpython-20261212T100013Z-4e0ad8]. The gap is statistically significant.
- The policy documents set no charge-off trigger or tolerance for small business [gpolicy-20261212T095954Z-3b5504].

## Findings

**Issuance, 2016 (all loans regardless of status).**
- Small business funded amount was 74,898,200 across 4,790 loans [gsql-20261212T095954Z-5e8263].
- All other purposes funded 6,325,643,500 across 429,617 loans [gsql-20261212T095954Z-5e8263].
- Combined issuance was 6,400,541,700 [gpython-20261212T100013Z-4e0ad8] across 434,407 loans [gsql-20261212T095954Z-5e8263].
- The small business share was about 1.17% by amount and about 1.10% by count [gsql-20261212T095954Z-5e8263].
- No small groups were dropped from this query [gsql-20261212T095954Z-5e8263].

**Charge-off performance, 2016 loans.** The outcome definition is `loan_status` = 'Charged Off'. Loans with status 'Default' are not counted. The resolved base is Fully Paid plus Charged Off. The "all loans" base includes loans still running.

Evidence for the table: [gsql-20261212T100001Z-d65010], with gaps and tests from [gpython-20261212T100013Z-4e0ad8].

| Measure | Small business | All other |
|---|---|---|
| Resolved loans | 3,215 | 289,880 |
| Charged-off loans | 1,073 | 67,169 |
| Count rate, resolved base | 33.37% | 23.17% |
| Count rate, all loans | 22.40% | 15.63% |
| Amount rate, resolved base | 36.05% | 24.66% |
| Amount rate, all loans | 24.23% | 16.33% |

- Small business charged-off amount was $18,151,675 against $1,033,077,475 for all other purposes [gsql-20261212T100001Z-d65010].
- Count-rate gap, resolved base: 10.20 percentage points, z = 13.6, p about 3e-42 [gpython-20261212T100013Z-4e0ad8].
- Count-rate gap, all loans: 6.77 percentage points, z = 12.8, p about 2e-37 [gpython-20261212T100013Z-4e0ad8].
- The test is a two-proportion z-test on counts.
- Among the other purposes, the next highest resolved-base count rates were renewable_energy at 27.75% and house at 26.51% [gsql-20261212T100001Z-57d8b5]. The lowest was car at 17.29% [gsql-20261212T100001Z-57d8b5].

## Policy check

- **Limit:** "Loans for small business purposes must not exceed **2%** of the amount issued." (portfolio_limits.md §3.2) [gpolicy-20261212T095954Z-950b4f] [gpolicy-20261212T095954Z-3b5504]
- **Basis:** "Each limit is a share of the total loan amount issued in one calendar year." (portfolio_limits.md §1.1) [gpolicy-20261212T095954Z-3b5504] The limit is measured on annual issuance by dollar amount. It is not a loan count and not the outstanding portfolio. This matches the basis of the 2016 issuance figure.
- **Result:** at 1.170% [gpython-20261212T100013Z-4e0ad8], 2016 small business issuance does not exceed the current limit. It uses 58.5% of the limit [gpython-20261212T100013Z-4e0ad8].
- **Early warning:** "A portfolio measure that reaches **90%** of its limit is reported as an early warning." (portfolio_limits.md §5.1) [gpolicy-20261212T095954Z-3b5504] The resulting trigger level for the small business limit is our calculation, not a quoted figure. The share is below it.
- **Reporting an excess:** the policy requires an excess over a limit to be reported to the credit risk committee within 5 business days (portfolio_limits.md §5.2) [gpolicy-20261212T095954Z-3b5504]. The 2016 share does not exceed the current limit.
- **General cap:** a single-purpose cap of 60% of amount issued also exists (portfolio_limits.md §3.1) [gpolicy-20261212T095954Z-950b4f]. It may apply in addition to the small business cap.
- **Charge-off triggers or tolerances for small business:** the policy documents set no such limit.
- **Not found in the retrieved sections:** a small-business-specific monitoring frequency, and small-business-specific loan amount rules.

## Limits and caveats

- **Maturity.** The data ends in 2018Q4 and loans still running are excluded from the resolved base. Finished loans from recent years are not a fair sample, so recent loans should not be read as simply safer. The two bases give different rates, and the findings do not establish which is closer to the final outcome.
- **Amount definition.** The issuance query uses funded loan amount, while the charge-off query uses `loan_amnt`. The policy may define "amount issued" differently.
- **Reconciliation.** Loan counts reconcile across the two queries [gpython-20261212T100013Z-4e0ad8]. Amounts could not be reconciled, because the charge-off query reports no total issued amount.
- **Hand-entered figures.** Several totals and counts in the calculations were typed in rather than read from the data. They are the same figures as in the SQL results [gsql-20261212T095954Z-5e8263] [gsql-20261212T100001Z-d65010].
- **Dropped group.** One purpose group with fewer than 10 loans was dropped from the by-purpose table, so those rows may not add up to the total [gsql-20261212T100001Z-57d8b5]. The two-group table has no dropped groups [gsql-20261212T100001Z-d65010].
- **Statistical test.** The test treats loans as independent. It ignores shared economic conditions and clustering, and it says nothing about causes.
- **Charge-off definition.** The definition excludes 'Default' status.

## Open questions for a person

- Does the policy's "amount issued" mean funded amount or `loan_amnt`? Confirming this would settle the 1.170% share.
- Should the committee set a charge-off tolerance for small business, given that the policy sets none and small business has the highest charge-off rate of any purpose?
- Does the 60% single-purpose cap apply alongside the small business cap?
- Is a small-business-specific monitoring frequency defined elsewhere in the policy set?

This memo covers portfolio-level figures only. Decisions on individual applications go to a credit officer for human review.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

## Could not verify
- 12 figures typed into the code instead of read from data: 74898200, 6325643500, 4790, 429617, 3215, 1073, 289880, 67169, 4790, 1073, 429617, 67169
- model review: line 47: the policy requires an excess over a limit to be reported to the credit risk committee within 5 business days (portfolio_limits.md §5.2) - §5.2 says a 'breach' must be reported within 5 business days. This is close to the draft's wording but not identical. It is minor and arguably supported.
- model review: line 11: The policy documents set no charge-off trigger or tolerance for small business - The returned sections contain no charge-off trigger, so the absence is consistent. The citation is to the portfolio_limits §1 and §5 text, which does not itself state that no such limit exists. This is weak support, but nothing contradicts it.