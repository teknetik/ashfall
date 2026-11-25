#!/usr/bin/env bash
# Concept crops scaled to a 1920-wide frame (x 1.1483), the size the specimen fragments are built at.
# Usage: bash tools/ref_crops.sh   (any directory)
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
c="$here/../concepts"
out="$here/specimen/ref"
mkdir -p "$out"
s="114.83%"
crop() { magick "$1" -crop "$2" +repage -filter Lanczos -resize "$s" "$out/$3"; }
c1="$c/concept-1-first-person-anchor.png"
c2a="$c/concept-2a-ocular-hud.png"
crop "$c1" 260x160+62+118 c1_mission.png
crop "$c1" 200x190+62+330 c1_vitals.png
crop "$c1" 445x115+1128+205 c1_backpack.png
crop "$c1" 420x150+1105+440 c1_weapon.png
crop "$c1" 300x140+1320+775 c1_meters.png
crop "$c1" 470x40+1120+612 c1_keyhints.png
crop "$c2a" 440x110+45+335 c2a_vitals.png
echo done
