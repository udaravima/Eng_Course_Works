# Module 06: Telephony, Asterisk ARI, AudioSocket & Goertzel DTMF

> **Goal:** Connect all the telephony pieces end to end—from analog RJ11 handsets and SIP phones to Asterisk ARI lifecycle events, aligned AudioSocket binary framing, and cellular-safe Goertzel keypad (DTMF) detection.

---

## 1. How a Home PBX Connects Analog, SIP, and Cellular Voice

Inside our router, **Asterisk** acts as the central phone switch (PBX) linking three very different worlds:
1. **Analog Landline Handset (FXS / Le9641 SLIC):** High-voltage analog telephone port (48 V DC idle, 60–90 V AC ring). Two small kernel modules expose SPI control and 8 kHz PCM DMA; a userspace FXS daemon handles ring/dial-tone/caller-ID state and talks to Asterisk.
2. **SIP Softphones & Desk Phones (`PJSIP`):** Standard IP phones on the trusted `lan` zone using SIP (signaling) and RTP (audio).
   - *Real-world gotcha:* OpenWrt's `pjproject` compiles with a 32-slot module table (`PJSIP_MAX_MODULE = 32`). Enabling a new module like HEP packet capture (`res_pjsip_hep`) can silently fail to register its callback until you unload an unused module!
3. **Cellular Mobile Trunk (`trunkd` + `mobiled` + `modemaudio`):** Controlled via **Asterisk ARI** (WebSocket + REST) with live 8 kHz PCM audio carried over **AudioSocket TCP**.

---

## 2. Two Asterisk ARI Traps You Only Learn in Production

### Trap 1: `200 OK` Does Not Mean Ready (`StasisStart` Race)
When an allow-listed mobile calls the house SIM, `trunkd` asks Asterisk to create an `externalMedia` channel (`mt42-em`) so it can play a voice prompt (*"Extension... beep"*) to the caller.

Asterisk returns HTTP `200 OK` as soon as the channel object is allocated—**before** the channel actually enters the Stasis application! If `trunkd` sends `POST /channels/mt42-em/play` immediately on `200 OK`, Asterisk rejects it with `404 Channel not in Stasis`, leaving the caller in dead silence.

**Fix:** Wait for the explicit `StasisStart` WebSocket event for `mt42-em` (setting `direct_em_up = true`) before playing any prompt or arming the digit-entry timer.

### Trap 2: Cancelling a Multi-URI Playback Triggers Infinite Ringback!
Suppose a caller enters extension `811` (an instant-answer service). `trunkd` wanted to play *"Please hold while I try that extension"* followed by a ringback tone, so it initially issued **one** playback with two comma-separated URIs:
`media=sound:pls-hold-while-try,tone:ring`

When extension `811` answered immediately (0.1 seconds later), `trunkd` sent `DELETE /playbacks/mt42-pb` to cancel the prompt before bridging audio. **Surprise:** cancelling a multi-URI playback while item 0 is still playing tells Asterisk to skip item 0 and **advance to item 1 (`tone:ring`, which is infinite!)**—leaving the channel stuck playing ringtone forever and blocking `addChannel` (causing one-way or zero audio)!

```mermaid
sequenceDiagram
    participant T as trunkd
    participant A as Asterisk ARI

    Note over T,A: FIXED: Separate 1-URI Playbacks
    T->>A: POST play (id=mt42-try, media=sound:pls-hold-while-try)
    T->>A: POST play (id=mt42-rb, media=tone:ring)
    Note over A: Extension 811 answers instantly!
    T->>A: DELETE /playbacks/mt42-try
    T->>A: DELETE /playbacks/mt42-rb
    T->>A: POST /bridges/mt42-br + addChannel(mt42-em, 811)
    Note over T,A: Clean two-way audio immediately!
```

**Rule:** Never bundle a finite voice prompt and an infinite tone (`tone:ring`) under one `playbackId`. Give each URI its own playback ID (`mt<seq>-try` and `mt<seq>-rb`) and cancel both explicitly before bridging.

---

## 3. AudioSocket 3-Byte TLV Framing & Alignment Safety

AudioSocket sends raw audio over TCP using a 3-byte header:
- Byte 0: `kind` (`0x01` = 16-byte UUID, `0x10` = 320-byte `S16_LE` audio, `0x03` = DTMF, `0x00` = hangup)
- Bytes 1–2: `length` (big-endian `uint16_t`)
- Bytes `3 .. 3+length-1`: payload

