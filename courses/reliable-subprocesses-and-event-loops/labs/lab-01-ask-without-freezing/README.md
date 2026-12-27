# Lab 01 — Ask Without Freezing

> **Time:** 90–120 minutes  
> **Paired lesson:** [Module 01 — Asking Another Program Without Freezing](../../modules/01-asking-another-program/lesson.md)  
> **Requires:** Python 3.9 or newer on Linux, macOS or WSL2. Only the standard library  
> **Safety:** Starts only its own small programs, which end by themselves

---

## Objectives

You get a small program that shows how much of a print quota is used. It works, as long as the quota tool behaves well. The tool doesn't.

1. See the program freeze, and measure for how long.
2. Repair the asking (`ask.py`), so that nothing the tool does can stop your program.
3. Repair the reading (`reading.py`), so that the screen never shows a number that nobody knows.

---

## The Pieces

| File | What it is | Do you change it? |
| :--- | :--- | :--- |
| `starter/ask.py` | Starts the tool and waits for its answer | **Yes** (TODO 1–3) |
| `starter/reading.py` | Understands the answer and decides what the screen shows | **Yes** (TODO 4–8) |
| `fake_quota.py` | The quota tool. Its first word chooses how it misbehaves | Read it |
| `watch.py` | A screen program with a clock, to see a freeze | No |
| `check.py` | 13 automatic checks | No |

Work in the folder of this lab. All commands below start there.

---

## Step 1 — See It Freeze

```bash
python3 watch.py starter good
python3 watch.py starter slow
python3 watch.py starter stuck
```

Each dot is one tick of the clock, every 0.1 seconds.

**Checkpoint 1:** `good` works. With `slow`, the clock stands still for about a second. With `stuck`, for about five, although the limit is **one**:

```text
....[frozen for 5.2 s]....
screen shows : 0% used
asking took  : 5.1 s (the limit for one question is 1 s)
longest pause: 5.2 s
```

Two faults are visible here, and a third one is hidden. Which line is simply not true?

<details>
<summary>Answer</summary>

`screen shows : 0% used`. The tool has never said that. You repair it in Step 6.

</details>

Now run all checks once. The starter needs about 25 seconds and passes only 2 of 13:

```bash
python3 check.py starter
```

---

## Step 2 — Give the Worker Back (`TODO 1`)

In `starter/ask.py`, `child.stdout.read()` blocks the event loop. Replace `subprocess.Popen` by `await asyncio.create_subprocess_exec(...)`, and put a limit around the reading with `await asyncio.wait_for(..., seconds)`. When the time is over, `wait_for` raises `asyncio.TimeoutError`. Turn it into `NoAnswer`.

**Checkpoint 2:**

```bash
python3 check.py starter clock
```

```text
[PASS] clock     the clock goes on while we wait
```

---

## Step 3 — Stop at the Answer (`TODO 2`)

The tool `helper` prints its answer after 0.3 seconds and ends. But it leaves a helper behind, which keeps the pipe open. Read with `readline()` and return at the first line for which `wanted(line)` is true. An empty result from `readline()` means that the output has ended: then there is no answer.

**Checkpoint 3:** `python3 check.py starter answer` and `python3 check.py starter empty` pass.

`helper` still fails, and that is right: the tidying up is the next step. You will see one of two messages. *"still running afterwards: helper"* means that nobody has ended the helper. *"the answer was there after 0.3 s, but we returned after 5.0 s"* means that your function already tries to tidy up, and waits for the pipe while doing so.

---

## Step 4 — End the Whole Family (`TODO 3`)

This is the heart of the lab. After an answer, after the time limit, after an error and after a cancellation, the same things must happen: the tool and its helpers end, the tool is collected, and none of this waits without a limit.

1. Start the tool with `start_new_session=True`. It then has a process group of its own, and the number of the group is `child.pid`.
2. Put the tidying up into `finally`.
3. Send `signal.SIGTERM` with `os.killpg`, wait for one second at most, then send `signal.SIGKILL`. If nobody is left, `os.killpg` raises `ProcessLookupError`, on macOS sometimes `PermissionError`. Both are fine here.
4. `await child.wait()` collects the tool. **Trap:** from Python 3.11 on (we tested 3.11 to 3.14), it also waits until the pipe is closed at the other end. The helper `escaped` can't be ended by your signal, so its copy stays open.

<details>
<summary>A hint for number 4</summary>

