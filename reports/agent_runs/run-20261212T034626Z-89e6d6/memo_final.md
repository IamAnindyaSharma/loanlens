**Approved** by a person at 2026-12-12T04:17:17+00:00 (SHA-256 of the approved draft: ecf4b64fd8d45dd5d14eb7b75c3f7e9f4b3cfb266c959f46ff5ad8bdb3c0e760).

# Risk Review: 2016 Originations

## Summary

- **Default rate vs. other years.** 2016 has the highest observed charge-off rate of the 2012–2018 vintages, at 23.29% [gsql-20261212T041046Z-bede70]. It is significantly above 2015 (20.19%) [gsql-20261212T041046Z-bede70] but statistically indistinguishable from 2017 (23.13%) [gsql-20261212T041046Z-bede70], per the significance tests [gpython-20261212T041109Z-7339c9].
  - All default rates here use `default_flag` on finished loans only.
  - The findings note that the 2016 rate is probably inflated by maturity effects.
- **Grade drives risk within 2016.** Charge-off rates run from 7.23% for grade A to 57.54% for grade G [gsql-20261212T041047Z-277c03].
- **Grade E exceeds the current limit.** Grade E is 7.25% of 2016 funded dollars [gpython-20261212T041124Z-623b41]. The current limit is 5% [gpolicy-20261212T041046Z-f3bcc7].
- **Debt consolidation is just above its limit.** It is 61.0% of funded dollars [gpython-20261212T041124Z-623b41]. The current single-purpose limit is 60% [gpolicy-20261212T041046Z-41f968].
- **Grades F and G were originated.** Current policy says these grades are not offered. 2016 includes 9,334 F loans and 2,551 G loans [gsql-20261212T041047Z-277c03].

## Findings

**Outcome definition.** Every default rate in this memo is the share of finished loans (Fully Paid, Charged Off or Default) that are Charged Off or Default. This is `avg(default_flag)`. Loans still running are excluded. None of the rates use the 24-month default label.

**Size of the 2016 book.**
- 434,407 loans were issued, of which 293,105 (about 67%) are finished [gsql-20261212T041046Z-bede70].
- Average interest rate was 13.04%, average DTI 18.86 and average FICO 697.4 [gsql-20261212T041046Z-bede70].

**Vintage comparison.**

Source: [gsql-20261212T041046Z-bede70]

| Year | Loans | Finished | 60-month share | Charge-off rate |
|---|---|---|---|---|
| 2015 | 421,095 | 375,546 | 32.75% | 20.19% |
| 2016 | 434,407 | 293,105 | 25.53% | 23.29% |
| 2017 | 443,579 | 169,321 | 27.77% | 23.13% |

- **2016 vs 2015:** the gap is +3.1 points (z=30.6, confidence interval +2.9 to +3.3 points) [gpython-20261212T041109Z-7339c9].
- **2016 vs 2017:** the gap is +0.16 points (z=1.24, p=0.21, confidence interval −0.09 to +0.41 points) [gpython-20261212T041109Z-7339c9].
- The test captures sampling error only, not maturity bias. The findings note that the 2015 gap is probably partly a maturity effect.
- Average rate, DTI and FICO for 2016 are close to the 2014–2015 and 2017 vintages. The 60-month share for 2016 is lower than in 2014, 2015, 2017 and 2018. So these averages do not explain the higher 2016 rate [gsql-20261212T041046Z-bede70].

**Drivers within 2016.** These breakdowns exist for 2016 only. They show what drives the 2016 rate, not what explains the gap to 2015.

*Grade.* Grades D–G are 23.3% of finished loans [gpython-20261212T041109Z-7339c9]. Their charge-off rates are the highest in the book.

Source: [gsql-20261212T041047Z-277c03]

| Grade | Loans | Total funded | Avg FICO | Charge-off rate |
|---|---|---|---|---|
| A | 70,847 | $1,013,576,825 | 727.3 | 7.23% |
| D | 59,178 | $949,776,950 | 686.5 | 35.86% |
| E | 25,807 | $463,902,725 | 685.0 | 44.32% |
| F | 9,334 | $179,261,450 | 683.6 | 53.34% |
| G | 2,551 | $49,740,800 | 682.0 | 57.54% |

*Term.*
- 60-month loans default at 36.43%, against 19.85% for 36-month loans [gsql-20261212T041048Z-fe2484].
- 60-month loans are 20.7% of finished loans but 32.4% of defaults [gpython-20261212T041109Z-7339c9].
- Only 60,744 of 110,912 of the 2016 60-month loans are finished [gsql-20261212T041048Z-fe2484]. The findings flag this rate as probably inflated by maturity.

*Purpose.* The effect of purpose is modest.
- **Debt consolidation:** 57.8% of finished loans and 61.0% of defaults, with a 24.61% rate. It adds about +0.76 points to the 2016 average [gpython-20261212T041109Z-7339c9].
- **Small business:** the highest-risk purpose at 33.37%, but only 1.1% of finished loans [gsql-20261212T041048Z-07546e].
- **Lowest-risk purposes:** car (17.32%), home improvement (19.97%) and credit card (20.47%) [gsql-20261212T041048Z-07546e].

*Quarter.*
- Q1 defaults at 20.36% [gsql-20261212T041048Z-0cfdb2]. Each of Q2 to Q4 is higher: Q2 is 25.35% and Q4 is 23.90% [gsql-20261212T041048Z-0cfdb2].
- Q1 has 111,934 finished loans, far more than any other quarter [gsql-20261212T041048Z-0cfdb2].
- The findings judge this pattern consistent with maturity censoring rather than a real seasonal effect.

## Policy check

The appended note gives the date the policy documents took effect. Where 2016 loans were issued before that date, the items below describe exposures that exceed the *current* limit. They are not policy breaches.

