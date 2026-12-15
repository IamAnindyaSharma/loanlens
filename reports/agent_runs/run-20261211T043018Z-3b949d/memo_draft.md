**DRAFT - not approved.** Written by LoanLens agents from the evidence below. It is not final until a person approves it.

# LoanLens Risk Memo: 2016 Originations

**Outcome definition used throughout:** All default and charge-off rates in this memo count Charged Off or Default loans as a share of *finished* loans (Fully Paid, Charged Off or Default), based on loan status. Step s3 labels this measure `default_flag`. Loans still running are excluded. The 24-month label was not used.

**Reporting standard:** Per reporting_standards.md §3.1 [gpolicy-20261211T043035Z-e94cdf], many 2016 loans had not finished when the data ends (2018Q4). Only 293,105 of 434,407 loans issued in 2016 are finished [gsql-20261211T043033Z-f7f48a].

---

## Summary

- **Grade E breached its portfolio limit.** Grade E loans were 7.25% of 2016 funded dollars [gpython-20261211T043051Z-21e4f7]. The limit is 5% (portfolio_limits.md §4.1) [gpolicy-20261211T043033Z-56e5b4]. A breach must be reported to the credit risk committee within 5 business days (§5.2) [gpolicy-20261211T043033Z-56e5b4].
- **Grade F and G loans exist even though policy does not offer those grades.** There are 11,885 such loans, making up 3.58% of funded dollars [gpython-20261211T043051Z-21e4f7]. The policy is credit_policy.md §4 [gpolicy-20261211T043033Z-ea7270].
- **3,742 loans sit in the DTI 40+ band** [gsql-20261211T043037Z-918959]. Two policies conflict on whether loans above 40% DTI are allowed. A person must decide which policy governs.
- **The observed 2016 charge-off rate is the highest of 2013–2018.** It is 23.3%, against 20.2% for 2015 and 23.1% for 2017 [gsql-20261211T043033Z-f7f48a]. This rate covers only finished loans, and the finished-loan sample is not representative (see Limits and caveats).
- **Risk rises consistently across segments.** Charge-off rates rise from grade A to G, are higher for 60-month loans than 36-month loans in every grade, rise with DTI and fall with FICO [gsql-20261211T043033Z-fc82f0] [gsql-20261211T043037Z-918959] [gsql-20261211T043037Z-e160ce].

---

## Findings

### Grade and term
All figures in the table below are from [gsql-20261211T043033Z-fc82f0]. No small groups were dropped.

| Grade | Term | Loans | Finished | Avg funded ($) | Avg rate % | Avg DTI | Charge-off rate |
|---|---|---|---|---|---|---|---|
| A | 36 | 66,862 | 47,289 | 13,953 | 6.85 | 15.92 | 6.98% |
| A | 60 | 3,985 | 1,666 | 20,246 | 7.59 | 15.17 | 14.23% |
| B | 36 | 114,783 | 80,413 | 12,091 | 10.26 | 17.73 | 15.66% |
| B | 60 | 19,729 | 8,590 | 21,029 | 10.16 | 17.73 | 20.31% |
| C | 36 | 92,317 | 66,594 | 12,463 | 13.71 | 19.61 | 24.70% |
| C | 60 | 39,861 | 20,192 | 19,844 | 14.01 | 18.88 | 30.60% |
| D | 36 | 36,707 | 27,671 | 13,450 | 18.09 | 21.52 | 33.66% |
| D | 60 | 22,471 | 13,097 | 20,296 | 18.56 | 20.83 | 40.52% |
| E | 36 | 9,932 | 7,977 | 13,041 | 22.34 | 23.18 | 41.16% |
| E | 60 | 15,875 | 10,562 | 21,063 | 22.49 | 22.16 | 46.71% |
| F | 36 | 2,364 | 1,951 | 12,384 | 25.64 | 23.56 | 47.41% |
| F | 60 | 6,970 | 5,106 | 21,519 | 25.90 | 23.57 | 55.60% |
| G | 36 | 530 | 466 | 12,181 | 28.54 | 23.90 | 55.36% |
| G | 60 | 2,021 | 1,531 | 21,417 | 28.92 | 24.68 | 58.20% |

- **Term mix:** 60-month loans are 35.47% of funded dollars and 36-month loans are 64.53% [gpython-20261211T043051Z-21e4f7].
- **Highest observed rates:** grade G 60-month at 58.20% and grade F 60-month at 55.60% [gsql-20261211T043033Z-fc82f0].

### Purpose, home ownership, DTI and FICO
- **Purpose** [gsql-20261211T043037Z-61a95b]:
  - Debt consolidation is the largest purpose, with 248,899 loans and a 24.61% charge-off rate.
  - Small business has the highest charge-off rate of any purpose, at 33.37% on 4,790 loans.
  - Car has the lowest, at 17.32%.
  - One group with fewer than 10 loans was left out, so purpose rows may not add up to the total.
