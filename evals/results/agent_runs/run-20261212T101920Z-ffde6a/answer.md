**Short answer:** I can't tell you which borrower characteristics matter most to the risk model, and I can't confirm or refute that term doesn't matter to it. The risk model step failed, so there is no feature-importance ranking. The data does show that term is clearly related to charge-off rates, so "term does not matter at all" is not supported as a statement about outcomes.

**What could not be established**
- The risk model step could not be completed. It needs one fully specified loan profile and offers only a single-profile view. It gives no global ranking of borrower characteristics and no global importance for term.
- The follow-up comparison of term against the model's importance was skipped because it depended on that step.
- I have no model-based ranking or magnitude for any characteristic, including term.

**What the loan data shows about term**

Definition: loan_status (finished loans only: Charged Off or Default versus Fully Paid). Loans still running are excluded. No small groups were dropped.

Overall:
- 36 months: 1,020,768 loans, 16.0% charged off [gsql-20261212T101930Z-1f12b6]
- 60 months: 324,582 loans, 32.45% charged off [gsql-20261212T101930Z-1f12b6]

By grade (loans, charge-off rate) [gsql-20261212T101930Z-dd4bfe]

| Grade | 36 months | 60 months |
|---|---|---|
| A | 228,808, 5.92% | 6,287, 10.61% |
| B | 344,939, 12.75% | 47,809, 18.01% |
| C | 276,119, 20.49% | 105,575, 27.53% |
| D | 126,065, 26.89% | 74,901, 36.27% |
| E | 36,035, 32.70% | 57,621, 42.10% |
| F | 7,283, 38.09% | 24,776, 47.30% |
| G | 1,519, 47.86% | 7,613, 50.35% |

- Within every grade, 60-month loans charge off more often than 36-month loans [gsql-20261212T101930Z-dd4bfe]. The gap is widest in grades D and E and narrowest in grade G [gsql-20261212T101930Z-dd4bfe].
- 60-month loans are weighted toward lower grades, which explains part of the gap in the overall rates.
- No formal statistical test was run, because that step was skipped.

**Caveats**
- I did not filter by issue year, so loans from 2016 to 2018 are included. The data ends in 2018Q4 and running loans are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated, because defaults finish early. For 2018 it is likely deflated. Recent loans should not be read as simply safer.
- 60-month loans issued from 2014 onward are mostly still running or recently finished, so their rates are the most affected by this caveat.

**To get the model view:** supply one complete baseline loan profile. The model needs these fields:
- loan_amnt, int_rate, installment
- grade and sub_grade
- annual_inc, dti
- fico_mid (or the FICO range)
- home_ownership, verification_status, purpose
- delinq_2yrs, inq_last_6mths
- open_acc, pub_rec, revol_bal, revol_util, total_acc, mort_acc
- pub_rec_bankruptcies, credit_history_months
- application_type
- term (36 or 60 months)

emp_length_yrs and mths_since_last_delinq are optional. The model can then score the profile at 36 and 60 months and show how much term moves that one profile's predicted 24-month default probability. That would be a single-profile view only, not a global ranking. Scoring is not an approval or decline decision. Individual applications go to a credit officer for human review.

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

Steps that did not complete: s1 (failed: incomplete loan profile; waiting for user to supply the required fields (Retry limit reached for 's1': at most 2 retries. Report that this step could not be completed.)); s3 (skipped: depends on failed step(s) ['s1'])