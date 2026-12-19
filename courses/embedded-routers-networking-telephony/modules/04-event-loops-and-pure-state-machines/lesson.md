# Module 04: Single-Threaded Event Loops & Pure State Machines

> **Goal:** Learn how to write rock-solid, zero-idle-CPU C daemons using `poll()` and the **Pure Functional Core / Imperative I/O Shell** pattern—eliminating thread locks, command reordering bugs, and stale-timer crashes.

---

## 1. Why One Thread Beats Many Threads on a Router

On a tiny embedded router with a strict memory budget (<1 MB RAM per daemon), spawning a new thread for every phone call or network connection brings headaches:
- **Locks and deadlocks:** Two threads editing the same call struct need mutexes; get the lock order wrong once and the daemon freezes forever.
- **Hidden memory cost:** Every thread reserves its own stack (up to 8 MB on `glibc`, or 128 KB on `musl`).
- **Flaky bugs:** Thread timing bugs disappear when you attach a debugger and only crash in production.

Instead, both `trunkd` (our PBX controller) and `mobiled` (our modem controller) use **one single thread** running a `poll()` event loop:

```mermaid
flowchart TD
    POLL["poll(fds, nfds, next_deadline_ms)<br/>Sleeps at 0.0% CPU when idle"]
    SIG["signalfd (SIGTERM / SIGINT)<br/>Clean shutdown without unsafe signal handlers"]
    WS["Asterisk ARI WebSocket"]
    EDGE["Edge TCP Socket (mobiled <-> trunkd)"]
    TMR["Monotonic Deadlines (CLOCK_MONOTONIC)"]
    CORE["Pure Functional Core<br/>(Zero sockets, zero clocks, zero syscalls)"]
    FIFO["Single Ordered Output FIFO<br/>(REST, EDGE, TIMER, LOG)"]

    POLL --> SIG & WS & EDGE & TMR
    SIG & WS & EDGE & TMR --> CORE
    CORE -->|"Up to 16 declarative outputs"| FIFO
    FIFO -->|"1 REST request in-flight"| WS
    FIFO -->|"Non-blocking write"| EDGE
    FIFO -->|"Arm or cancel timer"| TMR
```

### Three POSIX Rules for Clean Event Loops
1. **Use `signalfd()` for shutdown signals:** Classic UNIX signal handlers interrupt your code at random instructions where calling `malloc()` or `syslog()` is illegal. `signalfd()` turns `SIGTERM` into a normal readable file descriptor inside `poll()`.
2. **Always use `CLOCK_MONOTONIC` for timers:** Embedded routers rarely have a battery-backed clock. At boot, NTP jumps the wall clock (`CLOCK_REALTIME`) forward from `1970` to the current year—instantly breaking any wall-clock timer. `CLOCK_MONOTONIC` only ticks steadily forward.
3. **Never busy-wait:** When no call is active and no timer is armed, pass timeout `-1` to `poll()`. The daemon uses **0.0% CPU** until a byte arrives.

---

## 2. The "Pure Functional Core / Imperative Shell" Pattern

If your call logic calls `send()`, `clock_gettime()`, and `syslog()` directly, testing a rare edge case (like *"caller hangs up 5 ms before Asterisk answers a REST call"*) requires spinning up real sockets and hoping the timing lines up.

Our architecture splits the daemon cleanly in two:
- **Pure Functional Core (`trunk.c`):** Contains **zero** syscalls, **zero** sockets, and **zero** timers. Every function takes the current state (`struct trunk *t`) plus one event, updates the state deterministically, and appends up to 16 declarative output actions (`TO_REST`, `TO_EDGE`, `TO_TIMER`, `TO_TIMER_CANCEL`, `TO_SYSLOG`) into `struct touts *o`.
- **Imperative I/O Shell (`main.c`):** Owns all file descriptors, TCP buffers, timers, and `syslog`. It reads bytes off the wire, calls the pure core, and executes the returned output list in order.

Because the core is pure C math, unit tests can replay **hundreds of nasty race scenarios in 10 milliseconds**—with zero flakiness!

---

