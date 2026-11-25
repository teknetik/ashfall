#!/usr/bin/env bash
# Render review.html (96 px icons) to review.png. Working aid, not a deliverable.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here"
python3 build_icons.py >/dev/null
python3 review.py
chromium --headless=new --hide-scrollbars --window-size=1400,1440 --screenshot="$here/ref/review.png" "file://$here/review.html" 2>/dev/null
echo shot
