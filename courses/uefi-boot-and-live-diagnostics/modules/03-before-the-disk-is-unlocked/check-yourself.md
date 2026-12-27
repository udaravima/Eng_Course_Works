# Check Yourself — Module 03

Answer these questions before opening the solutions.

---

### Question 1
A computer shows `Passphrase for testdisk:`. Which programs are running at this moment, and where were they loaded from?

<details>
<summary>Answer</summary>

The kernel, `/init` with its shell, and every program that a script of the early system has started. All of them come from the **early system** (initramfs), a packed file in the unencrypted `/boot` that the kernel has unpacked into memory. Nothing comes from the encrypted disk, because nobody can read it yet.

</details>

---

### Question 2
Someone types a wrong passphrase. Why doesn't a background program in the early system notice anything?

<details>
<summary>Answer</summary>

Only one small program, `cryptsetup`, tries the passphrase. It finds that the master key can't be unpacked and ends with an error. The script then asks again. The kernel isn't restarted and the early system isn't loaded again, so all other processes just go on.

</details>

---

### Question 3
A friend says: "My disk is encrypted and Secure Boot is on. So I can put my Wi-Fi password into the early system." What are the two mistakes?

<details>
<summary>Answer</summary>

1. The early system lies in the unencrypted `/boot`. Whoever can reach the disk can **read** it. Secure Boot is about *starting* files, never about hiding them.
2. Secure Boot usually checks boot loader, kernel and drivers, but **not** the early system, because it is built on each computer and carries no signature. So it can also be **changed** unnoticed.

</details>

---

### Question 4
After the hand-over to the real system, the screen fills with `sleep: not found`. Explain the chain of causes.

<details>
<summary>Answer</summary>

A script from the early system was not ended → `switch_root` deleted the files of the early system, including `sleep`, but no processes → the script goes on, and each `sleep 1` fails at once → the loop has no pause any more. The cure is to end the program in the last step before `switch_root`: ask with `TERM`, wait with a limit, then `KILL`.

</details>

---

### Question 5
An early system is 150 MB packed and 400 MB unpacked. Will it start on a machine with 512 MB of memory?

<details>
<summary>Answer</summary>

No. For a moment both copies are in memory: 150 + 400 = 550 MB, and the kernel needs about 100 MB more. You would see `Kernel panic - not syncing: System is deadlocked on memory`. That message usually means "too little memory", not "broken kernel". So check the memory first.

</details>

---

### Question 6 `[Grad / Honors Extension]`
Why can't the distributor simply sign the early system as it signs the kernel? Name two ways out and the price of each.

<details>
<summary>Answer</summary>

Each computer builds its own early system, with its own drivers, settings and list of disks. The distributor never sees that file.

1. **Sign it yourself.** Build a unified kernel image and sign it with a key of your own that you enrol in the firmware. Price: you must now protect this private key, and it lies on the same computer, or updates become manual work.
2. **The distributor builds one early system for everybody** and signs it together with the kernel. Price: it must contain the drivers for all computers, so it is large, and personal additions need another way in.

A third idea is to *measure* instead of to *check*: a TPM gives out the disk key only if the measured values are the expected ones. Price: every legitimate update changes the values too.

</details>
