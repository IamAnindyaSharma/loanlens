**DRAFT - not approved.** Written by LoanLens agents from the evidence below. It is not final until a person approves it.

# Grade E lending in 2017: share of amount issued and charge-off performance

## Summary
- Grade E was 5.17% of the 2017 amount issued [gpython-20261212T101523Z-5f446f]. That is above the 5% limit [gpolicy-20261212T101521Z-8ab814].
- Grade E amounts to 103% of the limit [gpython-20261212T101523Z-5f446f]. The total issued in 2017 was 6,584,957,075 [gpython-20261212T101523Z-5f446f], and grade E was 340,651,725 [gsql-20261212T101521Z-4297cd].
- The charge-off rate on finished grade E loans is 41.1% [gsql-20261212T101521Z-4297cd]. The all-grade rate on finished 2017 loans is 23.1% [gpython-20261212T101523Z-5f446f]. Grade E is the third-highest grade, behind F at 47.4% and G at 50.8% [gsql-20261212T101521Z-4297cd].

## Findings
Outcome definition: charge-off rate = share of finished loans with loan_status Charged Off or Default (default_flag). Loans still running are excluded.

| Grade | Amount issued 2017 | Finished loans | Charge-off rate |
|---|---|---|---|
| D | 891,886,825 | 24,521 | 34.7% |
| E | 340,651,725 | 10,214 | 41.1% |
| F | 118,608,375 | 3,649 | 47.4% |

All figures in the table are from [gsql-20261212T101521Z-4297cd].

- Grade E had 20,167 loans issued in 2017 [gsql-20261212T101521Z-4297cd]. Of these, 9,953 were still running [gsql-20261212T101521Z-4297cd], which is 49.4% [gpython-20261212T101523Z-5f446f]. The charge-off rate therefore rests on about half the cohort.
- The rate rises with each grade, from A at 6.9% to G at 50.8% [gsql-20261212T101521Z-4297cd].

## Policy check
- "Grade E loans must not exceed **5%** of the amount issued." (portfolio_limits.md §4.1) [gpolicy-20261212T101521Z-8ab814]
- Limits are measured as a share of the total amount issued in one calendar year (portfolio_limits.md §1.1) [gpolicy-20261212T101521Z-8ab814]. The 2017 share of 5.17% [gpython-20261212T101523Z-5f446f] exceeds the limit.
- "A portfolio measure that reaches **90%** of its limit is reported as an early warning." (portfolio_limits.md §5.1) The measure is at 103% of the limit [gpython-20261212T101523Z-5f446f], so it is above that early-warning level.
- "A breach must be reported to the credit risk committee within **5 business days**." (portfolio_limits.md §5.2) [gpolicy-20261212T101521Z-fdbb03]
- "Grade E is eligible only after manual review by a credit officer." (credit_policy.md §4.2) [gpolicy-20261212T101521Z-8ab814]. Grades F and G are "not offered" (§4.3), yet 2017 shows F loans at 118,608,375 and G loans at 72,308,850 issued [gsql-20261212T101521Z-4297cd]. This is outside the scope of the question but worth a person's attention.

## Limits and caveats
- Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer. The 2017 cohort is recent, so its charge-off rates are based on partly unfinished loans.
- No groups were dropped from the query [gsql-20261212T101521Z-4297cd].
- This memo uses the loan_status / default_flag outcome. It does not use the 24-month label.

## Open questions for a person
- Should the 2017 grade E share (5.17%) be handled as a breach under the reporting process in §5? The system appends the policy effective date, which decides whether this loan year is measured against the current limit.
- Were the grade E loans manually reviewed by a credit officer, as required by credit_policy.md §4.2?
- Why were grades F and G issued in 2017 when the credit policy says they are not offered?

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.