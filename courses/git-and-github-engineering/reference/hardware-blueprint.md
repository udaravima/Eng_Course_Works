# Git Internals, CLI & GitHub Architecture Blueprint

This reference collects the dense technical tables behind Modules 01–04 so you never have to guess what `.git/` contains or which Git command moves which pointer.

---

## 1. Anatomy of the `.git/` Directory

| Path Inside `.git/` | Type | Purpose |
| :--- | :--- | :--- |
| `.git/HEAD` | Text file | Symbolic ref to current branch (`ref: refs/heads/main`) or raw 40-char hash (detached `HEAD`) |
| `.git/objects/xx/yyyy...` | zlib-compressed binary | Loose content-addressed objects (`blob`, `tree`, `commit`, `tag`) |
| `.git/objects/pack/*.pack` + `*.idx` | Binary packfile + index | Delta-compressed object archives built by `git gc` / `git push` |
| `.git/refs/heads/<branch>` | 41-byte text file | Local branch pointer (40-char SHA + newline) |
| `.git/refs/remotes/<remote>/<branch>` | 41-byte text file | Read-only remote-tracking pointer updated by `git fetch` |
| `.git/refs/tags/<tag>` | 41-byte text file | Immutable tag pointer (lightweight or annotated tag object) |
| `.git/index` | Binary file | The Staging Area (tracks staged blob hashes, modes, and stat metadata) |
| `.git/logs/HEAD` | Append-only text log | The `git reflog` history of every `HEAD` movement on this machine |
| `.git/hooks/` | Executable scripts | Local client hooks (`pre-commit`, `commit-msg`, `pre-push`); **not** tracked by Git |
| `.git/worktrees/<name>/` | Directory | Per-worktree `HEAD`, `index`, and `gitdir` back-pointer for linked `git worktree` folders |
| `.git/config` | INI text file | Repository-local settings (remotes, branch upstreams, user overrides) |

---

## 2. Git Object Storage Format

Every loose Git object is stored as:

```text
zlib_compress( "<type> <byte_length>\0<raw_payload_bytes>" )
```

| Object Type | `<type>` String | Payload Contents |
| :--- | :--- | :--- |
| **Blob** | `blob` | Raw file bytes (no filename, no permissions) |
| **Tree** | `tree` | Sorted entries of `<mode> <filename>\0<20-byte-raw-SHA1>` (`100644` file, `100755` executable, `040000` dir) |
| **Commit** | `commit` | ASCII headers: `tree <hash>`, `parent <hash>` (0+), `author ...`, `committer ...`, blank line, message |
| **Annotated Tag** | `tag` | `object <hash>`, `type commit`, `tag <name>`, `tagger ...`, blank line, tag message |

---

## 3. Three-Tree Command Matrix

| Goal | Command | Working Directory | Staging Area (Index) | `HEAD` / Branch Ref |
| :--- | :--- | :---: | :---: | :---: |
| Stage a file | `git add <file>` | Unchanged | Updated from Working Dir | Unchanged |
| Unstage a file (keep edits) | `git restore --staged <file>` | Unchanged | Restored from `HEAD` | Unchanged |
| Discard uncommitted edits | `git restore <file>` | Restored from Index | Unchanged | Unchanged |
| Save staged snapshot | `git commit -m "..."` | Unchanged | Matches new `HEAD` | Advances +1 commit |
| Undo commit, keep staged | `git reset --soft HEAD~1` | Unchanged | Unchanged | Moves back 1 commit |
| Undo commit, keep edits unstaged | `git reset --mixed HEAD~1` | Unchanged | Restored to `HEAD~1` | Moves back 1 commit |
| Undo commit & wipe edits | `git reset --hard HEAD~1` | Restored to `HEAD~1` | Restored to `HEAD~1` | Moves back 1 commit |
| Safely undo pushed commit | `git revert <hash>` | Updated (inverse diff) | Updated | Advances +1 new commit |

---

## 4. Merge vs. Rebase vs. Squash vs. Cherry-Pick

| Operation | History Shape | Rewrites Existing Hashes? | Safe on Shared `main`? | Best Use Case |
| :--- | :--- | :---: | :---: | :--- |
| `git merge --ff-only` | Linear | No | Yes | Updating local `main` from `origin/main` cleanly |
| `git merge` (3-way) | Preserves branch diamond | No | Yes | Combining long-lived branches or preserving PR context |
| `git merge --squash` | Single new commit | No (on `main`) | Yes | Collapsing messy WIP commits into one clean feature commit |
| `git rebase` | Linear replay | **Yes** | **No** (private branches only!) | Cleaning up your own local branch before opening a PR |
| `git cherry-pick <hash>` | Copies 1 commit onto current branch | Creates new commit | Yes | Backporting a single urgent bugfix to a release branch |

---

## 5. GitHub Actions Security & Trigger Reference

| Workflow Field | Safe Default | Why It Matters |
| :--- | :--- | :--- |
| `permissions:` | `contents: read` | Principle of least privilege; prevents compromised steps from pushing code |
| `on: pull_request:` | Preferred for PR checks | Runs in untrusted PR context with read-only token and no repo secrets |
| `on: pull_request_target:` | Avoid unless strictly audited | Runs with base repo write permissions/secrets — dangerous if checking out PR code |
| `uses: owner/action@<ref>` | `@v4` (standard) or `@<40-char-SHA>` (hardened) | Full SHA pinning prevents tag-hijacking supply-chain attacks |
| Bot auto-commits | Include `[skip ci]` + `paths:` filter | Prevents infinite CI loops and wasted runner minutes |
