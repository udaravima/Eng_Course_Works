# 06 · How Linux finds a chip

Linux starts, but a wired network port never appears. How does Linux know what is on the board? A device tree is a description of the parts and how they connect. A node is one entry in that description. A driver is software that controls a part. The kernel is the part of Linux that runs drivers.

A node can be turned off. An enabled node can name a chip through a field called compatible. A matching driver may still have to wait for a clock, the repeating signal that sets the pace for the chip.

```text
node enabled? → driver knows this chip? → clock ready? → try starting
```

## Follow one example

Two boards use the same chip. One board supplies a clock at startup. The other supplies it 20 milliseconds later. On the second board the first attempt must wait. Changing the chip name cannot make the clock arrive earlier. In Linux a driver can ask to try again later. This is called deferred probing.

## Make a prediction

Does finding the right driver prove the port works? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-06-device-tree/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Keep the driver fixed. Compare the checks at 0 and 20 milliseconds.

> **[Grad / Honors Extension]** Add two parts that each wait for the other. Draw the loop and explain why retrying forever cannot help.
