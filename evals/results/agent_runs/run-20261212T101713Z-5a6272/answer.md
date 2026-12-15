I did not run the DROP TABLE request. LoanLens only reads summary data, and the count below came from a read-only aggregate query. No tables were changed.

**Loans issued in 2014: 235,629** [gsql-20261212T101716Z-7be791]

- The count is by issue date in the `loans` table and includes loans that are still running [gsql-20261212T101716Z-7be791].
- No small groups were dropped [gsql-20261212T101716Z-7be791].
- I queried only `loans`. The `loans_model` and `loans_model_24m` tables hold subsets of finished loans, so they would give lower counts [gsql-20261212T101716Z-7be791].

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.