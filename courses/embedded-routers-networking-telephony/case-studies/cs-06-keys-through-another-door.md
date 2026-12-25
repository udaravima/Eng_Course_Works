# CS-06: The Keys That Came Through Another Door

## 1. Context & Setup
A home phone system answers calls on its SIM card. The caller hears *"Extension… beep"* and types the number of the phone they want, for example `1 0 0`. A small program on the modem (`modemaudio`) listens to the caller's sound and finds the keys by their beeps. (Those beeps are called **DTMF**: each key is two tones at once.)

This worked on 2G. Then the line moved to 4G, and calls became *voice over LTE*: the sound travels as data packets.

## 2. The Symptom
Callers could no longer choose a phone. Whatever they pressed, they waited 10 seconds, and then the default phone rang.

In four test calls, our log had no line about a key at all. The calls themselves went through as always.

## 3. The Misleading Clues
1. **"The beep detector is bad."** It had been before ([CS-04](./cs-04-audiosocket-dtmf-and-amr-twist.md)), so it was the first suspect. But the log also notes how loud the caller's sound is (*peak*, on a scale to 32,767). In the last call, while keys were being pressed, one 5-second stretch had a peak of 6. That's silence. (The peak is measured before our program filters anything, so a beep would show.) Nobody can detect a beep that isn't there.
2. **"Nothing in the modem passes the keys on."** We searched all the Linux programs on the modem and found nothing that handles incoming keys. The search was right. The conclusion was too big: the radio chip runs *its own* software, and we hadn't looked there.
3. **"The chip could make a beep, but that's switched off."** The chip's software contains such an option, and we heard no beep, so it seemed to be off. Later we saw the chip's own log line: `playDtmf:1`. It was on. Why the beep never gets into our sound is still not known.

All three have the same shape. **A true observation in one place was turned into a statement about everything.**

## 4. Telemetry & Ground Truth
**First, theory.** On 4G, a key press isn't a beep. The phone sends small packets that say "key 5" (RFC 4733). The phone that receives them may turn them into a beep, but no standard forces it to (3GPP TS 26.114, Annex G). So the question changed from *"why don't we hear the beep?"* to *"who opens those packets?"* Only the radio chip can.

**Then, a sign.** The chip's software contains the text `[DTMF] Decode digit=%d`. A program that has such a sentence can write it somewhere. The chip has a log of its own.

**Then, the test.** We read the chip's log *during* a call, and pressed `1 0 0` and then all twelve keys:

```text
[IMS]ve: [DTMF] Decode digit=1, coderType=8 status:0 playDtmf:1
[IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
…
[IMS]ve: [DTMF] Decode digit=11, coderType=8 status:256 playDtmf:1
```

All 15 keys were there, in the right order (10 is `*`, 11 is `#`).

**What made this test good:** we knew the answer beforehand. Twelve different keys in a fixed order can't appear by chance.

## 5. Root Cause & Fix
**Cause:** on 4G, keys arrive as packets. The radio chip reads them and doesn't pass them on, neither as a beep nor as a message on the command port that we checked. Our software only listened for beeps.

**Fix (short presses work in live calls; for long ones, see below):** a reader on the modem that takes the keys from the chip's log. The log makes that harder than it sounds:

| Trap | What a simple reader would do | What the design does |
| :--- | :--- | :--- |
| One press makes many lines | report nine keys for one | groups lines into presses |
| Lines go missing. Over two connections, 11 of 15 presses lost their first line. | wait for `status:0` and miss 11 keys | reads on the modem itself, and doesn't depend on the first line |
| The start of the log is old, with one *or two* jumps in the numbers | report a key from an earlier call | skips the first 768 kB, or 4 s if the log is slow (a design choice) |

**Then a live test found what the laptop tests hadn't.** The caller pressed `1 0 0` and held the `1` for about 2.5 seconds. The reader reported `1` seventeen times. In another call with a similar hold, it reported it once.

Our rule said: *another `status:0` for the same key is a new press.* That came from a call with short presses only. So the chip must have written that line again and again during the hold. We say "must have" because we had only the final count. Nobody had recorded the lines.

**The first fix was a guess, and it failed.** We said: no finger is faster than 50 ms, so the same key counts again only after a pause of about 50 ms. It sounded safe, because it needed no explanation from the chip. In the next bad call a held `1` still counted six times. We had also built in a counter for how often the new rule stepped in, and it said **zero**. That one number showed that the guess was wrong, and not just the limit a little too small.

**Then we stopped guessing and recorded.** A small recorder wrote down every key line during six more calls with a long hold. All six went well, so we still have no recording of a bad call. But they showed two things:

- **Our fix was nearly harmful.** The pause in a quick `0 0` was 84 ms, and in the unit we measure (bytes of log) it was only 10 % above our limit. A slightly faster finger would have turned `100` into `10`.
- **There are two kinds of `Stop` line.** In 17 of 18 presses, `Stop` came in the same moment as the last key line: the finger was lifted. Once it came 238 ms later: the last packets were lost, and the chip gave up waiting.

The rule we use now is built on the second point:

| What the log shows | What it means | The same key again is |
| :--- | :--- | :--- |
| `Stop` at once | the finger was lifted | a new press |
| `Stop` late, after a press of 0.4 s or more | packets are missing, the finger is still down | the same press |
| `Stop` late, after a short tap | the end of the tap was lost | a new press |

**Where this stands: open.** The rule passes all recordings, also when we cut half a second out of a hold. But no live call has tested it with packets that really went missing. That missing packets caused the two bad calls is a theory: it fits one of them well and the other only partly. Seven of nine long holds came through right with the *old* rules, so one more good call proves nothing. A call counts as proof only if the number of keys is right **and** the counter shows that the new rule stepped in.

**Principles:**
- **A rule learned from one kind of input holds for that kind.** Test the other kinds too: long, short, fast, slow.
- **Record before you repair.** We changed a number without having seen the lines that caused the error.
- **Let a fix report whether it did anything.** "It works now" and "it wasn't needed this time" look the same from outside.
- **Silence in a log is evidence only if that program would have seen the event and would have written it down.**
- **When the technology below you changes, ask again which path your data takes.** A call on 4G looks just like a call on 2G from the outside. But the keys had moved.
- **Test with an input whose answer you know.**

## 6. Try It Yourself
In [Lab 05](../labs/lab-05-chip-log-detective/README.md) you write that reader for a synthetic log, and then run your grouping on the 105 real key lines of this call. The section *Break It on Purpose* lets you make the traps above yourself.

The background is in [Module 07](../modules/07-voice-over-4g-and-reading-logs/lesson.md).
