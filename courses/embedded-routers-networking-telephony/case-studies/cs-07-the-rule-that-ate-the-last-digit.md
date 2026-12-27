# CS-07: The Rule That Ate the Last Digit

*(All numbers and list names in this story are invented. The rule and the fault are real.)*

## 1. Context & Setup
A home phone system runs on **Asterisk**, a free phone-system program. Asterisk decides what to do with a dialled number by a list of rules, the *dialplan*. A rule can be a **pattern** instead of one fixed number. `_XXX` means: any three digits. (`_` = "this is a pattern", `X` = one digit from 0 to 9.)

Some phone apps send a `#` along with the number, as on an old desk phone where `#` means "I'm done, dial now". So the app asked for `214#`, and there is no phone called `214#`. The call was rejected.

The repair was one line: *if a number ends in `#`, cut off the last sign and try again.*

```text
exten => _X.#,1,Goto(phones,${EXTEN:0:-1},1)
```

`.` means "one or more signs of any kind", so `_X.#` reads as "a digit, then anything, then a `#`". `${EXTEN:0:-1}` is the number without its last sign. Now `214#` rang the phone 214. Done.

## 2. The Symptom
There was none that anybody reported. That's what makes this case interesting.

Much later, a phone menu was built for the house ([Module 08](../modules/08-phone-menus-that-fail-safe/lesson.md)). Its plan promised: "You can try it from a phone inside the house, just dial its number." So we asked the simple question: *will that really work, on every phone?* We followed the number through the rules, step by step, and came to this line.

## 3. The Misleading Clues
1. **The line reads right.** "Digit, anything, hash." Whoever knows patterns from other tools, where `.` or `*` may stand in the middle, sees no fault.
2. **The repair had worked.** Numbers with `#` went through, and that had been the complaint.
3. **Nobody complained.** The old desk phone in the hall takes another path and doesn't use this rule. Apps that send the `#` were fine, too. Only a phone that sends *no* `#` was hit, and its user probably thought they had mistyped.

## 4. Telemetry & Ground Truth
**First, the manual.** Asterisk's page on patterns says: "Asterisk treats a period or exclamation mark as the end of a pattern." So Asterisk stops reading at the `.` and never sees the `#`. The rule doesn't mean "ends in a hash". It means "a digit, then anything", and that's **every number with two signs or more**:

| Dialled | What the author expected | What happened |
| :--- | :--- | :--- |
| `214#` | → `214` | → `214` |
| `214` | rule doesn't apply | → `21`, which doesn't exist |
| `112` (emergency) | rule doesn't apply | → `11`, which doesn't exist |

Look at the last line. A person in need would not have got through. (We know of no such call.)

**Then, the running system.** Reading a file shows what *should* be loaded. So we asked Asterisk itself which rule takes a number. This command only reads:

```bash
asterisk -rx 'dialplan show 214@inside'
```

It named the `_X.#` line, for a number without any `#`.

**Last, the old log.** With the cut number in mind, we searched the log of the weeks before. There it was: a call that had been "sent to invalid extension", with a number one digit too short. The proof had been lying there for a week. Nobody had known what to look for.

## 5. Root Cause & Fix
**Cause:** a sign after the `.` in a pattern has no effect. The rule looked narrow and took everything.

**Fix:** one line for each length, without any `.`:

```text
exten => _X#,1,Goto(phones,${EXTEN:0:-1},1)
exten => _XX#,1,Goto(phones,${EXTEN:0:-1},1)
exten => _XXX#,1,Goto(phones,${EXTEN:0:-1},1)
; … and so on, up to the longest number allowed
```

It's longer and duller, and it says exactly what it does.

**The fix had a side effect.** With these lines, almost any unknown number *could still become* a known one if a `#` followed. So Asterisk no longer answered "this number doesn't exist" (SIP code 404), but "the number isn't complete, go on dialling" (484). The setting `allow_overlap=no` for the phones brings the 404 back. You only notice such a thing if you also dial numbers that must *not* work.

**Two things keep it from coming back:**
- A test starts a real Asterisk on a PC and dials numbers of every length, each **with and without** the `#`, and also numbers that don't exist.
- A small check searches the rule files for any sign after a `.` or `!`, and fails if it finds one.

**Where this stands:** the tests pass, and the running system shows the new rules. When this was written, no real phone had dialled a number without `#` through them yet.

**Principles:**
- **Test a repair with what worked before, too.** This one was a success for `214#` and a disaster for `214`.
- **No complaint isn't proof.** Ask who would have noticed, and what they would have thought it was.
- **Walk the whole way that a user walks.** Nobody who looked only at the new menu would have found this line. It showed up at the question "how does a person really do this?".
- **Ask the running system, not only the file.**
- **Know where your pattern language stops reading.** The same `.` means something else in every tool.

## 6. Try It Yourself
You don't need Asterisk. This little program copies the part of its pattern rules that matters here. Save it as `pattern.py`:

```python
def matches(pattern, number):
    """Does an Asterisk pattern like _X.# take this number? (simplified)"""
    sets = {"X": "0123456789", "Z": "123456789", "N": "23456789"}
    signs = pattern[1:]                             # without the "_"
    for i, sign in enumerate(signs):
        if sign == ".":
            return len(number) > i                  # one or more left: done!
        if i >= len(number) or number[i] not in sets.get(sign, sign):
            return False
    return len(number) == len(signs)

for number in ("214#", "214", "112"):
    if matches("_X.#", number):
        print(number, "-> dial", number[:-1])
    else:
        print(number, "-> untouched")
```

```bash
python3 pattern.py
```

```text
214# -> dial 214
214 -> dial 21
112 -> dial 11
```

1. Find the line where the program stops reading. Which sign does it never look at?
2. Repair the *rule*, not the function: use a list of patterns, one for each length. You want `214# -> dial 214`, and `untouched` for the other two.
3. Write the check that would have caught it: a function that gets a pattern and says if there's anything after a `.` or `!`.

Then do [Lab 06](../labs/lab-06-phone-menu-that-fails-safe/README.md), where you test a phone menu with calls that must *not* work.

**Sources:** [Asterisk documentation, Pattern Matching](https://docs.asterisk.org/Configuration/Dialplan/Pattern-Matching/) · codes 404 and 484: [RFC 3261](https://www.rfc-editor.org/rfc/rfc3261.html), Sections 21.4.5 and 21.4.22 · dialling digit by digit: [RFC 3578](https://www.rfc-editor.org/rfc/rfc3578.html)
