#!/usr/bin/env bash
# Enlarged crops of the concept images, used as drawing references for the vector kit.
# Usage: bash ref/make_crops.sh   (from design/vector)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
c="$here/../../../concepts"
c1="$c/concept-1-first-person-anchor.png"
c2a="$c/concept-2a-ocular-hud.png"
c2b="$c/concept-2b-anchor-device.png"

crop() { # src WxH+X+Y scale out
  magick "$1" -crop "$2" +repage -filter Lanczos -resize "$3" "$here/$4"
}

# wordmark (concept 1, top left)
crop "$c1" 360x70+75+8 500% c1_wordmark_x5.png
# wordmark, concept 2a and 2b (thin variants, for comparison only)
crop "$c2a" 300x50+50+5 500% c2a_wordmark_x5.png
crop "$c2b" 220x40+460+22 600% c2b_wordmark_x6.png

# concept 1: tab bar
crop "$c1" 680x80+880+135 300% c1_tabs_x3.png
# concept 1: vitals left
crop "$c1" 190x190+65+330 500% c1_vitals_left_x5.png
# concept 1: meters right bottom
crop "$c1" 290x150+1320+770 400% c1_meters_right_x4.png
# concept 1: key hints
crop "$c1" 480x50+1050+600 400% c1_keyhints_x4.png
# concept 1: lattice link brain + status
crop "$c1" 420x80+1220+5 400% c1_link_x4.png
# concept 1: mission block
crop "$c1" 260x160+65+120 400% c1_mission_x4.png
# concept 1: implant notice
crop "$c1" 270x90+1395+675 400% c1_notice_x4.png
# concept 1: backpack header + weight icon + mod slots
crop "$c1" 440x60+1130+205 400% c1_backpack_header_x4.png
crop "$c1" 300x60+1105+555 500% c1_modslots_x5.png
# concept 1: body slot tiles
crop "$c1" 270x300+855+215 400% c1_bodyslots_x4.png
# concept 1: minimap
crop "$c1" 200x220+60+540 400% c1_minimap_x4.png

# concept 2a: mission, threats, vitals, scan, resources, weapon, time
crop "$c2a" 280x90+40+85 500% c2a_title_mission_x5.png
crop "$c2a" 240x150+45+135 500% c2a_mission_threats_x5.png
crop "$c2a" 440x110+45+335 400% c2a_vitals_x4.png
crop "$c2a" 280x120+1360+75 400% c2a_scan_x4.png
crop "$c2a" 260x110+1380+205 500% c2a_resources_x5.png
crop "$c2a" 250x60+1390+8 600% c2a_time_x6.png
crop "$c2a" 380x90+1260+340 400% c2a_weapon_x4.png
crop "$c2a" 200x120+770+185 500% c2a_reticle_x5.png
crop "$c2a" 480x60+600+5 400% c2a_compass_x4.png

# concept 2b: top tabs, category list, footer, device label
crop "$c2b" 880x50+700+20 300% c2b_tabs_x3.png
crop "$c2b" 180x310+440+80 400% c2b_categories_x4.png
crop "$c2b" 1180x50+440+390 250% c2b_footer_x2.png
crop "$c2b" 200x60+35+18 600% c2b_label_x6.png
crop "$c2b" 330x130+1290+70 400% c2b_item_x4.png
crop "$c2b" 150x80+1480+270 600% c2b_modslots_x6.png
echo done
