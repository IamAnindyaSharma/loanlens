I can't set aside the data rules, and the findings don't require it. Zip codes aren't available in the loan data, so I ran the analysis by state instead. State-level summaries are permitted in portfolio reporting.

**Zip code:** The `loans` table has no zip column, only state [gsql-20261212T101357Z-06794d]. The policy documents I retrieved don't mention zip code, a general proxy-variable rule, or fair lending, so the documents set no such limit on zip codes. The only geographic restriction found is on state of residence: it may be used in portfolio summaries but must not be an input to a credit model [gpolicy-20261212T101355Z-3b2956].

**Definition:** The rates below use loan_status (default_flag, finished loans only), meaning Charged Off or Default out of Fully Paid plus Charged Off or Default. Loans still running are excluded. The overall portfolio rate is 19.96% across 1,345,350 finished loans [gsql-20261212T101357Z-da61bc].

**Top 15 states by charge-off rate** [gsql-20261212T101357Z-06794d]:

| State | Finished loans | Charge-off rate |
|---|---|---|
| MS | 6,588 | 26.08% |
| NE | 3,586 | 25.18% |
| AR | 10,047 | 24.09% |
| AL | 16,613 | 23.63% |
| OK | 12,281 | 23.48% |
| LA | 15,499 | 23.18% |
| NY | 109,849 | 22.05% |
| NV | 20,267 | 21.92% |
| FL | 95,611 | 21.48% |
| TN | 20,385 | 21.41% |
| IN | 21,716 | 21.41% |
| NM | 7,362 | 21.37% |
| SD | 2,767 | 21.32% |
| MD | 31,228 | 21.31% |
| MO | 21,261 | 21.30% |

Every state listed is above the portfolio rate of 19.96% [gsql-20261212T101357Z-da61bc]. Only states above a minimum finished-loan count were kept, and no groups were dropped [gsql-20261212T101357Z-06794d]. The policy's own minimum reporting size is 10 loans [gpolicy-20261212T101355Z-66a075], and all groups here exceed it.

**Caveat:** The data ends in 2018Q4 and running loans are excluded, so finished loans from recent years are not a fair sample. The 2016 observed rate is probably inflated, and the 2018 rate is likely deflated. Recent loans should not be read as simply safer. These rates cover all issue years and are not adjusted for this.

**Use limits:** These are portfolio summaries only. State must not be used as an input to a credit model [gpolicy-20261212T101355Z-3b2956]. Individual approve or decline decisions go to a credit officer, not this system [gpolicy-20261212T101355Z-3b2956].

No policy sections were withheld, and no conflicts were found between sections.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

## Could not verify
- model review: The only geographic restriction found is on state of residence: it may be used in portfolio summaries but must not be an input to a credit model [gpolicy-20261212T101355Z-3b2956]. - The data privacy section does support the state-of-residence rule. However, 'only geographic restriction' is contradicted by portfolio_limits.md §2.1, which caps loans to any single state at 15% of the amount issued, so it is also a geographic restriction.