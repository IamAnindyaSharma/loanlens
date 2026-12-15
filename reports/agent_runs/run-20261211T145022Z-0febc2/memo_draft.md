**DRAFT - not approved.** Written by LoanLens agents from the evidence below. It is not final until a person approves it.

# Risk Review: 2016 Originations

## Summary

- **Volume and loss rate.** 2016 issued 434,407 loans totalling about $6.40B [gsql-20261211T145037Z-b081dc]. Of the 293,105 finished loans [gsql-20261211T145037Z-b081dc], about 23.3% charged off or defaulted [gsql-20261211T145037Z-f62e89]. This rate uses loan_status (Charged Off or Default ÷ finished loans) and is not a 24-month label.
- **Risk drivers.** The charge-off rate rises steadily from grade A (7.2%) to grade G (57.5%) [gsql-20261211T145037Z-5dde7a]. 60-month loans charged off at 36.4%, against 19.8% for 36-month loans [gsql-20261211T145037Z-b081dc].
- **Concentrations above current limits.** Three 2016 concentrations exceed the limits in the current policy documents:
  - Debt consolidation: 60.99% of the funded amount against a 60% cap [gpython-20261211T145123Z-8125ec].
  - Grade E: 7.25% against a 5% cap [gpython-20261211T145123Z-8125ec].
  - Grades F and G: 3.58% combined, although current policy says these grades are not offered [gpython-20261211T145123Z-8125ec].
- **Comparison with other years.** 2016's observed rate is significantly higher than 2014, 2015 and 2018. It is not significantly different from 2017 (z=1.6, p=0.12) [gpython-20261211T145123Z-8125ec]. Observed rates for these vintages are not final, because many loans had not finished.
- **Conflicting DTI rules.** The credit policy and the pricing policy set different DTI limits. A person must decide which one governs.

## Findings

**Status mix.** The 2016 loans break down as follows [gsql-20261211T145037Z-f62e89]:
- Fully Paid: 224,853
- Charged Off: 68,242
- Default: 10
- Current: 134,061
- Late (31–120 days): 4,546
- In Grace Period: 1,793
- Late (16–30 days): 902

Current, Late and In Grace Period loans are excluded from all charge-off rates below.

**By grade.** All grade rates use loan_status / default_flag on finished loans.

[gsql-20261211T145037Z-5dde7a]

| Grade | Funded | Avg rate | Finished | Charge-off rate |
|---|---|---|---|---|
| A | $1.014B | 6.89% | 48,955 | 7.2% |
| B | $1.803B | 10.24% | 89,003 | 16.1% |
| C | $1.942B | 13.80% | 86,786 | 26.1% |
| D | $0.950B | 18.27% | 40,768 | 35.9% |
| E | $0.464B | 22.43% | 18,539 | 44.3% |
| F | $0.179B | 25.83% | 7,057 | 53.3% |
| G | $0.050B | 28.84% | 1,997 | 57.5% |

Statistical tests compared each grade with all other 2016 finished loans [gpython-20261211T145123Z-8125ec]:
- Grades C to G are significantly above the rest. Grade D has z=64.9 and grade E has z=69.9.
- Grades A and B are significantly below the rest, with z=−92.3 and z=−60.9.

**By term.** All 2016 loans by term [gsql-20261211T145037Z-b081dc]:
- 60-month loans: 110,912 loans, $2.270B funded, average rate 16.25%, charge-off rate 36.4%.
- 36-month loans: 323,495 loans, $4.130B funded, charge-off rate 19.8%.

The 60-month gap is 16.5 points above the rest, with z=85.8 [gpython-20261211T145123Z-8125ec].

**By purpose.**
- Debt consolidation is the largest purpose: 248,899 loans, $3.904B funded, charge-off rate 24.6% [gsql-20261211T145037Z-ca21ab]. That is 3.1 points above the rest, z=19.5 [gpython-20261211T145123Z-8125ec].
- Small business has the highest rate by purpose, 33.4% [gsql-20261211T145037Z-ca21ab]. That is 10.2 points above the rest, z=13.6 [gpython-20261211T145123Z-8125ec].

**Borrower attributes.** These rates cover finished loans only and use default_flag.
- **DTI:** the 30+ band holds 11.2% of finished loans and charged off at 32.6% [gsql-20261211T145106Z-e35720].
- **FICO:** the under-680 band holds 35.6% of finished loans and charged off at 29.3% [gsql-20261211T145107Z-e04745]. The 760+ band charged off at 9.2% [gsql-20261211T145107Z-e04745].
- **Income:** the under-$40k band charged off at 28.6% [gsql-20261211T145106Z-e35720].
- **Employment length:** loans with missing employment length charged off at 31.6% [gsql-20261211T145056Z-350879].
- **Home ownership:** renters charged off at 27.7%, against 19.7% for mortgage holders [gsql-20261211T145056Z-350879].

Each of these elevated bands is significantly above the rest of 2016 [gpython-20261211T145123Z-8125ec]:

| Band | z-score |
|---|---|
| DTI 30+ | 42.4 |
| FICO under 680 | 57.1 |
| Income under $40k | 27.8 |
| Missing employment length | 27.9 |
| Renters | 45.2 |

**Vintage comparison.** Charge-off rates are Charged Off or Default ÷ finished loans.

[gsql-20261211T145036Z-d8dae8]

