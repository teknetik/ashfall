# Concept 2 measured: ocular HUD and Anchor workspace

Measured 24 November 2026 from `concepts/concept-2-ocular-hud-and-device.png` (1672 × 941). It is a reference for
rebuilding the picture, not a statement of what the game can show (section F) and not a decision on conflicts with
concept 1 (section G gives recommendations only).

## 0. Sources, coordinates and method

| Picture | Size | Where it is in the full image |
|---|---|---|
| `concept-2a-ocular-hud.png` (top half: third-person ocular HUD) | 1672 × 452, aspect **3.70 : 1** | rows 0–451 |
| separator line (presentation only, not part of either design) | 1672 × 3 | rows 452–454 |
| `concept-2b-anchor-device.png` (bottom half: wrist device and projected workspace) | 1672 × 486, aspect **3.44 : 1** | rows 455–940 (2b y + 455 = full-image y) |
| `concept-2b-panel-rectified-deskewed.png` (projected panel flattened to a rectangle) | 2400 × 900, aspect **2.67 : 1** | scratch, see below |

- **The top half is not squeezed.** The reticle ring is 47 × 47 px, the body glyph and lettering have normal proportions,
  so the strip is a 3.70 : 1 crop, not a 16:9 frame squashed vertically. Section A therefore gives three forms:
  normalised coordinates of the strip (0–1 on each axis); the box **stretched** to 1920 × 1080 (x × 1.1483, y × 2.389,
  what the task asked for, distorts shapes); and the **uniform** size at 1080p (both axes × 1.1483) with an offset from
  the edge the element hangs on. Build from the uniform column: elements keep their size and their distance from their
  own screen edge; left/right-centre items (threats, scan card, resources) keep their offset from the vertical centre.
- Text "cap height" is the measured height of capitals/digits in source pixels, then × 1.148 for 1080p.
- Colours were sampled with numpy over small regions (mean, plus the brightest pixel for glowing strokes). They are
  sRGB as stored in the PNG, after the generator's tonemapping and JPEG-like softening. Thin strokes never reach their
  "true" core colour in a sample, so for strokes the brightest pixel is the better design value.
- Working files (scripts, ruled crops, icon crops) are in the session scratchpad
  `/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/c2spec/`
  and `.../scratchpad/concepts/crops2/`. They can be cleared by a reboot; every crop in section E lists its source
  box so it can be re-cut with `magick <src> -crop WxH+X+Y +repage -filter Lanczos -resize S% out.png`.
- The rectified panel was made by an earlier agent of this track with `-distort Perspective` plus a deskew; the
  exact control points it used were not recorded. Its aspect (2.67) matches the source quad's mean width / mean height
  (1186 / 445 = 2.67). A small residual remains: the app-bar labels rise about 15 px from left to right across the
  panel (0.6°), and rows near the left edge are 3–5 % taller than near the right. Treat panel-local values as ±1 %.
- **Not verified:** the typefaces were described, not identified; the panel pose depends on an assumed lens; the
  left panel edge is partly hidden by the glove (±3 px); icon meanings marked "smeared" are guesses; the vector
  frame points were read from 3–5× ruled crops to about ±1 source px. Nothing here was rebuilt and compared yet.

## A. Top half: the ocular HUD (Lattice)

### A.1 Global look

- **Line work:** hairlines with a core of 2 px at source (≈ 2 px at 1080p), core colour `#bdf1fd`–`#c3ffff`, a soft
  halo of 1–3 px at about 25–35 % of the core (profile across the compass line: 13 / **247 / 347** / 86 / 8).
  Edge gauges and the status-tab top line are brighter and 3 px wide.
- **Backings:** almost none. The only filled shapes are the mode label, the card interiors and the bottom status tab.
  Card interiors measure `#040e10`–`#041315`; over the scene they behave like **`#021012` at 55 % (status tab) to about
  90 % (scan card, weapon block)** opacity. A faint square grid shows inside cards: pitch 16–17 px at source
  (≈ 19 px at 1080p), contrast 2–4 levels out of 255.
- **Lens vignette:** corners fall to `#060402`–`#0a0603`; the left 100 px and right 150 px of the frame sit at
  `#03090a`–`#05090a` against a mid-frame scene of `#443c43`. It is strong: about −80 % luminance at the edges, which
  is what lets thin lines read without plates.
- **Corners:** 45° chamfers, 4–8 px at source; several cards draw the outline faintly and the four corners as brighter
  L-brackets 10–14 px long.
- **Lettering:** two faces. (1) A squarish, slightly condensed technical grotesque in capitals for labels and numbers
  (DIN 1451-like; straight-sided O, flat-topped digits, tabular figures). (2) A plain humanist/neo-grotesque in mixed
  case for proper names and values ("Courier Droid", "Scrap Metal", "Return to East Gate"). The wordmark is a third,
  extended geometric face with a crossbar-less triangular A. Tracking on capitals ≈ +5 %, on the wordmark ≈ +60 %.
- **Sizes are small.** At 1080p most labels come out at 9–11 px cap height and the status line at 9 px. That is below
  comfortable reading in play; scale up (12–13 px cap minimum) rather than copy the sizes.

### A.2 Element geometry

`2a px` boxes are inclusive pixel ranges in the 1672 × 452 strip.

