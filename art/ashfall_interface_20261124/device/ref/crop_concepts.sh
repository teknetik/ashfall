#!/usr/bin/env bash
# Crops of the Anchor device from the two concept images, enlarged for study.
set -eu
C=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/concepts
O=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/device/ref
# concept 1: the module on the forearm, first person
magick "$C/concept-1-first-person-anchor.png" -crop 420x260+790+560 +repage -filter Lanczos -resize 400% "$O/c1_device_x4.png"
# concept 1: whole forearm with cuff and glove
magick "$C/concept-1-first-person-anchor.png" -crop 900x330+330+590 +repage -filter Lanczos -resize 200% "$O/c1_forearm_x2.png"
# concept 1: cuff detail (orange stripe, cross straps)
magick "$C/concept-1-first-person-anchor.png" -crop 420x300+480+600 +repage -filter Lanczos -resize 400% "$O/c1_cuff_x4.png"
# concept 2b: the device and strap links
magick "$C/concept-2b-anchor-device.png" -crop 330x330+130+130 +repage -filter Lanczos -resize 400% "$O/c2b_device_x4.png"
# concept 2b: arm, wider
magick "$C/concept-2b-anchor-device.png" -crop 520x486+0+0 +repage -filter Lanczos -resize 250% "$O/c2b_arm_x2.png"
# concept 2a: third-person view (does the character wear the device?)
magick "$C/concept-2a-ocular-hud.png" -crop 500x452+560+0 +repage -filter Lanczos -resize 250% "$O/c2a_character_x2.png"
echo done
