# Module 07: Voice over 4G, and How to Read Logs

> **Goal:** Understand how a phone call and its key presses travel over 4G, and learn to read a program's diary (its *log*) so well that you can solve a real mystery with it.
>
> **Time:** two sittings of about 40 minutes. Stop after Section 4 if you like.
>
> **Before you start:** nothing. You don't need Modules 01–06. Every word is explained here.

---

## 1. The Mystery

A person rings a house. A small computer answers and says *"Extension… beep"*. The person presses `1` `0` `0`, the number of the phone in the hall.

Nothing happens. Ten seconds later the hall phone rings anyway, because the computer got tired of waiting.

So we looked at what the computer wrote down. Not one key press. We tried again, four calls in all, and the result was the same each time.

The easy conclusion is *"the keys never arrived"*. **It was wrong.** All the keys had arrived. In the last call we pressed 15 keys, and all 15 were written down, in the right order, in a different place. We had been reading the wrong diary.

This lesson explains both halves of that story: where the keys went, and how you find out.

---

## 2. Who Is Who in This Story

Six parts pass the call along, like people in a line:

```text
 the caller's    the phone      the radio      a small         the router's     the phone
 mobile phone -> company's   -> chip in     -> program      -> programs      -> in the hall
                 network        our modem      on the modem    and Asterisk
                                               (modemaudio)    (mobiled, trunkd)
```

| Part | What it is |
| :--- | :--- |
| **Modem** | The part with the SIM card. It talks to the mobile network by radio. Here it's a small computer of its own, built into the router. It runs Linux, a free operating system, just like the router does. |
| **Radio chip** | The part of the modem that does the actual radio work. It runs its own software, made by the chip's maker. |
| **`modemaudio`** | Our small program on the modem. It takes the caller's sound and passes it on to the router. |
| **`mobiled`** | Our program on the router that tells the modem "answer" or "hang up". |
| **`trunkd`** | Our program on the router that decides what happens to the call. |
| **Asterisk** | A free phone-system program. It plays the voice, rings the hall phone, and connects the two sides. |

Keep one thing in mind: **each part sees only what is handed to it.** That's the key to the whole mystery.

---

## 3. A Phone Call Has Two Jobs

Every phone call needs two things:

1. **Signalling:** messages *about* the call. "It's ringing." "They answered." "They hung up."
2. **Sound:** the voices.

2G and 4G do the second job very differently.

| | A call on 2G | A call on 4G (*VoLTE*, "voice over LTE") |
| :--- | :--- | :--- |
| **What the network is made for** | Phone calls. It keeps a fixed slice of the radio for you, for the whole call. | Data only. It has no slice for calls. |
| **How your voice travels** | In that slice. | Cut into small pieces, 50 a second, each sent as a **packet** (a small parcel of data with an address on it). |
| **Who sets the call up** | The phone network itself. | A separate service called **IMS** that the phone signs in to. |

Two names you'll meet again:

- **LTE** is the technical name for 4G.
- **RTP** ("real-time transport protocol") is the standard way to put sound into packets. Each packet carries about 20 ms of sound, a number, and a time.

---

## 4. How a Key Press Travels

Now press `5` during a call. What does the other side get?

**When the other side is on 2G: a beep in the sound.** Each key has its own beep, made of two tones at once. For `5` they are 770 Hz and 1336 Hz (Hz = waves per second). This is called **DTMF**, "dual-tone multi-frequency". The surprise is who makes the beep: a 2G phone only sends a short message, "key 5 down", and the network's exchange turns it into the beep that the other side hears. (It's in the mobile standard, document TS 23.014, Section 6. The group that writes these standards is called *3GPP*.)

Our program `modemaudio` listens for those beeps. It asks, for each of the eight possible tones, "how much of this tone is in the sound right now?" The method is called the *Goertzel algorithm* ([Module 06](../06-telephony-ari-audiosocket-and-dtmf/lesson.md) shows how it works).

