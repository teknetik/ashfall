#!/bin/bash
# Enlarged crops for the shared-rules comparison. Usage: crops.sh LISTFILE OUTNAME
# LISTFILE lines: label|family/png/board.png|WxH+X+Y|scale%
B=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards
O=$B/rules-work/crops
mkdir -p "$O/parts"
list="$1"; out="$2"
parts=()
i=0
while IFS='|' read -r label src geo scale; do
  [ -z "$label" ] && continue
  case "$label" in \#*) continue;; esac
  i=$((i+1))
  p="$O/parts/${out}-$i.png"
  nice magick "$B/$src" -crop "$geo" +repage -filter point -resize "$scale" \
    -background '#202020' -fill '#ffd400' -font /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/design/fonts/SofiaSansSemiCondensed-Regular.ttf -pointsize 18 \
    -gravity north -splice 0x26 -annotate +0+3 "$label" "$p"
  parts+=("$p")
done < "$list"
nice magick "${parts[@]}" -background '#101010' -gravity west -append "$O/$out.png"
identify "$O/$out.png"
