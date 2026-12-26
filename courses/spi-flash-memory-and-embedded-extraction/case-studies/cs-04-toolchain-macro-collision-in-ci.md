# Case Study 04: The Toolchain Macro That Broke CI (`#define quad quad_t`)

- **Bug Class:** Unpinned toolchain drift & C preprocessor macro collision
- **Related Module:** [Module 05 — Dual-Core Pipes, Read-Only Firewalls, ONFI & Carrier Hardware](../modules/05-dual-core-pipes-serprog-and-onfi/lesson.md)

---

## 1. Symptom

A Pull Request adding Session v4/v5, USB-CDC binary mode, dual-core ping-pong buffers, and `serprog` **passed every single test and firmware build locally** — yet **both** GitHub Actions firmware builds (`esp32dev` and `esp32-s3-devkitc-1`) failed immediately:

```text
src/nand_driver.cpp:200:47: error: 'struct nand_seq_t' has no member named 'quad_t'; did you mean 'quad'?
```

---

## 2. Misleading Hypothesis

*"One of our brand-new files (`dump_pipe_esp.cpp` or `serprog.cpp`) must be incompatible with ESP-IDF 5."*

Why that guess was wrong: **every new file compiled cleanly.** The error pointed at untouched legacy code in `src/nand_driver.cpp`!

---

## 3. Ground-Truth Evidence

Comparing the local and CI build logs side by side revealed a major PlatformIO version jump:
- **Local workstation:** `espressif32 @ 6.13.0` (GCC 8.4 / older newlib)
- **GitHub Actions CI:** `espressif32 @ 9.0.0` (GCC 15.2 / newer newlib)

Inside the newer toolchain's `<sys/types.h>` (pulled in indirectly by `<Arduino.h>` → `<lwip/opt.h>` → `<unistd.h>`):
```c
#define quad quad_t
```
Because `nand_seq.h` was included *before* `<Arduino.h>`, the struct declared `bool quad;` — then inside `nand_driver.cpp`, `<Arduino.h>` activated `#define quad quad_t`, rewriting `s_seq.quad` into **`s_seq.quad_t`**!

---

## 4. Root Cause & Principle

**Root cause:** Naming a struct field after a short, common C/POSIX word (`quad`) while CI floated on an unpinned `espressif32` platform version.  
**Fix:** Renamed `nand_seq_t.quad` → **`nand_seq_t.quad_on`** across `nand_seq.h`, `nand_seq.cpp`, `nand_driver.cpp`, and `test_sim.cpp` (matching the exact fix made earlier for `nor_seq_t.quad`).

**General Engineering Principle:** *Include order can silently rewrite struct field names through preprocessor macros. Avoid generic POSIX-adjacent identifiers (`quad`, `near`, `far`, `major`, `minor`, `sun`), and test against both pinned and current CI toolchains.*
