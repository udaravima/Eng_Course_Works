# Curriculum Standards & Pedagogical Design

This document defines the quality bar for every course, lesson, hands-on lab, and case study in **Engineering Course Works**.

---

## 1. Core Pedagogical Principles

### Plain, Simple English (Always)
- Write every lesson, lab, diagram label, and comment in **plain, simple English**.
- Use short, clear sentences and everyday words instead of heavy academic or corporate jargon.
- If a technical term is necessary, introduce it in simple words right away (e.g., *"a socket — a software endpoint that lets two programs send bytes to each other"*).
- Even inside `[Grad / Honors Extension]` blocks, stay clear and direct. Deep ideas do not need complicated wording.

### Zero-Prior-Knowledge Entry (No Silent Jumps)
- Never assume the student already knows domain jargon, acronyms, or implicit setup steps.
- Define every new term on first use with a plain-English intuition before introducing formal notation or code.
- **Never skip a link in a causal chain.** If `B` happens because of `A` only when `C` is true, state `C` explicitly.
- Link back to [Foundations (Module 00)](./foundations/README.md) for universal skills (terminal, Git, debugging) rather than duplicating them in every course.

### Concept-to-Practice Progression (Bloom's Ladder)
Every module should guide the student upward through four stages:
1. **Why it exists (Motivation & Stakes):** Start with the concrete problem that breaks without this concept.
2. **How it works (Mental Model & Causal Chain):** Use ASCII/Mermaid diagrams, data-flow traces, and small worked examples. State units, boundaries, and counterintuitive traps explicitly.
3. **Build & Observe (Guided Hands-On Lab):** Students run, modify, and measure real code/systems with explicit verification checkpoints.
4. **Break, Debug & Extend (Mastery):** Students diagnose a controlled failure mode (often derived from a real bug we encountered) and optionally tackle a `[Grad / Honors Extension]`.

### Dual-Track Design (Undergraduate + Graduate)
- **Undergraduate Core:** Self-contained, approachable, step-by-step labs with starter skeletons and clear success checks.
- **Graduate / Honors Extensions:** Marked clearly with `> **[Grad / Honors Extension]**`. Add deeper internals (kernel/ABI/protocol mechanics, concurrency proofs, failure-mode matrices, benchmarks, or primary-source paper/RFC readings) without cluttering the introductory path.

---

## 2. Hands-On Lab Reproducibility Rules

A lab is **not done** until a student can run it cleanly on a fresh machine:
- **Explicit Environment Setup:** Every course has a `setup/README.md` with exact dependency versions and a one-line verification command.
- **Hardware-Independent Fallback:** If a real project involved specialized hardware (e.g., an embedded board, modem, DSP, or custom PCB), the lab **must** provide a software-accessible path (Docker container, QEMU, Linux virtual devices like `snd-aloop` / `veth`, simulator, or mock harness) so any student with a laptop can complete the hands-on session. Real-hardware instructions can be included alongside as an optional hardware track.
- **Starter vs. Solution Separation:** Every lab includes a `starter/` directory (what the student edits) and a separate `solution/` directory (verified working reference + explanation).
- **Observable Checkpoints:** Every lab step tells the student *what output or metric proves it worked* (and the most common failure message + how to diagnose it).

---

## 3. Turning Real Project Work into Coursework

When distilling an active engineering project into a course:
1. **Abstract the Principle:** Ask "What general CS/engineering principle did we just use or uncover?" (e.g., *backpressure in single-threaded I/O loops*, *eventual consistency in async control planes*, *impedance matching*, *CSRF & session boundaries*).
2. **Preserve the Real Debugging Story (Sanitized):** Real bugs make the best `case-studies/`. Record:
   - The symptom observed
   - The misleading hypothesis (what *looked* like the cause)
   - The physical/telemetry evidence that revealed the truth
   - The root cause and fix
   - A reproducible mini-lab where the student can trigger and fix the same class of bug
3. **Update Incrementally:** Log every meaningful addition in the course's `COURSE_LOG.md` so the curriculum evolves organically alongside real projects.

---

## 4. Public Repository Privacy & PII Scrubbing (Mandatory)

This repository is for open educational use. **Scrub all private data and Personally Identifiable Information (PII)** before writing or saving anything into a course, lab, log, diagram, screenshot, or sample config — remove it or replace it with safe, fictional placeholders.

**Never include:**
- **PII:** Real names, personal or work emails, phone numbers, home/office addresses, account IDs, user IDs, or profile handles
- **Device & Network Identifiers:** Real MAC addresses, serial numbers, IMEI/IMSI numbers, real deployment domains, hostnames, private LAN IPs, or live server/network layouts
- **Local Machine & Cloud Details:** Local OS usernames, absolute home or scratchpad paths, cloud project IDs, service-account IDs, API keys, passwords, tokens, or certificates
- **Private Work:** Proprietary/closed-source code copied from private repos, client/company names, or unpatched vulnerability details of real production systems

**Always replace with safe RFC or fictional placeholders:**
- People / Users: `Alex`, `Sam`, `labuser`, `student@example.com`
- Domains / Companies: `example.com`, `lab.example.org`, `Acme Lab`
- IPs: `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` (RFC 5737)
- Hardware IDs / Phones: `00:11:22:33:44:55`, `SN-000001`, `+1-555-0100`
- Paths: `/path/to/workspace`, `./starter/`
