# 01 · How much light arrives?

A home loses service after another splitter goes into the line. A fiber is a thin strand of glass that carries light. A passive splitter shares incoming light across several paths without a power supply. Each path gets less light. The receiver needs enough light to tell one signal from another.

A decibel (dB) describes a ratio. A loss of about 3 dB leaves roughly half the power. A reading in dBm compares power with one milliwatt. Zero dBm means one milliwatt. A negative reading still means some light arrived.

```text
light source → fiber → splitter → home receiver
```

## Follow one example

Start at +2 dBm. The fiber loses 4 dB and the splitter loses 10 dB. The receiver gets 2 − 4 − 10 = −12 dBm. Our fictional receiver needs at least −20 dBm. That leaves 8 dB to spare. Another 9 dB of loss would leave −21 dBm. Real receivers also have an upper limit. This exercise checks only the lower limit.

## Make a prediction

Which is stronger, −12 or −21 dBm? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-01-fundamentals/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Add 3 dB of loss. Predict the change in the amount left.

> **[Grad / Honors Extension]** Two paths share one light source. Explain why adding their readings in dBm gives the wrong total. Try two equal shares of half a milliwatt.
