# Module 01 — Asking Another Program Without Freezing

> **Estimated reading time:** 35 minutes  
> **Prerequisites:** [Setup](../../setup/README.md); you can read simple Python functions  
> **Paired lab:** [Lab 01 — Ask Without Freezing](../../labs/lab-01-ask-without-freezing/README.md)

---

## 1. Sixty Seconds That Lasted Ninety

We started a command and gave it a limit of 60 seconds. After more than **90** seconds we were still waiting. The limit itself was in order, and a limit of 10 seconds wouldn't have helped either. We were waiting for something that the limit didn't cover, and we didn't know it.

You will understand this fault at the end of section 4. It belongs to a very common task: a program with a window (or a web server, or a game) needs an answer from another program. It asks Git for the current branch, a battery tool for the charge, or a video converter for its progress. Three things can go badly:

- **Your program freezes** while it waits. The window turns grey, and users kill it.
- **The other program is never finished**, and nobody notices. After a week, hundreds of them may be running.
- **The answer is wrong, but looks fine.** This one is the worst, because nobody looks for it.

---

## 2. The Event Loop: One Worker, Many Small Jobs

Programs with a window have an **event loop**. That is a loop that takes the next small job, does it, and takes the next one: a mouse click, a redraw, a tick of the clock.

```mermaid
flowchart LR
    Q["waiting jobs:<br/>click, redraw, tick"] --> L["event loop<br/>does ONE job at a time"]
    L -->|"done, next one"| Q
```

There is only one worker. So this rule decides everything:

> **While one job runs, no other job can run.** A job that takes 5 seconds means 5 seconds without clicks, redraws or ticks.

Such a program isn't slow. It simply isn't looking. The polite way to wait is to say: *"Wake me when there is something to read"*, and to give the worker back. In Python, `await` does this. Code that waits *without* giving the worker back is called **blocking**.

A trap for beginners: the word `async` before a function doesn't make it polite. If there is a blocking call inside, the whole loop stands still:

```python
async def ask():                    # looks polite
    return child.stdout.read()      # blocks everything until the output ends
```

In the lab you see this with your own eyes. A clock prints a dot every 0.1 seconds:

```text
....[frozen for 5.2 s]....
```

---

## 3. What Happens When You Start a Program

A program that another one has started is called its **child process**. Its life has four steps:

1. **Start.** The operating system creates the child. It inherits copies of the open files of its parent.
2. **Talk.** Its output goes into a **pipe**: a small buffer in the operating system with a *writing end* and a *reading end*. The child has the writing end, you have the reading end.
3. **End.** The child ends by itself, or somebody ends it with a **signal**. `TERM` is a polite request, `KILL` can't be refused.
4. **Collect.** The operating system keeps the child's exit code until its parent asks for it. A child that has ended but was not collected is called a **zombie**. It uses almost no memory, but it keeps its process number, and these run out.

Step 3 without step 4 is a common mistake. "Killed" isn't "gone".

---

## 4. The End of the Output Is Not the End of the Program

Many examples read the *whole* output: `read()` or `communicate()`. When do they return? Not when the child ends. They return when the reader sees the **end of the output**, and the rule for this is:

> **A pipe ends only when *every* copy of its writing end is closed.**

Who can have a copy? Remember step 1: a child inherits the open files of its parent. If the child starts a program of its own, a **grandchild**, then the grandchild inherits the writing end too.

```text
   your program            the tool                  its helper
  +------------+         +----------+   starts     +------------+
  | reading    | <=====  | writing  |  -------->   | writing    |
  | end        |  pipe   | end      |  inherits    | end (copy) |
  +------------+         +----------+              +------------+
                           answers,                  goes on for
                           then ends                 30 more seconds

   read() waits for BOTH writing ends to be closed.
```

Now the 90 seconds are easy to explain. The tool had started a helper in the background. After 60 seconds the limit ended the *tool*. The helper went on, and with it the writing end of the pipe. Our `read()` waited for the end of the output, and that was now in the hands of a program we had never heard of.

