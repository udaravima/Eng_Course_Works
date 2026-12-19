# Case Study 02: The Leaked API Key and Accidental Force-Push

## 1. The Symptom
Two incidents happen on the same afternoon in a student project repository:
1. **Incident A:** Alex accidentally commits `.env` containing `PAYMENT_API_KEY=sk_live_example_0000` and pushes it to GitHub. Realizing the mistake 30 seconds later, Alex deletes `.env`, commits `"Remove .env"`, and pushes again — thinking the secret is gone. Five minutes later, the cloud provider emails a security alert: *"Your key was detected in a public GitHub commit!"*
2. **Incident B:** Trying to "erase" the earlier commit, Sam runs `git reset --hard HEAD~3` and `git push --force origin main`. Suddenly two teammates' recent commits vanish from `main`!

---

## 2. The Misleading Hypotheses
- **Myth A:** *"I deleted the file in the next commit, so nobody can see it on GitHub."*
- **Myth B:** *"My teammate force-pushed over `main`, so our commits are permanently deleted."*

Both assumptions are **false**, for the exact same reason: **Git stores immutable snapshots in `.git/objects/`**.

---

## 3. The Evidence & Root Cause
1. **Why the key was still public:** Deleting `.env` in Commit 2 only removed it from Commit 2's **tree**. Commit 1 (and its blob containing `PAYMENT_API_KEY=...`) remained completely intact in Git history (`git show HEAD~1:.env`), and automated secret scanners inspect every single public push event on GitHub in real time.
2. **Why the "erased" commits were still recoverable:** Even after Sam's `git reset --hard` and `git push --force`, the old commit hashes still existed in:
   - Sam's local `git reflog`
   - Every teammate's local repository (`origin/main` before they fetched)
   - GitHub's push event / dangling object store.

---

## 4. The Fix (Correct Incident Response Order)

### Fixing Incident A (Leaked Secret)
1. **Rotate/revoke the leaked key FIRST.** Never wait until you finish rewriting Git history — assume bots already copied the key within 10 seconds of the push.
2. **Add `.env` to `.gitignore`** so it can never be staged accidentally again.
3. **Install a `pre-commit` hook** (like the one in [Lab 03](../labs/lab-03-ci-workflow-and-secret-guard/README.md)) to block secret patterns locally before they enter `.git/objects/`.
4. *(Optional, after rotation)* Scrub the file from history with `git filter-repo --invert-paths --path .env`.

### Fixing Incident B (Recovering After Accidental Force-Push)
1. Find the lost `main` tip commit hash using `git reflog` on Sam's machine (or `git rev-parse origin/main` on a teammate's machine that hasn't fetched yet):
   ```bash
   git reflog
   # Example output:
   # 4f2a11c HEAD@{1}: commit: Add user profile page  <-- the lost tip!
   ```
2. Create a recovery branch or reset `main` safely to that hash:
   ```bash
   git switch main
   git reset --hard 4f2a11c
   git push --force-with-lease origin main
   ```
   > **Always prefer `--force-with-lease` over `--force`:** `--force-with-lease` refuses to overwrite the remote branch if someone else pushed new commits you haven't seen yet.
3. **Prevent recurrence:** Enable **GitHub Branch Protection** on `main` to block force-pushes completely.

---

## 5. Minimal Reproducible Drill
Practice both skills safely offline right now:
- Rescue a `git reset --hard` commit via `git reflog` in [Lab 01](../labs/lab-01-git-internals-and-time-travel/README.md).
- Build and test a `pre-commit` secret blocker in [Lab 03](../labs/lab-03-ci-workflow-and-secret-guard/README.md).
