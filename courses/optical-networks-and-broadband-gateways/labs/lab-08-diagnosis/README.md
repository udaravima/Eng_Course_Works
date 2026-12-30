# Find the first failed check

[Setup](../../setup/README.md) · [Lesson](../../modules/08-diagnosis/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(home, outside, lookup)` with your own code. Return the first area to check in order of home, outside, name and page.
3. Run it again. For `(True, True, False)` expect `name`. For `(False, False, False)` expect `home`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. Check the local connection first. A broken local connection can explain all three failures.

## Break and fix

Make your function always return `'name'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Use the same outside result on two laptops. Change only the home result.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Add an unknown result for skipped checks. Decide when to repeat a test instead of naming a cause.
