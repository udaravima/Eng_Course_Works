# CS-01 — The Sixty Seconds That Lasted Ninety

> **Pattern:** You put a limit on the thing you can see. The thing you are waiting for is something else.  
> **Second pattern:** An answer that arrives in time and is still wrong.

All four faults in this study were found on one evening, in the work on one small program: a status display that asks several command-line tools for their state. Names and details have been changed.

---

## 1. Context

```text
status display  --- starts --->  tool  --- starts --->  helper in the background
       ^                          |                         |
       +------- output pipe ------+-------------------------+   (inherited)
```

The display must stay responsive all the time. The tools belong to other people, and they get updates whenever those people like.

---

## 2. The Symptom

A command was started with a limit of 60 seconds. After more than **90** seconds it hadn't returned.

---

## 3. The Misleading Clue

Three explanations come to mind at once, and all three lead to the wrong place:

- *"The limit doesn't work."* Then one looks for a mistake in the timer.
- *"The tool ignores the signal."* Then one sends a stronger signal.
- *"The computer is overloaded."* Then one makes the limit longer.

They share one silent assumption: that we were waiting for *the tool*.

---

## 4. Ground Truth

The question that helped was not "why is the tool still running?" but **"what exactly are we waiting for?"** We weren't waiting for the tool. We were waiting for the *end of its output*.

A pipe ends when every copy of its writing end is closed. The tool had started a helper in the background, and the helper had inherited a copy. The helper was still alive.

The smallest version of this fault is one line. The limit is 1 second, and it takes 5:

```bash
time x=$(timeout 1 sh -c "sleep 5 & echo hi")
```

And the proof that the pipe is the cause: give the helper another output, and the same line returns at once.

```bash
time x=$(timeout 1 sh -c "sleep 5 > /dev/null & echo hi")
```

---

## 5. Root Cause and Fix

**The chain:** the tool starts a helper → the helper inherits the writing end of the pipe → the limit ends the tool only → the pipe stays open → the reader waits for an end that doesn't come until the helper ends.

**The fix** has three parts, and each covers a case that the others don't:

1. Read line by line and stop at the answer. Then the end of the output doesn't matter.
2. Give the tool a process group of its own, and end the group.
3. Close your own end of the pipe. Then even a helper that has left the group can't hold you.

While we wrote the lab for this course, we met the same fault a second time in disguise. In `asyncio`, from Python 3.11 to 3.14, `await child.wait()` also waits for the pipe. We measured 6 seconds with a limit of 2. A careful solution with a limit around the reading was still late, because of the line that tidied up.

---

## 6. Three More From the Same Evening

### The tool that opened a window

A tool was asked with a subcommand that its older version didn't know. It didn't say "unknown command". It started its normal, interactive mode and waited for a person, for ever.

**Fix:** ask for `--version` first, compare the numbers, and don't ask an old tool at all. The display then says "the tool is too old", which is also far more useful than "no answer".

### The date without a year

A report for people said "resets Jan 2" and left out the year. Read in December with the current year, that is a date almost twelve months ago. This fault sleeps for most of the year, and a test that uses today's date sleeps with it.

**Fix:** try last year, this year and next year, and take the closest date. And give the current time to the function as a value, so that a test in June can say "today is 30 December".

### The reset that ran away

A tool counts what is used within a period, and starts again at zero when the period is over. It said that this would happen in exactly one full period from now. That looked reasonable. A little later it said the same again: one full period from *now*. The time had moved along with the clock, because nothing had been used yet and so the period hadn't begun.

A single answer couldn't show this. It was found by **asking twice and comparing**.

**Fix:** if the reset moves as far as the clock, show no reset time.

---

## 7. Lessons Learned

1. **Name the thing you are waiting for.** "The program" is not precise enough. Its end? Its answer? The end of its output?
2. **A limit must cover the whole wait**, with the tidying up.
3. **Other people's programs change.** A new format, an old version and a missing word are normal events, not exceptions.
4. **Wrong but plausible is worse than broken.** The two wrong times gave no sign at all that something was wrong.
5. **Ask twice.** Two answers show what one can't: whether a value stands still.

---

## 8. Try It Yourself

[Lab 01](../labs/lab-01-ask-without-freezing/README.md) has a fake tool for each of these faults. For the first one, run `python3 watch.py starter stuck` and `python3 watch.py solution stuck`, and compare the last two lines.
