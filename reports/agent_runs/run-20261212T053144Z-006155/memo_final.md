**Approved** by a person at 2026-12-12T05:42:49+00:00 (SHA-256 of the approved draft: 8792ec4f4309b5b4565ec4737a922a9d52b7770675e9da74db65f4d39cfad5ab).

# Risk Review: 2016 Originations

*Prepared for the credit committee*

## Summary

- **Portfolio size.** In 2016 the lender issued 434,407 loans totalling $6,400,541,700 [gsql-20261212T053208Z-2319a0]. The observed charge-off rate is 23.29% on 293,105 finished loans [gsql-20261212T053208Z-2319a0]. Another 30.86% of loans are still Current [gsql-20261212T053208Z-2319a0], so these rates are not final.
- **Grade drives risk.** The charge-off rate rises steadily from grade A (7.23%) to grade G (57.54%) [gsql-20261212T053208Z-7a92e2]. Grades B and C hold about 61% of loans [gpython-20261212T053322Z-ac39bb]. Grade C (26.07%) is above the overall rate [gsql-20261212T053208Z-7a92e2], which makes it the main exposure by volume.
- **Term.** 60-month loans charge off at 36.43%, against 19.85% for 36-month loans [gsql-20261212T053208Z-9acdcb]. Only 54.8% of 60-month loans have finished [gpython-20261212T053322Z-ac39bb].
- **Policy items above or near current limits:**
  - Grade E is 119% of the current 5% [gpolicy-20261212T053202Z-f91b2d] concentration limit on a loan-count basis [gpython-20261212T053253Z-09af08]. The dollar figure that the limit uses is not available.
  - California's estimated dollar share is 13.75% [gpython-20261212T053253Z-09af08], against the 15% [gpolicy-20261212T053202Z-f91b2d] state limit. The analysis places it above the 90% [gpolicy-20261212T053202Z-c0a8b8] early-warning level.
  - 11,885 loans are in grades F and G [gpython-20261212T053253Z-09af08], which current policy does not offer.
- **Rules not checked.** DTI, FICO, loan amount and purpose rules could not be checked against the data. A 2015 benchmark was not produced.

## Findings

**Outcome definition.** Every charge-off rate in this memo uses loan status (`loan_status`). The rate is Charged Off plus Default, divided by finished loans. Finished means Fully Paid, Charged Off or Default. None of the rates uses a 24-month outcome label.

**Portfolio** [gsql-20261212T053208Z-2319a0]
- Average funded amount: $14,733.97.
- Average interest rate: 13.04%.
- Status mix:
  - Fully Paid: 51.76%.
  - Charged Off: 15.71%.
  - Current: 30.86%.
  - Late: 1.25%.
  - Default: 0.0023%.
  - Other statuses: 0.41%.

**Grade.** Charge-off rates differ significantly across grades: chi-square 23,090, Cramér's V 0.28 [gpython-20261212T053322Z-ac39bb]. A trend test confirms the rise from A to G (Cochran-Armitage z = 151.8) [gpython-20261212T053322Z-ac39bb].

Grade A has 48,955 finished loans and a 7.23% charge-off rate [gsql-20261212T053208Z-7a92e2]. The other grades are below.

Source: [gsql-20261212T053208Z-7a92e2]

| Grade | Finished loans | Charge-off rate |
|---|---|---|
| B | 89,003 | 16.11% |
| C | 86,786 | 26.07% |
| D | 40,768 | 35.86% |
| E | 18,539 | 44.32% |
| F | 7,057 | 53.34% |
| G | 1,997 | 57.54% |

- Grades E, F and G have the highest rates but small volumes: 5.94%, 2.15% and 0.59% of loans [gpython-20261212T053322Z-ac39bb].
- Grades B and C hold 30.96% and 30.43% of loans [gpython-20261212T053322Z-ac39bb].
- Grade D has the highest rate among grades eligible for standard processing, at 35.86% [gsql-20261212T053208Z-7a92e2]. It holds 13.62% of loans [gpython-20261212T053253Z-09af08].

**Term** [gsql-20261212T053208Z-9acdcb, gpython-20261212T053322Z-ac39bb]
- The 60-month rate is 36.43% and the 36-month rate is 19.85%, a gap of 16.59 percentage points. The difference is significant (z = 86.1, p<0.001).
- 60-month loans are 25.53% of volume.
- 54.8% of 60-month loans have finished, against 71.8% of 36-month loans.

