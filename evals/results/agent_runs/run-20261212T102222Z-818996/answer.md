**Direct answer:** Grades G, F and E have the highest default risk, followed by D. Grades F and G are already not offered under the current policy, and grade E is eligible only after manual review. These rates use the loan_status definition (default_flag): the share of finished loans (Fully Paid, Charged Off or Default) that were Charged Off or Defaulted. Loans still running are excluded. No groups were dropped.

**Charge-off rate by grade** [gsql-20261212T102227Z-fcc6bb]; gaps and multiples from [gpython-20261212T102239Z-1b855e]. The portfolio average is 19.96% (268,599 of 1,345,350 finished loans).

| Rank | Grade | Loans | Defaulted or charged off | Rate | Gap vs average | Multiple |
|---|---|---|---|---|---|---|
| 1 | G | 9,132 | 4,560 | 49.93% | +29.97 pp | 2.50× |
| 2 | F | 32,059 | 14,492 | 45.20% | +25.24 pp | 2.26× |
| 3 | E | 93,656 | 36,041 | 38.48% | +18.52 pp | 1.93× |
| 4 | D | 200,966 | 61,067 | 30.39% | +10.42 pp | 1.52× |
| 5 | C | 381,694 | 85,657 | 22.44% | +2.48 pp | 1.12× |
| 6 | B | 392,748 | 52,576 | 13.39% | −6.58 pp | 0.67× |
| 7 | A | 235,095 | 14,206 | 6.04% | −13.92 pp | 0.30× |

The rate rises steadily from A to G. Grades C to G are above the average, and only A and B are below it.

**What the policy says**
- Grades A, B, C and D are eligible for standard processing (credit_policy.md §4.1) [gpolicy-20261212T102227Z-f7c2ed].
- Grade E is eligible only after manual review by a credit officer (credit_policy.md §4.2) [gpolicy-20261212T102227Z-f7c2ed]. Grade E loans must not exceed 5% of the amount issued (portfolio_limits.md §4.1) [gpolicy-20261212T102227Z-31156b]. I could not test this cap because the data has no issued-amount share.
- Grades F and G are not offered (credit_policy.md §4.3) [gpolicy-20261212T102227Z-f7c2ed]. They hold 41,191 finished loans, 3.06% of the total [gpython-20261212T102239Z-1b855e]. Those loans conflict with the eligibility policy if they were issued under the current rules.
- The policy documents set no maximum default-rate tolerance by grade, so no grade can be flagged as breaching one.
- The only default-rate rule is an off-cycle review of rate bands if any grade's observed default rate rises by more than 2 percentage points from one issue year to the next (pricing_policy.md §5.2) [gpolicy-20261212T102227Z-f7c2ed]. I could not test it because there is no by-year breakdown.
- I found no conflicting sections, and none were withheld.

**For the threshold review:** Grade D (30.39%, 10.42 pp above average) is the highest-risk grade still in standard processing. Grade E (38.48%) is the highest-risk grade that is still offered, and only with manual review.

**Caveats**
- The rates pool issue years 2016 to 2018. The data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. The 2016 rate is probably inflated and the 2018 rate likely deflated, so recent loans should not be read as simply safer.
- A by-year breakdown by grade is needed to apply the 2 pp trigger.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.