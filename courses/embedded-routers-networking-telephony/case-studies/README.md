# Real-World Case Studies ("Break & Fix")

Each case study below comes from a real bug uncovered while building and testing the dual-SoC OpenWrt router and cellular voice trunk. New here? Start with **CS-06** or **CS-07**, which need no other module. Every story follows the same engineering postmortem structure:
1. **Context & Setup**
2. **The Symptom**
3. **The Misleading Clue** (what *looked* like the cause)
4. **Telemetry & Ground Truth** (the physical counter or log line that exposed the truth)
5. **Root Cause & Fix**
6. **Try It Yourself** (linked directly to our runnable laptop labs)

| ID | Case Study | Core Systems Principle | Linked Lab |
| :--- | :--- | :--- | :--- |
| **CS-01** | [The Sound Card That Played Musical Chairs](./cs-01-alsa-card-number-swap.md) | Resolve hardware by identity, never by boot probe index | [Lab 01](../labs/lab-01-abi-and-storage-inspector/README.md) |
| **CS-02** | [The 4-Slot Shared-Memory Ring That Wedged the Modem](./cs-02-sipc-sblock-ring-exhaustion.md) | Order hardware teardown and pace bounded IPC rings | [Lab 04](../labs/lab-04-audiosocket-and-goertzel-dtmf/README.md) |
| **CS-03** | [The Cancelled Prompt That Turned Into Endless Ringing](./cs-03-ari-multi-uri-playback-trap.md) | Wait for lifecycle readiness and isolate cancellable streams | [Lab 03](../labs/lab-03-pure-fsm-and-event-loop/README.md) |
| **CS-04** | [The Keypad Tones That Disappeared Over Cellular](./cs-04-audiosocket-dtmf-and-amr-twist.md) | Tune DSP for lossy codecs and respect protocol directionality | [Lab 04](../labs/lab-04-audiosocket-and-goertzel-dtmf/README.md) |
| **CS-05** | [The Modern Compiler That Broke an Old Kernel's `ioctl`](./cs-05-64bit-time-t-ioctl-abi-clash.md) | Probe target kernel ABI (`32-bit` vs. `64-bit` `time_t`) first | [Lab 01](../labs/lab-01-abi-and-storage-inspector/README.md) |
| **CS-06** | [The Keys That Came Through Another Door](./cs-06-keys-through-another-door.md) | Silence in one log proves nothing if that program couldn't have seen the event | [Lab 05](../labs/lab-05-chip-log-detective/README.md) |
| **CS-07** | [The Rule That Ate the Last Digit](./cs-07-the-rule-that-ate-the-last-digit.md) | Test a repair with what worked before, too, and ask the running system which rule applies | A small program in the text, then [Lab 06](../labs/lab-06-phone-menu-that-fails-safe/README.md) |
