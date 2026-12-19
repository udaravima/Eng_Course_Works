#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLAYGROUND="/tmp/git-course-lab-03"

rm -rf "$PLAYGROUND"
mkdir -p "$PLAYGROUND/.github/workflows"

git -C "$PLAYGROUND" init -b main >/dev/null
git -C "$PLAYGROUND" config user.name "Alex Student"
git -C "$PLAYGROUND" config user.email "student@example.com"

cp "$SCRIPT_DIR/ci-workflow.yml" "$PLAYGROUND/.github/workflows/ci.yml"
cp "$SCRIPT_DIR/pre-commit.template" "$PLAYGROUND/.git/hooks/pre-commit"
chmod +x "$PLAYGROUND/.git/hooks/pre-commit"

printf "print('hello')\n" > "$PLAYGROUND/app.py"
git -C "$PLAYGROUND" add app.py .github/workflows/ci.yml
git -C "$PLAYGROUND" commit --no-verify -m "Initial commit with starter workflow" >/dev/null

echo "Lab 03 playground ready at: $PLAYGROUND"
