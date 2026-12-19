# Git, GitHub & Collaborative Software Engineering

> **Level:** Undergraduate Core (Zero Prior Git Knowledge) + Hobbyist / CLI Power-User Track + Graduate / Honors Extensions  
> **Track:** Track C — Software Architecture, Web & Security Engineering  
> **Prerequisites:** [Foundations (00)](../../foundations/README.md) (basic terminal commands)  
> **Hardware / Account Required:** None! Every core lab runs 100% offline on a normal laptop using local Git repositories. An optional free GitHub account lets you practice live remotes, Pull Requests, and GitHub Actions.

---

## Why This Course Exists

Most beginners learn Git by memorizing five magic commands (`add`, `commit`, `push`, `pull`, `checkout`) and hoping nothing breaks. The moment a merge conflict appears, a branch diverges, or a file vanishes after `git reset --hard`, panic sets in and people delete the folder and clone it again.

This course teaches **how Git and GitHub actually work from the inside out**, in plain, simple English. Once you see that Git is really a tiny content-addressed database of snapshots — and that branches are just 41-byte text files pointing at commits — every scary command becomes predictable, logical, and reversible.

---

## What You Will Learn & Build

By the end of this course, you will be able to:

1. **Trace Git's internals:** Explain blobs, trees, commits, hashes, `HEAD`, and the three trees (Working Directory, Staging Area, Repository) — and rescue "lost" commits with `git reflog`.
2. **Branch, merge, and rebase safely:** Resolve 3-way merge conflicts calmly, choose between merge and rebase without rewriting shared history, and binary-search bugs with `git bisect`.
3. **Collaborate cleanly on GitHub:** Work with remotes (`fetch`, `pull`, `push`), open focused Pull Requests, run parallel tasks in isolated `git worktree` checkouts, and design repo layouts that avoid merge-conflict storms.
4. **Automate & protect repositories:** Write GitHub Actions CI workflows with least-privilege permissions, block leaked secrets/PII with local `pre-commit` hooks, and understand why deleting a secret in a new commit does not erase it from history.

---

## Course Roadmap

| # | Module | Core Concepts | Paired Hands-On Lab |
| :-: | :--- | :--- | :--- |
| 00 | [Setup & Environment](./setup/README.md) | Installing Git, safe local identity config, offline vs. live GitHub setup | One-command readiness check |
| 01 | [How Git Actually Works](./modules/01-git-internals-and-snapshots/lesson.md) ([Self-Check](./modules/01-git-internals-and-snapshots/check-yourself.md)) | Blobs, trees, commits, SHA hashes, Three Trees, `HEAD`, `reflog` | [Lab 01 — Git Internals & Time Travel](./labs/lab-01-git-internals-and-time-travel/README.md) |
| 02 | [Branching, Merging & History](./modules/02-branching-merging-and-history/lesson.md) ([Self-Check](./modules/02-branching-merging-and-history/check-yourself.md)) | Branches as pointers, fast-forward vs. 3-way merge, rebase, conflicts, `reset`/`revert`/`bisect` | [Lab 02 — Branching, Conflicts & Worktrees](./labs/lab-02-branching-conflicts-and-worktrees/README.md) |
| 03 | [GitHub, Remotes, PRs & Worktrees](./modules/03-github-remotes-prs-and-review/lesson.md) ([Self-Check](./modules/03-github-remotes-prs-and-review/check-yourself.md)) | `origin`, `fetch` vs. `pull`, Pull Requests, code review, `git worktree`, `gh` CLI | [Lab 02 — Branching, Conflicts & Worktrees](./labs/lab-02-branching-conflicts-and-worktrees/README.md) |
| 04 | [GitHub Actions & Repo Hygiene](./modules/04-github-actions-and-repo-hygiene/lesson.md) ([Self-Check](./modules/04-github-actions-and-repo-hygiene/check-yourself.md)) | CI/CD workflows, YAML triggers, `GITHUB_TOKEN`, `.gitignore`, `pre-commit` hooks, secret hygiene | [Lab 03 — CI Workflow & Secret Guard](./labs/lab-03-ci-workflow-and-secret-guard/README.md) |

---

## Real-World "Break & Fix" Case Studies

- [Case Study 01 — Stopping the Parallel-PR Merge Conflict Storm](./case-studies/01-parallel-pr-merge-conflict-storm.md)  
  *How two teammates (or parallel branches) editing the same root `README.md` constantly collide — and how per-item metadata files plus GitHub Actions automation eliminate the conflict completely.*
- [Case Study 02 — The Leaked API Key and Accidental Force-Push](./case-studies/02-leaked-secret-and-force-push-recovery.md)  
  *Why removing a secret in a second commit leaves it exposed forever in Git history, and how to recover safely when a teammate overwrites a branch.*

---

## Reference Blueprints & Capstone

- **[Git Internals, CLI & GitHub Architecture Blueprint](./reference/hardware-blueprint.md)** — Dense reference tables: `.git/` directory map, object header format, Three-Tree command matrix, merge/rebase/revert decision chart, and GitHub Actions YAML anatomy.
- **[Everyday Git & GitHub Reproduction Cookbook](./reference/reproduction-cookbook.md)** — Copy-pasteable recipes for SSH setup, `git worktree`, `gh` CLI Pull Requests, interactive rebase, `git bisect`, and emergency recovery.
- **[Capstone Project — Team Release Pipeline Simulation](./capstone/README.md)** — Combine branching, worktrees, conflict resolution, pre-commit secret guards, and GitHub Actions into a complete simulated team workflow.

---

## How to Use the Three Tracks

1. **Undergraduate Core (Start here):** Read each module's `lesson.md`, answer `check-yourself.md`, and complete the paired lab in `labs/`.
2. **`> [Hardware / Hobbyist Track]` (CLI Power-User & Local-First Track):** Inspect raw `.git/` files, drive GitHub from the terminal with `gh` CLI and SSH keys, and try the **Tinker & Explore** prompts at the end of every lab.
3. **`> [Grad / Honors Extension]`:** Dive into Merkle DAGs, packfile delta compression, SHA-1 collision attacks, Git wire protocol v2, and GitHub Actions supply-chain security.
