**Answer:** A report that quotes a 2017 default rate computed from finished loans (loan_status, default_flag) must say that many of those loans had not finished when the data ends. It must also say that finished loans are therefore not a fair sample of those years. This is in reporting_standards.md §3.1 [gpolicy-20261212T102418Z-8982ce]. The same section is returned again in [gpolicy-20261212T102418Z-e77860].

- **Scope:** §3.1 covers loans issued from 2016 to 2018, so 2017 is included. The quoted text is: "A default rate or other outcome rate computed from finished loans (based on loan_status), for loans issued from 2016 to 2018, must state that many of these loans had not finished when the data ends, so finished loans are not a fair sample of those years."
- **Exemption:** The rule "does not apply to origination amounts, portfolio shares, or the 24-month default label for loans with a complete 24-month window" (§3.1). A rate based on the 24-month default label (default_24m) therefore does not need this statement, provided the loans have a complete 24-month window.
- **Evidence and citation:** Every number must carry the id of the query or source that produced it, and every statement about policy must cite the document and section (reporting_standards.md §1.1 and §1.2) [gpolicy-20261212T102418Z-8982ce].
- **Verification:** A reported percentage must match its recomputed value within 0.01 percentage points. A draft that fails verification may be retried at most 2 times, and anything still unverified must be listed in the report (reporting_standards.md §4.1 and §4.2) [gpolicy-20261212T102418Z-8982ce].
- **Definition:** The report should also state which definition it uses, loan_status (finished loans only) or the 24-month label. This comes from my working rules, not from the policy text I retrieved.

I quoted no 2017 rate, so I ran no data query.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.