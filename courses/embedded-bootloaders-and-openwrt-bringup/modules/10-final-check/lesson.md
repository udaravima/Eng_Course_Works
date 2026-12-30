# 10 · Final project — prove which system works

A test report says the router started. A second reader asks which version ran, whether the network worked and whether the result survived a loss of power. A useful report gives a separate observation for each claim. A cold start means starting again after power was off.

OpenWrt is a Linux system for routers. Bringing it up means getting its parts working on a board. For this exercise the goal is a particular version after a cold start, a working wired path and a match with the saved radio data. This narrow test still leaves actual radio performance to check.

```text
cold start → running version → wired test → radio data → report
```

## Follow one example

Trial B runs from RAM at minute 1. At minute 3 the simulated board starts from storage and reports A. Its wired test passes. The first gap is the version. At minute 5 a second simulated run reports B but fails the wired test. Return to the switch lesson before drawing conclusions about the radio.

## Make a prediction

If all four checks pass, can you promise good Wi-Fi coverage? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-10-final-check/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Keep the wired result successful and change only the running version.

> **[Grad / Honors Extension]** Report every failed check alongside the first one. Explain which later observations could be misleading when the wrong version ran.
