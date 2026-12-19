#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(dirname "$SCRIPT_DIR")"
ROOT="/tmp/git-course-lab-02"
LOCAL="$ROOT/local"
HOTFIX_WT="$ROOT/hotfix-wt"

bash "$LAB_DIR/starter/setup_lab.sh" >/dev/null

# Trigger the expected 3-way merge conflict, then resolve cleanly
git -C "$LOCAL" merge feat/increase-timeout >/dev/null 2>&1 || true
cat > "$LOCAL/config.ini" <<'EOF'
timeout=60
retries=3
EOF
git -C "$LOCAL" add config.ini
git -C "$LOCAL" commit -m "Merge feat/increase-timeout: keep timeout=60 and retries=3" >/dev/null
git -C "$LOCAL" push origin main >/dev/null 2>&1

# Create parallel worktree and ship hotfix/banner
git -C "$LOCAL" worktree add "$HOTFIX_WT" -b hotfix/banner origin/main >/dev/null 2>&1
printf "Welcome to Lab 02\n" > "$HOTFIX_WT/banner.txt"
git -C "$HOTFIX_WT" add banner.txt
git -C "$HOTFIX_WT" commit -m "Add welcome banner" >/dev/null
git -C "$HOTFIX_WT" push -u origin hotfix/banner >/dev/null 2>&1

bash "$LAB_DIR/starter/verify.sh"
