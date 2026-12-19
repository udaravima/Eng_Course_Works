# Capstone Project: Team Release Pipeline Simulation

## Overview

In this capstone, you will combine **every skill from Modules 01–04 and Labs 01–03** to run a complete, realistic multi-developer engineering workflow — either 100% locally against a bare remote (`team-remote.git`) or live on a free GitHub practice repository.

---

## Scenario

You are the release engineer for a small open-source CLI tool (`weather-cli`). Two teammates need to ship features in parallel without breaking `main`, without colliding on shared index files, and without leaking secrets.

---

## Requirements & Deliverables

1. **Repository & Guardrails:**
   - Initialize a repo with a `.gitignore` blocking `*.env`, `__pycache__/`, and `*.key`.
   - Install a working `.git/hooks/pre-commit` hook that blocks `API_KEY=`, `BEGIN PRIVATE KEY`, and `/home/` paths in staged changes.
2. **Parallel Worktrees & Zero-Conflict Design:**
   - Keep the main checkout clean on `main`.
   - Create **two isolated `git worktree` folders** (`feat-metric` and `feat-alerts`) branched from `origin/main`.
   - Implement a real 3-way merge conflict on a shared config file in one PR and resolve it cleanly with tests passing.
3. **Recovery Drill:**
   - Intentionally `git reset --hard HEAD~1` on a test branch, rescue the lost commit via `git reflog`, and document the exact `reflog` output you used.
4. **Hardened GitHub Actions CI Workflow:**
   - Add `.github/workflows/ci.yml` that:
     - Triggers on `pull_request` and `push` to `main`
     - Sets explicit `permissions: contents: read`
     - Checks out the repo with `actions/checkout@v4`
     - Runs your automated test suite (`python3 -m unittest`).

---

## Grading / Self-Assessment Rubric

| Criterion | Passing Standard |
| :--- | :--- |
| Clean Git History | Atomic commits, clear messages, zero leftover merge conflict markers (`<<<<<<<`) |
| Parallel Isolation | Both features developed in separate `git worktree` folders and merged cleanly to `main` |
| Secret Hygiene | Staging a dummy `API_KEY=test` is blocked by `pre-commit`; zero real PII/secrets in `git log -p` |
| CI Security | `.github/workflows/ci.yml` uses `contents: read`, triggers on `pull_request`, and passes all unit tests |

> **[Grad / Honors Extension]**  
> Push your capstone to a real public GitHub practice repo, enable **Branch Protection** on `main` (require PR + passing `ci.yml` status check + block force-push), pin `actions/checkout` by its full 40-character commit SHA, and sign your commits with an SSH key (`git commit -S`) so GitHub displays the green **Verified** badge!
