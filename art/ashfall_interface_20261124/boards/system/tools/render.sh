#!/usr/bin/env bash
# Renders boards (all, or the names given) through boards/tools/shoot.sh (CPU, one at a time behind the shared lock).
# With no names it also removes PNGs whose board no longer exists. s720-* boards go to png720/ at 1280 x 720 (the
# 1920 x 1080 panel scaled as CityPanel's scaler does), the rest to png/ at 1920 x 1080.
# Usage: render.sh [NAME ...]     (NAME without .html)
set -euo pipefail
area=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system
shoot=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/tools/shoot.sh
mkdir -p "$area/png" "$area/png720"
if [ "$#" -eq 0 ]; then
  for p in "$area"/png/*.png; do
    n=$(basename "$p" .png)
    [ -f "$area/html/$n.html" ] || rm -f "$p"
  done
  set -- $(cd "$area/html" && ls *.html | sed 's/\.html$//')
fi
for name in "$@"; do
  case "$name" in
    s720-*)
      bash "$shoot" "$area/html/$name.html" "$area/png720/$name-1080.png" 1920 1080
      magick "$area/png720/$name-1080.png" -resize 1280x720 "$area/png720/$name.png"
      rm -f "$area/png720/$name-1080.png" ;;
    *)
      bash "$shoot" "$area/html/$name.html" "$area/png/$name.png" 1920 1080 ;;
  esac
done
