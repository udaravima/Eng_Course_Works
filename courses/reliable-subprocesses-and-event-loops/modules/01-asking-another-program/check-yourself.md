# Check Yourself — Module 01

Answer in your own words **before** you open the answers. If you can't say *why* something is true, go back to that section of the [lesson](./lesson.md).

---

### Question 1
A program with a window calls a tool that needs 4 seconds. During this time the window doesn't react, although the processor has almost nothing to do. Why?

<details>
<summary>Answer</summary>

The window has an event loop with one worker. The call waits without giving the worker back, so it blocks. Clicks and redraws are waiting in the queue, but nobody takes them. The program isn't too slow; it isn't looking.

</details>

---

### Question 2
You kill a tool after 10 seconds, and `read()` still doesn't return. Explain the chain of causes.

<details>
<summary>Answer</summary>

`read()` waits for the end of the output → the output ends only when all copies of the writing end are closed → the tool had started a helper, which inherited a copy → the kill ended the tool, not the helper → the copy is still open → `read()` goes on waiting until the helper ends.

</details>

---

### Question 3
What is a zombie, and why doesn't `kill -9` help against it?

<details>
<summary>Answer</summary>

A process that has already ended, but whose exit code hasn't been collected by its parent. There is nothing left to end. The parent must collect it, with `wait()` for example. If the parent ends, another process takes over the zombie and collects it.

</details>

---

### Question 4
A colleague writes: `used = report.get("used", 0)`. The screen shows "0% used". Name two very different situations in which this happens.

<details>
<summary>Answer</summary>

1. Nothing has been used. The 0 is true.
2. The report has no field `used` any more, for example after an update of the tool. The 0 is invented.

The screen can't tell them apart, so the user can't either. Use `None` for "unknown", and show "unknown" with the reason and the age of the last good value.

</details>

---

### Question 5
On 1 January 2027 at 00:05 a report says `resets Dec 31, 23:59`. Which year is meant, and does your rule find it?

<details>
<summary>Answer</summary>

2026. The reset was six minutes ago. The rule "add one year if the date is in the past" is wrong here: it would give 31 December 2027. The rule "take the closest of last, this and next year" finds the right one in both directions.

</details>

---

### Question 6
Why is "ask for the version first" safer than "ask, and look at the error"?

<details>
<summary>Answer</summary>

An older version may not fail at all. It may ignore the unknown word and do something else, such as opening a window and waiting for a user. There is no error to look at. `--version` is a question that old versions usually know as well. It still needs a time limit.

</details>

---

### Question 7 `[Grad / Honors Extension]`
Your `ask()` puts the tool into a process group and ends the group. Describe a helper that survives this. What can you still promise to your caller, and what would you need to promise more?

<details>
<summary>Answer</summary>

A helper that calls `setsid()` (or is started with `start_new_session=True`) is in a new session and a new group, so the signal doesn't reach it. You can still promise to return in time, because you close your own end of the pipe and don't wait for the end of the output. You can't promise that nothing is left running.

For that you need something a process can't leave by itself: a control group (`cgroup.kill`) on Linux or a job object on Windows. The price: more rights or more set-up, and code that works on one system only. Also ask whether you *want* this. Some tools start a shared background service on purpose, and ending it may disturb other programs.

</details>