You can see it in one line of shell. The limit is 1 second, and the line takes **5**:

```bash
time x=$(timeout 1 sh -c "sleep 5 & echo hi")
```

`sh` prints its answer and ends at once, so `timeout` has nothing to do. But `sleep` has inherited the pipe, and `$( )` waits for the end of the output.

### Measured: which way of asking keeps its limit?

A test program leaves a helper that keeps the pipe open for 6 seconds. The limit is 2 seconds. Python 3.11, 3.12, 3.13 and 3.14 on Linux gave the same results:

| Way of asking | Tool never answers | Tool answers at once |
| :--- | :--- | :--- |
| Timer that kills the tool, plus `read()` | **6.0 s** | **6.0 s** |
| `communicate(timeout=2)`, `kill()`, `communicate()` | **6.0 s** | not measured |
| `subprocess.run(…, timeout=2)` | 2.0 s | 2.0 s, and the answer is thrown away |
| `asyncio`: `readline()`, `kill()`, `await child.wait()` | **6.0 s** | **6.0 s** |

Two surprises:

- `subprocess.run` keeps the limit, but reports a failure although the answer had arrived after a fraction of a second.
- In `asyncio`, even `child.wait()` waits for the pipe. Its name says "wait for the child", but in these versions it returns only when the pipe is closed as well. In Python 3.9 it returned at once. A detail that changes between versions is nothing to build on.

---

## 5. Five Rules for Asking

**Rule 1: Know what the answer looks like, and stop there.** Read line by line. When the wanted line has come, you are done. Never wait for the end of the output if you don't need it.

**Rule 2: Every wait has a limit.** Also the wait *after* the kill, and the wait while tidying up.

**Rule 3: End the family, not only the child.** Start the tool in a **process group** of its own (`start_new_session=True`). A group is a set of processes that can get one signal together. Send `TERM` to the group, wait for a second, then send `KILL`.

**Rule 4: Collect the child, and close your end of the pipe yourself.** Then you no longer depend on what a stranger does with the other end.

**Rule 5: Tidy up on every way out.** There are four ways out: an answer, no answer, an error, and **cancelling**, when the user closes the window in the middle of the waiting. In Python, `finally` covers all four.

A worked example with the times from the lab, for a tool that never answers and leaves a helper. The limit is 1 second:

| Time | What happens |
| :--- | :--- |
| 0.0 s | The tool starts. Our loop goes on ticking |
| 0.3 s | The tool starts its helper. The helper inherits the pipe |
| 1.0 s | The limit. We stop reading, close our end of the pipe, and send `TERM` to the group |
| 1.0 s | Tool and helper end. We collect the tool |
| 1.0 s | The function reports "no answer within 1 s". Longest pause of the clock: 0.1 s |

### One more copy: your own

When you make the pipe yourself, your program also has a copy of the *writing* end. Close it as soon as the child has started. We forgot this in the first version of the lab's solution. Everything seemed to work, but a tool that ended without an answer wasn't noticed until the time limit, because one writing end was still open: ours.

---

## 6. Ask for the Version First

We asked a tool with a new subcommand, something like `quota report`. On another computer, an older version was installed. We expected an error like *"unknown command"*. Instead the tool ignored the word it didn't know and **opened its interactive window**, waiting for a user who wasn't there.

The lesson: *you can't rely on an old program to fail properly at something it has never heard of.* Ask for something that every version knows, usually `--version`, and only then ask the real question.

And compare versions as numbers, not as text:

| Comparison | As text | As numbers |
| :--- | :--- | :--- |
| Is `2.10` newer than `2.9`? | No, because `1` comes before `9` | Yes, because 10 > 9 |

---

## 7. Unknown Is Not Zero

Now the answer is here. Suppose the tool prints this, and your screen shows "42% used":

```text
Print quota: 42% used, resets Jan 2, 03:00
```