| id | 2a px (x0,y0)-(x1,y1) | normalised x0, y0, x1, y1 | 1080p stretched box | uniform size at 1080p (w × h) | anchor: offset at 1080p |
|---|---|---|---|---|---|
| A01 wordmark ASHFALL | 73,17-329,38 | 0.044, 0.038, 0.197, 0.084 | 84,41-378,91 | 294 × 24 | left 84, top 20 |
| A01b wordmark sub-line | 162,51-319,59 | 0.097, 0.113, 0.191, 0.131 | 186,122-366,141 | 180 × 9 | left 186, top 59 |
| A02 mode label box | 38,88-288,122 | 0.023, 0.195, 0.172, 0.270 | 44,210-331,292 | 287 × 39 | left 44, top 101 |
| A02a mode eye icon | 48,98-75,113 | 0.029, 0.217, 0.045, 0.250 | 55,234-86,270 | 31 × 17 | left 55, top 113 |
| A02b mode text | 85,99-276,114 | 0.051, 0.219, 0.165, 0.252 | 98,237-317,272 | 219 × 17 | left 98, top 114 |
| A03 mission block (all) | 55,140-306,223 | 0.033, 0.310, 0.183, 0.493 | 63,335-351,533 | 288 × 95 | left 63, top 161 |
| A03a mission bracket "[" | 55,140-64,158 | 0.033, 0.310, 0.038, 0.350 | 63,335-73,378 | 10 × 21 | left 63, top 161 |
| A03b mission header text | 70,144-214,156 | 0.042, 0.319, 0.128, 0.345 | 80,344-246,373 | 165 × 14 | left 80, top 165 |
| A03c mission header rule | 135,159-306,161 | 0.081, 0.352, 0.183, 0.356 | 155,380-351,385 | 196 × 2 | left 155, top 183 |
| A03d objective diamond | 72,168-91,187 | 0.043, 0.372, 0.054, 0.414 | 83,401-104,447 | 22 × 22 | left 83, top 193 |
| A03e objective title | 96,171-237,182 | 0.057, 0.378, 0.142, 0.403 | 110,409-272,435 | 162 × 13 | left 110, top 196 |
| A03f checkbox 1 | 95,192-107,204 | 0.057, 0.425, 0.064, 0.451 | 109,459-123,487 | 14 × 14 | left 109, top 220 |
| A03g sub-objective 1 | 115,193-240,205 | 0.069, 0.427, 0.144, 0.454 | 132,461-276,490 | 144 × 14 | left 132, top 222 |
| A03h checkbox 2 | 95,211-107,222 | 0.057, 0.467, 0.064, 0.491 | 109,504-123,530 | 14 × 13 | left 109, top 242 |
| A03i sub-objective 2 | 115,211-238,223 | 0.069, 0.467, 0.142, 0.493 | 132,504-273,533 | 141 × 14 | left 132, top 242 |
| A04 threat scan (all) | 55,240-191,314 | 0.033, 0.531, 0.114, 0.695 | 63,573-219,750 | 156 × 85 | left 63, centre-y +59 |
| A04a threats bracket "[" | 55,240-63,258 | 0.033, 0.531, 0.038, 0.571 | 63,573-72,616 | 9 × 21 | left 63, centre-y +26 |
| A04b threats header | 69,244-190,257 | 0.041, 0.540, 0.114, 0.569 | 79,583-218,614 | 139 × 15 | left 79, centre-y +28 |
| A04c row HOSTILE | 83,266-160,277 | 0.050, 0.588, 0.096, 0.613 | 95,636-184,662 | 88 × 13 | left 95, centre-y +52 |
| A04d row NEUTRAL | 83,283-164,294 | 0.050, 0.626, 0.098, 0.650 | 95,676-188,702 | 93 × 13 | left 95, centre-y +72 |
| A04e row CIVILIAN | 83,301-163,312 | 0.050, 0.666, 0.097, 0.690 | 95,719-187,745 | 92 × 13 | left 95, centre-y +92 |
| A05 vitals block (all) | 55,339-501,433 | 0.033, 0.750, 0.300, 0.958 | 63,810-575,1035 | 512 × 108 | left 63, bottom 22 |
| A05a body frame | 55,339-120,431 | 0.033, 0.750, 0.072, 0.954 | 63,810-138,1030 | 75 × 106 | left 63, bottom 24 |
| A05b body glyph | 69,344-105,427 | 0.041, 0.761, 0.063, 0.945 | 79,822-121,1020 | 41 × 95 | left 79, bottom 29 |
| A05c VITALS tab label | 138,339-179,349 | 0.083, 0.750, 0.107, 0.772 | 158,810-206,834 | 47 × 11 | left 158, bottom 118 |
| A05d heart icon | 144,362-159,374 | 0.086, 0.801, 0.095, 0.827 | 165,865-183,894 | 17 × 14 | left 165, bottom 90 |
| A05e value 110 | 172,362-197,374 | 0.103, 0.801, 0.118, 0.827 | 198,865-226,894 | 29 × 14 | left 198, bottom 90 |
| A05f O2 glyph | 145,385-159,398 | 0.087, 0.852, 0.095, 0.881 | 167,920-183,951 | 16 × 15 | left 167, bottom 62 |
| A05g value 98 | 172,384-191,397 | 0.103, 0.850, 0.114, 0.878 | 198,918-219,949 | 22 × 15 | left 198, bottom 63 |
| A05g2 % unit | 193,387-203,396 | 0.115, 0.856, 0.121, 0.876 | 222,925-233,946 | 11 × 10 | left 222, bottom 64 |
| A05h radiation icon | 144,408-159,421 | 0.086, 0.903, 0.095, 0.931 | 165,975-183,1006 | 17 × 15 | left 165, bottom 36 |
| A05i value 0.02 | 172,407-206,420 | 0.103, 0.900, 0.123, 0.929 | 198,972-237,1004 | 39 × 15 | left 198, bottom 37 |
| A05i2 mSv unit | 210,410-231,418 | 0.126, 0.907, 0.138, 0.925 | 241,980-265,999 | 24 × 9 | left 241, bottom 39 |
| A05j bar icon column | 266,347-278,423 | 0.159, 0.768, 0.166, 0.936 | 305,829-319,1011 | 14 × 87 | left 305, bottom 33 |
| A05k label HEALTH | 292,348-332,357 | 0.175, 0.770, 0.199, 0.790 | 335,832-381,853 | 46 × 10 | left 335, bottom 109 |
| A05l label STAMINA | 292,369-338,378 | 0.175, 0.816, 0.202, 0.836 | 335,882-388,903 | 53 × 10 | left 335, bottom 85 |
| A05m label HYDRATION | 292,390-352,399 | 0.175, 0.863, 0.211, 0.883 | 335,932-404,953 | 69 × 10 | left 335, bottom 61 |
| A05n label NUTRITION | 292,412-347,420 | 0.175, 0.912, 0.208, 0.929 | 335,984-398,1004 | 63 × 9 | left 335, bottom 37 |
| A05o bar HEALTH track | 362,351-455,357 | 0.217, 0.777, 0.272, 0.790 | 416,839-522,853 | 107 × 7 | left 416, bottom 109 |
| A05p bar STAMINA track | 362,371-455,377 | 0.217, 0.821, 0.272, 0.834 | 416,886-522,901 | 107 × 7 | left 416, bottom 86 |
| A05q bar HYDRATION track | 362,392-455,398 | 0.217, 0.867, 0.272, 0.881 | 416,937-522,951 | 107 × 7 | left 416, bottom 62 |
| A05r bar NUTRITION track | 362,414-455,420 | 0.217, 0.916, 0.272, 0.929 | 416,989-522,1004 | 107 × 7 | left 416, bottom 37 |
| A06 compass tape (line + ticks) | 611,31-1059,44 | 0.365, 0.069, 0.633, 0.097 | 702,74-1216,105 | 514 × 15 | centre-x −1, top 36 |
| A06a compass labels row | 633,15-1027,26 | 0.379, 0.033, 0.614, 0.058 | 727,36-1179,62 | 452 × 13 | centre-x −7, top 17 |
| A06b compass waypoint diamond | 861,19-879,36 | 0.515, 0.042, 0.526, 0.080 | 989,45-1009,86 | 21 × 20 | centre-x +39, top 22 |
| A06c place label THE WARD | 763,55-848,67 | 0.456, 0.122, 0.507, 0.148 | 876,131-974,160 | 98 × 14 | centre-x −35, top 63 |
| A06d place tag [HUB] | 866,54-909,70 | 0.518, 0.119, 0.544, 0.155 | 994,129-1044,167 | 49 × 18 | centre-x +59, top 62 |
| A07 clock / weather box | 1393,10-1623,58 | 0.833, 0.022, 0.971, 0.128 | 1600,24-1864,139 | 264 × 55 | right 56, top 11 |
| A07a sun icon | 1408,19-1440,50 | 0.842, 0.042, 0.861, 0.111 | 1617,45-1654,119 | 37 × 36 | right 266, top 22 |
| A07b TIR // THE WARD | 1465,19-1559,28 | 0.876, 0.042, 0.932, 0.062 | 1682,45-1790,67 | 108 × 10 | right 130, top 22 |
| A07c 18:42 | 1466,37-1500,48 | 0.877, 0.082, 0.897, 0.106 | 1683,88-1722,115 | 39 × 13 | right 198, top 42 |
| A07d 26°C | 1532,37-1561,48 | 0.916, 0.082, 0.934, 0.106 | 1759,88-1793,115 | 33 × 13 | right 127, top 42 |
| A07e signal bars | 1592,32-1612,49 | 0.952, 0.071, 0.964, 0.108 | 1828,76-1851,117 | 23 × 20 | right 69, top 37 |
| A08 reticle (all) | 791,203-881,281 | 0.473, 0.449, 0.527, 0.622 | 908,485-1012,671 | 103 × 90 | centre-x 0, centre-y +18 |
| A08a reticle ring | 813,217-860,264 | 0.486, 0.480, 0.514, 0.584 | 934,518-988,631 | 54 × 54 | centre-x +1, centre-y +17 |
| A09 world waypoint diamond | 968,219-993,244 | 0.579, 0.485, 0.594, 0.540 | 1112,523-1140,583 | 29 × 29 | world-anchored (+166, +6 from centre here) |
| A09a waypoint distance 42 m | 966,251-996,261 | 0.578, 0.555, 0.596, 0.577 | 1109,600-1144,624 | 34 × 11 | under the diamond, gap 8 |
| A10 scan result card | 1356,80-1634,198 | 0.811, 0.177, 0.977, 0.438 | 1557,191-1876,473 | 319 × 136 | right 44, centre-y −100 |
| A10a SCAN RESULT header | 1376,87-1476,99 | 0.823, 0.192, 0.883, 0.219 | 1580,208-1695,237 | 115 × 14 | right 225, centre-y −153 |
| A10b portrait frame | 1370,108-1462,189 | 0.819, 0.239, 0.874, 0.418 | 1573,258-1679,452 | 106 × 93 | right 241, centre-y −89 |
| A10c name Courier Droid | 1473,109-1581,122 | 0.881, 0.241, 0.946, 0.270 | 1691,260-1816,292 | 124 × 15 | right 104, centre-y −127 |
| A10d rows block | 1474,136-1586,188 | 0.882, 0.301, 0.949, 0.416 | 1693,325-1821,449 | 129 × 60 | right 99, centre-y −73 |
| A11 resources card | 1387,212-1626,317 | 0.830, 0.469, 0.972, 0.701 | 1593,507-1867,757 | 274 × 121 | right 53, centre-y +44 |
| A11a RESOURCES (NEARBY) header | 1406,218-1561,232 | 0.841, 0.482, 0.934, 0.513 | 1615,521-1793,554 | 178 × 16 | right 127, centre-y −1 |
| A11b row 1 | 1410,244-1607,257 | 0.843, 0.540, 0.961, 0.569 | 1619,583-1845,614 | 226 × 15 | right 75, centre-y +28 |
| A11c row 2 | 1410,269-1607,282 | 0.843, 0.595, 0.961, 0.624 | 1619,643-1845,674 | 226 × 15 | right 75, centre-y +57 |
| A11d row 3 | 1411,295-1607,308 | 0.844, 0.653, 0.961, 0.681 | 1620,705-1845,736 | 225 × 15 | right 75, centre-y +87 |
| A12 weapon block (all) | 1260,346-1621,427 | 0.754, 0.765, 0.969, 0.945 | 1447,827-1861,1020 | 415 × 93 | right 59, bottom 29 |
| A12a rifle outline glyph | 1325,363-1483,408 | 0.792, 0.803, 0.887, 0.903 | 1522,867-1703,975 | 181 × 52 | right 217, bottom 51 |
| A12b ammo in magazine 30 | 1508,358-1543,382 | 0.902, 0.792, 0.923, 0.845 | 1732,855-1772,913 | 40 × 28 | right 148, bottom 80 |
| A12c reserve 270 | 1565,358-1599,373 | 0.936, 0.792, 0.956, 0.825 | 1797,855-1836,891 | 39 × 17 | right 84, bottom 91 |
| A12d AUTO chip | 1506,395-1558,416 | 0.901, 0.874, 0.932, 0.920 | 1729,944-1789,994 | 60 × 24 | right 131, bottom 41 |
| A12e bullet pips (3) | 1575,387-1605,414 | 0.942, 0.856, 0.960, 0.916 | 1809,925-1843,989 | 34 × 31 | right 77, bottom 44 |
| A12f slider under rifle | 1300,410-1371,415 | 0.778, 0.907, 0.820, 0.918 | 1493,980-1574,992 | 82 × 6 | right 346, bottom 42 |
| A13 status line tab | 604,406-1069,433 | 0.361, 0.898, 0.639, 0.958 | 694,970-1228,1035 | 534 × 31 | centre-x +1, bottom 22 |
| A13a + LATTICE // OCULAR v3.7.2 | 640,416-769,424 | 0.383, 0.920, 0.460, 0.938 | 735,994-883,1013 | 148 × 9 | centre-x −151, bottom 32 |
| A13b TIR_NET: ONLINE | 803,416-886,424 | 0.480, 0.920, 0.530, 0.938 | 922,994-1017,1013 | 95 × 9 | centre-x +10, bottom 32 |
| A13c ANCHOR SYNC: 100% + | 921,416-1029,424 | 0.551, 0.920, 0.615, 0.938 | 1058,994-1182,1013 | 124 × 9 | centre-x +160, bottom 32 |

