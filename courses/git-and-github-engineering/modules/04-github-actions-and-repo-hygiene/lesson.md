# Module 04: GitHub Actions CI/CD, Automation, and Repository Hygiene

## 1. Why Automated Checks Matter (The Stakes)

Humans forget things. Even great engineers occasionally forget to run the test suite before pushing, leave a syntax error in a JSON file, or accidentally stage a `.env` file containing an API key.

**CI/CD** (**Continuous Integration / Continuous Delivery**) puts a tireless robot guard in front of your `main` branch. Every time someone opens a Pull Request or pushes a commit, the robot spins up a fresh cloud machine, runs your tests and checks from scratch, and reports a green checkmark or a red X right on the PR.

---

## 2. Anatomy of a GitHub Actions Workflow

On GitHub, automation lives as plain YAML files inside **`.github/workflows/`** (for example, `.github/workflows/ci.yml`).

Every workflow has **five simple pieces**:

```mermaid
flowchart TD
    EV["1. Event Trigger (on:)\ne.g., pull_request, push to main"] --> WF["2. Workflow (.github/workflows/ci.yml)"]
    WF --> JOB["3. Job (jobs:)\nRuns on a fresh Runner (ubuntu-latest)"]
    JOB --> S1["4. Step 1: Checkout repo\n(uses: actions/checkout@...)"]
    S1 --> S2["5. Step 2: Run tests/checks\n(run: python3 -m unittest)"]
```

Here is a minimal, safe, real-world CI workflow:

```yaml
name: Validate & Test

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

permissions:
  contents: read          # Least privilege: read-only access to repo files

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Run unit tests
        run: python3 -m unittest discover -s tests
```

### Automating Safe Repo Updates on Merge
Sometimes you want GitHub Actions to **commit generated files** back to `main` (like regenerating a dynamic `README.md` table when a new course merges). Three safety rules apply:
1. Grant `permissions: contents: write` **only** to that specific workflow (keep all other workflows `contents: read`).
2. Add `[skip ci]` to the bot's commit message (or rely on `GITHUB_TOKEN`'s anti-loop protection) so the bot's commit does not trigger an infinite loop of workflow runs.
3. Filter triggers with `paths:` (e.g., `paths: ['courses/**']`) so unrelated commits do not waste runner minutes.

---

## 3. Repository Hygiene: `.gitignore` and Secret / PII Safety

### What Never Belongs in Git
Use a **`.gitignore`** file at the root of your repository to stop Git from tracking:
- **Build outputs & caches:** `__pycache__/`, `node_modules/`, `dist/`, `*.o`, `*.pyc`
- **OS & editor junk:** `.DS_Store`, `Thumbs.db`, `.vscode/` (personal settings)
- **Secrets & local configs:** `.env`, `*.pem`, `*.key`, `credentials.json`

### The Critical Trap: Deleting a Secret in a New Commit Does NOT Erase It!
Remember Module 01: **Git commits are immutable snapshots.**

If you accidentally commit `API_KEY=sk-live-9999` in Commit 1, and then delete that line in Commit 2 (`"oops remove key"`):
- Your current files look clean.
- **Commit 1 is still sitting in `.git/objects/` and on GitHub**, where automated bots scan public commits within **seconds** and steal the key!

**If a secret ever touches a public push:**
1. **Revoke and rotate the secret immediately** (treat it as permanently compromised).
2. Remove it from history only *after* rotating (see the Grad Extension below).

---

> **[Hardware / Hobbyist Track] Blocking Leaks Before They Happen (`pre-commit` Hooks)**
>
> Git supports local **hooks** — small executable scripts stored in `.git/hooks/` that run automatically at key moments.
>
> A **`.git/hooks/pre-commit`** script runs right before `git commit` finishes. If the script exits with a non-zero status (`exit 1`), **Git aborts the commit** before the secret ever enters `.git/objects/`!
>
> ```bash
> # Inside .git/hooks/pre-commit (must be chmod +x)
> # Inspect ONLY the staged changes about to be committed:
> if git diff --cached | grep -E "API_KEY=|BEGIN PRIVATE KEY"; then
>   echo "BLOCKED: Possible secret detected in staged changes!"
>   exit 1
> fi
> ```
> You will build, test, and verify a real `pre-commit` secret/PII guard in [Lab 03](../../labs/lab-03-ci-workflow-and-secret-guard/README.md)!

---

> **[Grad / Honors Extension] GitHub Actions Supply-Chain Security & History Rewriting**
>
> - **Pin Third-Party Actions by Full Commit SHA:** A tag like `actions/checkout@v4` is mutable — if an attacker compromises a third-party action repository and moves the `v4` tag to malicious code, your workflow silently runs it. In high-security repos, pin to an immutable 40-char commit SHA with a version comment: `uses: actions/checkout@<40-char-sha> # v4.2.2`.
> - **Beware `pull_request_target`:** Unlike `pull_request` (which runs untrusted fork code with read-only permissions and no secrets), `pull_request_target` runs in the context of the base repo with write access and secrets. Checking out and executing untrusted PR code inside `pull_request_target` is a classic remote code execution (RCE) vulnerability.
> - **Keyless Cloud Deploys with OIDC:** Instead of storing long-lived cloud keys in GitHub Secrets, configure **OpenID Connect (OIDC)** (`permissions: id-token: write`) so GitHub issues a short-lived cryptographic token that AWS/GCP/Azure exchanges for temporary credentials.
> - **Rewriting Leaked History:** After revoking a leaked secret, scrub it from Git history with `git filter-repo --invert-paths --path secrets.env` (faster and safer than legacy `git filter-branch`), then coordinate a force-push and re-clone with your team.

---

## Next Steps

1. Test your understanding with [Module 04 Self-Check](./check-yourself.md).
2. Hands-on practice: complete [Lab 03 — CI Workflow & Secret Guard](../../labs/lab-03-ci-workflow-and-secret-guard/README.md).
3. Read the real-world [Case Studies](../../case-studies/README.md) and try the [Capstone Project](../../capstone/README.md)!
