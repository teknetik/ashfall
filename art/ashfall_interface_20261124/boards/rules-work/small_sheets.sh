#!/bin/bash
# Downscale each family's two contact sheets to 1600 px wide (8-bit) for a first look.
B=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards
O=$B/rules-work/sheets
mkdir -p "$O"
for f in apps conversation trade benches system; do
  for n in 1 2; do
    nice magick "$B/$f/sheet-$n.png" -depth 8 -resize 1600x "$O/$f-$n.png"
  done
done
ls -la "$O"