### A.3 Element content and styling

Cap = capital/digit height at source → at 1080p (× 1.148). Colours: text mean / brightest.

| id | exact text (case as drawn) | lettering | cap src → 1080p | colour | stroke, backing, corners, glow |
|---|---|---|---|---|---|
| A01 | `ASHFALL` | extended geometric caps, A without crossbar (open triangle with a notch), very wide tracking: 7 letters over 256 px, advance ≈ 1.75 × cap | 21 → 24 | `#e9e9e7` / `#ffffff` | no backing; a hand-drawn copper swash scribbles behind the lower half and the sub-line (`#994826` peak, mostly `#200d05`–`#7b422a`, ≈ 1 px strokes) |
| A01b | `TIR // MID-RIM SECTOR` | small caps grotesque, tracking ≈ +25 % | 8 → 9 | `#9a948f` / `#f1e5de` (warm grey) | none |
| A02 | `Ocular HUD (Brain Interface)` with an eye icon | mixed-case grotesque, medium | 12 (H) → 14 | text `#d7edef`, icon `#b6eef0` | **plate** `#0c3031`–`#093739` ≈ 85 %, outline `#8ab4b6` 1.5 px, chamfer TL and BR ≈ 6 px, a brighter 30 px highlight on the top edge at the left. It looks like a caption of the concept sheet, not part of the HUD (compare the identical chip in 2b). |
| A03a / A04a | `[` drawn as a bracket line | — | 18 tall | `#7cc7c6` / `#abffff` | 2 px |
| A03b | `MISSION // ACTIVE` then a short amber dash (`#d4a578`, 4 × 2 px at 225,148) | caps grotesque | 11 → 13 | `#9dcabc` / `#d7fff9` (pale mint-cyan) | hairline rule A03c runs right from x 135 under the header, `#61a7ab`-ish, fading |
| A03d | diamond: outline diamond with a filled centre dot | — | 15 × 14 | `#ceb776` / `#fff69b` (gold) | 1.5 px |
| A03e | `Return to East Gate` | mixed case grotesque, medium | 10 → 11 | `#d8ddde` / `#ffffff` | none |
| A03f/h | empty squares | — | 12 × 12 | `#6e898c`–`#839a9a` | 1.5 px, square corners |
| A03g/i | `Speak to Ward Officer`, `Collect supplies (0/3)` | mixed case grotesque, regular | 9 → 10 | `#a6b0b0`–`#b5bebf` | none |
| A04b | `THREATS (SCAN)` (parentheses smaller weight) | caps | 10 → 11 | `#76c2c2` / `#b2fdff` | none |
| A04c–e | `- 0 HOSTILE`, `- 3 NEUTRAL`, `- 12 CIVILIAN`; a bracket `⌐` beside row 1 and `L` beside row 3 joins the rows | caps; digits tabular | 9–10 → 11 | digit 0 cyan `#45bdbd`; 3 warm white `#cfc9b6`; 12 white `#bfc4c2`; word HOSTILE cream `#d7d0b0`-ish, NEUTRAL and CIVILIAN cyan `#76bbba`. The alternation looks accidental: give each disposition one colour (see D). | dash bullets 4 px |
| A05a | chamfered frame | — | 65 × 92 | `#558d8d` / `#cbfbf8` | 1.5 px, chamfer ≈ 8 px all four corners |
| A05b | front-view anatomical line figure, arms slightly out | — | 83 tall | `#447f81` / `#8bc8ca` | 1 px lines, faint inner fill |
| A05c | `VITALS` inside a `[`-tab | caps | 10 → 11 | `#76bec1` / `#b1feff` | tab bracket 2 px |
| A05d–i | heart icon `110`; `O₂` `98` `%`; radiation trefoil `0.02` `mSv` | values: caps grotesque, numbers bold; units smaller | values 12 → 14; units 8 → 9 | values `#d8ebeb` / `#f8ffff`; icons `#69e8e9` / `#85fefe`; units `#92b9bb`–`#aac9ca` | — |
| A05j | four icons: health (cluster/cells blob), stamina (figure on a mound), hydration (drop), nutrition (fork and knife) | — | 12 × 12 | `#65d7d4`–`#7fc2c3` | filled glyphs |
| A05k–n | `HEALTH`, `STAMINA`, `HYDRATION`, `NUTRITION` | caps | 9 → 10 | `#b8c9c9` / `#efffff` | — |
| A05o–r | segmented bars: **4 segments**, each 22 × 5 px with 2–3 px gaps (x 362–383, 386–406, 409–430, 432–454) | — | — | fill `#64f1f0` (`#88faf8` bright); empty segment `#245259` with a 1 px edge `#23484b` | Fill levels: health 71 % (2 full + 3rd to 425), stamina 78 %, hydration 55 %, nutrition 48 %. Partial fills cut inside a segment. |
| A05 outline | top hairline (122,341)→(459,341) then 45°-ish diagonal to (500,397); bottom line y 432 from 55 to ≈ 485; a gold notch marker at (118,430) | — | — | top line `#61a7ab` bright, mean `#223b3d`; bottom `#5f817f` | 1–1.5 px |
| A06 | labels `SW` `W` `NW` `N` `NE` centred at x 644, 737, 832, 925, 1017 (93.75 px = 45°); minor ticks every 31.25 px (15°) from 612 to 1050, 6 px tall (y 34–40); ticks under labels 9 px (y 31–40); baseline y 40–41 from 611 to 1058 | caps | 10 → 11–12 | labels `#c9eef2` / `#eaffff`; line `#78bac0` / `#bdf1fd` | heading shown = NW (315°) at the tape centre x 834.5; waypoint diamond (A06b, gold `#dabd6f` / `#fff2c1`, outline diamond with filled centre) at x 869.5 = **bearing ≈ 332°** |
| A06c/d | `THE WARD` `[HUB]` | caps | 12 → 14 | `#93d2d8` / `#c9f8fc` | — |
| A07 | box outline with chamfered corners; `TIR // THE WARD` / `18:42  │  26°C`; 4 signal bars | caps / tabular digits | title 9 → 10; time and temp 11 → 13 | text `#cbd6d8`–`#d5dfe2`; sun `#dfc678` / `#fff3aa` (gold, 8 rays + ring); bars `#85dad9` heights 5, 8, 12, 16 px, width 3, pitch 5.5 | fill `#080f10` ≈ 85 %; outline `#5e9092` 1 px, brighter corners |
| A08 | ring Ø 47 px with a centre dot (≈ 3 px), four short cross ticks breaking the ring (gaps ≈ 6 px each side of the ring line), two outer brackets `(` and `)` at x 791 and 880 (±44 px) each with a horizontal tick inward, a small arrow above (apex y 209) and a chevron below (y 270–279) | — | — | `#90c0c2` / `#d0f8fa` | 1.5 px; slight glow |
| A09 | gold outline diamond 25 × 25 with a filled inner diamond 11 × 11; `42 m` below | caps grotesque | 10 → 11 | diamond `#e0c289` / `#fff5b0`; text `#dddee3` / `#ffffff` | 2 px outline |
| A10 | `SCAN RESULT`; portrait; `Courier Droid`; rows `TYPE:` `Logistics`, `FACTION:` `Neutral`, `STATUS:` `Idle`, `THREAT:` `Low` (labels column x 1474, values column x 1535, row pitch 14.5) | header caps; name mixed case semibold; rows: caps labels + mixed-case values | header 11 → 13; name 13 → 15; rows 9 → 10 | header `#77ced0` / `#a8ffff`; name `#e4eff1` / `#fdffff`; labels `#8dacae`; values `#89aaab`, `Neutral` brighter `#84b9bb` / `#c4ffff` | card fill `#041315`; outline `#6ea5a8` 1 px with brighter corner brackets; portrait frame `#64989f`, chamfer ≈ 6 px, portrait is a dark, desaturated bust over `#091d1f` |
| A11 | `RESOURCES (NEARBY)`; rows `Scrap Metal ~ 18 m`, `Electronics ~ 31 m`, `Chemicals ~ 47 m` (icon x 1410, name x 1437, distance right-aligned at 1606, row pitch 25.5) | header caps; names mixed case; distances tabular | header 12 → 14; names 10 → 12; distances 9 → 10 | header `#81d0d3` / `#b6fffd`; names `#c3d0d4`; distances `#bec9cb`; icons `#a7d0d3` | card outline `#7abbbd` with corner brackets; rows separated by 1 px rules; row fill `#040f13` |
| A12 | rifle line drawing (muzzle to the left); `30` │ `270`; `AUTO` in a rounded chip; 3 vertical round pips | big digits: squarish grotesque bold | 30: 24 → 28; 270: 15 → 17; AUTO 10 → 11 | `30` `#c7f6f6`; `270` `#a6d6d7`; rifle `#79b1b4` / `#cefeff`; pips `#87dfdf` (each 7 × 27, pitch 12) | outline: diagonal (1260,392)→(1297,346), top line y 346 to ≈ 1605, chamfered TR, bottom line y 427; fill ≈ `#041113` 90 %; chip outline 1.5 px, radius 3; slider A12f: knob + 2 px rail, 1300–1370, with a fainter second rail 1375–1480 at y 415 |
| A13 | `+ LATTICE // OCULAR v3.7.2  │  TIR_NET: ONLINE  │  ANCHOR SYNC: 100% +` (separators at x ≈ 786 and 903) | caps, tracking + 10 % | 8 → 9 | `#849c9f` / `#daeaeb` | tab fill `#021012` ≈ 55 %; outline path in A.4; faint underline segments at y ≈ 428 |

