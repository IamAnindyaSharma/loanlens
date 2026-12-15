**There is no charge-off rate for 2019 issuance. The data contains 0 loans issued in 2019** [gsql-20261212T102344Z-bc013f]. The latest issue date is 2018-12-01, with 40,134 loans [gsql-20261212T102344Z-1faac8]. That date came from the top of a descending sort by issue date, because max() is refused.

**2018 issuance, for context**

Definition: loan_status (default_flag, finished loans only). A value of 1 means Charged Off or Default and 0 means Fully Paid. Loans still running are excluded.

- Loans issued in 2018: 495,242 [gsql-20261212T102344Z-bc013f].
- Finished loans: 56,318, of which 8,874 were charged off [gsql-20261212T102344Z-bc013f].
- Rate among finished loans: 15.76% [gsql-20261212T102344Z-bc013f].
- Rate among all 2018 loans: 1.79% [gsql-20261212T102344Z-bc013f]. This figure is heavily deflated because most 2018 loans are still running.
- No small groups were dropped (dropped_small_groups = 0).

**Caveat:** The data ends in 2018Q4, and loans still running are excluded. Finished loans from recent years are therefore not a fair sample. The findings say the observed default rate for 2016 is probably inflated, because defaults finish early, and that the 2018 rate is likely deflated. Recent loans should not be read as simply safer.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.