# 03 · Why a gateway waits to join

A gateway sees light but cannot send normal traffic yet. It needs to join the shared line. Registration lets the provider identify it. Ranging measures the travel time so the provider can line up turns from homes at different distances.

A state is a name for the current step. In a common GPON startup path, O1 means starting, O2 means waiting, O3 means identifying the unit, O4 means measuring timing and O5 means normal operation on the optical link.

```text
O1 → O2 → O3 → O4 → O5 → check the service separately
```

## Follow one example

A log is a list of events. At 0 seconds it shows O2, at 2 seconds O3 and at 4 seconds O4. At 15 seconds it still shows O4. That tells us where progress stopped. It cannot tell us whether the cause was a missed message or a timing problem. Our exercise reads the last reported state, even if the gateway went backwards.

## Make a prediction

Does an earlier O5 prove the link is still up? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-03-registration/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Append O2 to a successful run and predict the next check.

> **[Grad / Honors Extension]** Add a time to each observation. Compare two rules for deciding when a reading is too old to trust.