### A.4 Screen-edge frame (vector key points, 2a px; × 1.148 for 1080p, keep each run on its own edge)

All lines `#78bac0`–`#c3ffff`, 2 px core with halo unless noted. The frame is a lens shape: thin double arcs on the
two sides that meet straight runs at top and bottom, and centre tabs that carry the compass and the status line.

- **Top run (symmetric about x = 834.5):** `(427,6) → (558,6) → (585,43) → (604,43)` · gap 7 px · compass baseline
  `(611,41) → (1058,41)` · gap 8 px · `(1066,43) → (1085,43) → (1112,5) → (1195,5)` (the right run fades out at 1195;
  its mirror would reach 1242). A bright node (3 px dot) sits at (427,6).
- **Bottom run (symmetric about x = 835):** `(477,433) → (533,433) → (550,426) → (605,424) → (627,406) → (1043,406) →
  (1065,423) → (1120,426) → (1135,432) → (1197,432)`. The span 627–1043 is the status tab's top edge, 3 px and brightest.
- **Left lens arcs (two hairlines 5–8 px apart, 1 px, dimmer `#2c5a5e`–`#59767a`):** outer `(55,3) → (30,40) → (12,90)
  → (2,140)`, leaves the frame, re-enters `(2,312) → (15,380) → (35,420) → (57,444)`; the inner line runs parallel and
  ends at (70,444). A short brighter arc segment overlays the top 25 px (x 32–55, y 4–24).
- **Right lens arcs:** mirror: `(1617,2) → (1650,60) → (1669,130)` and `(1669,312) → (1650,400) → (1615,444)`.
- **Edge gauges (I26, I27):** 3 px bright bars (`#c3ffff` core) with 6–10 short tick dashes on the inner side every
  ≈ 8 px. Left: `(24,131) → (15,214)` and `(10,240) → (22,317)`; mid marker block (8–20, 221–225). Right:
  `(1646,131) → (1655,215)` and `(1655,240) → (1647,319)`; marker (1650–1662, 221–225).
- **Block outlines that join the frame:** vitals (A05 outline row) and weapon (A12 row) are near mirror images: a long
  diagonal on the inner side, a horizontal top line and a bottom line on the frame's bottom run.

## B. Bottom half: the Anchor workspace (projected panel)

### B.1 The quad on screen and its tilt

Panel corners in 2b px (sharp corners: the outer edge lines extended through their chamfers). Right-hand edges fit
straight lines to < 1 px; the left edge is partly hidden by the glove and is ±3 px.

| corner | 2b px | full image px | 1080p (2b strip scaled uniformly to 1920 × 558) |
|---|---|---|---|
| top-left | (439, 10) | (439, 465) | (504, 11) |
| top-right | (1579, 3) | (1579, 458) | (1813, 3) |
| bottom-right | (1652, 454) | (1652, 909) | (1897, 521) |
| bottom-left | (420, 450) | (420, 905) | (482, 517) |

Edge lines (2b px): left `x = 439.4 − 0.043·y`, right `x = 1578.2 + 0.163·y`, top `y = 13.3 − 0.0062·x`,
bottom `y = 448.9 + 0.0026·x`. Top edge 1140 px, bottom 1232 px (top / bottom 0.925); left edge 440 px, right 451.
The visible outer edge has 45° chamfers: top-left ≈ 40 px (from (480,10) to (437,47)), top-right ≈ 40 px ((1545,3) to
(1585,33)), bottom-right ≈ 50 px ((1645,400) to (1599,453)), bottom-left ≈ 30 px ((422,425) to (450,450)).

