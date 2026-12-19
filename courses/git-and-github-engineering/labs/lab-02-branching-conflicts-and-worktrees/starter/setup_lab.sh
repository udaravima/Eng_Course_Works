#!/usr/bin/env bash
set -euo pipefail

ROOT="/tmp/git-course-lab-02"
REMOTE="$ROOT/remote.git"
LOCAL="$ROOT/local"

rm -rf "$ROOT"
mkdir -p "$ROOT"

git init --bare -b main "$REMOTE" >/dev/null
git clone "$REMOTE" "$LOCAL" >/dev/null 2>&1

git -C "$LOCAL" config user.name "Alex Student"
git -C "$LOCAL" config user.email "student@example.com"

cat > "$LOCAL/config.ini" <<'EOF'
timeout=30
retries=2
EOF
git -C "$LOCAL" add config.ini
git -C "$LOCAL" commit -m "Initial config (timeout=30, retries=2)" >/dev/null
git -C "$LOCAL" push -u origin main >/dev/null 2>&1

# Feature branch updates timeout to 60
git -C "$LOCAL" switch -c feat/increase-timeout >/dev/null
cat > "$LOCAL/config.ini" <<'EOF'
timeout=60
retries=2
EOF
git -C "$LOCAL" add config.ini
git -C "$LOCAL" commit -m "Increase timeout to 60s for slow networks" >/dev/null

# Meanwhile main updates timeout to 45 and retries to 3 (creates a real 3-way conflict!)
git -C "$LOCAL" switch main >/dev/null
cat > "$LOCAL/config.ini" <<'EOF'
timeout=45
retries=3
EOF
git -C "$LOCAL" add config.ini
git -C "$LOCAL" commit -m "Tune timeout to 45s and retries to 3" >/dev/null
git -C "$LOCAL" push origin main >/dev/null 2>&1

echo "Lab 02 playground ready:"
echo "  Simulated GitHub remote: $REMOTE"
echo "  Your local clone:        $LOCAL"
