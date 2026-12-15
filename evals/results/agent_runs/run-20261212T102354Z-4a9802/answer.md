Loans issued in 2018, by loan_status at the end of the data [gsql-20261212T102355Z-dc8462]:

| Status | Loans |
|---|---|
| Current | 427,181 |
| Fully Paid | 47,444 |
| Charged Off | 8,867 |
| Late (31-120 days) | 7,221 |
| In Grace Period | 2,919 |
| Late (16-30 days) | 1,603 |

- **Late loans:** Counting both late buckets, 8,824 loans were late (7,221 + 1,603) [gsql-20261212T102355Z-dc8462]. The 2,919 loans in grace period are a separate status and are not included in that sum.
- **Left-out group:** One status group with fewer than 10 loans was dropped, so the rows may not add up to the full total [gsql-20261212T102355Z-dc8462].
- **Definition:** These are raw counts of loan_status, not default rates.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.