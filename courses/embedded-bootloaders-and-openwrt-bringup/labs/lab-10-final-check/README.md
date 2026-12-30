# Final project — prove which system works

[Setup](../../setup/README.md) · [Lesson](../../modules/10-final-check/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(cold, version, wired, copied)` with your own code. Return the first missing check in order of restart, version, wire and radio data. Return checks passed if all pass.
3. Run it again. For `(True, 'A', True, True)` expect `version`. For `(True, 'B', False, True)` expect `wire`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. No. Matching bytes cannot measure coverage. A separate test would need signal and traffic readings at several locations.

## Break and fix

Make your function always return `'version'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Keep the wired result successful and change only the running version.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Report every failed check alongside the first one. Explain which later observations could be misleading when the wrong version ran.
