#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
bash build_iso.sh

echo ""
echo "=== Check 1: Broken ISO must FAIL UEFI inspection ==="
if python3 inspect_iso.py out/broken-data-only.iso; then
    echo "[FAIL] Expected broken-data-only.iso to be rejected!"
    exit 1
else
    echo "[PASS] broken-data-only.iso correctly flagged as NOT UEFI-BOOTABLE."
fi

echo ""
echo "=== Check 2: Fixed ISO must PASS UEFI inspection ==="
if python3 inspect_iso.py out/fixed-uefi-bootable.iso; then
    echo "[PASS] fixed-uefi-bootable.iso verified as UEFI-BOOTABLE."
else
    echo "[FAIL] Expected fixed-uefi-bootable.iso to pass!"
    exit 1
fi

echo ""
echo "=== Check 3: Cross-check with xorriso ==="
xorriso_out="$(xorriso -indev out/fixed-uefi-bootable.iso -report_el_torito plain 2>&1)"
echo "$xorriso_out" | grep -E "Boot record|El Torito"
if echo "$xorriso_out" | grep -q "El Torito boot img :   1  UEFI  y   none"; then
    echo "[PASS] xorriso confirms UEFI no-emul-boot El Torito image."
else
    echo "[FAIL] xorriso did not report expected UEFI El Torito entry."
    exit 1
fi

# Clean up generated artifacts so the repo stays clean
rm -rf out
echo ""
echo "ALL LAB 01 CHECKS PASSED."
