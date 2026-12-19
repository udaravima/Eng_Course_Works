# {{COURSE_TITLE}}

> **Track:** *(e.g., Systems & OS / Networking / Embedded / Software Architecture / AI)*
> **Level:** Undergraduate Core (Zero Prior Domain Knowledge) + Hardware / Hobbyist Reproduction Track + Graduate / Honors Extensions
> **Prerequisites:** [Foundations (Module 00)](../../foundations/README.md) *(add any course-specific prereqs here)*
> **Status:** Draft

---

## Course Overview

*In 2–3 plain-English sentences: What real-world problem does this subject solve? What breaks if engineers get it wrong? What will a student or hobbyist be able to understand, build, reproduce, and debug by the end?*

---

## Learning Outcomes

### Undergraduate Core Track
By the end of this course, you will be able to:
1. Explain the core working principles and mental models from first principles.
2. Set up, build, and verify working implementations in laptop-runnable hands-on labs.
3. Diagnose common failure modes using telemetry, logs, and systematic debugging.

### Hardware / Hobbyist & Reproduction Track
Builders and tinkerers working through the optional hardware callouts and `reference/` blueprints will also be able to:
1. Read real component pinouts, register bitfields, and bus/protocol maps without guesswork.
2. Safely inspect, back up, test, and reproduce the system on accessible real hardware.

### Graduate / Honors Track
In addition to the core outcomes, graduate/honors students will be able to:
1. Analyze formal design trade-offs (latency, throughput, memory, consistency, safety).
2. Reason about low-level runtime, kernel, or protocol internals and edge cases.
3. Harden and benchmark a system against adversarial or degraded operating conditions.

---

## Course Roadmap

| # | Module / Lab / Reference | Type | Key Concepts | Estimated Time |
| :--- | :--- | :--- | :--- | :--- |
| 00 | [Environment Setup](./setup/README.md) | Setup | Tools, dependencies, optional hardware options & safety | 15–30 min |
| 01 | [Module 01: Fundamentals](./modules/01-fundamentals/lesson.md) | Lesson | Core problem, mental model, causal chain | 45 min |
| L1 | [Lab 01: Starter Lab](./labs/lab-01-starter/README.md) | Hands-On Lab | Build, run, observe, verify + Tinker & Explore | 60–90 min |
| REF | [Hardware / System Blueprint](./reference/hardware-blueprint.md) & [Reproduction Cookbook](./reference/reproduction-cookbook.md) | Reference | Full sanitized pinouts, register maps, & step-by-step reproduction | As needed |
| CS | [Case Studies](./case-studies/README.md) | Break & Fix | Real-world failure modes & postmortems | 45 min |
| CP | [Capstone Project](./capstone/README.md) | Mini-Project | End-to-end integration + rubric | 3–6 hrs |

---

## How to Work Through This Course

1. Complete [setup/README.md](./setup/README.md) and confirm the verification command passes.
2. Read each module's `lesson.md` and test your understanding with `check-yourself.md`.
3. Complete the corresponding lab in `labs/<lab-name>/starter/` before inspecting `solution/`, then try the **Tinker & Explore** ideas.
4. Keep [reference/hardware-blueprint.md](./reference/hardware-blueprint.md) and [reference/reproduction-cookbook.md](./reference/reproduction-cookbook.md) open whenever you want exact register tables or want to reproduce on real hardware.
5. Work through the sanitized real-world `case-studies/` and finish [capstone/README.md](./capstone/README.md).

See [COURSE_LOG.md](./COURSE_LOG.md) for how this course has evolved from real engineering sessions.
