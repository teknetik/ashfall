# Ashfall vector kit: wordmark and icons

Track output for the Ashfall interface programme (24 Nov 2026). Everything here is drawn as original vector paths, built by script. No font outlines, no generated imagery, no third-party icons.

## Files

| File | What it is |
|---|---|
| `wordmark.svg`, `wordmark.json` | The ASHFALL wordmark. 9 fill paths (7 letters plus the two solid triangles in the A counters, marked `"role": "accent"`). viewBox 324.56 x 36, cap height 36. `variants.small` says to drop the accents below 24 px cap height. |
| `wordmark_small.svg` | The same mark without the accent triangles, for small sizes. |
| `icons.json` | 128 icons on a 24-unit grid, keyed by name, each with a `group`. |
| `sheet.html`, `sheet.png` | Preview: the wordmark (full and small), concept 1's Anchor tab bar, the Lattice vitals in both concept forms, concept 2b's category list, concept 1's key hints, the line/solid pairs, every icon at 24, 32 and 48 px, and all 128 together at 24 px. |
| `wordmark_overlay.html`, `wordmark_overlay.png` | The wordmark outline (red) over the 5x crop of concept 1, with the solid wordmark below it. |
| `review.html`, `ref/review.png` | Working aid: every icon at 96 px with the 2-unit margin box drawn. |
| `kit.py` | Path helpers: polyline, chamfered rect, circle as two arcs, arc, arc with arrowhead, crescent, n-gon, wrench head, rotate-and-fit (`fit`), stroke-to-outline (`stroke_poly`, for cut-outs), convex inset (`inset_convex`). |
| `icons.py` | The icon drawings. Edit here, never in the JSON. |
| `wordmark.py` | Wordmark geometry from measurements of concept 1. |
| `build_icons.py` | Writes `icons.json` and checks every path: allowed commands, fill rule, the margin (including mitre tips and square caps), half-unit grid. |
| `build_sheet.py`, `overlay.py`, `review.py` | Write the preview pages. |
| `build.sh` | Rebuilds everything and screenshots `sheet.png` and `wordmark_overlay.png` with headless Chromium. `shoot_review.sh` renders the 96 px review. |
| `ref/` | Enlarged concept crops (`make_crops.sh`, `make_wordmark_crops.sh`) and `measure_wordmark.py`, which measured the lettering. |

Rebuild: `bash build.sh` (Python 3 standard library only, plus `chromium` for the screenshots). `measure_wordmark.py` needs `uv run --with pillow --with numpy`.

## Format

```json
"waypoint": {"viewBox": 24, "group": "hud", "paths": [
  {"d": "M 12 3.5 L 20.5 12 L 12 20.5 L 3.5 12 Z", "mode": "stroke", "width": 1.5},
  {"d": "M 10.5 10.5 L 13.5 10.5 L 13.5 13.5 L 10.5 13.5 Z", "mode": "fill", "width": 0}]}
```

- Path data uses absolute `M L A Q Z` only (the parser may also accept `H V C`; none are used). Numbers are separated by spaces, with at most two decimals.
- Arcs have rotation 0 and `rx = ry`. Circles are two arcs. One quadratic curve pair exists, in `eye`.
- **Strokes:** width 1.5 (a few inner details are 1), square caps, mitre joins, **mitre limit 4**. The Unity `VectorPath` drawer must set `Painter2D.miterLimit = 4` and `lineJoin = LineJoin.Miter` explicitly. Painter2D's `LineCap` has only Butt and Round (to my knowledge, not checked against the installed Unity), so square caps need the drawer to extend each open sub-path's first and last segment by half the stroke width and draw with Butt. The energy bolt's top and bottom points exceed the limit and fall back to bevels, as in SVG; other sharp joins (the eye corners, the heat flame, the threat corners) are under it and draw as mitres.
- **Fills:** `width: 0`. Default rule nonzero, no holes. A fill path with `"rule": "evenodd"` contains holes as later sub-paths, all strictly inside the first; draw it with `Painter2D.Fill(FillRule.OddEven)`. Nine solids use this (armour, implant, consumables, mission, misc, water, carry, shield and heat solids).
- `wordmark.json` uses the same path objects with `"viewBox": {"width", "height"}` and an extra `letter` key.

