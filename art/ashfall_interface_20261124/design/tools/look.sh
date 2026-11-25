#!/usr/bin/env bash
# Crop a region of a concept image and enlarge it for inspection.
# usage: look.sh <concept: 1|2a|2b|2> <x> <y> <w> <h> <scale percent> <out name>
# Output goes to design/type-match/_look/<out name>.png (scratch, not kept in git).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
design="$(dirname "$here")"
concepts="$(dirname "$design")/concepts"
case "$1" in
  1)  src="$concepts/concept-1-first-person-anchor.png" ;;
  2)  src="$concepts/concept-2-ocular-hud-and-device.png" ;;
  2a) src="$concepts/concept-2a-ocular-hud.png" ;;
  2b) src="$concepts/concept-2b-anchor-device.png" ;;
  *)  echo "unknown concept $1" >&2; exit 2 ;;
esac
out="$design/type-match/_look"
mkdir -p "$out"
magick "$src" -crop "${4}x${5}+${2}+${3}" +repage -filter Lanczos -resize "${6}%" "$out/$7.png"
echo "$out/$7.png"
