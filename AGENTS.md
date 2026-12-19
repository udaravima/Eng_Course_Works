# Repository Agent Instructions (`Eng_Course_Works`)

This repository holds university-level Computer Science and Engineering coursework (Undergraduate Core + Graduate/Honors Extensions) distilled from real-world engineering projects.

## Mandatory Rules for Agents Working Here

1. **Follow the Curriculum Standards:** Read and follow [CURRICULUM_STANDARDS.md](./CURRICULUM_STANDARDS.md) before authoring or editing any course material.
2. **Plain, Simple English & Zero-Prior-Knowledge First:** Write everything in plain, simple English (short sentences, everyday words). Write for an undergraduate student seeing the topic for the first time: define technical terms simply on first use, explain full cause-and-effect chains, include diagrams, and put advanced theory/internals inside `[Grad / Honors Extension]` callouts.
3. **Hands-On & Reproducible:** Every concept module should connect to a runnable hands-on lab (`starter/` + `solution/` + verification checkpoints). When real hardware is involved, always provide a software/container/mock equivalent so any student can run the lab on a laptop.
4. **Use the Scaffolding:** Create new courses via `./scripts/new_course.sh <slug> "<Title>"` (from `templates/course-template/`), register them in [CATALOG.md](./CATALOG.md), and record incremental additions in the course's `COURSE_LOG.md`.
5. **Strict Privacy & PII Scrubbing:** Scrub all PII and private data — remove or replace real names, emails, phone numbers, addresses, company/project names, proprietary code, real domains/IPs, device serials/MACs, local usernames/home paths, secrets, and live system topology with safe placeholders (`Alex`, `student@example.com`, `example.com`, `192.0.2.x`, `+1-555-0100`, `/path/to/lab`).
6. **Verify Before Finishing:** Test any lab scripts, starter code, or solutions you write so students never hit broken instructions.
7. **Git Discipline:** Do not run `git commit` or `git push` without explicit user permission.