**Grades and concentration**
- **Grade E concentration:** "Grade E loans must not exceed 5% of the amount issued" (portfolio_limits.md §4.1) [gpolicy-20261212T041046Z-f3bcc7].
  - 2016 grade E is 7.25% of funded dollars, above the limit [gpython-20261212T041124Z-623b41].
  - Its charge-off rate is 44.32% [gsql-20261212T041047Z-277c03].
  - Current policy also makes grade E eligible only after manual review by a credit officer (credit_policy.md §4.2) [gpolicy-20261212T041048Z-ea83d0].
- **Grades F and G:** these are not offered under current policy (credit_policy.md §4.3) [gpolicy-20261212T041048Z-ea83d0].
  - 2016 includes 11,885 such loans, which are 2.8% (F) and 0.78% (G) of funded dollars [gpython-20261212T041124Z-623b41].
  - portfolio_limits.md sets no concentration limit for these grades, so this flag rests on the eligibility rule alone.
- **Single-purpose limit:** loans for one purpose must not exceed 60% of the amount issued (portfolio_limits.md §3.1) [gpolicy-20261212T041046Z-41f968].
  - Debt consolidation is 61.0% of funded dollars, marginally above the limit [gpython-20261212T041124Z-623b41].
  - That is above the 90% early-warning level (§5.1) [gpolicy-20261212T041046Z-f3bcc7].
- **Small business:** the limit is 2% (portfolio_limits.md §3.2) [gpolicy-20261212T041046Z-41f968]. At 1.17% of funded dollars, small business is within the limit and below early warning [gpython-20261212T041124Z-623b41].
- **Other grades and states:** for concentration in grades A–D or by state, the policy documents set no such limit.

**Borrower limits**
- **FICO:** "An applicant must have a FICO score of at least 660" (credit_policy.md §2.1) [gpolicy-20261212T041048Z-ea83d0].
  - No grade's average is below 660. The lowest is G at 682.0 [gsql-20261212T041047Z-277c03].
  - Loan-level counts below 660 are not available.
- **DTI:** the maximum is 40% (credit_policy.md §3.1), and verified income is required above 35% (§3.2) [gpolicy-20261212T041046Z-41f968].
  - Grade averages range from 15.87 to 24.52 [gsql-20261212T041047Z-277c03], all within these limits.
  - Individual loans above 40% cannot be seen from averages.
- **DTI policy conflict:** two documents disagree.
  - credit_policy.md §3.1 sets a 40% maximum [gpolicy-20261212T041046Z-41f968].
  - pricing_policy.md §3.1 says DTI "above 40% and up to 45% is eligible for a loan, with a surcharge of 1.50 percentage points" [gpolicy-20261212T041046Z-41f968].
  - A person must decide which governs.
- **Loan amount:** the range is $1,000 to $40,000, with a second reviewer above $35,000 (credit_policy.md §5.1–5.3) [gpolicy-20261212T041048Z-ea83d0]. No amount-level check was run.
- **Term:** the policy documents set no such limit.

**Loss and default rates**
- **Target or tolerated loss/default rate:** the policy documents set no such limit. No loss-limit breach can be flagged.
- **Year-over-year changes:** a change of more than 10% in a portfolio measure must be explained (reporting_standards.md §6.1) [gpolicy-20261212T041046Z-f3bcc7].
  - The 2016 rate is a relative increase of about 15% over 2015 [gpython-20261212T041109Z-7339c9], so an explanation is required.
  - The drivers above describe 2016 only and do not yet explain the change.
- **Model revalidation:** the trigger uses a 24-month default label (model_governance.md §2.1–2.3) [gpolicy-20261212T041048Z-08d7b3]. The rates in this memo use a different definition and cannot be applied to that test directly.

## Limits and caveats

- **Maturity bias.** As reporting_standards.md §3.1 requires [gpolicy-20261212T041048Z-08d7b3]: many 2016–2018 loans had not finished when the data ends (2018Q4).
  - Only finished loans are in the default rates.
  - The findings state the observed 2016 rate is probably inflated, the 2018 rate is likely deflated, and recent vintages should not be read as simply safer.
  - No worst-case bounds were computed.
- **Dropped group.** The purpose breakdown left out one group with fewer than 10 loans, so its rows may not add up to the total [gsql-20261212T041048Z-07546e]. No groups were dropped from the grade, term, quarter or vintage results.
- **Averages only.** FICO and DTI checks use averages and cannot identify individual loans outside the limits.
- **Possible data anomaly.** The 2017 finished count (169,321) is identical to the 2016 debt-consolidation finished count (169,321) [gsql-20261212T041046Z-bede70, gsql-20261212T041048Z-07546e]. This should be verified at source before relying on the 2017 comparison.
- **No cross-vintage drivers.** Breakdowns by grade, purpose and term were not produced for 2015 or 2017, so the drivers of the 2015–2016 gap were not tested.
- **Charts.** `vintage.png` and `grade2016.png` are in reports/tool_runs/python-20261212T041109Z-58243e.

## Open questions for a person

1. Which DTI rule governs: the 40% maximum in credit_policy.md §3.1, or the 40–45% surcharge band in pricing_policy.md §3.1?
2. Is the 2017 finished-loan count correct, given that it matches the 2016 debt-consolidation figure exactly?
3. Should grade, purpose and term breakdowns be run for 2015 and 2017 to produce the year-over-year explanation that reporting_standards.md §6.1 requires?
4. Should loan-level checks be run for FICO below 660, DTI above 40% and amounts above $40,000, since averages cannot show these?
5. How should current grade E, F and G and debt-consolidation exposure be managed against the current limits? Any decision on an individual application remains with a credit officer for human review.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.