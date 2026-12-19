# Courses Directory

Each subdirectory under `courses/` is a self-contained university course distilled from real-world engineering work.

- Browse available courses and tracks in [../CATALOG.md](../CATALOG.md).
- Always create or update courses inside an isolated git worktree on a dedicated `course/<course-slug>` branch (keeping the main checkout clean on `master`):
  ```bash
  git fetch origin
  git worktree add ../Eng_Course_Works-worktrees/<course-slug> -b course/<course-slug> origin/master
  cd ../Eng_Course_Works-worktrees/<course-slug>
  ./scripts/new_course.sh <course-slug> "<Course Title>"
  ```
- After verifying labs, links, and PII scrubbing, commit on `course/<course-slug>`, push to `origin`, and open a Pull Request into `master` (preserving the branch for future milestones).
- Naming convention: lowercase, hyphen-separated slugs describing the subject (e.g., `embedded-linux-arm64-bringup`, `embedded-linux-realtime-audio`, `distributed-async-control-planes`, `pcb-power-and-signal-integrity`).