**Implied pose.** The side edges converge upward to a vanishing point near (678, −5500); the top and bottom edges are
almost parallel (they meet near x = −49 000). With an assumed 75° horizontal field of view for the 2b crop
(focal ≈ 1090 px, principal point at the strip centre) that is a **pitch of ≈ 11° (top tipped away from the viewer)**,
**yaw ≈ 1° (left side very slightly further)**, roll ≈ 0.1°. The right edge leans more than the left only because the
panel sits right of the view axis. The pitch scales with the assumed lens (tan pitch ∝ focal length); the yaw stays
small at any plausible lens. So concept 2 shows the panel nearly face-on; concept 1 shows it strongly yawed (G).

Scale: 1 rectified px ≈ 0.494 source px ≈ **0.567 px at 1080p** (when the strip is shown 1920 wide). The 17 px tab
labels below would therefore be about **10 px tall on screen**: the picture's panel is too small to read in a game.
Either the panel must fill more of the view or its type must be larger in panel units.

### B.2 Panel-local layout (rectified 2400 × 900; u = x / 2400, v = y / 900)

| id | rectified px (x0,y0)-(x1,y1) | panel-local u0, v0, u1, v1 | note |
|---|---|---|---|
| B01 outer frame (bright edge) | 0,4-2400,898 | 0.000, 0.004, 1.000, 0.998 | cut corners: TL ≈ 55, TR ≈ 60, BR ≈ 70, BL ≈ 40 px; a second dim line ≈ 20 px inside |
| B02 app bar band | 20,30-2380,140 | 0.008, 0.033, 0.992, 0.156 | fill `#0d393f`; a thin rule closes it at y ≈ 135 |
| B03 wordmark ASHFALL | 85,59-442,86 | 0.035, 0.066, 0.184, 0.096 | cap 27; same face as A01; copper swash below it |
| B04 key cap Q | 568,64-609,106 | 0.237, 0.071, 0.254, 0.118 | 41 × 42 rounded square, outline 2 px |
| B05 tab INVENTORY (active, amber) | 634,51-891,125 | 0.264, 0.057, 0.371, 0.139 | parallelogram, left and right sides slanted ≈ 30° from vertical |
| B05a INVENTORY icon | 681,71-711,101 | 0.284, 0.079, 0.296, 0.112 | shopping-bag / case glyph, warm white |
| B05b INVENTORY label | 739,78-850,95 | 0.308, 0.087, 0.354, 0.106 | cap 17 |
| B06 tab IMPLANTS (icon + label) | 926,69-1085,102 | 0.386, 0.077, 0.452, 0.113 | label 980–1084 |
| B07 tab STATS | 1166,68-1285,100 | 0.486, 0.076, 0.535, 0.111 | label 1220–1284 |
| B08 tab CRAFT | 1375,67-1499,99 | 0.573, 0.074, 0.625, 0.110 | label 1430–1498 |
| B09 tab MAP | 1596,63-1696,97 | 0.665, 0.070, 0.707, 0.108 | label 1650–1695 |
| B10 tab JOURNAL | 1802,61-1960,94 | 0.751, 0.068, 0.817, 0.104 | label 1857–1959 |
| B11 tab OPTIONS | 2044,56-2198,91 | 0.852, 0.062, 0.916, 0.101 | label 2103–2197 |
| B12 key cap E | 2259,47-2304,91 | 0.941, 0.052, 0.960, 0.101 | 45 × 44 |
| B13 category column frame | 20,145-366,775 | 0.008, 0.161, 0.152, 0.861 | cut TL, TR, BR; brighter top segment x 40–195 |
| B14 category PRIMARY (active, amber) | 50,176-344,245 | 0.021, 0.196, 0.143, 0.272 | 294 × 69 |
| B15 category rows (8, each 294 × 67) | 50,251-344,318 | 0.021, 0.279, 0.143, 0.353 | pitch 74.4: tops 176, 251, 325, 400, 474, 549, 623, 698; gap 6–7; last row has a cut BR corner |
| B15a category icon column | 82,197-122,745 | 0.034, 0.219, 0.051, 0.828 | icons ≈ 36 × 30, centred x ≈ 101 |
| B15b category label column | 151,201-317,738 | 0.063, 0.223, 0.132, 0.820 | cap 16–17, left edge x 152 |
| B16 equipment column frame | 385,145-1028,775 | 0.160, 0.161, 0.428, 0.861 | cut TL, TR, BR |
| B17 slot cells, left (4) | 408,184-538,742 | 0.170, 0.204, 0.224, 0.824 | cells ≈ 128 × 124, chamfer ≈ 10, row tops 184, 331, 476, 618 (pitch ≈ 145): helmet, chest armour, gloves, leg armour |
| B18 slot cells, right (4) | 882,184-1006,742 | 0.367, 0.204, 0.419, 0.824 | same rows: visor / eyewear, wrist device, lower armour / kilt, boots |
| B17d pips under items | e.g. 487,294-529,305 | 0.203, 0.327, 0.220, 0.339 | 2 or 3 discs Ø 10–12, pitch 17, right-aligned 8 px in from the cell edge, 8 px above its bottom; filled gold `#ffed77` / `#ddc859`, or drawn as a ring with a dark centre for an empty one (helmet ○●●; gloves and legs ●●) |
| B19 figure (render) | 515,140-830,760 | 0.215, 0.156, 0.346, 0.844 | full-colour character render, front ¾, feet at y ≈ 720 |
| B20 figure platform | 535,660-893,742 | 0.223, 0.733, 0.372, 0.824 | 2–3 concentric cyan ellipses, centre ≈ (715,705), outer rx ≈ 178, ry ≈ 38, with radial lines |
| B21 backpack column frame | 1050,150-1746,775 | 0.438, 0.167, 0.728, 0.861 | cut corners |
| B22 backpack header box | 1060,171-1337,216 | 0.442, 0.190, 0.557, 0.240 | `BACKPACK (28 / 50 SLOTS)`, cap 16, inside a chamfered box |
| B23 weight label | 1485,171-1725,188 | 0.619, 0.190, 0.719, 0.209 | `WEIGHT  32.4 / 60.0 kg`, cap 17 |
| B24 weight bar | 1485,200-1725,210 | 0.619, 0.222, 0.719, 0.233 | fill to 1615 = 54 % (matches 32.4 / 60) |
| B25 grid, 5 columns × 4 rows | 1070,250-1729,755 | 0.446, 0.278, 0.720, 0.839 | columns at x 1070, 1204, 1339, 1473, 1607 (pitch 134.3, cell ≈ 120, gap ≈ 14); rows at y 250, 384, 518, 643 (pitch ≈ 131, cell ≈ 117, gap ≈ 14); chamfer ≈ 8 |
| B25a count badges | e.g. 1146,346-1181,362 | — | bottom-right of each cell, 8–10 px in; cap 16–17; white `#dae7e9` / `#fcffff`; counts row 1: 270, 36, 4, 6, 3; row 2: 12, 24, 8, 14, 2; rows 3–4 empty |
| B26 weapon column frame | 1770,135-2366,768 | 0.738, 0.150, 0.986, 0.853 | cut TL, TR, BR, BL |
| B27 weapon class tile | 1786,158-1868,237 | 0.744, 0.176, 0.778, 0.263 | 82 × 79, bright cyan fill `#46969b` with a glowing glyph |
| B28 weapon name | 1888,163-2077,187 | 0.787, 0.181, 0.865, 0.208 | `KAR-9 RIFLE`, cap 24, bold caps |
| B29 sub-line | 1888,203-2038,219 | 0.787, 0.226, 0.849, 0.243 | `Primary Weapon`, mixed case, grey `#80a0a6` |
| B30 weapon render | 1820,245-2322,398 | 0.758, 0.272, 0.968, 0.442 | photographic render, muzzle to the right, orange handguard accent |
| B31 rarity | 2192,384-2333,402 | 0.913, 0.427, 0.972, 0.447 | `RARITY: RARE`, cap 17, right-aligned; label `#377479`/`#a5f8ff`, value brighter `#42f7fb` |
| B31a divider | 1790,418-2340,419 | — | 1 px rule |
| B32 stat headers | 1833,440-2281,461 | 0.764, 0.489, 0.950, 0.512 | `DMG` `RPM` `MAG`, cap ≈ 20; column centres 1859, 2050, 2255; vertical dividers at x ≈ 1952 and 2152 (y 450–515) |
| B33 stat values | 1837,476-2278,507 | 0.765, 0.529, 0.949, 0.563 | `42` `600` `30`, cap 30, bold |
| B33a divider | 1790,528-2380,529 | — | then a vertical at x ≈ 2110 from 530 to 750 splits bars from mods |
| B34 bar labels | 1810,550-1903,724 | 0.754, 0.611, 0.793, 0.804 | `ACCURACY` `STABILITY` `RANGE` `HANDLING`, cap 14; tops 550, 604, 657, 710 |
| B35 bars | 1800,574-2080,743 | 0.750, 0.638, 0.867, 0.826 | track 280 × 10, tops 574, 627, 680, 732; fills 73 %, 71 %, 71 %, 77 % (ends 2005, 1999, 1999, 2016); fill `#65f6f4`, track `#1c4044` with faint segment ticks |
| B36 mod slots label | 2150,561-2378,589 | 0.896, 0.623, 0.991, 0.654 | `MOD SLOTS (3/3)`, cap 18 |
| B37 mod slot boxes | 2133,606-2357,676 | 0.889, 0.673, 0.982, 0.751 | three 67 × 70 boxes at x 2133, 2211, 2289 (pitch 78), chamfer ≈ 8, each with a grey part render |
| B38 footer band | 20,785-2380,880 | 0.008, 0.872, 0.992, 0.978 | fill `#04353b`–`#0b3e43`; top rule y ≈ 785 |
| B39 credits | 109,814-242,845 | 0.045, 0.904, 0.101, 0.939 | `₵`-style icon (C with a stroke) + `12,480`, amber `#d8c383` / `#fffcaf`, cap 24 |
| B40 carried weight | 392,813-606,845 | 0.163, 0.903, 0.253, 0.939 | kettlebell icon + `32.4 / 60.0 kg`, cap 24, white |
| B41 key `SPACE` + `Equip` | 1167,808-1348,851 | 0.486, 0.898, 0.562, 0.946 | key cap box 103 × 43, outline 2–3 px, rounded 4 |
| B42 key `R` + `Inspect` | 1399,809-1528,849 | 0.583, 0.899, 0.637, 0.943 | key 36 × 40 |
| B43 key `F` + `Modify` | 1572,809-1695,849 | 0.655, 0.899, 0.706, 0.943 | |
| B44 key `X` + `Drop` | 1738,809-1841,849 | 0.724, 0.899, 0.767, 0.943 | |
| B45 key `TAB` + `Close` | 2144,807-2301,851 | 0.893, 0.897, 0.959, 0.946 | key 96 × 44 |

