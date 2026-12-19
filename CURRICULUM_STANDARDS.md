# Curriculum Standards & Pedagogical Design

This document defines the quality bar for every course, lesson, hands-on lab, reference blueprint, and case study in **Engineering Course Works**.

---

## 1. Core Pedagogical Principles

### Plain, Simple English (Always)
- Write every lesson, lab, diagram label, and comment in **plain, simple English**.
- Use short, clear sentences and everyday words instead of heavy academic or corporate jargon.
- If a technical term is necessary, introduce it in simple words right away (e.g., *"a socket — a software endpoint that lets two programs send bytes to each other"*).
- Even inside `[Grad / Honors Extension]` and `[Hardware / Hobbyist Track]` blocks, stay clear and direct. Deep ideas do not need complicated wording.

### Zero-Prior-Knowledge Entry (No Silent Jumps)
- Never assume the student already knows domain jargon, acronyms, or implicit setup steps.
- Define every new term on first use with a plain-English intuition before introducing formal notation or code.
- **Never skip a link in a causal chain.** If `B` happens because of `A` only when `C` is true, state `C` explicitly.
- Link back to [Foundations (Module 00)](./foundations/README.md) for universal skills (terminal, Git, debugging) rather than duplicating them in every course.

### Concept-to-Practice Progression (Bloom's Ladder)
Every module should guide the learner upward through four stages:
1. **Why it exists (Motivation & Stakes):** Start with the concrete problem that breaks without this concept.
2. **How it works (Mental Model & Causal Chain):** Use ASCII/Mermaid diagrams, data-flow traces, and small worked examples. State units, boundaries, and counterintuitive traps explicitly.
3. **Build & Observe (Guided Hands-On Lab):** Learners run, modify, and measure real code/systems with explicit verification checkpoints.
4. **Break, Debug & Extend (Mastery):** Learners diagnose a controlled failure mode (often derived from a real bug we encountered), explore safely on their own machine or hardware (`Tinker & Explore`), and optionally tackle a `[Grad / Honors Extension]`.

### Three-Track Design (Undergraduate + Hobbyist / Reproduction + Graduate)
Every course serves three audiences cleanly in the same structure without overwhelming beginners:
- **Undergraduate Core:** Self-contained, approachable, step-by-step lessons and laptop-runnable labs with starter skeletons and clear success checks.
- **Hobbyist / Maker & Reproduction Track:** Marked with `> **[Hardware / Hobbyist Track]**` callouts inside lessons/labs, backed by a dedicated **`reference/`** folder (`reference/hardware-blueprint.md` and `reference/reproduction-cookbook.md`). Preserves real-world pinouts, register bitfields, CLI diagnostic commands, cheap practice hardware options, safety warnings, and end-to-end reproduction steps.
- **Graduate / Honors Extensions:** Marked clearly with `> **[Grad / Honors Extension]**`. Adds deeper internals (kernel/ABI/protocol mechanics, concurrency proofs, failure-mode matrices, benchmarks, or primary-source paper/RFC readings) without cluttering the introductory path.

---

## 2. Hands-On Lab Reproducibility & Exploration Rules

A lab is **not done** until a learner can run it cleanly on a fresh machine:
- **Explicit Environment Setup:** Every course has a `setup/README.md` with exact dependency versions, a one-line verification command, and an optional **Real Hardware Options & Safety Guardrails** table for hobbyists.
- **Hardware-Independent Core + Optional Hardware Track:** If a real project involved specialized hardware (e.g., an embedded board, smartphone SoC, modem, DSP, or custom PCB), the core lab **must** provide a software-accessible path (Python/C simulation, Docker container, QEMU, Linux virtual devices like `snd-aloop` / `veth`, or binary fixtures) so anyone with a laptop can complete it. Real-hardware commands and reproduction steps live cleanly alongside in `[Hardware / Hobbyist Track]` callouts and `reference/`.
- **Starter vs. Solution Separation:** Every lab includes a `starter/` directory (what the learner edits) and a separate `solution/` directory (verified working reference + explanation).
- **Observable Checkpoints:** Every lab step tells the learner *what output or metric proves it worked* (and the most common failure message + how to diagnose it).
- **Tinker & Explore Prompts:** End each lab with 2–3 safe, open-ended exploration ideas so curious students and hobbyists can inspect their own machine or hardware right away.

---

## 3. Turning Real Project Work into Coursework (Preservation Rule)