## 3. Three Asynchronous Hazards (Even With One Thread!)

Even a single-threaded event loop faces **logical concurrency** because network replies arrive asynchronously.

### Hazard 1: Command Reordering Across Transports
Suppose a user dials out. The core emits:
1. `TO_REST`: `POST /channels/{id}/answer`
2. `TO_EDGE`: `DIAL 0771234567`

Ten milliseconds later, the user hangs up while `POST .../answer` is still waiting for Asterisk's reply, so the core emits `TO_EDGE: HANGUP`. If the shell sent `TO_EDGE` right away while queueing `TO_REST`, `HANGUP` would **overtake** `DIAL`—and the modem would place a ghost call with nobody on the line!

**Fix (Unified Output FIFO):** Every output enters **one single FIFO queue**. A `TO_EDGE` command waits behind every `TO_REST` emitted before it. If a prerequisite `TO_REST` fails, the shell drops the rest of that batch before calling `trunk_on_rest_failed()`.

### Hazard 2: Stale Callbacks From an Ended Call (`seq` Fencing)
Call #41 ends, and Call #42 starts immediately. One millisecond later, a timeout from Call #41 fires. Without protection, Call #41's late error kills Call #42!

**Fix (Monotonic `seq` Stamping):** `struct trunk` holds a counter `uint64_t seq` incremented every time a call ends. Every timer and REST request is stamped with `t->seq`. When a timer fires or a REST call fails, if `event.seq != t->seq`, the core **silently ignores it**.

### Hazard 3: Blocking Writes & Malformed Inputs
If a peer stops reading TCP, a blocking `send()` freezes the whole event loop.
- Always use `MSG_DONTWAIT` (non-blocking writes) or short `SO_SNDTIMEO` bounds on control replies (like HTTP upgrade responses).
- Validate external identifiers before interpolating them into REST URLs (for example, `chan_id` must match `[A-Za-z0-9._-]`, blocking `../` path traversal or query injection).
- Cap unauthenticated pre-upgrade connections (`PRE_MAX = 4`), header bytes (`HEAD_MAX = 4096`), and handshake deadlines (`5000 ms`) to stop slow-loris attacks.

---

## 4. Three-Tier Automated Verification (Before Touching Hardware)

Every C change must pass all three gates on a laptop before cross-compiling:
```makefile
TESTFLAGS = -std=gnu11 -Wall -Wextra -Werror -O1 -g \
            -fsanitize=address,undefined -fno-sanitize-recover=undefined
```
1. **Tier 1 — Pure Core Unit Tests:** Link the pure C modules under **ASan** (catches buffer overflows and use-after-free) and **UBSan** (catches integer overflow, null deref, and misaligned pointers).
2. **Tier 2 — Deterministic PTY Harness:** Run the real `mobiled` binary against a Linux **pseudo-terminal (`pty.openpty()`)** pretending to be a cellular modem—testing `RING`, `+CLIP`, `+CLCC`, and `NO CARRIER` without a SIM card.
3. **Tier 3 — Mock WebSocket Harness:** Run `trunkd` against a Python mock Asterisk ARI server to verify WebSocket framing, `StasisStart` races, and graceful `SIGTERM` draining.

> **[Hardware / Hobbyist Track]**
> On Linux, `man 2 poll`, `man 2 signalfd`, and `man 3 openpty` show the exact system calls used here. You can inspect a running daemon's open file descriptors anytime with `ls -l /proc/<pid>/fd`.

> **[Grad / Honors Extension]**
> Notice how deterministic ID generation (`mt<seq>-em`, `mt<seq>-br`, `mt<seq>-dp`) turns a stateful distributed consensus problem into an **idempotent, self-fencing naming scheme**. Because `trunkd` chooses every Asterisk channel/bridge/playback ID up front using `seq`, it never needs to parse JSON responses to learn an ID, and any delayed event referencing an older `seq` is immediately recognizable and safe to garbage-collect.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Complete [Lab 03: Pure-Core Call State Machine & Sanitizer Harness](../../labs/lab-03-pure-fsm-and-event-loop/README.md) to build, fence, and sanitizer-test a C call state machine.
