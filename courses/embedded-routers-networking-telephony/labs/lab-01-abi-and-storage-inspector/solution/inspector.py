"""Lab 01 Solution: Embedded ABI, MTD Flash & ALSA Identity Inspector."""

IOC_READ = 2
IOC_WRITE = 1
IOC_RW = IOC_READ | IOC_WRITE  # 3


def encode_iowr(ioc_type: int, nr: int, struct_size: int) -> int:
    """Encode a Linux _IOWR(type, nr, size) 32-bit ioctl request number."""
    return (
        ((IOC_RW & 0x3) << 30)
        | ((struct_size & 0x3FFF) << 16)
        | ((ioc_type & 0xFF) << 8)
        | (nr & 0xFF)
    )


def check_kernel44_abi(ioc_type: int, nr: int, userspace_size: int, kernel_size: int) -> tuple[bool, str]:
    """Compare userspace and kernel _IOWR command numbers."""
    u_cmd = encode_iowr(ioc_type, nr, userspace_size)
    k_cmd = encode_iowr(ioc_type, nr, kernel_size)
    if u_cmd == k_cmd:
        return True, "OK"
    return (
        False,
        f"ENOTTY: userspace ioctl 0x{u_cmd:08x} (size={userspace_size}) "
        f"!= kernel 0x{k_cmd:08x} (size={kernel_size})",
    )


def validate_mtd_layout(partitions: list[dict], erase_size: int) -> list[str]:
    """Validate non-container MTD partitions for alignment and overlaps."""
    errors: list[str] = []
    leaf = [p for p in partitions if not p.get("is_container", False)]
    for p in leaf:
        if p["offset"] % erase_size != 0 or p["size"] % erase_size != 0:
            errors.append(
                f"Partition '{p['name']}' is not aligned to erase_size={erase_size}"
            )
    leaf.sort(key=lambda p: p["offset"])
    for prev, curr in zip(leaf, leaf[1:]):
        prev_end = prev["offset"] + prev["size"]
        if prev_end > curr["offset"]:
            errors.append(
                f"Partition overlap: '{prev['name']}' ends at 0x{prev_end:x}, "
                f"'{curr['name']}' starts at 0x{curr['offset']:x}"
            )
    return errors


def find_alsa_card_by_id(card_id_map: dict[int, str], target_id: str) -> int:
    """Return the card index whose trimmed ID equals target_id, or -1 if not found."""
    for idx in sorted(card_id_map):
        if card_id_map[idx].strip() == target_id:
            return idx
    return -1
