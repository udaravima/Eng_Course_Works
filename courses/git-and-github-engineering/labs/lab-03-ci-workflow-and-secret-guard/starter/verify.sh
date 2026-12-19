#!/usr/bin/env bash
set -euo pipefail

PLAYGROUND="/tmp/git-course-lab-03"
HOOK="$PLAYGROUND/.git/hooks/pre-commit"
WORKFLOW="$PLAYGROUND/.github/workflows/ci.yml"

if [ ! -d "$PLAYGROUND/.git" ]; then
  echo "[FAIL] Playground not found at $PLAYGROUND. Run: bash starter/setup_lab.sh"
  exit 1
fi

if [ ! -x "$HOOK" ]; then
  echo "[FAIL] Hook $HOOK does not exist or is not executable"
  exit 1
fi

# 1. Must block API_KEY=
printf "API_KEY=demo_placeholder_123\n" > "$PLAYGROUND/.test_leak.env"
git -C "$PLAYGROUND" add .test_leak.env
if git -C "$PLAYGROUND" commit -m "Test leak 1" >/dev/null 2>&1; then
  echo "[FAIL] pre-commit hook allowed an API_KEY= commit!"
  exit 1
fi
git -C "$PLAYGROUND" restore --staged .test_leak.env
rm -f "$PLAYGROUND/.test_leak.env"
echo "[PASS] pre-commit hook blocked staged API_KEY= leak"

# 2. Must block /home/ path
printf "data_dir = /home/exampleuser/data\n" > "$PLAYGROUND/.test_path.txt"
git -C "$PLAYGROUND" add .test_path.txt
if git -C "$PLAYGROUND" commit -m "Test leak 2" >/dev/null 2>&1; then
  echo "[FAIL] pre-commit hook allowed a /home/ path commit!"
  exit 1
fi
git -C "$PLAYGROUND" restore --staged .test_path.txt
rm -f "$PLAYGROUND/.test_path.txt"
echo "[PASS] pre-commit hook blocked staged /home/ path leak"

# 3. Must allow clean commit
printf "Clean documentation line.\n" > "$PLAYGROUND/clean_notes.txt"
git -C "$PLAYGROUND" add clean_notes.txt
if ! git -C "$PLAYGROUND" commit -m "Add clean notes" >/dev/null 2>&1; then
  echo "[FAIL] pre-commit hook blocked a clean commit!"
  exit 1
fi
echo "[PASS] pre-commit hook allowed clean commit"

# 4. Validate hardened ci.yml structure
python3 - "$WORKFLOW" <<'PY'
import pathlib, re, sys

text = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
if not re.search(r"(?m)^permissions:\s*$", text) or not re.search(r"(?m)^\s+contents:\s*read\s*$", text):
    print("[FAIL] ci.yml must define least-privilege 'permissions:' with 'contents: read'")
    sys.exit(1)
print("[PASS] ci.yml defines least-privilege permissions (contents: read)")

if "pull_request:" not in text or "actions/checkout@v4" not in text:
    print("[FAIL] ci.yml must trigger on 'pull_request:' and include 'actions/checkout@v4'")
    sys.exit(1)
print("[PASS] ci.yml triggers on pull_request and checks out the repo")
PY

echo "ALL LAB 03 CHECKS PASSED!"
