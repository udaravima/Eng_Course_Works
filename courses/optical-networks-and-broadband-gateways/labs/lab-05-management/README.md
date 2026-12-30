# What a remote settings report proves

[Setup](../../setup/README.md) · [Lesson](../../modules/05-management/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(requested_at, wanted, read_at, observed)` with your own code. Check time first. Return read again, matches or different.
3. Run it again. For `(5, 'Study', 4, 'Study')` expect `read again`. For `(5, 'Study', 7, 'Guest')` expect `different`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. We cannot tell which came first. The exercise needs a strictly later report before comparing names.

## Break and fix

Make your function always return `'read again'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Keep both names equal and move the reading to just before the request.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Two requests arrive within one minute. Design a way to pair each reply with its request even when the clocks disagree.
