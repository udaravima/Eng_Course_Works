# Real-World Case Studies

Every case study in this folder comes from a real boot failure we encountered while building custom UEFI Linux diagnostic ISOs, sanitized for open educational use.

| Case Study | Failure Signature | Root Cause | Key Takeaway |
| :--- | :--- | :--- | :--- |
| [01 — The Gzip Ramdisk Kernel Panic](./01-gzip-ramdisk-kernel-panic.md) | `RAMDISK: gzip decompressor not configured!` | Donor Linux 5.9.1 kernel was compiled without `CONFIG_RD_GZIP`, while our build script piped `cpio` through `gzip -1`. | Always boot-test custom ISOs in QEMU + OVMF with serial logging (`console=ttyS0,115200`), and never assume a donor kernel has gzip initramfs support enabled. |
