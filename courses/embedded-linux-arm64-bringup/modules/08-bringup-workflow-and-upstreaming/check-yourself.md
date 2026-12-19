# Check Yourself — Module 08

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
Why do kernel developers prefer building peripheral drivers (like a camera sensor or touchscreen) as loadable modules (`=m`) once the system boots from eMMC, even though they used `=y` during early initramfs bring-up?

<details>
<summary>Show Reference Answer</summary>

With `=m`, changing one line in a driver lets you recompile just that `.ko` file, copy it to the device, and reload it live (`rmmod` + `modprobe`) in ~5 seconds without rebooting the board or flashing `/boot/vmlinuz`. It also lets the kernel defer probing until userspace firmware files are available.

</details>

---

### Question 2 (Boundary / Trap Check)
Why do upstream Linux maintainers reject a single huge commit that adds a board `.dts`, fixes a touchscreen crash, and adds a new camera driver all at once?

<details>
<summary>Show Reference Answer</summary>

Different Linux subsystems (`linux-input`, `linux-media`, `linux-arm-msm`) have different maintainers, and bugs in one change would block reverting or bisecting (`git bisect`) the others. Splitting work into small, atomic commits (one bug fix per commit, separate binding + driver + DTS commits) allows each maintainer to review, test, and backport fixes cleanly.

</details>

---

### Question 3 `[Grad / Honors Extension]`
What is the purpose of maintaining a small `kernel-board.config.fragment` and running `olddefconfig` rather than tracking an entire 6,000-line `.config` file in Git?

<details>
<summary>Show Reference Answer</summary>

A full `.config` changes hundreds of unrelated lines on every minor kernel release, creating massive merge conflicts and hiding which options your board actually needs. A minimal config fragment explicitly documents only the board's intentional deltas (e.g., `CONFIG_VIDEO_HI846=m`, `CONFIG_INPUT_IMAGIS=y`) and cleanly merges onto newer upstream base configs.

</details>
