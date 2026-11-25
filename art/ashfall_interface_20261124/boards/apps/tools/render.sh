#!/usr/bin/env bash
# Render apps boards through the shared shoot.sh (one headless render at a time, behind its lock). Sizes come from
# html/boards.txt (written by build_boards.py): workspace boards 870 x 563 (the Anchor panel's fixed logical size),
# in-context and first-start boards 1920 x 1080. Boards named check-* go to png/check/.
# Usage: render.sh [--check] [name ...]   (no names: every board). --check renders html/check/NAME.html (red outlines
# and the problem list) to png/check/NAME-check.png.
set -euo pipefail
A=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps
S=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/tools/shoot.sh
check=0
if [ "${1:-}" = "--check" ]; then check=1; shift; fi
want=" $* "
mkdir -p "$A/png/check"
while read -r n w h; do
  if [ $# -gt 0 ] && [[ "$want" != *" $n "* ]]; then continue; fi
  if [ $check -eq 1 ]; then
    "$S" "$A/html/check/$n.html" "$A/png/check/$n-check.png" "$w" "$h"
  else
    case "$n" in
      check-*) "$S" "$A/html/$n.html" "$A/png/check/$n.png" "$w" "$h" ;;
      *) "$S" "$A/html/$n.html" "$A/png/$n.png" "$w" "$h" ;;
    esac
  fi
done < "$A/html/boards.txt"