## Grid rules and how they are kept

The grid is 24 x 24 with a 2-unit clear margin. `build_icons.py` computes the full outline of every stroke (edge offsets, square caps, mitre tips under the limit of 4, bevels above it) and fails any icon whose ink leaves 2..22. All 128 pass. Diamonds, triangles and other sharp shapes were pulled in so their mitre tips land on the margin (diamond 3.25..20.75, triangle apex 4.5). Hand-placed vertices sit on half units; computed geometry (arcs, rotated shapes, n-gons, outsets) is reported, not failed.

## Icon names

- **apps (11):** inventory, inventory-solid (the active tab), equipment, implants, stats, craft, map, journal, diagnostics, assistant, options
- **categories (16):** primary, secondary, armour, implant, consumables, materials, mission, misc, each with a `-solid` pictogram
- **meters (20):** heart (solid by the brief) and heart-outline; energy, water, food, carry, shield, regen, exposure, level, heat, each with a `-solid` pictogram
- **hud (33):** objective, waypoint, checkbox-empty, checkbox-done, compass-caret (solid), threat, hostile, neutral, civilian, scan, link, signal-0 to signal-4, sun, moon, dust, clock, pin, lock, unlock, radio, speaker, warning, critical, info, fire-single, fire-burst, fire-auto, condition, keycap
- **controls (23):** mouse-left, mouse-right, mouse-wheel, close, search, sort, filter, grid-view, list-view, compare, drop, equip, modify, inspect, rotate, back, forward, up, down, plus, minus, check, credits
- **places (7):** trade, bench, terminal, loot, home, bed, save
- **body (13):** head, eye, chest, arms, hands, wrist, waist, legs, feet, **back-pack** (the "back" slot: `back` is taken by the control chevron), holster, sling, pouch
- **parts (5):** muzzle, optic, cell, grip, module

Line or solid: the concepts draw every meter and category pictogram solid. Use the `-solid` names in the vitals, the weapon block and the category list, and the line names in dense lists, tooltips and the HUD frame. Tabs use the line icon, and the active tab uses `inventory-solid` (only Inventory has a solid tab icon so far).

Decisions that go beyond the brief:

- `threat` draws only the corners of its triangle, as a targeting frame. `warning` is the closed triangle with the same bar and dot.
- `neutral` has a short dash inside its diamond, which sets it apart from `waypoint` (a square dot) and `hostile` (a cross).
- `critical` is an octagon with a vertical bar and a dot, matching `warning`.
- In the `signal-N` icons, lit bars are solid fills and unlit bars are 1-unit outlines.
- `credits` is a coin with an angular C crossed by a bar.
- `exposure` is nanotech contamination: a cluster of three hex cells shedding grains. No trefoil.
- `heat` (burn-zone heat) is an angular flame; `exposure` doubles as the nanite dose meter.
- `fire-single`, `fire-burst`, `fire-auto` are cartridges (1, 3, and 3 over a feed arrow); `condition` is a plate with a crack.
- `keycap` is the frame for a single-character key hint; the letter is set as text over it. Wide keys (Esc, Space) should use a 9-slice frame in the chrome with the same 2.5-unit corner cut; the sheet draws one as a stand-in.
- The implants app is the diamond with a core node (concept 1 tab). The implant category is a chip with pins on two sides (concept 2b) carrying the same core node, so they read as one family. `module` keeps the plain chip with pins on one side.
- `sling` is the slot as worn: head and shoulders with the band across the chest. A rifle with a strap was tried three ways and turned to mush at 24 px.
- `arms` is a pair of bracers, as in concept 1's slot picture.

## Wordmark

The wordmark was measured in concept 1's source pixels with `ref/measure_wordmark.py`: cap top y=19, baseline y=55, stems 11 px, bars 7.6 px, and the A legs run 0.66 px across for each pixel down. It was then drawn as clean geometry:

