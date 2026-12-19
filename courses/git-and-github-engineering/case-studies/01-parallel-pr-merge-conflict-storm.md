# Case Study 01: Stopping the Parallel-PR Merge Conflict Storm

## 1. The Symptom
A team maintains a growing open-source curriculum repository (just like `Eng_Course_Works`!). Three contributors are working in parallel on three separate branches:
- PR #10 (`course/networking`) adds a new course and adds a row to the root `README.md` and `CATALOG.md`.
- PR #11 (`course/databases`) adds a different course and adds a row to the exact same lines of `README.md` and `CATALOG.md`.
- PR #12 (`course/security`) does the same.

The moment PR #10 merges into `main`, **both PR #11 and PR #12 immediately turn red with `Merge conflict in README.md and CATALOG.md`** — even though their actual course folders never touched a single shared file!

---

## 2. The Misleading Hypothesis
At first glance, people blame Git ("Git's merge algorithm is bad at Markdown tables") or tell teammates *"just work one PR at a time."*

Working sequentially destroys team velocity, and Git's merge algorithm is actually doing the right thing — two branches edited adjacent lines at the same end of the same file, so Git cannot safely guess which row order you want.

---

## 3. The Evidence & Root Cause
Inspecting the git diff of all three PRs reveals the real architectural flaw:
- **99% of each PR's files** live inside its own isolated directory (`courses/<slug>/...`) — zero overlap!
- **1% of each PR's diff** modifies two **shared global index files** (`README.md` and `CATALOG.md`) at the exact same line numbers.

Those two shared root files act as a **write bottleneck** (a classic shared-state contention bug, just like a global lock in concurrent programming).

---

## 4. The Structural Fix (Data vs. Generated View)
Separate **source-of-truth metadata** (owned per directory) from the **generated root view** (`README.md` / `CATALOG.md`):

1. **Per-item metadata file:** Every course branch adds its own isolated `courses/<slug>/course.json` (title, track, icon, status, tags) and **never edits root `README.md` or `CATALOG.md`**.
2. **PR validation workflow:** A GitHub Action runs `python3 scripts/build_index.py --validate-only` on every PR to catch invalid JSON or missing fields *before* merge.
3. **Auto-regeneration on merge:** When any PR merges into `main`, a second GitHub Action runs `python3 scripts/build_index.py` and commits the updated `README.md` and `CATALOG.md` automatically as `github-actions[bot]` with `[skip ci]`.

```mermaid
flowchart LR
    PR1["PR #11\ncourses/databases/course.json"] --> MAIN["main branch"]
    PR2["PR #12\ncourses/security/course.json"] --> MAIN
    MAIN --> GHA["GitHub Actions\n(build_index.py)"]
    GHA --> GEN["Auto-commits updated\nREADME.md & CATALOG.md"]
```

**Result:** 10+ parallel PRs can stay open simultaneously in isolated `git worktree` checkouts and merge in **any order** with **zero merge conflicts**.

---

## 5. Minimal Reproducible Drill
You can see this exact architecture running live in this repository!
1. Inspect `scripts/build_index.py`, `.github/workflows/validate-courses.yml`, and `.github/workflows/update-index.yml`.
2. Notice that this very course (`courses/git-and-github-engineering/`) only added `course.json` inside its own folder — it never touched root `README.md` or `CATALOG.md`!