**When the call is on 4G: a small packet that says "key 5".** No beep. The packet travels in the same stream as the sound, between the sound packets, but with a different label. The standard is called RFC 4733 (an *RFC* is a public document that describes how the internet does something). The whole message is 4 bytes:

```text
 | 5 | end? volume | how long so far |
  1 byte   1 byte        2 bytes
```

| | On 2G | On 4G |
| :--- | :--- | :--- |
| What reaches us | a beep, mixed into the sound | a packet: "key 5" |
| How to find it | listen for two tones | read the packet |
| Who can find it | anyone who gets the sound | only the part that opens the packets |

That last row solves the mystery. On 4G, the radio chip opens the packets. It hands the *sound* on to us, and the key packets stay behind.

### Shouldn't the chip make a beep out of it?

It may, but it doesn't have to. The mobile standard says this about a phone that receives key packets: it "may convert the telephone events into audible DTMF tone-pairs. There is, however, no requirement". (3GPP TS 26.114, Annex G.)

### Why one key makes many packets

Packets can get lost on the way. So the phone doesn't say "key 5" once. It repeats it at a steady rhythm while you hold the key, each time with a longer "how long so far". When you let go, it should send the last packet three times, to be safe.

**So one key press is many packets, on purpose.** Remember this. It's the trap in Section 8.

> **Halfway.** Good place for a break. Can you say in one sentence why a program that listens for beeps hears nothing on 4G?

---

## 5. What a Log Is

A **log** is a program's diary. The program writes one line each time something happens that its author found worth noting.

Three things follow from that, and beginners trip over all of them:

1. **A log holds what that program saw.** Not what happened.
2. **Somebody chose what to write.** If the author didn't think of it, it isn't there.
3. **There are several logs**, because there are several programs, and each sees a different part.

| Diary | Who writes in it | What you find there |
| :--- | :--- | :--- |
| The router's **system log** | Many programs share it. They hand their lines to one small program that adds the time and the name. | the steps of the call |
| The **call list** (`calls.csv`) | `mobiled`, one row after each call | when, who, how long |
| The **chip's log** | the radio chip's own software | everything the chip does: about 2 million bytes a second during a call |

Most logs also have a size limit. When a log is full, the oldest lines go. So a log from last week may simply be gone.

---

## 6. Reading One Line

Here are real lines from the call. (We took out the date and the phone number, and put stand-ins for the numbers in brackets. Nothing else was changed.)

```text
10:11:53 daemon.info mobiled[1001]: edge > RING <masked>
10:11:53 daemon.info trunkd[1002]: edge < RING <masked>
10:11:53 daemon.info trunkd[1002]: edge > ANSWER direct
10:11:53 daemon.info mobiled[1001]: edge < ANSWER direct
```

Cut a line into its parts, from left to right:

| Part | Example | Meaning |
| :--- | :--- | :--- |
| **Time** | `10:11:53` | when the line was *written* |
| **Kind and level** | `daemon.info` | written by a background program (*daemon*), and only for information. `warning` or `err` would be more serious. |
| **Program** | `mobiled[1001]` | who wrote it. The number is the one that the system gave to the running program (*process id*). It changes when the program restarts. |
| **Direction** | `edge >` | `>` = I sent this. `<` = I received this. `edge` is the name of the line between `mobiled` and `trunkd`. |
| **Message** | `RING <masked>` | what was said |

Now read the four lines as a conversation. `mobiled` says "it's ringing". `trunkd` hears it and says "answer it". `mobiled` hears that.

Four traps, all from this one call:

- **The same event shows up twice.** Lines 1 and 2 are one message, seen from both ends. There was one ring, not two. (Seeing both ends is useful, too: if you find the `>` but no `<`, the message got lost between them.)
- **The time is when it was written, not when it happened.** Another program, the one that handles text messages, wrote "a call is ringing" at `10:11:57`. By then the call had been answered for 4 seconds. It had read the modem's notice late, and it stamps its own time on it.
- **A program can quote another.** `mobiled[1001]: modemaudio: modemaudio: connected` was written by `mobiled`, but the words are from `modemaudio`. That program runs on the modem and has no access to the router's log, so `mobiled` passes its lines on.
- **An ordinary event can sound like an error.** At the end of the call you find `send failed (Asterisk gone)`. It only means that the call was over and Asterisk closed its side first.

