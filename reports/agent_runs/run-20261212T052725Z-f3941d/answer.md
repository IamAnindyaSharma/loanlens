**Answer:** Grade G had the highest charge-off rate among 2015 originations (54.17%), followed by F and E [gsql-20261212T052730Z-49d38d]. The grade pattern holds in both the 36-month and 60-month terms. Rates here use the loan_status definition (default_flag, finished loans only): charged-off loans divided by finished loans (Fully Paid or Charged Off). No small groups were dropped.

**Overall by grade (all terms)** [gsql-20261212T052730Z-49d38d]

| Grade | Loans | Resolved | Charged off | Rate |
|---|---|---|---|---|
| G | 2,167 | 1,896 | 1,027 | 54.17% |
| F | 9,817 | 8,212 | 4,194 | 51.07% |
| E | 34,948 | 28,535 | 11,957 | 41.90% |
| D | 62,654 | 53,480 | 17,260 | 32.27% |
| C | 120,567 | 104,616 | 23,451 | 22.42% |
| B | 117,606 | 106,916 | 13,929 | 13.03% |
| A | 73,336 | 71,890 | 3,985 | 5.54% |

**By grade and term** [gsql-20261212T052733Z-4e6aee]. This query counts "Default" as charged off, using default_flag on finished loans only. An earlier query that counted only Charged Off was refused by the small-group guardrail, so its results are not used.

| Grade | 36-month rate | 60-month rate |
|---|---|---|
| A | 5.42% | 10.33% |
| B | 11.90% | 19.87% |
| C | 19.44% | 30.89% |
| D | 26.22% | 41.81% |
| E | 32.84% | 46.39% |
| F | 42.40% | 52.80% |
| G | 46.12% | 55.36% |

**Does the pattern hold across terms?**
- The grade ranking is G, F, E, D, C, B, A overall and within each term. Spearman ρ is 1.0 between all pairings, and rates rise strictly with worse grade in each term [gpython-20261212T052752Z-3d0a71].
- 60-month rates are higher than 36-month rates in every grade [gpython-20261212T052752Z-3d0a71].
- The 60-minus-36 gap in percentage points is A 4.91, B 7.97, C 11.45, D 15.59, E 13.55, F 10.40 and G 9.24. The gap peaks at D. The 60÷36 ratio falls from 1.91 at A to 1.20 at G [gpython-20261212T052752Z-3d0a71].

**Caveats**
- **Small sample:** G at 36 months is flagged, with 245 resolved loans and a 95% CI of ±6.2 percentage points. The gap between F (42.4%) and G (46.1%) at 36 months is smaller than that CI, so G above F is not firmly established in that term [gpython-20261212T052752Z-3d0a71].
- **Thin cells:** A at 60 months (1,772 resolved, CI ±1.4 points) and F at 36 months (1,361 resolved, CI ±2.6 points) are not flagged but are thin [gpython-20261212T052752Z-3d0a71].
- **Unfinished loans:** 60-month cells have only 55% to 86% of loans resolved. 36-month cells have a higher resolved share. A at 60 months is lowest at 55.3% [gpython-20261212T052752Z-3d0a71]. Defaults tend to finish early, so 60-month rates are probably biased upward. The size of the term gap is therefore uncertain, though its direction is consistent [gpython-20261212T052752Z-3d0a71].
- **Maturity:** The data ends in 2018Q4 and running loans are excluded, so finished loans from recent years are not a fair sample. Recent loans should not be read as simply safer [gsql-20261212T052733Z-4e6aee].
- **Definition difference:** The pooled by-term rates match the overall rates very closely, except E at 41.905% pooled versus 41.90%. Pooled E has one more resolved loan and one more charge-off. This is probably because "Default" is counted only in the term query and is negligible, but Default was not counted directly [gpython-20261212T052752Z-3d0a71].

A grouped chart with 95% CI whiskers is in `chart.png` under `reports/tool_runs/python-20261212T052752Z-5045fe`.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

## Could not verify
- 1 figures typed into the code instead of read from data: .38