**24-month default rate by grade, loans issued in 2016**

I used the 24-month default label (default_24m). It equals 1 if a loan was Charged Off or Defaulted within 24 months of issue. Timing uses last payment date plus an assumed 4-month lag. No groups were dropped [gsql-20261212T101136Z-687b78].

| Grade | Loans | 24-month default rate |
|---|---|---|
| A | 70,379 | 3.37% |
| B | 132,737 | 7.68% |
| C | 129,661 | 13.03% |
| D | 57,746 | 19.85% |
| E | 25,081 | 26.10% |
| F | 9,077 | 34.11% |
| G | 2,485 | 39.44% |

All figures in the table are from [gsql-20261212T101136Z-687b78].

The default rate rises steadily from grade A to grade G.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.