Of the 495,242 loans issued in 2018 [gsql-20261212T102405Z-c31e45], most were Current at the end of the data (2018Q4). Smaller numbers were Fully Paid, Charged Off, or late.

Counts by loan_status as of the end of the data (these are raw status counts; no charge-off rate or 24-month default label was used):

Evidence: [gsql-20261212T102403Z-193087]

| loan_status | Loans |
|---|---|
| Current | 427,181 |
| Fully Paid | 47,444 |
| Charged Off | 8,867 |
| Late (31-120 days) | 7,221 |
| In Grace Period | 2,919 |
| Late (16-30 days) | 1,603 |

- **Late loans:** Late (31-120 days) has 7,221 [gsql-20261212T102403Z-193087] and Late (16-30 days) has 1,603 [gsql-20261212T102403Z-193087]. A further 2,919 loans [gsql-20261212T102403Z-193087] were In Grace Period.
- **Left-out group:** One status group with fewer than 10 loans was left out of the query (dropped_small_groups = 1), so the rows above do not add up exactly to the total of 495,242 [gsql-20261212T102405Z-c31e45]. Its status is not established in the findings; the findings suggest it is probably "Default", but this is not confirmed.
- **Maturity caveat:** The data ends in 2018Q4, and loans still running are excluded from finished-loan comparisons, so finished loans from recent years are not a fair sample. Recent loans should not be read as simply safer.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.