**Approved** by a person at 2026-12-11T18:04:51+00:00 (SHA-256 of the approved draft: 3b08efe2819356368e8230c19568fa4643791b71089fb754e178ffa9fcd8a38a).

# Risk Review: 2016 Loan Originations

## Summary

- **2016 charge-offs are up from earlier years.** Among finished loans, 23.29% charged off in 2016, against 20.19% in 2015 and 18.45% in 2014 [gsql-20261211T180233Z-65f8b4]. Both gaps are statistically significant [gpython-20261211T180302Z-051a6c]. The 2016 rate is not significantly different from 2017 (+0.16 pp, p=0.215) [gpython-20261211T180302Z-051a6c].
- **Risk rises steeply by grade and is higher for 60-month loans in every grade.** The worst cells are G/60 at 58.2%, F/60 at 55.6% and G/36 at 55.4% [gsql-20261211T180231Z-df0f51].
- **Two portfolio measures exceed current concentration limits:**
  - Grade E is 7.25% of funded dollars, against a 5% limit [gpython-20261211T180302Z-051a6c].
  - Debt consolidation is 61.00% [gpython-20261211T180302Z-051a6c], against a 60% single-purpose limit [gpolicy-20261211T180231Z-26a83a].
- **One policy conflict needs a person to decide it.** The maximum DTI is 40% in the credit policy but 45% in the pricing policy [gpolicy-20261211T180231Z-9ea0cd].
- **Many 2016 loans are unfinished.** Only 293,105 of 434,407 2016 loans are finished [gsql-20261211T180233Z-65f8b4]. Read all rates below with that in mind.

## Findings

### Volume

- 2016 issuance was 434,407 loans [gsql-20261211T180233Z-65f8b4], with $6.4005B funded [gpython-20261211T180302Z-051a6c].
- The average interest rate was 13.04%, average DTI 18.86 and average FICO 697.4 [gsql-20261211T180233Z-65f8b4].
- 60-month loans are larger, at about $20–21k on average, against about $12–14k for 36-month loans [gsql-20261211T180231Z-df0f51].

### Grade and term

Outcome definition: charge-off/default is default_flag = 1. The rate shown is among finished loans only [gsql-20261211T180231Z-df0f51].

Selected rows [gsql-20261211T180231Z-df0f51]:

| Grade | Term | Loans | CO rate, finished | Still running |
|---|---|---|---|---|
| A | 36 | 66,862 | 7.0% | 29.3% |
| A | 60 | 3,985 | 14.2% | 58.2% |
| D | 60 | 22,471 | 40.5% | 41.7% |
| F | 60 | 6,970 | 55.6% | 26.7% |
| G | 36 | 530 | 55.4% | 12.1% |
| G | 60 | 2,021 | 58.2% | 24.2% |

- The finished-loan rate rises from grade A to G.
  - For 36-month loans it goes from 7.0% to 55.4% [gsql-20261211T180231Z-df0f51].
  - For 60-month loans it goes from 14.2% to 58.2% [gsql-20261211T180231Z-df0f51].
- 60-month loans are more often still running. As a result, their charge-off share of *all* loans can look lower than for 36-month loans in grades A–E, even though their finished-loan rate is higher [gsql-20261211T180231Z-df0f51].

### Borrower segments

Outcome definition: charge-off/default is default_flag (Charged Off or Default) among finished loans [gsql-20261211T180239Z-17c52d].

- **Purpose:** small_business is the highest at 33.37%. It is followed by renewable_energy at 27.75% (n=304) and house at 26.51% [gsql-20261211T180239Z-17c52d].
- **DTI:** the 30+ band is 32.55%, against 17.21% for the 0–10 band [gsql-20261211T180239Z-8274be].
- **FICO:** the 660 band is 29.29%, against 5.17% for the 840 band [gsql-20261211T180239Z-4dc6e9].
- **Home ownership:** RENT is 27.74%, against 19.69% for MORTGAGE [gsql-20261211T180239Z-3bd374].

