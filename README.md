# Engineering Course Works

> **Learn computer science and systems engineering from first principles through real-world engineering problems, guided hands-on labs, hardware reproduction blueprints, and production-inspired debugging challenges.**

This repository is a living, open-source engineering curriculum designed for **undergraduate CS/CE students and self-taught hobbyists starting with zero prior domain knowledge**, with dedicated **Hardware / Hobbyist Reproduction** blueprints and **Graduate / Honors extensions** for deeper study.

Every course here is distilled from real engineering work — real architectures, working principles, pinouts and register maps, trade-offs, and hard-won debugging lessons — rebuilt into clean, self-contained, reproducible learning modules.

---

## How to Start

1. **New to command-line tools, Git, or systematic debugging?**
   Start with [**Foundations (Module 00)**](./foundations/README.md). It assumes no prior tooling knowledge and gets your environment ready for every course in this repository.
2. **Browse the Course Catalog**
   Open [**CATALOG.md**](./CATALOG.md) to pick a course by topic track, difficulty level, or prerequisite chain.
3. **Follow the Learning Loop inside each course:**
   - **`setup/`** — Prepare and verify your laptop lab environment (plus optional real-hardware safety guide).
   - **`modules/`** — Read the first-principles lesson, trace the causal chain, and answer `check-yourself.md`.
   - **`labs/`** — Build from `starter/` first; check `solution/` only after you have attempted the lab or hit a verified blocker, then try the **Tinker & Explore** prompts.
   - **`reference/`** — Dive into complete sanitized hardware blueprints (pinouts, I2C/register maps, init sequences) and end-to-end reproduction cookbooks.
   - **`case-studies/`** — Diagnose real-world failure modes ("Break & Fix" scenarios distilled from real engineering bugs).
   - **`capstone/`** — Integrate everything in an end-of-course mini-project graded against a clear rubric.

---

## Three-Track Learning Model

Every course supports three depth/hands-on paths in the same clean structure:

| Track | Target Audience | Focus |
| :--- | :--- | :--- |
| **Core Track (Undergraduate)** | 1st–4th year CS/CE students & beginners (zero prior domain knowledge) | First-principles intuition, mental models, guided laptop-runnable hands-on labs, clean working implementations, debugging fundamentals. |
| **Hardware / Hobbyist Track** | Makers, tinkerers & builders reproducing on real hardware | Full sanitized pinouts, I2C/register maps, CLI diagnostic recipes, cheap practice hardware options, safety guardrails, and end-to-end reproduction cookbooks (`reference/`). |
| **Honors / Graduate Track** | Advanced undergrads & graduate students | Formal trade-offs, kernel/protocol/runtime internals, concurrency & failure-mode analysis, performance measurement, open-ended research & hardening extensions. |

Look for **`[Hardware / Hobbyist Track]`** and **`[Grad / Honors Extension]`** callouts in lessons, labs, and capstone rubrics.

---

## Repository Layout

```text
Eng_Course_Works/
├── README.md                  # You are here
├── CATALOG.md                 # Master index of all courses, tracks, and prerequisites
├── CURRICULUM_STANDARDS.md    # Pedagogical framework, lab standards, preservation & privacy rules
├── AGENTS.md                  # Instructions for AI agents maintaining this curriculum
├── foundations/               # Module 00: Universal zero-prior-knowledge onboarding
├── courses/                   # Individual courses organized by slug (with modules/, labs/, reference/, case-studies/, capstone/)
├── templates/                 # Reusable course, module, lab, reference, and case-study templates
└── scripts/                   # Helper scripts (e.g., new_course.sh)
```

---

## Contributing & Maintaining Courses

Courses grow incrementally as new engineering projects, principles, and debugging lessons are encountered. See [CURRICULUM_STANDARDS.md](./CURRICULUM_STANDARDS.md) for the quality bar and [scripts/new_course.sh](./scripts/new_course.sh) to scaffold a new course cleanly.

### Multi-Project Branch & Worktree Workflow
To prevent concurrent projects from overlapping on `master`:
1. Keep the main `Eng_Course_Works/` checkout on `master`.
2. Create (or reuse) an isolated git worktree and branch per course:
   ```bash
   git fetch origin
   git worktree add ../Eng_Course_Works-worktrees/<course-slug> -b course/<course-slug> origin/master
   ```
3. Author, verify, and commit inside that worktree, then push `course/<course-slug>` and open a Pull Request into `master` (preserving the branch for future milestones, syncing `origin/master` before each new round of updates).
