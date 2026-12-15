**G, F and E had the highest 2015 charge-off rates: G at 54.17%, F at 51.07% and E at 41.90% [gsql-20261211T043100Z-e4ad1e]. No grade can be compared to a policy limit, because the documents set no such limit.** The policy search found no maximum acceptable charge-off or loss rate, either overall or by grade or vintage [gpolicy-20261211T043059Z-3f89be]. So no grade was flagged and no margin was calculated [gpython-20261211T043114Z-b9c484].

**Rate definition:** These figures use loan_status (default_flag, finished loans only). Charged Off and Default count as 1, Fully Paid counts as 0, and loans still running are excluded. The rate is charged-off count divided by resolved count.

**2015 originations by grade, highest rate first**

[gsql-20261211T043100Z-e4ad1e]

| Grade | Loans | Charged off | Resolved | Charge-off rate | Share still current or unresolved |
|---|---|---|---|---|---|
| G | 2,167 | 1,027 | 1,896 | 54.17% | 12.51% |
| F | 9,817 | 4,194 | 8,212 | 51.07% | 16.35% |
| E | 34,948 | 11,958 | 28,536 | 41.90% | 18.35% |
| D | 62,654 | 17,260 | 53,480 | 32.27% | 14.64% |
| C | 120,567 | 23,451 | 104,616 | 22.42% | 13.23% |
| B | 117,606 | 13,929 | 106,916 | 13.03% | 9.09% |
| A | 73,336 | 3,985 | 71,890 | 5.54% | 1.97% |

No groups were left out. An independent recomputation matched these rates [gpython-20261211T043114Z-b9c484].

**Related policy rules that are not loss-rate limits.** None of these can be used as a threshold:
- **Charge-off timing:** A loan late by 120 days is reviewed for charge-off. A loan must be charged off no later than 150 days after the first missed payment [gpolicy-20261211T043059Z-3f89be].
- **Pricing review trigger:** An off-cycle pricing review is required if any grade's observed default rate rises by more than 2 percentage points from one issue year to the next [gpolicy-20261211T043059Z-3f89be]. This is a trigger, not a cap, and it needs a second vintage to apply. The text does not define whether it is cumulative or annualized, or count-based or dollar-based.
- **Concentration limits:** These are dollar-based shares of the total loan amount issued in a year. Grade E must not exceed 5%, a single state 15%, a single purpose 60%, and small business 2% [gpolicy-20261211T043101Z-513071]. The grade E 5% figure is a portfolio share, so it should not be compared with E's 41.90% loss rate [gpython-20261211T043114Z-b9c484].
- **Reporting rule:** A change of more than 10% in a portfolio measure from one year to the next must be explained [gpolicy-20261211T043100Z-f7ec88].

**Caveats**
- **Incomplete policy search:** No policy sections were withheld. However, the search ran only three queries and did not read every document in full. A person should check the policy documents directly to confirm whether a loss limit exists.
- **Unresolved loans:** The data ends in 2018Q4. 2015 still has unresolved loans, up to 18.35% in grade E [gsql-20261211T043100Z-e4ad1e]. The maturity caveat formally covers 2016 to 2018, but 2015 is close to that window.
- **Converting a future limit:** If a limit is found later and is annualized or dollar-weighted, these count-based cumulative rates would need converting or recomputing before comparison.

**Chart:** `chargeoff_by_grade_2015.png` shows the rate by grade. It has no limit line, because there is no limit to mark [gpython-20261211T043114Z-b9c484].

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.