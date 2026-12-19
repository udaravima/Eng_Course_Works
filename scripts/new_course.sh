#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
    echo "Usage: $0 <course-slug> \"<Course Title>\"" >&2
    echo "Example: $0 linux-ipc-and-event-loops \"Linux IPC and Event Loops\"" >&2
    exit 1
fi

SLUG="$1"
TITLE="$2"

if [[ ! "$SLUG" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
    echo "Error: course-slug must be lowercase alphanumeric with hyphens (got: '$SLUG')." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TEMPLATE_DIR="$REPO_ROOT/templates/course-template"
TARGET_DIR="$REPO_ROOT/courses/$SLUG"

if [[ ! -d "$TEMPLATE_DIR" ]]; then
    echo "Error: template directory not found at $TEMPLATE_DIR" >&2
    exit 1
fi

if [[ -e "$TARGET_DIR" ]]; then
    echo "Error: course directory already exists: $TARGET_DIR" >&2
    exit 1
fi

TODAY="$(date +%Y-%m-%d)"

cp -R "$TEMPLATE_DIR" "$TARGET_DIR"

# Replace template placeholders safely using python3 (avoids sed delimiter/escaping issues)
python3 - "$TARGET_DIR" "$SLUG" "$TITLE" "$TODAY" <<'PY'
import pathlib
import sys

target_dir = pathlib.Path(sys.argv[1])
slug = sys.argv[2]
title = sys.argv[3]
today = sys.argv[4]

for pattern in ("*.md", "*.json"):
    for path in target_dir.rglob(pattern):
        text = path.read_text(encoding="utf-8")
        updated = (
            text.replace("{{COURSE_TITLE}}", title)
            .replace("{{COURSE_SLUG}}", slug)
            .replace("{{DATE}}", today)
        )
        if updated != text:
            path.write_text(updated, encoding="utf-8")
PY

echo "Created course scaffold: courses/$SLUG"
echo "Next steps:"
echo "  1. Fill in courses/$SLUG/course.json (track, icon, tagline, status, tags)"
echo "  2. Fill in courses/$SLUG/README.md, setup/README.md, and reference/ blueprints"
echo "  3. Author modules, runnable labs (starter/ + solution/ + Tinker & Explore), and case studies"
echo "  4. Validate metadata with: python3 scripts/build_index.py --validate-only"
echo "     (Do NOT edit root README.md or CATALOG.md on a course branch; GitHub Actions updates them on merge.)"
echo "  5. Commit on course/$SLUG, push to origin, and open a Pull Request into master (keep branch)"
