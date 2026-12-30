# How Linux finds a chip

[Setup](../../setup/README.md) · [Lesson](../../modules/06-device-tree/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(enabled, matches, clock)` with your own code. Return off for a disabled node, no driver for a failed match, then try or wait based on the clock.
3. Run it again. For `(True, True, False)` expect `wait`. For `(True, True, True)` expect `try`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. No. Matching only tells Linux which driver to try. Even after the clock arrives, the driver still has to start the part.

## Break and fix

Make your function always return `'wait'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Keep the driver fixed. Compare the checks at 0 and 20 milliseconds.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Add two parts that each wait for the other. Draw the loop and explain why retrying forever cannot help.
