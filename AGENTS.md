# Repository Agent Instructions (`Eng_Course_Works`)

This repository holds university-level and hobbyist-friendly Computer Science and Engineering coursework (**Undergraduate Core** + **Hardware / Hobbyist Reproduction Track** + **Graduate / Honors Extensions**) distilled from real-world engineering projects.

## Mandatory Rules for Agents Working Here

1. **Follow the Curriculum Standards:** Read and follow [CURRICULUM_STANDARDS.md](./CURRICULUM_STANDARDS.md) before authoring or editing any course material.
2. **Plain, Simple English & Zero-Prior-Knowledge First:** Write everything in plain, simple English (short sentences, everyday words). Define technical terms simply on first use, explain full cause-and-effect chains, and include diagrams.
3. **Three-Track Structure & Preservation Rule:**
   - Keep `lesson.md` approachable for beginners (**Undergraduate Core**).
   - Add **`> **[Hardware / Hobbyist Track]**`** callouts, lab **Tinker & Explore** prompts, and a **`reference/`** folder (`hardware-blueprint.md` + `reproduction-cookbook.md`) so hobbyists and makers never lose real pinouts, register bitfields, hex sequences, CLI diagnostics, or reproduction steps.
   - Put deeper theory/kernel/protocol internals inside **`> **[Grad / Honors Extension]**`** callouts.
4. **Hands-On & Reproducible:** Every concept module should connect to a runnable laptop lab (`starter/` + `solution/` + verification checkpoints) with optional real-hardware exploration alongside.
5. **Use the Scaffolding & Dynamic Index Metadata:** Create new courses via `./scripts/new_course.sh <slug> "<Title>"` (from `templates/course-template/`), keep `courses/<slug>/course.json` accurate, validate with `python3 scripts/build_index.py --validate-only`, and record incremental additions in the course's `COURSE_LOG.md`. **Do NOT edit root `README.md` or `CATALOG.md` on a `course/<slug>` branch** — GitHub Actions automatically regenerates both on merge to `master` so parallel course PRs never conflict.
6. **Scrub PII, Preserve Public Hardware Facts:** Remove or replace all personal names/handles, PINs, emails, phone numbers, real domains/private LAN IPs, unique device serials/IMEIs/MACs, local usernames/paths, secrets, and proprietary binary blobs with safe RFC/fictional placeholders — while **preserving** public IC part numbers, register maps, bus/GPIO tables, timing math, and open-source reproduction commands.
7. **Verify Before Finishing:** Test any lab scripts, starter code, or solutions you write so learners never hit broken instructions.
8. **Branching, Worktrees & Pull Requests (Multi-Project Isolation):**
   - Keep the main checkout (`Eng_Course_Works/`) clean on `master` — **never commit directly to `master`** when updating or creating courses from active projects.
   - Work in an isolated git worktree on a dedicated branch per course (`course/<course-slug>`, or `standards/<topic>` for shared repo-wide edits) so concurrent projects/agents never overlap:
     ```bash
     git -C /path/to/Eng_Course_Works fetch origin
     git -C /path/to/Eng_Course_Works worktree add \
       ../Eng_Course_Works-worktrees/<course-slug> \
       -b course/<course-slug> origin/master
     ```
   - Reuse the same `course/<course-slug>` branch & worktree for future milestones of that course (preserve the branch after PR merge; sync/merge `origin/master` into `course/<course-slug>` before starting the next milestone, and prefer standard merge commits on GitHub when keeping long-lived branches).
   - **Pre-Approved Branch Git Actions:** Once all lab tests, link checks, and PII scrub checks pass inside your isolated worktree branch (`course/<course-slug>` or `standards/<topic>`), you are **pre-authorized** to `git commit`, `git push -u origin <branch>`, and open/update a Pull Request into `master` (e.g., via `gh pr create`), leaving the PR open for human review and keeping the branch preserved.
   - **Still Requires Explicit Permission:** Never commit or push directly to `master`, never force-push (`--force` / `--mirror`), and never merge a PR or delete a course branch without explicit user approval.