**C Alignment Trap:** Because the header is **3 bytes** (an odd number), `rb + p + 3` is frequently an **odd memory address**. Casting `(const int16_t *)(rb + p + 3)` is **Undefined Behavior** in C (UBSan catches it on x86, and strict-alignment ARM/MIPS CPUs crash with `SIGBUS`). Always `memcpy()` payload bytes into an aligned `int16_t` buffer first!

**Protocol Stream Rule:** When `modemaudio` detects a keypad digit, it writes `INDTMF 5\n` to **`stdout`** (immediately followed by `fflush(stdout)`) so `mobiled` can parse it reliably, while all human-readable debug logs go to **`stderr`**. Never mix protocol messages onto `stderr`.

---

## 4. Goertzel DTMF Detection Under Cellular AMR Compression

When a caller presses `0–9` on their mobile phone, the keypad generates a **DTMF** tone made of one **low (row)** frequency (`697, 770, 852, 941 Hz`) plus one **high (column)** frequency (`1209, 1336, 1477, 1633 Hz`).

Instead of computing a full 128-point FFT (wasting CPU on 120 unused bins), the **Goertzel algorithm** runs a tiny 2nd-order filter at **only the 8 DTMF frequencies** over blocks of $N = 102$ samples ($12.75\text{ ms}$, $\Delta f = 78.4\text{ Hz}$):
$$c_i = 2 \cos\!\left(\frac{2\pi f_i}{f_s}\right), \qquad q_0 = c_i q_1 - q_2 + x[n], \qquad P_i = q_1^2 + q_2^2 - c_i q_1 q_2$$

### Why Textbook DTMF Fails on Real Mobile Networks (AMR Codec)
Textbook ITU-T Q.24 thresholds work great on clean copper landlines, but cellular networks compress voice with **AMR** (*Adaptive Multi-Rate*), which distorts pure tones:
1. **High-frequency attenuation (Twist):** AMR weakens the higher column tone relative to the lower row tone. Raising the allowed power ratio (`TWIST`) from `6.3` to **`8.0`** (~9 dB) catches mobile tones reliably.
2. **Quantization noise (Purity):** AMR adds background noise around the two tones. Lowering required spectral purity (`PURITY`) from `0.55` to **`0.45`** (45% of block energy) stops missed digits while still rejecting normal speech ("talk-off").
3. **AMR frame dropouts (Release debounce):** A brief 20 ms cellular fade mid-press can split one press into two! Requiring **`quiet >= 4` blocks (51 ms)** before re-arming prevents double-digits.
4. **Tail Squelching:** Even after a digit is detected, its remaining audio tail leaks through the bridge and can confuse downstream IVR apps. Zeroing the PCM audio frame whenever `nk > 0 || det.held` squelches leaked tails cleanly.

### Mid-Call DTMF Forwarding: Why AudioSocket `0x03` Fails (and ARI Wins)
What if the caller is already bridged to an internal voice app (like extension `820`) and presses a menu digit?
- **Trap:** In Asterisk's `app_audiosocket`, `0x03` DTMF frames are **Asterisk → server only**. Sending a `0x03` frame *from* an AudioSocket server back into Asterisk **drops the call**!
- **Fix:** When `trunkd` receives `INDTMF <digit>` while bridged (`TS_IN_BRIDGED` / `TS_OUT_BRIDGED`), it sends an ARI REST request:
  `POST /ari/channels/<bridged_chan>/dtmf?dtmf=<digit>&duration=100`
  Asterisk injects a clean RFC 4733 / `0x03` DTMF event directly into the bridged endpoint!

> **[Hardware / Hobbyist Track]**
> On a laptop with Asterisk or Python, you can generate pure and AMR-distorted DTMF WAV/PCM samples (adding 8 dB twist and white noise) and test your Goertzel detector before ever touching a SIM card. See [Hardware Blueprint §6.2–6.3](../../reference/hardware-blueprint.md#62-audiosocket-binary-tlv-frame-format) for exact frame bytes and thresholds.

> **[Grad / Honors Extension]**
> Why $N = 102$ samples at $f_s = 8000\text{ Hz}$? Because the closest pair of DTMF frequencies is $770 - 697 = 73\text{ Hz}$, and $f_s / N = 78.4\text{ Hz}$ places the main-lobe null cleanly between adjacent DTMF bins while keeping the block duration ($12.75\text{ ms}$) short enough that any standard $\ge 40\text{ ms}$ DTMF tone is guaranteed to span at least **two** complete, aligned blocks ($2 \times 12.75 = 25.5\text{ ms}$) regardless of phase offset.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Complete [Lab 04: AudioSocket Ring Buffer, Goertzel DTMF & `sblock` Bug Hunt](../../labs/lab-04-audiosocket-and-goertzel-dtmf/README.md).
