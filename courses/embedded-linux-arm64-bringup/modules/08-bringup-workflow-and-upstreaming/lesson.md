# Module 08: End-to-End Bring-Up Workflow, Reproducibility & Upstreaming

> **Prerequisites:** [Module 07: Safe GPT Repartitioning & Linux OS Install](../07-storage-and-linux-os/lesson.md)
> **Estimated Reading Time:** 25–30 minutes
> **Paired Capstone:** [Capstone Project](../../capstone/README.md)
> **Reference Blueprint:** [Reproduction Cookbook](../../reference/reproduction-cookbook.md) · [Hardware API Cookbook](../../reference/hardware-api-cookbook.md)

---

## 1. The Problem & Stakes (Why This Exists)

Getting hardware to work *once* by typing twenty ad-hoc commands over SSH is only half of engineering. Six months later—or when another student tries to reproduce your work on a fresh board—manual tweaks are forgotten, config files drift out of sync, and local kernel hacks break on the next Linux release.

Professional embedded Linux engineers close the loop in two ways:
1. **Reproducible automation:** Every kernel config fragment, Device Tree, driver, `udev` rule, and deployment step lives in version-controlled scripts.
2. **Upstreaming:** Sending real bug fixes and clean drivers back to mainline Linux, `lk2nd`, and Linux distributions so the entire community maintains them forever.

---

## 2. Core Mental Model & Causal Chain

### The Fast, Reproducible Edit → Build → Test Loop

Compare a slow, fragile bring-up workflow with a disciplined engineering pipeline:

```mermaid
flowchart LR
    EDIT["1. Edit DTS / Driver<br/>(Clean Git commits)"] --> BUILD["2. Out-of-Tree Build (O=../out)<br/>Image.gz + .dtb + .ko modules"]
    BUILD --> TEST{"Module-only or<br/>Core Kernel?"}
    TEST -->|"Loadable .ko"| HOT["3a. Hot-swap via scp + rmmod/modprobe<br/>(~5 seconds, zero reboot!)"]
    TEST -->|"Core Image / DTS"| BOOT["3b. fastboot boot or deploy-to-device.sh<br/>(~30 seconds, TWRP fallback safe)"]
    HOT --> VERIFY["4. Verify via Physical Telemetry<br/>(dmesg, evtest, sysfs, v4l2-ctl)"]
    BOOT --> VERIFY
    VERIFY -->|"Pass"| SYNC["5. Sync repo configs, scripts & docs"]
```

Notice the key time-saving habits:
- **Out-of-tree kernel builds (`O=../linux-out`):** Keeps your Git source tree 100% clean of object files and makes `git status` / `git diff` instant.
- **Hot-swapping `.ko` modules:** When debugging a camera sensor or I2C driver built as `=m`, copying just one `20 KB` `.ko` file and running `rmmod <drv> && modprobe <drv>` tests a fix in **5 seconds** without rebooting!
- **Config fragments (`kernel-board.config.fragment`):** Store only the exact options your board adds on top of the distro base config instead of maintaining a 6,000-line monolithic `.config` diff.
- **Automated lint checks:** Add a CI script (`.github/workflows/lint.yml`) that rejects accidental commits of firmware blobs (`.mbn`, `.fw`, `.mdt`), private keys, or unique device IDs (IMEI/IMSI/MAC).

---

## 3. Worked Example

### Turning Private Bring-Up Fixes into Clean Upstream Patches

During a real bring-up project, you will discover genuine bugs in mainline Linux itself—not just in your own code! Look at three real upstream fixes discovered during ARM64 phone bring-up:

| Upstream Target | Bug Found Live | Minimal Upstream Patch | Why Upstream Maintainers Accept It |
| :--- | :--- | :--- | :--- |
| **`lk2nd`** (bootloader) | Missing board definition | 22-line Device Tree node matching `bootloader` string & GPIO keys | Isolated, follows existing board pattern, verified with `fastboot getvar` |
| **`linux-input`** (`imagis.c`) | 1) Touch coordinates stuck on IST3038H<br/>2) `s2idle` suspend NULL dereference | 1) Add `BIT(27)` burst flag + `protocol_b = true`<br/>2) Add missing `i2c_set_clientdata(i2c, ts)` in `probe()` | Small, surgical commits (1 fix per commit!), backed by `evtest` and `ramoops` stack trace |
| **`linux-media`** (`hi846.c`) | Silent `VFE sof timeout` on stream start | Reset `ret = 0` after `pm_runtime_get_if_in_use()` returns `+1` | Fixes a real return-value bug affecting every board using `hi846` |

**The Golden Rule of Upstream Commits:** Never bundle five unrelated changes into one giant `"Add board support"` commit. Split into atomic, bisectable commits:
1. One commit per bug fix (with exact symptom + `Fixes:` tag).
2. One commit per new driver + its YAML Device Tree binding schema.
3. One commit adding the board `.dts` file.

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **"Works on my phone" configuration drift** | Manual edits in `/etc/` on the phone aren't in Git | Reinstalling on a second device fails mysteriously | Drive every target-side file from one idempotent `deploy-to-device.sh` script |
| **Monolithic drivers instead of MFD** | One C file registers regulators, charger, and LEDs together | Works locally, but upstream Linux rejects multi-subsystem drivers that bypass `drivers/mfd/` | Prototype quickly in one file during bring-up, then split into MFD + child cells for upstreaming |
| **Ignoring hardware variation across units** | Assuming every unit of the same model has identical glass/sensors | OEMs multi-source camera sensors and secondhand units may have aftermarket replacement screens | Identify chips at runtime (EEPROM / WHOAMI registers) rather than hardcoding blind assumptions |

---

> **[Hardware / Hobbyist Track]**
> Ready to reproduce this entire bring-up step by step on a real `MSM8917` device (from Phase A read-only TWRP backups and `ELF64` TrustZone checks through Phase E standalone Linux installation and 30-second recovery)? Follow [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md).

---

> **[Grad / Honors Extension]**
> **Designing Upstreamable YAML Device Tree Bindings (`dt_binding_check`)**
> Modern mainline Linux rejects any new Device Tree node whose properties are not formally documented and validated with JSON Schema YAML under `Documentation/devicetree/bindings/`. Running `make dt_binding_check` and `make dtbs_check` catches typos, wrong unit suffixes (`-microvolt` vs `-millivolt`), missing required power supplies, and non-standard vendor prefixes before a maintainer ever reviews your patch series.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Continue to [Module 09: Camera Subsystems, MIPI-CSI2 & V4L2 Media Pipelines](../09-cameras-mipi-csi2-and-v4l2/lesson.md).
