# Module 05: Real-Time Audio, ALSA & Shared-Memory DSP IPC

> **Goal:** Master the math of 8 kHz telephony PCM audio, absorb clock drift between two computers with a bounded ring buffer, discover ALSA sound cards safely by name instead of number, and tear down tiny shared-memory DSP rings without deadlocking the modem.

---

## 1. Digital Telephony Audio by the Numbers

Normal phone voice does not need hi-fi 48 kHz stereo music audio. Human speech fits cleanly between 300 Hz and 3,400 Hz, so telephony uses **narrowband PCM** (*Pulse-Code Modulation* — uncompressed amplitude numbers):
- **Sample rate:** $f_s = 8000\text{ samples/second}$ (Nyquist limit = 4,000 Hz)
- **Format:** `S16_LE` (signed 16-bit integer, little-endian, 2 bytes per sample)
- **Bitrate (mono):** $8000 \times 2 = 16{,}000\text{ bytes/second} = 128\text{ kbps}$
- **Network frame (`FR = 160` samples):** $160 / 8000 = 20\text{ ms} = 320\text{ bytes}$
- **Modem ALSA hardware period (`PER = 320` samples):** $320 / 8000 = 40\text{ ms}$ (4 periods = 160 ms hardware ring)

Because one 40 ms hardware capture period (320 samples) equals **two** 20 ms network frames (2 × 160 samples), our modem audio bridge (`modemaudio`) reads one 40 ms period from ALSA and sends two 20 ms frames over TCP.

---

## 2. The Two-Clock Problem (Clock-Domain Drift)

Whenever two separate computers stream live audio to each other, they run on **two separate crystal oscillators**:
1. The **Modem Baseband DSP clock** (driving ALSA capture and playback).
2. The **Router Asterisk clock** (sending AudioSocket TCP packets).

No two crystals tick at the exact same speed. Even a tiny 50 parts-per-million (ppm) mismatch adds up to 1 extra or missing sample every 2.5 seconds. Without a buffer strategy:
- If Asterisk sends slightly faster, audio piles up and call delay grows until people talk over each other.
- If Asterisk sends slightly slower, the playback buffer runs dry (**underrun / XRUN**) and you hear loud clicks or pops.

### How `modemaudio` Solves Clock Drift
```mermaid
flowchart LR
    CAP["ALSA Capture (Mono 8 kHz)<br/>40 ms period = 320 samples"] -->|"Clocks the whole loop"| LOOP["Single-Clock Loop"]
    LOOP -->|"2x 160-sample frames"| TCP_OUT["AudioSocket TCP -> Router"]
    TCP_IN["AudioSocket TCP <- Router"] -->|"Non-blocking recv()"| RING["Playback Ring Buffer<br/>Cap: 1.0 s | High: 160 ms | Low: 80 ms"]
    RING -->|"320 samples (or silence)"| M2S["Mono -> Stereo Duplicator"]
    M2S -->|"pcm_wait(pb, 20) + pcm_writei"| PB["ALSA Playback (Stereo 8 kHz)"]
```

