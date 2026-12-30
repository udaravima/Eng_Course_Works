# Break & Fix — A recommendation beside a blank meter

A desktop meter showed a dash after a reset. Its advice still picked the same tool. A slow command seemed to explain the mismatch. Replaying one saved reading with a fixed clock reproduced it without starting any command.

The short allowance was 99% used before its reset. Five seconds after reset the display discarded that reading. The weekly reading still showed 56% free. The advice code treated an expired short reading as proof of room. The display and advice therefore disagreed about what the same evidence meant.

```text
expired reading --> unknown --> wait for new reading --> compare allowances
```

In a **copy** of the [lab solution](../labs/lab-02-reset-boundaries/solution/plan.py), change `now >= reset` to `now > reset`. Run `python3 plan.py` in the copy's folder. At the exact reset the program offers 40 pages. The check expects `None`. Restore the equality test and run again. All six checks should pass. This smaller example shows how a single boundary decision lets an old number reach a recommendation.
