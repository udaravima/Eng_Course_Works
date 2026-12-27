# Embedded Linux Routers, Networking & Real-Time Telephony

> **Track:** Track B — Networking, Telephony & Distributed Systems
> **Level:** Undergraduate Core (Zero Prior Domain Knowledge) + Hardware / Hobbyist Reproduction Track + Graduate / Honors Extensions
> **Prerequisites:** [Foundations (Module 00)](../../foundations/README.md), basic C (structs, pointers, arrays), and basic Python 3
> **Status:** Active

---

## Course Overview

Most courses teach operating systems, computer networks, cybersecurity, and digital signal processing as separate subjects. In real hardware, the hardest bugs live at the **borders between layers**:
- A 64-bit `time_t` clock type in a modern C compiler breaks a 32-bit Linux kernel `ioctl` call.
- Two audio drivers race at boot and swap card numbers (`card2` vs. `card3`), muting every phone call.
- A tiny 4-slot shared-memory ring between a CPU and a cellular radio wedges permanently if you close the mixer before stopping the audio stream.
- Cancelling a multi-part voice prompt in a phone server accidentally jumps straight into an endless ringtone and blocks two-way audio.
- A phone line moves from 2G to 4G, and from that day on nobody hears the keys that callers press, although every key arrives.
- A phone menu locks out people who guess PINs. But if the table behind the lock were full, it would count nothing for anyone new, and nobody would notice. (A reviewer found this one in time.)

By the end of this course, you will understand how a **dual-chip embedded Linux cellular router and home phone system (PBX)** works from raw flash storage to real-time voice packets. Every hands-on lab runs on a standard laptop (Linux, macOS, or WSL2) using C and Python simulations, automated tests, and sanitizer checks—with an optional **Hardware / Hobbyist Track** and full `reference/` blueprints if you want to explore real OpenWrt routers and cellular modems.

---

> **New to all of this?** Start with the [Reading Plan](./READING_PLAN.md): 18 short sessions, beginning with a real puzzle instead of theory. [Module 07](./modules/07-voice-over-4g-and-reading-logs/lesson.md) and [Module 08](./modules/08-phone-menus-that-fail-safe/lesson.md) need no other module first.

---

## Learning Outcomes

### Undergraduate Core Track
By the end of this course, you will be able to:
1. Explain how a dual-SoC cellular router splits work between a router CPU (OpenWrt Linux) and a modem CPU (vendor Linux + cellular baseband DSP), and how flash storage (`MTD`, `SquashFS`, `OverlayFS`, `UBIFS`) works.
2. Design a segmented home network with VLANs, default-deny firewall zones (`nftables`), fair queuing (`CAKE`), and dual-WAN failover (Fibre + LTE) with connection-tracking cleanup.
3. Spot and fix practical embedded security bugs: toll-fraud dialplan leaks, loopback vs. UNIX socket trust boundaries, `/tmp` symlink races (`O_NOFOLLOW`), `umask` permission regressions, and timing side channels in password checks.
4. Build a single-threaded, zero-polling C event loop (`poll()`, `signalfd()`, `CLOCK_MONOTONIC`) using the **Pure Functional Core / Imperative I/O Shell** pattern, verified under AddressSanitizer (`ASan`) and UndefinedBehaviorSanitizer (`UBSan`).
5. Calculate narrowband PCM audio frame math (8 kHz, 16-bit, 20 ms vs. 40 ms), manage clock-domain drift with a bounded ring buffer, and detect keypad tones (DTMF) using the **Goertzel algorithm**.
6. Diagnose real-world telephony failures—including ALSA card-number swaps, shared-memory ring exhaustion, asynchronous API lifecycle races (`StasisStart`), and multi-URI playback cancellation traps.
7. Explain in plain words how a phone call and its key presses travel on 2G and on 4G, read a program's log line by line, compare two logs of the same call, and tell "it isn't in this log" from "it didn't happen".
8. Write a program that reads a binary log: walk through its records, count the lost ones, skip the old ones, and turn many lines into single events.
9. Design a phone menu as a state machine that fails safe: two weak checks together (caller number and PIN), a lock that hanging up can't reset, a risky step that needs a second yes, and tests with thousands of simulated calls.

