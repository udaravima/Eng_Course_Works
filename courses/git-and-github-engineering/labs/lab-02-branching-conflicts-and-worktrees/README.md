# Lab 02: Branching, Merge Conflicts & Parallel Worktrees

**Paired Modules:** [Module 02 — Branching, Merging & History](../../modules/02-branching-merging-and-history/lesson.md) & [Module 03 — GitHub, Remotes, PRs & Worktrees](../../modules/03-github-remotes-prs-and-review/lesson.md)  
**Time:** 25–35 minutes  
**Environment:** 100% offline using a local bare remote (`remote.git`) that behaves just like GitHub

---

## Learning Goals

1. Trigger and calmly resolve a real 3-way merge conflict between two diverging branches.
2. Push resolved work to a simulated GitHub remote (`origin`).
3. Create an isolated **`git worktree`** to ship a parallel `hotfix/banner` branch without touching your main working directory.

---

## Step 1: Set Up the Simulated GitHub Remote & Local Clone

Run from this lab directory:

```bash
bash starter/setup_lab.sh
```

**Checkpoint:** You should see:
```text
Lab 02 playground ready:
  Simulated GitHub remote: /tmp/git-course-lab-02/remote.git
  Your local clone:        /tmp/git-course-lab-02/local
```

---

## Step 2: Merge `feat/increase-timeout` into `main` and Resolve the Conflict

Move into `/tmp/git-course-lab-02/local`:

```bash
cd /tmp/git-course-lab-02/local
git log --all --graph --oneline
```

Notice that `main` and `feat/increase-timeout` diverged from the same base commit and both edited `config.ini`.

1. Make sure you are on `main` and start the merge:
   ```bash
   git switch main
   git merge feat/increase-timeout
   ```
   Git will pause and print `CONFLICT (content): Merge conflict in config.ini`.
2. Open `config.ini`. You want **both** improvements:
   - `timeout=60` (from `feat/increase-timeout`)
   - `retries=3` (from `main`)
   Remove all conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) so `config.ini` contains exactly:
   ```ini
   timeout=60
   retries=3
   ```
3. Stage and commit the merge, then push `main` to `origin`:
   ```bash
   git add config.ini
   git commit -m "Merge feat/increase-timeout: keep timeout=60 and retries=3"
   git push origin main
   ```

---

## Step 3: Ship a Parallel Fix Using `git worktree`

Without changing branches in `/tmp/git-course-lab-02/local`, create a second working directory at `/tmp/git-course-lab-02/hotfix-wt` on a new branch `hotfix/banner`:

```bash
git worktree add ../hotfix-wt -b hotfix/banner origin/main
cd ../hotfix-wt
printf "Welcome to Lab 02\n" > banner.txt
git add banner.txt
git commit -m "Add welcome banner"
git push -u origin hotfix/banner
```

Check `git worktree list` — you now have two independent folders sharing one `.git` database!

---

## Step 4: Verify Your Work

From the `lab-02-branching-conflicts-and-worktrees` directory, run:

```bash
bash starter/verify.sh
```

**Expected Checkpoint Output:**
```text
[PASS] Merge commit on main has 2 parents
[PASS] config.ini cleanly resolved (timeout=60, retries=3, no markers)
[PASS] origin/main is up to date with local main
[PASS] Linked worktree /tmp/git-course-lab-02/hotfix-wt is registered
[PASS] Remote branch hotfix/banner contains banner.txt
ALL LAB 02 CHECKS PASSED!
```

> **Common Failure:** If `verify.sh` reports leftover conflict markers, open `/tmp/git-course-lab-02/local/config.ini`, delete the `<<<<<<<`, `=======`, and `>>>>>>>` lines, then commit and push again.

Stuck? Check [solution/solve.sh](./solution/solve.sh).

---

## Tinker & Explore

1. **Try `git worktree lock` / `remove`:** Clean up your extra worktree after merging with `git worktree remove ../hotfix-wt` and check `git worktree list`.
2. **See what `.git` looks like inside a worktree:** Run `cat /tmp/git-course-lab-02/hotfix-wt/.git` — notice it is a **file** (not a directory!) pointing back to the main repo's `.git/worktrees/hotfix-wt`.
3. **Simulate a Pull Request diff:** Run `git -C /tmp/git-course-lab-02/local diff origin/main...origin/hotfix/banner` (three dots!) to see the exact diff GitHub displays in a PR.
