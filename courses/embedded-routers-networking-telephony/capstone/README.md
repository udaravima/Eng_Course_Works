# Capstone Project: End-to-End Simulated Mobile-Trunk Gateway

> **Estimated Time:** 4–6 hours
> **Goal:** Combine everything from Modules 01–06 and Labs 01–04 into one working, laptop-runnable **Simulated Mobile-Trunk Gateway**—with zero real SIM cards, zero risk of toll fraud, and full sanitizer verification.

---

## 1. Project Specification

Build a small two-process C + Python system on your laptop that simulates a complete incoming and outgoing cellular voice call:

1. **Mock Modem & Audio Producer (Python or C):**
   - Exposes a simulated ALSA card table (where `"saudiolte"` randomly swaps between `card2` and `card3` across runs).
   - Streams 20 ms (`320`-byte) `0x10` AudioSocket PCM frames over a loopback TCP socket (`127.0.0.1`), injecting synthetic cellular-twisted DTMF tones (e.g., `2-0-4` or `8-1-1`) mid-stream.
   - Simulates the 4-slot `sblock 5-10` / `5-12` teardown contract and fails loudly if mixer resets happen before `pcm_stop` or without pacing.
2. **Gateway Controller (C, `-std=gnu11 -Wall -Wextra -Werror -fsanitize=address,undefined`):**
   - Runs a single-threaded `poll()` loop with `CLOCK_MONOTONIC` deadlines and `signalfd()` (or clean `SIGTERM` flag).
   - Enforces **dual-layer toll-fraud classification** (`dial_classify`) and **digit masking** (`mask_digits`) on every log line.
   - Connects to the mock audio stream, parses 3-byte TLV frames safely (`memcpy()`), absorbs jitter with a bounded ring buffer (`QHIGH = 160 ms` → `QLOW = 80 ms`), and detects incoming DTMF digits with the **Goertzel AMR-tuned detector**.
   - Drives the **Pure Functional Core FSM**: waits for `StasisStart` before prompting, emits separate 1-URI playbacks (`try` + `rb`), cancels both before bridging on instant answer, forwards mid-call DTMF via a simulated ARI `POST /dtmf` call, and ignores stale `seq` timers.

---

## 2. Self-Grading Rubric (100 Points)

| Category | Points | Passing Criteria |
| :--- | :---: | :--- |
| **Build & Sanitizer Gate** | 20 | Compiles cleanly with `-std=gnu11 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=undefined` with zero warnings and zero runtime errors. |
| **Security & Privacy** | 20 | Blocks international numbers (`00...`, `+...`) and command-injection strings; masks all 7+ digit numbers in logs; rejects symlinked `/tmp` dry-run flags (`lstat` + UID check). |
| **Pure FSM & ARI Ordering** | 20 | Gates prompt on `StasisStart`; splits `try` + `rb` playbacks and cancels both before `BRIDGE`; ignores stale `seq` timers. |
| **Real-Time Audio & DTMF** | 25 | Parses odd-offset AudioSocket TLV frames without UB; trims ring buffer above `QHIGH`; detects AMR-twisted DTMF digits while rejecting `425 Hz` dial tone and squelching held tails. |
| **Hardware Teardown & Resilience** | 15 | Resolves `"saudiolte"` by ID across `card2`/`card3` swaps; stops PCM before paced mixer resets so `sblock 5-10`/`5-12` end with `txpool_count == 4`. |

---

## 3. Optional Graduate / Honors Extension

> **[Grad / Honors Extension]**
> Replace the loopback TCP control channel with a **UNIX domain socket (`AF_UNIX`)** inside a `0750` runtime directory and verify the peer's UID using `getsockopt(fd, SOL_SOCKET, SO_PEERCRED, ...)`. Add a **fault-injection test** that kills the mock audio peer mid-call and proves the gateway recovers to `ST_IDLE` with `seq` incremented and zero leaked file descriptors.
