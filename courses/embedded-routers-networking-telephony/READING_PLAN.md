# Reading Plan: From Zero to "I Can Read These Logs"

You're keen, you're busy, and you're new to phones, mobile networks and small Linux computers. This plan is for you.

**How it works**
- Each session takes 30 to 60 minutes. It has **one goal**, something to **read**, one thing to **do**, and **one question** you should be able to answer at the end.
- Do them in order. If you can answer the question, go on, even if parts of the text are still foggy.
- Two or three sessions a week is a good pace. That's six to nine weeks for all of it.
- **Stuck for 20 minutes?** Look at the solution, understand it, close it, and write it again yourself. That isn't cheating.
- Keep one page of notes with three lists: *what I saw*, *what I conclude*, *what I don't know yet*.

**Only have time for three sessions?** Do 1, 2 and 3. They give you the whole idea.

**Skip all of this at first:** every box marked `[Grad / Honors Extension]`, Modules 02 and 03, Labs 01 to 04, the capstone, and the `reference/` folder (that's for looking things up). The list at the end says when to come back.

---

## Part 1: The Mystery (Sessions 1–5)

You start with a real puzzle. The theory comes when you need it.

### Session 1: Find three key presses (30 min)
- **Goal:** read a real log and get something out of it.
- **Read:** [Module 07](./modules/07-voice-over-4g-and-reading-logs/lesson.md), Section 1 (the mystery), then the short part "Why one key makes many packets" at the end of Section 4, then Section 8 (nine lines, one key). A **packet** is a small parcel of data. Skip the words you don't know yet. Sessions 2 to 4 explain them.
- **Do:** open [the real key lines](./labs/lab-05-chip-log-detective/fixtures/real-key-lines.txt). In the first 36 lines, mark where each key press begins and ends. Which three keys were they? Then find the key that left one single line.
- **You can now answer:** why are nine lines only one key press?

### Session 2: How a call travels (40 min)
- **Goal:** know the path from the caller's phone to the phone in the house.
- **Read:** Module 07, Sections 2 to 4.
- **Do:** draw that path on paper from memory. Mark where a key press stops on 4G.
- **You can now answer:** why does a program that listens for beeps work on 2G and hear nothing on 4G?

### Session 3: Read one line properly (45 min)
- **Goal:** take any log line apart.
- **Read:** Module 07, Sections 5 and 6.
- **Do:** show the last 20 lines of *your own* computer's log. Linux: `journalctl -n 20`. Mac: `log show --last 1m | head -20`. Pick three lines and split each into time, program and message. It's fine if you don't understand the messages.
- **You can now answer:** two programs both wrote "RING" in the same second. Why was there only one ring?

### Session 4: Silence, holes and old news (45 min)
- **Goal:** know when a log misleads you.
- **Read:** Module 07, Sections 7, 9 and 10. Then answer [the questions](./modules/07-voice-over-4g-and-reading-logs/check-yourself.md).
- **Do:** write down one thing from your own life where "I didn't see it" was wrongly taken for "it didn't happen". Who else could have seen it?
- **You can now answer:** when does an empty log prove something?

### Session 5: The whole story as a detective case (30 min)
- **Goal:** see how a wrong idea is found out.
- **Read:** [CS-06](./case-studies/cs-06-keys-through-another-door.md).
- **Do:** for each of the three misleading clues, write down the one question that would have saved the time.
- **You can now answer:** why was it a good idea to press all twelve keys in a fixed order?

---

## Part 2: Do It Yourself (Sessions 6–10)

### Session 6: Four commands that read logs for you (45 min)
- **Goal:** search and count without scrolling.
- **Read:** [Data Wrangling](https://missing.csail.mit.edu/2020/data-wrangling/) from MIT's "Missing Semester", from the start to the end of "Regular expressions". Skip the rest.
- **Do:** in `labs/lab-05-chip-log-detective/fixtures/`, run these and explain each result:
  ```bash
  grep -c Decode real-key-lines.txt                          # 82
  grep -c 'status:0 ' real-key-lines.txt                     # 4
  grep -o 'Decode digit=[0-9]*' real-key-lines.txt | uniq -c
  ```
- **You can now answer:** the last command says that `0` has 18 lines in a row. How many presses are that, and why can't `uniq` know?

### Session 7: See real key packets (45 min)
- **Goal:** look at the thing that the chip opens and our program never gets.
- **Read:** nothing. Install [Wireshark](https://www.wireshark.org/), a free program that shows network packets.
- **Do:** download `SIP_DTMF2.cap` from [Wireshark's sample page](https://wiki.wireshark.org/SampleCaptures) (search the page for "DTMF"). It's a sample recording of an internet phone call. Open it and type `rtpevent` into the filter line. You see only the key packets now. Click on some of them, one after the other. Watch *Event ID*, *Event Duration* and *End of Event*, and in the RTP part *Marker* and *Timestamp*.
- **You can now answer:** which keys were pressed, and which two fields tell you where a press begins and ends?

<details>
<summary>Check your answer</summary>

`6 7 8 9 1 2 3`. That's 7 presses with 5 packets each, 35 in all. The *Marker* is set only on the first packet of a press, and *End of Event* only on the last one. The *Timestamp* stays the same for all five, so it ties them together.

</details>

### Session 8: Walk through the records (45–60 min)
- **Goal:** read a binary file with your own program.
- **Read:** [Lab 05](./labs/lab-05-chip-log-detective/README.md) up to the end of Step 1. Keep the [struct page](https://docs.python.org/3/library/struct.html) of the Python manual open, and look only at the table "Format Characters".
- **Do:** Step 1. (You only need Python 3.9 or newer. If a terminal is new to you, read [Foundations 01](../../foundations/01-environment-setup.md) first.)
- **You can now answer:** why must you step by length, and not search for the next `~~~~`?

### Session 9: Losses, old records, one line (40 min)
- **Goal:** three small functions that make your reader honest.
- **Read:** Lab 05, Steps 2 to 4.
- **Do:** write them, and run the tests after each one.
- **You can now answer:** the numbers go 10, 11, 14. What happened?

### Session 10: Lines into presses, and the real call (60 min)
- **Goal:** find all 15 keys.
- **Read:** Lab 05, Steps 5 and 6, and *Break It on Purpose*.
- **Do:** finish the program, run it on the real call, then break it in the three ways.
- **You can now answer:** why does the program look at more than one sign of a new press?

**You've solved the mystery with your own code. Take a break.**

---

## Part 3: The Sound (Sessions 11–12)

### Session 11: Make a beep (45 min)
- **Goal:** understand that sound is only a list of numbers.
- **Read:** [Module 05](./modules/05-realtime-audio-alsa-and-dsp-ipc/lesson.md), Section 1 only.
- **Do:** save this as `beep.py`, run it with `python3 beep.py`, and play `key5.wav`. Then change the two numbers to 697 and 1477. Which key is that now?
  ```python
  import math, struct, wave

  RATE = 8000                    # numbers per second, as in a phone call
  LOW, HIGH = 770, 1336          # the two tones of the key 5
  samples = [int(8000 * (math.sin(2 * math.pi * LOW * n / RATE)
                         + math.sin(2 * math.pi * HIGH * n / RATE)))
             for n in range(RATE // 2)]        # half a second
  with wave.open("key5.wav", "wb") as f:
      f.setnchannels(1)
      f.setsampwidth(2)
      f.setframerate(RATE)
      f.writeframes(struct.pack(f"<{len(samples)}h", *samples))
  print("peak:", max(abs(s) for s in samples), "of 32767")
  ```
- **You can now answer:** your beep has a peak of about 16,000. In the real call, the peak was 6 while keys were pressed. What does that prove?

### Session 12: Find a beep (45–60 min)
- **Goal:** know how a program hears a key.
- **Read:** the keypad table in [Wikipedia's DTMF article](https://en.wikipedia.org/wiki/DTMF) (it answers yesterday's question: 697 and 1477 are the key `3`). Then [Module 06](./modules/06-telephony-ari-audiosocket-and-dtmf/lesson.md), Section 4. Read the formulas as "how much of this one tone is in here?". Then [CS-04](./case-studies/cs-04-audiosocket-dtmf-and-amr-twist.md).
- **Do:** write down which two tones your own favourite key has.
- **You can now answer:** why does the program look for only eight tones, and not for all of them?

---

## Part 4: The Original Documents (Sessions 13–14)

Standards look frightening. The trick is to read one page, with a question in your hand.

### Session 13: Four bytes for a key (45 min)
- **Goal:** read a real internet standard.
- **Read:** [RFC 4733](https://www.rfc-editor.org/rfc/rfc4733.html), only three places: [Section 2.3](https://www.rfc-editor.org/rfc/rfc4733.html#section-2.3) (what's in the packet), [Section 2.5.1.4](https://www.rfc-editor.org/rfc/rfc4733.html#section-2.5.1.4) (why the last packet is repeated) and Table 3 in [Section 3.2](https://www.rfc-editor.org/rfc/rfc4733.html#section-3.2) (the key numbers).
- **Do:** write down the 4 bytes for key `#`, still held, volume 10, for 100 ms so far. (The duration counts in units of 1/8000 second.)
- **You can now answer:** where do the numbers 10 and 11 in our log come from?

<details>
<summary>Check your bytes</summary>

`0b 0a 03 20`. Event 11 is `0b`. The end bit is 0, the reserved bit is 0, and volume 10 makes `0a`. 100 ms = 800 units = `0x0320`.

</details>

### Session 14: Peek at the mobile standard (30 min)
- **Goal:** find one sentence in a very long document.
- **Read:** [3GPP TS 26.114, version 19.3.0](https://www.etsi.org/deliver/etsi_ts/126100_126199/126114/19.03.00_60/ts_126114v190300p.pdf) (PDF, 3.6 MB), **only** page 385, "Annex G". Do not read the rest. Nobody reads the rest for fun.
- **Do:** find the sentence that says a phone *may* turn key packets into a beep but doesn't have to. Then look at Table G.3.1 on the next page and find the line in which the two phones agree on key packets.
- **You can now answer:** did our radio chip break the standard by not giving us a beep?

---

## Part 5: The Box and Its Programs (Sessions 15–18)

### Session 15: Two computers in one box (45 min)
- **Goal:** know what's inside a 4G router.
- **Read:** [Module 01](./modules/01-dual-soc-routers-and-flash-storage/lesson.md), Sections 2 and 4. Skip the flash storage and the compiler part.
- **Do:** look at your own router's label or web page. Can you find out which chip it has?
- **You can now answer:** why did our log have to travel over two connections?

### Session 16: How programs talk to each other (60 min)
- **Goal:** know what a *socket* is.
- **Read:** [Beej's Guide to Network Programming, chapter 2](https://beej.us/guide/bgnet/html/split/what-is-a-socket.html). It's short and funny. Chapters 3 to 6 are for later, when you write network programs in C.
- **Do:** run `python3 -m http.server --bind 127.0.0.1 8000` in an empty folder, and open `http://127.0.0.1:8000` in your browser. Watch the terminal: your program writes a log. Read one line of it: who, when, what, and which result?
- **You can now answer:** for live sound, why is it better to lose a packet than to wait for it?

### Session 17: The phone system (45 min)
- **Goal:** understand how our program gives orders to the phone system. In the router's log they look like this:
  ```text
  trunkd[1002]: ARI > POST channels/externalMedia (r87)
  trunkd[1002]: ARI > POST bridges (r95)
  ```
  `POST` means "make something new", and `r87` is the running number of the order.
- **Read:** [Module 06](./modules/06-telephony-ari-audiosocket-and-dtmf/lesson.md), Sections 1 and 2, then [CS-03](./case-studies/cs-03-ari-multi-uri-playback-trap.md).
- **Do:** write the steps of an incoming call as a list of messages, one line each, with `>` and `<`.
- **You can now answer:** what's the difference between "accepted" and "ready"?

### Session 18: A program that waits well (60 min)
- **Goal:** see how one small program can handle a call without getting confused.
- **Read:** [Module 04](./modules/04-event-loops-and-pure-state-machines/lesson.md), Sections 1 and 2.
- **Do:** draw the states of a phone call as circles (idle, ringing, talking), with arrows for what makes it change.
- **You can now answer:** why is a program that does one thing at a time easier to trust?

---

## What Next?

Choose by what you enjoyed most:

| You liked … | Go to |
| :--- | :--- |
| the puzzle | The Grad questions at the end of [Lab 05](./labs/lab-05-chip-log-detective/README.md), then the other [case studies](./case-studies/README.md) |
| the calls | [Module 08](./modules/08-phone-menus-that-fail-safe/lesson.md) and [Lab 06](./labs/lab-06-phone-menu-that-fails-safe/README.md): a phone menu that people ring from outside (Python only, no other module needed), then [CS-07](./case-studies/cs-07-the-rule-that-ate-the-last-digit.md) |
| the sound | The rest of [Module 05](./modules/05-realtime-audio-alsa-and-dsp-ipc/lesson.md), then [Lab 04](./labs/lab-04-audiosocket-and-goertzel-dtmf/README.md) (needs C) |
| programs that never get stuck | The rest of Module 04, then [Lab 03](./labs/lab-03-pure-fsm-and-event-loop/README.md) (needs C) |
| networks | [Module 02](./modules/02-network-segmentation-and-multi-wan/lesson.md), then the rest of Beej's guide |
| keeping things safe | [Module 03](./modules/03-embedded-security-and-trust-boundaries/lesson.md) and [Lab 02](./labs/lab-02-toll-fraud-and-local-security/README.md) (needs C) |
| the hardware | The rest of Module 01, [Lab 01](./labs/lab-01-abi-and-storage-inspector/README.md) (Python), and the [Hardware Blueprint](./reference/hardware-blueprint.md) |

*All outside links were opened and checked on 2026-12-23. Documents move. If a link is dead, search for its title.*
