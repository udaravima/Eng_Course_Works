#!/usr/bin/env bash
set -euo pipefail

PLAYGROUND="/tmp/git-course-lab-01"
rm -rf "$PLAYGROUND"
mkdir -p "$PLAYGROUND"

git -C "$PLAYGROUND" init -b main >/dev/null
git -C "$PLAYGROUND" config user.name "Alex Student"
git -C "$PLAYGROUND" config user.email "student@example.com"

printf "Git stores snapshots, not diffs.\n" > "$PLAYGROUND/notes.txt"
printf "Git stores snapshots, not diffs.\n" > "$PLAYGROUND/notes_copy.txt"
git -C "$PLAYGROUND" add notes.txt notes_copy.txt
git -C "$PLAYGROUND" commit -m "Initial commit with duplicate notes" >/dev/null

printf "Treasure coordinates: 42, 7\n" > "$PLAYGROUND/treasure.txt"
git -C "$PLAYGROUND" add treasure.txt
git -C "$PLAYGROUND" commit -m "Add secret treasure note" >/dev/null

echo "Lab 01 playground ready at: $PLAYGROUND"
echo "Commits created:"
git -C "$PLAYGROUND" log --oneline
