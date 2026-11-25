# Content against the two original concepts (v2): the HUD and the Inventory workspace

Written 24 November 2026 (about 21:00) for the HUD builder (part 1) and the inventory builder (part 2). It compares
frames of our game with Carl's two original pictures only: **concept 2** for the play HUD and **concept 1** for the
workspace with Inventory. Concepts 3 and 4 (our own frame painted over) are not used here; they set the shot's
proportions and angles, which `SHOT-v2.md` owns. Nothing here changes code.

## Sources

| What | File |
| --- | --- |
| Concept 2, HUD strip (1672 x 452, 3.70 : 1) | `concepts/concept-2a-ocular-hud.png` |
| Concept 1 (1672 x 941, 16:9) | `concepts/concept-1-first-person-anchor.png` |
| Ours, play HUD 13:00 and 20:30 (build `comp3b`, 20:15) | `~/.local/state/ward-programme/ashfall-interface-20261124/native/tune4/run/1300-play.png`, `2030-play.png` (+ `-layout.json`) |
| Ours, armed (pistol drawn, Outer Berms) | `.../native/ccheck2/run/1300-14-pistol-drawn.png` |
| Ours, workspace on Inventory, latest | `.../native/tune4/run/1300-k97rim684.png` (+ `-layout.json`; corners TL (0.4814, 0.0931) TR (0.937, 0.0915) BR (0.908, 0.7078) BL (0.4682, 0.6504)) |
| Ours, workspace on Inventory, the frame Carl saw | `concepts/concept-3-source-game-frame.png` (= `.../native/ccheck1/run/1300-02-tab-first.png`; corners (0.4806, 0.0694) (0.9499, 0.065) (0.9196, 0.70) (0.4672, 0.6418)) |

Sheets made for this (all in `evidence/match-reference/content/`, scripts in `content/tools/`):

- `hud-01` ... `hud-18`: one HUD region each, concept scaled x 1.1483 (both concepts are 1672 wide, so x 1.1483 is
  1920 wide: x positions compare directly) beside our frame at 1:1, both enlarged, with 1080p rulers.
- `ws-pair-ours-tune4.png`, `ws-pair-ours-c3src.png`: concept 1's workspace and ours rectified with ImageMagick
  `-distort Perspective` (the match-reference `rectify.py`, unchanged) to the same 1000 x 759 and gridded in panel
  fractions; `rect-*.png` are the plain rectified pictures.

## How to read the numbers

- **Part 1** positions are 1080p pixels and fractions of the frame (x / 1920, y / 1080). Concept 2 is a 3.7 : 1 crop,
  so its sizes are given at the uniform scale x 1.148 and its y as an offset from the edge or centre the element hangs
  on (`maps/concept-2-spec.md` A.2, checked here where the number matters). Lettering is the **cap height** (height
  of capitals and digits) measured on the pixels (`ink.py`: ink of the glyph core; glowing concept letters read about
  1 px tall), with **F** = fraction of the frame height. Our kit steps give these caps at 1080p: caption 14 → 10 px,
  count 16 → 11.5, label / body / data 18 → 13, title 20 → 14, value 22 → 16, heading 24 → 17.
