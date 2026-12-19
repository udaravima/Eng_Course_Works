# Lab 01: Git Internals, Object Hashes & Time Travel (`reflog`)

**Paired Module:** [Module 01 — How Git Actually Works](../../modules/01-git-internals-and-snapshots/lesson.md)  
**Time:** 20–30 minutes  
**Environment:** 100% offline on any laptop (`git` + `python3`)

---

## Learning Goals

In this lab, you will prove to yourself that Git is not magic:
1. Compute a real Git **blob** SHA-1 hash from scratch in Python and match `git hash-object` byte for byte.
2. Inspect raw `commit`, `tree`, and `blob` objects inside `.git/objects/` with `git cat-file`.
3. Intentionally "destroy" a commit with `git reset --hard` — and rescue it cleanly using `git reflog`.

---

## Step 1: Create Your Lab Playground

Run the setup script from this lab folder. It creates a fresh practice repository at `/tmp/git-course-lab-01` so it never interferes with any real project:

```bash
bash starter/setup_lab.sh
```

**Checkpoint:** You should see:
```text
Lab 01 playground ready at: /tmp/git-course-lab-01
```

---

## Step 2: Implement Git's Blob Hash Formula in Python

Open [starter/hash_blob.py](./starter/hash_blob.py) and finish the `git_blob_hash(data: bytes) -> str` function.

Remember Git's exact blob formula from Module 01:
1. Build the ASCII header: `f"blob {len(data)}\0".encode("utf-8")`
2. Concatenate `header + data`
3. Compute the SHA-1 hex digest using Python's `hashlib.sha1(...).hexdigest()`.

Test your function against Git itself:

```bash
python3 starter/hash_blob.py /tmp/git-course-lab-01/notes.txt
git -C /tmp/git-course-lab-01 hash-object notes.txt
```

**Checkpoint:** Both commands must print the **exact same 40-character hex string**.

---

## Step 3: Inspect the Commit → Tree → Blob Chain

Move into `/tmp/git-course-lab-01` and inspect the objects Git created:

```bash
cd /tmp/git-course-lab-01
git log --oneline
git cat-file -p HEAD
```

Look at the `tree <hash>` line in the output, then inspect that tree:
```bash
git cat-file -p HEAD^{tree}
```

Notice that `notes.txt` and `notes_copy.txt` have **different filenames** but the **exact same blob hash**!

---

## Step 4: "Lose" a Commit and Rescue It with `git reflog`

Now simulate a classic real-world panic moment:
1. Check `git log --oneline`. Notice the top commit `"Add secret treasure note"`.
2. Accidentally wipe it out:
   ```bash
   git reset --hard HEAD~1
   git log --oneline
   ```
   Gone! `treasure.txt` disappeared from your folder too.
3. Now rescue it:
   ```bash
   git reflog
   ```
   Find the hash of `"Add secret treasure note"`, then create a recovery branch named **`rescued`** pointing at that commit (or reset `main` back to it — our verifier checks for a branch named `rescued` containing `treasure.txt`!):
   ```bash
   git branch rescued <lost-commit-hash>
   ```

---

## Step 5: Verify Your Work

From the `lab-01-git-internals-and-time-travel` directory, run:

```bash
bash starter/verify.sh
```

**Expected Checkpoint Output:**
```text
[PASS] Python blob hash matches git hash-object
[PASS] Duplicate files share one blob hash in the tree
[PASS] Branch 'rescued' recovers the lost treasure.txt commit
ALL LAB 01 CHECKS PASSED!
```

> **Common Failure:** If `verify.sh` says `Branch 'rescued' does not exist`, make sure you ran `git branch rescued <hash>` inside `/tmp/git-course-lab-01` using the hash of the `"Add secret treasure note"` commit from `git reflog`.

Stuck? Compare your work against [solution/hash_blob.py](./solution/hash_blob.py) and [solution/solve.sh](./solution/solve.sh).

---

## Tinker & Explore

1. **Peek at raw compressed bytes:** Run `python3 -c 'import zlib, pathlib; p=next(pathlib.Path("/tmp/git-course-lab-01/.git/objects").glob("??/*")); print(zlib.decompress(p.read_bytes()))'` to see the exact `blob <size>\x00...` header Git stores on disk.
2. **Try SHA-256 mode:** Create a throwaway repo with `git init --object-format=sha256 /tmp/sha256-demo` and inspect the 64-character hashes!
3. **Check `HEAD` directly:** Run `cat /tmp/git-course-lab-01/.git/HEAD` before and after `git switch rescued`.
