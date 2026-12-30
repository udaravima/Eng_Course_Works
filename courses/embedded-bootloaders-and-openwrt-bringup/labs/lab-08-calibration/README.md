# Why a Wi-Fi driver needs factory measurements

[Setup](../../setup/README.md) · [Lesson](../../modules/08-calibration/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(data, saved)` with your own code. Return size for an empty reference or a length mismatch. Then check for erased, match or changed in that order.
3. Run it again. For `([255, 255, 255, 255], [2, 8, 4, 1])` expect `erased`. For `([2, 8, 4, 1], [2, 8, 4, 1])` expect `match`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. No. A single 255 may be valid. The exercise flags a whole block of 255 as suspicious. A match only confirms equality with the reference.

## Break and fix

Make your function always return `'erased'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Use one 255 in both copies and compare with four values of 255.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Two reads match but both came from the wrong region. Design a check that tests the region as well as the bytes.
