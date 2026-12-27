# Lab 02 — Before the Disk Is Unlocked

> **Time:** 60–90 minutes  
> **Paired lesson:** [Module 03 — What Runs Before Your Disk Is Unlocked](../../modules/03-before-the-disk-is-unlocked/lesson.md)  
> **Requires:** Ubuntu (or WSL2 / a virtual machine with Ubuntu) and the tools of [setup, part 4](../../setup/README.md#4-extra-tools-for-lab-02). About 20 MB of downloads and 100 MB of disk space  
> **Safety:** No step needs `sudo`. Everything happens in files inside `work/`

> ⚠️ **This lab works on a disk image inside a virtual machine, and only there.** Don't try its steps on the `/boot` folder, the disks or the encryption settings of your own computer. A mistake there means that the computer doesn't start any more.

---

## Objectives

You build a small computer with an encrypted disk, and you put a program of your own into the part that runs *before* the passphrase:

1. Find out why the passphrase question never comes, and repair it without a new build.
2. Add a **heartbeat**, a background program that prints a rising number, to the early system.
3. See it run while the passphrase is awaited, and see it survive a wrong one.
4. End it cleanly before the real system starts, and see what happens if you don't.
5. Read a "secret" out of the early system without any passphrase, then move it to a safe place.

---

## The Pieces

| File | What it is | Do you change it? |
| :--- | :--- | :--- |
| `starter/early/heartbeat` | The background program | **Yes** |
| `starter/early/start.d/heartbeat` | Runs before the question | **Yes** |
| `starter/early/stop.d/heartbeat` | Runs after the unlocking, before the real system | **Yes** |
| `starter/early/etc/lab-secret` | A pretend secret in a bad place | **Yes** |
| `starter/kernel-options` | Extra words for the kernel | **Yes** |
| `starter/crypttab` | The disk that the machine has | Read it |
| `starter/disk/` | Files for the encrypted disk | You move a file into it |
| `tools/early-init` | `/init` of the early system, about 80 lines of shell | Read it, it's the heart of the lab |
| `tools/real-init` | `/sbin/init` on the encrypted disk, a stand-in for a real operating system | Read it |
| `tools/build.sh` | Builds the early system and the encrypted disk | No |
| `tools/machine.py` | Starts the virtual machine | No |
| `check.py` | Checks your work from start to finish | No |

The virtual machine starts the kernel directly. Firmware and boot loader are left out here; you met them in Lab 01.

**Where does the kernel come from?** Ubuntu lets only `root` read the kernel in `/boot`. So `build.sh` downloads the same kernel package with `apt-get download` and unpacks it into `work/`. This needs no root and installs nothing.

---

## Step 1 — Start the Machine and Wait for a Question

Work in the folder of this lab:

```bash
tools/build.sh starter
tools/machine.py starter
```

**Checkpoint 1:** After about six seconds you see this, and the machine switches itself off:

```text
EARLY system is running. The disk is still locked.
EARLY gave up waiting for the root file system: /dev/mapper/testdisk does not exist
```

No passphrase question, and no line that says why. `/dev/mapper/testdisk` is the *unlocked* disk. It doesn't exist because nobody unlocked it, and nobody unlocked it because nobody asked.

> To leave the machine at any time: press `Ctrl-A`, let go, then press `X`.

---

## Step 2 — Find the Empty List (Break & Fix)

Read step 2 and step 3 in `tools/early-init`. The machine asks for each disk that is listed in `/etc/crypttab` of the early system. Compare what you wanted with what was built:

```bash
cat starter/crypttab
wc -c work/early-starter/etc/crypttab
```

**Checkpoint 2a:** `starter/crypttab` has the line `testdisk /dev/vda none luks`. The built list has **0 bytes**. The builder left your line out and still reported success.

Ubuntu's real tool does the same: it keeps a line only if the *building* computer needs this disk for its own system, or if the line is marked. Read part 3 of `tools/build.sh` for the short version, and [Case Study 02](../../case-studies/02-the-passphrase-question-that-never-came.md) for the whole story.

Repair it **without a new build**. Add this line to `starter/kernel-options`:

```text
cryptopts=target=testdisk,source=/dev/vda,luks
```

Start the machine again. The passphrase is `test`. Nothing is shown while you type.

**Checkpoint 2b:**

```text
EARLY system is running. The disk is still locked.
Passphrase for testdisk: 
EARLY testdisk is unlocked
REAL system started from the encrypted disk
REAL no program from the early system is left
REAL system ends
```

---

## Step 3 — Add the Heartbeat

1. In `starter/early/heartbeat`, write a loop that prints `HEARTBEAT 1 from process 83`, then `HEARTBEAT 2 …`, once a second, for ever. (`TODO 2`)
2. In `starter/early/start.d/heartbeat`, start it in the background and store its process number. (`TODO 2`)

```bash
tools/build.sh starter
tools/machine.py starter
```

**Checkpoint 3:** Don't type anything. The numbers rise while the question waits:

```text
HEARTBEAT 1 from process 83
Passphrase for testdisk: HEARTBEAT 2 from process 83
HEARTBEAT 3 from process 83
```

The heartbeat writes into the same screen as the question, so the lines mix. That is all right. Your process number may differ.

---

## Step 4 — Type a Wrong Passphrase

Type `wrong` and press Enter.

**Checkpoint 4:** `No key available with this passphrase.` appears, the question comes again, and the heartbeat goes on **with the next number and the same process number**. Before you read on, explain to yourself why it didn't start again at 1.

---

## Step 5 — Unlock, and Meet the Leftover

Now type `test`, without having written the end of the heartbeat.

**Checkpoint 5a:** The real system starts, but it finds a stranger, and the screen floods:

```text
REAL leftover from the early system: process 83, /bin/sh /heartbeat
/heartbeat: line 8: sleep: not found
HEARTBEAT 4994 from process 83
```

The numbers will differ on your machine. Section 4 of the lesson explains this chain. Now write the end:

1. In `starter/early/heartbeat`, let the signal `TERM` print `HEARTBEAT stopped after …` and exit. (`TODO 4`)
2. In `starter/early/stop.d/heartbeat`, send `TERM`, wait until `/proc/<number>` is gone, and give up waiting after 3 seconds. (`TODO 4`)

**Checkpoint 5b:** After building and unlocking again:

```text
EARLY testdisk is unlocked
HEARTBEAT stopped after 7
REAL system started from the encrypted disk
REAL no program from the early system is left
```

**Try the lazy version too:** only `kill`, without `trap` and without waiting. The real system then finds `sleep 1` as a leftover. The script was gone, but the program it had started was not.

---

## Step 6 — Look at the Disk as a Stranger

You don't know the passphrase now. You only have the files. What can you read?

```bash
gzip -dc work/initrd-starter | cpio -t --quiet | grep -v '^bin/'
gzip -dc work/initrd-starter | cpio -i --to-stdout --quiet etc/lab-secret
```

**Checkpoint 6a:** The second command prints `lab-secret-4711`. No passphrase was needed.

Move the file to the encrypted disk, build again, and search both files for it:

```bash
mv starter/early/etc/lab-secret starter/disk/etc/lab-secret
tools/build.sh starter
gzip -dc work/initrd-starter | grep -c lab-secret-4711
grep -c lab-secret-4711 work/disk-starter
```

**Checkpoint 6b:** Both searches print `0`. The real system still finds the secret after the unlocking: `REAL secret was found on the encrypted disk`.

---

## Step 7 — A Crash That Isn't a Kernel Bug

Add 200 MB of ballast to the early system and start it with 512 MB of memory:

```bash
tools/build.sh starter 200
tools/machine.py starter --memory 512
```

**Checkpoint 7:** Many lines, and among them:

```text
kworker/u4:0 invoked oom-killer: ...
Out of memory and no killable processes...
Kernel panic - not syncing: System is deadlocked on memory
```

Now start the same early system with `--memory 1024`. It works. Nothing was wrong with the kernel; the packed and the unpacked copy together simply didn't fit. Do the sum yourself with the size that `build.sh` printed. Then build without ballast again: `tools/build.sh starter`.

---

## Step 8 — Check Your Work

```bash
python3 check.py starter
```

**Expected output:** seven lines with `[PASS]` and `ALL CHECKS PASSED`. It takes 15 to 30 seconds. After a `[FAIL]`, the line below it names the step to look at.

Then compare with `solution/`, which passes the same check: `python3 check.py solution`. To clean up, delete the folder `work/`.

---

## Common Errors

| What you see | Likely cause | First thing to check |
| :--- | :--- | :--- |
| `… is missing. See setup/README.md` | A tool isn't installed | [Setup, part 4](../../setup/README.md#4-extra-tools-for-lab-02) |
| `Unable to locate package linux-image-…` | Your package lists are old, or your kernel isn't from Ubuntu | `KERNEL=none tools/build.sh starter` takes Ubuntu's newest kernel instead, with a download of about 170 MB |
| A warning about `kvm`, and the start is slow | `/dev/kvm` can't be used | Nothing to do. The machine takes the slow way, about ten seconds more |
| The question comes, but no heartbeat | `start.d/heartbeat` didn't start it | Is there an `&`? Without it, the early system waits for the end of your endless loop, and the question never comes |
| The heartbeat goes on after `TERM` | No `trap`, or the wrong number in the file | `cat work/early-starter/start.d/heartbeat` |

---

## Tinker & Explore

> **[Hardware / Hobbyist Track]** Safe experiments with the lab's own machine:
>
> 1. **The other cure.** Empty `kernel-options` again and mark the disk in `starter/crypttab` instead: `testdisk /dev/vda none luks,initramfs`. When would you choose which cure?
> 2. **How small can it be?** The early system has 7 MB. Find the three largest files in `work/early-starter`. Which one would you try to do without?
> 3. **A stuck program.** Let the heartbeat ignore `TERM` with `trap '' TERM`. Does your `stop.d/heartbeat` still let the real system start? After how many seconds?

> **[Grad / Honors Extension]**
> 1. **Who watches the early system?** Write a script that makes a SHA-256 list of all files in `work/early-starter` and stores it on the encrypted disk. Let `real-init` compare the running early system with it. Then explain why an attacker who can change the early system can also defeat this check, and which of the two ways in the lesson (a signature or a measurement) closes the gap.
> 2. **Two disks, one passphrase.** Give the machine a second encrypted disk with the same passphrase and change `early-init` so that it asks only once. Where is the passphrase in the meantime, who could read it, and when do you remove it?
