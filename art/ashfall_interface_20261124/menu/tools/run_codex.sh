#!/usr/bin/env bash
# Usage: run_codex.sh NAME [extra reference image ...]
# Generates gen/NAME.png from gen/prompt-NAME.txt with the three style/world references (plus any extra ones first).
# Every call is appended to gen/generations.log (time, name, references).
set -u
MENU="$(cd "$(dirname "$0")/.." && pwd)"
GEN="$MENU/gen"
NAME="$1"; shift
REFS=()
for extra in "$@"; do REFS+=(-i "$extra"); done
if [ "${NO_STYLE_REFS:-0}" != "1" ]; then
  REFS+=(-i "$MENU/ref/ref-concept1-world.png" -i "$MENU/ref/ref-concept2-world.png" -i "$MENU/ref/ref-game-hill-dusk.png")
fi
cd "$GEN"
echo "$(date -Is) $NAME refs: ${REFS[*]}" >> "$GEN/generations.log"
codex exec --skip-git-repo-check -s workspace-write --json "${REFS[@]}" < "$GEN/prompt-$NAME.txt" > "$GEN/log-$NAME.jsonl" 2>&1
status=$?
echo "$(date -Is) $NAME exit $status" >> "$GEN/generations.log"
ls -la "$GEN/$NAME.png" 2>/dev/null || { echo "no image for $NAME"; grep -o '"[^"]*401[^"]*"' "$GEN/log-$NAME.jsonl" | head -3; tail -c 600 "$GEN/log-$NAME.jsonl"; }
exit $status
