# 02 — How to Debug Like an Engineer

> **Goal:** Replace random trial-and-error edits with a fast, repeatable scientific debugging loop.

## The Beginner Trap: "Shotgun Debugging"

When a program fails, the natural instinct is to change a line, re-run, change another line, and hope the error disappears. Even when it "works," you do not know *why* it broke or *why* it stopped failing — so the bug returns in a worse form later.

Professional engineers treat debugging as an **experiment**, not a guessing game.

---

## The 5-Step Debugging Loop

```mermaid
flowchart LR
    A["1. Reproduce<br/>(Minimal, Reliable)"] --> B["2. Observe<br/>(Measure, Don't Guess)"]
    B --> C["3. Hypothesize<br/>(Single Causal Mechanism)"]
    C --> D["4. Test Hypothesis<br/>(Isolate One Variable)"]
    D -->|Refuted| B
    D -->|Confirmed| E["5. Fix & Add Regression Check"]
```

### 1. Reproduce Reliably
- Find the smallest input, command, or sequence of steps that triggers the failure every time.
- If a bug is intermittent (e.g., a race condition or timing bug), note *how often* it happens and under what load.

### 2. Observe Ground Truth First
Before changing a single line of code, inspect **what actually happened**:
- Read the **entire** error message and stack trace (often the root cause is the *first* error, and the next 20 lines are cascade failures).
- Check physical/runtime counters: return values, exit codes (`echo $?`), packet counts, frame counts, file permissions, buffer sizes, and exact timestamps.
- **Check units!** Milliseconds vs. seconds, bytes vs. bits, 0-indexed vs. 1-indexed, signed vs. unsigned — unit mismatches cause a huge fraction of real-world bugs.

### 3. Form a Falsifiable Hypothesis
A good hypothesis is a **causal chain**:
- *Weak:* "Maybe the network is flaky."
- *Strong:* "The server closes idle connections after 5 seconds, our client pools connections for 30 seconds without keepalive, so the second request hits a half-closed socket and gets `ECONNRESET`."

### 4. Test One Variable at a Time
- Design the cheapest probe that proves or disproves your hypothesis (a targeted log line, `strace`, `tcpdump`, a unit test, or printing the exact bytes received).
- Never change three things at once — if it fixes the symptom, you won't know which change mattered.

### 5. Fix the Root Cause & Verify
- Verify the failure reproduces *before* your fix and disappears *after* your fix.
- Ask: *"What invariant was violated, and how do we prevent this class of bug from silently returning?"*

---

## Quick Diagnostic Toolbox

| Problem Domain | First Tools to Reach For |
| :--- | :--- |
| Program crashes or wrong output | Compiler warnings (`-Wall -Wextra`), sanitizers (`-fsanitize=address,undefined`), `gdb` / `pdb` |
| "File not found" or permission errors | `ls -la`, `pwd`, `id`, `strace -e trace=file <cmd>` |
| Hung / frozen process | `ps aux`, `top`/`htop`, `strace -p <pid>`, check for blocking I/O or deadlocks |
| Networking / API failures | `curl -v`, `ss -tulpn`, `dig`, `tcpdump` / Wireshark |
| Git / "It worked yesterday" | `git diff`, `git log -p`, `git bisect` |

> **[Grad / Honors Extension]**
> Read about **delta debugging** (Zeller) and **`git bisect`** — both apply binary search to shrink a large failing input or commit history into the exact minimal failure-inducing change in $O(\log N)$ steps.
