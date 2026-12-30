# 05 · What a remote settings report proves

A support screen says a setting changed. The home gateway still shows the old value. TR-069 is a specification for managing equipment at a customer site. It describes CWMP, the set of messages the gateway and a management server exchange. A server is a program that answers requests. The gateway can start a conversation with an Inform message to report an event.

A request records what someone wanted. A later reading tells you what the gateway reported. Keep the time of both. OMCI handles the optical unit. CWMP can handle home settings such as a Wi-Fi network name.

```text
request → gateway processes it → read the setting again → compare
```

## Follow one example

At minute 5 we ask for a network named Study. A report from minute 4 already says Study. It is too old to check this change. At minute 7 a new report says Guest. We now have evidence of a mismatch. Even a matching report cannot prove that a phone connected.

## Make a prediction

What if both records show minute 5? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-05-management/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Keep both names equal and move the reading to just before the request.

> **[Grad / Honors Extension]** Two requests arrive within one minute. Design a way to pair each reply with its request even when the clocks disagree.
