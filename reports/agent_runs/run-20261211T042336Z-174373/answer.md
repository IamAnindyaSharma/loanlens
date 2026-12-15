**Direct answer:** For 2014 originations, the median loan amount was 13,000 and 31.01% of loans had a 60-month term. By loan_status, 60-month loans defaulted at 31.1% against 13.7% for 36-month loans.

**Loan profile, 2014 (all loans, finished or running)**
- Total loans: 235,629 [gsql-20261211T042342Z-08e5c4]
- Median loan amount: 13,000 [gsql-20261211T042342Z-08e5c4]
- Share with a 60-month term: 31.01% [gsql-20261211T042342Z-08e5c4]
- No small groups were dropped.

**Default rate by term**
Definition: loan_status (default_flag), where Charged Off or Default = 1 and Fully Paid = 0. Rates use finished loans only, and loans still running are excluded. Counts and rates are from [gsql-20261211T042342Z-78aa2e].

| Term | Loans | Finished | Defaulted | Default rate (finished loans) |
|---|---|---|---|---|
| 36 months | 162,570 | 162,570 | 22,315 | 13.7% |
| 60 months | 73,059 | 60,533 | 18,847 | 31.1% |

About 12,526 of the 60-month loans were still running and are excluded from the rate. This figure is a subtraction of the two counts, not a separate query result [gsql-20261211T042342Z-78aa2e].

**Comparison**
- Absolute difference: 17.4 percentage points, with a 95% confidence interval of 17.0 to 17.8 points [gpython-20261211T042350Z-c79e77].
- Relative ratio: the 60-month rate is 2.27 times the 36-month rate [gpython-20261211T042350Z-c79e77].
- Two-proportion z-test (pooled): z = 94.3, p < 0.001 [gpython-20261211T042350Z-c79e77]. The p-value printed as 0.0, which means it is below floating-point precision.

**Caveats**
- The rate for 60-month loans covers finished loans only, so it could change once the loans still running reach an outcome.
- This is an observed difference, not proof that term causes the higher default rate. Borrower risk may also differ between the two terms.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.