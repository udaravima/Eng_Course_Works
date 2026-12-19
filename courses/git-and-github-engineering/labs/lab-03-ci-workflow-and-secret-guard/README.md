# Lab 03: GitHub Actions CI Workflow & Pre-Commit Secret Guard

**Paired Module:** [Module 04 — GitHub Actions & Repo Hygiene](../../modules/04-github-actions-and-repo-hygiene/lesson.md)  
**Time:** 25–35 minutes  
**Environment:** 100% offline (`git` + `bash` + `python3`)

---

## Learning Goals

1. Build and install a real Git **`pre-commit` hook** that scans staged changes (`git diff --cached`) and blocks accidental secrets or hardcoded local paths before they enter Git history.
2. Harden a broken **GitHub Actions CI workflow** with least-privilege `permissions: contents: read`, `pull_request` triggers, and a proper checkout step.
3. Verify both defenses automatically with a reproducible test script.

---

## Step 1: Initialize the Lab 03 Playground

Run from this lab directory:

```bash
bash starter/setup_lab.sh
```

**Checkpoint:** You should see:
```text
Lab 03 playground ready at: /tmp/git-course-lab-03
```

---

## Step 2: Implement the `pre-commit` Secret Guard

Open `/tmp/git-course-lab-03/.git/hooks/pre-commit` (copied from [starter/pre-commit.template](./starter/pre-commit.template)).

Complete the hook so that it:
1. Checks only **added lines** in staged changes (`git diff --cached`).
2. Blocks the commit (`exit 1`) with a clear error message if it finds any of:
   - `API_KEY=`
   - `BEGIN PRIVATE KEY`
   - `/home/` (accidental local user path)
3. Exits `0` if the staged diff is clean.

Make sure it is executable (`chmod +x /tmp/git-course-lab-03/.git/hooks/pre-commit`).

Test it manually:
```bash
cd /tmp/git-course-lab-03
printf "API_KEY=demo_not_real_123\n" > leak.env
git add leak.env
git commit -m "Accidental leak"   # MUST BE BLOCKED!
git restore --staged leak.env && rm leak.env
```

---

## Step 3: Fix and Harden `.github/workflows/ci.yml`

Open `/tmp/git-course-lab-03/.github/workflows/ci.yml` (copied from [starter/ci-workflow.yml](./starter/ci-workflow.yml)).

Fix the three flaws:
1. Trigger on both `pull_request` and `push` to `main`.
2. Add least-privilege permissions:
   ```yaml
   permissions:
     contents: read
   ```
3. Add the checkout step (`uses: actions/checkout@v4`) before running the test step.

---

## Step 4: Verify Your Work

From the `lab-03-ci-workflow-and-secret-guard` directory, run:

```bash
bash starter/verify.sh
```

**Expected Checkpoint Output:**
```text
[PASS] pre-commit hook blocked staged API_KEY= leak
[PASS] pre-commit hook blocked staged /home/ path leak
[PASS] pre-commit hook allowed clean commit
[PASS] ci.yml defines least-privilege permissions (contents: read)
[PASS] ci.yml triggers on pull_request and checks out the repo
ALL LAB 03 CHECKS PASSED!
```

> **Common Failure:** If `pre-commit` did not run at all, check that the file is located at `/tmp/git-course-lab-03/.git/hooks/pre-commit` (exact name, no `.sh` extension!) and has execute permissions (`chmod +x`).

Stuck? Compare against [solution/pre-commit](./solution/pre-commit), [solution/ci-workflow.yml](./solution/ci-workflow.yml), and [solution/solve.sh](./solution/solve.sh).

---

## Tinker & Explore

1. **Test bypassing hooks (`--no-verify`):** Notice that `git commit --no-verify` skips local hooks. That is why **local hooks are a helpful first line of defense, while server-side GitHub Actions CI + branch protection are the real enforcement gate!**
2. **Share hooks with teammates:** Remember `.git/hooks/` is *not* tracked by Git. Try `git config core.hooksPath .githooks` to store versioned hooks inside a repo folder.
3. **Add a `.gitignore` rule:** Add `*.env` to `.gitignore` in `/tmp/git-course-lab-03` and check `git status` after creating a new `local.env` file.
