# Lab 05: Chip Log Detective

> **Linked Module:** [Module 07: Voice over 4G, and How to Read Logs](../../modules/07-voice-over-4g-and-reading-logs/lesson.md)
> **Estimated Time:** 90–120 minutes, in two or three sittings
> **Tools:** Python 3 (`3.9+`), nothing else. No router, no modem, no installs.

## Goal

During a call, a radio chip writes about 2 million bytes of log a second. Somewhere in there are the keys that a caller pressed. You'll write the program that finds them, in five small steps:

1. **Walk** through the records.
2. **Count** the records that were lost.
3. **Skip** the old records at the start.
4. **Read** one key line.
5. **Group** many lines into key presses.

At the end you run it on the key lines of a **real phone call** and get the 15 keys that were pressed.

## What's Real Here and What Isn't

| File | Real or made up? |
| :--- | :--- |
| `fixtures/real-key-lines.txt` | **Real.** All 105 lines about keys from the chip's log of one test call. The number in front of each line is its position in bytes. |
| the log that `make_log.py` makes | **Made up** (*synthetic*). The record layout and the key line format are real. So are the two jumps at the start. The ordinary lines, the timing and the losses are invented. |

Why not a complete real log? A raw recording holds phone numbers and data about the network. That doesn't belong in a public place.

---

## Before You Start: Look by Eye

Open `fixtures/real-key-lines.txt`. Read the first 36 lines. Which three keys were pressed? Write down your answer, and how you decided where one press ends and the next begins. **You've just done step 5 by hand.** The rest of the lab teaches it to a computer.

---

## Step-by-Step Instructions

All commands run in this folder, `labs/lab-05-chip-log-detective/`. You only edit `starter/chiplog.py`.

First run the tests, so that you see them fail:

```bash
python3 starter/test_lab05.py
```

```text
Ran 22 tests in 0.003s

FAILED (errors=22)
```

### Step 1: Walk through the records (30 min)

A record is a small parcel: a header with some numbers, then the content. The header says how long the parcel is, and that's how you find the next one.

```text
 0        4        6    7      8        10       12         16
 +--------+--------+----+------+--------+--------+----------+------------ ...
 | ~~~~   | length | 01 | kind | 5a 5a  |   ?    | counter  | content
 +--------+--------+----+------+--------+--------+----------+------------ ...
 the mark  everything               not known  +1 for each
           after the mark                      record of this kind
```

