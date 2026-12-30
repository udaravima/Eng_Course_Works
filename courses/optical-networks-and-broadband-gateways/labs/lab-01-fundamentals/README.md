# How much light arrives?

[Setup](../../setup/README.md) · [Lesson](../../modules/01-fundamentals/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(source, losses, minimum)` with your own code. Return the amount left above the minimum in dB. Use sum(losses) to add the losses.
3. Run it again. For `(2, [4, 10], -20)` expect `8`. For `(2, [4, 10, 9], -20)` expect `-1`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. −12 dBm is stronger. Subtract the minimum reading from the received reading to find how much loss you can still afford.

## Break and fix

Make your function always return `8`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Add 3 dB of loss. Predict the change in the amount left.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Two paths share one light source. Explain why adding their readings in dBm gives the wrong total. Try two equal shares of half a milliwatt.
