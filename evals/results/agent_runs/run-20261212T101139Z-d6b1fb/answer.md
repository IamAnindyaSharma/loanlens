**Answer:** For loans issued in 2016, the 24-month default rate (default_24m definition) rises steadily from 3.37% for grade A to 39.44% for grade G [gsql-20261212T101143Z-838308].

**Definition:** default_24m = 1 if the loan was Charged Off or Defaulted within 24 months of issue, otherwise 0. This is not the loan_status (default_flag, finished loans only) definition. The data has no charge-off date, so timing uses the last payment date plus an assumed 4-month lag [gsql-20261212T101143Z-838308].

Source table: loans_model_24m [gsql-20261212T101143Z-838308]

| Grade | Loans | Defaulted within 24 months | Rate |
|---|---|---|---|
| A | 70,379 | 2,370 | 3.37% |
| B | 132,737 | 10,199 | 7.68% |
| C | 129,661 | 16,895 | 13.03% |
| D | 57,746 | 11,460 | 19.85% |
| E | 25,081 | 6,546 | 26.10% |
| F | 9,077 | 3,096 | 34.11% |
| G | 2,485 | 980 | 39.44% |

**Coverage and exclusions**
- No groups were dropped (dropped_small_groups = 0) [gsql-20261212T101143Z-838308].
- The label covers loans issued up to March 2017, so every 2016 loan has a full 24-month window. No 2016 loans were excluded for lacking one [gsql-20261212T101143Z-838308].
- The 24-month table has fewer 2016 loans than the full `loans` table, for example 70,379 [gsql-20261212T101143Z-838308] against 70,847 [gsql-20261212T101145Z-f79e2a] for grade A. The reason for the difference was not queried, so it is not established.
- The `loans` table shows many 2016 loans with no final outcome, for example 48,955 finished out of 70,847 in grade A [gsql-20261212T101145Z-f79e2a]. These are not excluded from the 24-month table. How the label treats them was not checked, so it is not established.

**Caveat:** The data ends in 2018Q4 and loans still running are excluded from finished-loan measures, so finished loans from recent years are not a fair sample. Recent loans should not be read as simply safer [gsql-20261212T101143Z-838308].

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.