# When a reading expires

A printer grants 100 pages per week. An app checks the counter every five minutes. A reset starts a new allowance period. Another person might print before the next check. What can the app promise in that gap?

```text
09:59             10:00              10:04
99 pages used --> reset --> unknown --> 8 pages used
```

At 10:00 the previous reading is only a minute old. It describes a different week. The app should wait before suggesting a print job.

## Try it

Use the [course setup](../../setup/README.md) and open a terminal in this lab folder. Python alone runs the simulated clock. No printer or network is needed.

1. Run `python3 starter/plan.py`. Expect “Check four days”. Python uses `None` for a missing answer. A zero would mean the app knows there are no pages to spend.
2. Edit the function in [the starter](starter/plan.py). All times are seconds on the same clock. Return `None` if the sample is in the future, more than 900 seconds old or the current time has reached or passed the reset. The app allows three missed five-minute checks. Exactly 900 seconds is still valid.
3. Subtract used pages and the reserve (pages set aside for later) from 100. Use `max(0, result)` to prevent a negative answer. With 40 used and 20 saved, 40 remain available.
4. Divide those 40 pages by the days left. One day has 86,400 seconds. Use at least one day as the divisor so the last hour cannot turn 40 pages into 960. With four days left the daily target is 10. This target can be fractional, so round down before printing whole pages.
5. Run the starter again. Expect “Six checks passed”. If “exact reset” fails, inspect the equality case. Compare your work with [the solution](solution/plan.py) and run `python3 solution/plan.py`. Its first guard rejects readings before division, so no expired number reaches the planner.

Try the [Break & Fix drill](../../case-studies/cs-02-reset-gap.md).

## Tinker & Explore

> **[Hardware / Hobbyist Track]** Change the check interval to ten minutes on paper. What age would three missed checks allow? Add a test exactly at that age. Try changing the simulated counter to a battery charge that never resets on a schedule. Which rule would you drop?

> **[Grad / Honors Extension]** Two samples report 20 and 32 pages used six hours apart. The average is two pages per hour. Construct two different printing schedules that fit both samples. Explain why extending the average into tomorrow can mislead. Repeat with a reset between samples and explain why even the average becomes uncertain.
