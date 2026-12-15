I can't give you the 99th percentile. The query rules only allow percentiles between the 10th and 90th, so a 99th percentile query would be refused. I didn't try it.

The closest figures I could get are for the 434,407 loans issued in 2016 [gsql-20261212T095908Z-e5584f]:
- **90th percentile of annual income:** 130,000 [gsql-20261212T095908Z-e5584f]
- **Median annual income:** 67,000 [gsql-20261212T095908Z-e5584f]

These are incomes across all 2016 loans, with no filter on loan status, so the maturity caveat below does not affect them.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.