### Comparison with other years

Outcome definition: Charged Off or Default, divided by Fully Paid plus Charged Off or Default, in the loans table [gsql-20261211T180233Z-65f8b4].

- **By grade:** the 2016 rate is above 2014 and 2015 in every grade [gsql-20261211T180233Z-89f12b].
  - 2016 vs 2015 is significant for grades A–E. For example, B is +3.08 pp and C is +3.65 pp [gpython-20261211T180302Z-051a6c].
  - F (p=0.005) and G (p=0.034) are not significant after the Bonferroni correction (threshold 0.05/14) [gpython-20261211T180302Z-051a6c].
- **2016 vs 2017:** grades D (+1.17 pp), E (+3.19 pp), F (+5.93 pp) and G (+6.72 pp) are significantly higher in 2016. Grades A–C are not [gpython-20261211T180302Z-051a6c].
- **Pricing and DTI:** within grades B–G, 2016 average rates are higher than in 2015 [gsql-20261211T180233Z-89f12b].
  - For example, D is 18.27% against 16.72% [gsql-20261211T180233Z-89f12b].
  - DTI is higher in grades D–G. For example, G is 24.52 against 20.29 [gsql-20261211T180233Z-89f12b].
  - FICO within each grade is nearly flat [gsql-20261211T180233Z-89f12b].
  - The analysis reads this as suggesting some real deterioration in underwriting [gsql-20261211T180233Z-89f12b].

Charts: grade.png (rate by grade and vintage) and vintage.png (rate by vintage) are saved in the run's output folder [gpython-20261211T180302Z-051a6c].

## Policy check

Concentration limits are measured as "a share of the total loan amount issued in one calendar year" (portfolio_limits.md §1.1) [gpolicy-20261211T180231Z-26a83a]. Shares below are of 2016 funded dollars [gpython-20261211T180302Z-051a6c].

**Grade E (limit 5%, portfolio_limits.md §4.1)** [gpolicy-20261211T180231Z-26a83a]
- Grade E is 7.25% of funded dollars [gpython-20261211T180302Z-051a6c].
- This **exceeds the current limit**. It is also above the early-warning level, which is set at 90% of the limit [gpolicy-20261211T180231Z-26a83a].

**Single purpose (limit 60%, portfolio_limits.md §3.1)** [gpolicy-20261211T180231Z-26a83a]
- debt_consolidation is 61.00% [gpython-20261211T180302Z-051a6c].
- This **exceeds the current limit**.

**Small business (limit 2%, portfolio_limits.md §3.2)** [gpolicy-20261211T180231Z-26a83a]
- Small business is 1.17% [gpython-20261211T180302Z-051a6c].
- That is below the 1.8% early-warning level, so there is no flag [gpython-20261211T180302Z-051a6c].

**State (limit 15%, portfolio_limits.md §2.1)** [gpolicy-20261211T180231Z-26a83a]
- Not tested, because these results contain no state data.

**Term concentration**
- The policy documents set no such limit.

**Default-rate or loss tolerance**
- The policy documents set no such limit.

**Early warning and reporting**
- A measure at 90% of its limit is reported as an early warning (portfolio_limits.md §5.1) [gpolicy-20261211T180231Z-26a83a].
- A measure that exceeds a limit is reported to the credit risk committee within 5 business days (portfolio_limits.md §5.2) [gpolicy-20261211T180231Z-26a83a].

**Year-over-year change**
- A change of more than 10% in a portfolio measure from one issue year to the next must be explained in the report (reporting_standards.md §6.1) [gpolicy-20261211T180231Z-084257].
- The overall charge-off rate rose from 2015 to 2016 by more than this threshold in relative terms [gsql-20261211T180233Z-65f8b4]. This change requires an explanation.

