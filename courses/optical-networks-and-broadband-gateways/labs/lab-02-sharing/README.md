# How homes share a fiber

[Setup](../../setup/README.md) · [Lesson](../../modules/02-sharing/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(a_start, a_length, b_start, b_length)` with your own code. Return the overlap in microseconds. Use max for the larger value and min for the smaller one.
3. Run it again. For `(2, 5, 6, 4)` expect `1`. For `(2, 5, 7, 4)` expect `0`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. Zero. The shared part starts at the later start and ends at the earlier end. A gap counts as zero overlap.

## Break and fix

Make your function always return `1`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Move B one microsecond earlier. Draw the two turns again.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Add a required quiet gap of two microseconds. Find a pair that passes the overlap check but fails the gap check.
