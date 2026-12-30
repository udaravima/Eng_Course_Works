# Course Catalog

This is the master index of all courses in **Engineering Course Works**. Courses are organized by engineering track and progress from foundational undergraduate topics to graduate-level systems extensions.

## Universal Prerequisite

| Module | Topic | Audience | Status |
| :--- | :--- | :--- | :--- |
| [Foundations (00)](./foundations/README.md) | Terminal, Git, Linux/Container Setup, Scientific Debugging, Reading Technical Docs | All Students (Zero Prior Knowledge) | Ready |

---

## Courses by Track

> **Legend:** `Status`: `Draft` (initial modules/labs) · `Active` (growing with ongoing project work) · `Complete` (full syllabus + labs + capstone) · `Content`: `M` = Modules, `L` = Labs, `CS` = Case Studies, `Ref` = Hardware/Reference Blueprints

<!-- CATALOG:START -->
### 🖥️ Track A — Systems, OS & Embedded Engineering
| Course | Content | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| 🔌 [Embedded Bootloaders, Firmware Reverse Engineering & OpenWrt Bring-Up](./courses/embedded-bootloaders-and-openwrt-bringup/README.md)<br><sub>`courses/embedded-bootloaders-and-openwrt-bringup`</sub> | 10M · 10L · 8CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic Python 3 & binary/hex fundamentals | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 🔧 [Embedded Linux and ARM64 SoC Bring-Up](./courses/embedded-linux-arm64-bringup/README.md)<br><sub>`courses/embedded-linux-arm64-bringup`</sub> | 9M · 4L · 5CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic C & Python 3 | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 💿 [UEFI Boot, Ventoy, and Custom Linux Diagnostic ISOs](./courses/uefi-boot-and-live-diagnostics/README.md)<br><sub>`courses/uefi-boot-and-live-diagnostics`</sub> | 3M · 2L · 2CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic Linux terminal | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |

### 📡 Track B — Networking, Telephony & Distributed Systems
| Course | Content | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| 📡 [Embedded Linux Routers, Networking & Real-Time Telephony](./courses/embedded-routers-networking-telephony/README.md)<br><sub>`courses/embedded-routers-networking-telephony`</sub> | 8M · 6L · 7CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic C & Python 3 | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 🌐 [Optical Networks, GPON and Broadband Gateways](./courses/optical-networks-and-broadband-gateways/README.md)<br><sub>`courses/optical-networks-and-broadband-gateways`</sub> | 8M · 8L · 2CS · Ref | Beginner to advanced | [Foundations (00)](./foundations/README.md) | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |

### 🛡️ Track C — Software Architecture, Web & Security Engineering
| Course | Content | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| 🌿 [Git, GitHub & Collaborative Software Engineering](./courses/git-and-github-engineering/README.md)<br><sub>`courses/git-and-github-engineering`</sub> | 4M · 3L · 2CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md) | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| ⏱️ [Reliable Subprocesses and Event Loops](./courses/reliable-subprocesses-and-event-loops/README.md)<br><sub>`courses/reliable-subprocesses-and-event-loops`</sub> | 1M · 1L · 1CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic Python 3 | ![Draft](https://img.shields.io/badge/Status-Draft-BF8700?style=flat-square) |

### ⚡ Track D — Hardware, Electronics & Cyber-Physical Systems
| Course | Content | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| 💾 [SPI Flash Memory, Non-Volatile Storage & Embedded Firmware Extraction](./courses/spi-flash-memory-and-embedded-extraction/README.md)<br><sub>`courses/spi-flash-memory-and-embedded-extraction`</sub> | 6M · 5L · 5CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md), basic C & Python 3 | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |

### 🤖 Track E — AI, Machine Learning & Agentic Systems
| Course | Content | Level | Prerequisites | Status |
| :--- | :--- | :--- | :--- | :--- |
| 🔎 [Document Question Answering](./courses/document-question-answering/README.md)<br><sub>`courses/document-question-answering`</sub> | 2M · 2L · 1CS · Ref | Undergrad Core + Hobbyist/Repro + Grad/Honors | [Foundations (00)](./foundations/README.md) | ![Draft](https://img.shields.io/badge/Status-Draft-BF8700?style=flat-square) |
<!-- CATALOG:END -->

---

## Adding a New Course

1. Create an isolated worktree and branch from `origin/master` (keeping the main checkout clean on `master`):
   ```bash
   git fetch origin
   git worktree add ../Eng_Course_Works-worktrees/<course-slug> -b course/<course-slug> origin/master
   ```
2. Inside the worktree, run `./scripts/new_course.sh <course-slug> "<Course Title>"`.
3. Fill in `courses/<course-slug>/course.json` (track, icon, tagline, status, prerequisites, tags), `README.md`, `setup/`, initial `modules/`, `reference/`, and at least one runnable lab under `labs/`.
4. Run `python3 scripts/build_index.py --validate-only` and verify all labs, links, and PII scrubbing. **Do not edit root `README.md` or `CATALOG.md` on a course branch** — GitHub Actions automatically regenerates both when your PR is merged into `master`, preventing merge conflicts between parallel courses.
5. Commit on `course/<course-slug>`, push to `origin`, and open a Pull Request into `master` for review (preserving the branch for future milestones).
