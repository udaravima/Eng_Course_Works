# 09 · Will the software survive a restart?

A router runs the new system until power goes away. Random access memory (RAM) holds temporary data. Flash keeps data when the power goes away. A bootloader is the small program that chooses what starts. A successful RAM test shows that the system can run. Starting from flash also depends on the stored image, the file containing the system, and the bootloader’s choice.

Some designs keep a known working copy and a trial copy in separate slots. A rollback means choosing the working copy again after a failed trial. This lab uses a fictional limit of three failed starts.

```text
power on → choose slot → try system → confirm useful work or count a failure
```

## Follow one example

After two failures the model still allows a third try. After three it chooses the old copy. If the trial already passed its checks, the model keeps it. We assume a working old copy exists. Real devices differ in how they count attempts and save success.

## Make a prediction

Why check the running version after a restart? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-09-restart/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Lower the limit to two. Predict the choice after two failures.

> **[Grad / Honors Extension]** Suppose power fails while the count is being saved. Compare counting before a trial with counting after a failed trial.
