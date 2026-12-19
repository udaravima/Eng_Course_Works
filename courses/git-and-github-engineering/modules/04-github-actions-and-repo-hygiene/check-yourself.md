# Module 04 Self-Check: GitHub Actions & Repo Hygiene

Try answering each question before revealing the solution.

---

### Question 1
Why should a read-only test workflow explicitly set `permissions: contents: read`?

<details>
<summary>Show Answer</summary>

It follows the **principle of least privilege**. If a test dependency or third-party action is ever compromised, `contents: read` ensures the workflow's `GITHUB_TOKEN` cannot push malicious commits, create releases, or modify repository settings.

</details>

---

### Question 2
You accidentally committed a real database password to a public GitHub repo, then immediately made a second commit deleting the password and pushed again. Is the password safe now? What must you do first?

<details>
<summary>Show Answer</summary>

**No, the password is NOT safe!** Commit 1 is still preserved in Git history (`.git/objects/` and on GitHub's commit log). Your **first** action must always be to **revoke and rotate (change) the password immediately**, assuming it has already been scraped.

</details>

---

### Question 3
How does a Git `pre-commit` hook prevent a bad commit from entering repository history?

<details>
<summary>Show Answer</summary>

Git executes `.git/hooks/pre-commit` right before creating the commit object. The hook inspects staged changes (`git diff --cached`), and if it detects a forbidden pattern (like an API key or private path) and exits with a non-zero exit code (`exit 1`), Git aborts the commit cleanly.

</details>

---

### Question 4
Why do security-sensitive teams pin third-party GitHub Actions to a 40-character commit SHA instead of a tag like `@v3`?

<details>
<summary>Show Answer</summary>

Git tags like `@v3` are **mutable** — the upstream author (or an attacker who compromises their account) can point `@v3` to different code later. A full 40-character commit SHA is cryptographically tied to the exact snapshot of code, so it cannot be silently swapped.

</details>
