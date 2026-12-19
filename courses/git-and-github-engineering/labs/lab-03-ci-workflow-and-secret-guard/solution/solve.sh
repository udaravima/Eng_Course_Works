#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(dirname "$SCRIPT_DIR")"
PLAYGROUND="/tmp/git-course-lab-03"

bash "$LAB_DIR/starter/setup_lab.sh" >/dev/null

cp "$SCRIPT_DIR/pre-commit" "$PLAYGROUND/.git/hooks/pre-commit"
chmod +x "$PLAYGROUND/.git/hooks/pre-commit"
cp "$SCRIPT_DIR/ci-workflow.yml" "$PLAYGROUND/.github/workflows/ci.yml"

bash "$LAB_DIR/starter/verify.sh"