Make the pipe yourself with `os.pipe()` and give the writing end to the tool as `stdout`. Read from the other end with `loop.connect_read_pipe(...)` and an `asyncio.StreamReader`. Then `asyncio` has no pipe to wait for, and you can close your end at any time. Don't forget to close your own copy of the *writing* end as soon as the tool has started. The check `empty` finds this mistake.

</details>

**Checkpoint 4:** These four pass:

```bash
for c in helper limit escaped cancel; do python3 check.py starter $c | head -n 2; done
```

Look at it once more: `python3 watch.py starter stuck`. No `[frozen]`, and "asking took" says about 1.0 s.

---

## Step 5 — Ask for the Version First (`TODO 4`)

The tool `old` is version 2.9.4. It doesn't know the word `report`, and instead of failing it opens a window and waits for a click.

1. In `version()`, turn `quota 2.10.1` into `(2, 10, 1)`.
2. In `refresh()`, ask for `--version` first. If the version is older than `OLDEST`, raise `NoAnswer` and don't ask for the report at all.

**Checkpoint 5:** `python3 check.py starter versions` and `python3 check.py starter old` pass.

---

## Step 6 — Unknown Is Not Zero (`TODO 5`, `6`, `8`)

1. `read_report()` must raise `ValueError` for an answer it doesn't understand. No default values.
2. `nearest()` must choose the year that puts the date closest to `now`. Think of 29 February, too.
3. `Gauge` must show `unknown`, the reason, and the last good value with its age. Before the first answer it is unknown as well. A real `0` must still be shown as `0% used`.

**Checkpoint 6:** `dates`, `unknown` and `age` pass, and the screen tells the truth:

```bash
python3 watch.py starter changed
```

```text
screen shows : unknown (not understood: 'Print quota: plenty left')
```

---

## Step 7 — A Reset That Runs Away (`TODO 7`)

`fixed_reset()` gets two answers: when we asked, and which reset time the tool reported, twice. Return `None` if the reset has moved along with the clock.

| Asked at | Reported reset | Asked again at | Reported reset | Result |
| :--- | :--- | :--- | :--- | :--- |
| 12:00 | 17:00 | 12:10 | 17:10 | `None`: it runs away |
| 12:00 | 17:00 | 12:10 | 17:00 | 17:00 |
| 12:00 | 17:00 | 12:10 | 17:01 | 17:01: only rounding |
| 12:00 | 17:00 | 12:10 | 22:00 | 22:00: a new period |

**Checkpoint 7:** `python3 check.py starter moving` passes.

---

## Step 8 — Check Everything

```bash
python3 check.py starter
```

**Expected output:** 13 lines with `[PASS]` and `ALL CHECKS PASSED`, after about 6 seconds. Then compare your work with `solution/`.

---

## Common Errors

| What you see | Likely cause | First thing to check |
| :--- | :--- | :--- |
| `the clock stood still` | A blocking call is still there | Look for `read()`, `wait()` or `time.sleep()` without `await` |
| `a limit of 1 s took 5.0 s` | Something waits for the pipe | Your tidying up: `child.wait()`, or reading until the end |
| `still running afterwards: helper` | Only the tool got the signal | `start_new_session=True` and `os.killpg`, not `child.kill()` |
| `a child has ended but was never collected` | No `wait()` after the kill | Is it in `finally`? |
| `noticed only after 1.0 s` (check `empty`) | Your own copy of the writing end is open | `os.close(write_end)` right after the start |
| `it was still not finished after 15 s` | An endless loop, often `readline()` at the end of the output | What does your loop do with an empty line? |

---

## Tinker & Explore

> **[Hardware / Hobbyist Track]**
> 1. **Ask a real tool.** Write a small program that uses your `ask()` with `["git", "--version"]`, and one with a command that doesn't exist. Is the message useful?
> 2. **Look inside.** Start `python3 fake_quota.py stuck report | cat` in one terminal. In another, use the commands of the [cookbook](../../reference/reproduction-cookbook.md) to find the helper and its pipe.
> 3. **Try the easy way.** Put the old, blocking code into a thread with `loop.run_in_executor`. The clock then goes on. Which checks still fail, and why?

> **[Grad / Honors Extension]**
> 1. **Several at once.** Ask five tools at the same time, two of them `stuck`. Does each limit hold? Now allow only two at a time with `asyncio.Semaphore`, and work out the longest possible total time before you measure it.
> 2. **Catch the one that got away.** On Linux, make a control group for the tool (this works without root under `systemd-run --user --scope`) and end `escaped` with it. What does your solution do on a computer without systemd?
> 3. **Cancel twice.** Cancel the task again while it is tidying up. What is left behind? Repair it with `asyncio.shield`, and write a check for it.
