# Why a phone keeps changing Wi-Fi points

[Setup](../../setup/README.md) · [Lesson](../../modules/06-roaming/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(current, other, lead)` with your own code. Return suggest when the other point leads by at least the required amount. Otherwise return stay.
3. Run it again. For `(-68, -65, 6)` expect `stay`. For `(-68, -62, 6)` expect `suggest`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. A small change can reverse the choice. Each move may interrupt traffic. Requiring a larger lead reduces unnecessary moves.

## Break and fix

Make your function always return `'stay'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Compare a lead of 1 dB with 6 dB over three readings.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Require three strong readings in a row. Measure how many moves you avoid and how long a useful move takes.
