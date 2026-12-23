# Check Yourself — Module 07

Answer each question in your own words before you open the answer. If one is hard, the section to reread is named in the answer.

---

### Question 1
A program listens to the caller's sound for beeps. It works on 2G and hears nothing on 4G. Why?

<details>
<summary>Show answer</summary>

On 2G, the key reaches the other side as a beep in the sound. On 4G, the caller's phone sends small packets that say "key 5" instead. The radio chip opens those packets and passes only the sound on. There's no beep in it, so there's nothing to hear. (Section 4)

</details>

---

### Question 2
You see these two lines. How many times did the phone ring?

```text
10:11:53 daemon.info mobiled[1001]: edge > RING <masked>
10:11:53 daemon.info trunkd[1002]: edge < RING <masked>
```

<details>
<summary>Show answer</summary>

Once. `mobiled` sent the message (`>`) and `trunkd` received it (`<`). It's one event, seen from both ends. (Section 6)

</details>

---

### Question 3
A line says `to-Asterisk 1008 frames`. One frame is 20 ms. How long has the sound been running?

<details>
<summary>Show answer</summary>

1008 × 20 ms = 20,160 ms, which is about 20 seconds. The count runs from the start of the call. The `peak` next to it doesn't: it covers only the time since the last such line. (Section 6)

</details>

---

### Question 4
Your friend says: "There's no key in the router's log, so the caller didn't press one." What do you ask?

<details>
<summary>Show answer</summary>

"If they *had* pressed one, would the router's programs have seen it?" On 4G they wouldn't, because nobody hands the key packets to them. So this log's silence proves nothing. You need the log of the part that opens the packets: the radio chip. (Section 7)

</details>

---

### Question 5
Which keys were pressed here, and how often? How do you know?

```text
Decode digit=0 … status:256
Decode digit=0 … status:256
Stop DTMF playing
Decode digit=0 … status:256
Decode digit=11 … status:256
```

<details>
<summary>Show answer</summary>

`0`, then `0` again, then `#`. The stop line ends the first `0`, so the next line must be a new press, even though its `status:0` line is missing. The other digit (11 = `#`) starts the third press. (Section 8)

</details>

---

### Question 6
You read records with the numbers 70, 71, 75, 76. What happened, and how many are missing?

<details>
<summary>Show answer</summary>

Three records are missing: 72, 73 and 74. The reader was too slow, and the buffer ran over. The count is exact, but only if this counter can show a gap at all. One of the chip's two counters never does. (Section 9)

</details>

---

### Question 7
You start reading the chip's log, and at once you see somebody press `9`. Nobody has touched a phone yet. What is it?

<details>
<summary>Show answer</summary>

Old news: a record left in the buffer from an earlier call. The start of the log is always old, and there can be more than one jump in the numbers before the fresh part begins. So skip a fixed amount that is safely large enough. (Section 9)

</details>

---

### Question 8
Put each statement in the right list: *saw*, *concluded*, or *don't know*.

1. The line says `playDtmf:1`.
2. `status:0` marks the first packet of a press.
3. Why the beep doesn't reach our sound.

<details>
<summary>Show answer</summary>

1 is something we saw. 2 is a conclusion: it fits every press in the recording that still had its first line, but nobody told us so. 3 is something we don't know. (Sections 7 and 8)

</details>