**Issue quarter** [gsql-20261212T053208Z-b10fd4, gpython-20261212T053322Z-ac39bb]
- Charge-off rates by quarter: Q1 20.36%, Q2 25.35%, Q3 25.96%, Q4 23.90%.
- The differences are significant (chi-square 941), but the effect is small (Cramér's V 0.057).
- The share of loans that have finished falls through the year: Q1 83.6%, Q2 64.3%, Q3 61.4%, Q4 55.4%.
- No clear trend across quarters can be read from these figures.

**Borrower profile.** These figures are context only, because the policy sets no rule on these attributes.
- **Income** [gsql-20261212T053235Z-14208c]: the charge-off rate falls steadily as income rises. It is 28.58% for the lowest income band and 17.05% for the highest [gsql-20261212T053235Z-14208c].
- **Home ownership** [gsql-20261212T053235Z-c59a11]: renters have the highest rate and borrowers with a mortgage have the lowest (19.69%) [gsql-20261212T053235Z-c59a11].
- **States** [gsql-20261212T053235Z-9db4db]: among the top 10 states, rates are close together, from GA at 21.81% to NY at 25.83%.

## Policy check

The new-loan rules apply to "new unsecured personal loans" (credit_policy.md §1) [gpolicy-20261212T053202Z-f91b2d].

**Concentration limits.** Each limit is a share of the total loan amount issued in one calendar year (portfolio_limits.md §1.1) [gpolicy-20261212T053202Z-c0a8b8].

- **State: 15% limit** (portfolio_limits.md §2.1) [gpolicy-20261212T053202Z-f91b2d]
  - California's estimated dollar share is 13.75% [gpython-20261212T053253Z-09af08].
  - The analysis places this above the 90% early-warning trigger in §5.1 [gpolicy-20261212T053202Z-c0a8b8], but within the limit.
  - The estimate is approximate because it was built from rounded average loan amounts. The state limit was entered into the calculation by hand rather than read from the policy data; it matches the limit quoted in portfolio_limits.md §2.1.
  - The next highest states are TX at 8.88%, NY at 8.1% and FL at 6.94% [gpython-20261212T053253Z-09af08].
- **Grade E: 5% limit** (portfolio_limits.md §4.1) [gpolicy-20261212T053202Z-f91b2d]
  - By loan count, grade E is 5.94% of loans, 119% of the limit [gpython-20261212T053253Z-09af08].
  - The limit is measured in dollars, and no dollar total for grade E was available. So grade E exceeds the current limit on a count basis, but this is not confirmed on the basis the limit actually uses.
  - The documents set no concentration limit for other grades.
- **Purpose: 60% for any single purpose, 2% for small business** (portfolio_limits.md §3.1–3.2) [gpolicy-20261212T053201Z-a049ff]
  - Not checked, because no purpose breakdown was produced.

**Origination rules**

- **Grades** (credit_policy.md §4) [gpolicy-20261212T053202Z-f91b2d]
  - A–D are eligible for standard processing (§4.1).
  - E needs manual review by a credit officer (§4.2).
  - F and G "are not offered" (§4.3).
  - 2016 includes 9,334 grade F and 2,551 grade G loans [gsql-20261212T053208Z-7a92e2]. Together that is 11,885 loans, or 2.74% of originations [gpython-20261212T053253Z-09af08]. These grades fall outside what the current policy offers.
- **DTI.** The maximum is "40%" (credit_policy.md §3.1), and a DTI above 35% needs verified income (§3.2) [gpolicy-20261212T053201Z-a049ff].
  - **Conflict:** pricing_policy.md §3.1 allows a DTI "above 40% and up to 45%" with a "1.50 percentage points" surcharge [gpolicy-20261212T053201Z-a049ff]. This contradicts the 40% maximum in credit_policy.md §3.1. A person must decide which rule governs.
- **FICO.** The minimum is "at least 660" (credit_policy.md §2.1), and scores from 660 to 679 need verified income (§2.2) [gpolicy-20261212T053201Z-a049ff].
- **Loan amount.** The minimum is $1,000 and the maximum is $40,000. A loan above $35,000 needs a second reviewer (credit_policy.md §5.1–5.3) [gpolicy-20261212T053201Z-a049ff].
- **Term.** The policy documents set no such limit.
- **Monitoring.** The current policy sets a reporting deadline of 5 business days to the credit risk committee for any measure over its limit (portfolio_limits.md §5.2) [gpolicy-20261212T053202Z-c0a8b8].

The DTI, FICO and loan-amount rules could not be checked, because no loan-level data on these fields was available.

## Limits and caveats

- **Maturity.** The data ends in 2018Q4, and charge-off rates count only finished loans. Finished loans are not a fair sample of recent years, and recent loans should not be read as simply safer.
  - 30.86% of 2016 loans are still Current [gsql-20261212T053208Z-2319a0].
  - The finished share varies by term and quarter, as shown above.
  - No worst-case bounds were computed. The final rates may therefore differ from the observed figures, and this memo does not estimate by how much.
- **Mix effects.** No grade-by-term or grade-by-quarter cross-tabulations were produced. The term and quarter effects therefore cannot be separated from differences in grade mix.
- **Missing analyses:**
  - DTI-band and FICO-band breakdowns and tests (a DTI chart was planned but not produced).
  - A purpose breakdown.
  - The 2015 benchmark.
- **Group coverage:**
  - No small groups were dropped in any query.
  - Home-ownership categories OTHER, NONE and ANY were combined into one group of 110 loans [gsql-20261212T053235Z-c59a11].
  - Only the top 10 states were queried. Every other state has fewer loans than NC's 12,279 [gsql-20261212T053235Z-9db4db].
- **Unverifiable rules.** The data cannot show whether the manual review required for grade E took place.
- **Charts.** `grade.png` and `quarter.png` are in the run output folder.
- **Individual decisions.** This review does not approve or decline any individual application. Those decisions go to a credit officer for human review.

## Open questions for a person

1. Which DTI rule governs: the 40% maximum in credit_policy.md §3.1, or the 45% limit with a surcharge in pricing_policy.md §3.1?
2. Can the dollar total for grade E be sourced, so its concentration can be measured against the 5% limit on the dollar basis the limit uses?
3. Can loan-level DTI, FICO, loan amount and purpose data be provided, so these rules can be checked against the current policy?
4. Should the 2015 benchmark and grade-by-term and grade-by-quarter cross-tabulations be produced before the committee draws conclusions on term and quarter trends?
5. Given California's position above the early-warning level, should the committee track its state share more closely?

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

## Could not verify
- 1 figures typed into the code instead of read from data: 0.15