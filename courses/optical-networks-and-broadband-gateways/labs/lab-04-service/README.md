# How a service reaches a home port

[Setup](../../setup/README.md) · [Lesson](../../modules/04-service/lesson.md)

Open a terminal in this lab folder. Each row in `examples` pairs the inputs, in order, with the answer to expect. Python uses `True` for yes and `False` for no.

1. Run `python3 starter/test_lab.py`. Look for `Start here`.
2. Open that file. Replace `return None` inside `check(port, label)` with your own code. Return internet or voice for the two pairs in the lesson. Return unmapped for all other pairs.
3. Run it again. For `(1, 20)` expect `internet`. For `(2, 20)` expect `unmapped`. Check for `All examples passed`.
4. Run `python3 solution/test_lab.py` and compare how you reached the answer. No. O5 describes the optical link. Look up both the socket and label in the service map.

## Break and fix

Make your function always return `'internet'`. The second example should stop with `AssertionError`. Read the input that failed. Put your rule back and check every row again.

## Tinker & Explore

- Keep the label fixed and change only the socket.
- Add a row that could catch a wrong answer even if the first two rows pass.

> **[Grad / Honors Extension]** Compare the requested map with the observed map. Report missing pairs separately from pairs that lead to the wrong service.
