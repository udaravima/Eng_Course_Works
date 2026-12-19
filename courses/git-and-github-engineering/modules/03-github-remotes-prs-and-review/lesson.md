# Module 03: GitHub, Remotes, Pull Requests, and Parallel Worktrees

## 1. Local vs. Remote Repositories

So far, everything we did lived on one laptop. **GitHub** (along with alternatives like GitLab or self-hosted Git servers) hosts a **remote repository** — a shared copy of your Git database that teammates can sync with over HTTPS or SSH.

When you clone a repository from GitHub, Git automatically saves that URL under the short nickname **`origin`**.

### `fetch` vs. `pull` vs. `push`

Beginners often treat `git pull` as magic, then get surprised when it triggers an unexpected merge. Understanding the split between `fetch` and `merge` removes all surprises:

```mermaid
flowchart LR
    REMOTE["Remote Repo (origin)\n(e.g., GitHub)"]
    TRACK["Remote-Tracking Ref\n(origin/main in your .git)"]
    LOCAL["Your Local Branch\n(main + Working Directory)"]

    REMOTE -->|"git fetch origin\n(Safe! Never touches your files)"| TRACK
    TRACK -->|"git merge origin/main"| LOCAL
    LOCAL -->|"git push origin main"| REMOTE
```

- **`git fetch origin`:** Downloads new commits from GitHub and updates your read-only bookmark `origin/main`. **It never changes your local branch or your files.** It is always 100% safe to run.
- **`git pull`:** Simply runs `git fetch` **followed immediately by** `git merge` (or `git rebase` if configured).
- **`git push -u origin <branch>`:** Uploads your local commits to GitHub and sets up tracking (`-u`) so future `git push` / `git pull` commands know which remote branch matches yours.

---

## 2. The GitHub Pull Request (PR) Workflow

In real engineering teams, **nobody pushes experimental code directly to `main`**. Instead, teams follow the **Feature Branch + Pull Request** workflow:

1. **Sync `main`:** `git fetch origin && git switch main && git merge --ff-only origin/main`
2. **Create a focused branch:** `git switch -c feat/add-search-filter`
3. **Commit small, clear changes** with descriptive messages explaining *why*, not just *what*.
4. **Push the branch:** `git push -u origin feat/add-search-filter`
5. **Open a Pull Request (PR) on GitHub:** A PR is a request saying *"Please review the commits on my branch and merge them into `main`."*
6. **Automated CI checks + Human Code Review:** Teammates leave inline comments; you push follow-up fix commits to the same branch (the PR updates automatically!).
7. **Merge into `main`:** Once approved and green, the PR is merged.

### Fork vs. Branch: When to Use Which?
- **Branch in the same repo:** Use this when you have write permission (your own repo or your team's repo).
- **Fork (your own copy of someone else's repo):** Use this when contributing to a public open-source project where you do not have write permission. You push to your fork (`origin`), then open a PR targeting the original project (`upstream`).

### Three Ways GitHub Merges a PR
| GitHub Merge Option | What It Creates on `main` | Best Used When |
| :--- | :--- | :--- |
| **Create a merge commit** | Keeps all branch commits + adds a 2-parent merge commit | You want full branch history or plan to keep a long-lived feature branch synced |
| **Squash and merge** | Combines all PR commits into **one** clean commit on `main` | A short-lived PR had messy WIP commits ("fix typo", "oops") |
| **Rebase and merge** | Replays each PR commit linearly onto `main` without a merge commit | Every commit in the PR is already clean and atomic |

---

## 3. Parallel Work Without Pain: `git worktree`

Suppose you are halfway through a big refactor on `feat/dashboard` (with 5 modified, uncommitted files), and suddenly a teammate says: *"Urgent! Production is broken — please fix a one-line bug on `main` right now!"*

Without worktrees, you have to `git stash` your work, switch branches, rebuild dependencies, fix the bug, switch back, and `git stash pop` — praying nothing collides.

**`git worktree`** solves this cleanly. It lets you check out **two or more branches at the same time in separate folders**, all sharing **one single `.git` database**!

```text
my-project/                        <-- main branch (clean, untouched)
../my-project-worktrees/
  ├── feat-dashboard/              <-- branch: feat/dashboard (your in-progress work)
  └── hotfix-timeout/              <-- branch: hotfix/timeout (isolated urgent fix)
```

```bash
# Create an isolated folder for a new branch without disturbing your current folder
git worktree add ../my-project-worktrees/hotfix-timeout -b hotfix/timeout origin/main

# List all active worktrees
git worktree list

# Remove the extra folder when the PR is merged
git worktree remove ../my-project-worktrees/hotfix-timeout
```

**One rule to remember:** Git prevents two worktrees from checking out the *same* branch at the exact same time, so two folders can never accidentally corrupt the same branch pointer.

---

## 4. Designing Repos So Parallel PRs Never Collide

Even with separate branches and worktrees, parallel PRs will constantly hit merge conflicts if every PR has to edit the **same shared file** (for example, adding a new row to a single root `README.md` or `registry.json`).

**The engineering fix:** Give each feature/course/plugin its **own isolated metadata file** (e.g., `items/<name>/meta.json`), and let an automated script (run by GitHub Actions on merge to `main`) regenerate the shared root `README.md` or index! You will see a real-world breakdown of this exact pattern in [Case Study 01](../../case-studies/01-parallel-pr-merge-conflict-storm.md).

---

> **[Hardware / Hobbyist Track] Driving GitHub from the Terminal (`gh` CLI & SSH Keys)**
>
> Clicking through web forms slows you down once you open PRs daily. Power users pair **SSH keys** with the official **GitHub CLI (`gh`)**:
> ```bash
> # Generate a modern Ed25519 SSH key (upload ONLY the .pub file to GitHub Settings -> SSH keys)
> ssh-keygen -t ed25519 -C "student@example.com"
>
> # Test SSH authentication with GitHub
> ssh -T git@github.com
>
> # Create a Pull Request directly from your terminal
> gh pr create --title "Add search filter" --body "Fixes #12. Adds unit tests."
>
> # Check out a teammate's PR locally to test it
> gh pr checkout 42
> ```

---

> **[Grad / Honors Extension] Git Wire Protocol v2, Partial Clones & Cryptographic Commit Signing**
>
> - **Wire Protocol v2 & Partial Clones:** Older Git protocols sent every single ref on `fetch` (painful on repos with 100,000+ tags/branches). Protocol v2 filters refs server-side. Combined with **blobless clones** (`git clone --filter=blob:none <url>`), you can clone multi-gigabyte monorepos in seconds and download file blobs lazily on demand.
> - **Signed Commits (SSH / GPG):** By default, anyone can set `git config user.name "Linus Torvalds"` and forge a commit author! Cryptographic commit signing (`git config gpg.format ssh` + `git commit -S`) attaches a verifiable digital signature so GitHub displays a green **Verified** badge proving the commit came from your private key.
> - **Branch Protection Rulesets:** Production repositories lock `main` with server-side rulesets: require Pull Requests, require at least 1 approving review, require green CI status checks, and block `--force` pushes and branch deletion.

---

## Next Steps

1. Test your understanding with [Module 03 Self-Check](./check-yourself.md).
2. Hands-on practice: complete [Lab 02 — Branching, Conflicts & Worktrees](../../labs/lab-02-branching-conflicts-and-worktrees/README.md).
3. Continue to [Module 04 — GitHub Actions & Repo Hygiene](../04-github-actions-and-repo-hygiene/lesson.md).
