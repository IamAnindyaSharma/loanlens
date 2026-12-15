**Direct answer:** For 2014 originations, the median loan amount was $13,000 [gsql-20261211T041623Z-36f980], and 60-month loans were about 31.0% of loans. Among finished loans, 60-month loans defaulted at 31.14% against 13.73% for 36-month loans, a gap of 17.41 percentage points.

**Definition:** Default rate here uses loan_status (default_flag = 1 for Charged Off or Default, 0 for Fully Paid). Only finished loans are counted. It is not the 24-month default label (default_24m).

**Loan amount and term mix** (235,629 loans in total [gsql-20261211T041623Z-36f980])
- 36 months: 162,570 loans, about 69.0% [gsql-20261211T041623Z-160d16].
- 60 months: 73,059 loans, about 31.0% [gsql-20261211T041623Z-160d16].
- The shares sum to 100% (68.99% and 31.01%) [gpython-20261211T041633Z-7b211f]. They were calculated from the two counts.

**Default rate by term** (all figures in the table are from [gsql-20261211T041623Z-160d16])

| Term | Total loans | Finished loans | Defaulted | Default rate (finished) | Median loan |
|---|---|---|---|---|---|
| 36 months | 162,570 | 162,570 | 22,315 | 13.73% | $10,000 |
| 60 months | 73,059 | 60,533 | 18,847 | 31.14% | $19,000 |

**Comparison** [gpython-20261211T041633Z-7b211f]
- The 60-month rate is 17.41 percentage points higher (95% CI about ±0.41 pp).
- The relative ratio is 2.27×.
- The two-proportion z-test gives z = 94.26 and p < 1e-300 (the code printed 0.0), so the difference is highly significant.

**Caveats**
- 12,526 60-month loans were still running and had no final outcome. They are excluded from the denominator and not counted as defaults [gsql-20261211T041623Z-160d16]. No 36-month loans were still running.
- If all of those loans defaulted, the 60-month rate would be 42.94% [gpython-20261211T041633Z-7b211f]. The true gap is therefore probably wider than 17.41 pp.
- The terms are not like-for-like. The 60-month median loan is $19,000, against $10,000 for 36-month [gsql-20261211T041623Z-160d16].