- The A has a flat 10-unit apex, no crossbar, and a solid triangle low in the counter. The triangle's sides run parallel to the legs.
- The S has rounded outer corners (radius 7.6) and tight inner corners (2.5). Its top-right and bottom-left terminals are square cut, as in the concept.
- The terminals of the F bars and the L feet are cut on the same 0.66 slant as the A legs.

The overlay matches the concept within about half a source pixel on every edge checked. Both accent triangles are pale cyan. The orange on the second A in concept 1 is the ember streak that crosses the F, A and L, not a second accent colour; the `accent` role lets the game tint them if that is wanted.

## Review fixes applied (24 Nov 2026, second pass)

1. `primary` redrawn as concept 2b's diagonal rifle (35 degrees): `primary-solid` silhouette and a line version (box, stock, single-stroke barrel, grip and magazine).
2. `arms` is now a pair of tapered bracers; `muzzle` turned into a barrel, a brake with a slanted port and a flash, so arms, cell and muzzle no longer share a pill shape.
3. `wrist` is the Anchor (screen module with its band), `waist` a utility belt with buckle and two pouches; the chip motif is kept for `module` and `implant` only.
4. `head` is a side-profile helmet.
5. `scan` is corner brackets with a sweep line and a target point.
6. `craft` is a symmetric X: both handles low, wrench jaw top left, screwdriver blade top right.
7. `misc` is a bolt in profile beside a nut, at full size.
8. `loot` is a chest with its lid thrown back and contents showing.
9. `home` is a roof slab with overhang, one door and one window.
10. `unlock`: body moved right, shackle swung open to the left, its free leg clear of the body.
11. `holster` shows the pistol (as in `secondary`) half sheathed; `sling` see above; `grip` is a vertical foregrip with finger grooves under a rail.
12. `exposure` is a hex-cell cluster with grains.
13. `drop` is an arrow onto a ground line; `compare` a balance; `equip` an arrow entering the open corner of a slot frame.
14. Solid pictograms added for every meter and category and for the active Inventory tab; heart-outline added.
15. Vitals rows rebuilt to the concept forms: left block as concept 2a (icon, label, four-segment bar, value: vitality, nano, heat, dose), bottom-right block as concept 1 (icon, label over a continuous thin bar, value at right: energy, hydration, nutrition, carry).
16. `equipment` is a chamfered badge; the active tab is cut on both left corners and the top right.
17. The margin check now includes mitre tips and caps; every overshoot was fixed (bench, warning, food, threat, assistant, water, pin, filter, and the diamonds, eye and filter it also found).
18. Mitre limit 4 is stated for the Unity drawer (Format above).
19. `optic` lost its mount.
20. Added `heat`, `fire-single/burst/auto`, `condition`, `keycap`.
21. Implant app and category unified by the core node (see decisions).
22. Wordmark accent colour confirmed (above); small variant added.

## Not verified

- Nothing here has been drawn in Unity. Painter2D arc direction, mitre limit, square caps and `FillRule.OddEven` are assumed to behave as their SVG counterparts.
- Judged in Chromium at 24, 32, 48 and 96 px on a dark teal ground only, with 24 px nearest-neighbour enlargements. Not checked over bright sand, at UI scales below 1, or with the game's own font.
- The tab bar, vitals and hints on the sheet use the Sofia Sans files from `design/fonts/` as a stand-in. They show that the icons sit together, not the final layout.

## Open issues (weakest first)

1. `holster`: reads as a pistol and a box rather than a holster at 24 px.
2. `sling`: works as "strap across the body" but is close in silhouette to `civilian`.
3. `arms`: the pair of bracers is clear at 32 px and above; at 24 px it can read as two cups.
4. `equip`: an arrow into a frame corner, which some may read as "collapse".
5. `grip`: rail plus foregrip reads as a part, but not obviously a grip, at 24 px.
6. `chest` and `armour` are both vests by design and differ in detail, not silhouette.
7. Only Inventory has a solid tab icon; the other tabs have line icons only.

## Licence

Original work for Ashfall: the drawings, scripts and measurements in this folder. The reference crops in `ref/` are cut from the programme's own concept images in `../../concepts/`. The preview pages load the Sofia Sans files from `../fonts/` (SIL Open Font License; see that folder).
