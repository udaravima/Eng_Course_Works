---
name: university-coursework-authoring
description: >-
  Create, update or review engineering coursework in plain English. Use for project-to-course coverage reviews, beginner lessons, offline labs and debugging case studies in your coursework repository.
---

# University Coursework Authoring Skill

Transform real-world engineering work into clean, open-source university coursework in the selected repository so an undergraduate CS/CE student starting with **zero prior domain knowledge** can learn from first principles — with **Graduate / Honors extensions** for deeper study.

For deeper pedagogical patterns and file-by-file templates, read:
- [references/pedagogy-guide.md](./references/pedagogy-guide.md)
- [references/course-blueprint.md](./references/course-blueprint.md)

---

## When to Trigger

Apply this workflow when:
- The user explicitly asks to document a project, concept, or session as coursework.
- A project reaches a natural milestone (feature complete, architecture settled, tricky root-cause bug solved, or project wrap-up) — propose or perform an incremental coursework update.
- **Do not** interrupt mid-debugging or mid-implementation to write lectures unless asked.

---

## Step-by-Step Workflow

### 1. Map the Real Work to a Course
Read the repository’s `CURRICULUM_STANDARDS.md` first. Inspect `CATALOG.md`, the course folders and any active course worktrees. A new lesson may still be on a branch.

For a coverage review, match each project topic to a lesson, a worked example and a task the student can actually do. Read the material before judging it. A passing mention, a reference table and a tested exercise offer different levels of help. Point to the relevant files and explain what a learner still cannot do. Keep a review read-only unless changes are requested.

For authoring, select the course working folder **before** creating or changing files.
- **Existing course fits?** Plan an incremental update (new module, new lab, new case study, or refinement) and log it in `courses/<slug>/COURSE_LOG.md`.
- **New subject domain?** Scaffold a new course using:
  ```bash
  bash scripts/new_course.sh <course-slug> "<Course Title>"
  ```
  Choose a domain-oriented, evergreen slug (e.g., `embedded-linux-realtime-audio`, `async-control-planes-and-ipc`, `web-auth-and-trust-boundaries`) — **never** a private client or proprietary project name.

### 2. Distill the Engineering Substance
Run the scaffold command from the course repository root for a new course. It writes relative to the script location.

Extract four concrete ingredients from the real work:
1. **Working Principles:** The underlying CS/EE/systems mechanisms (state machines, backpressure, memory models, protocols, concurrency, signal integrity, etc.).
2. **Causal Chains & Stakes:** What breaks if you get it wrong, exact units/semantics, and counterintuitive traps.
3. **Hands-On Practice:** A self-contained, runnable lab where the student builds, observes, and verifies the mechanism.
4. **Real-World Break & Fix (`case-studies/`):** Any non-trivial bug we diagnosed — symptom, misleading clue, telemetry/counter evidence, root cause, and minimal reproducible drill.

### 3. Enforce Plain, Simple English + Zero-Prior-Knowledge + Three-Track Design
Follow `CURRICULUM_STANDARDS.md`:
- Write **everything in plain, simple English** — short sentences, everyday words, no unnecessary jargon (even in graduate extensions).
- Assume **zero prior knowledge of the specific domain** (link to `foundations/` for terminal/Git/debugging basics).
- Define every new technical term simply on first use before code or formalism.
- Never skip a link in a causal chain; use Mermaid/ASCII diagrams and concrete worked examples with explicit units.
- Pair every concept module (`lesson.md` + `check-yourself.md`) with a hands-on lab (`labs/<lab-name>/` with `README.md`, `starter/`, `solution/`, and observable checkpoints).
- Put advanced theory, kernel/protocol internals, formal trade-offs, performance benchmarks, and paper/RFC readings inside `> **[Grad / Honors Extension]**` blocks so beginners are never overwhelmed while graduate students get real depth.

Read [the teaching guide](references/pedagogy-guide.md) for the beginner walkthrough and lab checks. Apply plain English to headings, diagrams, code comments, errors, answer keys and advanced sections too. When extending a course, check whether the existing setup, study order, reference guide and final project still agree with the new material.