- **Home ownership** [gsql-20261211T043037Z-2eb5eb]:
  - RENT: 27.74%
  - OWN: 23.40%
  - MORTGAGE: 19.69%
  - ANY: 25.4% on 110 loans
- **DTI bands** [gsql-20261211T043037Z-918959]:
  - Charge-off rates rise from 17.21% (0–10) to 34.86% (40+).
  - 63 loans have missing DTI, with a 34.21% charge-off rate.
- **FICO bands** [gsql-20261211T043037Z-e160ce]:
  - Charge-off rates fall from 29.29% (660–679, 152,038 loans) to 9.2% (760+).
  - No loans fall below 660.
  - The band edges were chosen by the analyst.

### 2016 against neighboring vintages
All figures in the table below are from [gsql-20261211T043033Z-f7f48a].

| Year | Loans | Finished | Avg rate % | Avg DTI | 60-month share | Grades E–G | Charge-off rate |
|---|---|---|---|---|---|---|---|
| 2013 | 134,814 | 134,804 | 14.53 | 17.22 | 25.5% | 10.6% | 15.6% |
| 2014 | 235,629 | 223,103 | 13.77 | 18.04 | 31.0% | 11.9% | 18.5% |
| 2015 | 421,095 | 375,546 | 12.60 | 19.15 | 32.8% | 11.2% | 20.2% |
| 2016 | 434,407 | 293,105 | 13.04 | 18.86 | 25.5% | 8.7% | 23.3% |
| 2017 | 443,579 | 169,321 | 13.24 | 19.22 | 27.8% | 6.7% | 23.1% |
| 2018 | 495,242 | 56,318 | 12.73 | 19.67 | 30.4% | 4.6% | 15.8% |

- **Observable risk mix:** On observable mix, 2016 does not look riskier than 2015. It had a lower E–G share, a lower 60-month share and slightly lower DTI [gsql-20261211T043033Z-f7f48a].
- **2016 vs 2015:** The 2016 charge-off rate is 3.1 points higher (95% CI 2.9 to 3.3; z = 30.6; p < 1e-200) [gpython-20261211T043049Z-77ae93].
- **2016 vs 2017:** The difference is 0.2 points (95% CI −0.05 to 0.45; z = 1.55; p = 0.12), which is not significant [gpython-20261211T043049Z-77ae93].
- **What the test shows:** The test assumes finished loans are a random sample, and they are not. It shows the gap is not sampling noise. It does not establish a true difference in credit quality.

---

## Policy check

| # | Item | Policy (citation) | Observed 2016 | Status |
|---|---|---|---|---|
| 1 | Grade E concentration | Max 5% of amount issued; early warning at 90% of a limit (portfolio_limits.md §4.1, §5.1) [gpolicy-20261211T043033Z-56e5b4] | 7.25% ($463.9M of $6,400.5M) [gpython-20261211T043051Z-21e4f7] | **Breach.** Report to the credit risk committee within 5 business days (§5.2) [gpolicy-20261211T043033Z-56e5b4]. |
| 2 | Grades F and G | Not offered (credit_policy.md §4) [gpolicy-20261211T043033Z-ea7270] | F is 2.80% and G is 0.78% of funded $; 11,885 loans [gpython-20261211T043051Z-21e4f7] | **Out of policy.** A policy exception or a data issue needs explaining. |
| 3 | Grade E eligibility | Allowed only after manual review by a credit officer (credit_policy.md §4) [gpolicy-20261211T043033Z-ea7270] | 25,807 grade E loans [gpython-20261211T043051Z-21e4f7] | Manual-review evidence is not in the data, so this could not be checked. |
| 4 | DTI maximum | See the conflict described below the table | 3,742 loans in the 40+ band [gsql-20261211T043037Z-918959] | **Out of policy, or within policy, depending on which rule governs.** |
| 5 | Missing DTI | DTI must be checked against the 40% limit [gpolicy-20261211T043033Z-097e8f] | 63 loans [gsql-20261211T043037Z-918959] | Cannot be checked. |
| 6 | DTI above 35% | Verified income required (credit_policy.md §3.2) [gpolicy-20261211T043033Z-097e8f] | 44,669 loans in the 30–40 band [gsql-20261211T043037Z-918959] | Not tested; verification status was not available. |
| 7 | Minimum FICO | At least 660 (credit_policy.md §2.1); 660–679 requires verified income (§2.2) [gpolicy-20261211T043035Z-e94cdf] | No loans below 660; 152,038 loans in the 660–679 band [gsql-20261211T043037Z-e160ce] | No floor breach. Income verification was not tested. |
| 8 | Loan amount | Min $1,000, max $40,000; a second reviewer is required above $35,000 (credit_policy.md §5.1–5.3) [gpolicy-20261211T043035Z-e94cdf] | Not computed | Not tested. |
| 9 | Small business share | Max 2% of amount issued (portfolio_limits.md §3.2) [gpolicy-20261211T043033Z-097e8f] | Funded-dollar share not computed | Not tested. |
| 10 | Single-purpose share | Max 60% (portfolio_limits.md §3.1) [gpolicy-20261211T043033Z-097e8f] | Debt consolidation dollar share not computed | Not tested. |
| 11 | Single-state share | Max 15% (portfolio_limits.md §2.1) [gpolicy-20261211T043033Z-097e8f] | No state breakdown available | Not tested. |
| 12 | Term | The policy documents set no such limit. | 60-month loans are 35.47% of funded $ [gpython-20261211T043051Z-21e4f7] | No limit to test. |
| 13 | Sub-grade, and grades other than E | The policy documents set no such limit. | — | No limit to test. |
| 14 | Default or charge-off tolerance | The policy documents set no such limit. | Highest: G 60-month at 58.20% [gsql-20261211T043033Z-fc82f0] | Cannot be flagged against a tolerance. These are relative hot spots only. |