### Numbers need units

This line comes from `modemaudio`, every 5 seconds:

```text
10:12:03 … modemaudio:   10 s  to-Asterisk 504 frames (peak 557)  from-Asterisk 84 frames (peak 16) …
```

- `to-Asterisk` is the **caller's** sound, on its way into the house. `from-Asterisk` is what the caller hears.
- A **frame** is 20 ms of sound. The count goes up from the start of the call: 504 × 20 ms = 10.08 s. It fits the `10 s`, so no sound is missing.
- **peak** is the loudest moment *since the last such line*. The scale ends at 32,767, the biggest number that fits. So 557 is very quiet: under 2 % of full scale.

Now you can test the beep theory yourself. Our beep detector needs a strength of at least 150 for each of the two tones, so a beep would push the peak to about 300 or more:

| Until second | Peak of the caller's sound | What was going on |
| ---: | ---: | :--- |
| 5 | 0 | the voice says "Extension… beep"; `1 0 0` pressed around the end of this |
| 10 | 557 | |
| 15 | 216 | the hall phone rings |
| 20 | 4,964 | the hall phone was picked up at second 17 |
| 25 | 553 | the two sides are connected |
| 30 | 255 | from about here on, the twelve other keys |
| 35 | 6 | more keys |

(How do we know when the keys were pressed? It's an estimate. Section 7 shows how.) Look at the last rows. Keys were being pressed, and the peak was 255, then 6. A peak of 6 is silence. **There can't be a beep hidden in silence.** The rows with 557 and 553 don't prove it alone. For those we only know that the detector found no beep.

---

## 7. Laying Two Logs Side by Side

One log says "nobody pressed a key". The other says "15 keys". To compare them, you have to know which moment in one belongs to which moment in the other.

**Find one event that both have seen.** Here it was easy to arrange: a small script waited for `RING` in the router's log, and started to read the chip's log in that moment.

The key lines in the chip's log carry **no time**, though. All we have is how many bytes came before them. The log ran at about 2 million bytes a second, so we can estimate: position ÷ 2,000,000 = seconds. (The script looked for the ring only once a second, so the true times can be up to a second later.)

| Position in the chip's log | Estimate | Key | The router's log around that time |
| ---: | ---: | :--- | :--- |
| 6.9 MB | about 3.5 s after the ring | `1` | second 0: "Extension… beep" is started |
| 8.4 MB | about 4 s | `0` | nothing |
| 9.3 MB | about 5 s | `0` | nothing |
| | | | second 10: gives up waiting, rings the hall phone |
| 50.8 MB | about 25 s | `1` | second 17: picked up; the two sides are connected |
| 72.2 MB | about 36 s | `#` | second 38: the call ends |

(MB = a million bytes.) These are estimates, probably a few seconds off. Say so when you write such a table. An estimate that looks like a measurement will mislead the next reader, and that's often you.

Now the damage is easy to see. By about second 5 the caller had said which phone they want. The computer didn't know, waited out its 10 seconds, and rang the default phone.

### "It isn't in the log" is not "it didn't happen"

This is the most important idea in this lesson. When a log is silent, ask:

> **If it *had* happened, would this program have seen it, and would it have written it down?**

Only if both answers are yes does the silence prove something. We got this wrong twice on the way:

1. *"Nothing in the modem passes the keys on."* We had searched the Linux programs on the modem, and that was true for them. But the radio chip has software of its own, and that did read the keys. We had looked in one room and spoken about the whole house.
2. *"The chip can turn keys into beeps, but that seems to be switched off."* It sounded right, since there were no beeps. Then we saw the chip's own line: `playDtmf:1`. So it's switched **on**, and yet no beep reaches us. Why not? We don't know. An honest "we don't know" is worth more than a neat wrong answer.

---

## 8. Nine Lines, One Key

Here is the first key press in the chip's log, complete. The number on the left is the position in bytes.

```text
6861982  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:0 playDtmf:1
6862055  [IMS]ve: [DTMF]Start Play: dtmf_key:1,duration:1000,isStarted:0
6921861  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
6961873  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
7000010  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
7061267  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
7083874  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
7132751  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
7154228  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
7180130  [IMS]ve: [DTMF] Decode digit=1, coderType=8 status:256 playDtmf:1
7180203  [IMS]ve: [DTMF]: Stop DTMF playing, status=256
7180255  [IMS]ve: [DTMF]Stop Play: isStarted=1
```

How many times was `1` pressed? **Once.** Section 4 told you why: one press is many packets, and the chip writes one line for each packet.

What the parts mean:

| Part | Meaning | How sure are we? |
| :--- | :--- | :--- |
| `[IMS]ve:` | the part of the chip's software that wrote the line. IMS is the 4G voice service from Section 3. | `IMS`: likely. What `ve` stands for: we don't know. |
| `digit=1` | the key. 10 is `*` and 11 is `#`. | sure: RFC 4733 has the same numbers, and the test call fits |
| `status:0` | the first packet of a press. In a long hold it probably can come again ([CS-06](../../case-studies/cs-06-keys-through-another-door.md)) | our conclusion from the pattern |
| `status:256` | the same press goes on | our conclusion from the pattern |
| `playDtmf:1` | "make a beep" is switched on | likely, from the name |
| `coderType=8`, `duration:1000` | | we don't know |

So the work is to turn **lines** into **events**. These signs tell you that a new press begins:

- the digit is a different one, or
- the line says `status:0`, or
- a `Stop` line came just before, or
- there was a long silence.

Why four signs, when `status:0` would be enough? Because lines go missing. Here is all that was left of key `4`:

```text
56065479  [IMS]ve: [DTMF] Decode digit=4, coderType=8 status:256 playDtmf:1
```

One line, and not even the first one. In the whole call, 15 presses left 82 `Decode` lines, and only 4 of the 15 still had their `status:0` line. **A program that waits for `status:0` would have found 4 keys out of 15.**

---

## 9. Holes in the Log, and Old News

### Why lines go missing

The chip doesn't keep its log. It puts each entry (we call it a **record**) into a small piece of memory, a **buffer**, and you have to fetch it from there. When the buffer is full, records are lost.

Think of a sink with the tap running. If you scoop slower than the tap runs, it spills over. How long do you have?

- The tap: about 2,000,000 bytes a second during a call.
- The sink: we don't know its exact size. Our best estimate is 100,000 to 400,000 bytes.
- 100,000 ÷ 2,000,000 = 0.05 s. 400,000 ÷ 2,000,000 = 0.2 s.

**A reader that pauses for a fifth of a second can lose records.** Ours sent everything through two connections, from the modem to the router and from there to a laptop. The first three keys had 9 lines each. Later ones had 1 to 8.

### How to notice a hole

Fewer lines alone prove little. Perhaps those keys were just pressed for a shorter time. The missing `status:0` lines are better proof, because each press must have a first packet.

There's a much better way. The chip numbers its records: 1, 2, 3 and so on. If you read

```text
… 5001, 5002, 5006, 5007 …
```

then three records are missing: 5003, 5004 and 5005. You can count your losses exactly. For our call we have no exact count: we understood these numbers only later, and by then we had deleted the recording, because it held private data. The next reader can count.

One more trap: the chip keeps two kinds of records, each with its own numbers. In one kind the numbers *never* show a gap, not even between two separate recordings. If you check only that kind, all looks perfect. **Before you trust a counter, find out if it can show the fault you're looking for.**

### Old news at the start

Open the chip's log, and the first thing you get is old: whatever was left in the buffer from before. If the last call was yesterday, those could be yesterday's keys.

Where does the old part end? Our first idea was "at the first big jump in the numbers". One look seemed to confirm it. Then we measured four times:

| Read | Jump in the numbers after … bytes | Numbers skipped |
| ---: | :--- | :--- |
| 1 | 257,237 **and** 403,545 | 1,820,194 and 3,852 |
| 2 | 240,413 | 5,440 |
| 3 | 216,062 (1.7 s after the start) | 104,483 |
| 4 | 104,481 (2.1 s after the start) | 411 |

Read 1 has **two** jumps. A reader that trusts the first one would take old records for new ones. Reads 3 and 4 also rule out "wait half a second".

The plan is now simpler and safer: ignore the first 768,000 bytes, which is less than half a second of log during a call, or the first 4 seconds if the log is slow. During a call, the byte limit comes first, so the reader is blind for less than half a second. A key pressed in that moment would be missed, but nobody has even heard the "beep" by then. This is a design decision and has not been tested on the modem yet.

The lesson for you: **one measurement gives you an idea. It doesn't give you a rule.**

---

## 10. Your Routine for Any Log

1. **Write down your question.** "Did the key arrive?", not "what's in the log?".
2. **Ask who could have seen it.** List the programs along the way. Which one writes a log?
3. **Find the time.** Look only at that minute.
4. **Read line by line:** time, program, direction, message. Say it as a sentence.
5. **Turn lines into events.** Which lines belong together?
6. **Look for holes and old news.** Is there a counter? Where does the fresh part begin?
7. **Write down three lists:** what I saw, what I conclude, what I don't know.

Number 7 is what separates an engineer from a guesser.

> **[Hardware / Hobbyist Track]**
> Try steps 3 and 4 on your own computer now. On Linux: `journalctl -n 20` shows the last 20 lines of the system log. On a Mac: `log show --last 1m | head -20`. On an OpenWrt router: `logread | tail -n 20`. All of these only read.
> The chip log's record layout is in the [Hardware Blueprint, Section 7](../../reference/hardware-blueprint.md#7-the-radio-chips-log), and the commands are in the [Cookbook, Phase F](../../reference/reproduction-cookbook.md#phase-f--reading-logs-read-only).
> **Logs hold private data:** phone numbers, and the keys people press, which may be PINs. Keep raw recordings out of Git, and delete them when you're done.

> **[Grad / Honors Extension]**
> 1. **"In-band" has two meanings.** In classic telephony it means "as a tone inside the audio". TS 26.114 Annex G calls the key packets "inband" because they share the IP address, the port and the RTP stream with the speech, and differ only in the *payload type* number. Always ask: in which band?
> 2. **The right way to tell presses apart.** All packets of one event carry the same RTP timestamp (RFC 4733, Section 2.2.1), so whoever sees the packets can group them without guessing. The log line leaves the timestamp out. That's why we need signs like silence and stop lines, and why two quick presses of the same key can't always be told apart once lines are lost.
> 3. **A guess you could test.** RFC 4733 sets the *marker bit* only on the first packet of an event. `status` changes from 0 to 256 at just that place. It may come from that bit, or it may be an internal code. What recording would settle it? (In a [public sample capture](https://wiki.wireshark.org/SampleCaptures), `SIP_DTMF2.cap`, you can see the marker bit do exactly this. The [Reading Plan](../../READING_PLAN.md), Session 7, shows how.)
> 4. **How much is lost?** Let the buffer hold $B$ bytes, the log run at $r$ bytes per second, and the reader stop for $s$ seconds. Nothing is lost while $s \le B/r$. After that, $r s - B$ bytes are. With $r = 2 \times 10^6$, $B = 2.5 \times 10^5$ and $s = 1$, that's 1.75 MB. A bigger buffer on the reader's side can't help: the loss happens before the data reaches it. Reading on the modem itself can.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Do [Lab 05: Chip Log Detective](../../labs/lab-05-chip-log-detective/README.md). You'll write the program that finds the 15 keys.
3. Read [CS-06: The Keys That Came Through Another Door](../../case-studies/cs-06-keys-through-another-door.md), the same story told as an investigation.
4. Now that the keys arrive, what do you do with them? [Module 08](../08-phone-menus-that-fail-safe/lesson.md) builds a phone menu on top.
5. New here? [READING_PLAN.md](../../READING_PLAN.md) tells you what to read next, in small steps.
