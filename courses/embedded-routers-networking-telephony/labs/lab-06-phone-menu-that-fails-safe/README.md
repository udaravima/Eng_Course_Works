# Lab 06: A Phone Menu That Fails Safe

> **Linked Module:** [Module 08: A Phone Menu You Can Trust](../../modules/08-phone-menus-that-fail-safe/lesson.md)
> **Estimated Time:** 80–110 minutes, in two sittings (stop after Step 3)
> **Tools:** Python 3 (`3.9+`), nothing else. No telephone, no SIM card, no installs.

## Goal

Somebody rings a house. A voice answers, asks for a PIN, and offers a small menu. One choice is harmless (hear a report). The other one is not: it restarts the internet box, and that cuts the phone line, too.

You'll write the *brain* of this menu:

1. **Find** out who is calling, and don't be fooled by a hidden number.
2. **Collect** the keys of a PIN, without letting them into the log.
3. **Lock** a person out after too many wrong PINs, over all calls.
4. **Decide** what each key and each answer does. The risky choice needs the PIN again.
5. **Handle silence**, so that every call ends.

Then a program tries 5,000 calls with events in a random order, and you simulate a whole day of guessing. No phone rings.

## What's Real Here and What Isn't

| Part | Real or made up? |
| :--- | :--- |
| The rules (a full or damaged note means locked, PIN again before the risky step, one reminder and then goodbye) | **Real ideas** from a phone menu that is in use |
| How the program is built inside: its names, the order of its steps, the form of the note | **Written for this lab** |
| People, phone numbers, PINs, the PIN's length, all limits, the menu's choices and texts | **Made up.** The numbers are different from the real ones on purpose. A public text shouldn't tell how often you may guess. |
| The telephone, the voice and the clock | **Simulated** by `phone.py` |
| The PIN check | **Simplified:** 1,000 hash rounds and a fixed salt, to keep the lab quick. Section 5 of the lesson says what a real one needs. |

---

## Before You Start: Watch One Call

All commands run in this folder, `labs/lab-06-phone-menu-that-fails-safe/`. You only edit `starter/menu.py`.

The finished program can show you where you're going:

```bash
python3 phone.py solution restart
```

```text
   0.0 s  rings   +1-555-0101
   0.0 s  says    Hello, this is the house. Please type your PIN and finish with the hash key.
   5.6 s  event   key ?
   …
   8.1 s  event   checked ok
   8.1 s  says    One: the house report. Two: restart the internet box. Zero: finish.
  13.0 s  event   key ?
  13.0 s  says    This cuts the internet and this phone line for some minutes. If you're sure, type your PIN again, and hash. To go back, press the star key.
   …
  25.3 s  event   checked ok
  25.3 s  says    All right. I'll restart the box after this call.
  28.5 s  says    Goodbye.
  29.0 s  hangs up
  29.0 s  after the call: restart
```

(`…` stands for more lines like the one before.) The seconds are only added up. The program is done at once.

**Question:** why does the restart come last? What would the caller hear if it came first?

Now run the tests on your version, so that you see them fail:

```bash
python3 starter/test_lab06.py
```

```text
Ran 36 tests in 0.020s

FAILED (errors=36)
```

---

## Step-by-Step Instructions

Open `starter/menu.py`. First read `start`, `goodbye` and `step` at the end of the file. They're finished. One event goes into `step`, and a new state and a list of actions come out. The comment at the top of the file lists all events and actions.

### Step 1: Who is calling? (10 min)

Write `find_person`. The helper `plain` is ready. It turns `+1 (555) 0101` into `+15550101`, and a hidden number into an empty text.

**The trap:** Kim has no phone in the list yet, so Kim's field is an empty text, too. And `"" == ""` is true.

```bash
python3 starter/test_lab06.py TestStep1Caller
```

**Checkpoint:** `Ran 5 tests … OK`

### Step 2: Typing (15 min)

Write `log_line` and `on_typing`. Digits are collected, `*` starts again, `#` hands the PIN over to be checked.

**Think about it:** the PIN has five digits, but you keep up to twelve (`MAX_TYPED`). What would happen to `48213999#` if you kept only five?

```bash
python3 starter/test_lab06.py TestStep2Typing
```

**Checkpoint:** `Ran 7 tests … OK`

### Step 3: The lock (25 min)

Write `LockBook.locked` and `LockBook.check`. This is the part that keeps guessers out, and the order matters: **write the try down first, compare the PIN second.**

- `now` is a running time in seconds, not the time of day. (Why? See `CLOCK_MONOTONIC` in [Module 04](../../modules/04-event-loops-and-pure-state-machines/lesson.md).)
- `self.notes` stands for a small file. It can be damaged or full. Then it raises `OSError`, and your answer is `"locked"`.

```bash
python3 starter/test_lab06.py TestStep3Lock
```

**Checkpoint:** `Ran 8 tests … FAILED (errors=1)`. That's right for now. The one that's left, `test_two_calls_at_once_share_one_count`, plays whole calls. It passes after Step 4.

### Step 4: The menu and the risky step (25 min)

Write `on_menu_key` and `on_checked`. Two rules carry the safety:

- An answer that you don't know means "no".
- An answer that nobody asked for does nothing.

```bash
python3 starter/test_lab06.py TestStep4Menu
python3 starter/test_lab06.py TestStep3Lock
```

**Checkpoint:** `Ran 9 tests … OK`, then `Ran 8 tests … OK`

