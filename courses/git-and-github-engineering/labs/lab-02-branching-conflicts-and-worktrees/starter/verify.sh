#!/usr/bin/env bash
set -euo pipefail

ROOT="/tmp/git-course-lab-02"
REMOTE="$ROOT/remote.git"
LOCAL="$ROOT/local"
HOTFIX_WT="$ROOT/hotfix-wt"

if [ ! -d "$LOCAL/.git" ]; then
  echo "[FAIL] Playground not found. Run: bash starter/setup_lab.sh"
  exit 1
fi

PARENTS="$(git -C "$LOCAL" rev-list --parents -n 1 main | wc -w)"
if [ "$PARENTS" -lt 3 ]; then
  echo "[FAIL] Expected main HEAD to be a 2-parent merge commit (got $((PARENTS - 1)) parent)"
  exit 1
fi
echo "[PASS] Merge commit on main has 2 parents"

if grep -Eq '^(<<<<<<<|=======|>>>>>>>)' "$LOCAL/config.ini"; then
  echo "[FAIL] Conflict markers still present in config.ini"
  exit 1
fi

if ! grep -qx 'timeout=60' "$LOCAL/config.ini" || ! grep -qx 'retries=3' "$LOCAL/config.ini"; then
  echo "[FAIL] config.ini must contain timeout=60 and retries=3"
  exit 1
fi
echo "[PASS] config.ini cleanly resolved (timeout=60, retries=3, no markers)"

LOCAL_MAIN="$(git -C "$LOCAL" rev-parse main)"
REMOTE_MAIN="$(git -C "$REMOTE" rev-parse refs/heads/main)"
if [ "$LOCAL_MAIN" != "$REMOTE_MAIN" ]; then
  echo "[FAIL] origin/main does not match local main. Did you run 'git push origin main'?"
  exit 1
fi
echo "[PASS] origin/main is up to date with local main"

if ! git -C "$LOCAL" worktree list --porcelain | grep -Fq "worktree $HOTFIX_WT"; then
  echo "[FAIL] Linked worktree $HOTFIX_WT is not registered"
  exit 1
fi
echo "[PASS] Linked worktree $HOTFIX_WT is registered"

if ! git -C "$REMOTE" cat-file -e refs/heads/hotfix/banner:banner.txt 2>/dev/null; then
  echo "[FAIL] Remote branch hotfix/banner missing or does not contain banner.txt"
  exit 1
fi
echo "[PASS] Remote branch hotfix/banner contains banner.txt"

echo "ALL LAB 02 CHECKS PASSED!"