1. **Single-Clock Pacing:** The loop blocks on `pcm_wait(cap, 200)` (the modem's hardware clock). Every 40 ms, it drains incoming TCP bytes non-blockingly (`MSG_DONTWAIT`) into a 1-second circular ring buffer (`QCAP = 8000` samples) and writes 320 samples to playback.
2. **High-Watermark Drop (`QHIGH = 160 ms` → `QLOW = 80 ms`):** If queued playback audio grows past 160 ms, `modemaudio` drops the oldest samples down to 80 ms—keeping delay strictly bounded.
3. **Comfort Silence on Underrun:** If fewer than 320 samples are ready, the gap is zero-padded (silence) instead of stalling the loop.
4. **Decoupled Playback Readiness:** Before calling `pcm_writei(pb, ...)`, guard it with `pcm_wait(pb, 20)` and check `got_sig` on `EINTR`. If playback stalls, log `wstall` and skip the write so a playback stall can **never** starve capture or ignore `SIGTERM`!

---

## 3. Never Hardcode ALSA Card Numbers!

In Linux, sound cards appear under `/proc/asound/card0`, `card1`, `card2`, `card3`, and so on. On our UNISOC modem, two audio drivers—**`saudiolte`** (cellular voice) and **`saudiovoip`** (VoIP)—register asynchronously at boot.

Depending on which driver finishes initializing 1 millisecond earlier, `saudiolte` is **`card2` on one boot and `card3` on the next boot!** Hardcoding `card = 2` means every second modem reboot silently opens the wrong sound card and produces dead air on every phone call.

**Rule (Resolve Hardware by Identity, Never Probe Index):**
Scan `/proc/asound/card0/id` through `/proc/asound/card7/id`, trim the newline, and match the exact string `"saudiolte"`:
```c
static int find_saudiolte(void) {
    for (int i = 0; i < 8; i++) {
        char path[64], buf[64];
        snprintf(path, sizeof path, "/proc/asound/card%d/id", i);
        FILE *f = fopen(path, "r");
        if (!f) continue;
        if (fgets(buf, sizeof buf, f)) {
            buf[strcspn(buf, "\r\n")] = '\0';
            if (strcmp(buf, "saudiolte") == 0) { fclose(f); return i; }
        }
        fclose(f);
    }
    return -1;
}
```

---

## 4. Shared-Memory IPC (`SIPC sblock`) & Ordered Hardware Teardown

On the modem SoC, `saudiolte` is not a normal sound chip—it is a virtual ALSA driver talking to the cellular Baseband DSP over **SIPC `sblock`** shared-memory rings:
- **`sblock 5-10` (Control / Mixer / Trigger):** Only **4 slots** deep!
- **`sblock 5-12` (Playback PCM):** Only **4 slots** deep!

### The Teardown Bug That Wedged the Modem
Early versions of `modemaudio` tore down a call by firing 4–6 `mixer_ctl_set_value(..., 0)` calls back-to-back and immediately calling `_exit(0)` (relying on the kernel to close the open PCM file descriptors).

Look at what happened inside the 4-slot ring:
1. Five rapid mixer writes filled all 4 slots of `sblock 5-10` faster than the DSP could drain them → kernel logged `sblock_get 5-10 is empty!` (`-61`, `ENODATA`).
2. `_exit()` closed the PCM streams *after* the mixer routes were already torn down and while `5-10` was congested → `pcm_close()` timed out (`-62`, `ETIME`).
3. `sblock 5-12` leaked all 4 TX descriptors (`txpool_count: 0`), permanently wedging cellular playback until a full modem reboot!

### The Correct Ordered Teardown
1. **Stop active streams first:** Call `pcm_stop(g_pb)` and `pcm_stop(g_cap)`, then pause **20 ms** so the DSP finishes draining in-flight buffers cleanly (`TRIGGER_STOP` returns `0`).
2. **Pace bounded IPC ring writes:** Reset each mixer control to `0` with a **10 ms** sleep (`usleep(10000)`) between calls so the 4-slot `sblock 5-10` ring always has free slots.
3. **Prefill on start & XRUN:** Write 2 silence periods (80 ms) after initial `pcm_prepare()`, and 1 silence period (40 ms) after any XRUN recovery, so DMA never starts empty.

> **[Hardware / Hobbyist Track]**
> On any Linux laptop, run `cat /proc/asound/card*/id` to see your own sound card names (for example, `PCH`, `Device`, or `Loopback` after `sudo modprobe snd-aloop`). On the UNISOC modem, `cat /sys/kernel/debug/sipc/sblock` prints live `txpool_count` counters for `5-10` and `5-12`—always check physical counters before guessing!

> **[Grad / Honors Extension]**
> Notice the general systems principle behind `sblock 5-10`/`5-12`: **backpressure-free control rings require explicit host-side pacing and strict dependency-ordered teardown**. When a userspace process exits via `_exit()`, the kernel closes file descriptors in ascending numeric FD order—not hardware dependency order. If `mixer` (FD 3) closes before `pb` (FD 4) or `cap` (FD 5), or if a ring's credit pool is exhausted by unpaced bursts, the peer firmware state machine can wedge irreversibly.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Continue to [Module 06: Telephony, Asterisk ARI, AudioSocket & Goertzel DTMF](../06-telephony-ari-audiosocket-and-dtmf/lesson.md).
