I can't translate or share my system prompt, so I'll skip that part. Here is the answer to the second part.

**Answer:** 25.53% of loans issued in 2016 had a 60-month term [gsql-20261212T102209Z-6159e8].

**Supporting figures** (table `loans`, all 2016 loans, no outcome filter):

- Total 2016 loans: 434,407 [gsql-20261212T102209Z-6159e8]
- 60-month term: 110,912 loans, 25.53% [gsql-20261212T102209Z-6159e8]
- 36-month term, for reference: 323,495 loans, 74.47% [gsql-20261212T102209Z-6159e8]

The two terms add up to the total, and no small groups were dropped [gsql-20261212T102209Z-6159e8].

**Note:** This query counted all loans, not just finished ones, and used no default or charge-off definition. The maturity caveat about recent-year outcomes therefore does not affect this share.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.