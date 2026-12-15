# Model Governance Policy

Effective date: 1 December 2026
Version: 1

> Fictional policy written for the LoanLens project. It is not LendingClub's policy.

## 1. Scope

This policy sets when the credit risk model must be revalidated and who may change it.

## 2. Predicted versus actual test

2.1 The test is measured only on loans that have a complete 24-month window, using the 24-month default label: a loan counts as a default if it was Charged Off or in Default within 24 months of issue. Default timing is taken as the last payment month plus 4 months, which is an assumption because the charge-off date is not recorded.

2.2 The gap is the difference between the mean predicted default rate and the actual default rate, divided by the actual default rate.

2.3 The model must be revalidated if the gap is more than **20%** of the actual rate, in either direction.

2.4 The model's own caveat applies whenever this test or the model's probabilities are reported: the probabilities are chances of default within 24 months of issue, not over the life of the loan; for loans issued around 2016 they ran about a quarter below what actually happened; the ranking from safest to riskiest is reliable.

## 3. Ranking test

3.1 The model must be revalidated if ROC-AUC, measured on loans with a complete 24-month window, falls below **0.68**.

3.2 A ROC-AUC above **0.90** is treated as data leakage. The model must not be used until the cause is found.

## 4. Data drift test

4.1 A population stability index (PSI) above **0.10** on any model feature is reported as a warning.

4.2 The model must be revalidated if PSI on any model feature exceeds **0.25**.

4.3 Where loans do not yet have a complete 24-month window, only the data drift test applies, and the report must say that no label exists yet.

## 5. Review cycle

5.1 The model is reviewed at least every **12 months**, even if no test has failed.

## 6. Changing the model

6.1 No model is replaced without approval from a named human approver.