**Application bar.** Order, left to right: wordmark · `Q` · **INVENTORY** (active) · IMPLANTS · STATS · CRAFT · MAP ·
JOURNAL · OPTIONS · `E`. Label centres are spaced 223–250 units apart; each label has a 30–36 unit icon 6–10 units to
its left. Inactive labels `#d3ecf1`–`#d9f0f3` (warm white), inactive icons `#98d8dc`–`#a4d9dd` (pale cyan). Q and E are
key caps for previous / next application. All labels are capitals, cap 17–18.

**Amber active state** (tab B05 and category B14). Fill is a vertical gradient `#80582a` (top) → `#5b4425` (bottom) on
the category, `#815a2e` on the tab; top edge `#e7aa61`–`#c99a58` 2 px; the tab's lower edge glows to `#fff6a2`
(3 px, a hot line); outer glow ≈ 8 units, warm. Label and icon inside turn warm white `#fcf0d6` / `#ffffff`. The
category's left edge carries a darker inset strip 6 units wide (`#7a6039`).

**Category list.** Rows: PRIMARY, SECONDARY, ARMOUR, IMPLANTS, CONSUMABLES, MATERIALS, MISSION, MISC. Inactive row:
fill `#092629`, 1 px outline `#3e555c`-ish, square corners except the last row's cut BR; icon `#94d3da`, label `#cee8ec`.

**Fills and lines (bottom panel).** Panel body `#04171a`; app bar `#0d393f`; empty grid cell `#04171a` with outline
`#385556`; slot cell outline `#3f7a7e`–`#4b8284`; column margins `#063137`; outer frame mean `#0c3c43`, bright edge up to
`#a4ffff` with a bloom of 10–15 units at the corners; inner frame lines `#2d7477`.

## C. Wrist device, glove and projection beam (2b px; × 1.148 for 1080p)

- **Arm and hand:** a left forearm enters from the lower left, rising to the hand at the top (fingers at about
  (430, 30), touching the panel's top-left corner). Sleeve: coarse dark-brown knit (`#453b37` mean, highlights
  `#9e8877`), a rolled cuff round the wrist. Glove: **fingerless**, pebbled black-brown leather (`#2e2e30`, highlights
  `#777478`), a small strap tab on the back of the hand; bare fingertips (`#a19589`) show above it.
- **Device housing** (≈ x 200–345, y 140–420): a chunky rectangular unit with heavy 45° chamfers, worn on top of the
  wrist, long axis along the forearm. Dark gunmetal (`#222427`, edge highlights `#3d4144`–`#e5e4eb` on the top rim),
  scuffed. Its face is a dark glass screen (`#13191b`–`#161c1f`, ≈ x 240–330, y 230–300) with a thin inner bezel,
  small corner ticks and a circular ring printed on it.
- **Logo:** the Ashfall chevron A (open triangle, no crossbar) with a separate bar below, ≈ 24 × 34 px at
  (281–304, 248–281), lit **amber** `#ecc891` / `#ffedb6`, stroke ≈ 3 px.
- **Strap:** segmented articulated blocks (five or six visible) of the same metal, each carrying a rectangular amber
  light slot: (174–209, 190–212) `#e9b46a` / `#fff59c`; (200–256, 180–209) `#c5875c`; (289–332, 346–383) `#e6a75f` /
  `#fef4c1`; smaller amber dots near (330, 365). Lights are warm orange with a yellow-white core.
- **Emitter:** a lens on the housing's distal side (towards the hand), core (334–342, 261–284) near-white `#dffefd` /
  `#fbffff`, halo (322–379, 238–303) `#46d6df`–`#6ce6ee`. It lights the glove edge cyan.
- **Beam:** a short, very wide fan from the emitter (≈ 338, 272) to the panel's left edge (x ≈ 420–435), spanning
  roughly y 60–440 there: about 60° above and 60° below the horizontal. Built from 15–25 thin straight streaks
  (`#66bccf` bright, 1 px) over a faint translucent cone (`#1d6975` mid, `#133138` upper, `#15414a` lower), plus a
  sparse dust of bright particles. Brightness falls quickly with distance: the cone is barely visible where it meets
  the panel (`#10454d`). It reads as light because it is mostly streaks and particles, not a filled wedge.
- **Background:** dark, out-of-focus street (`#1a1613`), with two bokeh discs at the right edge (orange and blue).
- **Caption chip** (30–222, 19–69): eye-stack icon + `Lattice Device` / `(Wrist Projection)`, white on `#5f6a6b`-ish
  translucent plate with a cyan 1.5 px outline. Like A02, it labels the concept sheet.

## D. Palette

