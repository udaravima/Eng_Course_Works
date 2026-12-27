# Module 03 — What Runs Before Your Disk Is Unlocked

> **Estimated reading time:** 30 minutes  
> **Prerequisites:** [Module 01](../01-fundamentals/lesson.md) (the boot chain) and Stage 1 of [Module 02](../02-bootable-iso-rebuilding/lesson.md) (what an `initramfs` is)  
> **Paired lab:** [Lab 02 — Before the Disk Is Unlocked](../../labs/lab-02-before-the-disk-is-unlocked/README.md)

---

## 1. The Surprise

A computer with an encrypted disk asks for a passphrase when it starts. It looks as if nothing works yet: one line of text, one blinking cursor.

But something printed that question. Something reads the keyboard, and something will do the mathematics when you press Enter. **While the question waits, a complete small Linux is already running.** It has a kernel, drivers, a shell and programs, and none of it came from the encrypted disk. It could not have: that disk can't be read yet.

This matters for two reasons:

- **It is useful.** Splash screens, keyboard layouts, and unlocking a server over the network all work because programs can run at this moment.
- **It is a weak spot.** These programs lie on a part of the disk that is *not* encrypted. Anyone who can reach the disk can read them, and in many set-ups can also change them.

In the lab you add a program of your own to such a system. First you need to know where it runs, how long it lives, and who checks it.

---

## 2. From Power-On to Your Files

```mermaid
flowchart TD
    A["1. Firmware<br/>(on a chip on the mainboard)"] --> B["2. Boot loader<br/>(EFI partition, not encrypted)"]
    B -->|"loads two files from /boot"| C["3. Linux kernel"]
    B --> D["the early system<br/>(initramfs, one packed file)"]
    C -->|"unpacks it into memory, starts /init"| E["4. Early system is running"]
    D --> E
    E --> F{"5. Passphrase?"}
    F -->|wrong| F
    F -->|right| G["6. The disk is unlocked and mounted"]
    G -->|"switch_root"| H["7. Real system: /sbin/init from the encrypted disk"]
```

Three words you need:

- **Kernel** — the core of Linux. It talks to the hardware and shares the computer among programs.
- **Early system** — a folder packed into one file. Its usual name is **initramfs** (*initial RAM file system*), and the file is often called `initrd`. The kernel unpacks it into memory and starts the program `/init` in it as process number 1.
- **Root file system** — the place that holds `/`, so all programs and files of the real system. Here it lies on the encrypted disk.

**Why is there an early system at all?** The kernel can't open an encrypted disk by itself. Somebody has to ask for the passphrase, turn it into a key, and hand the key to the kernel. That is work for ordinary programs, and programs must be stored somewhere. They can't be stored on the disk they are supposed to open. So they travel in a second file next to the kernel, and this file must be readable *without* the passphrase.

That is why an ordinary installation leaves `/boot` unencrypted. It is no mistake; it is the price of asking the question.

---

## 3. A Worked Example With Real Numbers

This is one run of the machine you will build in the lab (512 MB of memory, a 16 MB test disk). A script typed the two passphrases, each about three seconds after the question:

| Time after start | What happens | What it lives on |
| :--- | :--- | :--- |
| 0.0 s | The virtual machine starts the kernel | — |
| about 0.9 s | The early system runs: 7 MB packed | memory |
| about 0.9 s | A small background program starts and counts: `HEARTBEAT 1` | memory |
| the same moment | `Passphrase for testdisk:` | memory |
| 3.9 s | A wrong passphrase. The question comes again; the heartbeat goes on | memory |
| 7.0 s | The right passphrase. The disk is unlocked | memory |
| 7.9 s | The heartbeat has ended, the real system starts | encrypted disk |

Look at the third line. The heartbeat is an ordinary shell script, and it runs **before** anybody has typed anything. Nothing special was needed: a file in the right folder of the early system is enough.

### What happens to a passphrase

The passphrase is not the key of the disk. The disk has a random **master key**. In the header of the disk, in a **key slot**, lies a copy of the master key that is itself encrypted. The way from typing to reading is:

1. The program `cryptsetup` reads your passphrase.
2. It runs a calculation on it that is slow on purpose, so that trying millions of passphrases takes very long.
3. With the result it tries to unpack the master key. A checksum in the header tells whether that worked.
4. If it worked, the kernel gets the master key. Its part `dm-crypt` now shows a second, readable disk: `/dev/mapper/testdisk`.
5. If it didn't work, **nothing changes at all**. `cryptsetup` ends with an error, and the script asks again.

Step 5 explains why the heartbeat doesn't notice a wrong passphrase. A wrong passphrase is not a restart. It is one small program that said no, while everything else went on running.

---

## 4. Ending Cleanly: a Program Can Outlive Its Files

When the disk is open, `/init` calls `switch_root`. This deletes the files of the early system to free the memory, makes the encrypted disk the new `/`, and turns process 1 into the real `/sbin/init`.

Here is the trap: **`switch_root` removes files, not processes.** A background program that nobody ended keeps running. We tried it with the heartbeat and got this on the screen of the real system:

```text
REAL leftover from the early system: process 83, /bin/sh /heartbeat
/heartbeat: line 8: sleep: not found
HEARTBEAT 4994 from process 83
/heartbeat: line 8: sleep: not found
HEARTBEAT 4995 from process 83
```

The chain of causes: the script was still running → its `sleep` program had been deleted with the early system → `sleep 1` failed at once instead of waiting a second → the loop ran without any pause → about 5,000 lines in three seconds.

So a program in the early system needs an end as well as a start:

| Step | Why it isn't enough alone |
| :--- | :--- |
| Send the signal `TERM` | A signal only *asks*. The program may still be busy when the real system starts. |
| Wait until the process is gone | Without a time limit, one stuck program would stop the whole start. |
| Send `KILL` after the limit | It always works, but the program can't tidy up. A shell script that is killed leaves its running `sleep` behind. |

Use all three, in this order.

---

## 5. Trust: Who Checks What?

Disk encryption makes one promise: *without the passphrase, nobody can read what is on the encrypted part.* It says nothing about the unencrypted part. For the files in `/boot` this means:

- **They can be read.** Whatever you pack into the early system is public to everyone who can reach the disk.
- **They can be changed.** Someone who is alone with the computer for some minutes could replace the early system by one that asks the same question and *writes down the answer*. This is known as an **evil maid attack**: think of a computer left in a hotel room while the room is cleaned.

**Secure Boot** sounds like the cure. It is only half of it. Secure Boot means: the firmware starts only programs with a valid digital signature. On a usual Linux installation the chain of checks looks like this:

| Part | Checked by Secure Boot? | What that means |
| :--- | :--- | :--- |
| First boot loader (`shim`) | Yes, by the firmware | A foreign boot loader doesn't start |
| Boot loader (GRUB) | Yes, by `shim` | — |
| Kernel | Yes, by GRUB with the help of `shim` | A foreign kernel doesn't start |
| Drivers (kernel modules) | Yes, by the kernel, when Secure Boot is on | A foreign driver doesn't load |
| **Early system (`initramfs`)** | **Usually no** | It is built on your own computer, so no distributor could sign it |
| **Kernel options and the boot loader's menu file** | **Usually no** | They can be changed as well |

The reason for the gap is simple. The distributor signs one kernel for millions of computers. But each computer builds its *own* early system, with its own drivers and its own list of disks. The distributor has never seen that file.

**The way to close it** is to pack kernel, early system and kernel options into *one* file and to sign that file. This is called a **unified kernel image** (UKI). Then a change to any of the three breaks the signature.

> **Never put these into an early system on an unencrypted `/boot`:**
> - passphrases or key files for any disk
> - passwords, tokens for web services, Wi-Fi passwords
> - the private SSH key that the *real* system uses; an early system that can be unlocked over the network needs a separate key of its own
>
> The rule behind the list: **if a program needs a secret before the passphrase is typed, then the secret is stored where anyone with the disk can read it. It is no secret any more.**

---

## 6. Two Things That Go Wrong When You Build One

### The list of encrypted disks

