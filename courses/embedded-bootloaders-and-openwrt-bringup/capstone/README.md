# Capstone Project — Two-Stage Safe RAM-Boot & Board-Port Readiness Suite

> **Goal:** Combine partition preservation, calibration auditing, `0x5a`-gated XMODEM bootstrapping, and fast Stage-2 kernel hand-off into one automated, fail-closed board bring-up pipeline in pure Python 3.

---

## Project Brief

Design and implement a self-contained CLI tool (`bringup_pipeline.py` + `test_capstone.py`) that drives a simulated (and hardware-compatible) `EN7528` router from a raw flash image all the way to a Stage-2 OpenWrt RAM-boot — **refusing to proceed** if any safety invariant fails.

```text
[1. Pre-Flight Vault Audit]  --->  [2. Stage-1 0x5a XMODEM]  --->  [3. Stage-2 Raw-UART Load]
 Carve partitions, check            Passive prompt wait,             Stream multi-KB kernel image
 mirrors, CRC32 & 0xFF cal,         128B 0x5a-free MIPS32 stub       with CRC32 (no 0x5a gate,
 verify zero secret leaks           paced @ 20ms -> 0x80080000       full speed) -> 0x80100000
```

---

## Requirements

### Core Requirements (Undergraduate Track)
1. **Fail-Closed Pre-Flight Gate:** Run your Lab 01 vault carver/auditor on a flash image before allowing bootloader upload. Abort immediately if `bootloader`, `bosa`, `flag`, or `ri` is missing/corrupted, if `primary != backup` on any mirrored partition without flagging degraded recovery, or if `manifest.json` fails a secret-redaction check (`^[A-Z0-9_]+$` key allowlist). Emit an explicit warning banner whenever Wi-Fi calibration slots are `0xFF` (`NEEDS_LIVE_EFUSE_CAPTURE`).
2. **Stage-1 `0x5a`-Free Bootstrapper Upload (`0x80080000`):** Assert that all `133` bytes of the Stage-1 XMODEM packet (header + 128-byte payload + 2-byte CRC-16) contain **zero `0x5a` bytes** (automatically adjusting safe padding bytes if the CRC-16 happens to include `0x5a`!), then upload it cleanly to the Lab 02 bootloader simulator using passive prompt detection and paced `(0x5a, b)` framing.
3. **Stage-2 High-Speed Raw-UART Handoff (`0x80100000`):** Once Stage 1 executes at `0x80080000`, switch the simulated UART channel from `0x5a`-gated XMODEM to Stage 1's clean binary frame (`[4B magic "STG2"][4B len_le][4B crc32_le][payload]`), stream a multi-kilobyte mock OpenWrt `initramfs` image with `0 ms` delay, verify CRC-32, and print the booted kernel banner.
4. **Automated Test Suite (`test_capstone.py`):** Include positive end-to-end tests plus negative tests (corrupted mirror, `0x5a` inside CRC before auto-pad adjustment, bad Stage-2 CRC-32).

### Honors / Graduate Requirements (`[Grad / Honors Extension]`)
1. **Split Harvard L1 Cache Simulator (`KSEG0` vs. `KSEG1`):** Model a `32 KiB` 4-way write-back D-cache and `32 KiB` 4-way I-cache (`32 B` line size) inside the simulator. Demonstrate that jumping to `0x80080000` under `CP0 Config.K0 = 3` executes stale zeros unless Stage 1 is evicted (`64 KiB` D-cache flush) or Stage 1 issues explicit cache writeback + I-cache invalidate (`SYNCI`) over `[0x80100000 .. 0x80100000 + len)` before jumping to Stage 2!
2. **Throughput & Reliability Benchmark Report:** Compare wall-clock transfer times and wire byte overhead for `128 B`, `256 KiB` (U-Boot), and `6 MiB` (OpenWrt `initramfs`) across: (a) direct `20 ms` `0x5a` XMODEM-128, (b) `20 ms` `0x5a` XMODEM-1K, (c) Two-Stage (`128 B` `0x5a` XMODEM + `115200`/`460800` raw UART), and (d) Stage-2 Gigabit Ethernet `scp + kexec`.
3. **Fault-Injection Matrix:** Inject 1-bit wire flips, dropped bytes, and pre-prompt UART noise and prove that your pipeline either recovers deterministically or aborts with an actionable diagnostic message (never an infinite hang).

---

## Self-Grading Rubric

| Criterion | Needs Work (0–1) | Proficient — Undergrad Core (2) | Exemplary — Honors / Grad (3) |
| :--- | :--- | :--- | :--- |
| **Safety & Preservation** | Skips mirror/CRC checks or leaks raw `KV` values into manifest | Verifies mirrors, inverted CRC-32, `0xFF` warnings, and strict key redaction | Recovers clean copy when one mirror has bit flips and refuses unsafe boot states |
| **Protocol & State-Machine Rigor** | Spam-triggers FIFO, hangs on `0x5a` in CRC, or hardcodes sleeps blindly | Passive trigger, auto-pads away `0x5a` in CRC-16, clean Stage-1 → Stage-2 handoff | Models L1 I/D-cache coherency (`K0=2` vs `K0=3`) and survives wire fault injection |
| **Observability & Verification** | Manual runs only; silent timeouts | Automated `test_capstone.py` covering positive and negative paths | Includes quantitative transfer-time benchmark table and state-transition trace logs |

## Restart report

Run [lab 10](../labs/lab-10-final-check/README.md). Make one row per run. Record whether power was lost, which version ran, the wired result and the radio data result. Add a column for the first thing you would check next.

Use the [slot choice](../labs/lab-09-restart/README.md) to explain one way an old version could start. Use the [switch](../labs/lab-07-switch/README.md) and [radio](../labs/lab-08-calibration/README.md) models to create two separate failures. Change one input at a time. Give yourself one point each for a repeatable example, a correct prediction, an explanation and a clear limit on what the test proves.
