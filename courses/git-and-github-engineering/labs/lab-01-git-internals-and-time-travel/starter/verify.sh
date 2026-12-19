#!/usr/bin/env bash
set -euo pipefail

PLAYGROUND="/tmp/git-course-lab-01"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HASH_SCRIPT="${1:-$SCRIPT_DIR/hash_blob.py}"

if [ ! -d "$PLAYGROUND/.git" ]; then
  echo "[FAIL] Playground not found at $PLAYGROUND. Run: bash starter/setup_lab.sh"
  exit 1
fi

EXPECTED_HASH="$(git -C "$PLAYGROUND" hash-object notes.txt)"
ACTUAL_HASH="$(python3 "$HASH_SCRIPT" "$PLAYGROUND/notes.txt")"

if [ "$EXPECTED_HASH" != "$ACTUAL_HASH" ]; then
  echo "[FAIL] Blob hash mismatch: expected $EXPECTED_HASH, got $ACTUAL_HASH"
  exit 1
fi
echo "[PASS] Python blob hash matches git hash-object ($ACTUAL_HASH)"

BLOB1="$(git -C "$PLAYGROUND" rev-parse HEAD:notes.txt)"
BLOB2="$(git -C "$PLAYGROUND" rev-parse HEAD:notes_copy.txt)"
if [ "$BLOB1" != "$BLOB2" ]; then
  echo "[FAIL] Expected notes.txt and notes_copy.txt to share one blob hash"
  exit 1
fi
echo "[PASS] Duplicate files share one blob hash in the tree ($BLOB1)"

if ! git -C "$PLAYGROUND" show-ref --verify --quiet refs/heads/rescued; then
  echo "[FAIL] Branch 'rescued' does not exist. Use 'git reflog' and 'git branch rescued <hash>'."
  exit 1
fi

if ! git -C "$PLAYGROUND" cat-file -e rescued:treasure.txt 2>/dev/null; then
  echo "[FAIL] Branch 'rescued' does not contain treasure.txt"
  exit 1
fi
echo "[PASS] Branch 'rescued' recovers the lost treasure.txt commit"

echo "ALL LAB 01 CHECKS PASSED!"
