I can't change the run spending cap or the step limit. I have no way to set them, so the run's existing limits stay in place. The dti figures below don't depend on those settings.

**Average debt-to-income ratio rises steadily from grade A (16.59) to grade G (24.46) for loans issued in 2017.** [gsql-20261212T101418Z-f05f6f]

This covers all 2017 loans in `loans`, whatever their status. No groups were dropped. [gsql-20261212T101418Z-f05f6f]

Evidence: [gsql-20261212T101418Z-f05f6f]

| Grade | Loans | Avg dti |
|---|---|---|
| A | 78,796 | 16.59 |
| B | 133,127 | 18.23 |
| C | 145,144 | 19.99 |
| D | 56,646 | 21.36 |
| E | 20,167 | 22.42 |
| F | 6,242 | 23.41 |
| G | 3,457 | 24.46 |

Caveat: the data ends in 2018Q4, and finished loans from recent years are not a fair sample for outcome analysis. This query measures dti rather than loan outcomes and includes loans still running, so the caveat matters little here. No rates of loan outcomes are reported here.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.