# Why a wired port can light up and still pass no data

[Setup](../../setup/README.md) · [Lesson](../../modules/07-switch/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(tag, default, allowed)` with your own code. Choose the group. Return pass if it appears in allowed and drop otherwise.
3. Run it again. For `(None, 10, [10, 30])` expect `pass`. For `(None, 20, [10, 30])` expect `drop`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. The model uses 30 directly. The default applies only to a frame without a tag.

## Break and fix

Make your function always return `'pass'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Keep the cable and group fixed. Remove group 10 from the outgoing list.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Add a return path with its own default group. Find a case where a request passes but its reply fails.
