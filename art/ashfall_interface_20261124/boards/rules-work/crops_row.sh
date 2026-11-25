#!/bin/bash
# Like crops.sh but places the crops side by side (for tall narrow crops). Usage: crops_row.sh LISTFILE OUTNAME
B=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards
O=$B/rules-work/crops
F=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/design/fonts/SofiaSansSemiCondensed-Regular.ttf
mkdir -p "$O/parts"
list="$1"; out="$2"
parts=()
i=0
while IFS='|' read -r label src geo scale; do
  [ -z "$label" ] && continue
  i=$((i+1))
  p="$O/parts/${out}-$i.png"
  nice magick "$B/$src" -crop "$geo" +repage -filter point -resize "$scale" \
    -background '#202020' -fill '#ffd400' -font "$F" -pointsize 13 \
    -gravity north -splice 0x40 -annotate +0+3 "$(echo "$label" | fold -w 24)" "$p"
  parts+=("$p")
done < "$list"
nice magick "${parts[@]}" -background '#101010' -gravity north +append "$O/$out.png"
identify "$O/$out.png"
