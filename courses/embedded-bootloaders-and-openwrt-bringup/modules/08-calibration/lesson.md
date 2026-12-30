# 08 · Why a Wi-Fi driver needs factory measurements

A radio appears in Linux but its signal is poor. Even two radios of the same design can behave slightly differently. A factory measures the difference and saves correction values. This is calibration. A driver can load successfully even if those values are missing or wrong.

Flash is storage that keeps its contents without power. A partition is a named region of that storage. Erasing a partition can leave every byte at 255. A byte is a number from 0 to 255. Our example checks a tiny copy in memory. It never reads or writes a device.

```text
copy of factory data → check size → look for erased bytes → compare with saved copy
```

## Follow one example

Expect four bytes [2, 8, 4, 1]. A read of [255, 255, 255, 255] has the right size but looks erased. A read of [2, 8, 4, 9] has one changed byte. Neither is a match. The saved copy must come from the same unit and be known to be good.

## Make a prediction

Does one byte of 255 mean the whole region was erased? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-08-calibration/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Use one 255 in both copies and compare with four values of 255.

> **[Grad / Honors Extension]** Two reads match but both came from the wrong region. Design a check that tests the region as well as the bytes.
