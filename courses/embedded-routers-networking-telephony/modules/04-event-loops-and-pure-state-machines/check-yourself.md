# Check Yourself — Module 04

Answer each question in your own words before opening the answer.

---

### Question 1
Why should embedded timers always use `CLOCK_MONOTONIC` instead of `CLOCK_REALTIME` (or `time()`)?

<details>
<summary>Show answer</summary>

Embedded routers usually lack a battery-backed real-time clock, so when NTP syncs after boot, `CLOCK_REALTIME` jumps forward by decades. A wall-clock timer would instantly expire or freeze. `CLOCK_MONOTONIC` ticks steadily forward and never jumps.

</details>

---

### Question 2
What is the main testing advantage of splitting a daemon into a "Pure Functional Core" and an "Imperative I/O Shell"?

<details>
<summary>Show answer</summary>

The pure core has zero sockets, clocks, or syscalls—it just maps `(state, event) -> (new_state, outputs)`. Unit tests can deterministically replay hundreds of tricky timing and failure sequences in milliseconds under ASan/UBSan without spinning up real networks or hardware.

</details>

---

### Question 3
How does `seq` fencing prevent a late timeout from Call #41 from accidentally hanging up Call #42?

<details>
<summary>Show answer</summary>

`seq` increments every time a call ends, and every timer or REST request is stamped with the `seq` active when it was created. When a callback returns with `seq != t->seq`, the state machine recognizes it as stale and ignores it.

</details>

---

### Question 4
Why do all outputs (`TO_REST`, `TO_EDGE`, `TO_TIMER`) go into a single unified FIFO queue instead of separate queues per transport?

<details>
<summary>Show answer</summary>

Separate queues allow a later `TO_EDGE` command (like `HANGUP`) to overtake an earlier `TO_REST` + `TO_EDGE` (`DIAL`) pair, causing out-of-order execution (such as dialing a ghost call after the user already hung up). One unified FIFO preserves strict causal order.

</details>
