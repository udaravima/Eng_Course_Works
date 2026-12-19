# Check Yourself — Module 06

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
Why can't Linux simply copy `modem.mdt` from a different phone model onto your board and start the cellular modem?

<details>
<summary>Show Reference Answer</summary>

Qualcomm SoCs enforce **TrustZone PIL (Peripheral Image Loading)**. Before releasing any co-processor from reset, TrustZone (`EL3`) checks the firmware's RSA signature against the vendor's public key hash burned into the SoC's one-time-programmable fuses (and verifies hardware memory layout). Firmware signed by a different vendor or built for a different memory map fails signature verification and is rejected.

</details>

---

### Question 2 (Boundary / Trap Check)
How did Linux's **deferred probe (`-EPROBE_DEFER`)** mechanism allow the sound card to initialize automatically *95 seconds after boot* once the ADSP co-processor came online?

<details>
<summary>Show Reference Answer</summary>

When the sound card driver first probed at boot, its required audio DAI endpoints (provided by the ADSP over the APR IPC bus) did not exist yet. Returning `-EPROBE_DEFER` tells the kernel's driver core to place the device on a retry list instead of permanently failing it. Every time a new device or APR service registers later, Linux re-runs deferred probes—so the sound card bound automatically the moment `adsp` booted.

</details>

---

### Question 3 `[Grad / Honors Extension]`
Why should a boot script mount factory `modem` and `apnhlos` partitions using `PARTNAME` (or `/dev/disk/by-partlabel/`) and `-o ro` instead of hardcoding `/dev/mmcblk0p2` read-write?

<details>
<summary>Show Reference Answer</summary>

Partition numbers vary across OEMs and board revisions (hardcoding `p2` silently mounts the wrong partition or fails with `EINVAL`), whereas GPT partition labels (`modem`, `apnhlos`) identify partitions by identity. Mounting read-only (`-o ro`) ensures Linux can never corrupt the factory FAT32 filesystem or signed firmware blobs during a sudden power loss or kernel panic.

</details>
