# Case Study 02 — The Passphrase Question That Never Came

> **Pattern:** A build tool leaves something out because it looks at the *building* computer, not at the computer the result is for, and it still reports success.  
> **Second pattern:** A frightening kernel message that usually means too little memory, and a crash that this doesn't fully explain.

---

## 1. The Set-Up

We wanted to test a program that runs in the early system, before the disk passphrase is typed. To keep our own computers out of it, we built an early system for a **virtual machine** with its own small encrypted disk:

```text
building computer                         virtual machine
-----------------                         ---------------
mkinitramfs  ----- early system ------->  kernel + early system
                                          encrypted disk /dev/vda, called "testdisk"
```

`mkinitramfs` is the tool that Debian and Ubuntu use to build the early system.

---

## 2. The Symptom

The machine started, waited for about 30 seconds and gave up. It never asked for a passphrase:

```text
Begin: Mounting root file system ... Begin: Running /scripts/local-top ... done.
Begin: Waiting for root file system ... Begin: Running /scripts/local-block ... done.
Gave up waiting for root file system device.  Common problems:
 - Boot args (cat /proc/cmdline)
   - Check rootdelay= (did the system wait long enough?)
 - Missing modules (cat /proc/modules; ls /dev)
ALERT!  /dev/mapper/testdisk does not exist.  Dropping to a shell!
```

---

## 3. The Misleading Clue

The message itself names three suspects: a wrong kernel option, too little time, a missing driver. All three sound right, and all three are the wrong track:

- *"The driver for the virtual disk is missing."* It was there.
- *"The disk needs more time."* More waiting only means a later failure.
- *"`root=` is wrong."* It was right.

The message talks about the **unlocked** disk `/dev/mapper/testdisk`. That disk appears only *after* somebody has typed the passphrase. The real question is one step earlier: **why was nobody asked?**

---

## 4. The Evidence

The scripts ask for each disk that is listed in the file `cryptroot/crypttab` *inside* the early system. We unpacked the finished file and looked:

```text
cryptroot/crypttab: 0 bytes
```

The list was empty. And the tool had reported success: its exit code was `0`.

Later we repeated the build in a closed box with a made-up `/etc/crypttab`, so that nothing else could play a part:

| Line in `/etc/crypttab` | Exit code | List in the early system |
| :--- | :--- | :--- |
| `testdisk /dev/vda none luks` | 0 | **empty** |
| `testdisk /dev/vda none luks,initramfs` | 0 | `testdisk /dev/vda none luks,initramfs` |

The tool wasn't completely silent. Among many lines about missing firmware there was a hint:

```text
cryptsetup: WARNING: Couldn't determine root device
W: Couldn't identify type of root file system '/dev/mapper/testdisk' for fsck hook
```

But no line said "I left out testdisk", and we had filtered the output to get rid of the firmware lines. **A filter that hides noise also hides the one line you need.**

---

## 5. Root Cause and Fix

Usually this tool builds the early system for the computer it runs on. So it copies only those lines of `/etc/crypttab` that *this* computer needs at the start: the disks behind its own `/`, its own `/usr` and its own sleep storage, and all lines that are marked `initramfs`. The virtual machine's disk is none of these. For the tool it was an unknown disk that nobody needs early, so it left the line out.

Two cures, and both work even though the building computer can't see the disk:

| Cure | Where | When to choose it |
| :--- | :--- | :--- |
| `cryptopts=target=testdisk,source=/dev/vda,luks` | A kernel option | You want to repair the start without a new build, or use one early system for several machines |
| The mark `initramfs` in the fourth column | `crypttab`, before the build | You want the finished early system to know its disk by itself |

With the kernel option, the same early system asked at once: `Please unlock disk testdisk:`.

---

## 6. The Same Evening: "System Is Deadlocked on Memory"

Another start of the same evening ended even earlier:

```text
kworker/u4:0 invoked oom-killer: ...
Out of memory and no killable processes...
Kernel panic - not syncing: System is deadlocked on memory
```

A *kernel panic* a fraction of a second after the start looks like a broken kernel or a broken virtual machine. The first line of the message tells the truth: `oom-killer`, where *oom* means *out of memory*. The kernel was still unpacking the early system. The function names in the message, `unpack_to_rootfs` and `do_copy`, say so as well. No program was running yet, so there was none that could be ended to free memory.

Our early system was large: 101 MB packed and 213 MB unpacked. The distribution's tool had packed many things that a virtual machine never needs. With more memory for the machine, the crash was gone.

We repeated this with other early systems and found a simple rule: *packed size + unpacked size + about 100 MB for the kernel* must fit into the memory. The lab's own early system with 200 MB of ballast crashes with 512 MB and starts with 1024 MB, each time we tried.

**What we can't explain:** by this rule, our original early system should have started with 1 GB of memory, but it crashed with it. In a later repeat, one try for each size, it crashed with 1024 MB, started with 512 MB, and crashed with 384 MB. So "too little memory" explains the small sizes, but not the whole story. More memory was a cure that worked. A cure that works is not yet an explanation.

---

## 7. Lessons Learned

1. **Look into the finished file, not at the exit code.** "The build succeeded" means that the tool has finished. It doesn't mean that the result contains what you wanted.
2. **Ask what comes one step before the error message.** The disk in the message was missing because a question was missing, and the question was missing because a line was missing.
3. **A tool that builds for "here" may be wrong for "there".** The same kind of mistake waits in every cross-build: drivers, time zones, user names, processor features.
4. **Read the first line of a kernel panic, not the last one.**
5. **Keep an early system small.** The lab's has 7 MB, and for that reason it starts in a second.

---

## 8. Try It Yourself

- [Lab 02](../labs/lab-02-before-the-disk-is-unlocked/README.md), steps 1 and 2: the empty list and the repair by a kernel option.
- [Lab 02](../labs/lab-02-before-the-disk-is-unlocked/README.md), step 7: the crash by lack of memory. As an extra task, find the smallest `--memory` value with which the early system without ballast still starts, and compare it with the rule above. With very little memory the machine may hang without a word; leave it with `Ctrl-A`, then `X`.
