# Module 01 Self-Check: Git Internals & Snapshots

Try answering each question in your own words before opening the answer block.

---

### Question 1
If two files named `notes.txt` and `backup.txt` have the exact same text inside them, how many **blob** objects does Git store in `.git/objects/`? Why?

<details>
<summary>Show Answer</summary>

**One blob object.** Git blobs store only file contents, not filenames. Because both files have identical bytes, they produce the exact same hash. The **tree** object maps both filenames (`notes.txt` and `backup.txt`) to that single blob hash.

</details>

---

### Question 2
Why does Git have a **Staging Area (Index)** between your Working Directory and your Repository instead of committing all edited files automatically?

<details>
<summary>Show Answer</summary>

The Staging Area lets you craft clean, logical commits. If you edited `login.py` (for a bug fix) and `README.md` (for a typo) at the same time, you can `git add login.py` and commit the bug fix alone, then `git add README.md` and commit the documentation update separately.

</details>

---

### Question 3
Suppose you change one single letter in a commit message from 10 commits ago. What happens to the commit hashes of the 10 commits that came *after* it?

<details>
<summary>Show Answer</summary>

**All 10 descendant commits get brand-new hashes.** Every commit includes its parent commit's hash inside its own hashed content. Changing an ancestor changes its hash, which changes its child's parent field, cascading all the way to `HEAD`.

</details>

---

### Question 4
You accidentally ran `git reset --hard HEAD~2` and your last two commits disappeared from `git log`. Are those commits permanently gone? How do you find them?

<details>
<summary>Show Answer</summary>

**No!** Committed objects stay in `.git/objects/` until garbage collection cleans up old unreachable objects (typically 30–90 days later). Run `git reflog` to see the previous `HEAD` commit hash, then restore your branch to that hash (e.g., `git reset --hard <old-hash>` or create a recovery branch with `git branch rescue <old-hash>`).

</details>
