# Apps boards: Map, Journal, Assistant and the first start

Target pictures and specifications for the Anchor applications the concepts do not show, for whoever builds them in
Unity next (ARCHITECTURE 8, "Later: applications"). Round 3, 24 November 2026 (round 1 at 21:27, round 2 at 23:15;
round 2's findings are in [CHANGES-2.md](CHANGES-2.md), round 3's, the map labels and lines, in
[CHANGES-3.md](CHANGES-3.md)). Design boards only: nothing in the game was changed, run or built.

`A` = `/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill`. References are
given as **member plus line** (`LatticeShell.UpdateFooter`, `A/Scripts/LatticeShell.cs:635`), read at about 23:00 on
24 November 2026 in this worktree; other teams are editing `LatticeShell.cs`, `CityHud.cs` and others right now, so if a
line has moved, the member name finds it.

Files in this folder:

| What | Where |
| --- | --- |
| Boards (HTML), one per screen and state | `html/*.html`; `html/check/*.html` are the same boards with the checks on (below) |
| Renders | `png/*.png` (workspace boards 870 x 563, first start and in-context 1920 x 1080), `png/check/` (checks, 720p, enlarged crops, `report.txt`, `boot-contrast.txt`, `map-labels.txt`: where every map label went on each sheet, or why it is hidden) |
| Contact sheets | `sheet-1.png` (Map, Journal), `sheet-2.png` (Assistant, first start, in context); 3672 px wide, 8-bit |
| Stylesheet, drawing script | `apps.css` (imports `../../design/tokens.css`), `boards.js` |
| Generators | `tools/build_boards.py` (+ `common.py`, `app_map.py`, `app_journal.py`, `app_slate.py`, `app_boot.py`), `tools/render.sh`, `tools/check720.sh`, `tools/sheets.sh`, `tools/make_assets.sh` (survey ramp, backdrops), `tools/make_assets2.py` (round 2: rectified backdrops, in-context frames) |
| Checks | `tools/checkdump.py` (reads each check page's problem list through headless Chromium behind the render lock), `tools/contrast_boot.py`, `tools/measure_frame.py` (where a game frame's workspace edge sits against SHOT-v2) |
| Data helpers (read-only) | `tools/slate_port.py` (port of the archive search and the offline Archivist; output `data-slate.json`), `tools/try_search2.py`, `tools/compass_points.py`, `tools/transform_pos.py`, `tools/peek_*.py` |

Rebuild: `bash tools/make_assets.sh` then `python3 -I tools/make_assets2.py` (only when the frames change),
`python3 -I tools/build_boards.py`, `bash tools/render.sh`, `bash tools/render.sh --check`, `python3 -I tools/checkdump.py`,
`python3 -I tools/contrast_boot.py`, `bash tools/check720.sh`, `bash tools/sheets.sh`.

---

## Shared rules applied

Every board follows [boards/RULES.md](../RULES.md) (24 November 2026), which binds all five families; where round 1 of
this SPEC disagreed, RULES won and the board was redrawn.

| RULES | Applied here |
| --- | --- |
| 1.1 One hint | KeyCap 22 high (28 Larger Text), glyph caps 600 at 14 (18), `white`, outline 1.5 `white-dim`; word text 400 at the count size 16 (20), `white-dim` on the Anchor's footer backing; 8 from cap to word, 24 between hints; one key per cap. Alternatives with `/` (`M / Esc Close`, the mouse icon `/` the keys), the chord `Alt + ← →`, pairs `[↑] [↓]`, `[←] [→]`, `[+] [−]` 4 apart. Mouse input is the kit icon (`mouse-left` for Drag, `mouse-wheel` for Wheel) at 20 (25). |
| 1.2 Order, the way out | The game's order; the way out (`M / Esc`, `J / Esc`, `L / Esc` Close, `LatticeShell.UpdateHints`, `A/Scripts/LatticeShell.cs:700-702`) always last at the footer's right end; the Anchor keeps its close box too. |
| 1.3 Dropping | Whole hints only; the way out reserved first; then class E, D, C, B, rightmost first. `boards.js` `fitHints` does exactly this and writes the survivors to the check report. What survives on each board is in section 0.4. |
| 2.3 Anchor focus | Focus: outline `white` 2.5, lettering `white` (map sheet, journal rows, tabs, place rows, search rows, links, fields). Selected: outline `cyan` 1.5, fill `cyan-faint`, label `white`. Focused and selected: `white` 2.5 over the fill. No transitions in the workspace. |
| 3 Unavailable | Journal's pinned Track: the whole control at 0.45, its own state icon `pin`, no KeyCap, its `T` hint not offered; no reason line, because the game holds none beyond the label. The Assistant's back and forward with no history: 0.45 and a 14 `lock` at the top right (icon-only control, like a bar entry). Information notices: `info` 16 `cyan` + `white` text. |
| 4 Overflow | Every column that can be taller than its box is a ScrollView with the track (3 `cyan-faint`, dragger 3 `cyan-dim`, at least 40), content keeps 11 of right padding, only a scrolled viewport's top or bottom edge cuts a line, focus is kept in view; nothing else clips, nothing scrolls sideways. Single-line lettering is never cut except an input's own text (the question field). |
| 6 Panel | 870 x 563 units; body x 17-853, y 114-521 (Larger Text y 128-517); header 5-35 (41), bar 41-97 (44-106), notice 98-113 (108-127), footer 526-559 (521-559) from 35.6 % of the width; beam cut 244 along the bottom, 34 up the left. Captions 14 units at least. |
| 7 | No lettering in `cyan-dim` or `cyan-faint` (group captions and table heads are `grey`, section heads `cyan`, the header's `//` drawn `cyan`); bar labels at the caption step 14; disabled 0.45 everywhere; KeyCap glyph `white`; notice line icon + tone, no ellipsis. |

Beside RULES, the boards keep the legibility rules every family works to: nothing the player reads under 14 units, no
single line wrapped or cut, **nothing cut through a line**. On the map sheet the last one is a placement rule, not a
halo: round 3 (1.4 "Labels") keeps every label off every trail, ring and area edge, puts the fixed lettering (source,
scale, N, the hint plate) on 0.92 backings, and the check proves it on all six map boards.

**Checks run on every board** (`html/check/`, report `png/check/report.txt`): single-line lettering cut, text cut by a
box that does not scroll (or sideways by one that does), lettering under 14 units, anything read under the beam cut or
outside the panel's three 45-unit corner cuts, and (round 3, the six map boards) **any line on the sheet through
lettering**: every lettering box on the sheet, measured in the sheet's own layout units (so the projected in-context
boards are checked too), against every trail segment and every ring or area circle, each widened by half its stroke;
lettering on a 0.92 backing (the fixed plates, a knockout label) is counted and not tested. All 29 boards: no problems.
The same check run on the round-2 map boards finds 7 labels crossed (16 line hits) on map-1, 3 and 4 (CHANGES-3).

---

## 0. Area-wide

### 0.1 Canvas and the shell

- **Canvas.** The Anchor panel, fixed at **870 x 563 units** (RULES 6, SHOT-v2 4; `AnchorTuning.panelWidth`,
  `A/Scripts/Interface/Anchor/AnchorTuning.cs:35`). One unit is 0.87-1.10 px at 1080p. The boards are drawn at one px a
  unit; the in-context boards project them at SHOT-v2's corners (0.5).
- **The panel's outline** (shader stand-in): 45-unit corner cuts at top left, top right and bottom right (`cornerCut`
  0.0166 m on a 0.3229 m surface, `AnchorTuning.cs:37`), the beam cut 244 x 34 at the bottom left (`beamCut`, `:39`). The
  shader masks content outside the outline (the first-pass frame shows the footer's "Close" cut by it).
- **The shell** is drawn as built (`A/Resources/Interface/Anchor.uss:20-387, 3250-3284`; `LatticeShell` constructor,
  `A/Scripts/LatticeShell.cs:329-424`) with two placements moved so nothing is cut by the 45-unit corners (these are
  proposals for the shell owner, section 6):
  - close box: `right` 16 → **40** (x 800-830; its top-right corner was outside the outline), header `right` 58 → **76**;
  - footer: padding `0 12` → **`0 28 0 12`**, its band's bottom-right cut 10 → **33**, so the band follows the corner cut
    and the way-out hint ends 36 units in from the edge.
- **Larger Text** boards use `Anchor.uss`'s bands (header 36, bar 44 + 62 with FitBar's icon mode, notice 108, body
  128-517, footer 38).
