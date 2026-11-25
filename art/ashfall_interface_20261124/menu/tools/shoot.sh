#!/usr/bin/env bash
# Screenshot every board state with headless Chromium.
set -u
MENU="$(cd "$(dirname "$0")/.." && pwd)"
URL="file://$MENU/board.html"
shoot() { # out size query
  local out="$1" size="$2" q="$3"
  chromium --headless=new --hide-scrollbars --allow-file-access-from-files --window-size="$size" \
    --screenshot="$MENU/$out" "$URL?$q" >/dev/null 2>&1
  echo "$out"
}
shoot board.png 1920,1080 "state=main"
shoot board-720.png 1280,720 "state=main&size=small"
shoot board-nosave.png 1920,1080 "state=nosave"
shoot board-confirm.png 1920,1080 "state=confirm"
shoot board-confirm-720.png 1280,720 "state=confirm&size=small"
shoot board-settings.png 1920,1080 "state=settings"
shoot board-disabled.png 1920,1080 "state=disabled"
shoot board-nosave-720.png 1280,720 "state=nosave&size=small"