### Step 5: Silence (10 min)

Write `on_silence`. Remind once, then say goodbye.

```bash
python3 starter/test_lab06.py TestStep5Silence
python3 starter/test_lab06.py
```

**Checkpoint:** all 36 tests pass. It takes a few seconds, because the last test plays 5,000 calls:

```text
Ran 36 tests in 2.269s

OK
```

### Step 6: Play, and attack

Look at some calls with your own program. `--list` shows all of them and the keys that are pressed.

```bash
python3 phone.py starter --list
python3 phone.py starter hangs-up-early
python3 phone.py starter hidden
```

In `hangs-up-early`, the caller has asked for the restart and typed three digits of the second PIN. Is anything restarted?

Now somebody fakes Alex's number and guesses for a whole simulated day, one call after the other:

```bash
python3 phone.py starter --attack
```

**Checkpoint:**

```text
no lock at all         8,336 guesses compared in one day = 8.34% of all 100,000 PINs
your lock                192 guesses compared in one day = 0.19% of all 100,000 PINs
your lock, note full       0 guesses compared in one day = 0.00% of all 100,000 PINs
```

Check the 192 by hand: 4 guesses in every half hour, and a day has 48 half hours.

---

## Common Failure Messages

| You see | Likely reason |
| :--- | :--- |
| `<phone.Person object …> is not None : None` | A hidden caller became Kim. Return `None` before you compare. |
| `'48213' == '48213'` in `test_too_many_digits_stay_wrong` | You cut the entry to five digits, so a wrong, too long PIN turned into the right one. |
| `FrozenInstanceError: cannot assign to field 'typed'` | You tried to change a state. Make a new one: `replace(state, typed="")`. |
| Two states in the message look the same, but the test says they differ | They differ in `typed`. It is hidden from every printout on purpose, because it may hold a PIN. Print `len(state.typed)` instead. |
| `2 != 0 : count first, then compare` | You compared the PIN before the try was written down. |
| `a restart without two right PINs after [...]` | The random test found an order that you didn't think of. The list shows it. Play it on paper, event by event. |

---

## Break It on Purpose

Do these with your finished program, one at a time. Each is a mistake that a careful person could make. Put everything back afterwards.

1. **Be friendly when the note is full.** At the last `except OSError` in `check`, don't return `"locked"` but this:
   ```python
   return "ok" if person.pin_is(pin) else "wrong"
   ```
   It sounds reasonable: "a full note is our problem, not the caller's." One test fails. Run the attack again:
   ```text
   your lock, note full   8,336 guesses compared in one day = 8.34% of all 100,000 PINs
   ```
   The lock is gone, and nobody would notice, because every honest call still works. (If you wrote `check` with only one `except`, this is the one. The solution has it at the end of `check`.)
2. **Take away the end.** Remove the first two lines of `step`, the ones about `OVER`. Now 35 tests pass, and only the random test fails. Nobody who writes tests by hand easily thinks of "a key arrives after the goodbye".
3. **Trust every answer.** Remove the "nobody asked" rule from `on_checked`. The random test finds a call in which somebody without permission gets a restart. Read its list from the end backwards. Which event should have been ignored?

---

## Tinker & Explore

1. **Play your own call.** Add a line to `CALLS` in `phone.py`, for example with ten `wait`s, or a caller who presses `7` for ever. Which of the two limits ends that call, the silence or the 120 seconds?
2. **Test the tests.** Change one line of your `menu.py` so that it's wrong, and see if a test notices. We did this with 24 mistakes when we wrote the lab. The tests caught 23. The one that got through set the count of wrong PINs back to 0 at the first right PIN, so we wrote a test for it. Can you find a mistake that still gets through?
3. **What does the log still tell?** No key can be read in it. Run `python3 phone.py starter right` and count the lines `key ?` before `checked`. What do you know about the PIN now? How would you hide that, and what would you lose when you search for a fault?

> **[Hardware / Hobbyist Track]**
> On a real line, the keys come from the phone system as small messages. With Asterisk's AudioSocket, each key is one frame of kind `0x03` ([Hardware Blueprint, Section 6.2](../../reference/hardware-blueprint.md#62-audiosocket-binary-tlv-frame-format)). If you run Asterisk on your own laptop, you could replace `phone.py` with a small server that turns such frames into `("key", "5")`, and dial it from a softphone. Your `menu.py` wouldn't change at all. We haven't tried that with this lab's code.
> Don't connect it to a real phone line. The PIN check here is simplified.

> **[Grad / Honors Extension]**
> 1. **Prove it instead of trying it.** Without `typed`, the state has few values: 4 places, and small numbers for the rest. Write a program that visits *every* state that can be reached (treat `typed` as "empty" or "not empty"). Show that `("after_call", "restart")` only comes out of `CONFIRM` with `checking` set. What can this proof do that 5,000 random calls can't?
> 2. **A crash in the wrong moment.** `check` writes the try down and then compares. Suppose the program is killed between the two. What does the next caller find? Now swap the order and answer again. Which side does each order err on?
> 3. **Two programs, one note.** Our two simultaneous calls run in one program, one event at a time, so `check` can't be interrupted. If two *processes* shared the note, two guesses could both read "3 wrong". What would you need? (Look up `flock` in `man 2 flock`.)
> 4. **What should a restart of the computer do to a lock?** Compare three answers: forget it, keep it, or lock everybody for a while. Who's hurt by each? Remember that a running time starts at 0 again.
