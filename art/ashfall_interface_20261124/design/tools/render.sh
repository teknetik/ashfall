#!/usr/bin/env bash
# Regenerate tokens.css / Tokens.uss, fill the specimen and screenshot it with headless Chromium.
# Usage: bash tools/render.sh [height]   -> specimen/specimen.png (1920 wide)
set -euo pipefail
d="$(cd "$(dirname "$0")/.." && pwd)"
h="${1:-2700}"
python3 -I "$d/tools/gen_tokens.py"
python3 -I "$d/tools/build_specimen.py"
chromium --headless=new --hide-scrollbars --force-device-scale-factor=1 --window-size=1920,"$h" \
  --screenshot="$d/specimen/specimen.png" "file://$d/specimen/specimen.html" 2>/dev/null
echo "wrote $d/specimen/specimen.png"
