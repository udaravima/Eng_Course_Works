# 02 · How homes share a fiber

Two homes send a photo at once. If their light reaches the same receiver at the same time, the signals can mix. GPON means gigabit-capable passive optical network. It shares one fiber across homes. The provider has an optical line terminal (OLT). Each home has an optical network terminal (ONT). A gateway connects the home network to other networks. One box can do both home jobs.

The OLT gives each ONT a turn to send. We call that turn a grant. Upstream means toward the provider. Downstream means toward the homes.

```text
home A ONT ─┐
            splitter → shared fiber → OLT
home B ONT ─┘
```

## Follow one example

Measure arrival times in microseconds, or millionths of a second. A starts at 2 and sends for 5, so A ends at 7. B starts at 6. They overlap for 1 microsecond. Our model counts only overlap. A real schedule also leaves a short quiet gap between senders.

## Make a prediction

If B starts at 7, how much overlap remains? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-02-sharing/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Move B one microsecond earlier. Draw the two turns again.

> **[Grad / Honors Extension]** Add a required quiet gap of two microseconds. Find a pair that passes the overlap check but fails the gap check.