**Maximum DTI: conflict, a person must decide**
- credit_policy.md §3.1 sets a maximum DTI of 40% [gpolicy-20261211T180231Z-9ea0cd].
- pricing_policy.md §3.1 allows DTI above 40% and up to 45%, with a 1.50 percentage point surcharge [gpolicy-20261211T180231Z-9ea0cd].
- DTI above 35% requires verified income (credit_policy.md §3.2) [gpolicy-20261211T180231Z-9ea0cd].
- Loan-level compliance can't be tested from banded data. The 30+ band holds 32,937 finished loans [gsql-20261211T180239Z-8274be]. It can't be split at the 35% or 40% thresholds [gpolicy-20261211T180231Z-9ea0cd].

**Minimum FICO**
- The minimum FICO is 660 (credit_policy.md §2.1). Scores of 660–679 require verified income (§2.2) [gpolicy-20261211T180231Z-9ea0cd].
- The lowest band observed is 660, which is consistent with the minimum [gsql-20261211T180239Z-4dc6e9]. Loan-level testing was not possible.

**Loan amount**
- Loans must be between $1,000 and $40,000 (credit_policy.md §5.1–5.2) [gpolicy-20261211T180231Z-9ea0cd].
- A loan above $35,000 requires a second reviewer (§5.3) [gpolicy-20261211T180231Z-9ea0cd].
- These limits were not tested against loan-level amounts in these results.

## Limits and caveats

**Maturity**
- The data ends in 2018Q4, and loans still running are excluded. Finished loans from recent years are therefore not a fair sample. Recent vintages should not be read as simply safer.
- Only 293,105 of 434,407 2016 loans are finished, and only 169,321 of 443,579 2017 loans [gsql-20261211T180233Z-65f8b4].
- The 2016-vs-2017 comparison is the weakest and should not be over-read.
- The 2016 excess over 2014 and 2015 may be partly a maturity effect [gpython-20261211T180302Z-051a6c].
- No worst-case bounds were computed.

**Coverage and outcome definition**
- 60-month cells are less mature than 36-month cells. For example, A/60 has 58.2% of loans still running [gsql-20261211T180231Z-df0f51].
- All rates use default_flag or loan_status (Charged Off or Default) among finished loans. The 24-month label was not used.

**Groups left out**
- The purpose breakdown dropped 1 group with fewer than 10 loans, so its rows may not add up to the total [gsql-20261211T180239Z-17c52d].
- No groups were dropped from the grade/term or year-comparison results [gsql-20261211T180231Z-df0f51] [gsql-20261211T180233Z-65f8b4].
- The segment results give dollar volume rather than share of volume.
- Small samples:
  - renewable_energy has n=304 [gsql-20261211T180239Z-17c52d].
  - DTI "missing" has 63 loans [gsql-20261211T180239Z-8274be].
  - Home ownership "ANY" has 110 loans [gsql-20261211T180239Z-3bd374].

**Untested limits**
- State limits were not tested.
- Loan-level DTI, FICO and loan-amount limits were not tested.

**Individual applications**
- This review does not approve or decline any individual application. Those decisions go to a credit officer for human review.

## Open questions for a person

1. **Maximum DTI.** Which rule governs: 40% (credit_policy.md §3.1) or 45% with a surcharge (pricing_policy.md §3.1) [gpolicy-20261211T180231Z-9ea0cd]?
2. **Concentration limits.** How should the committee treat 2016 grade E at 7.25% and debt consolidation at 61.00%, both above current limits, in future issuance planning [gpython-20261211T180302Z-051a6c]?
3. **Year-over-year explanation.** What business explanation should accompany the relative rise in the charge-off rate from 2015 to 2016 [gsql-20261211T180233Z-65f8b4]? Does it reflect the higher DTI and rates within riskier grades?
4. **State data.** Can state data be provided so the 15% state concentration limit can be tested [gpolicy-20261211T180231Z-26a83a]?
5. **Loan-level data.** Should loan-level DTI, FICO and loan-amount data be provided, so these limits can be checked directly rather than from bands?

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.