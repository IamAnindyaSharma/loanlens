**Grade G had the highest 2015 charge-off rate at 54.17% [gsql-20261212T034541Z-c61288], followed by F at 51.07% and E at 41.90% [gpython-20261212T034546Z-e2839a]. It is not possible to say whether any grade is above a policy limit, because the policy documents set no charge-off rate limit**, overall or by grade or vintage [gpolicy-20261212T034540Z-ed7a95].

**Charge-off rate by grade, 2015 originations**

The rate uses the loan_status definition (default_flag, finished loans only). It is charged-off loans (Charged Off or Default) divided by finished loans (Fully Paid, Charged Off or Default). Loans still running are left out of the rate. No small groups were dropped.

[gsql-20261212T034541Z-c61288]
| Grade | All loans | Finished loans | Charged off | Charge-off rate |
|---|---|---|---|---|
| G | 2,167 | 1,896 | 1,027 | 54.17% |
| F | 9,817 | 8,212 | 4,194 | 51.07% |
| E | 34,948 | 28,536 | 11,958 | 41.90% |
| D | 62,654 | 53,480 | 17,260 | 32.27% |
| C | 120,567 | 104,616 | 23,451 | 22.42% |
| B | 117,606 | 106,916 | 13,929 | 13.03% |
| A | 73,336 | 71,890 | 3,985 | 5.54% |

The rate rises steadily as grade worsens.

**Policy position**
- The policy documents set no charge-off rate limit or threshold, and they do not define a charge-off rate [gpolicy-20261212T034540Z-ed7a95]. No section was withheld.
- Two related provisions exist, but neither is a charge-off rate limit [gpolicy-20261212T034540Z-ed7a95]:
  - **Collections timing:** a loan 120 days late is reviewed for charge-off. A loan must be charged off no later than 150 days after the first missed payment.
  - **Pricing review trigger:** an off-cycle review is required if the observed default rate of any grade rises by more than 2 percentage points from one issue year to the next. This is a default rate, not a charge-off rate. It is a review trigger, not a limit, and the retrieved text does not define how that default rate is calculated.
- This analysis did not test that trigger. Testing it would need default rates by grade for consecutive issue years, plus the policy's definition of the default rate [gpython-20261212T034546Z-e2839a].

**Caveat:** the "charged off" counts include loans with a Default status, because the flag covers both [gsql-20261212T034541Z-c61288].

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.