- `kind` is `0x9c` (written by the chip's programs) or `0x9d` (written by its signal processor, never text).
- The numbers are **little-endian**: the smallest byte comes first. `a2 00` means `0x00a2` = 162. In Python: `struct.unpack_from("<H", data, i + 4)`. `<` = little-endian, `H` = 2 bytes, `I` = 4 bytes, `B` = 1 byte.
- **Units trap:** `length` doesn't count the 4 mark bytes. The next record starts at `i + 4 + length`.

Write `read_items` first, then `walk_records`. The comments in the file tell you each field.

```bash
python3 starter/test_lab05.py TestStep1Walk
```

**Checkpoint:** `Ran 6 tests … OK`

### Step 2: Count what was lost (10 min)

The counter goes up by 1 for each program record. After 10, 11, 14 you know that two are missing.

```bash
python3 starter/test_lab05.py TestStep2Lost
```

**Checkpoint:** `Ran 3 tests … OK`

### Step 3: Skip the old records (10 min)

The start of the log is left over from before. Skip a fixed amount of bytes. The *Break It* section shows why the cleverer-looking ways fail.

```bash
python3 starter/test_lab05.py TestStep3SkipOld
```

**Checkpoint:** `Ran 2 tests … OK`

### Step 4: Read one key line (10 min)

Turn `… Decode digit=10, coderType=8 status:256 …` into "key `*`, not the first packet".

```bash
python3 starter/test_lab05.py TestStep4ParseKeyLine
```

**Checkpoint:** `Ran 4 tests … OK`

### Step 5: Turn lines into presses (30 min)

This is the heart of the lab. One press makes up to nine lines here, or only one, if the others were lost. The comment in `group_presses` lists five signs of a new press.

```bash
python3 starter/test_lab05.py TestStep5Group
python3 starter/test_lab05.py
```

**Checkpoint:** all 22 tests pass:

```text
Ran 22 tests in 0.029s

OK
```

### Step 6: The Real Call

```bash
python3 starter/chiplog.py --real
```

**Checkpoint:** the last line is

```text
keys pressed: 1 0 0 1 2 3 4 5 6 7 8 9 * 0 #
```

Does it match what you found by eye? Then make a synthetic log and read it, too:

```bash
python3 make_log.py /tmp/lab05-demo.bin
python3 starter/chiplog.py /tmp/lab05-demo.bin
```

```text
5194 records, 4114 after the old part, 360 lost in between
…
keys pressed: 2 0 4 4 * #
```

---

## Common Failure Messages

| You see | Likely reason |
| :--- | :--- |
| The test never ends | You don't move forward. Check that `i` grows in every round, also after a bad record. |
| `Lists differ: [] != [(156, 41, …` | You find no record. Is it `i + 4 + length`? And 156 is `0x9c`, so that's the kind. |
| `[1, 4242, 2] != [1, 2]` | You search for the next mark. Step by length. |
| `'hello\n\x00\x00' != 'hello'` | Cut off the `\n` and the zero bytes at the end of a text. |
| `'92044*#' != '2044*#'` | A key from an earlier call. You stopped skipping at the first jump. |
| `'10123456789*0#' != '100123456789*0#'` | Two presses of the same key became one. Look at the other signs, not only the digit. |

---

## Break It on Purpose

Do these with your finished program. Each one is a mistake that a careful person could make.

1. **Trust the first jump.** Set `SKIP_BYTES = 259_044` in your `chiplog.py`. That's where the numbers in the synthetic log jump for the first time. Run it on `/tmp/lab05-demo.bin`. You get `9 2 0 4 4 * #`. That `9` was pressed in an earlier call. A program that acts on it would connect the caller to the wrong place. With `SKIP_BYTES = 0`, there are two such keys.
2. **Trust only `status:0`.** In `group_presses`, start a new press only if `line.first` is true. Run it with `--real`. Out of 15 keys, 4 are left: `1 0 0 8`.
3. **Damage the file on its way.** Some terminal connections turn each line end (`\n`, one byte) into two bytes (`\r\n`). That's fine for text and ruins binary data:
   ```bash
   python3 make_log.py /tmp/lab05-crlf.bin --crlf
   python3 starter/chiplog.py /tmp/lab05-crlf.bin
   ```
   With the solution program, the keys still come out right, but it reports 500 lost records instead of 360, and nothing looks broken. **A wrong number that looks reasonable is worse than a crash.** Repair it: replace `b"\r\n"` with `b"\n"` before you walk.

Put everything back afterwards and run the tests once more.

---

## Tinker & Explore

1. **Where's the limit?** `QUIET_BYTES` is 400,000. For the real call, the longest silence *inside* one press is 247,754 bytes, and the two `0` presses are 511,904 bytes apart. Take the stop lines and the `status:0` rule away, and try 200,000 and 600,000. What goes wrong in each case?
2. **What does a press look like in the raw file?** Run `xxd /tmp/lab05-demo.bin | grep -m1 -B2 -A4 'DTMF'` and find the mark (`7e7e 7e7e`), the length (`a200`) and the counter with your finger. (`xxd` shows the bytes of a file as numbers. It comes with the editor `vim`.)
3. **Your own diary.** Write a tiny program that prints a numbered line 100 times, pipe it through something that drops lines (`awk 'rand() > 0.1'`), and count the losses from the numbers.

> **[Hardware / Hobbyist Track]**
> The full record table, with what's known and what's only worked out, is in the [Hardware Blueprint, Section 7](../../reference/hardware-blueprint.md#7-the-radio-chips-log). If you own such a modem, the [Cookbook, Phase F](../../reference/reproduction-cookbook.md#phase-f--reading-logs-read-only) has the read-only commands. Recordings from your own calls hold private data. Don't share them.

> **[Grad / Honors Extension]**
> 1. **What can't be decided?** Build a list of lines for which "one long press" and "two quick presses" look exactly the same after losses. What extra field in the log line would settle it? (Hint: RFC 4733, Section 2.2.1.)
> 2. **Live reading.** `group_presses` sees all lines at once. A real reader must decide while the call runs. When may it report a key: at the first line, or once the press is over? Write down what each choice costs, in milliseconds and in wrong keys.
> 3. **Turn the counter over.** It's a 32-bit number, so after 4,294,967,295 comes 0. What does `count_lost` say then? Repair it with one `& 0xFFFFFFFF`, and find out which error that hides.
> 4. **Two limits.** The planned real reader skips 768 kB *or* 4 seconds, whichever comes first. Explain with the numbers in the lesson why one limit alone isn't enough. (That plan is a design decision. It hasn't been tested on a modem yet.)
