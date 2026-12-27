# Setup — Reliable Subprocesses and Event Loops

You need **Python 3.9 or newer** and a terminal. Nothing has to be installed with `pip`, and nothing needs administrator rights.

| System | What to do |
| :--- | :--- |
| **Linux** | Python 3 is nearly always there already |
| **macOS** | Install Python 3 from python.org or with `brew install python`, if `python3 --version` doesn't answer |
| **Windows** | Use **WSL2** (a Linux inside Windows, see [Foundations 01](../../../foundations/01-environment-setup.md)). The lab doesn't run in plain Windows, and the reasons are part of the topic: see the [blueprint, part 4](../reference/hardware-blueprint.md#4-linux-macos-and-windows) |

## Check

Run this in the folder of this course:

```bash
python3 --version && cd labs/lab-01-ask-without-freezing && python3 watch.py starter good
```

**Expected output** (the number of dots may differ):

```text
Python 3.12.15
.........
screen shows : 42% used
asking took  : 0.0 s (the limit for one question is 1 s)
longest pause: 0.1 s
```

## Tested With

Linux with Python 3.9, 3.11, 3.12, 3.13 and 3.14. The lab uses only functions that macOS has too, but **it has not been run on macOS yet**.

## Is It Safe?

Yes. The lab starts only its own small Python programs, and each of them ends by itself after 5 seconds at most. The one time you use `kill`, it is sent to a process group that your own program has made.
