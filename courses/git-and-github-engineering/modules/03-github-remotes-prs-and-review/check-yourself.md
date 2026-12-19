# Module 03 Self-Check: GitHub, Remotes, PRs & Worktrees

Try answering each question before revealing the solution.

---

### Question 1
What is the key difference between `git fetch origin` and `git pull origin main`?

<details>
<summary>Show Answer</summary>

`git fetch origin` only downloads new commits from the remote and updates your remote-tracking refs (like `origin/main`) without touching your local branch or files. `git pull origin main` runs `git fetch` **and then immediately merges** (or rebases) those remote changes into your current local branch.

</details>

---

### Question 2
Why is `git worktree` better than `git stash` when you need to work on two branches in parallel (for example, an urgent hotfix while a large feature is half-finished)?

<details>
<summary>Show Answer</summary>

`git worktree` gives each branch its own separate working folder while sharing one `.git` object database. You never have to stash, switch branches, rebuild dependencies, or risk stash-pop conflicts — both folders stay cleanly isolated at the same time.

</details>

---

### Question 3
When contributing to an open-source repository owned by someone else (where you do not have push access), do you push a branch directly to their repo or to a fork?

<details>
<summary>Show Answer</summary>

You **fork** the repository to your own GitHub account, push your feature branch to your fork, and then open a Pull Request from your fork's branch back into the original (`upstream`) repository.

</details>

---

### Question 4
If 4 teammates are each adding a new item to a project in parallel PRs, why does editing a shared root `README.md` cause merge-conflict pain — and how can you prevent it?

<details>
<summary>Show Answer</summary>

Every PR modifies the same lines at the bottom of `README.md`, so as soon as PR #1 merges, PRs #2, #3, and #4 all hit merge conflicts. You prevent this by storing each item's metadata in its own separate file (e.g., `items/<name>/meta.json`) and having a script/GitHub Action automatically regenerate `README.md` after each merge to `main`.

</details>
