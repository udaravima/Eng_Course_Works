# Foundations (Module 00): Start Here

Welcome! If you are new to Linux terminals, Git, containers, or systematic engineering debugging, start here before jumping into any specific course.

Every course in this repository assumes you have completed — or are already comfortable with — the three short guides below.

## Modules

1. **[01 — Environment Setup](./01-environment-setup.md)**
   Setting up a clean Linux/macOS/WSL2 command line, Git, an editor, and Docker so every hands-on lab runs reliably.
2. **[02 — How to Debug Like an Engineer](./02-how-to-debug-like-an-engineer.md)**
   Replacing guesswork with the scientific method: reading error messages, isolating variables, checking physical counters/logs, and reproducing bugs minimally.
3. **[03 — Reading Code, Manuals & Specs](./03-reading-code-and-docs.md)**
   How to navigate an unfamiliar codebase, read `man` pages, RFCs, API docs, and hardware datasheets without getting overwhelmed.

## Readiness Self-Check

Before starting your first course, verify that you can run all four commands in your terminal without errors:

```bash
uname -a
git --version
python3 --version
docker --version   # Optional unless a course's setup/README.md requires Docker
```

If any command is missing, follow [01 — Environment Setup](./01-environment-setup.md).
