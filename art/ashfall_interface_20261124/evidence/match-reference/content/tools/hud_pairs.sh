#!/bin/bash
# Region pairs: concept (x1.1483 to 1080p) beside our frame (1080p), both x2.
set -e
S=/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/content
C=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/concepts
N=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native
O=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/content
mkdir -p "$O"
P="uv run --offline --with pillow python $S/pair.py"
C2=$C/concept-2a-ocular-hud.png
C1=$C/concept-1-first-person-anchor.png
PLAY=$N/tune4/run/1300-play.png
NIGHT=$N/tune4/run/2030-play.png
ARMED=$N/ccheck2/run/1300-14-pistol-drawn.png
DEV=$N/tune4/run/1300-k97rim684.png
$P $O/hud-01-mark.png 2 $C2 0,0,350,130 1.1483 $PLAY 0,0,402,150 "concept 2 (x1.148)" "ours 13:00 play"
$P $O/hud-02-compass.png 1.5 $C2 580,0,1090,80 1.1483 $PLAY 600,0,1320,100 "concept 2 (x1.148)" "ours 13:00 play"
$P $O/hud-03-status.png 2 $C2 1380,0,1672,70 1.1483 $PLAY 1580,0,1920,90 "concept 2 (x1.148)" "ours 13:00 play"
$P $O/hud-04-mission.png 2 $C2 40,130,330,232 1.1483 $PLAY 10,90,500,320 "concept 2 (x1.148), y as at top" "ours 13:00 play"
$P $O/hud-05-vitals.png 2 $C2 40,330,510,440 1.1483 $PLAY 40,370,420,480 "concept 2 (x1.148), y +561 bottom-anchored" "ours 13:00 play"
$P $O/hud-06-scan.png 1.5 $C2 1350,75,1640,325 1.1483 $PLAY 1500,280,1900,560 "concept 2 scan + resources" "ours notice column"
$P $O/hud-07-weapon.png 2 $C2 1250,340,1630,440 1.1483 $ARMED 1400,740,1890,900 "concept 2 weapon" "ours pistol drawn"
$P $O/hud-08-status-tab.png 1.5 $C2 590,395,1085,445 1.1483 $PLAY 590,960,1330,1080 "concept 2 status tab" "ours bottom centre"
$P $O/hud-09-reticle.png 3 $C2 780,195,890,290 1.1483 $ARMED 890,480,1030,600 "concept 2 reticle" "ours armed reticle"
$P $O/hud-10-left-edge.png 1 $C2 0,0,90,452 1.1483 $PLAY 0,0,120,1080 "concept 2 left edge" "ours left edge"
$P $O/hud-11-hotbar.png 1.5 $C1 500,835,1145,941 1.1483 $PLAY 575,955,1335,1080 "concept 1 hotbar (x1.148)" "ours"
$P $O/hud-12-level.png 2 $C1 55,850,410,941 1.1483 $PLAY 40,970,470,1080 "concept 1 level (x1.148)" "ours"
$P $O/hud-13-needs.png 1.5 $C1 1255,765,1672,941 1.1483 $PLAY 1440,870,1920,1080 "concept 1 needs (x1.148)" "ours"
$P $O/hud-14-notice.png 2 $C1 1395,678,1660,768 1.1483 $PLAY 1530,290,1890,380 "concept 1 notice (x1.148)" "ours"
$P $O/hud-15-mark-c1.png 2 $C1 55,0,420,320 1.1483 $PLAY 0,0,500,330 "concept 1 top left (x1.148)" "ours"
$P $O/hud-16-night-left.png 1 $C2 0,0,560,452 1.1483 $NIGHT 0,0,640,520 "concept 2 (dusk)" "ours 20:30"
$P $O/hud-17-device-left.png 1 $C1 0,0,560,941 1.1483 $DEV 0,0,640,1080 "concept 1 (device state)" "ours device state"
$P $O/hud-18-device-right.png 1 $C1 1250,640,1672,941 1.1483 $DEV 1430,730,1920,1080 "concept 1 (device state)" "ours device state"
