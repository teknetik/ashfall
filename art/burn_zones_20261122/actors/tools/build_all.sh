#!/usr/bin/env bash
# Everything after the bakes: build_all.sh [meshes|clips|check]...   (default: all three). Numpy only, about 3 minutes.
# The stages can be run one per shell call.
set -eu
cd "$(dirname "$0")/.."
R="$HOME/.local/state/ward-programme/heavy.sh uv run --offline --with numpy --with pillow python -B"
for s in ${@:-meshes clips check}; do
  case $s in
    meshes) $R tools/hound_mesh.py; $R tools/scav_mesh.py ;;
    clips)  $R tools/hound_clips.py > build/hound_clips.log; $R tools/scav_clips.py > build/scav_clips.log ;;
    check)  $R tools/check.py ;;
    *) echo "unknown stage $s"; exit 2 ;;
  esac
done
