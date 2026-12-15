For loans issued in 2016, the 60-month loans had a much higher charge-off rate (36.4%) than the 36-month loans (19.8%).

Definition: loan_status charge-off rate (default_flag = 1 for Charged Off or Default, 0 for Fully Paid). It covers finished loans only.

| Term | Loans issued | Finished loans | Charge-off rate |
|---|---|---|---|
| 36 months | 323,495 | 232,361 | 19.8% |
| 60 months | 110,912 | 60,744 | 36.4% |

All figures are from [gsql-20261212T095844Z-36e69a]. No groups were dropped for being under 10 loans.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

The 60-month group has the larger share of loans still running: 60,744 of 110,912 finished, against 232,361 of 323,495 for 36 months [gsql-20261212T095844Z-36e69a]. The 60-month rate is therefore the more affected by this caveat.