### Hardware / Hobbyist & Reproduction Track
Makers and tinkerers following the `[Hardware / Hobbyist Track]` callouts and `reference/` blueprints will also be able to:
1. Read complete dual-SoC hardware maps (MT7621 MIPS + UNISOC ARM, Le9641 FXS SLIC, USB composite gadget interfaces, ALSA `saudiolte`, SIPC `sblock` debugfs counters).
2. Cross-compile `musl` router packages and static `armv7l` modem binaries (`-U_TIME_BITS -U_FILE_OFFSET_BITS`) and safely inspect live OpenWrt routers, Asterisk PBX, and cellular modems.

### Graduate / Honors Track
In addition to the core outcomes, graduate/honors students will be able to:
1. Analyze cross-ABI kernel compatibility (`Y2038` `ioctl` encoding, alignment UB in 3-byte TLV binary framing) and design deterministic sequence-number fencing for asynchronous control planes.
2. Reason about bounded AP↔DSP shared-memory IPC teardown ordering, cellular AMR codec distortion of DTMF tones (twist, spectral purity, tail squelching), and defense-in-depth threat models under CGNAT.

---

## Course Roadmap

| # | Module / Lab | Type | Key Concepts | Estimated Time |
| :--- | :--- | :--- | :--- | :--- |
| 00 | [Environment Setup](./setup/README.md) | Setup | GCC, Python 3, sanitizers, optional cross-compilers, verification check | 15–20 min |
| 01 | [Module 01: Dual-SoC Routers, Flash Storage & Cross-Compilation](./modules/01-dual-soc-routers-and-flash-storage/lesson.md) | Lesson | MT7621 + UNISOC ARM, MTD/SquashFS/OverlayFS/UBI, USB Gadget, 32-bit `time_t` ABI | 50 min |
| L1 | [Lab 01: Embedded ABI & Flash Partition Inspector](./labs/lab-01-abi-and-storage-inspector/README.md) | Hands-On Lab | Verify 32-bit vs. 64-bit `ioctl` ABI math, ELF metadata, and MTD partition safety | 60 min |
| 02 | [Module 02: Network Segmentation, Firewalls & Dual-WAN Failover](./modules/02-network-segmentation-and-multi-wan/lesson.md) | Lesson | VLANs, `nftables` zones, DNS fencing, CAKE SQM, PPPoE/LTE failover & conntrack | 45 min |
| 03 | [Module 03: Embedded Threat Models, Toll Fraud & Local Trust Boundaries](./modules/03-embedded-security-and-trust-boundaries/lesson.md) | Lesson | CGNAT myth, vendor `userdebug` backdoors, toll-fraud isolation, `O_NOFOLLOW`, constant-time auth | 50 min |
| L2 | [Lab 02: Toll-Fraud Isolation & Local Security Hardening](./labs/lab-02-toll-fraud-and-local-security/README.md) | Hands-On Lab | Build a dual-layer dial classifier, constant-time token check, and safe `O_NOFOLLOW` file guard | 60 min |
| 04 | [Module 04: Single-Threaded Event Loops & Pure State Machines](./modules/04-event-loops-and-pure-state-machines/lesson.md) | Lesson | `poll()`, `signalfd()`, `CLOCK_MONOTONIC`, Pure Core / Shell, unified FIFO, `seq` fencing, ASan/UBSan | 55 min |
| L3 | [Lab 03: Pure-Core Call State Machine & Sanitizer Harness](./labs/lab-03-pure-fsm-and-event-loop/README.md) | Hands-On Lab | Implement and test a C call FSM with `StasisStart` gating, `seq` fencing, and split playback cancel | 75–90 min |
| 05 | [Module 05: Real-Time Audio, ALSA & Shared-Memory DSP IPC](./modules/05-realtime-audio-alsa-and-dsp-ipc/lesson.md) | Lesson | 8 kHz `S16_LE` PCM, two-clock drift, `/proc/asound/card*/id`, TinyALSA XRUNs, SIPC `sblock` teardown | 55 min |
| 06 | [Module 06: Telephony, Asterisk ARI, AudioSocket & Goertzel DTMF](./modules/06-telephony-ari-audiosocket-and-dtmf/lesson.md) | Lesson | FXS/SLIC, SIP/PJSIP, ARI WebSockets, AudioSocket 3-byte TLV, Goertzel AMR DTMF, ARI `/dtmf` | 60 min |
| L4 | [Lab 04: AudioSocket Ring Buffer, Goertzel DTMF & `sblock` Bug Hunt](./labs/lab-04-audiosocket-and-goertzel-dtmf/README.md) | Hands-On Lab | Build aligned TLV parsing, Goertzel AMR DTMF detection + tail squelch, and fix `sblock` teardown | 75–90 min |
| 07 | [Module 07: Voice over 4G, and How to Read Logs](./modules/07-voice-over-4g-and-reading-logs/lesson.md) | Lesson (no prerequisites) | 2G vs. 4G calls, key presses as packets (RFC 4733), log lines, two logs side by side, lost and old records | 80 min |
| L5 | [Lab 05: Chip Log Detective](./labs/lab-05-chip-log-detective/README.md) | Hands-On Lab (Python) | Walk binary records, count losses, skip old data, group lines into key presses, then run it on a real call | 90–120 min |
| 08 | [Module 08: A Phone Menu You Can Trust](./modules/08-phone-menus-that-fail-safe/lesson.md) | Lesson (no prerequisites) | States and events, silence and time limits, faked and hidden numbers, PIN and lock arithmetic, fail closed vs. fall back, heartbeat, testing without ringing | 80 min |
| L6 | [Lab 06: A Phone Menu That Fails Safe](./labs/lab-06-phone-menu-that-fails-safe/README.md) | Hands-On Lab (Python) | Write the menu's pure brain, count first and then compare, play 5,000 random calls and one day of guessing | 80–110 min |
| REF | [Hardware Blueprint](./reference/hardware-blueprint.md) & [Reproduction Cookbook](./reference/reproduction-cookbook.md) | Reference | Full dual-SoC bus maps, USB/ALSA/SIPC tables, AudioSocket wire format, chip log record format, and OpenWrt build steps | As needed |
| CS | [Real-World Case Studies ("Break & Fix")](./case-studies/README.md) | Break & Fix | 7 sanitized postmortems from real embedded router and cellular telephony debugging | 80 min |
| CP | [Capstone Project](./capstone/README.md) | Mini-Project | Build an end-to-end simulated Mobile-Trunk Gateway (FSM + AudioSocket + Goertzel + Safety) | 4–6 hrs |

