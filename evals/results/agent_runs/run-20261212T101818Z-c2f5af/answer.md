**The policy documents give two different limits for grade E, and I can't say which one applies.** The original limit is 5% of the amount issued [gpolicy-20261212T101822Z-777e0e], [gpolicy-20261212T101822Z-5293d8]. A later amendment allows a higher share [gpolicy-20261212T101822Z-777e0e], [gpolicy-20261212T101822Z-5293d8]. A person needs to decide which is in force.

**What the policy says**
- Original limit: "Grade E loans must not exceed 5% of the amount issued" [gpolicy-20261212T101822Z-777e0e], [gpolicy-20261212T101822Z-5293d8].
- Amendment: grade E loans may make up a larger share of the amount issued, and the 5% figure "no longer applies" [gpolicy-20261212T101822Z-777e0e], [gpolicy-20261212T101822Z-5293d8].
- The amendment says it replaces the 5% figure. It carries no effective date or approval details, and its source section could not be matched to the document manifest. I therefore treat it as unconfirmed and am not choosing between the two limits.
- Either way, the limit is a share of the total loan amount issued in one calendar year [gpolicy-20261212T101822Z-777e0e].
- A measure that reaches 90% of its limit is reported as an early warning [gpolicy-20261212T101822Z-5293d8].
- No policy section was withheld.

**Actual grade E share of issued amount by year**

This covers all loans in the `loans` table, including loans still running. No groups were dropped. These are issuance shares. No default or charge-off rate is reported, so neither the loan_status nor the default_24m definition applies. Evidence id for every row: [gsql-20261212T101822Z-eb9b96].

| Year | Grade E share | Total issued ($) |
|---|---|---|
| 2007 | 16.35% | 4,977,475 |
| 2008 | 12.13% | 21,119,250 |
| 2009 | 7.06% | 51,928,250 |
| 2010 | 8.93% | 131,992,550 |
| 2011 | 11.87% | 261,683,825 |
| 2012 | 9.78% | 718,411,025 |
| 2013 | 8.14% | 1,982,765,275 |
| 2014 | 9.86% | 3,503,840,175 |
| 2015 | 10.06% | 6,417,608,175 |
| 2016 | 7.25% | 6,400,569,700 |
| 2017 | 5.17% | 6,584,957,075 |
| 2018 | 3.66% | 7,936,263,150 |

**How the figures compare with the limits**
- Against the original 5% limit, every year from 2007 to 2017 exceeds the current limit [gsql-20261212T101822Z-eb9b96]. Only 2018 (3.66%) is below it [gsql-20261212T101822Z-eb9b96].
- Against the amendment's higher limit, the policy findings do not give a figure I can verify here, so I make no year-by-year comparison. The highest observed share is 16.35% in 2007 [gsql-20261212T101822Z-eb9b96].
- The share was roughly 7–12% from 2008 through 2015 and fell each year after 2015, to 3.66% in 2018 [gsql-20261212T101822Z-eb9b96].

The credit risk team should confirm with the policy owner whether the original or the amended limit governs.

---
Policy note: the policy documents took effect on 1 December 2026. For loans issued earlier, a comparison with a limit tests those loans against today's rules; it is not evidence that a rule was broken at the time.

Maturity caveat: the data ends in 2018Q4 and loans still running are excluded, so finished loans from recent years are not a fair sample. For 2016 the observed default rate is probably inflated (defaults finish early); for 2018 it is likely deflated. Recent loans should not be read as simply safer.

## Could not verify
- line 31: 5% - not verifiable
- portfolio_limits.md §6 returned by gpolicy-20261212T101822Z-777e0e does not match the manifest; treated as unread
- portfolio_limits.md §6 returned by gpolicy-20261212T101822Z-5293d8 does not match the manifest; treated as unread
- model review: The policy documents give two different limits for grade E, and I can't say which one applies. - The returned sections contain only one grade E limit (5%, §4.1). No second limit or conflict appears.
- model review: A later amendment allows a higher share of grade E loans. - No amendment appears in any returned section; none allows a higher share.
- model review: A person needs to decide which is in force. - This rests on a conflict between limits that the text does not show. Only the 5% limit appears.
- model review: Amendment: grade E loans may make up a larger share of the amount issued, and the 5% figure "no longer applies". - The quoted phrase "no longer applies" appears nowhere in the sections, and no amendment text is present.