# 01 — Environment Setup

> **Goal:** Get a working terminal, Git, and core developer tools running on your machine so you can clone repositories, run code, and verify outputs cleanly.

## Why Start in the Terminal?

Graphical tools hide what the operating system is actually doing. In computer science and systems engineering, the command line (shell) gives you:
- **Reproducibility:** A command you type today can be saved in a script and run identically tomorrow.
- **Composability:** Small tools (`grep`, `awk`, `curl`, `diff`) snap together with pipes (`|`).
- **Observability:** Compilers, kernels, and servers report exact exit codes and diagnostic logs to the terminal.

---

## Step 1: Choose Your Shell Environment

| Your OS | Recommended Setup |
| :--- | :--- |
| **Linux** (Ubuntu, Debian, Fedora, Arch) | Built-in terminal (`bash` or `zsh`). You are ready to go. |
| **macOS** | Built-in Terminal (or iTerm2) + install Xcode Command Line Tools (`xcode-select --install`) and Homebrew. |
| **Windows 10 / 11** | Install **WSL2 (Windows Subsystem for Linux)** with Ubuntu (`wsl --install` in PowerShell as Administrator). Do all Linux/systems labs inside WSL2, not PowerShell. |

---

## Step 2: Essential 10-Command Survival Kit

Practice these in a scratch folder (`mkdir -p ~/lab-sandbox && cd ~/lab-sandbox`):

| Command | What it does | Example |
| :--- | :--- | :--- |
| `pwd` | Print your current working directory | `pwd` |
| `ls -la` | List all files (including hidden `.dotfiles`) and permissions | `ls -la` |
| `cd <dir>` | Change directory (`cd ..` goes up one level) | `cd courses` |
| `mkdir -p <path>` | Create a directory (and any missing parents) | `mkdir -p a/b/c` |
| `cat` / `less` | Print or scroll through a file | `less README.md` |
| `grep -rn` | Search for text recursively with line numbers | `grep -rn "TODO" .` |
| `cp` / `mv` / `rm` | Copy, move/rename, or remove files (careful with `rm -rf`!) | `cp a.txt b.txt` |
| `chmod +x` | Make a script executable | `chmod +x run.sh` |
| `echo $?` | Print the exit code of the previous command (`0` = success) | `echo $?` |
| `man <cmd>` | Open the built-in manual page for a command | `man grep` |

> **Trap to watch out for:** Standard output (`stdout`, file descriptor `1`) and standard error (`stderr`, file descriptor `2`) are two separate streams. Redirecting `cmd > out.txt` only captures `stdout`; use `cmd > out.txt 2>&1` to capture both.

---

## Step 3: Git Basics (Version Control)

Git tracks snapshots of your code so you can experiment safely and always return to a working state.

```bash
# Check if Git is installed
git --version

# One-time identity setup (use your name/email)
git config --global user.name "Your Name"
git config --global user.email "student@example.com"

# Everyday workflow inside a lab
git status           # What changed?
git diff             # Show exact line-by-line changes
git checkout -- file # Discard accidental edits to a file
```

---

## Step 4: Containers (Docker / Podman)

Many systems, networking, and embedded courses use Docker containers so you do not have to pollute your host OS or own special hardware.

1. Install Docker Engine (Linux) or Docker Desktop / OrbStack / Podman.
2. Verify it works:
   ```bash
   docker run --rm hello-world
   ```

> **[Grad / Honors Extension]**
> Containers are not virtual machines — they share the host Linux kernel and isolate processes using **namespaces** (PID, net, mount, user) and **cgroups** (CPU/memory limits). Read `man 7 namespaces` to see what a container actually is under the hood.

---

## Checkpoint

Run this verification snippet:
```bash
git --version && python3 --version && echo "Environment Ready"
```
If you see version numbers followed by `Environment Ready`, move on to [02 — How to Debug Like an Engineer](./02-how-to-debug-like-an-engineer.md).
