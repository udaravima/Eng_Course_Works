# Will the software survive a restart?

[Setup](../../setup/README.md) · [Lesson](../../modules/09-restart/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(confirmed, failures, limit)` with your own code. Return keep for a confirmed copy. Otherwise return old at or above the limit and trial below it.
3. Run it again. For `(False, 2, 3)` expect `trial`. For `(False, 3, 3)` expect `old`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. The old copy can start successfully after a failed trial. A working router alone does not tell you which copy ran.

## Break and fix

Make your function always return `'trial'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Lower the limit to two. Predict the choice after two failures.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Suppose power fails while the count is being saved. Compare counting before a trial with counting after a failed trial.
