# Engineering Course Works

> **Learn computer science and systems engineering from first principles through real-world engineering problems, guided hands-on labs, and production-inspired debugging challenges.**

This repository is a living, open-source university curriculum designed for **undergraduate Computer Science / Computer Engineering students starting with zero prior domain knowledge**, with dedicated **Graduate / Honors extensions** for deeper theoretical, architectural, and systems-level study.

Every course here is distilled from real engineering work — real architectures, working principles, trade-offs, and hard-won debugging lessons — rebuilt into clean, self-contained, reproducible learning modules.

---

## How to Start (For Students)

1. **New to command-line tools, Git, or systematic debugging?**
   Start with [**Foundations (Module 00)**](./foundations/README.md). It assumes no prior tooling knowledge and gets your environment ready for every course in this repository.
2. **Browse the Course Catalog**
   Open [**CATALOG.md**](./CATALOG.md) to pick a course by topic track, difficulty level, or prerequisite chain.
3. **Follow the Learning Loop inside each course:**
   - **`setup/`** — Prepare and verify your lab environment before reading code.
   - **`modules/`** — Read the first-principles lesson, trace the causal chain, and answer `check-yourself.md`.
   - **`labs/`** — Build from `starter/` first; check `solution/` only after you have attempted the lab or hit a verified blocker.
   - **`case-studies/`** — Diagnose real-world failure modes ("Break & Fix" scenarios distilled from real engineering bugs).
   - **`capstone/`** — Integrate everything in an end-of-course mini-project graded against a clear rubric.

---

## Dual-Track Learning Model

Every course supports two depth tiers in the same structure:

| Track | Target Audience | Focus |
| :--- | :--- | :--- |
| **Core Track (Undergraduate)** | 1st–4th year CS/CE students (zero prior domain knowledge) | First-principles intuition, mental models, guided step-by-step hands-on labs, clean working implementations, debugging fundamentals. |
| **Honors / Graduate Track** | Advanced undergrads & graduate students | Formal trade-offs, kernel/protocol/runtime internals, concurrency & failure-mode analysis, performance measurement, open-ended research & hardening extensions. |

Look for **`[Grad / Honors Extension]`** callouts in lessons, labs, and capstone rubrics.

---

## Repository Layout

```text
Eng_Course_Works/
├── README.md                  # You are here
├── CATALOG.md                 # Master index of all courses, tracks, and prerequisites
├── CURRICULUM_STANDARDS.md    # Pedagogical framework, lab standards, and privacy rules
├── AGENTS.md                  # Instructions for AI agents maintaining this curriculum
├── foundations/               # Module 00: Universal zero-prior-knowledge onboarding
├── courses/                   # Individual courses organized by slug
├── templates/                 # Reusable course, module, lab, and case-study templates
└── scripts/                   # Helper scripts (e.g., new_course.sh)
```

---

## Contributing & Maintaining Courses

Courses grow incrementally as new engineering projects, principles, and debugging lessons are encountered. See [CURRICULUM_STANDARDS.md](./CURRICULUM_STANDARDS.md) for the quality bar and [scripts/new_course.sh](./scripts/new_course.sh) to scaffold a new course cleanly.
