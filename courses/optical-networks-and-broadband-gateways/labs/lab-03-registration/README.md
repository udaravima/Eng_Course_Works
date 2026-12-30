# Why a gateway waits to join

[Setup](../../setup/README.md) · [Lesson](../../modules/03-registration/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(history)` with your own code. Return unknown for an empty list. Use history[-1] for the latest state. Return check service at O5 and check link otherwise.
3. Run it again. For `(['O3', 'O4', 'O5'],)` expect `check service`. For `(['O5', 'O2'],)` expect `check link`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. No. Use the newest observation and check how old it is. An empty history gives no evidence.

## Break and fix

Make your function always return `'check service'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Append O2 to a successful run and predict the next check.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Add a time to each observation. Compare two rules for deciding when a reading is too old to trust.