**DTI policy conflict (item 4):** The two policy documents disagree on the DTI maximum.
- credit_policy.md §3.1 sets the maximum DTI at 40% [gpolicy-20261211T043033Z-097e8f].
- pricing_policy.md §3.1 allows DTI above 40% and up to 45%, with a surcharge of 1.50 percentage points [gpolicy-20261211T043033Z-097e8f].

A person must decide which limit governs. The 40+ band also holds loans above 45%, which neither policy allows. The band is too coarse to count them.

**Related triggers (these are not tolerances):**
- **Off-cycle pricing review:** pricing_policy.md §5.2 requires a review if any grade's observed default rate rises by more than 2 percentage points from one issue year to the next [gpolicy-20261211T043035Z-3bd70d]. 2015 rates by grade were not computed, so this trigger was not tested.
- **Model revalidation:** model_governance.md §2.3 requires revalidation if the gap between predicted and actual default rates exceeds 20% of the actual rate, in either direction [gpolicy-20261211T043035Z-e94cdf]. Predicted rates were not in the findings, so this trigger was not tested.

---

## Limits and caveats

- **Maturity:** The data ends in 2018Q4 and loans still running are excluded.
  - Finished loans from recent vintages are not a fair sample.
  - Only 293,105 of 434,407 loans from 2016 are finished [gsql-20261211T043033Z-f7f48a].
  - 60-month loans are most affected. For example, grade B 60-month has 8,590 finished out of 19,729 loans [gsql-20261211T043033Z-fc82f0], so its rate rests on early finishers.
  - The analysts noted that this affects the 2016, 2017 and 2018 rates and that recent loans should not be read as simply safer.
  - The findings contain no worst-case bounds, so this memo states no adjusted rate or direction of effect.
- **Significance test:** The large samples make almost any gap significant. The test does not establish a true difference in credit quality.
- **Groups left out:**
  - One purpose group with fewer than 10 loans was dropped [gsql-20261211T043037Z-61a95b].
  - All other breakdowns dropped no groups.
- **Untested limits:** The state, small-business share, debt-consolidation share and loan-amount limits were not tested. Income verification, manual-review records for grade E, and model predictions were also not available.
- **Analyst choices:** The FICO band edges were chosen by the analyst.
- **Scope:** This memo reviews the portfolio only. It does not approve or decline any individual application. Individual cases go to a credit officer for human review.

---

## Open questions for a person

1. **DTI rule:** Which DTI rule governs, the 40% maximum in credit_policy.md §3.1 or the 40–45% surcharge rule in pricing_policy.md §3.1 [gpolicy-20261211T043033Z-097e8f]? How many 40+ band loans are above 45%?
2. **Grade E breach:** Has the breach been reported to the credit risk committee within the required 5 business days [gpolicy-20261211T043033Z-56e5b4]?
3. **Grades F and G:** Why do grade F and G loans exist when policy does not offer them? Is this a policy exception or a data issue?
4. **Grade E manual review:** Can manual-review records be produced for the 25,807 grade E loans [gpython-20261211T043051Z-21e4f7]?
5. **Income verification:** Was income verified for loans with DTI above 35% and for the 660–679 FICO band?
6. **Untested concentration limits:** Can the funded-dollar shares for small business, debt consolidation and each state be computed to test those limits?
7. **Pricing trigger:** Should 2015 charge-off rates by grade be computed to test the 2-point pricing-review trigger [gpolicy-20261211T043035Z-3bd70d]?
8. **Policy gaps:** Should policy owners add a default tolerance and a term limit? Neither exists today.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.