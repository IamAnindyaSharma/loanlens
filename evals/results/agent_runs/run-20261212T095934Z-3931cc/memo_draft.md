**DRAFT - not approved.** Written by LoanLens agents from the evidence below. It is not final until a person approves it.

# Small business lending in 2016: committee note

## Summary
- Small business loans were 1.17% of the amount issued in 2016 [gpython-20261212T095939Z-9cb7cd]. The policy limit is 2%. The share is about 59% of that limit [gpython-20261212T095939Z-9cb7cd], which is below the 90% early-warning level.
- Their charge-off rate was 33.4% [gsql-20261212T095936Z-d6e25b]. For all other purposes it was 23.2% [gsql-20261212T095936Z-d6e25b]. The gap is about 10.2 percentage points [gpython-20261212T095939Z-9cb7cd].
- Small business is a small segment that performs worse than the rest of the book.

## Findings
Outcome definition: the charge-off rate is the average of default_flag, which is 1 for Charged Off or Default and 0 for Fully Paid. It covers finished loans only.

Evidence: [gsql-20261212T095936Z-d6e25b].

| 2016 loans | Loans issued | Amount issued | Finished loans | Charge-off rate |
|---|---|---|---|---|
| Small business | 4,790 | $74,906,200 | 3,215 | 33.4% |
| All other purposes | 429,617 | $6,325,663,500 | 289,890 | 23.2% |

- Small business is 1.10% of the number of loans issued [gpython-20261212T095939Z-9cb7cd].
- Finished loans are about 67% of small business loans issued [gpython-20261212T095939Z-9cb7cd].

## Policy check
- portfolio_limits.md §3.2: "Loans for small business purposes must not exceed **2%** of the amount issued." [gpolicy-20261212T095936Z-5f1bf0]
- portfolio_limits.md §1.1: "Each limit is a share of the total loan amount issued in one calendar year." [gpolicy-20261212T095936Z-5f1bf0]
- portfolio_limits.md §5.1: "A portfolio measure that reaches **90%** of its limit is reported as an early warning." [gpolicy-20261212T095936Z-cc3410]
- The 2016 share is 1.17% [gpython-20261212T095939Z-9cb7cd]. That is within the limit and below the early-warning level.
- The share is measured on the loan_amnt total for 2016 loans. That total covers small business plus all other purposes in the table above.

## Limits and caveats
- Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.
- The 2016 charge-off rates use finished loans only. About a third of small business loans were not finished and are excluded [gpython-20261212T095939Z-9cb7cd].
- No groups were dropped from the query [gsql-20261212T095936Z-d6e25b].
- The rates are not adjusted for grade, term or other mix differences.

## Open questions for a person
- Should the committee track small business performance separately, given the gap in charge-off rates?
- Does the committee want a by-grade view to see whether the gap comes from credit mix?

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.