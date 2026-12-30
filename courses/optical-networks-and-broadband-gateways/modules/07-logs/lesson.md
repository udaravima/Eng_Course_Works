# 07 · Read a service log in order

A screen shows ten warnings and one short line about a program stopping. Which matters? A service is a program that works in the background. Linux is the system that runs it. Each service can write messages into the same log. A warning from a busy service can hide a change in a quiet one.

A timestamp records when something happened. Here we count seconds since one startup. Compare entries from the same run. The count starts again after a restart.

```text
one log → select one service → find its newest entry → check what it did
```

## Follow one example

At second 2 the address service starts. It gives laptops network addresses. At second 8 it stops. A radio warning follows at second 9. Reading only the last line hides the stop. Our model stores just start and stop events for the chosen service, plus unrelated lines. The rows may arrive out of order.

## Make a prediction

If a stop at second 8 arrives before a start at second 2, which wins? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-07-logs/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Add a start at second 10 and check the result.

> **[Grad / Honors Extension]** Mix two restarts in one file. Add a run number and show why sorting by seconds alone can give the wrong answer.