Next month the tool is updated and prints `Print quota: plenty left`. What does your screen show? With code like this, it shows **"0% used"**:

```python
used = int(found[1]) if found else 0        # a wrong number that looks fine
```

A frozen window is annoying, but everybody can see it. A wrong zero is worse, because nobody can. The user believes it and prints 300 pages.

> **If you don't know a value, say "unknown". Say why, and say how old the last good value is.** Never use a number that could also be a real answer.

So the screen should say: `unknown (not understood; 42% used 12 min ago)`. In code this means one special value for "I don't know", such as `None`, that can't be mixed up with a number. And a trap in the other direction: in Python, `if used:` is false for `None` **and** for a real `0`. Write `if used is not None:`.

### Two dates that lie

**A date without a year.** On 30 December the report says `resets Jan 2`. If you add the current year, you get 2 January of *this* year, almost twelve months ago. The code works for eleven months and fails at the end of the year. The cure: try last year, this year and next year, and take the date that is closest to now.

**A reset time that runs away.** A tool said: "resets at 17:00". Ten minutes later it said: "resets at 17:10". The period hadn't begun, because nothing had been used yet, and the tool simply reported "a whole period from now". One look at the answer doesn't show this. **Ask twice and compare**: if the reset has moved as far as the clock, it isn't a real time yet.

---

## 8. Common Traps

| Trap | What it looks like | What really happens | What to do |
| :--- | :--- | :--- | :--- |
| A blocking call in an `async` function | The window freezes | `async` alone changes nothing | `await` something that gives the worker back |
| Kill, then `read()` | The limit doesn't hold | A helper keeps the pipe open | Read line by line, close your own end |
| Kill only the child | Everything seems fine | Its helpers go on running | A process group, and a signal to the group |
| `stderr=PIPE`, never read | The tool stops in the middle | The pipe is full (usually 64 KB on Linux, sometimes only 8), and the tool waits for a reader | `DEVNULL`, or read it |
| Input not closed | The tool never answers | It waits for the keyboard | `stdin=DEVNULL` |
| A default value of 0 | A calm, wrong screen | "I don't know" became a number | `None`, and "unknown" on the screen |

---

> **[Hardware / Hobbyist Track]**  
> Look at the pipes, groups and zombies on your own computer. The [reproduction cookbook](../../reference/reproduction-cookbook.md) has commands that only read, for Linux and macOS.

> **[Grad / Honors Extension]**  
> **A process group isn't a cage.** A helper can call `setsid()` and leave the group. Then your signal doesn't reach it. The lab has such a case (`escaped`). You can only keep your *own* promise there: return in time, and close your end. To hold on to the whole family you need the kernel: a control group with `cgroup.kill` on Linux, or a *job object* on Windows.
>
> **Process numbers are used again.** Between "the child has ended" and "I send a signal to number 4711", the number may belong to somebody else. As long as you haven't collected the child, its number is safe. After that, only the group protects you: a number isn't given out again while a group with this number exists. A `pidfd` on Linux solves this properly, because it names a process and not a number.
>
> **State the promise.** For the lab's `ask()` you can write it as an invariant: *it returns after at most `limit + 2 s`; afterwards the child has ended and is collected, or it is stuck inside the kernel; no process of its group is running.* Which lines of the solution are needed for which part? Which part breaks if a second cancellation arrives during the tidying up, and how would `asyncio.shield` help?
>
> Reading: the manual pages `pipe(7)`, `wait(2)`, `setsid(2)`, `credentials(7)`, `pidfd_open(2)`, and Nathaniel J. Smith, *Notes on structured concurrency, or: Go statement considered harmful* (2018).

---

## Next Steps

1. Test your understanding with [Check Yourself](./check-yourself.md).
2. Repair a program that freezes: [Lab 01](../../labs/lab-01-ask-without-freezing/README.md).
3. Read the whole story of the 90 seconds: [Case Study 01](../../case-studies/cs-01-the-sixty-seconds-that-lasted-ninety.md).