| role | hex | where measured |
|---|---|---|
| cyan line, bright core | `#c3ffff` | edge gauges, frame highlights |
| cyan line, typical | `#78bac0` | compass baseline mean |
| cyan icon / header | `#76c2c2`–`#81d0d3` | THREATS, SCAN RESULT, RESOURCES headers |
| cyan bar fill | `#64f1f0` (2a), `#65f6f4` (2b) | vitals bars, weapon bars, weight bar |
| cyan bar empty | `#245259` (2a), `#1c4044` (2b) | empty segments / tracks |
| mint-cyan header | `#9dcabc` | MISSION // ACTIVE |
| warm white text | `#e9e9e7`, `#d8ddde`, `#fcf0d6` (on amber) | wordmark, objective, active tab label |
| cool white text | `#d7edef`, `#e4eff1` | mode label, scan name |
| secondary text | `#a6b0b0`, `#b8c9c9` | sub-objectives, bar labels |
| tertiary / label grey | `#8dacae`, `#849c9f` | scan row labels, status line |
| warm grey | `#9a948f` | wordmark sub-line |
| gold (objectives, sun) | `#e0c289` mean, `#fff5b0` core | waypoint diamonds, mission diamond, sun |
| gold pips | `#ddc859` mean, `#ffed77` core | equipment pips |
| amber active fill | `#815a2e` → `#5b4425` | INVENTORY tab, PRIMARY category |
| amber active edge | `#e7aa61` top, `#fff6a2` hot lower edge | same |
| amber credits | `#d8c383`, `#fffcaf` | 12,480 |
| device amber light | `#e9b46a` / `#ea903d`, core `#fff59c` | strap slots, logo `#ecc891` |
| copper swash | `#994826` peak | wordmark scribble |
| HUD card backing | `#021012` at 55–90 % (samples `#040e10`–`#041315`) | cards, status tab |
| mode / caption plate | `#0c3031` | A02 |
| panel body | `#04171a` | 2b panel |
| panel app bar | `#0d393f` | 2b |
| panel footer | `#04353b` | 2b |
| panel outline | `#3f7a7e`–`#4b8284`; frame mean `#0c3c43` | 2b |
| emitter | core `#fbffff`, halo `#46d6df` | 2b |
| beam | streak `#66bccf`, cone `#1d6975` | 2b |
| device metal | `#222427`, rim up to `#e5e4eb` | 2b |
| vignette | `#060402`–`#0a0603` | 2a corners |

No red appears anywhere in concept 2. The threat rows' mixed cyan / cream / white is not a palette rule; a rebuild
should give hostile, neutral and civilian one colour each (and not by colour alone).

## E. Icon inventory

Crops: `/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/concepts/crops2/<file>`.
Source key: `a` = concept-2a, `d` = rectified panel, `b` = concept-2b. Box = x y w h in that source.

| icon | crop file | source box | notes |
|---|---|---|---|
| eye (mode chip) | I01_eye.png | a 44 94 34 22 | almond outline with iris ring and pupil |
| objective diamond | I02_objective_diamond.png | a 68 165 26 24 | gold outline diamond, dot centre |
| checkbox | I03_checkbox.png | a 93 190 16 16 | empty square |
| section bracket | I04_section_bracket.png | a 50 138 14 22 | "[" |
| heart | I05_heart.png | a 140 359 22 18 | filled |
| O₂ | I06_o2.png | a 140 382 24 17 | lettering, subscript 2 |
| radiation | I07_radiation.png | a 140 404 22 18 | trefoil |
| health (bar) | I08_health.png | a 262 345 20 17 | blob of cells; generator smear, redraw from intent |
| stamina (bar) | I09_stamina.png | a 262 365 20 17 | figure on a mound; unclear |
| hydration | I10_hydration.png | a 262 386 20 17 | drop outline |
| nutrition | I11_nutrition.png | a 262 407 20 18 | fork and knife |
| body glyph | I12_body_glyph.png | a 50 335 74 100 | line figure in chamfered frame |
| compass waypoint | I13_compass_waypoint.png | a 852 10 34 32 | gold diamond on the tape |
| sun | I14_sun.png | a 1402 12 46 44 | ring + 8 rays, gold |
| signal | I15_signal.png | a 1586 28 30 24 | 4 rising bars |
| reticle | I16_reticle.png | a 786 196 100 90 | see A08 |
| world waypoint | I17_world_waypoint.png | a 962 204 38 44 | gold double diamond |
| scrap metal | I18_scrap_metal.png | a 1404 241 26 20 | heap of pieces; smeared |
| electronics | I19_electronics.png | a 1404 266 26 20 | chip in brackets; smeared |
| chemicals | I20_chemicals.png | a 1404 292 26 20 | flask / molecule in brackets; smeared |
| rifle outline | I21_rifle_outline.png | a 1325 356 165 62 | line drawing, muzzle left |
| rounds | I22_bullets.png | a 1570 383 40 35 | three capsules |
| fire-mode chip | I23_auto_chip.png | a 1500 390 64 30 | `AUTO` in rounded box |
| scan portrait | I24_scan_portrait.png | a 1366 104 100 90 | dark bust, cyan eyes |
| status "+" | I25_status_plus.png | a 626 414 16 14 | plus end-cap |
| left edge gauge | I26_left_edge_gauge.png | a 0 120 44 200 | bars + ticks |
| right edge gauge | I27_right_edge_gauge.png | a 1628 120 44 200 | mirror |
| wordmark (panel) | J01_wordmark.png | d 70 40 400 75 | with swash |
| key Q | J02_key_Q.png | d 560 55 60 60 | key cap |
| tab: inventory | J03_tab_inventory_icon.png | d 672 62 48 46 | bag / case with handle |
| tab: implants | J04_tab_implants_icon.png | d 920 62 64 46 | neuron / branching node in brackets |
| tab: stats | J05_tab_stats_icon.png | d 1160 62 44 44 | four vertical bars |
| tab: craft | J06_tab_craft_icon.png | d 1368 60 46 46 | crossed wrench and screwdriver |
| tab: map | J07_tab_map_icon.png | d 1590 55 44 50 | location pin |
| tab: journal | J08_tab_journal_icon.png | d 1796 55 46 46 | ruled page |
| tab: options | J09_tab_options_icon.png | d 2038 50 48 48 | gear |
| key E | J10_key_E.png | d 2250 38 64 60 | key cap |
| category: primary | J11_cat_primary.png | d 74 190 56 40 | rifle silhouette |
| category: secondary | J12_cat_secondary.png | d 74 264 56 40 | pistol |
| category: armour | J13_cat_armour.png | d 74 338 56 42 | vest / shirt |
| category: implants | J14_cat_implants.png | d 74 412 56 44 | chip with plug; smeared |
| category: consumables | J15_cat_consumables.png | d 74 488 56 42 | two bottles |
| category: materials | J16_cat_materials.png | d 74 562 56 40 | stacked lumps |
| category: mission | J17_cat_mission.png | d 74 634 56 42 | clipboard |
| category: misc | J18_cat_misc.png | d 74 710 56 40 | crossed tools |
| slot: helmet | J19_slot_helmet.png | d 400 176 146 144 | item render in cell |
| slot: chest | J20_slot_chest.png | d 400 322 146 144 | |
| slot: gloves | J21_slot_gloves.png | d 400 468 146 144 | |
| slot: legs | J22_slot_legs.png | d 400 610 146 144 | |
| slot: visor | J23_slot_visor.png | d 874 176 140 144 | |
| slot: wrist device | J24_slot_wrist_device.png | d 874 322 140 144 | |
| slot: lower armour | J25_slot_lower_armour.png | d 874 468 140 144 | |
| slot: boots | J26_slot_boots.png | d 874 610 140 144 | |
| slot pips | J27_slot_dots.png | d 480 285 64 26 | ring + two filled discs |
| item: rounds | J28_item_ammo.png | d 1066 246 128 128 | brass cartridges, 270 |
| item: ammo crate | J29_item_ammo_crate.png | d 1200 246 128 128 | green box, 36 |
| item: medkit | J30_item_medkit.png | d 1335 246 128 128 | red case, 4 |
| item: vial | J31_item_vial.png | d 1469 246 128 128 | blue vial, 6 |
| item: canister | J32_item_canister.png | d 1603 246 128 128 | 3 |
| item: component | J33_item_component.png | d 1066 380 128 126 | 12 |
| item: plates | J34_item_plates.png | d 1200 380 128 126 | 24 |
| item: cable coil | J35_item_cable_coil.png | d 1335 380 128 126 | 8 |
| item: crystal | J36_item_crystal.png | d 1469 380 128 126 | blue crystal, 14 |
| item: gold bar | J37_item_gold_bar.png | d 1603 380 128 126 | 2 |
| weapon class tile | J38_weapon_tile_icon.png | d 1790 156 96 92 | glowing glyph on cyan tile |
| weapon render | J39_weapon_render.png | d 1800 232 580 176 | |
| mod slot 1–3 | J40_mod_slot_1.png, J41_mod_slot_2.png, J42_mod_slot_3.png | d 2124 606 84 84; d 2204 606 84 84; d 2282 606 84 84 | tube, scope-like part, tube |
| credits | J43_credits_icon.png | d 100 804 48 48 | C with a stroke, amber |
| weight | J44_weight_icon.png | d 384 804 50 48 | kettlebell |
| key SPACE / R / F / X / TAB | J45_key_SPACE.png, J46_key_R.png, J47_key_F.png, J48_key_X.png, J49_key_TAB.png | d 1160 800 116 56; d 1392 800 50 56; d 1564 800 50 56; d 1730 800 50 56; d 2136 798 112 58 | key caps |
| figure | J50_figure.png | d 540 140 330 640 | character render on rings |
| device | K01_device.png | b 120 130 280 300 | |
| device logo | K02_device_logo.png | b 250 225 90 100 | amber chevron A |
| beam | K03_beam.png | b 300 40 160 420 | |
| glove and fingers | K04_glove_fingers.png | b 300 0 190 130 | fingerless glove |
| caption chip | K05_mode_label.png | b 30 10 200 70 | "Lattice Device (Wrist Projection)" |

