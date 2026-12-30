# 07 · Why a wired port can light up and still pass no data

A cable light comes on but a laptop cannot reach the router. Ethernet is the system used to send blocks of data called frames over this cable. A switch chooses which sockets can receive a frame. A virtual local area network (VLAN) groups sockets by a number. A tag carries that number on a frame.

An ordinary laptop may send a frame without a tag. The switch then uses the incoming port’s default group. Our example checks whether the outgoing port belongs to that group. Real switches also check which device should receive the frame.

```text
laptop → default group 10 → switch → router port allows groups 10 and 30
```

## Follow one example

A frame without a tag enters group 10. The router port accepts 10 and 30, so the frame passes this check. Change the default to 20 and the frame fails. The electrical link stays up. In the model, None means no tag. We assume the incoming port accepts any tag in the examples.

## Make a prediction

What happens if a frame already carries tag 30? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-07-switch/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Keep the cable and group fixed. Remove group 10 from the outgoing list.

> **[Grad / Honors Extension]** Add a return path with its own default group. Find a case where a request passes but its reply fails.
