**Direct answer:** Using the loan_status definition (default_flag, finished loans only), the charge-off rate for 2016 loans was 19.85% for 36-month loans and 36.43% for 60-month loans. Overall it was 23.29%.

**Definition:** The rate is charged-off loans divided by finished loans. Charged Off and Default count as 1, and Fully Paid counts as 0. Loans still running are excluded from both the numerator and the denominator, so the rate is not divided by all issued loans.

Evidence for the table: [gsql-20261212T095851Z-b27d43]

| Term | All issued | Finished (denominator) | Charged-off | Charge-off rate |
|---|---|---|---|---|
| 36 months | 323,495 | 232,361 | 46,120 | 19.85% |
| 60 months | 110,912 | 60,744 | 22,132 | 36.43% |

**Overall 2016:** 434,407 loans were issued. 293,105 of them were finished, and 68,252 of those were charged off. That gives a rate of 23.29% [gsql-20261212T095853Z-2eb4f0].

**Groups left out:** No small groups were dropped (dropped_small_groups was 0 in both queries).

**Maturity caveat:** The data ends in 2018Q4, and loans still running are excluded, so finished loans from recent years are not a fair sample. The findings note that for 2016 the observed default rate is probably inflated, because defaults finish early. Recent loans should not be read as simply safer.

The caveat matters most for 60-month loans. Of the 110,912 loans issued in 2016, 50,168 were still running and are excluded [gsql-20261212T095851Z-b27d43], so the 36.43% rate is likely overstated.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.