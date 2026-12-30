# Reliable Subprocesses and Event Loops

> **Track:** Track C — Software Architecture, Web & Security Engineering  
> **Level:** Undergraduate Core (no prior knowledge of the topic) + Hobbyist Track + Graduate / Honors Extensions  
> **Prerequisites:** [Foundations (Module 00)](../../foundations/README.md); you can read simple Python functions  
> **Status:** Draft. One module, two labs and two case studies are finished. The [roadmap](#roadmap) says what is planned

---

## Why This Course Exists

Programs ask other programs all the time. An editor asks Git, a status bar asks a battery tool, a web server asks an image converter. On the first day this works with one line of code. Then one of the tools hangs, and your window turns grey. Or a time limit of 60 seconds lasts for 90. Or the tool gets an update, and your screen calmly shows "0% used", which is wrong.

In this course you learn how to ask another program so that your own program never freezes, never waits longer than it promised, leaves nothing running behind, and never shows a number it doesn't know.

---

## What You Can Do Afterwards

1. Explain why one blocking call stops a whole window, and see it happen.
2. Say when a pipe ends, and why a program you have never heard of can keep yours waiting.
3. Write a function in Python that asks a tool with a time limit that really holds, ends the tool with its helpers, and can be cancelled.
4. Recognise answers that look fine but are wrong: a new format, a date without a year, a reset time that runs away.
5. Show an unknown value as unknown, with its reason and its age.

---

## Course Map

| # | Part | Type | Topic | Time |
| :--- | :--- | :--- | :--- | :--- |
| 00 | [Setup](./setup/README.md) | Setup | Python 3.9 or newer, nothing else | 5 min |
| 01 | [Asking Another Program Without Freezing](./modules/01-asking-another-program/lesson.md) ([Self-Check](./modules/01-asking-another-program/check-yourself.md)) | Lesson | Event loop, child processes, pipes, time limits, cancelling, "unknown is not zero" | 35 min |
| L1 | [Ask Without Freezing](./labs/lab-01-ask-without-freezing/README.md) | Lab | Repair a program that freezes and shows wrong numbers; 13 automatic checks | 90–120 min |
| CS1 | [The Sixty Seconds That Lasted Ninety](./case-studies/cs-01-the-sixty-seconds-that-lasted-ninety.md) | Case study | Four real faults of one evening | 20 min |
| L2 | [When a reading expires](./labs/lab-02-reset-boundaries/README.md) | Lab | Calculate a daily budget from fresh readings | 20 min |
| CS2 | [A recommendation beside a blank meter](./case-studies/cs-02-reset-gap.md) | Case study | Reproduce a reset gap | 10 min |
| REF | [Blueprint](./reference/hardware-blueprint.md) and [Cookbook](./reference/reproduction-cookbook.md) | Reference | Measured times, signals, differences between systems; commands to look at pipes and process groups | As needed |

---

## Roadmap

This part doesn't exist yet. It is a plan, not a promise with a date:

- **Module 02 — Many questions at once.** Several tools at the same time, a limit on how many, and retries that don't make a problem worse.
- **Module 03 — Talking with a program that stays.** Requests and answers over one pipe, and what to do when the other side restarts.
- **A future lab** for Windows, with job objects instead of process groups.
- **Capstone** — a small status panel that asks three tools and survives all of their faults.

---

## How to Work Through It

1. Do the [setup](./setup/README.md).
2. Read the [lesson](./modules/01-asking-another-program/lesson.md) and answer the [questions](./modules/01-asking-another-program/check-yourself.md).
3. Do the [lab](./labs/lab-01-ask-without-freezing/README.md) in `starter/`, and only then look into `solution/`.
4. Read the [case study](./case-studies/cs-01-the-sixty-seconds-that-lasted-ninety.md).
5. Run [Lab 02](./labs/lab-02-reset-boundaries/README.md) and its reset drill.

The [course log](./COURSE_LOG.md) shows how this course grows.