## F. Readouts with no data source in the game

From [character-data.md](character-data.md) section 10 and the architecture's rule that nothing is shown that the
game does not hold. Listed only.

- Heart icon `110` (if read as heart rate), `O₂ 98%`, radiation `0.02 mSv`
- `STAMINA` bar (a Stamina stat exists but nothing reads it)
- `MAG 30`, `30 │ 270` magazine and reserve, `AUTO` fire mode, the three-round pips
- `STABILITY` and `HANDLING` bars as named
- `MOD SLOTS (3/3)` on the rifle (the slots are Grip, Barrel, Nano cell: pistol 3, rifle 2)
- `KAR-9 RIFLE` (the weapon is the Field Rifle)
- `TIR_NET: ONLINE`, `ANCHOR SYNC: 100%`, signal bars
- `26°C` air temperature
- `SCAN RESULT` rows `FACTION`, `STATUS` (droid threat tiers exist; the rest is outside the current data)
- `RESOURCES (NEARBY)` with typed distances
- `THREATS (SCAN)` counts by disposition (hostile / neutral / civilian)
- Equipment pips (no meaning is defined in the picture; sockets filled / total would be real)
- `BACKPACK (28 / 50 SLOTS)` as drawn (the field is real; 50 is not the starting capacity)
- Category `MISSION` and the derived category list (categories are not an item field; they can be derived from tags)
- `Ocular HUD (Brain Interface)` and `Lattice Device (Wrist Projection)` captions

## G. Differences from concept 1 to reconcile

| topic | concept 1 | concept 2 | recommendation |
|---|---|---|---|
| Device name on screen | "TAB // LATTICE INVENTORY" header | "Lattice Device (Wrist Projection)" caption | Use **Anchor** (architecture 1.1). Drop both captions. |
| Application bar | INVENTORY, EQUIPMENT, IMPLANTS, STATS, CRAFT, MAP, JOURNAL; close × at the right | Q · INVENTORY, IMPLANTS, STATS, CRAFT, MAP, JOURNAL, OPTIONS · E | Use the architecture's nine entries (Inventory, Equipment, Implants, Stats, Craft, Map, Journal, Diagnostics, Assistant). **No OPTIONS**: settings are System. Show the real previous/next keys (Ctrl+Left / Ctrl+Right) as key caps in concept 2's style; keep a close control as in concept 1. |
| Active tab / category colour | cyan fill `#2d8c9e`, edge `#65bcca` | amber `#815a2e`, hot edge `#fff6a2` | **Cyan** for selection (brief: cyan = active, amber = attention). Keep amber/gold for objectives, warnings and currency, which both concepts already do. |
| Workspace layout | figure with 8 icon slots on the left; backpack grid 5 × 3 top right; weapon detail below the grid; no category list | four columns: categories · figure with 8 item tiles · grid 5 × 4 · weapon detail; footer | Concept 2's columns plus footer (it carries filters and the footer the architecture asks for). Categories derived from tags, shown as a narrow rail if the panel cannot be 2.67 : 1. |
| Panel aspect and pose | ≈ 1.35 : 1, strongly yawed (right side far), above the wrist | 2.67 : 1, nearly face-on (pitch ≈ 11°, yaw ≈ 1°), beside the hand | Keep concept 1's pose (architecture 3.2) but check the width: a 2.67 : 1 panel at that pose leaves the view. Suggest ≈ 2 : 1 with the category rail, and type sized for ≥ 13 px on screen (concept 2's would be ≈ 10 px). |
| Paper doll | holographic wireframe figure, icon-only slots, leader lines | full-colour render, item-render tiles with gold pips, platform rings | Holographic-tinted render of the actual colonist (brief asks for a holographic body) with concept 2's tiles and real item pictures; pips only as sockets filled / total. |
| Weapon detail | `KAR-7C ASSAULT RIFLE`, PRIMARY badge; DMG 48, ROF 710, RNG 320 m, ACC 88 %, WT 4.6 kg; MUZZLE / OPTIC / MODULE | `KAR-9 RIFLE`, Primary Weapon, RARITY; DMG / RPM / MAG big numbers; 4 bars; MOD SLOTS (3/3) | Concept 2's layout with real values: three big numbers DMG, RPM, RANGE; bars for real stats (accuracy, recoil, sway); the weapon's real mod slots (Grip, Barrel, Nano cell; the rifle has two); rarity (real). Concept 1's row list holds the rest. |
| Footer and key hints | Equip (mouse), R Compare, F Mod, X Drop, Esc Close | SPACE Equip, R Inspect, F Modify, X Drop, TAB Close; credits and weight | Concept 2's footer with credits and weight; hints from the real bindings (Tab and Esc both close). |
| Backpack header | `BACKPACK 24 / 40 SLOTS`, `34.2 / 60.0 KG` | `BACKPACK (28 / 50 SLOTS)`, `WEIGHT 32.4 / 60.0 kg` with a bar | Real numbers (40 is the starting capacity); concept 2's weight bar. Units lower case `kg`. |
| Ocular HUD content | Lattice Link + neural sync block, minimap, LV / XP bar, hotbar 1–0, energy / hydration / nutrition / carry bars, implant notice, heading 314° | mission, threats, vitals + 4 bars, scan card, resources, weapon / ammo, clock and weather, status line, place label | Concept 2's left and right columns, plus concept 1's **hotbar** and **level / XP** (both required by the brief, absent from concept 2). Vitals limited to real data: health, nano charge, food, water. |
| Mission block | `PRIMARY // THE WARD`, OPTIONAL list | `MISSION // ACTIVE`, objective + sub-steps | Concept 2's structure; text from the journal's tracked mission. |
| Compass | ticks, labels, heading `314°`, marker as a small triangle | ticks, labels, gold diamond for the objective, `THE WARD [HUB]` under it | Concept 2 plus an optional heading number. |
| Wordmark and version | large `ASHFALL™`, `TIR // MID-RIM COLONY`, `LATTICE v3.7.4 [OCULAR-HUB]` | small `ASHFALL`, `TIR // MID-RIM SECTOR`; status line `v3.7.2` | No wordmark in the play HUD (decorative text). Pick one place name (colony or sector, from `lore.md`) and one version string if a version is shown at all. |
| Device form | thick segmented bracer, octagonal face, **cyan** logo, amber edge strips, beam from the top face | rectangular chamfered block, **amber** logo, amber strap lights, emitter on the distal side, beam sideways | One device: concept 2's block and lit strap (stronger silhouette), emitter on the top/distal edge so the beam can reach the panel's near lower corner (architecture 3.2). Logo amber at rest, may go cyan while projecting. |
| Beam | narrow upward cone of light | very wide short fan of streaks and particles | Streaks and particles (concept 2), angled up toward the panel as in concept 1. |
| Glove | full-finger armoured glove | fingerless leather glove over a knit cuff | Follow the worn armour (the arm copies gloves already); fingerless as the bare-hand default. |
| Names in data | KAR-7C, "Return to the city" | KAR-9, "Return to East Gate", "Courier Droid" | Always the game's own names. |
