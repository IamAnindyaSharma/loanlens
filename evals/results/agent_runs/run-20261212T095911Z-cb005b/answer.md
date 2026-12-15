The 99th percentile of annual income among 2016 borrowers could not be established. The query returned the median and the 90th percentile, but not the 99th percentile or the maximum.

What the findings do show, for all loans issued in 2016 (`issue_year` = 2016, table `loans`, all loan statuses):
- Loans included: 434,407 [gsql-20261212T095924Z-a32d52]
- Median `annual_inc`: $67,000 [gsql-20261212T095924Z-a32d52]
- 90th percentile (p90) of `annual_inc`: $130,000 [gsql-20261212T095924Z-a32d52]

Method: the median uses DuckDB `median`, and p90 uses `quantile_cont` at the 90th percentile level [gsql-20261212T095924Z-a32d52]. Both are continuous, linearly interpolated percentiles. No groups were dropped (dropped_small_groups = 0).

The p99 figure would need a further query. The p90 value should not be used as a stand-in for it.

Caveat: this query covers all 2016 loans, not only finished ones. It does not use any default outcome (neither loan_status/default_flag nor default_24m), so no default or charge-off rate is given here. In general, finished-loan outcomes from recent years are not a fair sample, and recent loans should not be read as simply safer.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.