- **Backdrop.** Workspace boards stand over the scene behind the workspace, rectified from SHOT-v2 3.4's corners
  (`assets/bg-day-rect.png`, from `evidence/anchor-foundation/1300-06-closed.png` with the old HUD patched out); the
  backing stands in for the shader at `backingDay` 0.84 and `backingNight` 0.68 of `#0B2126` (`AnchorTuning.cs:143-145`).

### 0.2 Stand-ins on the boards (each is a kit element, a USS rule or the shader in the game)

| Board stand-in | In the game |
| --- | --- |
| `[data-cf]` boxes drawn by `boards.js` as an SVG polygon (fill, outline, open side, corner marks) | `CutFrame` (`cuts`, `line-weight`, `tone`, `fill`, `open`, `marks`) |
| `[data-brk]` corner marks (map sheet, the chosen place's mark) | `Bracket` |
| `.kc` CSS border boxes; `.chip-key` (header key chip) | `KeyCap`; the header chip as built (`Anchor.uss:88-98`) |
| Inline SVG icons from `design/vector/icons.json` | `AshfallIcon` |
| Header mark | `AnchorMark` (`LatticeShell.cs:213-232`) |
| `.sv` / `.sv-c` with a 3 px track drawn only when the content is taller | a vertical `ScrollView` with the RULES 4 scroller |
| The panel polygon, its 2 px edge and a `clip-path` | `Ashfall/Anchor Hologram` shader and its mask |
| Survey pictures recoloured by ImageMagick (`assets/survey-*-anchor.png`) | **new**: two textures from `A/Art/WorldMap/WorldMap_berms.png` and `WorldMap_city.png` by one luminance ramp (1.7) |
| Map marks, trails, scale bar: SVG with a dark under-stroke | `WorldMapRenderer`'s painter (marks today), the scale bar drawn there too (1.4) |
| A map label's knockout plate: `background` + `padding: 0 3px` on the label | `background-color` (`bg-panel-deep` 0.92) and `padding` on the `map-label-*` Label (class `knockout`) |
| Radial gradients for the first start's vignette and scrim | stretched textures (ARCHITECTURE 4.2 does the corner falloff the same way) |
| `line-height` on labels | explicit label heights (USS has no line-height) |
| Dashed outlines and black tags on the first-start boards | **board notes only**, not interface |
| Red outlines and the problem list on `html/check/` pages | **board checks only** |

No CSS grid, blur, blend mode, box-shadow or gradient is used except the vignette and scrim textures and the shader
stand-in. One text-shadow per label (the halo, or on the panel the coloured glow instead, KIT "halo rule").

### 0.3 The saves the boards show

Built from the code and data cited in each content table. Map 1-2 and Journal 1: field order 2 *The Scavenger's
Camp* tracked (*Steady Hands* and the primer done; errand *Med Run* open), 17:00 (the clock starts paused there,
ARCHITECTURE 9), `LINK DEGRADED`, `NCU 2 / 6`, 200 credits, 12.6 / 30 kg. Journal 5: a late save (section 2.6). Map
positions are the scene's (`tools/compass_points.py`); distances are computed from them. Approximate, and said so where
used: the gate post respawn (`PlayerCombat.respawnPoint`, read as (-68.6, -1.2)) and the player's spot in the two
in-context frames (0.5).

### 0.4 Footer hints on each board (RULES 1.3, measured by `boards.js` on the rendered board)

| Board | Line the game writes | Shown besides the way out |
| --- | --- | --- |
| Map 1, 2, 3 | `WorldMapPanel.Refresh` `:108` (Pan D, Zoom D, C · You D, T · Tracked D; Map 3 has no marker, so `T · Tracked` is not offered) | Pan |
| Map 4 (Larger Text), map in context (carry `OVER` is wider) | the same | none |
| Journal 1, 4, 5 (Larger Text), journal in context | `CityHud.Refresh` `A/Scripts/CityHud.cs:421` (↑↓ Mission E, T Track D) | Track |
| Journal 2 (pinned), 6 (completed) | the same; `T · Track` not offered (it does nothing, RULES 3) | Mission |
| Journal 3 (Ward notes) | proposed per-page line `Wheel · Scroll` (2.1) | Scroll |
| Assistant 1, 2, 3, 4, 6 | `SlatePanel.Refresh` `:120` (Open / search B, Alt ← → Back / forward D: the keys are in the bar) | Open / search |
| Assistant 5 (Larger Text), assistant in context | the same | none |

So the footer holds at most one hint beside the way out on this panel; every verb a hint drops is shown elsewhere on the
same screen: the map's Pan and Zoom on the sheet's own hint plate, C, F and T on the map's buttons, T on the Track
button, Enter on Go and Ask, Alt ← → beside the history buttons. Only ↑↓ (navigation, class E) is taught nowhere when it
drops. `LatticeShell.FitHints` (`:716-738`) keeps leading hints today: build the RULES 1.3 order (section 6).

### 0.5 In context

Two game frames of the SHOT-v2 pose, both with the new HUD: `evidence/match-reference/shot/frames/first-pass-1300.png`
(build `shot2`, 13:00, bare arm) and `evidence/match-reference/inventory/captures/2030-inv-weapon.png` (20:30, armoured
sleeve; its workspace sits at the same place, measured by `tools/measure_frame.py`). The workspace is projected at
**SHOT-v2 section 3.4's virtual corners**: TL (910.7, 145.9), TR (1752.4, 116.7), BR (1753.1, 674.5), BL (896.6, 644.9),
by an exact homography (`common.matrix3d`). The frames' own workspace (the Inventory) lies 2 px inside SHOT-v2 at the
bottom and left and 5-12 px outside at the top and right; so inside SHOT-v2's outline and in a band up to 24 units
outside its top, right and chamfered corners the frame is blurred (`tools/make_assets2.py`): no old lettering shows
through the backing, and the old edge becomes a soft haze where the shader's glow is anyway. The bottom edge and the beam
cut are left exact, and the fan of light is the frame's own. Header and footer carry the frames' values (13:00 and
20:30, `WARD`, 200 credits, 61.0 and 52.4 / 30 kg `OVER`); the HUD in the frames shows *The Scavenger's Camp* tracked
with *Med Run* and *Node 07 Manifest* open, and the journal in context lists the same. The player's spot is approximate
(day near Basic General, facing north as the frame's compass reads; night 12 m from Salvage facing west), and the
distances follow from it (166 m and 151 m to the camp).

### 0.6 Motion and sound, all three applications

ARCHITECTURE 3.4 owns the open, unfold, switch and retract (rig). `Anchor.uss` has no transitions (RULES 2.3), so the
workspace does not animate focus or selection. Inside the body:

| Event | Normal | Reduced Motion | Sound (cue names from `audio/manifest.json`) |
| --- | --- | --- | --- |
| Application switch (bar, Ctrl+arrows, M / J / L) | the rig's switch pulse (`app-switch`) | cut | `anchor_app` (rig plays it; not twice) |
| Pointer or focus moves onto a control or row | none (outline changes at once) | none | `anchor_hover` (four variants, round robin) |
| Select a row, a place, a tab | none | none | `anchor_select` |
| Back, Escape out of a field | none | none | `anchor_back` |
| A refused action (each screen) | the control's outline turns `amber` for `press` 60 ms (RULES 3) | the same | `anchor_error` |

---

## 1. Map (`CityState.Map`, key M, `WorldMapPanel`)

Boards: `map-1-berms-tracked`, `map-2-ward-place-focus`, `map-3-whole-untracked`, `map-4-larger-longest`,
`ctx-map-day`, `ctx-map-night`.

### 1.1 Opening and closing (unchanged)

M is the input action `UI/Map` (`GameInput.MapPressed`, `A/Scripts/GameInput.cs:46`, test `WorldMapTests.cs:171-179`),
read in `GameSession.HandleDeviceShortcut` (`A/Scripts/GameSession.cs:746`, beside J `:745` and L `:747`, all three
re-read on 24 Nov at about 23:40), which calls `TogglePersonalApp`; `GameSession.ToggleMap` (`:759`); Esc closes
(`GameSession.Close`, `:788`); the bar entry `lattice-app-map`; Ctrl+Left / Right walk the bar (`:737-742`). `WorldMapPanel.Opened` (`A/Scripts/Map/WorldMapPanel.cs:114-121`) builds the survey,
centres on the player at 1.3 px/m in the Berms or 6 in the Ward and focuses the sheet.

### 1.2 Files and names

Change: `A/Scripts/Map/WorldMapPanel.cs` (layout, side column, labels, sheet hint plate), `A/Scripts/Map/WorldMapRenderer.cs`
(marks, colours, survey tint, scale bar), `A/Resources/WorldMap/WorldMap.uss` (the map rules only; the minimap rules are
the HUD's), `A/Scripts/Map/WorldMapMath.cs` (`LabelSize` `:77` for the caps face, `Declutter` `:78` with the YOU ARE
place and marks), the installer for the two survey textures. Keep every name: `map-panel`, `map-viewport` (focusable,
focused on open), `map-canvas`, `map-schematic`, `map-survey`, `map-survey-berms`, `map-survey-city`, `map-ink`,
`map-marks`, `map-labels`, `map-label-<placeId>`, `map-scale`, `map-north`, `map-source`, `map-side`, `map-where`,
`map-centre`, `map-whole`, `map-tracked-title`, `map-tracked`, `map-centre-tracked`, `map-respawn`, `map-places-scroll`,
`map-place-<placeId>`; class `map-modal`; the minimap calls `AttachMinimap`, `TickMinimap`, `DisposeMinimap`
(`:202-207`). QA reads `map-viewport` focus, `map-label-city:lattice_jack`, `map-label-city:goods_dock` (both shown, or
the Jack kept: both are shown and apart on the in-context boards), `map-centre-tracked`
(`unity/tools/check_showcase_world_map.py:63-88`). New: `map-sheet-hints` (the plate, pickingMode Ignore); round 3:
`map-scale` (already the container of the bar and the words, classes `map-scale-bar` and `map-scale-text`,
`WorldMapPanel.cs:54-56`) and `map-source`
get a plate's backing and padding; `map-north`'s fill goes to 0.92; the label class `knockout`.

### 1.3 Content

| Shown | Source |
| --- | --- |
| Header `[M] // ANCHOR MAP` | `LatticeShell` constructor `:329-340`, `AnchorApps.Key` `:132` |
| Telemetry `LINK DEGRADED · OUTER BERMS · 17:00`, `NCU 2 / 6` | `LatticeShell.UpdateHeader` `:622-628` |
| Notice `Scavenger's camp marked on your map · M` (info) | `WorldMap.cs:74` through `session.notice` → `modal-notice` |
| Survey pictures, `SURVEY · 2026-11-19` | `WorldMapRenderer.cs:51-75`; `A/Resources/WorldMap/WorldMapSurvey.asset` (`renderedUtc`); `WorldMapPanel.Opened` `:117` |
| Trails | `WorldMapSchematic.Trails`, `WorldMapData.cs:131-138` |
| City and Berms places, sites (19 in the scene), waystation, relay, Home | `WorldMapData.cs:142-170`; `BermsCompassPoint` kind Site (`WorldMap.cs:115-124`); `WardenWaystation`, `LatticeTerminal`; `city:home` once leased (`WorldMap.cs:113, 156`) |
| Shown / cleared | `WorldMap.Shown`, `Cleared` (`:151-165`) |
| Respawn ring, knock-down cross | `RespawnStation`, `GatePost`, `LastDowned` (`:27, 177-186`) |
| Tracked marker: point, area (35 m), edge arrow | `WorldMap.Tracked` (`:188-196`), `WorldMapMath.TrackedMarker` |
| Player arrow | `WorldMapRenderer.CameraHeading` |
| Scale `100 m`, `20 m`, `200 m` | `WorldMapMath.ScaleBarMetres`, `MetresText`; `WorldMapPanel.UpdateScale` `:255-259` |
| `N` | `WorldMapPanel` constructor `:57` |
| Region labels `WARD`, `OUTER BERMS` | `:53`, `PlaceLabels` `:246-247` |
| `YOU ARE` + `Outer Berms · 33 m from The Cinderline` | `:72-73`, `UpdateSide` `:266-269` |
| `Centre on me` [C], `Whole sheet` [F], `Show on the sheet` [T] (hidden without a marker) | `:75-76, 80, 280-282` (button texts `… · C`: the words stay, the key moves into a `KeyCap`) |
| `TRACKED`, `THE SCAVENGER'S CAMP`, `SCAVENGER'S CAMP · 44 m`; `DEPOT FOREMAN · somewhere around here · about 134 m`; `NO MISSION TRACKED`, `Pick one in your journal (J).` | `UpdateSide` `:270-279`; labels from the scene's `FieldOrders` guidance |
| `IF YOU GO DOWN`, the two respawn sentences, `The red cross marks where you last went down.` | `:81-82, 283-284` |
| `PLACES`, groups `WARD` / `OUTER BERMS`, one button per shown place; Home's tooltip | `:83-86`, `UpdateSide` `:285-308` (`:300`) |
| Sheet hint plate: `Pan`, `Zoom` | the map's footer line `:108` (the same words and keys) |
| Footer | `LatticeShell.UpdateFooter` `:635-669`, `UpdateHints` `:676-703`; 0.4 |

### 1.4 Layout (body 836 x 407 units; Larger Text 836 x 389)

| Region | Units | Tokens |
| --- | --- | --- |
| `map-viewport` | x 17-507 (490 wide), the body's full height (407 / 389) | fill `bg-panel-deep`, 1 `cyan-dim` edge, `Bracket` 16 `cyan` 1.5 (focus `white` 2.5) |
| `map-source` | left 8, top 8, 24 high (30), padding 0 8 | round 3: on a plate, `CutFrame cuts="0 0 6 0"`, `bg-panel-deep` 0.92, 1 `cyan-faint`; caption `white-dim`. A fixed overlay over a sheet that pans: without the plate a trail runs through its letters (round-2 map-4) |
| `map-north` | 30 circle, 12 from the top right | 1.5 `cyan`, `N` label step `white`, fill `bg-panel-deep` **0.92** (round 2: 0.7, a trail showed through) |
| `map-scale` | left 8, bottom 8, 28 high (34), padding 0 10 | round 3: on a plate, `CutFrame cuts="0 8 0 0"`, `bg-panel-deep` 0.92, 1 `cyan-faint`; inside, a drawn bracket bar 1.5 `white` over a 3.5 dark under-stroke (the renderer's painter: no box-shadow), 8, the words data step `white` |
| `map-sheet-hints` | right 8, bottom 42 (48 Larger Text): 6 above the scale plate's row | `CutFrame cuts="8 0 0 0"`, `bg-panel-deep` 0.92 (round 2: `bg-panel`), 1 `cyan-faint`, 32 high (40); the RULES 1.1 hints `[mouse-left] / [←][→] Pan`, `[mouse-wheel] / [+][−] Zoom` |
| The four fixed plates (source, north, scale, hint plate) | as above | place labels keep 2 off them; a place whose mark lies under one gets no label (it would name nothing); an edge arrow (player, tracked) slides along its edge until it is 12 clear of them |
| `map-side` | x 523-853 (330 wide), the body's full height | one ScrollView (the whole column) with the RULES 4 track |
| Side headings | 22 (27) high | caption `cyan` + 16 icon (`pin`, `objective`, `warning`, `map`), rule `cyan-faint` |
| `map-where`, `map-tracked`, `map-respawn` | wrap at the column width | body 18; tracked title label 18 `amber-text` with a 16 `waypoint` (`grey` when nothing is tracked) |
| `map-centre`, `map-whole` | one row, two halves, 30 (Larger Text: stacked, 36) | `CutFrame cuts="0 8 0 8"`, `bg-cell`, 1.5 `cyan-dim`; body `white` + KeyCap |
| `map-place-*` | 28 (32) high, 2 apart, 16 icon + body | `CutFrame cuts="0 6 0 6"`; group captions caption **`grey`** |

Marks (drawn by `WorldMapRenderer.DrawMarks`, every glyph on a 9 px dark disc at 55 %):

| Mark | Shape | Tone |
| --- | --- | --- |
| Site, found / cleared | hollow diamond r 7 with a centre dot / with a check, label `grey` | `cyan-bright` / `grey` 85 % |
| Waystation, Lattice relay | diamond r 7.5 with a 5 px square | `mint` |
| Gate | filled diamond r 6.5 | `white` |
| Berms place; city shop, service, landmark (scale ≥ 3.2) | hollow diamond r 5.5; r 4.5 | `cyan` |
| Home | `bed` icon on a 12 px dark disc | `white`, edge `cyan-dim` |
| Respawn ring r 14, 2 px; knock-down cross 10 px, 2.2 px | | `mint` ("green ring"); `red` ("red cross") |
| Tracked: point (ring r 13 + filled diamond r 7), machine area (dashed 35 m circle, 10 % fill), off the sheet (edge arrow, clear of the plates) | | `amber` |
| Player | arrow 15 px, 2 px dark rim; off the sheet an edge arrow (clear of the plates) | `white` |
| Trails | dashed 1.5 px over a 3.5 px dark under-stroke | `cyan` |
| The place chosen in PLACES | its mark inside a `Bracket` 36 x 36, length 8, line 1.5 `cyan-bright`; its label `cyan-bright` | |

**Labels** (proposed `PlaceLabels` / `WorldMapMath.Declutter` changes, presentation only; round 3 rewrote the
placement so that **no line on the sheet ever runs through a label's lettering**): caption 14 caps (code upper-cases
`p.name`), `white` for sites, gates, waystations and Home, `white-dim` for city places, `grey` when cleared,
`cyan-bright` when chosen. `LabelSize` (`:77`, today `0.56 x size + 4`) uses `0.58 x 14` (`0.58 x 18` Larger Text) for
the caps face, and `size + 4` becomes the caption box `1.2 x size`.

1. **Offset** `d` from the mark's centre: 10 (Home 14, as `:225`, `:243`); ring radius + 4 for the place that carries
   the tracked ring (17) or the respawn ring (18); **the area's radius + 4** for the place a machine target's area is
   centred on (35 m x scale + 4: 49.5 at 1.3 units/m), so its label always stands outside the circle; at least 22 for the
   chosen place (clear of its 36-unit `Bracket`).
2. **Eight positions**, tried in this order: right (`x + d`, centred on the mark's height), left, then the four
   diagonals with the label's near corner at `(±0.71 d, ±0.71 d)` (NE, SE, NW, SW, so the corner stays at the same
   radius), then centred below (`y + d`), then centred above. A label is **anchored on the side that faces its mark**
   (left edge for right / NE / SE; right edge, `translate: -100% 0`, for left / NW / SW; centre, `translate: -50% 0`, for
   below / above), so the estimated width only ever errs on the far side.
3. A position is refused when it: leaves the sheet (4 from the sides, 2 from top and bottom); meets a kept label or a
   fixed plate (2 around); meets **another mark's disc** (marks ±9, Home ±13, the tracked ring ±14, the respawn ring
   ±15, the cross ±7, the player arrow ±10, an edge arrow ±11; a place's own mark and any ring centred on it do not
   count); is **crossed by a line**: any trail segment (`WorldMapSchematic.Trails` in panel units) or the edge of any
   circle (the tracked ring r 13, the respawn ring r 14, the machine area r 35 m x scale), tested against the label box
   grown by 2 (the trail's 3.5 under-stroke); or stands **nearer another place's mark** than its own mark + 6 (so no
   label reads as naming its neighbour; the player arrow and the cross are not places).
4. Priority, highest first (ties by id, as `Declutter` sorts today): the chosen place (99), **the YOU ARE place** (98,
   so the sentence and the sheet agree), **the tracked place** (97, the place a point marker or a machine area is on,
   so the TRACKED title and the sheet agree; round 3), then by kind (`LabelPriority`). A label that fits nowhere is
   hidden; the PLACES list still names it.
5. **The three must-show labels (97-99)**, when no position passes, take in order: the first position that passes
   every test but the lines, on a **knockout plate** (`bg-panel-deep` 0.92 behind the lettering, padding 0 3, no
   outline: every line stops at its edge); else the first free of lines that sits nearer a neighbour; else the first
   free position on its plate. Only map-4 needs it (SCAVENGER'S CAMP, the YOU ARE place, on the trail it sits on; MACHINE
   DEPOT, the tracked area, which has the sheet's edge to its right, the cross to its left, the hint plate below and
   three marks above, so it stands SW of the circle).
6. A place whose mark lies under one of the four fixed plates gets no label.
7. **Region labels** come last at the lowest priority, heading step `cyan` (full opacity, the halo), and are hidden
   when they meet any kept label, any mark or any line: on every board drawn here they are hidden, which is the rule
   working (in round 1 OUTER BERMS ran through POST RELAY).

What the rule did on each board is in `png/check/map-labels.txt`; the check (0, "Checks") confirms no line crosses any
lettering on the six map boards.

### 1.5 Interaction (unchanged)

Keys polled in `Tick` (`:175-199`): arrows / WASD pan while the sheet (or nothing) has focus, Shift faster, = / - and
numpad zoom, C centre on you, T centre on the tracked mark, F whole sheet. Pointer: left drag pans with capture
(`:154-167`), wheel zooms about the pointer (`:169-173`), double-click zooms x 2 (`:65`). Places buttons centre the
sheet (and raise the scale for a city place) and make that label win (`:298`). Focus order: bar → `map-viewport` (Down
from the bar) → `map-centre` → `map-whole` → `map-centre-tracked` → place buttons. Arrow keys inside the sheet pan and
are withheld from focus navigation (`:67`).

### 1.6 States

| State | Board |
| --- | --- |
| Main: Berms, tracked point, sheet focused, info notice | `map-1-berms-tracked` |
| Selected / keyboard focus: Home chosen in PLACES (focused, kept in view), its mark bracketed and its label `cyan-bright` | `map-2-ward-place-focus` |
| Empty: nothing tracked, whole sheet, `Show on the sheet` hidden, `T · Tracked` not offered | `map-3-whole-untracked` |
| Refused: T with no marker: the button is not drawn (`:282`) and the hint is not offered; pressing T plays nothing | (no board) |
| Larger Text and the longest strings: `Waystation Lattice Relay`, `Warden training range`, `DEPOT FOREMAN · somewhere around here · about 134 m`, both respawn sentences; the machine area with its label outside the circle; the two knockout labels (1.4, rule 5) | `map-4-larger-longest` |
| In context, 13:00 and 20:30, the Ward at city scale, the camp off the sheet (edge arrow) | `ctx-map-day`, `ctx-map-night` |

### 1.7 The survey look

Today the pictures are tinted `#b4cfaa` (`WorldMapRenderer.cs:67`). On the boards they are a luminance ramp
`#030b0c` → `#0a2427` → `#2f6c72` → `#8fc9cd` (sigmoidal contrast 4 at 55 %, `tools/make_assets.sh`). In Unity: two
derived textures written by the installer's `survey` step, or the same ramp in a tiny UI shader. Tint-only (`#7fb4b8`)
is the fallback.

### 1.8 Motion and sounds

Centre (C, T, place) and whole sheet (F) jump today; proposed: the view eases there over `value-change` 240 ms (Reduced
Motion: jump); this is the sheet's view, not a workspace transition. Drag and wheel stay direct. `anchor_select` on C,
F, T and a place; `anchor_hover` on focus; none on pan or zoom.

### 1.9 What changes, what is kept

Changes: the side column is one ScrollView `map-side` (`map-places-scroll` a plain container of the same name); the two
buttons stack under Larger Text; key text moves into KeyCaps; marks re-toned and haloed, cleared sites get a check; the
label rules of 1.4 (round 3: eight positions, lines and neighbours refused, the tracked place at 97, knockout plates
for the three must-show labels); the sheet hint plate; the source and the scale on plates; edge arrows clear of the
plates; the scale bar drawn; group captions `grey`; the survey ramp. Kept: every mark kind, rule and position (a
machine target is an area, never the droid), the keys, north-up, the minimap.

### 1.10 Questions for Carl

1. Survey look: projection ramp (boards) or the old sand tint? Default: the ramp.
2. The single scrolling side column moves YOU ARE and TRACKED out of view while browsing PLACES. Default: accept.
3. The sheet's own Pan / Zoom plate (new, so the verbs stay on screen when the footer has no room). Default: keep.

---

## 2. Journal (`CityState.Journal`, key J, `JournalPanel`)

Boards: `journal-1-missions`, `journal-2-pinned-focus`, `journal-3-ward-notes`, `journal-4-new-game`,
`journal-5-larger-longest`, `journal-6-completed`, `ctx-journal-day`, `ctx-journal-night`.

### 2.1 Opening, closing, the footer

J (`GameSession.ToggleJournal`, `:758`), Esc, the bar entry `lattice-app-journal`. `JournalPanel.Opened`
(`A/Scripts/Journal/JournalPanel.cs:93-100`) selects and focuses the tracked mission. `CityHud.Refresh`
(`A/Scripts/CityHud.cs:420-421`) writes the title `Journal` and the footer `↑↓ · Mission     T · Track     J / Esc ·
Close`. **Proposed (presentation):** the footer line follows the page: on Ward notes `Wheel · Scroll     J / Esc · Close`
(T is ignored there, `JournalPanel.cs:51`, and the arrows leave the notes alone, `:67`; the notes page is a ScrollView
the wheel scrolls; no key scrolls it, so none is offered); with the selected mission complete or pinned, the line
without `T · Track`. Written by `JournalPanel` (in `Refresh` and `Detail`, the way `WorldMapPanel.SetText` writes the
map's line, `WorldMapPanel.cs:112`) instead of the fixed line at `CityHud.cs:421`, which the Ocular HUD package owns:
that one line moves. The shell redraws on a footer text change (`LatticeShell.UpdateHints` compares it every tick).

### 2.2 Files and names

Change: `A/Scripts/Journal/JournalPanel.cs` (row, detail, notes layout, the footer line), the journal rules moved into
`Anchor.uss` under `#modal.anchor-app-journal`, `A/Scripts/Journal/FreightFieldNotes.cs` (one additive accessor returning
`(source, finding)` pairs; `Entries` stays), `A/Scripts/Journal/FreightSketch.cs` (caption step). Keep: `journal-panel`
(tests `HomeJournalHotbarTests.cs:281-289`, `HudPanelsTests.cs:141-147`: it must build on a bare element with a null
player), `journal-tabs`, `journal-tab-missions`, `journal-tab-notes`, `journal-missions`, `journal-list`,
`journal-mission-<id>` (native check `check_home_journal_native.py:196`), `journal-detail`, `journal-title`,
`journal-meta`, `journal-status`, `journal-summary`, `journal-steps`, `journal-now`, `journal-reward`, `journal-track`,
`journal-empty`, `journal-notes`, `freight-sketch`, `journal-freight-stamp`, `journal-freight-answer`,
`journal-notes-text`; classes `journal-mission`, `.selected`, `.complete`, `.tracked`, `.journal-step.done/.current`.
`journal-list` and `journal-detail` become ScrollViews (today plain elements); `journal-notes` already is one.

### 2.3 Content

| Shown | Source |
| --- | --- |
| `MISSIONS`, `WARD NOTES` | `JournalPanel` constructor `:26-27` |
| `ACTIVE`, `COMPLETED` | `Refresh` `:135-136` |
| Row: title, giver (upper-cased) | `Row` `:149-150` (without the `TRACKED · ` prefix); missions from `QuestJournal.Rebuild` (`A/Scripts/Journal/QuestJournal.cs:89-112`) |
| Order of missions | `Rebuild` `:94-98`: Arrival, Primer, orders, errands, Home, freight, follow-up; ACTIVE then COMPLETED keep that order |
| `Arrival in Ward` · Linn · its five steps, reward `A place on the hill.` | `QuestJournal.Arrival` `:130-153` |
| `Warden's Primer` · Warden Ossa | `Primer` `:156-172`; `radioSpeaker` (`BermsTutorial.cs:24`) |
| Field orders, `Outer Berms · field order n of 13` | `Orders` `:198-284` (`:211`); `A/Data/Crafting/WardFieldOrders.asset:15-320` (13 orders: Steady Hands, The Scavenger's Camp, Keep the Charge, Warden Kit: Helm, Bore It True, Nothing Off the Shelf, The Depot Foreman, Warden Kit: Bracers, Warden Kit: Gloves, Warden Kit: Leg Plates, Long Arm, Plate Carrier, Mark II) |
| Briefings | `WardFieldOrders.asset:69` (camp), `:91` (Keep the Charge, `{item}` = `Salvaged Capacitor Cell`) |
| Steps `Recover the Scavenger's Notebook`, `Gather the parts`, `Build and fit … at Brann's bench` | `QuestJournal.cs:219, 249, 258`; `WardFieldOrders.asset:433` |
| NOW: objective, then `{label} · {n} m · on your compass` (amber) | `JournalPanel.Detail` `:176-178`; objective `FieldOrderProgress.cs` (`gatherFormat`, `inputFormat` `WardFieldOrders.asset:426-439`) |
| Errands: `Med Run` · Tamsin, `Node 07 Manifest` · Pell, `Word from the Karaveen` · Nadje (giver = the pickup colonist) | `QuestJournal.Errands` `:176-196` (`:187`); `WardFieldOrders.asset:321-425` |
| `A Roof in Ward` · Linn | `QuestJournal.Home` `:295-317` |
| `A Receiver Unlisted` · Scavenger's notebook · `Ward · Outer Berms`, its seven steps, reward `First pump-seal delivery` | `A/Scripts/Berms/FreightInvestigation.cs:116-132` |
| Rewards `10 credits`, `20 credits` | `QuestJournal.Reward` `:286-293` |
| Status `TRACKED` / `ACTIVE` / `COMPLETE` | `Detail` `:165` |
| Track `Keep tracking this mission`, `Track this mission`, `Tracking this mission` (disabled), hidden for a completed mission | `:180-184` (the ` · T` suffix becomes a KeyCap) |
| Notice `Tracking Keep the Charge.` (info) | `QuestJournal.Track` `:76-81` via `session.Notify` |
| Ward notes: sketch captions, stamp question and answer, evidence, catalog notes | `FreightSketch.cs:15-18, 44-55`; `JournalPanel.cs:47`; `FreightFieldNotes.cs:13-36`; `CityCatalog.asset:2450` |

### 2.4 Layout (body 836 x 407; Larger Text 836 x 389)

| Region | Units | Tokens |
| --- | --- | --- |
| `journal-tabs` | the body's top, 30 (36) high, rule under, 10 below | tabs `CutFrame cuts="6 6 0 0"`, caption; active = the Anchor's selected look (RULES 7); focus `white` 2.5 |
| `journal-list` | 296 wide, the rest of the body (367 / 343), ScrollView with the track | rows 48 (60) high, 4 apart: icon 18 (tracked `objective` amber, active `waypoint` cyan, complete `check` mint), title body 500, giver caption (tracked `amber-text`, complete `grey`, else `white-dim`), `bg-cell`; tracked row a 3 px amber left border; focus kept in view |
| `journal-detail` | the rest, rule on its left, 16 left padding, ScrollView with the track | title heading 24 `white` glow, upper-cased, wraps; status chip right (`bg-raised`, 1.5 outline in the state's tone, icon + word); meta caption upper-cased, wraps; section heads caption `cyan` 22 high; steps (done `checkbox-done` mint, current `objective` amber with a 2 px amber bar and an 8 % amber band, to do `checkbox-empty` grey); NOW; reward `amber-text` with `credits`; Track button 320 wide (full width Larger Text) |
| Ward notes | one ScrollView: sketch 370 x 160 (`CutFrame cuts="10 0 10 0"`, `amber-dim` 1, warm fill), stamp button, answer with a 2 px `cyan-dim` rule; beside it the evidence blocks (caption `amber-text` source + `journal` icon, body finding), `WARD NOTES` head and the catalog notes `white-dim` | |

### 2.5 Interaction (unchanged)

Left / Right between tabs; Down from a tab into the list; Up / Down through rows (Up from the first returns to the
tab); Right from a row to Track, Left back (`Navigate` `:54-89`). Focusing a row selects it (`:151`); double-click
tracks (`:153`); T tracks the selected mission on the Missions tab (`:51`); the stamp button reveals the answer (`:47`).
The wheel scrolls the list, the detail and the notes.

### 2.6 States

| State | Board |
| --- | --- |
| Main: order tracked automatically | `journal-1-missions` |
| Keyboard focus on a row; Track unavailable because the mission is pinned (0.45, `pin`, no KeyCap, `T · Track` not offered); info notice; the detail scrolled to its end with the wheel (focus stays on the row) | `journal-2-pinned-focus` |
| Ward notes with the freight evidence; the per-page footer | `journal-3-ward-notes` |
| Fewest missions: a new game (Arrival and the primer; `No missions yet. Linn is waiting on the hill.` (`:44`) shows only without a session) | `journal-4-new-game` |
| Larger Text, a **reachable late save**: field order 11 *Long Arm* current, orders 1-10 complete, *Med Run* done, *Word from the Karaveen* open, the home leased and used, *A Receiver Unlisted* open and tracked (`AutoTrack` prefers the freight mission, `QuestJournal.cs:117`); listed in `Rebuild`'s order; the longest strings (`Word from the Karaveen`, `Scavenger's notebook`, the cairn step) | `journal-5-larger-longest` |
| A completed mission selected and focused: `COMPLETE`, no NOW, no Track (`:176-180`), `T · Track` not offered; pressing T: `Track` returns false (`QuestJournal.cs:79`), proposed `anchor_error` | `journal-6-completed` |
| In context, 13:00 and 20:30 | `ctx-journal-day`, `ctx-journal-night` |

### 2.7 Longest strings checked

Titles `Word from the Karaveen`, `Warden Kit: Leg Plates`, `A Receiver Unlisted` (single line, measured by the check at
both sizes); giver `Scavenger's notebook`; meta `Scavenger's notebook · Ward · Outer Berms` and
`Warden Ossa · Outer Berms · field order 13 of 13` (wraps if needed); the cairn step (wraps). The row's tracked state is
the icon, the giver's colour and the left border; the word `TRACKED` is on the chip and in the row's tooltip.

### 2.8 What changes, what is kept

Changes: row line 2 without `TRACKED · ` (`:150`); title and meta upper-cased; NOW one label with two lines (the second
toned by rich text); reward icon; list and detail ScrollViews; Ward notes as entries; the per-page footer. Kept: every
element, every key, list order, auto-tracking, the scripted stamp answer.

### 2.9 Questions for Carl

1. Tracked row without the word `TRACKED` (icon, amber, border; the word on the chip). Default: yes.

---

## 3. Assistant (`CityState.Slate`, key L, `SlatePanel`)

Boards: `assistant-1-schematic-answer`, `assistant-2-index-typing`, `assistant-3-search`, `assistant-4-sealed-nothing`,
`assistant-5-larger-longest`, `assistant-6-search-nothing`, `ctx-assistant-day`, `ctx-assistant-night`.

Round 2 takes the browser chrome out (review finding 5): no address bar with Go-arrows, no underlines, no results
page of blue titles. The mechanics stay: `slate-address` is still a TextField whose value is the address or the search
text, Enter submits, Alt+← / → walk the history, links follow.

### 3.1 Opening and closing (unchanged)

L (`GameSession.ToggleSlate`, `:760`; ignored while a pack cell has focus), Esc, the bar entry `lattice-app-slate`.
`SlatePanel.Opened` (`A/Scripts/Slate/SlatePanel.cs:126-132`) clears caches, shows the index or the last page, focuses
the page. While a TextField has focus, `CityHud.AppKeyboardBusy` (`CityHud.cs:290`) stops every device shortcut.

### 3.2 Files and names

Change: `A/Scripts/Slate/SlatePanel.cs` (bar, columns, `Block` `:215-267` and `Runs` `:303-324` mapped to kit lettering
instead of hex colours, `SearchPage` `:176-188` drawn as rows), `A/Resources/Slate/Slate.uss`. Keep: `slate-panel`,
`slate-bar`, `slate-address` (native check `check_lattice_field_native.py:82-92`), `slate-page`, `slate-ask`,
`slate-question`, class `slate-modal`, `slate-link`, `slate-h1..4`, `slate-p`, `slate-c-*`, `slate-body`; the `Typing`
flag and every public member. Names for elements that had none: `slate-back`, `slate-forward`, `slate-home`, `slate-go`,
`slate-ask-button`, `slate-online`, `slate-status`, `slate-answer`; new: `slate-history` (the Alt cap with the two
history buttons), `slate-path` (the caption path label inside the address field).

### 3.3 Content

| Shown | Source |
| --- | --- |
| History: `[Alt] + [←] [→]` (the two arrows are the back and forward buttons, KeyCap-styled; tooltips `Back · Alt ←`, `Forward · Alt →`), unavailable without history (0.45, 14 `lock`) | buttons `:50` (texts `‹ ›` today), enabled from the history `:121`, keys `:74` |
| Home button (`home` icon), tooltip `Archive index` | `:50` |
| **Address as a caption path** while the field does not have focus: `WARD ARCHIVE › SCHEMATICS › SALVAGED CAPACITOR CELL` (the last part `white`, the rest `grey`, `›` `cyan`) | `WARD ARCHIVE` = the index page's h1 (`A/Resources/Slate/pages/index.html`); the section = the index heading the page's kind is listed under (`recipe` Schematics, `item` Parts and salvage, `place` Places, `guide` Guides, `record` Field records: `index.html` h2, `SlatePanel.cs:168`; kinds `SlateArchive.cs:16-17`); the title = `SlatePageInfo.title`. For a search: `SEARCH: BARREL` (`SearchPage` h1 `:179`) |
| The field on focus or typing: its real value, `archive://ward/...` or the search text, with the caret | `:51, 171`; `SlateArchive.Address` (`SlateArchive.cs:74`) |
| `Go` + `[Enter]` | `:54` |
| Page bodies: the real files | `A/Resources/Slate/pages/schematics__salvaged-capacitor-cell.html`, `index.html` (+ `Field records`, `:162-168`; open here: `Mira at Basic General`), `parts__micro-capacitor.html` |
| Search rows (`search?barrel`): title, the kind's section name at the right (`SCHEMATICS`, `PARTS AND SALVAGE`, `PLACES`), the snippet; a sealed page: `lock` amber, its title `white-dim`, its locked hint `amber-text` | `SearchPage` `:176-188`; `SlateArchive.Search` / `Snippet` (`SlateArchive.cs:133-182`: sealed pages found by title, the snippet is `lockedHint`), computed by `tools/slate_port.py` for the stated save |
| No hits: `No pages match. Try a part, a mod or a place.` | `:180` |
| Sealed page `GYRO-BRACED GRIP`, `No schematic on file.` + hint, `Archive index` | `SlateArchive.Html` `:86`, `Notice` `:106`; hint from `Resources/Slate/index.json` |
| `ASK THE ARCHIVIST`, placeholder `What do I need for a bored barrel?`, `Ask` + `[Enter]` | `:61, 63, 67` |
| Status `Offline archive` (`Online · from the pages below`, `Asking…`) | `:198, 203` |
| Default answer, the answers, `SEE` links | `:75`; `SlateAssistant.cs:53-83` via the port |
| Footer | `:120`; 0.4 |

The save: *Keep the Charge* issued (known: `knownByDefault` Field Rifle and Precision Rifle Barrel, the Stabilised Pistol
Grip, the Salvaged Capacitor Cell, the Wound Copper Coil, the Charge Cell Core), Mira spoken to. 129 of 135 pages listed,
94 open (`data-slate.json`).

### 3.4 Layout (body 836 x 407; Larger Text 836 x 389)

| Region | Units | Tokens |
| --- | --- | --- |
| `slate-bar` | the body's top, 32 (38) high, 10 below | `slate-history`: KeyCap `Alt`, `+`, two 32 (38) square buttons with a 1.5 `white-dim` radius-2 outline and the arrow glyph (label step `white`); `slate-home` 32 square `CutFrame cut 4` `bg-cell` with `home` 18 `cyan`; `slate-address` grows (`bg-panel-deep`, 1.5 `cyan-dim`, `search` 16 `cyan`; focus `white` 2.5, the caption path replaced by the field text and caret); `Go [Enter]` `CutFrame cuts="0 8 0 8"` `bg-raised` 1.5 `cyan` |
| `slate-page` | from x 17 to the ask column, the rest of the body (365 / 341) | `CutFrame cuts="10 0 0 0"`, `bg-cell`, 1 `cyan-faint`; a ScrollView with the track inside |
| `slate-ask` | 316 wide, 14 left margin | heading with `assistant` icon; question field 32 (38) high; `Ask [Enter]` + status caption `grey`; the answer a ScrollView with the track on `bg-cell` behind a 2 px `cyan-dim` rule |
| Search rows | full page width, 4 apart | `CutFrame cuts="0 8 0 8"` `bg-cell` 1 `cyan-faint`, padding 6 10; kind icon 18 (`craft` schematic, `materials` part, `map` place, `info` guide, `civilian` record; sealed `lock` amber); title body 500 `cyan`; section caption `grey` right; snippet text 400 at 16 `white-dim` (sealed `amber-text`), wraps; the row is the link button: focus `white` 2.5 + `cyan-faint` fill, title `cyan-bright` |

Page HTML to lettering (`SlatePanel.Block`): `h1` heading 24 upper-cased `white` glow, wraps; `p.lede` body `white`;
`p.muted` caption `grey` upper-cased; `h2` a section head (caption `cyan`, rule); `h3` caption `grey`; table rows with a
1 `cyan-faint` divider, `th` caption **`grey`** in a 112-unit column (140 Larger Text; `COUNTER PRICE` is the longest),
`td` body; three-column tables 40 / 150 / rest; a list item or paragraph that is only a link: `›` `cyan` + the link body
`cyan` (focus `cyan-bright` + `white` 2.5 outline round the link button); inline links `cyan`, **no underline**; other
list items `•` `grey` + body; `b` `white` 600; `span.value` data face `amber-text`; `span.muted` `grey`; `p.notice`
(sealed) `lock` 18 amber + body `amber-text`; `p.foot` caption `grey`; `hr` 1 `cyan-faint`.

### 3.5 Interaction (unchanged)

Enter in the address submits (page or search) (`:52`); Enter in the question asks (`:64`); Alt+Left / Right back and
forward (`:74`); links follow (`:332-336`). The caption path is a label over the field, hidden while the field has focus,
so typing and pointer behave as today. Focus order: bar entry → page (Down) → back → forward → home → address → Go →
question → Ask → links in the page.

### 3.6 States

| State | Board |
| --- | --- |
| Main: an open schematic page and an answer | `assistant-1-schematic-answer` |
| First open: the index, typing in the address (focus, caret; device shortcuts held by `AppKeyboardBusy`), no history (both history buttons unavailable), the placeholder | `assistant-2-index-typing` |
| Search results with kinds; keyboard focus on the sealed *Bored Alloy Barrel* schematic, kept in view (the two *Precision Rifle Barrel* rows are told apart by SCHEMATICS / PARTS AND SALVAGE) | `assistant-3-search` |
| A sealed schematic; a question the archive cannot answer, the field focused | `assistant-4-sealed-nothing` |
| Larger Text, the longest strings (the Micro Capacitor `Found at` cell, a long answer): both columns scroll | `assistant-5-larger-longest` |
| Empty: a search with no hits (`search?linn`) | `assistant-6-search-nothing` |
| In context, 13:00 and 20:30 | `ctx-assistant-day`, `ctx-assistant-night` |

**Refused: an outside link** (`Follow`, `:350-356`, status `That address is outside the Ward Archive.`) has no board:
no page in the shipped archive links outside it (all 135 pages checked by `tools/try_search2.py`), so the game cannot
reach it today. If a page ever does, the status line shows it by RULES 3: `warning` 16 `amber` + the sentence in
`amber-text` text 500 at 16, the link's outline `amber` for 60 ms, `anchor_error`.

### 3.7 Longest strings checked

The caption path `WARD ARCHIVE › PARTS AND SALVAGE › MICRO CAPACITOR` (fits at both sizes), the address text (an input:
it scrolls), page titles (wrap as `h1` may), `th` `COUNTER PRICE`, the `Found at` cells (wrap), the question
`Where do micro capacitors turn up?` (an input: clipped with the field's own ellipsis, as RULES 4 allows).

### 3.8 Motion and sounds

No transitions (RULES 2.3); a new page and a new answer appear at once, scrolled to the top (as today); while asking
online the status reads `Asking…` (no pulse, the workspace does not animate). Sounds: `anchor_select` on Go, Enter, Ask
and a link; `anchor_back` on back; nothing on the no-hit answer (it is an answer, not a refusal).

### 3.9 Finding (not this area's to change)

`schematics/bored-alloy-barrel` says `made at station_fabrication_bench` (a raw station id) in its summary
(`Resources/Slate/index.json`); `build_wiki.py` should name the fabrication bench.

### 3.10 Questions for Carl

1. The bar's name stays `ASSISTANT` while the column says `ASK THE ARCHIVIST`. Default: keep.
2. The caption path in place of the raw `archive://` address while the field is not focused. Default: yes.

---

## 4. First start (`CityState.LatticeBoot`)

Boards: `boot-1-early`, `boot-2-complete`, `boot-3-reduced-larger` (1920 x 1080, over the real 17:00 spawn);
`png/check/check-boot-2-over-1300.png` (the complete log over a bright 13:00 frame).

It is **not** inside the Anchor: the state is not a personal application (`GameSession.IsPersonalApp`, `:716`), the arm
is not raised and the overlay `lattice-boot-overlay` lives on the HUD document's root (`LatticeShell` constructor
`:428-431`). It is the Lattice coming online, so it is drawn in the ocular language: no plate, lettering with the dark
halo, vector marks, and a local scrim.

### 4.1 Opening and closing (unchanged)

`StartGame` (`GameSession.cs:658-667`) enters it on a new game when the device has not booted and it is not a QA run
(`--athen-lattice-boot` forces it in QA). One line every 0.48 s (`LatticeShell.Tick`, `:793`); when all six are shown
the two module lines follow (`:798`); it ends at 3.8 s (1.0 s under Reduced Motion) or on any key or left button
**released** after 0.18 s (`GameSession.cs:676-685`). HUD groups come in by stage (`CityHud` `bootHudStage`,
`CityHud.cs:566`: identity 1.35 s, compass 1.83, mission block 2.31, hotbar 2.79); the boards mark those regions with
dashed board notes only.

### 4.2 Files and names

Change: `LatticeShell` constructor `:428-431` and `Tick` `:791-801` (the overlay's children; the log as rows), its rule
in `A/Resources/LatticeShell.uss:22-23` (the flat `rgba(8,16,10,.63)` sheet goes), two textures (vignette, scrim). Keep:
`lattice-boot-overlay` (native check phase `boot`, `check_lattice_device_native.py:112-142`), the state name, the skip
rules, never on Continue. New: `lattice-boot-log`, `lattice-boot-ring`, `lattice-boot-skip`, `lattice-boot-scrim`.

### 4.3 Content

| Shown | Source |
| --- | --- |
| `OPTICAL INTERFACE DETECTED`, `NEURAL LINK: DEGRADED`, `EXTERNAL PROCESSOR: SEARCHING`, `LATTICE INTERFACE DETECTED`, `LINKING...`, `LATTICE ONLINE` | `LatticeShell.BootLines` `:245-248` (canon `lore.md:99-106`) |
| `CARTOGRAPHY · MODULE NOT INSTALLED`, `THREAT ANALYSIS · MODULE NOT INSTALLED` | `Tick` `:798` |
| `Any key` · `Skip` | `:431` (the key words in a KeyCap, `Skip` the hint word) |
| Ring blocks lit | lines shown / 6 (`bootCount`, `:793-797`) |

A glyph and tone per line (a static array beside `BootLines`): `eye` mint + `white`; `warning` amber + `amber-text`;
`signal-1` amber + `amber-text`; `check` mint + `white`; `link` cyan + `cyan-bright`; `check` mint + `mint`. Module lines:
`module` icon and caption 14 caps **`white-dim`** (round 1: `grey`). Skip: KeyCap `Any key` + `Skip` text 400 at 16
**`white`** (RULES 1.1: over the scene with only a falloff behind). State is in the words and the glyph shape.

### 4.4 Layout and legibility (1920 x 1080)

Right of centre so that, in third person at the spawn, nothing covers the colonist: ring centre (1166, 542), outer
radius 54 (1 px), inner 44 (2 px), six blocks with 4-degree gaps (`cyan` lit, `cyan-faint` unlit, `mint` when all six are
lit), a four-tick reticle; log from (1242, 446), rows 34 high (42 Larger Text), icon 20 (25) then the label step 18 (23);
module lines 26 (32) high, 12 below; the skip row 16 (18) below. Every glyph and line keeps the dark halo (board alpha
0.85 = the game's 0.967 in linear blending, KIT "Linear blending": the board does not use 0.967, which would flatter it).

- **Vignette** (a stretched texture): clear to 34 % of the half-diagonal, `halo` colour to 74 % at strength x 0.7, full
  strength at the corners; strength 0.78 at the first line easing to 0.45 by the last.
- **Scrim `lattice-boot-scrim`** (new, a stretched texture, review finding 2): an ellipse of the halo colour centred on
  (1430, 600), radii 440 x 260, alpha 0.80 at the centre, 0.76 at half the radius, 0.50 at 80 %, 0 at the edge; it sits
  behind the log and the ring and stops short of the colonist.
- **Measured** (`tools/contrast_boot.py`, `png/check/boot-contrast.txt`; WCAG ratio against the brightest pixel under each
  line with the lettering hidden, sRGB board alphas, halo not counted): over the real 17:00 spawn every line is 10.9:1 or
  better; over the bright 13:00 Lattice Jack court the worst is `Any key` at 5.9:1 (module lines 9.6 and 9.0, `Skip`
  7.4, `LATTICE ONLINE` 6.3). Round 1's module lines and skip measured 1.95:1 on that frame (review). Larger Text's
  lower rows were checked over the 17:00 spawn by eye only.

### 4.5 States

| State | Board |
| --- | --- |
| Early: three lines at 1.2 s, no HUD yet; a short `cyan-bright` 30 px sweep (with a 1 px dark border, no box-shadow) after the newest line | `boot-1-early` |
| Complete: six lines, module lines, HUD at stage 4 (board notes) | `boot-2-complete` |
| Reduced Motion and Larger Text: everything at once, no sweep, ring full, rows 42 | `boot-3-reduced-larger` |

There is no empty, refused or disabled state: the boot has no actions besides Skip.

### 4.6 Motion and sound

Each new line fades in and rises 8 px over `notice-in` 200 ms (Reduced Motion: all at once); the sweep grows over
`hud-wake` 300 ms (none); a ring block lights over `select` 140 ms (all lit); the vignette eases toward the next
strength over 300 ms (its end value); the scrim is constant. Sounds: `lattice_sync` as the overlay appears;
`lattice_warning`, quiet, on `NEURAL LINK: DEGRADED`; `lattice_scan_lock` on `LATTICE ONLINE`.

### 4.7 Question for Carl

1. The boot reads as the Lattice (ocular), not as the Anchor projecting. Default: yes.

---

## 5. Backdrops used

| Board | Frame |
| --- | --- |
| Workspace boards | `assets/bg-day-rect.png`: `evidence/anchor-foundation/1300-06-closed.png` (old HUD patched), rectified from SHOT-v2 3.4's corners |
| In context, 13:00 | `assets/ctx-1300.png` from `evidence/match-reference/shot/frames/first-pass-1300.png` (0.5) |
| In context, 20:30 | `assets/ctx-2030.png` from `evidence/match-reference/inventory/captures/2030-inv-weapon.png` (0.5) |
| First start | `assets/frame-boot-1700.png`: `evidence/main-menu/a7-started-new-game.png`, the new-game spawn at the East Gate at 17:00 in third person, old HUD boxes patched out (`tools/make_assets.sh`) |
| First start check | `assets/frame-day-1300.png` (13:00, bright sand) |

## 6. For other owners (found here, not this area's to change)

- **Shell and rig (`Anchor.uss`, `AnchorTuning.cornerCut`).** The 45-unit corner cut (0.0166 m) masks the close box's
  top-right corner (`right: 16`, `Anchor.uss:156-207`) and the footer's last ~30 units, where the way-out hint ends: the
  first-pass frame shows "Close" cut. The boards move the close box to `right: 40` (header `right: 76`) and give the
  footer `padding-right: 28` with its band's bottom-right cut 33. The alternative is a smaller `cornerCut` (KIT measured
  concept 1's panel corner at 28).
- **Footer capacity.** With RULES 1.1 spacing the footer holds at most one hint besides the way out, none at Larger Text
  or when the carried weight reads `OVER` (0.4). `LatticeShell.FitHints` (`:716-738`) keeps leading hints today: RULES
  1.3 asks for the class order (presentation), and `AnchorApps.ParseHints` (`:177-205`) should turn `Drag` and `Wheel`
  into `AnchorHint.mouse` (`mouse-left`, `mouse-wheel`) and `+ −` into two caps.
- **Journal footer line** (`CityHud.cs:421`, Ocular HUD package): the line moves into `JournalPanel` (2.1).
- **Header `//`** is `af-tone-cyan-dim` (`LatticeShell.cs:337`): lettering in `cyan-dim` is against RULES 7; drawn `cyan`.
- **Notice band** 15 units high for a 16.8-unit caption box and a 16-unit icon (RULES 7 leaves it unmeasured); the boards
  centre both in the band and they overhang by under one unit.

## 7. What I did not check

- Nothing was drawn in Unity: not UI Toolkit's text metrics (the boards' widths are the browser's), not `letter-spacing`
  in em/100, not the linear-light backings over sand, not the shader or its mask, not the ScrollView's restyled
  scroller.
- The hint fitting and the "kept" lists are `boards.js` measuring browser text; the game's `FitHints` and fonts may
  keep a hint more or less.
- The in-context frames come from the shot pass and the match pass; their workspaces lie 2-12 px off SHOT-v2's corners
  and were blurred under ours (0.5); the player's position there is approximate; no Berms frame of the new pose exists,
  so the Berms map state is shown flat only.
- The workspace backdrop is a rectified 13:00 frame of the old pose; no 20:30 workspace board was drawn (night is shown
  only in context).
- Contrast was measured for the first start only (sRGB board alphas, not the game's linear blending); workspace
  lettering sits on the backing and was judged by eye.
- 1280 x 720 was checked by scaling the 1080p in-context renders (`png/check/*-720*.png`), not by rendering at 720p:
  captions read at about 8-9 px there, soft but legible, as SHOT-v2 4 predicts.
- The map declutter is a re-implementation of `WorldMapMath.Declutter` with estimated label widths; sites list in
  scene-file order, not runtime registration order. The line check measures the browser's text boxes (line box, not
  glyph outlines), so it is stricter than the eye; it was not run in UI Toolkit, and the rule was exercised only on the
  six map states drawn here, not while panning or zooming.
- The map and journal keys were re-read in the code in round 3 (`GameSession.cs:737-747`, `WorldMapPanel.cs:65-67,
  175-199`, `JournalPanel.cs:51-89`, `CityHud.cs:421`); the Assistant's in round 2 (`SlatePanel.cs:52-74`). Contrast
  was not re-measured in round 3 (no lettering colour changed; the map's plates went from 0.84 to 0.92, darker).
- Search results and answers come from a Python port of `SlateArchive.Search` and `AskOffline`; the fitting advisor
  (`LatticeRequirementAdvisor`) was not drawn.
- No sound was listened to.
