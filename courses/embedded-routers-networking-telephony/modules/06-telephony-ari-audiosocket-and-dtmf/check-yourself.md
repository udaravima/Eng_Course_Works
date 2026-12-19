# Check Yourself — Module 06

Answer each question in your own words before opening the answer.

---

### Question 1
Why can sending `POST /channels/mt42-em/play` immediately after `POST /channels/externalMedia` returns `200 OK` fail with `404`?

<details>
<summary>Show answer</summary>

Asterisk returns `200 OK` as soon as the channel object is created, *before* the channel asynchronously enters the Stasis application. You must wait for the `StasisStart` WebSocket event for `mt42-em` before issuing any playback or bridge commands on it.

</details>

---

### Question 2
What goes wrong when you cancel a single Asterisk ARI playback containing `media=sound:pls-hold-while-try,tone:ring` while the voice prompt is still playing?

<details>
<summary>Show answer</summary>

Cancelling a multi-URI playback while item 0 is active causes Asterisk to advance to item 1 (`tone:ring`, which loops forever), blocking `addChannel` and causing one-way or missing audio on fast-answering extensions. Using two separate 1-URI playbacks with distinct IDs and cancelling both solves it.

</details>

---

### Question 3
Why is casting `(const int16_t *)(rb + offset + 3)` on an AudioSocket frame a bug in C?

<details>
<summary>Show answer</summary>

Because the AudioSocket TLV header is 3 bytes (odd), the payload often starts at an odd memory address. Dereferencing a misaligned `int16_t *` is Undefined Behavior in C (caught by UBSan on x86 and causing `SIGBUS` crashes on strict-alignment MIPS/ARM CPUs). Copying with `memcpy()` into an aligned array is safe.

</details>

---

### Question 4
Why does `trunkd` inject mid-call DTMF digits via ARI `POST /ari/channels/<id>/dtmf` instead of sending AudioSocket `0x03` frames from `modemaudio`?

<details>
<summary>Show answer</summary>

In Asterisk's `app_audiosocket`, `0x03` DTMF frames are one-way (Asterisk → server); sending `0x03` from the AudioSocket server back to Asterisk drops the call. ARI `POST /ari/channels/<id>/dtmf` cleanly injects DTMF into the bridged channel (delivering RFC 4733 to SIP phones or `0x03` to downstream AudioSocket apps).

</details>
