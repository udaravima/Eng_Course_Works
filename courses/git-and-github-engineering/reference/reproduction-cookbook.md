# Everyday Git & GitHub Reproduction Cookbook

Copy-pasteable, verified recipes for daily development, parallel worktrees, GitHub CLI (`gh`), and calm emergency recovery.

---

## 1. First-Time SSH & GitHub CLI Setup (Optional Live GitHub Track)

```bash
# 1. Generate a modern Ed25519 SSH key pair
ssh-keygen -t ed25519 -C "student@example.com"

# 2. Print your PUBLIC key (paste this into GitHub -> Settings -> SSH and GPG keys)
cat ~/.ssh/id_ed25519.pub

# 3. Verify SSH authentication
ssh -T git@github.com

# 4. Authenticate GitHub CLI (interactive OAuth flow — never commit tokens!)
gh auth login
```

---

## 2. Clean Feature Branch & Pull Request Workflow

```bash
# Sync main cleanly without accidental merge commits
git fetch origin
git switch main
git merge --ff-only origin/main

# Create a focused branch
git switch -c feat/my-feature

# Review your exact changes before staging
git status
git diff

# Stage and commit
git add path/to/file
git commit -m "Add clear explanation of what and why"

# Push and open a Pull Request from the terminal
git push -u origin feat/my-feature
gh pr create --fill
```

---

## 3. Parallel Work with `git worktree`

```bash
# Always fetch first so origin/main is fresh
git fetch origin

# Spawn an isolated sibling folder on a new branch
git worktree add ../repo-worktrees/my-task -b feat/my-task origin/main

# Inspect all active worktrees
git worktree list

# Clean up the worktree directory after your PR is merged
git worktree remove ../repo-worktrees/my-task
```

---

## 4. Finding a Regression with `git bisect`

```bash
git bisect start
git bisect bad HEAD            # Current commit fails the test
git bisect good v1.0           # Known working tag or commit hash

# Option A: Manual check at each midpoint
# Run your test, then run `git bisect good` or `git bisect bad`

# Option B: Fully automated binary search
git bisect run python3 -m unittest discover -s tests

# Always return to your normal branch when finished
git bisect reset
```

---

## 5. Emergency Recovery Recipes

### Rescue a Commit Lost After `git reset --hard`
```bash
git reflog                     # Find the hash from before the reset (e.g., HEAD@{2})
git branch rescue <hash>       # Safely attach a branch to the lost commit
```

### Abort a Messy Merge or Rebase
```bash
git merge --abort
git rebase --abort
```

### Fix Your Very Last Local Commit Message (Before Pushing!)
```bash
git commit --amend -m "Better commit message"
```

### Safely Undo a Commit Already Pushed to Shared `main`
```bash
git revert <bad-commit-hash>
git push origin main
```

### Inspect What Actually Changed in a Pull Request
```bash
# Three dots compare the merge-base of origin/main to your feature branch tip
git diff origin/main...HEAD
git log --oneline origin/main..HEAD
```
