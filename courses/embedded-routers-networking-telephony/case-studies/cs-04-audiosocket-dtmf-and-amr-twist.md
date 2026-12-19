# CS-04: The Keypad Tones That Disappeared Over Cellular

## 1. Context & Setup
Our mobile trunk lets an external mobile caller dial an interactive voice app (extension `820`, backed by `app_audiosocket`) and navigate its menu using keypad tones (DTMF).

## 2. The Symptom
Two problems occurred in sequence:
1. Pressing digits on a mobile phone was frequently **missed** or **double-triggered** by `modemaudio`'s Goertzel detector.
2. Even once `modemaudio` detected the digit cleanly, extension `820` **did not receive the DTMF** mid-call!

## 3. The Misleading Clue
At first it looked like Goertzel math was buggy (even though all unit tests with clean sine waves passed 100%), and for extension `820` it looked tempting to simply send an AudioSocket `0x03` DTMF frame back from `modemaudio` into Asterisk.

## 4. Telemetry & Ground Truth
1. **Why cellular tones missed:** Real mobile networks compress voice with the **AMR codec**, which attenuates the higher column tone (increasing twist beyond 8 dB), adds quantization noise (lowering spectral purity below 55%), and introduces brief 20 ms fades mid-press. Furthermore, `modemaudio` had originally printed `INDTMF` to `stderr` instead of flushed `stdout`.
2. **Why `0x03` couldn't be sent back:** Reading Asterisk's `app_audiosocket` contract revealed that `0x03` is **Asterisk → server only**; sending `0x03` *from* an AudioSocket server back into Asterisk **immediately drops the call**!

## 5. Root Cause & Fix
1. Tuned `dtmf.c` for cellular AMR: `TWIST = 8.0`, `PURITY = 0.45`, release debounce `quiet >= 4` (51 ms), and **squelched** the outgoing PCM frame whenever `nk > 0 || det.held` so leaked audio tails never double-trigger downstream IVRs.
2. Emitted `INDTMF <digit>\n` on `stdout` with `fflush(stdout)` (keeping diagnostics on `stderr`).
3. When bridged (`TS_IN_BRIDGED` / `TS_OUT_BRIDGED`), `trunkd` forwards `INDTMF` via ARI `POST /ari/channels/<bridged_chan>/dtmf?dtmf=<digit>&duration=100`, which cleanly injects `0x03` into `820` (and RFC 4733 into SIP phones).

## 6. Try It Yourself
Test the cellular-twisted `'5'` tone (7.6 dB twist) and `425 Hz` dial-tone rejection in [Lab 04 (`labs/lab-04-audiosocket-and-goertzel-dtmf/README.md`)](../labs/lab-04-audiosocket-and-goertzel-dtmf/README.md).
