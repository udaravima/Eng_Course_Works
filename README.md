# Engineering Course Works

[Download the course authoring skill and starter kit](https://github.com/udaravima/Eng_Course_Works/releases/tag/skill-v1.0.0) · [Installation and updates](skills/README.md)

<!-- STATS:START -->
![Courses](https://img.shields.io/badge/Courses-9-0969DA?style=for-the-badge)
![Modules](https://img.shields.io/badge/Modules-51-1A7F37?style=for-the-badge)
![Hands-On Labs](https://img.shields.io/badge/Hands--On%20Labs-41-8250DF?style=for-the-badge)
![Case Studies](https://img.shields.io/badge/Case%20Studies-33-BF8700?style=for-the-badge)
![Active Tracks](https://img.shields.io/badge/Active%20Tracks-5%2F5-57606A?style=for-the-badge)
<!-- STATS:END -->

> **Learn computer science and systems engineering from first principles through real-world engineering problems, guided hands-on labs, hardware reproduction blueprints, and production-inspired debugging challenges.**

This repository is a living, open-source engineering curriculum designed for **undergraduate CS/CE students and self-taught hobbyists starting with zero prior domain knowledge**, with dedicated **Hardware / Hobbyist Reproduction** blueprints and **Graduate / Honors extensions** for deeper study.

Every course here is distilled from real engineering work — real architectures, working principles, pinouts and register maps, trade-offs, and hard-won debugging lessons — rebuilt into clean, self-contained, reproducible learning modules.

---

## Available Courses

<!-- COURSES:START -->
| Track | Course | Content | Status |
| :--- | :--- | :--- | :--- |
| 🖥️ **Track A** | 🔌 [**Embedded Bootloaders, Firmware Reverse Engineering & OpenWrt Bring-Up**](./courses/embedded-bootloaders-and-openwrt-bringup/README.md)<br><sub>Learn how a router starts, how Linux finds its parts and how to test a new system after a restart.</sub> | 10 Modules · 10 Labs · 8 Cases · Blueprint | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 🖥️ **Track A** | 🔧 [**Embedded Linux and ARM64 SoC Bring-Up**](./courses/embedded-linux-arm64-bringup/README.md)<br><sub>Boot mainline Linux on ARM64 SoCs from ROM and Device Trees to MIPI displays, I2C drivers, and V4L2 cameras.</sub> | 9 Modules · 4 Labs · 5 Cases · Blueprint | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 🖥️ **Track A** | 💿 [**UEFI Boot, Ventoy, and Custom Linux Diagnostic ISOs**](./courses/uefi-boot-and-live-diagnostics/README.md)<br><sub>Trace x86-64 UEFI firmware, El Torito boot catalogs, and build self-contained RAM-booting Linux ISOs with QEMU.</sub> | 3 Modules · 2 Labs · 2 Cases · Blueprint | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 📡 **Track B** | 📡 [**Embedded Linux Routers, Networking & Real-Time Telephony**](./courses/embedded-routers-networking-telephony/README.md)<br><sub>Build dual-SoC OpenWrt networking, firewall segmentation, single-threaded C event loops, ALSA audio, and Asterisk ARI telephony, and learn to read logs like a detective.</sub> | 8 Modules · 6 Labs · 7 Cases · Blueprint | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 📡 **Track B** | 🌐 [**Optical Networks, GPON and Broadband Gateways**](./courses/optical-networks-and-broadband-gateways/README.md)<br><sub>Follow a home internet connection from the fiber to a laptop. Find where a page stops loading.</sub> | 8 Modules · 8 Labs · 2 Cases · Blueprint | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 🛡️ **Track C** | 🌿 [**Git, GitHub & Collaborative Software Engineering**](./courses/git-and-github-engineering/README.md)<br><sub>Master Git from first principles — object hashes, branching, merge conflicts, worktrees, Pull Requests, GitHub Actions CI/CD, and secret hygiene — with 100% offline-runnable labs.</sub> | 4 Modules · 3 Labs · 2 Cases · Blueprint | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 🛡️ **Track C** | ⏱️ [**Reliable Subprocesses and Event Loops**](./courses/reliable-subprocesses-and-event-loops/README.md)<br><sub>Ask another program for an answer without ever freezing your own: time limits that hold, helpers that keep a pipe open, clean cancelling, and never showing an unknown value as zero.</sub> | 1 Module · 1 Lab · 1 Case · Blueprint | ![Draft](https://img.shields.io/badge/Status-Draft-BF8700?style=flat-square) |
| ⚡ **Track D** | 💾 [**SPI Flash Memory, Non-Volatile Storage & Embedded Firmware Extraction**](./courses/spi-flash-memory-and-embedded-extraction/README.md)<br><sub>Understand SPI NAND, SPI NOR, and EEPROM internals, multi-plane addressing, on-die ECC, fail-closed wire protocols, and host-testable firmware extraction.</sub> | 6 Modules · 5 Labs · 5 Cases · Blueprint | ![Active](https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square) |
| 🤖 **Track E** | 🔎 [**Document Question Answering**](./courses/document-question-answering/README.md)<br><sub>Follow a fact from a document to an answer: cut pages into pieces, find the right one by words and by meaning, and measure with a question list whether a change helped. Every lab runs offline.</sub> | 2 Modules · 2 Labs · 1 Case · Blueprint | ![Draft](https://img.shields.io/badge/Status-Draft-BF8700?style=flat-square) |

<details>
<summary><strong>🗂️ Detailed Card View</strong> (click to expand)</summary>

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🔌 <a href="./courses/embedded-bootloaders-and-openwrt-bringup/README.md">Embedded Bootloaders, Firmware Reverse Engineering &amp; OpenWrt Bring-Up</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square" alt="Status: Active" /> <sub>Track A · Systems, OS &amp; Embedded Engineering</sub></p>
      <p>Learn how a router starts, how Linux finds its parts and how to test a new system after a restart.</p>
      <p>📚 <strong>10</strong> Modules · <strong>10</strong> Labs · <strong>8</strong> Case Studies</p>
      <p><code>bootloaders</code> <code>computer-architecture</code> <code>caches</code> <code>cryptography</code> <code>aead</code></p>
      <p><sub><a href="./courses/embedded-bootloaders-and-openwrt-bringup/README.md">Syllabus</a> · <a href="./courses/embedded-bootloaders-and-openwrt-bringup/setup/README.md">Setup</a> · <a href="./courses/embedded-bootloaders-and-openwrt-bringup/case-studies/README.md">Case Studies</a> · <a href="./courses/embedded-bootloaders-and-openwrt-bringup/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/embedded-bootloaders-and-openwrt-bringup/capstone/README.md">Capstone</a></sub></p>
    </td>
    <td width="50%" valign="top">
      <h3>🔧 <a href="./courses/embedded-linux-arm64-bringup/README.md">Embedded Linux and ARM64 SoC Bring-Up</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square" alt="Status: Active" /> <sub>Track A · Systems, OS &amp; Embedded Engineering</sub></p>
      <p>Boot mainline Linux on ARM64 SoCs from ROM and Device Trees to MIPI displays, I2C drivers, and V4L2 cameras.</p>
      <p>📚 <strong>9</strong> Modules · <strong>4</strong> Labs · <strong>5</strong> Case Studies</p>
      <p><code>arm64</code> <code>linux-kernel</code> <code>device-tree</code> <code>i2c</code> <code>mipi</code></p>
      <p><sub><a href="./courses/embedded-linux-arm64-bringup/README.md">Syllabus</a> · <a href="./courses/embedded-linux-arm64-bringup/setup/README.md">Setup</a> · <a href="./courses/embedded-linux-arm64-bringup/case-studies/README.md">Case Studies</a> · <a href="./courses/embedded-linux-arm64-bringup/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/embedded-linux-arm64-bringup/capstone/README.md">Capstone</a></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>💿 <a href="./courses/uefi-boot-and-live-diagnostics/README.md">UEFI Boot, Ventoy, and Custom Linux Diagnostic ISOs</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square" alt="Status: Active" /> <sub>Track A · Systems, OS &amp; Embedded Engineering</sub></p>
      <p>Trace x86-64 UEFI firmware, El Torito boot catalogs, and build self-contained RAM-booting Linux ISOs with QEMU.</p>
      <p>📚 <strong>3</strong> Modules · <strong>2</strong> Labs · <strong>2</strong> Case Studies</p>
      <p><code>uefi</code> <code>ventoy</code> <code>iso9660</code> <code>grub2</code> <code>qemu</code></p>
      <p><sub><a href="./courses/uefi-boot-and-live-diagnostics/README.md">Syllabus</a> · <a href="./courses/uefi-boot-and-live-diagnostics/setup/README.md">Setup</a> · <a href="./courses/uefi-boot-and-live-diagnostics/case-studies/README.md">Case Studies</a> · <a href="./courses/uefi-boot-and-live-diagnostics/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/uefi-boot-and-live-diagnostics/capstone/README.md">Capstone</a></sub></p>
    </td>
    <td width="50%" valign="top">
      <h3>📡 <a href="./courses/embedded-routers-networking-telephony/README.md">Embedded Linux Routers, Networking &amp; Real-Time Telephony</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square" alt="Status: Active" /> <sub>Track B · Networking, Telephony &amp; Distributed Systems</sub></p>
      <p>Build dual-SoC OpenWrt networking, firewall segmentation, single-threaded C event loops, ALSA audio, and Asterisk ARI telephony, and learn to read logs like a detective.</p>
      <p>📚 <strong>8</strong> Modules · <strong>6</strong> Labs · <strong>7</strong> Case Studies</p>
      <p><code>openwrt</code> <code>networking</code> <code>c-event-loop</code> <code>alsa</code> <code>telephony</code></p>
      <p><sub><a href="./courses/embedded-routers-networking-telephony/README.md">Syllabus</a> · <a href="./courses/embedded-routers-networking-telephony/setup/README.md">Setup</a> · <a href="./courses/embedded-routers-networking-telephony/case-studies/README.md">Case Studies</a> · <a href="./courses/embedded-routers-networking-telephony/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/embedded-routers-networking-telephony/capstone/README.md">Capstone</a></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🌐 <a href="./courses/optical-networks-and-broadband-gateways/README.md">Optical Networks, GPON and Broadband Gateways</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square" alt="Status: Active" /> <sub>Track B · Networking, Telephony &amp; Distributed Systems</sub></p>
      <p>Follow a home internet connection from the fiber to a laptop. Find where a page stops loading.</p>
      <p>📚 <strong>8</strong> Modules · <strong>8</strong> Labs · <strong>2</strong> Case Studies</p>
      <p><code>fiber</code> <code>gpon</code> <code>omci</code> <code>wifi</code> <code>tr-069</code></p>
      <p><sub><a href="./courses/optical-networks-and-broadband-gateways/README.md">Syllabus</a> · <a href="./courses/optical-networks-and-broadband-gateways/setup/README.md">Setup</a> · <a href="./courses/optical-networks-and-broadband-gateways/case-studies/README.md">Case Studies</a> · <a href="./courses/optical-networks-and-broadband-gateways/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/optical-networks-and-broadband-gateways/capstone/README.md">Capstone</a></sub></p>
    </td>
    <td width="50%" valign="top">
      <h3>🌿 <a href="./courses/git-and-github-engineering/README.md">Git, GitHub &amp; Collaborative Software Engineering</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square" alt="Status: Active" /> <sub>Track C · Software Architecture, Web &amp; Security Engineering</sub></p>
      <p>Master Git from first principles — object hashes, branching, merge conflicts, worktrees, Pull Requests, GitHub Actions CI/CD, and secret hygiene — with 100% offline-runnable labs.</p>
      <p>📚 <strong>4</strong> Modules · <strong>3</strong> Labs · <strong>2</strong> Case Studies</p>
      <p><code>git</code> <code>github</code> <code>version-control</code> <code>ci-cd</code> <code>worktrees</code></p>
      <p><sub><a href="./courses/git-and-github-engineering/README.md">Syllabus</a> · <a href="./courses/git-and-github-engineering/setup/README.md">Setup</a> · <a href="./courses/git-and-github-engineering/case-studies/README.md">Case Studies</a> · <a href="./courses/git-and-github-engineering/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/git-and-github-engineering/capstone/README.md">Capstone</a></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>⏱️ <a href="./courses/reliable-subprocesses-and-event-loops/README.md">Reliable Subprocesses and Event Loops</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Draft-BF8700?style=flat-square" alt="Status: Draft" /> <sub>Track C · Software Architecture, Web &amp; Security Engineering</sub></p>
      <p>Ask another program for an answer without ever freezing your own: time limits that hold, helpers that keep a pipe open, clean cancelling, and never showing an unknown value as zero.</p>
      <p>📚 <strong>1</strong> Module · <strong>1</strong> Lab · <strong>1</strong> Case Study</p>
      <p><code>subprocess</code> <code>event-loop</code> <code>asyncio</code> <code>timeouts</code> <code>pipes</code></p>
      <p><sub><a href="./courses/reliable-subprocesses-and-event-loops/README.md">Syllabus</a> · <a href="./courses/reliable-subprocesses-and-event-loops/setup/README.md">Setup</a> · <a href="./courses/reliable-subprocesses-and-event-loops/case-studies/README.md">Case Studies</a> · <a href="./courses/reliable-subprocesses-and-event-loops/reference/hardware-blueprint.md">Hardware Blueprint</a></sub></p>
    </td>
    <td width="50%" valign="top">
      <h3>💾 <a href="./courses/spi-flash-memory-and-embedded-extraction/README.md">SPI Flash Memory, Non-Volatile Storage &amp; Embedded Firmware Extraction</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Active-1A7F37?style=flat-square" alt="Status: Active" /> <sub>Track D · Hardware, Electronics &amp; Cyber-Physical Systems</sub></p>
      <p>Understand SPI NAND, SPI NOR, and EEPROM internals, multi-plane addressing, on-die ECC, fail-closed wire protocols, and host-testable firmware extraction.</p>
      <p>📚 <strong>6</strong> Modules · <strong>5</strong> Labs · <strong>5</strong> Case Studies</p>
      <p><code>spi-nand</code> <code>spi-nor</code> <code>eeprom</code> <code>esp32</code> <code>embedded-c</code></p>
      <p><sub><a href="./courses/spi-flash-memory-and-embedded-extraction/README.md">Syllabus</a> · <a href="./courses/spi-flash-memory-and-embedded-extraction/setup/README.md">Setup</a> · <a href="./courses/spi-flash-memory-and-embedded-extraction/case-studies/README.md">Case Studies</a> · <a href="./courses/spi-flash-memory-and-embedded-extraction/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/spi-flash-memory-and-embedded-extraction/capstone/README.md">Capstone</a></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔎 <a href="./courses/document-question-answering/README.md">Document Question Answering</a></h3>
      <p><img src="https://img.shields.io/badge/Status-Draft-BF8700?style=flat-square" alt="Status: Draft" /> <sub>Track E · AI, Machine Learning &amp; Agentic Systems</sub></p>
      <p>Follow a fact from a document to an answer: cut pages into pieces, find the right one by words and by meaning, and measure with a question list whether a change helped. Every lab runs offline.</p>
      <p>📚 <strong>2</strong> Modules · <strong>2</strong> Labs · <strong>1</strong> Case Study</p>
      <p><code>retrieval</code> <code>search</code> <code>question-answering</code> <code>evaluation</code> <code>python</code></p>
      <p><sub><a href="./courses/document-question-answering/README.md">Syllabus</a> · <a href="./courses/document-question-answering/setup/README.md">Setup</a> · <a href="./courses/document-question-answering/case-studies/README.md">Case Studies</a> · <a href="./courses/document-question-answering/reference/hardware-blueprint.md">Hardware Blueprint</a> · <a href="./courses/document-question-answering/capstone/README.md">Capstone</a></sub></p>
    </td>
    <td width="50%" valign="top"><sub><em>More courses coming soon — see <a href="./CATALOG.md">CATALOG.md</a> for all 5 tracks.</em></sub></td>
  </tr>
</table>

</details>
<!-- COURSES:END -->

> Full track breakdown, prerequisites, and roadmap: [**CATALOG.md**](./CATALOG.md).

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
└── scripts/                   # Helper scripts (new_course.sh, build_index.py)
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