When distilling an active engineering project into a course:
1. **Abstract the Principle:** Ask *"What general CS/engineering principle did we just use or uncover?"* (e.g., *backpressure in single-threaded I/O loops*, *fixed-point register encoding*, *deferred probing*, *MIPI RAW10 packing*).
2. **Never Compress Away Real Reference Details (Preservation Rule):** Do **not** delete concrete register maps, I2C/GPIO/rail pinout tables, hex init sequences, timing/bandwidth calculations, real `dmesg`/tool log signatures, or step-by-step reproduction commands when turning project notes into a course. Keep `lesson.md` readable and focused on first principles, and preserve every dense reference table and reproduction command in **`reference/hardware-blueprint.md`**, **`reference/reproduction-cookbook.md`**, or collapsible `<details>` blocks!
3. **Preserve the Real Debugging Story (Sanitized):** Real bugs make the best `case-studies/`. Record:
   - The symptom observed
   - The misleading hypothesis (what *looked* like the cause)
   - The physical/telemetry evidence that revealed the truth
   - The root cause and fix
   - A reproducible mini-lab where the learner can trigger and fix the same class of bug
4. **Update Incrementally:** Log every meaningful addition in the course's `COURSE_LOG.md` so the curriculum evolves organically alongside real projects.

---

## 4. Public Repository Privacy & PII Scrubbing (Mandatory)

This repository is for open educational use. **Scrub all private data and Personally Identifiable Information (PII)** before writing or saving anything into a course, lab, reference blueprint, log, diagram, screenshot, or sample config — remove it or replace it with safe, fictional placeholders.

### Never Include (Always Scrub or Replace)
- **PII:** Real names, personal or work emails, personal GitHub/profile handles, phone numbers, home/office addresses, account IDs, or user IDs
- **Unique Unit & Network Identifiers:** Real MAC addresses, device serial numbers, factory module barcodes, IMEI/IMSI/ICCID numbers, screen unlock PINs, real deployment domains, hostnames, private LAN IPs, or live server/network layouts
- **Local Machine & Cloud Details:** Local OS usernames, absolute home or scratchpad paths, cloud project IDs, service-account IDs, API keys, passwords, tokens, or certificates
- **Private Work:** Proprietary/closed-source code copied from private repos, client/company names, proprietary firmware binary blobs (`.mbn`, `.fw`, `.mdt`), or unpatched vulnerability details of real production systems

### Always Keep (Public Engineering Facts — Do NOT Over-Scrub!)
- Public silicon, IC, and sensor part numbers (e.g., `MSM8917`, `PM8937`, `SM5703`, `EA8061S`, `IST3038H`, `HI-846`, `S5K5E3YX`, `DW9768`)
- Public datasheet register addresses, bitmasks, hex init sequences, I2C 7-bit addresses, GPIO pin mappings, voltage rails, and timing/bandwidth math
- Public open-source tool names, kernel subsystems, build flags, and sanitized `dmesg` / CLI diagnostic commands

### Safe RFC & Fictional Placeholders
- People / Users: `Alex`, `Sam`, `labuser`, `student@example.com`
- Domains / Companies: `example.com`, `lab.example.org`, `Acme Lab`
- IPs: `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` (RFC 5737)
- Hardware IDs / Phones / PINs: `02:00:00:00:00:01`, `SN-000001`, `+1-555-0100`, `123456`
- Paths: `/path/to/workspace`, `./starter/`

---

## 5. Multi-Project Git Workflow (Worktrees, Preserved Branches & PRs)

Because multiple engineering projects feed coursework into this repository (often concurrently):
- **Keep `master` clean:** Never commit or push coursework updates directly to `master`.
- **One isolated worktree & preserved branch per course:** Create or reuse `../Eng_Course_Works-worktrees/<course-slug>` on branch `course/<course-slug>` (or `standards/<topic>` for shared repo-wide edits).
- **Pre-authorized branch delivery (after verification):** Once all lab tests, markdown link checks, and PII/privacy checks pass inside the worktree branch, contributors and AI agents are pre-authorized to `git commit`, `git push -u origin <branch>`, and open/update a Pull Request into `master` (e.g., via `gh pr create`), leaving the PR open for human review.
- **Preserve the branch:** Keep `course/<course-slug>` after merging (prefer standard merge commits on GitHub; merge `origin/master` into `course/<course-slug>` before starting the next milestone). Never force-push, merge PRs, or delete branches without explicit user approval.
