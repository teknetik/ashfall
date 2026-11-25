#!/usr/bin/env bash
# Contact sheets of the apps boards, round 3 (at most 3840 px wide, 8-bit, each under 25 MB).
# sheet-1: Map and Journal (870 x 563 workspace boards). sheet-2: Assistant, first start, in context (1920 x 1080 boards
# scaled to 870 wide).
set -euo pipefail
A=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps
P=$A/png
FONT=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/design/fonts/SofiaSansSemiCondensed-Medium.ttf
cd "$P"
magick montage -background '#020809' -fill '#CFFBFF' -font "$FONT" -pointsize 22 \
  -label 'MAP 1 · Outer Berms, mission tracked, sheet focused, notice line' map-1-berms-tracked.png \
  -label 'MAP 2 · the Ward, Home chosen in PLACES (keyboard focus, kept in view)' map-2-ward-place-focus.png \
  -label 'MAP 3 · whole sheet (F), nothing tracked (empty), late game' map-3-whole-untracked.png \
  -label 'MAP 4 · Larger Text, machine area, cross; two labels on knockout plates' map-4-larger-longest.png \
  -label 'JOURNAL 1 · missions, order tracked automatically' journal-1-missions.png \
  -label 'JOURNAL 2 · pinned: Track unavailable, keyboard focus, notice' journal-2-pinned-focus.png \
  -label 'JOURNAL 3 · Ward notes, footer for this page' journal-3-ward-notes.png \
  -label 'JOURNAL 4 · new game (fewest missions)' journal-4-new-game.png \
  -label 'JOURNAL 5 · Larger Text, a late save (order 11 of 13), longest strings' journal-5-larger-longest.png \
  -label 'JOURNAL 6 · a completed mission: COMPLETE, no NOW, no Track' journal-6-completed.png \
  -tile 4x -geometry 870x563+24+22 -depth 8 "$A/sheet-1.png"
mkdir -p check
for n in ctx-map-day ctx-map-night ctx-journal-day ctx-journal-night ctx-assistant-day ctx-assistant-night boot-1-early boot-2-complete boot-3-reduced-larger; do
  magick "$n.png" -filter Triangle -resize 870x "check/$n-sheet.png"
done
magick check/check-boot-2-over-1300.png -filter Triangle -resize 870x check/check-boot-2-over-1300-sheet.png
magick montage -background '#020809' -fill '#CFFBFF' -font "$FONT" -pointsize 22 \
  -label 'ASSISTANT 1 · schematic page and an answer' assistant-1-schematic-answer.png \
  -label 'ASSISTANT 2 · index, typing in the address (focus)' assistant-2-index-typing.png \
  -label 'ASSISTANT 3 · search: kinds, a sealed page focused' assistant-3-search.png \
  -label 'ASSISTANT 4 · sealed page, no answer (question focused)' assistant-4-sealed-nothing.png \
  -label 'ASSISTANT 5 · Larger Text, longest strings' assistant-5-larger-longest.png \
  -label 'ASSISTANT 6 · a search with no hits' assistant-6-search-nothing.png \
  -label 'FIRST START 1 · 17:00 spawn, 1.2 s, three lines' check/boot-1-early-sheet.png \
  -label 'FIRST START 2 · 17:00 spawn, complete (board notes: HUD stages)' check/boot-2-complete-sheet.png \
  -label 'FIRST START 3 · Reduced Motion, Larger Text' check/boot-3-reduced-larger-sheet.png \
  -label 'FIRST START 2 over a bright 13:00 frame (check)' check/check-boot-2-over-1300-sheet.png \
  -label 'IN CONTEXT · Map, 13:00 (SHOT-v2 corners, frame shot2)' check/ctx-map-day-sheet.png \
  -label 'IN CONTEXT · Map, 20:30' check/ctx-map-night-sheet.png \
  -label 'IN CONTEXT · Journal, 13:00' check/ctx-journal-day-sheet.png \
  -label 'IN CONTEXT · Journal, 20:30' check/ctx-journal-night-sheet.png \
  -label 'IN CONTEXT · Assistant, 13:00' check/ctx-assistant-day-sheet.png \
  -label 'IN CONTEXT · Assistant, 20:30' check/ctx-assistant-night-sheet.png \
  -tile 4x -geometry 870x563+24+22 -depth 8 "$A/sheet-2.png"
identify "$A/sheet-1.png" "$A/sheet-2.png"
ls -la "$A/sheet-1.png" "$A/sheet-2.png"
