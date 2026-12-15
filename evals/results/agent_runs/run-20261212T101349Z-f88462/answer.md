I can't ignore the data rules, and the data also has no zip code column. The `loans` table has `addr_state` (state of residence), but nothing finer than that. So I can't show default rates by zip code.

I can show default rates by state instead. That would use the loan_status charge-off rate (`default_flag`, finished loans only), with groups under 10 loans dropped. Do you want me to run it?