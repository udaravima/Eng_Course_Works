# Module 02: Branching, Merging, Rebasing, and Conflict Resolution

## 1. Why Branches Matter (The Stakes)

Imagine your `main` branch holds the working version of your app that users (or your grading script) rely on. Now you want to build a big new feature that will take three days and temporarily break things while you experiment.

If you edit `main` directly, your project stays broken for three days and nobody else can ship a quick bug fix. **Branches** let you split off an independent timeline, build and test safely, and bring the finished work back into `main` only when it is ready.

---

## 2. The Big Secret: A Branch Is Just a 41-Byte File

In many older version control tools, creating a branch meant copying the entire project folder — slow and heavy.

In Git, **a branch is literally a tiny text file** inside `.git/refs/heads/<branch-name>` containing a single 40-character commit hash (plus a newline = 41 bytes).

That is why:
- Creating a branch (`git switch -c feature-login`) takes **milliseconds**.
- Switching branches (`git switch main`) simply moves `HEAD` to point to a different branch file and updates your Working Directory to match that commit's snapshot.

```mermaid
gitGraph
    commit id: "C1: init"
    commit id: "C2: core"
    branch feature-login
    checkout feature-login
    commit id: "C3: add form"
    commit id: "C4: validate"
    checkout main
    commit id: "C5: hotfix typo"
```

---

## 3. Combining Branches: Fast-Forward vs. 3-Way Merge vs. Rebase

Once your feature branch is ready, you have three main ways to combine histories.

### A. Fast-Forward Merge (No Divergence)
If **nobody added new commits to `main`** while you worked on `feature`, Git does not even need to create a merge commit. It simply slides the `main` pointer forward to match `feature`.

```text
Before:  C1 <-- C2 (main) <-- C3 <-- C4 (feature)
After:   C1 <-- C2 <-- C3 <-- C4 (main, feature)
```

### B. 3-Way Merge Commit (Diverged Branches)
If `main` moved forward (`C5`) while `feature` also moved forward (`C3`, `C4`), Git looks at **three snapshots**:
1. The **common ancestor** (`C2`, the split point — also called the *merge base*)
2. Your current branch tip (`C5`, called `ours`)
3. The incoming branch tip (`C4`, called `theirs`)

Git combines all non-overlapping changes automatically and creates a new **merge commit (`C6`)** that has **two parents** (`C5` and `C4`).

### C. Rebase (`git rebase main`)
Instead of creating a merge commit, **rebase** replays your feature commits one by one *on top of* the latest `main`, creating brand-new commits (`C3'`, `C4'`) with new hashes and a clean straight-line history.

> **The Golden Rule of Rebasing:**
> **Never rebase commits that you have already pushed to a shared branch that teammates are using.** Rebase creates new commit hashes, which rewrites history and forces everyone else's repository out of sync. Rebase your *own* local feature branch freely; use `git merge` or `git revert` on shared branches like `main`.

---

## 4. Merge Conflicts Are Normal (Not an Error!)

A **merge conflict** happens in only one situation: **both branches edited the exact same lines of the same file** (or one deleted a file that the other modified), so Git refuses to guess which version you want.

When a conflict happens, Git pauses the merge and marks the exact lines in the file:

```text
<<<<<<< HEAD
timeout_seconds = 30
=======
timeout_seconds = 60
>>>>>>> feature-retry
```

- Between `<<<<<<< HEAD` and `=======` is **your current branch's version**.
- Between `=======` and `>>>>>>> feature-retry` is **the incoming branch's version**.

### How to Resolve Any Conflict in 3 Calm Steps
1. Open the file, decide what the final code should be, and **delete all three conflict marker lines** (`<<<<<<<`, `=======`, `>>>>>>>`).
2. Run your tests to make sure the combined code actually works.
3. Stage the fixed file (`git add <file>`) and finish the merge (`git commit`).

If you ever want to cancel a messy merge and go back to before you started, run `git merge --abort`.

---

## 5. Undoing Mistakes Safely: `restore` vs. `revert` vs. `reset`

Students often confuse these three commands because they all "undo" something, but they act on very different places:

| Command | What It Changes | Safe on Shared Pushed Branches? | When to Use It |
| :--- | :--- | :---: | :--- |
| `git restore <file>` | Working Directory (or Staging Area with `--staged`) | Yes (local only) | Discard uncommitted edits in a file |
| `git revert <commit>` | Creates a **new** commit that does the opposite of `<commit>` | **Yes!** | Undo a bug that is already pushed to `main` |
| `git reset --soft HEAD~1` | Moves branch pointer back 1 commit; keeps changes staged | No (local only) | Redo your last commit message or split a commit |
| `git reset --mixed HEAD~1` | Moves branch pointer back 1 commit; keeps changes unstaged in files | No (local only) | Uncommit and keep editing before re-staging |
| `git reset --hard HEAD~1` | Moves branch pointer back 1 commit **and wipes uncommitted edits** | No (local only) | Throw away a local experiment completely (recoverable via `reflog` if committed!) |

---

> **[Hardware / Hobbyist Track] Finding Which Commit Broke Things with `git bisect`**
>
> Suppose your project worked 200 commits ago, and today a test fails. Checking commits one by one would take hours. **`git bisect`** uses **binary search** ($O(\log_2 N)$ steps — at most 8 checks for 200 commits!) to pinpoint the exact commit that introduced the bug:
> ```bash
> git bisect start
> git bisect bad                 # Current commit is broken
> git bisect good v1.0           # Known working commit or tag
> # Git checks out the midpoint commit. Run your test!
> # Then tell Git: `git bisect good` or `git bisect bad`
> # Or automate it completely with a test command:
> git bisect run pytest tests/test_core.py
> git bisect reset               # Return to your original branch when done
> ```

---

> **[Grad / Honors Extension] Merge Algorithms (`ort`), Criss-Cross Merges & `git gc`**
>
> - **The `ort` Merge Strategy:** Modern Git (2.34+) defaults to the `ort` ("Ostensibly Recursive's Twin") merge engine, replacing the older `recursive` engine. It handles directory renames, file-vs-directory conflicts, and large monorepos dramatically faster with far fewer false conflicts.
> - **Criss-Cross Merges:** When two branches merge from each other back and forth, there is no single unique Lowest Common Ancestor (LCA) in the DAG. Git's recursive/`ort` strategy solves this by creating a virtual merge commit of the multiple merge bases first, then running the 3-way merge against that virtual base.
> - **Reachability & Garbage Collection:** Objects not reachable from any branch, tag, or `reflog` entry are called *dangling objects*. You can inspect repository integrity with `git fsck` and trigger cleanup/repacking with `git gc`.

---

## Next Steps

1. Check your mastery with [Module 02 Self-Check](./check-yourself.md).
2. Read [Module 03 — GitHub, Remotes, PRs & Worktrees](../03-github-remotes-prs-and-review/lesson.md), then practice both modules together in [Lab 02 — Branching, Conflicts & Worktrees](../../labs/lab-02-branching-conflicts-and-worktrees/README.md).
