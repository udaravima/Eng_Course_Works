# Pedagogy Guide: Teaching Engineering from First Principles

Use this guide when writing lessons, labs, and case studies for `your coursework repository`.

---

## 1. The Four-Layer Explanation Pattern

Write every section in **plain, simple English** — short sentences, everyday words, and clear examples. Never use fancy wording when a simple word works better.

Every concept lesson (`lesson.md`) should move smoothly through four layers:

1. **Concrete Stakes First ("Why should I care?")**
   - Open with a real scenario where something breaks, hangs, corrupts data, or wastes resources.
   - Never open with a dry encyclopedia definition.
2. **Intuitive Mental Model ("What is actually happening?")**
   - Explain the mechanism as a **causal chain**: *A causes B because of C, which produces D*.
   - Draw a small Mermaid or ASCII diagram showing components, boundaries, and data/control flow.
   - Define every new term on first use in plain English.
3. **Concrete Worked Example ("Show me real numbers")**
   - Trace one small input through the system step by step.
   - State **exact units and semantics** (ms vs. s, bytes vs. bits, 0-based vs. 1-based, what `0` or `-1` means).
4. **Traps, Invariants & Graduate Depth**
   - Explicitly flag counterintuitive behavior ("what looks true vs. what actually happens").
   - Close with `> **[Grad / Honors Extension]**` covering formal invariants, concurrency/failure trade-offs, runtime/kernel internals, or primary papers/RFCs.

---

## Read the lesson as a first-time student

Follow one example from the opening question to the answer. Hide the solution and ask whether the lesson gives enough information to predict the result. If a step depends on a term, a tool or a line of code the learner has never seen, teach that step first or link to a short introduction.

For example, “check the VLAN configuration” assumes the learner knows what to look for. Try this instead.

> A switch sends data between wired sockets. It can put sockets into separate groups. Each group has a number, called a VLAN ID. A laptop sends data in group 20. The outgoing socket allows only group 10. The cable light stays on because the wire is connected. The switch still drops the data because group 20 is missing from the allowed list. What would change if we added group 20 in the simulation?

Keep the precise technical name alongside the explanation so students can find it in manuals. Label fictional numbers and simplified rules. Say which observations came from real equipment, which came from a model and which are still guesses.

## 2. Designing Great Hands-On Labs

A great CS lab is **neither** a copy-paste tutorial (student learns nothing) **nor** an under-specified cliff (student gets stuck on tooling).

- **Scaffold the boring plumbing, leave the core mechanism to the student.** Put boilerplate (CLI flags, test harness, Makefile/Dockerfile) in `starter/` and mark focused `TODO` tasks where the student implements the key concept.
- **Checkpoint every 15–20 minutes.** Give an exact command and expected output/metric so the student gets immediate feedback.
- **Include a "Break It on Purpose" step.** Having a student intentionally trigger a buffer overflow, deadlock, timeout, or race condition — observe the exact error/counter — and then fix it builds permanent intuition.
- **Keep `solution/` clean and explained.** Add brief comments explaining *why* key lines exist, not just *what* syntax they use.

---

### Check what the exercise teaches

- Name the starting folder, file to edit, command and expected first output. Show a small unrelated example if the learner needs unfamiliar code.
- Ask for a prediction before showing the answer. Explain why the result follows. Include a second input that rules out a lucky guess.
- Break the mechanism being studied. For example, change the allowed group in a simulated switch while leaving the cable connected. A generic exercise that always returns the first answer only checks the test runner.
- Keep the expected answer fixed when testing a broken implementation. Restore the correct rule and run again. For a boundary such as “at least 6”, try 5, 6 and 7.
- Ask what the result cannot prove. A simulation can show how a switch rule works. A real cable or radio needs its own checks.

## 3. Writing a debugging case (`case-studies/`)

Real engineering bugs are the highest-leverage teaching material because textbooks rarely show how misleading symptoms look in practice. Always capture:
1. **Symptom** (what was visible)
2. **Misleading Hypothesis** (what an engineer might wrongly assume)
3. **Ground-Truth Evidence** (the exact counter, log, packet capture, or register value that disproved the guess)
4. **Root Cause & Principle** (the generalizable engineering lesson)
5. **Reproducible Mini-Drill** (how a student can reproduce the class of bug locally)

---

## 4. Calibrating Undergraduate vs. Graduate Depth

| Dimension | Undergraduate Core | Graduate / Honors Extension |
| :--- | :--- | :--- |
| **Goal** | Build accurate mental model + working implementation | Analyze limits, edge cases, and architectural trade-offs |
| **Math / Formalism** | Intuition + concrete worked numbers | Big-O/bounds, state-machine invariants, formal proofs/models |
| **Debugging** | Guided checkpoints + common-error table | Fault injection, telemetry analysis, adversarial/stress testing |
| **Reading** | Self-contained lesson + `man` pages | RFCs, kernel docs, seminal papers |
