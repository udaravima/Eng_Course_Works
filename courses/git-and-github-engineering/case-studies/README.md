# Real-World "Break & Fix" Case Studies

Each case study below captures a real Git / GitHub failure mode that happens constantly in active multi-branch engineering teams — starting with the symptom, the misleading first guess, the evidence, the root cause, and the structural fix.

1. **[Case Study 01 — Stopping the Parallel-PR Merge Conflict Storm](./01-parallel-pr-merge-conflict-storm.md)**  
   How parallel feature PRs repeatedly collide on a shared root `README.md` — and how splitting per-item metadata (`meta.json` / `course.json`) plus a GitHub Actions generator eliminates root conflicts completely.
2. **[Case Study 02 — The Leaked API Key and Accidental Force-Push](./02-leaked-secret-and-force-push-recovery.md)**  
   Why deleting a secret in a follow-up commit still leaves it exposed in Git history, and how to diagnose and recover from an accidental `git reset --hard` + `git push --force`.
