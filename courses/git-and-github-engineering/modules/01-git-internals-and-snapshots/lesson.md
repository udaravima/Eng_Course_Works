# Module 01: How Git Actually Works (Objects, Hashes, and the Three Trees)

## 1. Why Version Control Exists (The Stakes)

Imagine you are writing a 200-line Python script for a class project. It works, so you save it as `app.py`. You want to try a risky new idea, so you copy the file and name it `app_v2.py`. Then your partner edits `app.py` on their laptop and emails you `app_final_FIXED.py`. Two hours later, nobody knows which file has which fix, and you accidentally overwrite the only working copy.

**Version control** solves this problem. It is a time machine and collaboration ledger for your project files. **Git** is the most widely used version control system in the world — it runs locally on your computer and tracks every snapshot of your project cleanly.

> **Important distinction:** **Git** is the free command-line tool that runs on your laptop. **GitHub** is a website that hosts Git repositories in the cloud and adds teamwork tools (Pull Requests, Issues, and Actions). You can use Git completely offline without GitHub.

---

## 2. The Core Mental Model: Snapshots, Not Diffs

Many people think Git saves a list of line-by-line edits ("line 4 changed from `x=1` to `x=2`"). **It does not.**

Instead, every time you make a **commit** (a saved checkpoint), Git takes a **complete snapshot** of your project at that exact moment. If a file did not change since the last commit, Git does not copy it again — it simply points to the exact same saved file from earlier.

### Content-Addressed Storage (How Git Names Things)

Git stores everything inside a hidden folder called `.git/objects/`. Instead of naming files by their human filename (like `main.py`), Git names every object by a **cryptographic hash** — a 40-character hexadecimal fingerprint (SHA-1 by default) calculated from the object's exact bytes.

- Same content → **exact same hash**, every time, on any computer on Earth.
- Change even **one single character** → a completely different hash.

Because the address *is* the hash of the content, this design is called **content-addressed storage**. It gives Git two superpowers for free:
1. **Automatic deduplication:** Two identical files in different folders share one stored object.
2. **Tamper detection:** If a disk bit flips or someone edits an old file, the hash no longer matches, so Git catches corruption immediately.

---

## 3. The Three Building Blocks Inside `.git/objects/`

Every commit in Git is built from just **three simple object types**:

1. **Blob (Binary Large Object):** Stores the raw bytes of a single file. It does **not** store the filename — only the file's contents.
2. **Tree:** Acts like a folder. It maps filenames and permissions (e.g., `100644 README.md`) to **blob** hashes or other **tree** (subfolder) hashes.
3. **Commit:** A small text record that points to:
   - One root **tree** (the full folder snapshot)
   - Zero or more **parent commit** hashes (forming history!)
   - Author name/email, timestamp, and your commit message.

```mermaid
flowchart TD
    C2["Commit 2 (f4a91b)\nparent: a1c20e\nmsg: Add login check"] --> T2["Root Tree (9b120c)"]
    C2 -->|parent| C1["Commit 1 (a1c20e)\nparent: none\nmsg: Initial commit"]
    C1 --> T1["Root Tree (3e881a)"]
    T2 -->|README.md| B1["Blob (7d441f)\n'# Hello Project'"]
    T2 -->|app.py| B3["Blob (c0912d)\n'print(42)'"]
    T1 -->|README.md| B1
    T1 -->|app.py| B2["Blob (55a01b)\n'print(1)'"]
```

Notice what happened in the diagram above: `README.md` did not change between Commit 1 and Commit 2, so **both trees point to the exact same blob `7d441f`**.

Because commits point backward to their parents and never form loops, Git history is a **DAG** (**Directed Acyclic Graph** — a one-way chain or web of checkpoints).

---

## 4. The Three Trees (Where Your Files Live)

When you work in a Git repository, your files move through **three places** (often called the "Three Trees"):

```mermaid
flowchart LR
    WD["1. Working Directory\n(Files you see & edit)"]
    SA["2. Staging Area / Index\n(Next commit's draft box)"]
    REPO["3. Local Repository\n(.git/objects history)"]

    WD -->|"git add <file>"| SA
    SA -->|"git commit -m '...'"| REPO
    REPO -->|"git restore / git switch"| WD
```

1. **Working Directory:** The normal files in your folder that you edit in your code editor.
2. **Staging Area (Index):** A "packing box" for your next commit. Why does Git have a staging area? Because you often edit three files while fixing two different things. `git add` lets you pack *only* the related changes into one clean, focused commit.
3. **Local Repository (`.git/`):** The permanent database of saved commits.

### What Is `HEAD`?

**`HEAD`** is a tiny text file at `.git/HEAD` that answers one question: *"Where am I right now?"*
- Normally, `HEAD` contains `ref: refs/heads/main`, meaning you are on the `main` branch.
- When you run `git commit`, Git creates a new commit whose parent is whatever `HEAD` points to, and then moves the branch pointer forward to the new commit.

---

## 5. Your Built-In Safety Net: `git reflog`

Because Git stores commits as immutable objects in `.git/objects/`, deleting a branch or running a scary command like `git reset --hard` does **not** immediately erase your commits from disk.

Git keeps a local diary called the **reflog** (**reference log**) that records every position `HEAD` has visited on your machine (usually for 30–90 days). If you ever "lose" a commit, you can run `git reflog`, find the commit hash from five minutes ago, and jump straight back to it.

---

> **[Hardware / Hobbyist Track] Inspecting Raw Git Objects Yourself**
>
> You can peek directly inside `.git/` with zero guesswork using Git's plumbing commands:
> ```bash
> # See what HEAD points to right now
> cat .git/HEAD
>
> # Inspect any object's type (blob, tree, commit) and human-readable content
> git cat-file -t <hash>
> git cat-file -p <hash>
>
> # Compute the exact Git blob hash of a file without even committing it
> git hash-object README.md
> ```
> Under the hood, Git hashes the header `"blob <byte_length>\0"` followed by the raw file bytes, then compresses it with `zlib` into `.git/objects/<first-2-hex>/<remaining-38-hex>`. You will verify this exact formula in Python in [Lab 01](../../labs/lab-01-git-internals-and-time-travel/README.md)!

---

> **[Grad / Honors Extension] Merkle DAGs, Packfiles & SHA-1 vs. SHA-256**
>
> - **Merkle DAG Integrity:** Because a commit hash depends on its root tree hash, which depends on every child tree and blob hash, **and** its parent commit hash(es), changing a single byte in a commit from 5 years ago cascades and changes every descendant commit hash up to `HEAD`. This makes Git a cryptographically linked Merkle DAG.
> - **Packfile Delta Compression:** Storing full uncompressed snapshots as "loose objects" would waste disk space on large repos. Periodically (during `git gc` or `git push`), Git packs loose objects into `.git/objects/pack/*.pack` + `*.idx` files, using **delta compression** (storing differences between similar objects) while keeping the logical model purely snapshot-based.
> - **SHA-1 Collision Risk & SHA-256:** In 2017, researchers demonstrated a practical SHA-1 collision (*SHAttered*). Git mitigated this by using collision-detecting SHA-1 (`sha1dc`) by default and adding full **SHA-256** object format support (`git init --object-format=sha256`), which produces 64-character hashes.

---

## Next Steps

1. Test your understanding with [Module 01 Self-Check](./check-yourself.md).
2. Hands-on practice: complete [Lab 01 — Git Internals & Time Travel](../../labs/lab-01-git-internals-and-time-travel/README.md).
3. Continue to [Module 02 — Branching, Merging & History](../02-branching-merging-and-history/lesson.md).
