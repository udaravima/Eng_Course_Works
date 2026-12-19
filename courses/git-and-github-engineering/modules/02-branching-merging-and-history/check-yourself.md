# Module 02 Self-Check: Branching, Merging & History

Try answering each question before revealing the solution.

---

### Question 1
Why is creating a branch in Git almost instant even in a huge repository with 50,000 files?

<details>
<summary>Show Answer</summary>

Because a Git branch is not a copy of your project files. It is a single 41-byte text file in `.git/refs/heads/` storing the 40-character hash of one commit.

</details>

---

### Question 2
You already pushed commit `8f3a12c` to the shared `main` branch, and teammates have pulled it. You discover `8f3a12c` has a bug. Should you use `git reset --hard HEAD~1` or `git revert 8f3a12c`? Why?

<details>
<summary>Show Answer</summary>

Use **`git revert 8f3a12c`**. `revert` creates a *new* commit that cleanly reverses the buggy changes without rewriting existing history. Using `reset --hard` on a shared branch rewrites history and breaks every teammate's local copy.

</details>

---

### Question 3
During a merge, Git reports a conflict in `config.py`. What three things do you need to do to finish the merge cleanly?

<details>
<summary>Show Answer</summary>

1. Edit `config.py` to keep the right code and remove all conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`).
2. Test that the resolved file works.
3. Run `git add config.py` and then `git commit` to complete the merge commit.

</details>

---

### Question 4
If a repository has 1,024 commits between a known working version and a broken `HEAD`, roughly how many tests will `git bisect` need to find the exact guilty commit?

<details>
<summary>Show Answer</summary>

About **10 tests** ($\log_2(1024) = 10$), because `git bisect` performs a binary search that cuts the remaining commit range in half on every step.

</details>
