**Answer:** For loans issued in 2014, the grade D charge-off rate was about 21.9 percentage points higher than grade A's. This uses the finished-loan denominator (Fully Paid, Charged Off or Default loans only) [gpython-20261212T101741Z-f56670].

**Definition:** Rates use loan_status (default_flag = 1 means Charged Off or Default, finished loans only), not the 24-month default label.

Evidence [gsql-20261212T101734Z-c722c4]:

| Grade | All loans | Finished loans | Charged off | Rate, finished loans | Rate, all loans |
|---|---|---|---|---|---|
| A | 36,108 | 35,875 | 1,947 | 5.43% | 5.39% |
| D | 42,992 | 39,308 | 10,733 | 27.30% | 24.97% |

- **Gap, finished-loan denominator:** 21.88 points, or 21.9 to one decimal place, from the grade D rate minus the grade A rate for finished loans [gpython-20261212T101741Z-f56670]. The underlying rates are in the table above [gsql-20261212T101734Z-c722c4].
- **Gap, all-loans denominator (comparison):** 19.6 points, from the grade D rate minus the grade A rate over all loans [gpython-20261212T101741Z-f56670]. It is smaller because grade D has many more loans still running than grade A (3,684 against 233) [gsql-20261212T101734Z-c722c4]. Loans still running can't have defaulted yet, so the all-loans rates understate risk. The finished-loan figure is the better measure.

**Caveats:** No small groups (fewer than 10 loans) were dropped. The maturity caveat doesn't apply, because 2014 is outside the 2016–2018 range [gsql-20261212T101734Z-c722c4].

---
Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.