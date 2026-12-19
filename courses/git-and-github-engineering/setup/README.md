# Setup & Environment Guide

All core labs in this course run **100% locally on your laptop** — no paid accounts, no cloud servers, and no internet connection required. We simulate GitHub locally using a real bare Git repository (`git init --bare`) so you can safely push, pull, break things, and reset as many times as you want.

---

## 1. Required Tools (Undergraduate Core)

| Tool | Minimum Version | Why We Need It | Check Command |
| :--- | :--- | :--- | :--- |
| `git` | `2.30+` | Version control engine, `git switch`, `git restore`, `git worktree` | `git --version` |
| `bash` | `4.0+` (Linux/macOS/WSL2/Git Bash) | Running lab setup and verification scripts | `bash --version` |
| `python3` | `3.8+` | Verifying Git SHA-1 object hashes and validating YAML/JSON in labs | `python3 --version` |

### Installing on Your OS

- **Ubuntu / Debian / WSL2:**
  ```bash
  sudo apt update && sudo apt install -y git python3
  ```
- **macOS:**
  ```bash
  xcode-select --install
  # Or with Homebrew: brew install git python
  ```
- **Windows:** Install **WSL2 (Ubuntu)** (recommended) or [Git for Windows](https://git-scm.com/download/win) (which includes Git Bash).

---

## 2. One-Time Git Identity Configuration

Every Git commit records a name and email address so teammates know who wrote a change. Set a default name and email once on your machine:

```bash
git config --global user.name "Alex Student"
git config --global user.email "student@example.com"
git config --global init.defaultBranch main
```

> **Privacy Tip:** If you later push to a public GitHub repository and want to keep your personal email private, GitHub provides a free no-reply email address (`<id>+<username>@users.noreply.github.com`) in **Settings → Emails**.

---

## 3. One-Line Verification Check

Run this command in your terminal to confirm your environment is ready:

```bash
git --version && python3 --version && git config --global init.defaultBranch
```

**Expected output (versions may be newer):**
```text
git version 2.43.0
Python 3.12.3
main
```

If `git config --global init.defaultBranch` prints nothing, run `git config --global init.defaultBranch main`.

---

## 4. Optional Real-GitHub & CLI Power-User Track

> **[Hardware / Hobbyist Track]**  
> You do **not** need a live GitHub account to pass any lab in this course. However, if you want to practice real cloud Pull Requests and live GitHub Actions workflows after finishing the local labs:

| Optional Tool / Account | Purpose | Safety Guardrail |
| :--- | :--- | :--- |
| Free [GitHub](https://github.com) account | Hosting remote repos, opening Pull Requests, running GitHub Actions | Create a dedicated practice repo (e.g., `git-sandbox`) — never test destructive commands like `reset --hard` or `push --force` on a real team repo. |
| GitHub CLI (`gh`) | Create PRs, inspect CI logs, and manage issues from your terminal | Authenticate with `gh auth login` (uses OAuth tokens stored securely, never paste tokens into scripts or commits). |
| SSH key (`ed25519`) | Passwordless, cryptographically verified `git push` / `git pull` | Never commit your private key (`~/.ssh/id_ed25519`)! Only upload the **public** key (`~/.ssh/id_ed25519.pub`) to GitHub. |

See [Reproduction Cookbook](../reference/reproduction-cookbook.md) for copy-pasteable `ssh-keygen` and `gh auth login` steps.
