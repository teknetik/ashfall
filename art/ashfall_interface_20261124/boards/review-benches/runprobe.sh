#!/usr/bin/env bash
set -u
d=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/review-benches
tool=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/benches/tools/dumpdom.sh
mkdir -p "$d/dom"
for f in "$d"/probe/*.html; do
  b=$(basename "$f" .html)
  bash "$tool" "$f" > "$d/dom/$b.html" 2>/dev/null
  echo "$b $(wc -c < "$d/dom/$b.html")"
done