### 4. Guarantee Hardware-Independent Accessibility
If the real project used specialized hardware (embedded board, modem, DSP, custom PCB, private cloud):
- Always build a **laptop-runnable hands-on path** (Docker container, QEMU, Linux virtual devices like `snd-aloop`/`veth`, Python/C simulator, or mock harness) so any student can run every lab.
- Optionally add a "Real Hardware Track" section alongside it.

### 5. Mandatory Privacy & PII Scrubbing Audit
Before finishing any file in the selected repository, scrub or replace **all** PII and private data with safe fictional/RFC placeholders. Verify **zero** leakage of:
- **PII:** Real names, personal/work emails, phone numbers, addresses, user/account IDs, handles
- **Device & Network IDs:** Real domains, hostnames, private LAN IPs, MAC addresses, serials, IMEI/IMSI, live server topology
- **Local & Cloud Details:** Local OS usernames, absolute home/scratchpad paths, cloud project/service-account IDs, secrets, API keys, tokens
- **Private Work:** Proprietary/closed-source code copied from private repos, client/company names, or unpatched production vulnerabilities

Replace with safe placeholders only (`Alex`, `student@example.com`, `example.com`, `192.0.2.x`, `+1-555-0100`, `00:11:22:33:44:55`, `SN-000001`, `/path/to/lab`).

### 6. Verify & Register
1. Follow the published steps from the stated folder. Check the untouched starter, a completed exercise and a realistic mistake in a disposable copy. Confirm that correcting the mistake restores the expected result. Check local links and test each runtime you claim to support. Report starter prompts, passing solutions and untested environments separately.
2. Update `courses/<slug>/COURSE_LOG.md` with the date, area updated, and principle distilled.
3. Keep `courses/<slug>/course.json` (title, tagline, track, icon, status, prerequisites, tags) and `courses/<slug>/README.md` roadmap up to date, and run `python3 scripts/build_index.py --validate-only`. In the standalone starter, run `python3 scripts/build_index.py` to regenerate the catalog. In a repository with automatic indexing, follow its instructions.
4. Follow the branch workflow below within the authorized scope. Report what changed locally, what was published and what remains unverified. A course branch, the merged catalog and a running learning app can each contain different versions.

## Three-Track Model, Preservation Rule & Hobbyist Reproduction
- **Three tracks in every course:**
  1. **Undergraduate Core:** Plain simple English, zero prior knowledge, laptop-runnable labs (`starter/` + `solution/` + checkpoints).
  2. **Hardware / Hobbyist Track (`> **[Hardware / Hobbyist Track]**` + `reference/`):** Preserve real pinouts, I2C/bus/register bitfields, hex init sequences, timing math, CLI diagnostics, cheap practice hardware options + safety guardrails (`setup/README.md`), lab **Tinker & Explore** prompts, and `reference/hardware-blueprint.md` + `reference/reproduction-cookbook.md`.
  3. **Graduate / Honors Track (`> **[Grad / Honors Extension]**`):** Kernel/ABI/protocol internals, formal trade-offs, and hardening extensions.
- **Preservation Rule:** Never compress away concrete register maps, pin tables, timing calculations, or reproduction commands—keep `lesson.md` approachable and place dense tables in `reference/`.
- **Privacy vs. Public Hardware Facts:** Always scrub personal PII, handles, PINs, private LAN IPs, unique unit IMEIs/MACs/serials, local paths, and proprietary binary blobs—never over-scrub public IC part numbers, datasheet registers, bus topologies, or open-source reproduction commands.

## Local work and publication

Use the repository the user selected. If it has no course tools, offer the starter folder in the release archive. Keep existing files intact. For Git projects, follow their branch rules and use a separate working copy for each course when needed. In a standalone folder, edit the selected course in place.

Ask before publishing unless the user already authorized the action. This skill grants no permissions to upload, push, merge, deploy or change a library. Report which checks ran and what remains local.
