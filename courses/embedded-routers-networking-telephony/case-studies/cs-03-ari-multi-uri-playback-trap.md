# CS-03: The Cancelled Prompt That Turned Into Endless Ringing

## 1. Context & Setup
When an allow-listed mobile called our house SIM and dialed an internal extension (like `811`, an instant-answer voice service), `trunkd` wanted to play *"Please hold while I try that extension"* followed by a ringback tone while the extension rang.

## 2. The Symptom
Calling a ringing desk phone (`204`) worked fine. Calling an instant-answer extension (`811` or `812`) resulted in **one-way or missing audio**—the extension never heard the caller's voice!

## 3. The Misleading Clue
Because `204` worked while `811`/`812` failed, it looked like a firewall rule, an RTP codec problem, or a bug in the `811`/`812` voice application itself.

## 4. Telemetry & Ground Truth
Inspecting audio peak amplitudes and Asterisk ARI logs exposed what actually happened:
- `trunkd` had started a **single** multi-URI playback:
  `id = mt42-pb`, `media = sound:pls-hold-while-try,tone:ring`
- Extension `811` answered 100 ms later—while item 0 (`pls-hold-while-try`) was still playing.
- `trunkd` sent `DELETE /ari/playbacks/mt42-pb` and then tried to bridge the channels.
- **Asterisk's multi-URI rule:** Cancelling a multi-URI playback while item 0 is active cancels only item 0 and **advances to item 1 (`tone:ring`, which runs forever!)**—generating a continuous peak-18868 sine wave and blocking `addChannel`!

## 5. Root Cause & Fix
Never bundle a finite voice prompt and an infinite tone under one `playbackId`.
- Split every multi-URI playback into **separate single-URI playbacks** with distinct IDs (`mt<seq>-try` for `sound:pls-hold-while-try`, `mt<seq>-rb` for `tone:ring`).
- On answer, cancel **both** playback IDs explicitly *before* creating the bridge and calling `addChannel`.
- Also gate the initial prompt on `StasisStart` for `mt<seq>-em` rather than HTTP `200 OK`.

## 6. Try It Yourself
Implement and test the split playback cancellation and `StasisStart` gate in [Lab 03 (`labs/lab-03-pure-fsm-and-event-loop/README.md`)](../labs/lab-03-pure-fsm-and-event-loop/README.md).
