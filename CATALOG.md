# Course Catalog

This is the master index of all courses in **Engineering Course Works**. Courses are organized by engineering track and progress from foundational undergraduate topics to graduate-level systems extensions.

## Universal Prerequisite

| Module | Topic | Audience | Status |
| :--- | :--- | :--- | :--- |
| [Foundations (00)](./foundations/README.md) | Terminal, Git, Linux/Container Setup, Scientific Debugging, Reading Technical Docs | All Students (Zero Prior Knowledge) | Ready |

---

## Courses by Track

> **Legend:** `Status`: `Draft` (initial modules/labs) · `Active` (growing with ongoing project work) · `Complete` (full syllabus + labs + capstone)

### Track A — Systems, OS & Embedded Engineering
| Course | Slug / Path | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| [Embedded Linux and ARM64 SoC Bring-Up](./courses/embedded-linux-arm64-bringup/README.md) | `courses/embedded-linux-arm64-bringup` | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic C & Python 3 | Active |
| [UEFI Boot, Ventoy, and Custom Linux Diagnostic ISOs](./courses/uefi-boot-and-live-diagnostics/README.md) | `courses/uefi-boot-and-live-diagnostics` | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic Linux terminal | Active |

### Track B — Networking, Telephony & Distributed Systems
| Course | Slug / Path | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| [Embedded Linux Routers, Networking & Real-Time Telephony](./courses/embedded-routers-networking-telephony/README.md) | `courses/embedded-routers-networking-telephony` | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic C & Python 3 | Active |

### Track C — Software Architecture, Web & Security Engineering
| Course | Slug / Path | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| *Courses will be added here as software & security projects are documented.* | — | — | — | — |

### Track D — Hardware, Electronics & Cyber-Physical Systems
| Course | Slug / Path | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| *Courses will be added here as hardware & PCB projects are documented.* | — | — | — | — |

### Track E — AI, Machine Learning & Agentic Systems
| Course | Slug / Path | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| *Courses will be added here as AI & ML projects are documented.* | — | — | — | — |

---

## Adding a New Course

1. Create an isolated worktree and branch from `origin/master` (keeping the main checkout clean on `master`):
   ```bash
   git fetch origin
   git worktree add ../Eng_Course_Works-worktrees/<course-slug> -b course/<course-slug> origin/master
   ```
2. Inside the worktree, run `./scripts/new_course.sh <course-slug> "<Course Title>"`.
3. Fill in `courses/<course-slug>/README.md`, `setup/`, initial `modules/`, `reference/`, and at least one runnable lab under `labs/`.
4. Register the course in the matching track table above, verify all labs, links, and PII scrubbing, then commit on `course/<course-slug>`, push to `origin`, and open a Pull Request into `master` for review (preserving the branch for future milestones).
