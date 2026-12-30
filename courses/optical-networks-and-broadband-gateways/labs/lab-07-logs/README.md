# Read a service log in order

[Setup](../../setup/README.md) · [Lesson](../../modules/07-logs/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(rows, name)` with your own code. Read each row as seconds, service name and event. Return the newest matching event or unknown. Times are unique within this run.
3. Run it again. For `([(8, 'address', 'stop'), (2, 'address', 'start'), (9, 'radio', 'warn')], 'address')` expect `stop`. For `([], 'address')` expect `unknown`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. The stop is newer. Compare the times for the same service. A missing entry leaves the state unknown.

## Break and fix

Make your function always return `'stop'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Add a start at second 10 and check the result.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Mix two restarts in one file. Add a run number and show why sorting by seconds alone can give the wrong answer.
