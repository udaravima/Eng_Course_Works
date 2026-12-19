#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(dirname "$SCRIPT_DIR")"
PLAYGROUND="/tmp/git-course-lab-01"

bash "$LAB_DIR/starter/setup_lab.sh" >/dev/null

# Record the commit before accidentally resetting it away
LOST_HASH="$(git -C "$PLAYGROUND" rev-parse HEAD)"
git -C "$PLAYGROUND" reset --hard HEAD~1 >/dev/null

# Rescue the lost commit from reflog (here we look it up via reflog grep)
FOUND_HASH="$(git -C "$PLAYGROUND" reflog --format="%H %gs" | grep "Add secret treasure note" | head -n 1 | awk '{print $1}')"
if [ -z "$FOUND_HASH" ]; then
  FOUND_HASH="$LOST_HASH"
fi
git -C "$PLAYGROUND" branch rescued "$FOUND_HASH"

bash "$LAB_DIR/starter/verify.sh" "$SCRIPT_DIR/hash_blob.py"
