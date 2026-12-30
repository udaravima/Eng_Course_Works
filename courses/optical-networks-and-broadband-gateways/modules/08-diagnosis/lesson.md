# 08 · Find the first failed check

A browser cannot open a page. Start with a small test that rules out several causes. Can the laptop reach its home gateway? Can it reach a known working destination by its numeric network address? Can it look up the name? The Domain Name System (DNS) turns names into network addresses.

These checks use fictional results. A failed check is a reason to investigate. Some destinations ignore test traffic even when they work.

```text
laptop → home gateway → outside address
                    ↘ name lookup → try the page
```

## Follow one example

At 10 seconds the laptop reaches the gateway. At 12 seconds it reaches the test address. At 15 seconds the name lookup fails. Check the name and the service that answers lookups. Replacing the fiber would leave this evidence unexplained. If all three pass, test the page itself.

## Make a prediction

What if the gateway check fails too? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-08-diagnosis/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Use the same outside result on two laptops. Change only the home result.

> **[Grad / Honors Extension]** Add an unknown result for skipped checks. Decide when to repeat a test instead of naming a cause.
