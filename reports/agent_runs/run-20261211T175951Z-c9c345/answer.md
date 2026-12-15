# 2015 charge-off rates by grade, and whether any exceed a policy limit

**Grades G and F had the highest 2015 charge-off rates, followed by E** (see table below) [gsql-20261211T180000Z-81c358]. **No grade can be flagged as above a limit, because the policy documents set no charge-off or loss-rate limit**, either overall or by grade [gpolicy-20261211T175958Z-626d9c]. No substitute limit has been applied.

## 2015 charge-off rate by grade

**Definition:** The rate uses loan_status (default_flag, finished loans only). It is Charged Off ÷ (Fully Paid + Charged Off). Loans with status "Default" are not counted as charged off, and loans still running are excluded.

[gsql-20261211T180000Z-81c358]
| Grade | Loans | Charged off | Finished | Charge-off rate |
|---|---|---|---|---|
| G | 2,167 | 1,027 | 1,896 | 54.17% |
| F | 9,817 | 4,194 | 8,212 | 51.07% |
| E | 34,948 | 11,957 | 28,535 | 41.90% |
| D | 62,654 | 17,260 | 53,480 | 32.27% |
| C | 120,567 | 23,451 | 104,616 | 22.42% |
| B | 117,606 | 13,929 | 106,916 | 13.03% |
| A | 73,336 | 3,985 | 71,890 | 5.54% |

- The rate rises steadily as grade worsens.
- The ranking was cross-checked against the SQL results and matches [gpython-20261211T180007Z-1cf6fd].
- No groups were dropped for having fewer than 10 loans.

## Policy position

Three searches covering 15 sections found no charge-off or loss-rate threshold. No section was withheld. The nearest rules are not rate limits and should not be read as one:

- **Grade E share of amount issued:** capped at 5% (portfolio_limits.md §4.1) [gpolicy-20261211T175958Z-626d9c]. This caps Grade E's share of issuance, not its charge-off rate. Comparing Grade E's charge-off rate to this cap would compare two different measures.
- **Charge-off timing for individual loans:** review at 120 days late, and charge-off no later than 150 days after the first missed payment (collections_policy.md §5.1–5.2) [gpolicy-20261211T175958Z-c638c5].
- **Model revalidation:** required if the gap between predicted and actual default rate is more than 20% of the actual rate (model_governance.md §2.3) [gpolicy-20261211T175958Z-c638c5].
- **Early warning and limit reporting:** an early warning when a portfolio measure reaches 90% of its limit, and a measure that exceeds its limit must be reported to the credit risk committee within 5 business days (portfolio_limits.md §5.1–5.2) [gpolicy-20261211T175959Z-5035ed]. These apply only to limits that exist, and none of those is a charge-off limit.
- **Year-on-year reporting:** a change of more than 10% in a portfolio measure from one issue year to the next must be explained in the report (reporting_standards.md §6.1) [gpolicy-20261211T175958Z-626d9c].

## Caveats

- **Definition mismatch:** The policy treats charge-off as a timing rule for individual loans. The data measures a status-based rate. The policy does not say how loans that are late but not yet charged off should be counted.
- **Maturity:** The data ends in 2018Q4 and loans still running are excluded. The loan counts include running loans, so they exceed the finished counts. Finished loans from recent issue years are therefore not a fair sample.
- **Open item:** It is not established whether a charge-off limit exists outside the documents searched. If one is supplied, the grades can be checked against it.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.