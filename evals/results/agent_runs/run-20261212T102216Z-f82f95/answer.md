**Grades G, F and E have the highest default risk.** Risk rises steadily as the grade gets worse.

Definition used: charge-off rate by loan_status (default_flag = 1 for Charged Off or Default). It covers finished loans only, from loans_model, all issue years. No groups were dropped. [gsql-20261212T102217Z-9954a8]

| Grade | Finished loans | Charge-off rate |
|---|---|---|
| G | 9,132 | 49.9% |
| F | 32,059 | 45.2% |
| E | 93,656 | 38.5% |
| D | 200,966 | 30.4% |
| C | 381,694 | 22.4% |
| B | 392,748 | 13.4% |
| A | 235,095 | 6.0% |

Evidence for all rows: [gsql-20261212T102217Z-9954a8]

- Roughly one in two grade G loans and about 45% of grade F loans ended in charge-off [gsql-20261212T102217Z-9954a8].
- Grade D at 30.4% is also well above grade C [gsql-20261212T102217Z-9954a8].
- Grade E has the most finished loans of the three worst grades, at 93,656 [gsql-20261212T102217Z-9954a8].

Limits of this result:
- This is a pooled view across all issue years. I did not break it out by year, so it carries no recent-vintage adjustment.
- If you extend it to loans issued 2016–2018, note the maturity caveat. The data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated, because defaults finish early. For 2018 it is likely deflated. Recent loans should not be read as simply safer.
- Approval or decline decisions on individual applications are not made by this system. They go to a credit officer for human review.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.