---

## Plain-English Glossary (Keep Handy While Reading)

- **SoC (System on a Chip):** One silicon chip containing CPU cores, memory controllers, and built-in hardware blocks (USB, Ethernet, Wi-Fi, or a cellular radio DSP).
- **OpenWrt:** A free, open-source Linux operating system built specifically for network routers and small embedded devices.
- **MTD / SquashFS / OverlayFS / UBIFS:** Flash storage layers in embedded Linux. `SquashFS` is a compressed read-only filesystem; `OverlayFS` layers a tiny writable partition on top so the system looks writable; `UBIFS` handles raw NAND flash with wear leveling and bad-block management.
- **PBX (Private Branch Exchange):** A local phone switch (such as **Asterisk**) that connects desk phones, softphone apps, analog handsets, and outside phone lines together.
- **FXS / SLIC:** The hardware port (`RJ11`) and driver chip (**Subscriber Line Interface Circuit**) that supplies 48 V DC power and ring voltage to a normal landline telephone.
- **SIP / RTP:** The standard internet phone protocols. **SIP** sets up and tears down calls (signaling); **RTP** carries the actual live voice packets (media).
- **ARI (Asterisk REST Interface):** A WebSocket + HTTP API that lets an external program control Asterisk calls, bridges, voice prompts, and DTMF tones in real time.
- **AudioSocket:** A minimalist TCP protocol that streams raw, uncompressed voice samples (`S16_LE` PCM) between Asterisk and an external program using a 3-byte header.
- **PCM (Pulse-Code Modulation):** Uncompressed digital audio stored as a sequence of amplitude numbers—in telephony, 8,000 signed 16-bit numbers per second (`S16_LE`).
- **DTMF (Dual-Tone Multi-Frequency):** The two-tone keypad beeps you hear when pressing `0–9`, `*`, or `#` on a telephone.
- **ALSA / TinyALSA:** Linux's audio subsystem (`ALSA`) and its lightweight embedded C library (`TinyALSA`) used on Android and modem Linux systems.
- **SIPC `sblock`:** A fixed-size shared-memory ring buffer used by an ARM CPU and a cellular baseband DSP to pass audio frames and control commands back and forth.
- **CGNAT (Carrier-Grade NAT):** A shared IPv4 network (`100.64.0.0/10`) used by ISPs to place many customers behind one public IP address.
- **LTE / VoLTE:** `LTE` is the technical name for 4G. `VoLTE` ("voice over LTE") is a phone call carried as data packets on 4G.
- **IMS:** The mobile network's voice service on 4G. A phone has to sign in to it before it can make VoLTE calls.
- **Telephone-event (RFC 4733):** A small packet that says "key 5 is pressed", sent between the sound packets instead of a beep.
- **Log:** A program's diary: one line for each thing its author found worth writing down.
- **Ring buffer / log buffer:** A piece of memory of fixed size that holds the newest data. When it's full, data is lost.
- **Record counter:** A number that goes up by one with each record. A gap in it shows how many records were lost.
- **Peak:** The loudest moment in a stretch of sound, on a scale from 0 to 32,767.
- **State machine:** A program written as one rule: in this state, when this event comes, do these actions and go to that state.
- **Spoofing:** Making a call show a caller number that isn't one's own.
- **Fail closed:** If something is broken or unclear, nobody gets in.
- **Heartbeat:** A sign of life that a program gives every few seconds. If it's too old, the program counts as stuck, even if it's still running.
- **Invariant:** A rule that must hold in every situation, for example "never a restart without two right PINs".
- **Toll Fraud:** An attack where someone hijacks a phone system to place expensive international or premium-rate calls at the owner's expense.

---

## How to Work Through This Course

0. New to phones and mobile networks? Follow the [Reading Plan](./READING_PLAN.md) instead of the order below.
1. Complete [setup/README.md](./setup/README.md) and confirm the one-line verification command passes.
2. Read each module's `lesson.md` and answer its `check-yourself.md` questions in your own words before revealing the answers.
3. Complete each lab inside `labs/<lab-name>/starter/` before looking at `solution/`, then try the **Tinker & Explore** prompts.
4. Keep [reference/hardware-blueprint.md](./reference/hardware-blueprint.md) handy for exact hardware/protocol tables, and use [reference/reproduction-cookbook.md](./reference/reproduction-cookbook.md) if you have a real OpenWrt router or Linux SBC.
5. Study the seven sanitized postmortems in [case-studies/README.md](./case-studies/README.md) to build real systems-debugging instincts.
6. Build and verify the [capstone/README.md](./capstone/README.md) project against the grading rubric.

See [COURSE_LOG.md](./COURSE_LOG.md) for how this course evolved from real-world engineering sessions.
