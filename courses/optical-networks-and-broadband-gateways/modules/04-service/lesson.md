# 04 · How a service reaches a home port

The optical link is ready, yet a wired laptop gets no service. Provisioning means setting up the path the service will use. OMCI is the management and control interface for an optical network unit. It lets the provider describe and check parts of that path on the home unit.

An Ethernet frame is one block of data on a wired network. A tag is a small label on a frame. A virtual local area network (VLAN) uses a number to keep groups of traffic apart. Our model pairs a home socket with a service label. Real equipment can also add or remove labels.

```text
home socket → rule for this socket and label → provider service
```

## Follow one example

The example map contains (1, 20) for internet and (2, 30) for voice. Label 20 arrives at socket 2. The number exists elsewhere, but that pair has no rule. Counting the number of rules would miss this mistake.

## Make a prediction

Would seeing O5 tell you which socket carries voice? Write down your answer and one observation that could change your mind.

[Run the laptop lab](../../labs/lab-04-service/README.md) · [Check your reasoning](check-yourself.md) · [Course map](../../README.md)

> **[Hardware / Hobbyist Track]** Keep the label fixed and change only the socket.

> **[Grad / Honors Extension]** Compare the requested map with the observed map. Report missing pairs separately from pairs that lead to the wrong service.