The early system must know *which* disk to ask for. This list is packed into it when it is **built**. The tool that builds it works for the computer it runs on. If you build an early system for *another* machine, such as a virtual one, the tool finds no reason to put that machine's disk on the list. You get an early system that works perfectly and never asks. [Case Study 02](../../case-studies/02-the-passphrase-question-that-never-came.md) tells how this happened to us.

One cure needs no new build. The kernel option `cryptopts` gives the list from outside:

```text
cryptopts=target=testdisk,source=/dev/vda,luks
```

It means: open the disk `/dev/vda`, which has the LUKS format (the usual format for encrypted disks on Linux), and call the opened disk `testdisk`. `cryptopts` belongs to Debian and Ubuntu; other distributions have their own words, listed in the [blueprint](../../reference/hardware-blueprint.md#5-the-early-system-names-order-and-sizes).

### The memory

The early system lives in memory, and for a moment **twice**: once packed, as the boot loader put it there, and once unpacked. A worked example from our tests:

```text
  217 MB  packed (200 MB of it is ballast that can't be compressed)
+ 226 MB  unpacked, nearly the same, because the ballast didn't shrink
+  about 100 MB for the kernel itself
= about 540 MB   ->  crashes with 512 MB of memory, starts with 1024 MB
```

The message is frightening and looks like a broken kernel: `Kernel panic - not syncing: System is deadlocked on memory`. In this test the kernel was fine. No program was running yet, so there was nothing it could end to free memory, and it gave up. Check the memory first when you see this message. (The case study has one crash that this sum does *not* explain.)

---

## 7. Common Traps

| Trap | What it looks like | What really happens | What to do |
| :--- | :--- | :--- | :--- |
| "The disk is locked, so nothing runs" | A lone question on the screen | A complete small Linux is running | Think of the early system as a computer of its own |
| "The disk is encrypted, so my token is safe" | The token is in the early system | It is in an unencrypted file | Keep secrets on the encrypted disk |
| "Secure Boot is on, so everything is checked" | Green tick in the firmware menu | The early system usually isn't checked | A signed unified kernel image |
| "Unlocked, so the early system is gone" | The real system starts | Its processes may still be there | Stop, wait, then kill |
| "No error, so the build is good" | The tool reports success | The list of disks may be empty | Look into the finished file |

---

> **[Hardware / Hobbyist Track]**  
> Every distribution has its own names for "run before the question" and "run before the hand-over". They are in the [blueprint, part 5](../../reference/hardware-blueprint.md#5-the-early-system-names-order-and-sizes).
>
> **Warning:** practise only on the disk image of the lab. A mistake in the early system of your own computer means that it doesn't start any more, and you need a rescue stick to repair it. Nothing in this course needs a change to your own `/boot`, disks or encryption settings.

> **[Grad / Honors Extension]**  
> **Checking versus measuring.** Secure Boot *refuses* to start what isn't signed. A TPM (a small security chip) follows another idea: each stage *measures* the next one, that is, it writes a hash into a register that can only be extended, `PCR_new = SHA256(PCR_old || hash)`. Nothing is refused, but the final values depend on every byte that was started. A disk key can be *sealed* to such values: the TPM hands it out only if they match.
>
> Registers worth knowing: PCR 7 holds the Secure Boot settings and the certificates that were used, PCR 8 GRUB's commands and the kernel options, PCR 9 the files that GRUB has read, which includes the early system. With a unified kernel image, `systemd-stub` measures the parts of the image into PCR 11.
>
> Think about these questions: (a) A key is sealed to PCR 7 only. Which change to the early system goes unnoticed? (b) A key is sealed to PCR 9 as well. What happens after each kernel update, and who must take care of it? (c) Why does a TPM without an additional PIN protect a disk that was taken out of the computer, but much less a complete computer?
>
> Reading: the manual pages `systemd-stub(7)` and `systemd-cryptenroll(1)`, and the kernel's documentation file `admin-guide/device-mapper/dm-crypt.rst`.

---

## Next Step
- Test your understanding with [Check Yourself](./check-yourself.md).
- Then build it: [Lab 02 — Before the Disk Is Unlocked](../../labs/lab-02-before-the-disk-is-unlocked/README.md).
