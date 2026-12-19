# Lab 04: AudioSocket Ring Buffer, Goertzel DTMF & `sblock` Bug Hunt

> **Linked Modules:** [Module 05: Real-Time Audio, ALSA & DSP IPC](../../modules/05-realtime-audio-alsa-and-dsp-ipc/lesson.md) & [Module 06: Asterisk ARI, AudioSocket & Goertzel DTMF](../../modules/06-telephony-ari-audiosocket-and-dtmf/lesson.md)
> **Estimated Time:** 75–90 minutes
> **Tools:** GCC/Clang with ASan + UBSan, `make` (`-lm`)

## Goal
Implement and verify three real-time audio components in C under strict sanitizers (`-fsanitize=address,undefined`):
1. **Aligned AudioSocket TLV Parsing & Bounded Ring Buffer:** Safely extract `S16_LE` audio samples from an **odd memory offset** (3-byte TLV header) using `memcpy()` without triggering UBSan alignment errors, and trim queued audio from `QHIGH = 1280` down to `QLOW = 640` samples.
2. **Cellular-Safe Goertzel DTMF Detector:** Compute Goertzel power across the 8 DTMF frequencies ($N = 102$, $f_s = 8000\text{ Hz}$) with AMR-safe thresholds (`TWIST = 8.0`, `PURITY = 0.45`, `DOMINANCE = 4.0`).
3. **SIPC `sblock` Teardown Bug Hunt:** Fix `teardown_modem_audio()` so it stops PCM streams *before* pacing mixer-zero writes, preventing the 4-slot `sblock 5-10` ring from returning `-61` (`ENODATA`) or wedging `sblock 5-12`.

---

## Step-by-Step Instructions

1. Run `make -C starter test` to observe the initial failures (including the simulated `sblock -61` teardown failure!).
2. Open `starter/audio_lab.c` and complete:
   - `asock_parse_audio()`
   - `ring_push()`
   - `dtmf_detect_block()`
   - `teardown_modem_audio()`
3. Run `make -C starter test` until all tests pass cleanly with zero sanitizer warnings.

### Observable Checkpoint
```text
Lab 04 passed: AudioSocket TLV, bounded ring buffer, Goertzel AMR DTMF, sblock teardown OK
```

### Common Failure Messages
- `runtime error: load of misaligned address ... for type 'const short'`: You cast the odd-offset pointer directly instead of using `memcpy()`.
- `sblock 5-10 overflow (-61)`: You wrote 5 mixer controls without pacing (`sim_pace_10ms`) or without calling `sim_stop_pcm()` first!

---

## Tinker & Explore
1. Temporarily change `TWIST` from `8.0` down to `2.0` in your Goertzel detector and watch the cellular-twisted `'5'` test fail—seeing firsthand why landline thresholds miss mobile keypad presses.
2. Feed a synthetic `440 Hz + 880 Hz` speech-like harmonic into `dtmf_detect_block()` and confirm it returns `0` (no talk-off).
3. Try removing `sim_stop_pcm()` from `teardown_modem_audio()` and watch `sblock 5-12` wedge (`txpool_count == 0`).
