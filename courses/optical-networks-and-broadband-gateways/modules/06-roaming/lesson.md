# 06 · Why a phone keeps changing Wi-Fi points

A video pauses as you walk between rooms. An access point is a radio that connects nearby devices to a network. A mesh is a group of points that work together. Roaming means moving a connection between points. Steering means suggesting a move. The phone usually makes the final choice. A band is a range of radio frequencies. A phone can change bands even on the same point.

A rule that always picks the strongest signal may switch back and forth as readings change slightly. We can require a clear lead before suggesting a move.

```text
measure both signals → compare the lead → stay or suggest a move
```

## Follow one example

The current point reads −68 dBm and the other reads −65 dBm. The lead is −65 − (−68) = 3 dB. Our example needs a lead of at least 6 dB. At −62 dBm the second point just qualifies. A stronger signal alone says little about how busy a point is.

## Make a prediction

Why might a 1 dB rule cause more pauses? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-06-roaming/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Compare a lead of 1 dB with 6 dB over three readings.

> **[Grad / Honors Extension]** Require three strong readings in a row. Measure how many moves you avoid and how long a useful move takes.