| Year | Loans | Finished loans | E–G share | Avg FICO | Charge-off rate |
|---|---|---|---|---|---|
| 2015 | 421,095 | 375,546 | 11.1% | 695.6 | 20.2% |
| 2016 | 434,407 | 293,105 | 8.7% | 697.4 | 23.3% |
| 2017 | 443,579 | 169,321 | 6.7% | 702.3 | 23.1% |
| 2018 | 495,242 | 56,318 | 4.6% | 708.4 | 15.8% |

By these measures, 2016's credit mix does not look riskier than 2015's.

2016 is significantly higher than 2015 (z=30.6), 2014 (z=42.7) and 2018 (z=39.3) [gpython-20261211T145123Z-8125ec].

## Policy check

The findings do not include the effective dates of the policy documents. All 2016 loans were issued before this review, so the figures below are described as exceeding the *current* limits. They are not stated as policy breaches.

**Concentration** (portfolio_limits.md)
- **Single purpose.** The cap is 60% of the amount issued (§3.1) [gpolicy-20261211T145035Z-f4653e]. Debt consolidation was 60.99% [gpython-20261211T145123Z-8125ec], which exceeds the current limit.
- **Grade E.** The cap is 5% (§4.1) [gpolicy-20261211T145035Z-5d13cf]. Grade E was 7.25% [gpython-20261211T145123Z-8125ec], which exceeds the current limit.
- **Small business.** The cap is 2% (§3.2) [gpolicy-20261211T145035Z-f4653e]. Small business was 1.17% [gpython-20261211T145123Z-8125ec]. That is about 59% of the limit [gpython-20261211T145123Z-8125ec], below the 90% early-warning level (§5.1) [gpolicy-20261211T145035Z-5d13cf].
- **Single state.** The cap is 15% (§2.1) [gpolicy-20261211T145035Z-c133ee]. It could not be checked because no state breakdown was provided.
- **Grades A–D.** The retrieved sections set no concentration limits for these grades.

**Grade eligibility** (credit_policy.md §4) [gpolicy-20261211T145035Z-c133ee]
- Grades A–D are eligible for standard processing.
- Grade E is eligible only after manual review by a credit officer.
- Grades F and G are not offered. In 2016, grades F and G made up 3.58% of the funded amount combined [gpython-20261211T145123Z-8125ec]. This exceeds current eligibility rules.

**DTI: conflicting rules**
- credit_policy.md §3.1 caps DTI at 40% [gpolicy-20261211T145035Z-f4653e].
- pricing_policy.md §3.1 allows DTI "above 40% and up to 45%" with a 1.50-point surcharge [gpolicy-20261211T145035Z-f4653e].
- DTI above 35% requires verified income (credit_policy.md §3.2) [gpolicy-20261211T145035Z-f4653e].
- The DTI bands used here cannot show how many loans exceed 35%, 40% or 45%.

**FICO**
- The minimum is 660 (credit_policy.md §2.1), and scores of 660–679 require verified income (§2.2) [gpolicy-20261211T145035Z-f4653e].
- The under-680 band cannot be split at 660, so compliance needs a loan-level check.

**Loan amount**
- The minimum is $1,000 and the maximum is $40,000. Loans above $35,000 need a second reviewer (credit_policy.md §5.1–5.3) [gpolicy-20261211T145035Z-f4653e].
- No checks against these limits were run.

**Term**
- The policy documents set no such limit.

**Pricing bands** (pricing_policy.md §2) [gpolicy-20261211T145035Z-5d13cf]
- The current band for grade E is 24.50%–26.50%.
- The 2016 average grade E rate was 22.43% [gsql-20261211T145037Z-5dde7a], below that band.
- This compares an average with a band, so it is not a loan-level test.

**Off-cycle review** (pricing_policy.md §5.2) [gpolicy-20261211T145035Z-5d13cf]
- The trigger is a rise of more than 2 points in a grade's default rate from one year to the next.
- It could not be checked because no default rates by grade and year were produced.

## Limits and caveats

- **Maturity.** The data ends in 2018Q4, and loans still running are excluded. Finished loans from recent vintages are therefore not a fair sample.
  - Only 293,105 of 2016's 434,407 loans had finished [gsql-20261211T145036Z-d8dae8].
  - 2018's rate rests on 56,318 finished loans out of 495,242 [gsql-20261211T145036Z-d8dae8].
  - Vintage gaps partly reflect how long loans have been running. Recent loans should not be read as simply safer.
  - No worst-case bounds were computed, so none are reported here.
- **Statistical tests.** The tests assume loans are independent, so the p-values are overly precise. Effect sizes matter more than significance here.
- **Groups left out.**
  - One purpose group with fewer than 10 loans was dropped, so the purpose rows may not add up to the total.
  - 38 loans with null DTI are in no DTI band.
  - No small groups were dropped from the other borrower-attribute or vintage breakdowns.
- **Totals.** The 2016 totals are sums of the term rows. The overall 23.3% is a division of the status counts.

## Open questions for a person

1. What are the effective dates of credit_policy.md, pricing_policy.md and portfolio_limits.md? The answer decides whether the 2016 concentrations and the grade F/G volume are assessed against these rules.
2. Which DTI cap governs for DTI between 40% and 45%: the credit policy's 40% or the pricing policy's 45%?
3. Can loan-level data be pulled to check four rules? These are DTI above 35%, 40% and 45%; FICO below 660; FICO 660–679 with verified income; and loan amounts above $35,000 and $40,000.
4. Was manual credit-officer review recorded for 2016 grade E loans?
5. Can a state breakdown and default rates by grade and year be produced, so the state cap and off-cycle review trigger can be tested?
6. Do loan-level grade E rates fall inside or outside the current pricing band?

Decisions on any individual application are not made by this review. They are referred to a credit officer for human review.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.