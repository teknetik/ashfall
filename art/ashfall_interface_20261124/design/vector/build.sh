#!/usr/bin/env bash
# Rebuild the vector kit and its previews. Run from anywhere.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here"
python3 wordmark.py
python3 build_icons.py
python3 build_sheet.py
python3 overlay.py
chromium --headless=new --hide-scrollbars --window-size=1664,4600 --screenshot="$here/sheet.png" "file://$here/sheet.html" 2>/dev/null
chromium --headless=new --hide-scrollbars --window-size=1800,520 --screenshot="$here/wordmark_overlay.png" "file://$here/wordmark_overlay.html" 2>/dev/null
echo built
