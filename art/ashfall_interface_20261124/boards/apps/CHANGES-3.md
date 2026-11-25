# Apps boards, round 3: what changed

24 November 2026, task `fix-apps`, third round. The two independent reviewers of the round-2 boards raised the three
items below; each is listed as **done**, **partly done** or **rejected**. Round 2's own list (REVIEW-1, VERIFY-1, the
fixed 870 x 563 panel, the first start over 17:00, the in-context frames at SHOT-v2's corners) is in
[CHANGES-2.md](CHANGES-2.md) and stands: only the six map boards changed in this round (the other 23 boards' HTML is
byte-identical to round 2, so their renders stand). The boards follow `boards/RULES.md`; `SPEC.md` has the section
"Shared rules applied" and a rewritten 1.4 "Labels".

## 1. Map labels crossed by lines: **done**

The finding was right, and wider than the two crops. A new check (below) run on the round-2 boards finds **7 labels
crossed (16 line hits)**: map-4 MACHINE DEPOT (the 35 m area's edge), CARAVAN AMBUSH, SCAVENGER'S CAMP, RELAY KNOLL
(trails); map-1 SCAVENGER'S CAMP; map-3 RELAY KNOLL and WASH SCRAPYARD (trails); and on map-4 a trail also ended
inside the fixed `SURVEY · 2026-11-19` line. The cause is the one the reviewer named: SPEC 1.4 kept labels off marks and
rings only, so the round-2 rule produced these crossings by design.

What the rule is now (SPEC 1.4 "Labels", rules 1-7; code `tools/app_map.py` `map_sheet`):

- **Lines are obstacles.** Every trail segment and the edge of every circle (tracked ring, respawn ring, the machine
  area) refuses a label position whose box, grown by 2 for the trail's under-stroke, it passes through.
- **An area target's label stands outside the circle:** offset = the area's radius + 4 (49.5 units at 1.3 units/m).
- **Eight positions** instead of two: right, left, the four diagonals (near corner at the same radius), below, above.
  Labels are anchored on the side facing their mark, so the estimated width can only err away from the mark.
- **No label reads as naming a neighbour:** a position nearer another place's mark than its own (+ 6) is refused.
- **The tracked place joins the must-show labels** (priority 97, after the chosen place 99 and the YOU ARE place 98).
  When none of the eight positions passes, those three take a **knockout plate** (`bg-panel-deep` 0.92 behind the
  lettering, padding 0 3): the line stops at the plate's edge. This replaces round 2's "keep the right side even when
  nothing is free", which itself let lines and marks through those labels.
- **The fixed lettering stands on backings:** `map-source` and `map-scale` on plates (`CutFrame`, `bg-panel-deep`
  0.92), the north disc's fill from 0.7 to 0.92, the hint plate from 0.84 to 0.92 and 6 above the scale plate. Edge
  arrows slide along the edge until clear of the plates (map-2's player arrow was under the source line), a place
  whose mark is under a plate gets no label, and the chosen place's label clears its `Bracket` (offset 22).

Result per board (`png/check/map-labels.txt` lists every label's position or why it is hidden):

| Board | What changed on the sheet |
| --- | --- |
| map-1 | SCAVENGER'S CAMP (tracked) SW of its ring, clear of the trail; EAST GATE now labelled; WARDEN POST and the range hidden |
| map-2 | FIELD SUPPLY (the tracked point) now labelled, SE of its ring; VANGUARD HALL NE; the player's edge arrow out from under the source plate |
| map-3 | RELAY KNOLL and WASH SCRAPYARD hidden (every position crossed or beside a neighbour); NORTH DUNES WRECK labelled above |
| map-4 | CARAVAN AMBUSH NE, clear of the trail; MACHINE DEPOT SW of the circle on a knockout plate (sheet edge right, the cross left, the hint plate below, three marks above); SCAVENGER'S CAMP (YOU ARE) on a knockout plate (the trail runs along it); RELAY KNOLL hidden; the trail ends under the source plate |
| ctx-map-day, ctx-map-night | labels re-seated by the eight positions; AIR + WATER (and FIELD SUPPLY at night) hidden, their marks under the plates; LATTICE JACK and NODE 07 GOODS DOCK both shown and apart (the QA check's case) |

**Check added** (`boards.js`, check pages): on the map sheet every lettering box is tested, in the sheet's own layout
units (so the projected in-context boards are tested too), against every trail polyline and every ring or area circle,
widened by half its stroke; lettering on a 0.92 backing is counted, not tested. `png/check/report.txt`: all 29 boards
no problems; on the six map boards 185-407 line tests each, knockout labels only the two on map-4.

## 2. Boards on the 870 x 563 panel, cut and corner masks, scrolling columns: **no action (passed)**

Re-confirmed after this round's changes: `report.txt` lists no problem on any of the 29 boards, and the scroll tracks
are as in round 2 (map-side, journal-list/detail, journal-notes, slate-page/answer as listed there).

## 3. What the reviewer did not check: **partly done**

- **Map and journal keys, re-read in the code** (24 Nov, about 23:40): M is `GameInput.MapPressed` (`GameInput.cs:46`),
  J and L are read beside it in `GameSession.HandleDeviceShortcut` (`GameSession.cs:745-747`, L skipped while
  `LockKeyOwned`), Ctrl + ← → walk the bar (`:737-742`); the map's keys are polled in `WorldMapPanel.Tick`
  (`WorldMapPanel.cs:175-199`: arrows / WASD pan with Shift faster, = / − and numpad zoom, C, T, F) with drag, wheel
  and double-click at `:60-65`; the journal's T is `JournalPanel.cs:51`, its arrows `:54-89`, its footer
  `CityHud.cs:421`. All match SPEC 1.5 and 2.5; SPEC 1.1 now cites the key lines.
- **Contrast: not re-measured.** No lettering colour changed in this round; the map's plates only got darker (0.84
  to 0.92). The first start is unchanged, so `png/check/boot-contrast.txt` from round 2 stands.
- **Other boards enlarged:** the journal, assistant and first-start boards did not change in this round (identical
  HTML); I looked at them on the contact sheets only.

## Re-rendered and re-checked

The six map boards and their check pages; `checkdump.py` on all 29 boards; `check720.sh` (1280 x 720 for the in-context
boards and the first start, plus a new 300 % crop of the 720p map sheet, `png/check/ctx-map-day-720-sheet-x3.png`:
labels soft but legible, about 8-9 px, as before); `sheet-1.png` (3672 x 1914, 3.0 MB) and `sheet-2.png`
(3672 x 2552, 5.4 MB), 8-bit.

## Not checked

The rule in UI Toolkit (text metrics, `translate` anchoring, the knockout's `background-color`); the rule while panning
and zooming (only the six drawn views); whether the owner likes the knockout plate's look (new in this round, map-4
only); the +6 neighbour margin is a judgement, not measured against players.