- **Part 2** positions are panel fractions: **u** across the workspace (0 left, 1 right), **v** down it (0 top). Sizes
  are given as fractions of the panel's width (**W**) and height (**H**). Our workspace is now 869.6 x 660.3 units
  (aspect 1.317; concept 1's panel is 1.318), about one unit per 1080p pixel on screen; unit values are given for
  that size, but the fractions are the target, because the PANEL section of `SHOT-v2.md` may change the size. The
  cap of a kit step in panel fractions: caption 0.0151 H, count 0.0174 H, label 0.0197 H, title 0.0212 H, value
  0.0242 H, heading 0.026 H.
- Colours are sRGB as stored, core = the brightest quarter of the ink.

---

# Part 1: the HUD (for the HUD builder)

Concept 2 is the target. Where concept 2 shows nothing for a region that ARCHITECTURE 4.1 requires (hotbar, level row,
needs, notice), concept 1 is used, at the same scale. ARCHITECTURE 4.1 placed vitals middle left and the level row
bottom left (concept 1's places), not bottom left as in concept 2; this list keeps that decision.

## 1.1 Region by region, worst first

### H1. Communications feed runs over the mission block (defect, known)

- **Where:** `chat` (COMMS heading and up to four lines) is laid out at x 20-480, y 96-1060 (its box is 964 px tall);
  the lines at y 115-166 cross the mission header (`TRACKED // THE SCAVENGER'S CAMP` at y 134) and the instruction
  (y 157). In the Berms frame `Warden Ossa: Past this wall...` sits on the mission header the same way.
- **Concept:** concept 2 has no feed on the left; the top-left holds only the mark and the mission. HUD README puts the
  feed "right, upper".
- **Cause:** `UI/CityHUD.uss:73` gives `#chat` `left: 20px; bottom: 20px; height: 188px`. `Ocular.uss:83` sets
  `right: 60px; top: 96px; height: auto` but never clears `left` and `bottom`, so `left` wins over `right` and `top` +
  `bottom` stretch the box over the whole left side.
- **Change:** in `Ocular.uss` `#hud.ocular #chat` add `left: auto; bottom: auto;` (and keep `height: auto`). The feed
  then sits right-aligned at x 1400-1860 (0.729-0.969), y 96-170 (0.089-0.157), under the status block (ends y 80) and
  above the right column (starts y 300). Lines: caption, white-dim `#c6dadd` measured, keep. Check: it must not reach
  `oc-right` with four lines (4 x 17 + heading 19 = 87 px: ends y 183, clear). In Device state it lies under the
  workspace and `UpdateAnchorOcclusion` hides it (correct).
- **File:** `A/Resources/Interface/Ocular.uss` line 83 (HUD builder). Also the saved-offset purge in `CityHud.cs:177`
  already covers `chat`.

### H2. Mission instruction cut off; mission header smaller than concept 2's (defect, known)

- **Where:** `objective` at x 104-390, y 157-179 shows `Find the dead scavenger's camp in th...` (body step, cap 12,
  white `#ecf0ea`).
- **Concept 2:** block at left 63 (0.033), top 161 (0.149), 288 x 95, no plate: a `[` bracket 10 x 21 (2 px,
  `#7cc7c6`/core `#abffff`), header `MISSION // ACTIVE` **cap 12.6 (F 0.0117)**, mint-cyan core `#a8efed`, a 2 px
  rule from x 155 to 351 under it (y 183), a short amber dash after the header; gold diamond 22 x 22 at (83, 193)
  `#ceb776`/`#fff69b`; objective line cap 12.6, `#f2f6f7`; two sub-steps with 14 x 14 checkboxes at x 109 and text at
  x 132, **cap 12.6** (the same size as the objective, dimmer `#bdcccc`), row pitch 21 px. Every line is whole.
- **Ours:** plate (CutFrame) at 64, 124, 340 x 186 (0.033, 0.115; F 0.172 tall), header `TRACKED //` amber `#f3ce8d`
  + title white, **cap 10 (F 0.0093)**; diamond 18 x 18; steps and `OPTIONAL` errands at caption, **cap 10**; progress
  line `0 / 1 · J journal` with a tick.
- **Change:**
  1. The instruction wraps: `objective` gets `.af-wrap` with width 286 and at most **two lines** (y 157-201); only the
     end of the second line may take an ellipsis, with the whole text in the tooltip and the journal. The steps move
     down by the second line's height. (HUD README says "the instruction's first line": that first line is the whole
     90-character sentence here, which is why it is cut.)
  2. Header up from caption to the **label step (cap 13, F 0.012)**: matches concept 2's 12.6.
  3. Steps and errands up from caption to **body (cap 13)**, colour white-dim (concept `#bdcccc`), checkbox 14 x 14,
     row pitch 21-22 px.
  4. Keep the plate (it is concept 1's objective plate E04, and the Device state shows concept 1), but move the block
     down to **top 150** (0.139) so it clears the link line by 30 px as concept 2's does (concept 2's mission starts
     65 px under the wordmark's sub-line).
- **File:** `A/Scripts/Interface/Lattice/OcularHud.cs` (mission rows, `OcularMissionText`), `Ocular.uss` (sizes),
  `A/UI/CityHUD.uxml` (`objective-box` subtree).

### H3. Nothing dark under the readouts: lettering floats on bright sand

- **Concept 2:** strong lens vignette: the left 100 px and right 150 px of the frame fall to `#03090a`-`#05090a` (about
  -80 % luminance), corners `#060402`. Cards have a dark fill: status box `#080f10` about 85 %, scan card and weapon
  block about 90 %, status tab 55 % (`concept-2-spec.md` A.1).
- **Ours at 13:00:** corner falloff 0.55 by day; the level row, needs, hint row and weapon block sit on sand with no
  fill. `LEVEL UP · POINTS TO SPEND` (dim amber caption), `XP` (dim cyan caption) and the hint labels `Anchor`,
  `Journal`, `Pause` are hard to read (`hud-12-level.png`, `hud-13-needs.png`); the weapon block's white numbers sit on
  sand (`hud-07-weapon.png`); in the vitals the `NANO` label and `/ 102` are crossed by a lit sign and a lamp on the
  wall behind (`hud-05-vitals.png`).
- **Change:** a dark fill (`--af-bg-panel`, which is the linear-light equivalent of the board's 0.84) inside the
  blocks concept 2 fills (status box, weapon block, scan card, returns card) and concept 1 fills (level plate E07
  `#0A1418` about 70 %, needs plate E11 about 50 %, notice E10 about 50 %); raise the corner falloff by day to about
  0.75 at the four corners and add a left and right edge band 0-140 px wide (concept 2's side darkening) under the
  mission, vitals and right column. Measure afterwards that every caption reads at 13:00 over sand (`ink.py` contrast).
- **Files:** `Ocular.uss` (fills), `A/Scripts/Interface/Lattice/OcularTextures.cs` and `OcularHud.cs` (falloff
  strength and the side bands), `A/Scripts/Combat/CombatHud.cs` (weapon block and level plate).

### H4. Hotbar pictures are tiny; names under them; cells do not read as cells over sand

- **Concept 1** (concept 2 has no hotbar): 599-1293 x 970-1050 (0.312-0.673, 0.898-0.972); slots 1 and 2 86 x 80,
  the rest 69 x 72, all cut ~5 px; dark fill `#202323` about 85 %; **item pictures fill most of the cell: about 55-60 px
  wide** (pistol, rifle, medkit, grenade), key number top left cap 11.5, count **bottom right** cap 10.6, selected
  slot 2: outline core `#B4EEEE` 1.5 px with a cyan glow.
- **Ours:** 612-1308 x 980-1050 (position matches); slots 82 x 70 and 62 x 70; pictures **about 20-26 px wide**; the
  item name under the picture (`RIFLE`, `PISTOL`, `MEDKIT`, `NANO`, caption) takes the lower third; count **top right**;
  fill `bg-cell` reads as translucent over sand.
- **Change:** picture box 52 x 40 px in the weapon cells and 46 x 40 in the others (about 70 % of the cell), centred
  slightly low; count to the bottom right (count step, cap 11.5); names only on hover or when two cells share a
  picture (HUD README's reason for them), or as a caption strip under the bar, not inside the cell; cell fill
  `bg-panel` so the cell reads dark over sand. Selected: `cyan-bright` 1.5 px plus the kit's corner marks (as built).
- **File:** `A/Scripts/HotbarView.cs` (`FillOcular`), `Ocular.uss` (`.oc-slot*`).

### H5. Level row: XP bar drawn as a red "critical" hatch at 0 XP; label and value apart; no plate

- **Concept 1 E07:** plate 72, 989, 386 x 59 (0.038, 0.916), frame `#314345` 1.5 px, right end cut; `LV 2` cap 14 at
  the left; `XP 1,240 / 2,000` **as one right-aligned string** cap 11 ending at x 399; bar 85-397 x 1027, 6 px, fill
  core `#CCFFFF` over `#ABF2F5`, track `#1F3435`.
- **Ours:** `LV 2` cap 14 at x 77 (good); `XP` caption floating at x 196, dim and nearly invisible on sand; `0 / 100`
  at x 369-421 (data, cap 13); bar `xp-bar` 76-424 x 1028 drawn **red, hatched, with a red end marker** because
  `af-meter--critical` applies at 0 (the bar's Low / Critical thresholds are on); `LEVEL UP · POINTS TO SPEND` badge
  above it in dim amber.
- **Change:** `xp-bar` with `low = 0` and `critical = 0` (no warning states: an empty experience bar is not a danger),
  cyan fill, 6 px; `XP 0 / 100` as one right-aligned label (caption `XP` + data value in one row, right edge x 424);
  the plate fill as H3; the badge as an amber chip (label step, amber text on `bg-panel`, 1.5 px amber outline) so it
  reads over sand.
- **File:** `A/Scripts/Combat/CombatHud.cs` (level plate), `A/UI/CityHUD.uxml` (`xp-row`), `Ocular.uss`.

### H6. Screen-edge lines: straight strokes instead of the lens arcs; the compass baseline is dim

- **Concept 2:** the edge is a lens: thin double arcs down both sides (left outer `(55,3) → (30,40) → (12,90) →
  (2,140)` and back in `(2,312) → (15,380) → (35,420) → (57,444)` in 2a px; inner line 5-8 px inside), dim
  `#2c5a5e`-`#59767a` 1 px, plus the bright edge gauges with tick dashes at mid height; top and bottom runs with tabs.
  The compass baseline is **bright: core `#90d6d7` (lum 199)**, mean `#78bac0`.
- **Ours:** the top-left and lower-left edges are straight diagonal strokes (`#285156`, lum 73), the gauges are
  concept 1's (good), the compass baseline is **`#3f7d84` (lum 112)**: about half concept 2's brightness.
  (`hud-10-left-edge.png`, `hud-02-compass.png`.)
- **Change:** draw the side rims as arcs (concept 1's F02/F03/F10 paths in `maps/concept-1-spec.md` 2.1 are the
  full-frame version of the same lens; use them with concept 2's weights), and the compass baseline and ticks in
  `cyan` (`#8CE6EC`, 2 px with halo) rather than `cyan-dim`.
- **File:** `A/Scripts/Interface/Lattice/OcularMarks.cs` (`OcularFrameLines`), `Ocular.uss` / `CityHUD.uxml` (ruler
  tones).

### H7. Weapon block (armed): no fill, small colour picture, small numeral

- **Concept 2 A12:** 1447-1861 x 958-1051 at the bottom right (ours keeps the needs there, per ARCHITECTURE; place
  above the needs as now); fill `#041113` about 90 %, outline: slanted left side, top line, chamfered top right;
  **rifle as a cyan line drawing 172 x 49 px** (`#79b1b4`/core `#cefeff`); **`30` cap 27.6 (F 0.026)**, `│`, `270` cap
  17; `AUTO` chip cap 11.5 in a 1.5 px rounded box; 3 round pips.
- **Ours** (`hud-07-weapon.png`): block about 1430-1870 x 752-870, outline only, sand behind; the item's colour icon
  about 65 x 45 px; `SCRAP PISTOL` label; `11` about cap 22; `/ 11 SHOTS`; an 8-segment charge meter; `SEMI` chip;
  `COND 100%`.
- **Change:** fill `bg-panel`; the picture as a line drawing in cyan about 170 x 50 px (an `AshfallIcon` `primary` /
  `secondary` drawn large with halo is the nearest the kit has; a traced outline per weapon would match better);
  shots numeral at the value step x 1.75 (**cap about 28**), `/ 11 SHOTS` at cap 17; keep name, meter, mode chip and
  condition (all real; no magazine or reserve exists).
- **File:** `A/Scripts/Combat/CombatHud.cs`, `Ocular.uss`.

### H8. Status block: no box, time too large, signal glyph small

- **Concept 2 A07:** box 1600-1864 x 11-66 (0.833-0.971, 0.010-0.061), chamfered outline `#5e9092` 1 px with
  brighter corners, fill `#080f10` about 85 %; gold sun 37 x 36 at x 1617 (`#dfc678`/`#fff3aa`, ring + 8 rays);
  title `TIR // THE WARD` cap 10.3; `18:42 │ 26°C` cap **12.6**; signal **bars 23 x 20** (heights 5, 8, 12, 16) at
  the right end.
- **Ours:** 1637-1864 x 16-80, no box; sun 30 x 30; `13:00` cap **15** (value step); `CALM` cap 10; divider;
  `ANCHOR LINKED` mint `#69d2b8` cap 10; a 16 px signal icon beside `SIGNAL QUIET`.
- **Change:** the box (CutFrame, cut 6, 1 px `cyan-dim`, fill `bg-panel`, corner marks), sun 36 px, time at the label
  step (cap 13) with the weather word after a `│` on the same line (concept: `18:42 │ 26°C`), the link and signal
  words as the box's second column, the signal glyph 23 x 20 at the box's right end. Place name stays top left (ours)
  rather than in the box (concept), since the mark already carries it.
- **File:** `A/UI/CityHUD.uxml` (`oc-status`), `OcularHud.cs`, `Ocular.uss`.

### H9. Wordmark heavier and taller than concept 2's

- **Concept 2 A01:** `ASHFALL` 84-378 x 20-44: **cap 24 (F 0.022)**, thin strokes, very wide tracking (advance about
  1.75 x cap); sub-line `TIR // MID-RIM SECTOR` right-aligned under it, x 186-366, cap 8 (warm grey `#9a948f`/core
  `#cec5be`), with a copper swash behind.
- **Ours:** same box width (84-378) but **cap 33**, bold, tight (the kit's wordmark is concept 1's display face);
  `TIR // THE WARD` left-aligned at x 84, cap 8-10, cool grey `#a2b1b3`; the link line under it.
- **Change:** draw the wordmark at **cap 24** (height 24, width keeps the aspect: about 214 px), left at 84, top 20;
  the sector line right-aligned to the wordmark's right edge, caption (cap 10 is the readable minimum, concept 2's 8
  is too small), warm grey. The thin, tracked face of concept 2 is not in `wordmark.json`; a second wordmark style is
  the design kit's call (not the HUD builder's file). Low on the list: the shape is the brand either way.
- **File:** `A/UI/CityHUD.uxml` (`oc-wordmark` size), `Ocular.uss`; a thin variant would be `Resources/Interface/wordmark.json` (design kit).

### H10. Compass: intercardinal labels smaller and dimmer, place label small

- **Concept 2 A06:** tape 702-1216 (514 px, 0.366-0.633), labels **all the same: cap 12.6, core `#d8fcfe`**, above the
  line; ticks every 15° (35.9 px, 2.39 px/°), taller under labels; the objective diamond gold 21 x 20 on the tape;
  place `THE WARD` cap **12.6-13.8**, `#b1f2f7`, plus a `[HUB]` tag, centred at y 63-80.
- **Ours:** 640-1280 (640 px), 2.5 px/° (fine); `N E S W` font 18 (cap 13, `#cffbff`), `NE NW SE SW` caption (cap
  10, `#c6d9dc`); pointer and `000°` heading (concept 1's: keep); place `BASIC GENERAL` caption cap 10, `#89e1e7`, at
  y 77-87.
- **Change:** intercardinals at the label step and the same colour as the cardinals; place label at the label step
  (cap 13), `cyan-bright`; a tag after it only where the game has one (none today: no `[HUB]`).
- **File:** `OcularHud.cs` (compass lettering), `Ocular.uss`.

### H11. Vitals block lacks concept 2's framed block and body glyph; bar fill paler

- **Concept 2 A05:** a framed block (top hairline, slanted right end, bottom line on the frame), a chamfered frame
  75 x 106 with a front-view line figure on its left, `VITALS` tab cap 10.3, values cap **16.1**, labels cap 10.3,
  4-segment bars 107 x 7 (segments 22 x 5, gaps 2-3), fill **`#64f1f0`/core `#76f8f7`**, empty `#245259`.
- **Ours** (64, 384, 340 x 86, middle left per ARCHITECTURE): `VITALS` cap 10 `#86dce2`, `VITALITY`/`NANO` cap 10,
  values cap 16, `/ 102` caption, 4-segment meters 118 x 7, fill `#8ce6ec` (paler, less saturated), no frame, no figure.
  Sizes match; the look does not.
- **Change:** add the block outline (concept 2's: top hairline, 45° right end, bottom line) and the body glyph frame
  (75 x 106) at the block's left with the values column after it; meter fill `cyan-bright` rather than `cyan`. The kit
  has no body glyph (`icons.json` has 128 icons, none a figure): ask the design kit for a `body` vector, or use
  `Resources/UI/ImplantBody.png` tinted.
- **File:** `CityHUD.uxml` (`identity`), `Ocular.uss`, `OcularHud.cs`; icon in `Resources/Interface/icons.json` (design kit).

### H12. Right column: no card plate for scan and returns; notice smaller than concept 1's

- **Concept 2 A10/A11:** scan card 319 x 136, right 44, about y 372-508; `SCAN RESULT` cap 13.8 `#9af4f5`; portrait
  frame 106 x 93; name cap 14.9; rows cap 10.3 (labels `#a8c7cb`, values right column at +61 px); fill `#041315`,
  1 px outline with brighter corner brackets. Resources card 274 x 121 under it, header cap 13.8-16, rows cap 10.3
  with 1 px rules, distances right-aligned.
- **Concept 1 E10 (notice):** 288 x 87, warning icon 24 x 22 filled, title cap 11.5 amber `#D89327`, a divider under
  the title, body cap 12.3, an amber bar.
- **Ours:** right column x 1546-1876 from y 300: notice 330 x 69, outline triangle icon (about 16 px), title cap 10,
  no divider, body cap 12.6. The scan card and returns were not on any frame (no target, no Tactical Sensor), so their
  look is **not verified**.
- **Change:** scan and returns as cards with fill and corner brackets (concept 2), the returns' threat tally
  (`HOSTILE n`, `UNAWARE n`) may move to concept 2's THREATS place on the left (left 63, about y 556-641) under the
  mission, salvage and burn returns staying in the right card as RESOURCES (NEARBY); notice icon filled 24 x 22, title
  label step, a 1 px amber divider under it.
- **File:** `OcularHud.cs`, `CityHUD.uxml` (`oc-right`), `Ocular.uss`.

### H13. Device state: the side gauges go; concept 1 keeps them

- **Concept 1** (the Anchor open): the left edge gauge with its two lit segments stays (F05, F08), as do the rim arcs.
- **Ours** (`OcularFrameLines.Quiet`): gauges and side runs removed while the Anchor is up (`hud-17-device-left.png`).
- **Change:** keep the left gauge and rims in Device state (the workspace never reaches x < 890); remove only what the
  projected surface covers.
- **File:** `OcularMarks.cs`, `CityHud.cs` (Device state).

### H14. Reticle: close; minor

- Concept 2 A08: ring Ø 54, continuous, crossed by 4 ticks, centre dot 3 px, brackets at ±44 with inward ticks, arrow
  above, chevron below, 1.5 px `#90c0c2`/core `#d0f8fa`. Ours (`hud-09-reticle.png`): same parts and size; our ring is
  broken at the ticks. Change: continuous ring. File: `OcularMarks.cs`.

### H15. Needs (concept 1): close; minor

- Concept 1 E11 rows at y 902, 941, 979, 1018, label x 1533, cap **11.1**, bars 5.7 px `#50EDEA` with an accent line;
  ours rows 906-1020, label x 1556, **cap 13** (label step), bars 4 px. Matches well; add the plate fill (H3). Over
  capacity: ours paints the carry bar red; neither concept uses red anywhere: amber plus the word OVER would match
  (concept palette) and keep red for vitality. File: `Ocular.uss`, `OcularHud.cs`.

Concept 2's bottom-centre status tab (`+ LATTICE // OCULAR v3.7.2 │ TIR_NET: ONLINE │ ANCHOR SYNC: 100% +`) has no
counterpart by design: ARCHITECTURE puts the hotbar there and the link state in the mark and status block.

## 1.2 Defects in our HUD frames

| # | Defect | Where (1080p) | Frame | Fix and file |
| --- | --- | --- | --- | --- |
| HD1 | Communications lines over the mission block | x 20-480, y 115-166 over the box at 64, 124 | 1300-play, Berms | H1: `Ocular.uss:83` `left: auto; bottom: auto` |
| HD2 | Mission instruction cut with an ellipsis | `objective` 104-390, y 157 | all | H2: two wrapped lines, `OcularHud.cs` |
| HD3 | World mark label over the burn-risk card in the Berms: `SCAVENGER'S CAMP` and its diamond lie on `OUTSIDE WARD · CARRIED GEAR AT RISK`, `Load 61 / 30 kg · slowed 22 %` and `Treatments 3` | x 64-306, y 480-530 | 1300-14-pistol-drawn | The edge-pinned world mark must avoid the left-column cards: clamp its y outside `identity`, `burn-risk`, `burn-departure` boxes (or pin it to the compass edge). `CombatHud.cs` (world mark), `BurnHud.cs` (card place) |
| HD4 | XP bar red, hatched and marked critical at 0 XP | `xp-bar` 76-424, y 1028 | all | H5: thresholds off. `CombatHud.cs` |
| HD5 | Unreadable over sand at 13:00: `LEVEL UP · POINTS TO SPEND`, `XP`, the hint words `Anchor`/`Journal`/`Pause`, weapon block text | bottom left, y 981-1020; 1606-1868, y 866; 1430-1870, y 752-870 | 1300-play, armed | H3, H5, H7 |
| HD6 | Vitals crossed by bright scene objects (a lit sign square on `NANO`, a lamp line through `/ 102`) | 64-390, y 410-470 | 1300-play, 2030-play | stronger side band (H3); halo is on but too weak over a lamp |
| HD7 | The place label is drawn over the workspace's top-left corner in Device state (`ASIC GENERAL` on the panel in the frame Carl saw; in the latest build it clears the panel by 9 px only) | x 912-1008, y 74-91 vs panel top 75-100 | concept-3 source | In Device state hide the compass detail (heading and place) or keep it above the panel's projected top with a margin; `CityHud.UpdateAnchorOcclusion` tests group boxes, the place label belongs to `compass`: check it is tested with its tall box. `OcularHud.cs` / `CityHud.cs` |
| HD8 | Hotbar names and pictures too small to read the item | slots | all | H4 |

Larger Text, 1280 x 720, Reduced Motion and the scan card were not seen on any frame here: **not verified**.

---

# Part 2: the workspace with Inventory (for the inventory builder)

Rectified side by side: `content/ws-pair-ours-tune4.png` (latest) and `content/ws-pair-ours-c3src.png` (the frame
Carl saw). Concept 1's inner layout is `maps/concept-1-spec.md` 3.2; I checked its numbers on the rectified picture
(figure v 0.22-0.74, grid v 0.28-0.62, weapon section v 0.64-0.93, footer v 0.94-1.0: all within 0.01).

## 2.1 Item by item, worst first

### W1. The backpack grid is a sliver (defect)

- **Concept 1:** grid u 0.427-0.969, **v 0.280-0.620 (0.34 H)**: 5 columns x **3 full rows**, cells **0.1036 W x 0.108 H**
  (gaps 0.006 W, 0.008 H), cut 6, fill `#0B1B1C`, outline `#0C3537`-`#2B6D6E` 1-2 px, picture centred filling about
  75 %, count bottom right cap **0.0165 H**; selected cell outline 2 px `#B6FCFA`, fill `#0E3F3F`, glow about 6 px.
- **Ours:** `inventory-scroll` is **28 units tall (v 0.432-0.474, 0.042 H)**: only the bottoms of one row show
  (c3src: one row and a slice). Cells 74 x 78 units = **0.085 W x 0.118 H**, 6 columns, icon 56 units (0.064 W),
  count bottom right cap 0.0174 H (good), selected outline good.
- **Why:** the pack column gets 57 % of the body height (the item pane is `height: 43%`), and inside it the header,
  tools row, a 58-unit filter row, the `ALL ITEMS · 21 of 21 kinds` line and the hotbar strip (44 units) are all fixed,
  leaving 28 units for the grid.
- **Change:** the vertical budget in 2.2 below. Grid **v 0.300-0.615**, 5 columns x 3 rows visible (scroll for more)
  at **0.104 W x 0.097 H**, gaps 0.006 W / 0.0085 H, picture 0.075 W. If the hotbar strip must stay beside the grid
  (option B in 2.2): 6 columns at 0.088 W x 0.085 H.
- **File:** `A/Resources/Interface/Anchor.uss` (`#inventory-scroll`, `.inventory-tile`, the column split),
  `A/Scripts/PackPanel.cs` (strip placement, summary line), `A/Scripts/InventoryView.cs` (`AnchorInventoryLayout`
  column count).

### W2. The selected-item card is squeezed to half its width; its name is gone; its heading overlaps (defect, known)

- **Concept 1** (weapon section): **u 0.425-0.972 (0.547 W), v 0.639-0.933 (0.294 H)**, fill `#0B2126`, top corners
  cut ~20 px. Name `KAR-7C` **cap 0.0229 H** white `#F8FFFF` at u 0.442, v 0.664; type `ASSAULT RIFLE` cap 0.0147 H
  `#D1ECEF` on the same line; underline at v 0.698 to u 0.669; tag chip `PRIMARY` at the right end (u 0.855-0.939,
  v 0.650-0.680, fill `#0D6A60`, text cap 0.0156 H).
- **Ours:** `inventory-details` is **251.9 units wide (u 0.382-0.671, 0.290 W)**, v 0.610-0.909: the old
  `UI/CityHUD.uss:194` rule `.inventory-details { width: 252px; }` wins because `Anchor.uss:952` sets no width.
  Inside it: `details-title` ("Water Flask") is laid out **0.0 units wide** (the auto-width text in a shrinking flex row
  collapses: the ARCHITECTURE 5 lesson), so the card shows **no item name**; `Consumab|le` is cut by the `IN PACK`
  chip; the `Lock` button is 24 units wide and cuts its word; the water bar's value `+35` is placed at x 631.7, **outside
  the card** (right edge 583.7), floating in the empty right third; c3src also shows `RARITY COMMON` over the chip,
  `WATER`, `IN PACK`, `Consumable` and `Lock` drawn on top of each other, `W0.65 kg each` (label over value) and
  `Sta... no limit`.
- **Change:**
  1. `#modal.anchor-app #inventory-panel #inventory-details { width: auto; align-self: stretch; }` so it spans the
     right column (**u 0.39-0.975**).
  2. Heading in two lines, nothing shrinkable: line 1 the class tile (0.04 W square) and the **name at the title or
     value step (cap 0.021-0.024 H; concept 0.0229)**, `flex-shrink: 0`, measured width, ellipsis only past the card's
     width; the tag chip (`IN PACK · HOTBAR n`, `WORN · <slot>`) at the right end of line 1 as concept's `PRIMARY`;
     line 2 the kind (caption, `#D1ECEF`). Underline under line 1 to 0.45 of the card width.
  3. Actions (`Equip`, `Lock`/`Unlock`, `Unequip`) out of the heading: a row at the card's bottom right, each button
     sized to its measured word + 0.012 W padding, or only as footer hints (concept 1 has no buttons; its footer carries
     Equip, Compare, Mod, Drop).
  4. Body: picture column 0.30 W (concept's picture u 0.461-0.781 = 0.32 W), facts column the rest. Facts table:
     label column fixed 0.09 W, values right-aligned to the card edge; every bar value inside the card; the
     description `.af-wrap` at the facts column's width, at most three lines (the rest scrolls).
  5. Rarity (only where the data has it) right-aligned under the picture, as concept 2 B31, not over the picture's top.
- **File:** `Anchor.uss` (lines 952-1150), `A/Scripts/ItemDetailsView.cs` (`AnchorInspector` heading and body).

### W3. The figure: a small full-colour colonist where concept 1 has a large holographic body

- **Concept 1:** a translucent cyan figure (`#A7DFED`, saturated `#7FC3D2`, bright edges), **u 0.155-0.297, v
  0.221-0.742 (0.52 H tall)**, standing on an ellipse **u 0.157-0.297, v 0.723-0.749** right under the feet, with a
  perspective floor grid (u 0.101-0.365, v 0.666-0.820) that runs on into the beam.
- **Ours:** the live colonist in full colour (khaki, olive, skin: the cyan tint barely shows at 13:00), **head v 0.37,
  feet v 0.66 (0.29 H tall)**, in a picture box u 0.112-0.274, v 0.232-0.797 (the body fills only half its box); the
  floor rings sit at v 0.75-0.80, **0.10 H below the feet**; no floor grid.
- **Change:** frame the preview camera so the body fills its box (head at v 0.22, feet at v 0.74: about 1.8 x larger
  on screen); holographic treatment: desaturate fully and tint toward `#7FC3D2`, add a fresnel/edge light toward
  `#CFFBFF`, about 80 % opacity; the floor ellipse centred under the feet (v 0.725-0.75) with a faint perspective grid
  below it to v 0.82.
- **File:** `A/Scripts/CharacterPreview.cs` (framing, tint), `A/Scripts/PackPanel.cs` (`pack-figure-*`), `Anchor.uss`.

### W4. Backing and sections too thin: sand shows through, bands too bright

- **Concept 1:** backing `#0B2126`-`#13292E`, about 70 % over sky; sections and cells add a dark fill so their insides
  read about 90 %. Sampled on the rectified pictures: gap under the bar `#11272f`, empty right column `#0d2226`, bar band
  `#0f2327`, footer band `#254b55`.
- **Ours (13:00):** gap `#0e2024` (good), but **empty right column `#423e36`: sand through the panel**, bar band
  **`#173f43`** (brighter teal), footer **`#2e6766`** (brighter). `#pack-col` and `#inventory-details` have
  `background-color: rgba(0,0,0,0)`.
- **Change:** each section (figure, backpack, card) filled `--af-bg-panel-deep` (or `bg-panel`) inside its cut frame;
  the bar band and footer band one step darker (`bg-panel`, not a teal tint). The surface's own backing opacity by day
  is the Anchor rig's (`AnchorTuning` `backingDay`), not the inventory builder's file: report it to the rig owner if
  the empty areas still show sand after the section fills.
- **File:** `Anchor.uss`; rig: `A/Scripts/Interface/Anchor/AnchorTuning.cs` (not yours).

### W5. Application bar: nine whole labels (defect, known)

- **Concept 1:** band **v 0.075-0.180**, 7 tabs across u 0.052-0.970 (0.131 W each), icons v 0.084-0.127 (**about
  0.033 W**), labels **cap 0.0183 H**; active tab filled `#235B68`, 2 px outline `#27C6CB`, cut ~10 px, inner glow,
  label `#E3FFFF`; 1 px dividers `#2C4F5A` between inactive tabs.
- **Ours:** band v 0.081-0.172 (good); entries 88 units = **0.101 W**; icons 22 units = **0.025 W**; labels caption,
  **cap 0.0151 H**. Latest build: `DIAGNOSTI...` cut; the frame Carl saw: every label cut (`INVENT...`, `EQUIPM...`,
  `STA...`, `M...`) because the Ctrl caps took room. No dividers.
- **Measured label widths** (caption 14 units): INVENTORY 67.3, EQUIPMENT 68.6, IMPLANTS 59.3, STATS 36.0, CRAFT 38.6,
  MAP 25.3, JOURNAL 52.0, **DIAGNOSTICS 73.3**, ASSISTANT 64.0. The widest is **5.24 x the font size**.
- **Proposal (fractions of the panel width W):**

  | Part | Value | At W = 870 units |
  | --- | --- | --- |
  | Bar span | u 0.025-0.975 (0.95 W), Ctrl caps never drawn in the bar (keys stay in the footer hint and every entry's tooltip) | 826 |
  | Entry width | **0.1036 W** (nine equal entries, 0.002 W apart; the active entry keeps the same width) | 90 |
  | Icon | **0.030 W** square, centred, top 0.012 H under the band's top | 26 |
  | Label | font **0.0172 W** (cap about 0.0123 W = 0.0162 H; concept 0.0183 H), caps 500, letter-spacing 0, one line | 15 |
  | Widest label | DIAGNOSTICS = 5.24 x 0.0172 = **0.0901 W**, leaving **0.0068 W** each side | 78.4 + 2 x 5.9 |

  Every label is whole at this size; the rule for any size: label font ≤ (entry width − 0.012 W) / 5.24.
  **Larger Text** (x 1.25: font 0.0215 W, DIAGNOSTICS 0.113 W) cannot fit nine labels in one row. Proposal: under
  Larger Text the inactive entries show their icon only (0.036 W) and the active entry shows its label, widened to
  0.13 W (the other eight 0.1025 W); names stay in tooltips and the header. This is a design choice for Carl to
  confirm; the alternative is a taller two-line bar. `FitBar` should pick the mode from measured widths, never an
  ellipsis.
- Add the 1 px dividers between inactive entries (`cyan-faint`).
- **File:** `A/Scripts/LatticeShell.cs` (`FitBar`, bar build), `Anchor.uss` (`.anchor-app-entry`, `.anchor-bar-tight`).

### W6. Furniture concept 1 does not have takes the grid's room: two tool rows, a summary line, the hotbar strip

- **Concept 1:** under the backpack header comes the grid directly. (Concept 2 puts categories in a left column of its
  own, B13-B15; there is no room for a fourth column here.)
- **Ours:** search + CATALOG + List row (v 0.283-0.323), filter chips row (box v 0.338-0.426, 58 units: chips 26 high
  but the row reserves a second line), `ALL ITEMS ... 21 of 21 kinds · 72 items carried` (v 0.482-0.508), HOTBAR strip
  (v 0.520-0.586, cells 37 x 40 units = 0.043 W x 0.061 H). Chips are wide: ALL 72, SUPPLIES 108, SALVAGE 103,
  REFINED 103, MODS 87 units (0.083-0.124 W), so five fill the row.
- **Change:** one tools row 0.038 H tall: search 0.15 W (magnifier + field), the five chips at caption with 0.008 W side
  padding and no fixed minimum width (text widths about 20-57 units: chips 0.04-0.085 W), CATALOG and List as 0.03 W
  icon buttons (`sort`, `list-view`/`grid-view` icons) with their words in tooltips. Total about 0.55 W: fits the
  column's inner width (0.56 W). Drop the `ALL ITEMS` filter-name line (the active chip says it) and put
  `21 KINDS · 72 ITEMS` into the backpack header after the slots (caption). Element names stay (`pack-filter-name`,
  `pack-summary` can be hidden with inline display or moved).
- **File:** `A/UI/CityHUD.uxml` (inside `inventory-panel`), `Anchor.uss` (lines 565-690), `PackPanel.cs`.

### W7. Worn-kit boxes: unreadable empty glyphs, touching boxes, straight leaders

- **Concept 1:** 7 boxes 0.072 W x 0.086 H, outline 1.5 px `#4A8392`, fill `#0B1B1C`, cut ~6, each with an item picture;
  left column u 0.047-0.126, right u 0.300-0.393, about 0.05 H apart; **leader lines orthogonal runs joined by 45°
  segments**, 1 px `#4A8392`-`#8EDEED`, ending in a dot on the body part.
- **Ours:** 11 boxes (all real slots: good) 62 units = 0.071 W x 0.094 H; left five at a 78-unit pitch, **right six at
  a 62-unit pitch: touching, no gap**; empty boxes show the slot glyph as a cluster of tiny marks that does not read as
  a helmet, arms or boots (c3src and latest); leaders are single straight diagonals, several crossing the body.
- **Change:** boxes **0.064 W x 0.082 H** so six fit a column with gaps ≥ 0.015 H (six boxes + five gaps = 0.585 H, the
  figure section's height); empty box: the slot's own kit icon (`head`, `chest`, `arms`, `hands`, `legs`, `feet`,
  `back-pack`, `sling`, `waist`, `primary`, `secondary`) at 0.03 W, `cyan-dim`, centred; leaders `route = Elbow` (the
  kit's LeaderLine) from the box's inner edge, horizontal first, 45° into the dot.
- **File:** `PackPanel.cs` (`WornLayout`, `FigureBoxes`, leaders), `Anchor.uss` (`.pack-worn-*`).

### W8. Header: key chip after the title, title smaller, telemetry runs together

- **Concept 1:** title plate u 0.046-0.470, v 0.002-0.052, a dark bar with a slanted right end; a short dash, then the
  **`TAB` chip filled** `#307A84` (rounded ~4, text `#D4FFFF`) at u 0.076-0.143, then `//  LATTICE INVENTORY` cap
  **0.0239 H** `#D8FCFF`; close box u 0.929-0.968 (2 px outline, X); a header rule at v 0.072; nothing else.
- **Ours:** `ANCHOR` caption cyan (0.0151 H) `//` `INVENTORY` title (**0.0212 H**) then the `Tab` key cap (outline);
  on the right `LINK DEGRADED    WARD    13:00` and `NCU 2 / 6`, which read as one run of words.
- **Change:** application name at the value step (cap 0.024 H); the key chip before `//`, filled (`cyan-faint` fill,
  `cyan-dim` edge) as concept's; telemetry separated with ` · ` (or thin 1 px dividers): `LINK DEGRADED · WARD ·
  13:00`, white-dim. Keep `ANCHOR` (naming decision 1.1).
- **File:** `LatticeShell.cs` (header text), `Anchor.uss`.

### W9. Weapon inspection (not seen on any frame)

No capture of ours has a weapon selected, so this is the target only. The card at W2's size (u 0.39-0.975,
v 0.63-0.925). From concept 1, as fractions of the panel:

| Part | Concept 1 | Data in the game (APPS 3) |
| --- | --- | --- |
| Name line | `KAR-7C` cap 0.0229 H + `ASSAULT RIFLE` cap 0.0147 H, underline to u 0.669 | item name + kind |
| Chip | `PRIMARY` right end, fill `#0D6A60` | `WORN · PRIMARY` / `IN PACK` |
| Turning view | u 0.461-0.781, v 0.715-0.828 (**0.32 W x 0.113 H**), grey metal, no cyan tint | `details-view` (item camera) |
| Numbers | 5 rows u 0.823-0.954, pitch 0.037 H, cap 0.0174 H, label left `#D1ECEF`, value right `#E7F9FF`, 1 px dividers `#1E4A50`: DMG, ROF, RNG, ACC, WT | damage, rounds per minute, range, accuracy, weight: **all five are real**; condition and recoil as two short bars under them (concept 2 B35 style: track 10 px, fill `#65f6f4`) |
| Mod slots | 3 boxes u 0.457-0.553 / 0.576-0.671 / 0.695-0.791, v 0.851-0.896 (0.096 W x 0.045 H), 1.5 px `#4A8392`, icon inside, label under (cap 0.0101 H: too small, use caption) | the real slots: Grip, Barrel, Nano cell (pistol 3, rifle 2) |
| Leader lines | none in concept 1 | ARCHITECTURE asks for them: from each box's top to the part on the turning view (`TryItemPoint`), 1 px `cyan-dim`, Elbow route, dot on the part |

Concept 2's card (B26-B37) is the richer variant (class tile, big DMG/RPM/MAG numbers, four bars, MOD SLOTS (3/3) with
part pictures): use its big-number style only if the five rows do not fit. **Not verified** anywhere.
File: `ItemDetailsView.cs` (`AnchorInspector`), `CharacterPreview.cs` (item camera framing), `Anchor.uss`.

### W10. Footer: fewer, smaller hints; band too bright

- **Concept 1:** strip **u 0.356-0.991, v 0.939-1.0**, fill `#234852`; hints `[mouse] Equip`, `R Compare`, `F Mod`,
  `X Drop`, `Esc Close` (right-aligned), text `#CCE9F1` cap **0.0183 H**, key caps 1.5 px rounded squares. Concept 2
  adds credits (amber, cap 0.027 of its panel) and carried weight at the footer's left.
- **Ours:** u 0.360-0.980, v 0.922-0.989 (good); credits `200` amber and `61.0 / 30 kg OVER` (data step, cap 0.0197 H:
  good); hints `Enter Select`, `Tab Esc Close` at caption (**cap 0.0151 H**), key caps 20 units high.
- **Change:** hint words at the label step (cap 0.0197 H), key caps 0.034 H; for a selected item show the real verbs:
  mouse-left double-click `Equip`, `L Lock`, `3-0 Hotbar`, drag `Equip` (the kit has `mouse-left` and `mouse-right`
  icons), then `Tab Esc Close`; the band `bg-panel` (W4). The frame Carl saw also had a leading hint cut (`·hotbar`);
  the latest build drops whole hints (`FitHints`), keep it so.
- **File:** `LatticeShell.cs` (`AnchorHint`, footer), `PackPanel.cs` (`Hints`), `Anchor.uss`.

### W11. Backpack header: close; over-capacity colour

- **Concept 1:** `BACKPACK` cap 0.022 H `#F5FFFF`, `24 / 40 SLOTS` cap 0.0193 H `#BDF2F5`, bag icon and `34.2 / 60.0
  KG` right-aligned, a 1 px underline at v 0.260. **Ours:** BACKPACK title cap 0.0212 H, `21 / 40 SLOTS` label cap
  0.0197 H, bag icon and `38.7 / 30 kg OVER` amber, a red hatched weight meter at the right end; no underline.
  Matches in size. Change: add the underline; over capacity in **amber** (text, the word OVER, the meter's fill and
  hatch) rather than red: neither concept uses red, and amber is the kit's attention colour (the HUD's carry row the
  same, H15). Concept 2's `WEIGHT 32.4 / 60.0 kg` bar under the number is the model for the meter.
- **File:** `PackPanel.cs` (`pack-weight-meter` thresholds and tone), `Anchor.uss`.

## 2.2 Vertical budget for the Items page (fractions of H)

So that every concept 1 region gets its height with all the furniture the architecture keeps:

| Band | Concept 1 | Ours now | Proposed |
| --- | --- | --- | --- |
| Header plate | 0.002-0.052 | 0.014-0.075 | 0.010-0.062 |
| Application bar | 0.075-0.180 | 0.081-0.172 | 0.072-0.172 |
| Notice line (ours only) | | 0.174-0.204 | 0.174-0.196 (one line, only when there is a notice) |
| Sections start | 0.200 / 0.205 | 0.214 | **0.200** |
| Backpack header | 0.222-0.260 | 0.229-0.275 | 0.208-0.250, rule at 0.255 |
| Tools row (search, chips, sort, view) | none | 0.283-0.426 (two rows) | **0.262-0.300** (one row) |
| Grid, 3 rows | 0.280-0.620 | 0.432-0.474 | **0.310-0.615** |
| Summary line, hotbar strip | none | 0.482-0.586 | option A: strip under the figure (below); option B: strip at 0.585-0.625 with the grid at 0.305-0.575 (6 x 3 cells 0.088 W x 0.085 H) |
| Item card | 0.639-0.933 | 0.610-0.909 | **0.632-0.925**, u 0.39-0.975 |
| Footer | 0.939-1.000 | 0.922-0.989 | 0.935-0.992 |
| Figure section | u 0.028-0.402, v 0.200-0.899 | u 0.020-0.365, v 0.214-0.837 | u 0.020-0.380, v 0.200-0.840 (clear of the cut: the cut runs from (0.001, 0.849) to (0.352, 0.961)) |
| Hotbar strip, option A | none | | two rows of five cells **0.062 W x 0.040 H**, u 0.045-0.365, v 0.765-0.848, under the floor ellipse (at u 0.045 the cut is at v 0.863) |

Option A keeps concept 1's 5 x 3 grid at its size and is my recommendation; option B keeps the strip by the grid at
the cost of smaller cells. Either way the strip, search, filters, sort, list view and locking all stay (ARCHITECTURE
3.5).

## 2.3 Defects in our workspace frames

| # | Defect | Where (u, v) | Frame | Fix |
| --- | --- | --- | --- | --- |
| WD1 | Application labels cut: all of them in the frame Carl saw (`INVENT...`, `EQUIPM...`, `IMPLAN...`, `STA...`, `CRA...`, `M...`, `JOURN...`, `DIAGNO...`, `ASSISTA...`), `DIAGNOSTI...` in the latest | bar, v 0.13-0.16 | c3src, tune4 | W5 |
| WD2 | Item name laid out 0 units wide: the card has no name | `details-title` at u 0.45, v 0.63 | both | W2 (2) |
| WD3 | Card heading text overlapping: `Consumab` under the `IN PACK` chip, `Lock` cut; in c3src `RARITY COMMON`, `WATER`, `IN PACK`, `Consumable`, `Lock` on top of each other | u 0.39-0.67, v 0.63-0.70 | both | W2 |
| WD4 | Facts table label over value (`W0.65 kg each`), labels cut (`Sta...`) | u 0.53-0.66, v 0.83-0.90 | c3src | W2 (4) |
| WD5 | Card value outside the card (`+35` at u 0.73 while the card ends at 0.671) | u 0.73, v 0.70 | both | W2 (1), (4) |
| WD6 | Grid 28 units tall: no full row | v 0.432-0.474 | both | W1, 2.2 |
| WD7 | Right worn-kit column: six boxes touching | u 0.285-0.356, v 0.23-0.79 | both | W7 |
| WD8 | Telemetry reads as one phrase (`LINK DEGRADED WARD 13:00`) | u 0.63-0.84, v 0.03 | both | W8 |
| WD9 | Leading footer hint cut (`·hotbar`) | u 0.47-0.50, v 0.96 | c3src (fixed in tune4) | keep `FitHints` |
| WD10 | HUD place label drawn over the panel's corner | u 0.00-0.10, v 0.00-0.02 | c3src | HD7 (HUD builder) |
| WD11 | Sand through the panel's empty lower right | u 0.70-0.95, v 0.75-0.85 | tune4 | W4 |

## Not verified

- No frame with a **weapon selected**, the **scan card**, the **returns card**, the **survey disc** (no Cartography in
  the fixture), **Larger Text**, **1280 x 720**, or **Reduced Motion**: those items are targets from the concepts and the
  code, not comparisons.
- Frames are from build `comp3b` (20:15) and `ccheck1` (19:56). Other agents are changing these files now; line
  numbers cited (`Anchor.uss:952`, `Ocular.uss:83`, `CityHUD.uss:73`, `:194`) were read at about 20:55.
- The bar proposal's label widths are scaled from the measured caption-step widths (text width proportional to font
  size), not measured at 15 units; `FitBar` must measure.
- Cap heights include about 1 px of glow on the concept's letters; concept 2's small type (8-10 px caps) is below the
  12 px floor and is not to be copied down.
- The panel size: all workspace targets are fractions; if `SHOT-v2.md` PANEL changes the units per pixel, recompute
  the unit column, not the fractions.
