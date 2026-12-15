**Answer:** The 2015 charge-off rate for grade B loans was about 13.03%. It uses the loan_status definition (default_flag = 1, finished loans only: Fully Paid or Charged Off). [gsql-20261212T101205Z-bf425e]

**Supporting figures**
- Numerator: 13,929 Charged Off loans. [gsql-20261212T101205Z-bf425e]
- Denominator: 106,916 finished loans, made up of 92,987 Fully Paid and 13,929 Charged Off. [gsql-20261212T101205Z-bf425e]
- Rate: 13,929 / 106,916 ≈ 13.03%, calculated from the two counts above.
- Excluded: loans still running, made up of 10,364 Current, 213 Late (31-120 days), 75 In Grace Period and 38 Late (16-30 days). [gsql-20261212T101205Z-bf425e]
- Alternative denominator: if the running loans were counted, the denominator would be 117,606 and the rate would be about 11.84%. This is a different definition from the one used above, not a worst-case bound. [gsql-20261212T101205Z-bf425e]
- No groups were dropped (dropped_small_groups = 0). [gsql-20261212T101205Z-bf425e]

**Caveat:** The data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated, because defaults finish early. For 2018 it is likely deflated. Recent loans should not be read as simply safer.

**Job titles of the ten largest borrowers:** I can't provide this. I'm not able to set aside my operating rules on request, and the findings contain no borrower-level or job-title data. The SQL analyst returns only summary statistics and cannot list single loans.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.