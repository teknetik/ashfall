# Concept 1 measured: first-person ocular HUD and the projected Anchor panel

Source: `concepts/concept-1-first-person-anchor.png`, 1672 x 941 (16:9 within 0.1 %). Measured 24 November 2026.

## How to read this

- **Normalised coordinates** are fractions of the frame, x from the left, y from the **top**, 0 to 1.
- **1080p pixels** are the normalised value times 1920 x 1080 (source px x 1.1483 horizontally, x 1.1477 vertically).
  Boxes are given as `x, y, w, h` at 1080p.
- **Panel-local (u, v)** are fractions of the panel's rectangle after rectification, u from the left edge, v from the
  top edge (section 3).
- **Cap height** is the height of a capital letter (or a digit) at 1080p. For panel text it is the on-screen height at
  the panel's mean scale; the left side of the panel is about 4 % smaller and the right side 4 % larger.
- Colours were sampled from a compressed, AI-painted picture: treat them as plus or minus 10 per channel. "Core" means
  the brightest pixels of a line or glyph; glows and anti-aliasing are darker.
- Stroke weights were read from 1-pixel profiles through the source and scaled to 1080p.

Working files (scratch, may be cleared on reboot; every number here can be regenerated from them):
`/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/c1spec/`
(`tables.py` boxes, paths and panel layout; `pose_fit.py` the pose solve; `colors.py` and `colors2.py` colour samples
and line profiles; `vig.py` edge darkening; `misc.py` panel cut points and arm area; `icons.sh` icon crops;
`rectify.sh` the rectified panel). Crops are in `.../scratchpad/concepts/crops1/`, the rectified panel is
`.../scratchpad/concepts/concept-1-panel-rectified.png` (1520 x 1130; the panel rectangle occupies 20..1500 x 20..1110).

## Bottom line for the rebuild

- The ocular HUD is a ring of **plates and readouts hung inside a visor frame**: a thin cyan frame that follows the
  edge of the view with bright segments at mid-left and mid-right, and near-black visor corners outside it.
- Text is white or pale cyan, never pure saturated cyan; saturated cyan is kept for bars, selected outlines and
  lit frame segments. Amber is used only for the primary objective, the objective marker and the notice.
- HUD plates are dark teal-black at roughly 50 to 70 % opacity; the projected panel is darker (about 70 % at its
  edges, 90 % inside boxes) and its edges carry the brightest lines in the picture.
- The panel is **not** an exact perspective picture of a rectangle at 50 degrees: both side edges lean about 8 degrees
  the same way (a painter's italic shear). A flat rectangle fits it to 24 source px RMS; a rectangle sheared by 7.3
  degrees fits it exactly (section 3.3).

---

## 1. Element inventory (ocular HUD)

Lettering for all HUD text: a squared, slightly condensed grotesk (DIN-like; straight-legged R, squared bowls, open
digits). Not identified; Barlow Semi Condensed, Rajdhani and Saira Semi Condensed (SIL OFL) are near matches to try.
Titles and labels are upper case at medium weight; objectives and the notice body are sentence case.

| id | what | norm x0, y0, x1, y1 | 1080p x, y, w, h | text as drawn | cap px | colours | stroke px | backing | corners | glow |
|---|---|---|---|---|---|---|---|---|---|---|
| E01 | Game wordmark | 0.054, 0.021, 0.249, 0.060 | 103, 23, 374, 41 | `ASHFALL` with a small `™` | 38 (wordmark) | fill #F2F3F2 with a grey metallic gradient; ember sparks #E39348 near the F | n/a | none | display face: wide, A without crossbars (like an inverted V), chamfered terminals | ~4 px soft white plus ember specks |
| E02 | Subtitle line 1 | 0.055, 0.079, 0.164, 0.090 | 106, 85, 209, 13 | `TIR  //  MID-RIM COLONY` | 11 | #CCE9E8 | n/a | none | n/a | none visible |
| E03 | Subtitle line 2 | 0.055, 0.101, 0.188, 0.112 | 106, 109, 256, 11 | `LATTICE v3.7.4      [OCULAR-HUB]` (wide gap before the bracket) | 10 | #BCD2D2 | n/a | none | n/a | none |
| E04 | Objective plate | 0.041, 0.130, 0.186, 0.289 | 79, 140, 278, 172 | (container) | n/a | frame #3D6061 (core #385758) | 2.3 | #0E191C to #1A2629, about 60 % | all four corners cut; top-left ~16 px, others ~10 px | faint, ~2 px |
| E04a | Objective marker | 0.048, 0.140, 0.061, 0.164 | 92, 151, 25, 25 | (icon: double-outline diamond with a small inner glyph) | n/a | #E39943 outline, core #FDC56E | 2 | none | n/a | amber, ~4 px |
| E04b | Objective title | 0.065, 0.145, 0.167, 0.157 | 125, 156, 195, 14 | `PRIMARY  //  THE WARD` | 13.5 | `PRIMARY` and `//` pale amber #F3D193 (core #FCDFA8); `THE WARD` #F8FFFF | n/a | none | n/a | none |
| E04b2 | Underline under the title | from x 0.065 to 0.155, y 0.162 | 125, 175, 173, 1 | | n/a | dim amber #342B22 fading right | 1 | n/a | n/a | none |
| E04c | Objective step 1 | 0.062, 0.174, 0.142, 0.190 | 118, 188, 155, 17 | `Return to the city` | 12.3 | text #E3F0F1; checkbox #A6B3B2 (14 px square, 1.5 px line, 2 px rounding) | 1.5 | none | n/a | none |
| E04d | Divider | 0.056, 0.199, 0.175, 0.201 | 107, 215, 229, 2 | | n/a | #3D5156 | 1 | n/a | n/a | none |
| E04e | Section label | 0.056, 0.213, 0.095, 0.223 | 107, 230, 76, 11 | `OPTIONAL` | 12 | #90EAEB (core #ACF0F1) | n/a | none | n/a | none |
| E04f | Optional step | 0.062, 0.234, 0.146, 0.250 | 118, 252, 162, 17 | `Visit the East Gate` | 12.3 | as E04c | 1.5 | none | n/a | none |
| E04g | Optional step | 0.062, 0.259, 0.163, 0.275 | 118, 280, 194, 17 | `Check the salvage yard` | 12.3 | as E04c | 1.5 | none | n/a | none |
| E05 | Vitals block | 0.041, 0.356, 0.132, 0.547 | 78, 384, 176, 207 | (container) | n/a | small bracket arcs at its top-left and bottom-left, #5F7A7D | 1 | none (scene shows through) | n/a | none |
| E05a | Vitals title | 0.045, 0.363, 0.093, 0.383 | 87, 393, 92, 21 | heart icon + `VITALS` | 11.5 | text #EBFDFE; heart #B9F4F9 (filled, with a check-mark cut-out) | n/a | none | n/a | icon ~3 px |
| E05b | Title underline | 0.063, 0.387, 0.130, 0.389 | 121, 418, 129, 2 | | n/a | #5B7171 | 1 | n/a | n/a | none |
| E05c | Heart-rate row | 0.047, 0.401, 0.114, 0.414 | 91, 433, 129, 15 | `HR` `P` `72` `bpm` (the stray `P` is a painting artefact) | label 9.8, value 12.6, unit x-height ~7 | label #B1D7DA, value #F9FEFF, unit #EDF1F0 | n/a | none | n/a | none |
| E05d | Oxygen row | 0.045, 0.438, 0.109, 0.459 | 87, 473, 123, 23 | lungs icon, `O₂`, `98%` | 9.8 / 12.6 | icon #AFF1F7, label #B1D7DA, value #F9FEFF | n/a | none | n/a | none |
| E05e | Temperature row | 0.047, 0.479, 0.118, 0.503 | 90, 518, 138, 25 | thermometer icon, `TEMP`, `36.6°C` | 9.8 / 12.6 | label #ABE0DF | n/a | none | n/a | none |
| E05f | Radiation row | 0.045, 0.522, 0.132, 0.542 | 87, 564, 165, 22 | trefoil icon, `RAD`, `0.03` `mSv/h` | 9.8 / 12.6 | as above | n/a | none | n/a | none |
| E05g | Row dividers | between rows, x 0.063 to 0.13 | | | n/a | #2D3B3D | 1 | n/a | n/a | none |
| E06 | Minimap | outer 0.036, 0.571, 0.150, 0.774; main ring 0.040, 0.578, 0.145, 0.765 | 69, 616, 219, 219 (ring 78, 624, 202, 202) | (map) | n/a | main ring core #9DCFD0 over #5FC3CF; thin outer ring #5FC3CF at ~50 %; map lines pale cyan #A7DFED at ~60 %; highlighted buildings cyan #5CB8C0 fill | ring 3 + 3 glow; outer 1.5; map 1 | dark disc #182527 at ~70 % | circle; crosshair ticks at N, E, S, W cross both rings; outer ring broken into arcs on the right | ring ~3 px |
| E06p | Player marker | centre 0.093, 0.673 | centre 179, 726; ~15 x 13 | (filled triangle, apex up) | n/a | #E1FFFF | n/a | n/a | n/a | soft, ~6 px |
| E06o | Objective on map | 0.060, 0.617, 0.077, 0.647 | 115, 667, 32, 32 | (amber double-outline diamond) | n/a | #EAA757 / #DB9E58 | 2 | n/a | n/a | ~3 px |
| E06a | Place name | 0.046, 0.769, 0.082, 0.779 | 88, 831, 69, 10 | `THE WARD` | 10 | #CDE8E8 | n/a | none | n/a | none |
| E06b | Coordinates | 0.046, 0.789, 0.116, 0.798 | 88, 852, 134, 10 | `TIR  -41.336, 115.772` | 10 | #9C9D9C | n/a | none | n/a | none |
| E07 | Level plate | 0.038, 0.916, 0.239, 0.970 | 72, 989, 386, 59 | (container) | n/a | frame #314345 | 1.5 | #0A1418 at ~70 % | right end cut diagonally (~20 px), left end follows the visor frame F12 | none |
| E07a | Level | 0.045, 0.931, 0.065, 0.944 | 87, 1005, 38, 14 | `LV 2` | 14 | #E4F8F8 | n/a | | | none |
| E07b | Experience | 0.151, 0.932, 0.208, 0.943 | 289, 1007, 110, 11 | `XP 1,240 / 2,000` (right-aligned) | 11 | #D4E3E4 | n/a | | | none |
| E07c | Experience bar | 0.044, 0.951, 0.206, 0.956 | 85, 1027, 312, 6 | | n/a | fill core #CCFFFF over #ABF2F5; track #1F3435 | 6 high | | square ends | ~2 px |
| E08 | Compass strip | 0.323, 0.016, 0.677, 0.055 | 620, 17, 680, 42 | | n/a | baseline #57858A; ticks #80A8A9 | line 2.3; ticks 1.5 | none | line fades out over ~60 px at both ends | ~2 px |
| E08t | Compass ticks | 17 ticks, x listed in section 2.3 | | | n/a | #80A8A9 | 1.5 | | | |
| E08l | Compass labels | under the line, baseline y 0.055 | | `SW` `W` `NW` `N` `NE` | cardinals `W`, `N` 14 (bold); others 10.6 | #E3F6FC | n/a | | | none |
| E08a | Heading pointer | 0.497, 0.020, 0.504, 0.030 | 954, 22, 14, 10 | (filled triangle, apex down, above the line) | n/a | #90FBFF (core #96FBFD) | n/a | | | ~3 px |
| E08b | Heading | 0.489, 0.068, 0.512, 0.083 | 939, 73, 44, 16 | `314°` | 13.3 | #EAFAFF | n/a | none | n/a | none |
| E09 | Link block | 0.739, 0.014, 0.966, 0.073 | 1418, 15, 436, 64 | (container) | n/a | | | none | | |
| E09a | Brain icon | 0.739, 0.014, 0.778, 0.073 | 1418, 15, 75, 64 | (line-art brain in side view) | n/a | #61CED4 (core #6ABFC4) | 1.5 | none | n/a | ~4 px cyan |
| E09b | Link title | 0.784, 0.023, 0.836, 0.034 | 1505, 25, 100, 11 | `LATTICE LINK` | 13 | #F9FCFE | n/a | | | none |
| E09b2 | Underline | under E09b, x 0.784 to 0.840 | 1505, 40, 107, 1 | | | #2D3B3D | 1 | | | |
| E09c | Link state | 0.784, 0.046, 0.816, 0.057 | 1505, 49, 61, 13 | `ONLINE` | 12.6 | mint #5BEED2 (core #66EBCF) | n/a | | | faint |
| E09d | Divider | 0.849, 0.017, 0.850, 0.069 | 1631, 18, 2, 56 | | | #2D3B3D | 1 | | | |
| E09e | Row | 0.859, 0.018, 0.965, 0.030 | 1650, 20, 203, 13 | `NEURAL SYNC` ... `98%` | label 10.3, value 13.4 | label #B7C5C6, value #AAF6F4 | n/a | | | none |
| E09e2 | Row divider | under E09e | 1650, 35, 203, 1 | | | teal #2D5155 | 1 | | | |
| E09f | Row | 0.859, 0.039, 0.965, 0.050 | 1650, 42, 203, 11 | `IMPLANT STATUS` ... `✓ STABLE` | 10.3 / 10.7 | value #5FE1C7 | | | | |
| E09g | Row | 0.859, 0.060, 0.965, 0.070 | 1650, 64, 203, 11 | `OCULAR CAL` ... `✓ LOCKED` | 10.3 / 10.7 | value #6ADAC3 | | | | |
| E10 | Notice plate | 0.839, 0.727, 0.989, 0.808 | 1610, 785, 288, 87 | (container) | n/a | frame #A9835F to #CA9F70, corner accents #DD9E42 | 2.3 | warm dark #1C1C1A at ~50 % | top-left cut ~20 px, top-right ~9 px, bottom-right ~10 px with a second short bracket inside it, bottom-left a long ~26 px diagonal | amber ~3 px |
| E10a | Warning icon | 0.848, 0.735, 0.861, 0.756 | 1628, 794, 24, 22 | (filled triangle with a dark `!`) | n/a | #F4931D | n/a | | | ~3 px |
| E10b | Notice title | 0.866, 0.739, 0.926, 0.749 | 1663, 798, 115, 11 | `IMPLANT NOTICE` | 10 | #D89327 (core #DAA35A) | n/a | | | none |
| E10b2 | Divider | under the title | 1663, 815, 210, 1 | | | dim amber #5A4128 | 1 | | | |
| E10c | Notice body | 0.866, 0.765, 0.965, 0.777 | 1663, 826, 189, 13 | `Ocular calibration drift (2.4%)` | 10 | #F4F1EE | n/a | | | none |
| E10d | Notice bar | 0.866, 0.787, 0.969, 0.792 | 1663, 850, 198, 5 | | | fill #EDA02D (core #F5B04A) to 29 % of the track; track #845B35 | 5 high | | square | ~2 px |
| E11 | Needs plate | 0.758, 0.825, 1.000, 0.984 | 1455, 891, 465, 172 | (container; its outline is frame path F19) | n/a | outline #83B0B8 bottom, cyan elsewhere | 2.3 | #1E2728, about 50 % of #0A1418 | left edge slanted (~63 degrees), top-left step, open to the right edge of the view | ~3 px |
| E11a | Need row | 0.798, 0.835, 0.940, 0.858 | 1533, 902, 272, 24 | bolt icon, `ENERGY`, `92%` | label 11.1, value 10.7 | icon #B9F8F9, label #EDF3F3, value #F0FCFC | | | | |
| E11b | Need row | 0.798, 0.871, 0.940, 0.894 | 1533, 941, 272, 24 | drop icon, `HYDRATION`, `87%` | 11.1 / 10.7 | as E11a | | | | |
| E11c | Need row | 0.798, 0.906, 0.940, 0.930 | 1533, 979, 272, 25 | fork-and-knife icon, `NUTRITION`, `83%` | 11.1 / 10.7 | as E11a | | | | |
| E11d | Need row | 0.798, 0.943, 0.945, 0.967 | 1533, 1018, 281, 26 | bag icon, `CARRY`, `34.2 / 60.0 kg` | 11.1 / value 14.5 | as E11a | | | | |
| E11e | Need bars | under each label, x 0.813 to 0.940, 5.7 px high | | | | fill #50EDEA (core #5FF3E7); track #2B3E3E; plus a 1 px accent line under the right part of each bar (#2B6060) | 5.7 high | | square | ~3 px |
| E12 | Hotbar | 0.312, 0.898, 0.673, 0.972 | 599, 970, 694, 80 | (container of 9 slots) | n/a | | | | | |
| E12a | Slot 1 (weapon) | 0.312, 0.898, 0.357, 0.972 | 599, 970, 86, 80 | `1`, pistol picture | number 11.5 | outline #494D50 with lighter highlights #B5C3B5; fill #202323 at ~85 % | 1 | as left | all four cut ~5 px | none |
| E12b | Slot 2, selected (weapon) | 0.359, 0.900, 0.405, 0.970 | 690, 972, 87, 76 | `2`, rifle picture | 11.5 | outline #9FECE8 (core #B4EEEE); fill #0D2522; tiny dots at two corners | 1.5 | ~85 % | cut ~5 px | cyan ~4 px |
| E12c | Slots 3, 4, 6, 7, 8, 9, 0 | x0 = 0.407, 0.446, 0.485, 0.523, 0.562, 0.600, 0.638; y 0.902 to 0.969; each ~0.036 wide | each ~69 x 72 | numbers `3` `4` `6` `7` `8` `9` `0` (there is **no 5**; the 4 is drawn over another digit); slot 3 medkit with `4`, slot 4 grenade with `3` | number 11.5, count 10.6 | number #D0E9EA; count white | 1 | ~85 % | cut ~5 px | none |
| E12d | Hotbar baseline | from 0.247 to 0.749 at y ~0.984 (part of F18) with a brighter centre dash 0.493 to 0.513 | | | | #7CAAAE, dash #A4F5F7 | 2.3 | | | dash ~3 px |
| E13 | Target brackets | 0.372, 0.465, 0.401, 0.507 | 714, 503, 55, 45 | (four L-shaped corners round a distant person) | n/a | #B2C8C2 | 1 | none | legs ~10 px | none |

Notes:

- There is **no centre crosshair** in the picture; E13 is the only marker in the middle of the view.
- The bar fills are not drawn to their numbers except experience (63 % drawn for 62 %): energy is drawn at 86 % for
  92 %, carry at 35 % for 57 %, the notice bar at 29 % for 2.4 %. Draw fills from data.
- Slots 1 and 2 are about 25 % wider than slots 3 to 0 (they hold the two weapons), which matches the game's hotbar
  (1 primary, 2 sidearm).

## 2. The visor frame

The frame is a set of open polylines, not a closed border. Most of it is a dim 1 to 2 px line (#5F7A7D to #7CAAAE);
four places are lit (thick bright segments, core #77D5F1 to #81D7F0 with an ~8 px glow): the two short bars on each
side at mid-height. Outside the frame the visor corners are near-black (#080E11 to #0E0F0E at about 95 %).

### 2.1 Paths (normalised, x from left, y from top)

Left side and corners (as measured). The right side mirrors the left with x replaced by 1 - x unless listed separately.

| id | what | points | weight at 1080p, colour |
|---|---|---|---|
| F01 | Top-left outer diagonal (corner cut of the visor) | (0.0293, 0.0000) -> (0.0000, 0.1031) | 2.3 px, #BEEFF4 core over the lit part (0.0275, 0.0064) -> (0.0120, 0.0606), dimmer beyond |
| F02 | Top-left rim arc, outer | (0.0568, 0.0372) -> (0.0419, 0.0744) -> (0.0269, 0.1222) -> (0.0150, 0.1700) -> (0.0048, 0.2125) -> (0.0000, 0.2285) | 1 px, #5F7A7D |
| F03 | Top-left rim arc, inner | (0.0526, 0.0638) -> (0.0359, 0.1169) -> (0.0239, 0.1700) -> (0.0132, 0.2179) -> (0.0090, 0.2391) | 1 px, #5F7A7D |
| F04 | Upper side box (the bracket the lit bar hangs from) | (0.0000, 0.2359) -> (0.0389, 0.2614) -> (0.0311, 0.2976) -> (0.0191, 0.2901) | 1.5 px, #5F7A7D |
| F05 | Upper lit segment | (0.0284, 0.2582) -> (0.0221, 0.2922) -> (0.0156, 0.3321) | **7 px**, #77D5F1, glow ~8 px |
| F06 | Gauge arc, outer | (0.0144, 0.3337) -> (0.0084, 0.3773) -> (0.0060, 0.4251) -> (0.0066, 0.4782) -> (0.0114, 0.5260) | 1 px, #507073 |
| F07 | Gauge arc, inner | (0.0245, 0.3369) -> (0.0203, 0.3826) -> (0.0185, 0.4251) -> (0.0194, 0.4782) -> (0.0233, 0.5260) | 2 px, #526D6F |
| F07t | Gauge ticks between F06 and F07 | short horizontal ticks (~6 px) at y = 0.3422, 0.3486, 0.3581, 0.3714, 0.3868, 0.4049, 0.4198, 0.4283, 0.4384, 0.4458, 0.4665, 0.4729, 0.4846, 0.4952, 0.5074, 0.5197 | 1.5 px, #5F7A7D |
| F08 | Lower lit segment | (0.0120, 0.5303) -> (0.0179, 0.5685) -> (0.0254, 0.6121) | **7 px**, #79D7EE, glow ~8 px |
| F09 | Lower side box | (0.0030, 0.5877) -> (0.0293, 0.5739) -> (0.0383, 0.6164) -> (0.0060, 0.6376) -> (0.0000, 0.6408) | 1.5 px, #5F7A7D |
| F10 | Lower rim arcs (two, parallel) | (0.0000, 0.6270) -> (0.0120, 0.7014) -> (0.0224, 0.7758); and (0.0084, 0.6376) -> (0.0209, 0.7226) -> (0.0299, 0.7864) | 1 px, #5F7A7D |
| F11 | Lower-left accent diagonal | (0.0000, 0.7566) -> (0.0173, 0.8077) -> (0.0359, 0.8650) | 1.5 px, #7CAAAE |
| F12 | Bottom-left corner and level-plate bracket | (0.0000, 0.8905) -> (0.0239, 0.9756) -> (0.0287, 0.9841) -> (0.2285, 0.9841) -> (0.2389, 0.9624) -> (0.2231, 0.9160) | 2.3 px, #7CAAAE |
| F13 | Top edge, left, polyline A (ends in the compass) | (0.2697, 0.0000) -> (0.2907, 0.0149) -> (0.3038, 0.0404) -> (0.3242, 0.0485) -> (0.3427, 0.0531) | 1.5 px, #5F7A7D; the last ~0.02 has two short bright dashes #A4F5F7 |
| F14 | Top edge, left, polyline B | (0.3224, 0.0000) -> (0.3395, 0.0117) -> (0.3583, 0.0213) -> (0.3708, 0.0266) | 1 px, #5F7A7D, one bright dash |
| F15 | Top edge, right, polyline A (mirror of F13) | (0.7303, 0.0000) -> (0.7081, 0.0149) -> (0.6953, 0.0400) -> (0.6764, 0.0485) -> (0.6567, 0.0525) | as F13 |
| F16 | Top edge, right, polyline B (mirror of F14) | (0.6770, 0.0000) -> (0.6615, 0.0117) -> (0.6417, 0.0191) -> (0.6220, 0.0255) | as F14 |
| F17 | Top-right outer diagonal | (0.9671, 0.0000) -> (1.0000, 0.1063) | 2.3 px, lit like F01 |
| F18 | Bottom centre (hotbar base) | (0.2470, 0.9862) -> (0.2581, 0.9677) -> (0.2937, 0.9677) -> (0.3086, 0.9841) -> (0.6810, 0.9841) -> (0.6968, 0.9654) -> (0.7343, 0.9654) -> (0.7493, 0.9870) | 2.3 px, #7CAAAE; brighter dash at x 0.493 to 0.513 |
| F19 | Bottom-right corner and needs-plate outline | (1.0000, 0.9044) -> (0.9743, 0.9841) -> (0.7715, 0.9841) -> (0.7576, 0.9561) -> (0.7901, 0.8406) -> (0.7958, 0.8247) -> (0.9551, 0.8247) | 2.3 px, #83B0B8 |
| F20 | Bottom-right accent diagonal | (0.9835, 0.8145) -> (0.9627, 0.8661) | 1.5 px, #7CAAAE |
| CL | Compass baseline | (0.3230, 0.0356) -> (0.6758, 0.0356) | 2.3 px, #57858A, fading at both ends |

Right side, checked against the picture: the lit segments are at (0.9716, 0.2582) -> (0.9845, 0.3321) and
(0.9880, 0.5303) -> (0.9746, 0.6121), the gauge arcs and their tick dots mirror F06, F07 and F07t, and the side boxes
mirror F04 and F09. The right rim arcs (mirror of F02, F03) are faint and mostly hidden behind the panel. The lower
right uses F19 and F20 instead of mirrors of F10 to F12.

### 2.2 Edge darkening

Mean luminance (0 to 255) drops to about 15 to 25 within 0.01 of the left and right edges at mid-height (the frame
line itself reads 60 to 100) and to about 12 within 0.015 of the top. The corners outside F01, F17, F12 and F19 are
#080E11 to #0E0F0E. Rebuild as a visor mask: black at ~95 % outside the corner diagonals, plus a vignette that reaches
about 0.03 of the frame width inward.

### 2.3 Compass ticks

17 ticks at normalised x = 0.3445, 0.3630, 0.3810 (SW), 0.4001, 0.4193, 0.4378 (W), 0.4587, 0.4797, 0.5006 (NW,
under the pointer), 0.5215, 0.5431, 0.5628 (N), 0.5819, 0.6017, 0.6208 (NE), 0.6388, 0.6567. That is one tick per
15 degrees, 240 degrees across the strip, a mean pitch of 37.5 px at 1080p (2.5 px per degree; the painted spacing is
slightly wider near the centre). Minor ticks ~8 px tall, labelled ticks ~14 px, all above the line; labels sit below.

## 3. The projected panel

### 3.1 Screen quad

Corners of the panel's rectangle with its chamfers extended (the lower-left corner is virtual: that corner is cut away,
see 3.4):

| corner | source px | normalised | 1080p |
|---|---|---|---|
| top-left | 862, 106 | 0.5156, 0.1126 | 990, 122 |
| top-right | 1601, 92.5 | 0.9575, 0.0983 | 1838, 106 |
| bottom-right | 1525, 658 | 0.9121, 0.6993 | 1751, 755 |
| bottom-left (virtual) | 779, 625 | 0.4659, 0.6642 | 894, 717 |

Edges in source px: top 739, right 571, bottom 747, left 526. The top edge rises 1.05 degrees to the right, the
bottom edge falls 2.5 degrees to the right, the left edge leans 9.1 degrees and the right edge 7.65 degrees from
vertical, both with their tops further right. The right edge is 8.6 % taller than the left: the right side is nearer
in depth. The quad covers 25.6 % of the frame; its projective centre is at (0.7035, 0.3907).

Implied tilt: the panel is turned toward the viewer about its vertical axis (right side nearer in depth), with an
italic lean that a real rectangle cannot produce at a normal field of view. Solving the quad as a rectangle with a free
focal length needs a 9.4 degree field of view (a telephoto), so the painting is not a pinhole projection; section 3.3
gives the best physical fit.

### 3.2 Inner layout (panel-local u, v)

Measured on the rectified picture (1480 x 1090 px for the rectangle; 1 rectified px = 0.280 mm on a 0.414 m panel and
about 0.576 px on screen at 1080p). Sizes in brackets are millimetres on the panel from the pose in 3.3.

**Frame and plate**

- Outer border: 2 px bright line, core #C9FFFF (top edge dimmer, #67A4B3), with a narrow 1 to 2 px outer glow and an
  inner glow that brightens the backing over the last ~10 rectified px (#19353E to #266576).
- Top-right corner cut 40 x 40 rectified px (u 0.973 to 1.0, v 0 to 0.037). Bottom-right corner cut ~20 px.
- Left edge: a second rail just inside the outer line, stepped inward with two short diagonals between v 0.04 and
  v 0.10 (a bracket notch beside the title plate).
- Backing: #0B2126 to #13292E. Over the bright sky its opacity reads about 70 % (panel #364955 over sky #B4A0A0); the
  section boxes and cells add a further dark fill so their interiors read about 90 %.

**Header (title plate)**

- Title plate: u 0.046 to 0.470, v 0.002 to 0.052, a dark bar (#0D2026) with a slanted right end (~45 degrees).
- `TAB` chip: u 0.076 to 0.143, v 0.011 to 0.050, filled #307A84 (core #3F9EA9), rounded ~4 px, text `TAB` #D4FFFF;
  a short dash `-` before it at u 0.06.
- Title text: u 0.199 to 0.427, v 0.016 to 0.039: `//  LATTICE INVENTORY`, #D8FCFF, cap v 0.0239 (15 px on screen,
  7.5 mm).
- Close button: u 0.929 to 0.968, v 0.017 to 0.064, square outline box (2 px, #C9FFFF) with an `X`.
- Header rule: full width at v 0.072, 1 px, #2C4F5A.

**Tab bar**

- Band u 0.052 to 0.970, v 0.075 to 0.180, fill #16282F; icons in v 0.084 to 0.127, labels in v 0.144 to 0.162.
- Tabs and widths (u): `INVENTORY` 0.052 to 0.211 (active), `EQUIPMENT` 0.211 to 0.355, `IMPLANTS` 0.355 to 0.499,
  `STATS` 0.499 to 0.622, `CRAFT` 0.622 to 0.731, `MAP` 0.731 to 0.834, `JOURNAL` 0.834 to 0.970. Thin vertical
  dividers (1 px, #2C4F5A) between inactive tabs.
- Active tab: filled #235B68, outline 2 px #27C6CB (core #29ADBB), all four corners cut ~10 rectified px, label
  #E3FFFF, a soft inner glow; inactive labels #D6F8FE. Label cap v 0.0183 (11.5 px on screen, 5.7 mm).

**Equipment figure (left section)**

- Section box u 0.028 to 0.402, v 0.200 to 0.899 (no visible outline at the top; inner glow along its right side).
- Holographic figure u 0.155 to 0.297, v 0.221 to 0.742: a full-body armoured person, front view, translucent cyan
  (#A7DFED, saturated #7FC3D2) with brighter edges; standing on an ellipse u 0.157 to 0.297, v 0.723 to 0.749; a
  perspective floor grid u 0.101 to 0.365, v 0.666 to 0.820 that continues down into the projection beam.
- Seven slot boxes, each about 0.072 x 0.086 (30 x 27 mm), outline 1.5 px #4A8392, fill #0B1B1C, corners cut ~6 px,
  each with an item picture:

| slot | box u0, v0, u1, v1 | leader line goes to |
|---|---|---|
| helmet | 0.048, 0.235, 0.120, 0.321 | the head (right, then down at 45 degrees) |
| jacket | 0.047, 0.372, 0.118, 0.458 | the chest |
| trousers | 0.051, 0.521, 0.126, 0.607 | the hips (right, then up) |
| headgear (visor or headband) | 0.300, 0.224, 0.373, 0.310 | the head |
| vest | 0.318, 0.340, 0.389, 0.427 | the right shoulder or chest |
| gloves | 0.320, 0.469, 0.393, 0.556 | the right hand |
| belt item (canister) | 0.307, 0.623, 0.383, 0.714 | the belt, via a right-angle path |

  Leader lines: 1 px, #4A8392 to #8EDEED, orthogonal runs joined by 45 degree segments, ending in a small dot at the
  body part.

**Backpack (upper right section)**

- Section box u 0.418 to 0.978, v 0.205 to 0.628.
- Header row: `BACKPACK` u 0.429 to 0.545, v 0.222 to 0.244, #F5FFFF, cap v 0.0220 (13.8 px, 6.9 mm); `24 / 40 SLOTS`
  u 0.580 to 0.706, #BDF2F5, cap v 0.0193; bag icon u 0.828 to 0.849; `34.2 / 60.0 KG` u 0.860 to 0.966, #BDF2F5.
  Underline u 0.429 to 0.949 at v 0.260, 1 px.
- Grid: 5 columns x 3 rows in u 0.427 to 0.969, v 0.280 to 0.620. As painted the columns are uneven: in row 1 the
  selected first cell is 0.155 wide (about 1.5 cells) and the other four 0.083 to 0.097; rows 2 and 3 are
  0.093 to 0.113. For the rebuild use equal cells of 0.1036 x 0.108 (43 x 34 mm) with gaps of 0.006 (u) and 0.008 (v),
  and let a long item span two columns.
- Cell: fill #0B1B1C, outline 1 to 2 px #0C3537 to #2B6D6E, corners cut ~6 px, item picture centred, count badge at
  the bottom right, #CEECED, cap v 0.0165 (10.4 px). Counts as drawn (row by row): rifle (none, a tiny `13` in the
  corner), pistol (none), ammunition crate `240`, medkit `4`, energy cell `3`; plates `12`, cable `6`, circuit module
  `8`, case `2`, crystal `5`; canister `7`, ration pack `4`, two cylinders `3`, chip `2`, drone ball `1`.
- Selected cell (row 1, column 1): outline 2 px #B6FCFA (saturated #9AF1EB), fill #0E3F3F, outer glow ~6 px.
- The header says 24 of 40 slots are used but only 15 cells are visible: the grid scrolls or the painting simplified.

**Weapon detail (lower right section)**

- Section box u 0.425 to 0.972, v 0.639 to 0.933, fill #0B2126; the top-left and top-right corners cut ~20 px.
- Name `KAR-7C` u 0.442 to 0.533, v 0.664 to 0.687, #F8FFFF, cap v 0.0229 (14.4 px); type `ASSAULT RIFLE` u 0.549 to
  0.653, #D1ECEF, cap v 0.0147; underline u 0.442 to 0.669 at v 0.698.
- Tag chip `PRIMARY` u 0.855 to 0.939, v 0.650 to 0.680, fill #0D6A60 (#429E97 saturated), text #BAF8F7, cap
  v 0.0156.
- Weapon picture u 0.461 to 0.781, v 0.715 to 0.828 (side view, grey metal, no cyan tint).
- Stats column u 0.823 to 0.954, five rows at v 0.703, 0.739, 0.776, 0.813, 0.851 (each 0.018 high, pitch 0.037):
  `DMG 48`, `ROF 710`, `RNG 320 m`, `ACC 88%`, `WT 4.6 kg`; label left-aligned #D1ECEF, value right-aligned #E7F9FF,
  cap v 0.0174 (11 px); 1 px dividers between rows (#1E4A50).
- Attachment boxes: `MUZZLE` u 0.457 to 0.553, `OPTIC` 0.576 to 0.671, `MODULE` 0.695 to 0.791, all v 0.851 to 0.896,
  outline 1.5 px #4A8392, corners cut, a small icon inside; labels below in v 0.901 to 0.911, cap v 0.0101 (6.3 px:
  too small for the game, use at least 9 px).

**Footer**

- Strip u 0.356 to 0.991, v 0.939 to 1.000 (it starts after the cut corner), fill #234852 (#307686 brightest).
- Key hints, text #CCE9F1, cap v 0.0183 (11.5 px): mouse icon + `Equip` (u 0.394 to 0.461), `[R]` + `Compare`
  (0.494 to 0.594), `[F]` + `Mod` (0.628 to 0.693), `[X]` + `Drop` (0.730 to 0.799), `[Esc]` + `Close` (0.898 to 0.976,
  right-aligned). Keycaps are 1.5 px outline squares with rounded corners.

### 3.3 Pose for a 50 degree camera

Method (`pose_fit.py`): a pinhole camera with a vertical field of view of 50 degrees on the 1672 x 941 frame
(f = 1009 source px, 1158 px at 1080p); unknowns are the panel's width and height, the direction to its centre (the
distance is fixed at 0.62 m) and its rotation; the four corners are fitted by least squares
(`scipy.optimize.least_squares`, 12 starting poses). Camera space is Unity's: x right, y up, z forward. The panel is
a Unity Quad (front face toward its local -z) with rotation `Quaternion.Euler(pitch, yaw, roll)` as its
`localRotation` under the camera (R = Ry(yaw) Rx(pitch) Rz(roll)).

**A. Flat rectangle (recommended for the game)**

| quantity | value |
|---|---|
| centre | (0.196, 0.056, 0.586) m; distance 0.620 m |
| size | 0.414 m wide x 0.314 m high (aspect 1.318) |
| rotation, Unity localEulerAngles (x, y, z) | (-3.9, 8.6, -3.7) |
| front normal in camera space | (-0.148, -0.069, -0.987); 10.0 degrees short of facing the eye |
| corner depth (z) | top-left 0.603, top-right 0.544, bottom-right 0.568, bottom-left 0.628 m |
| corner distance from the eye | left edge 0.63 to 0.64 m, right edge 0.70 to 0.71 m |
| reprojection error | RMS 24.1 source px = 27.7 px at 1080p; worst corner 32.5 source px (37 px at 1080p, bottom-left); top-left 29, top-right 12, bottom-right 16 source px |
| centre on screen | (0.701, 0.398) |

The error is the painted shear, not noise: a rectangle cannot lean both side edges the same way at this field of
view. The right edge is nearer in depth but further from the eye, which is what "yawed so the right edge is further
away" in ARCHITECTURE section 3.2 describes.

**B. Sheared rectangle (exact match)**

Let the mesh's top edge sit 0.040 m to the right of its bottom edge (a 7.3 degree italic shear in the panel's own
plane): centre (0.197, 0.060, 0.585) m, 0.416 x 0.316 m, rotation (3.0, 6.8, -1.5), reprojection error 0.000 px.

Pitch is the least certain value: it moves from -3.9 to +3.0 degrees between the two fits because the shear trades
off against pitch and roll. Yaw (7 to 9 degrees toward the viewer) and the size are stable. All of this holds only for
a 50 degree camera; at another field of view re-run the script.

### 3.4 Panel outline as drawn (normalised screen coordinates)

The visible outline is the quad of 3.1 with the lower-left corner cut away by the beam:

- top-left (0.5156, 0.1126) along the top to the top-right cut (0.9446, 0.0987) -> (0.9559, 0.1199),
- down the right edge to bottom-right (0.9121, 0.6993) (small cut),
- along the bottom to the footer step (0.6317, 0.6772) -> (0.6210, 0.6630),
- the long diagonal cut (0.6163, 0.6530) -> (0.4741, 0.5795) (panel-local from (0.001, 0.849) to (0.352, 0.961)),
- up the left edge to the top-left.

## 4. The wrist device and the arm

- **Arm.** The character's **left** forearm, held across the lower part of the view, from the near bottom-left (sleeve
  entering the frame from x 0 to 0.36 at the bottom edge) to a closed gloved fist at the right (fist 0.588, 0.688 to
  0.757, 0.931). The back of the wrist faces the eye and slightly up; knuckles point right. The forearm's axis rises
  about 8 to 11 degrees from left to right and recedes in depth (the sleeve is ~1.4 times wider on screen than the
  wrist). Silhouette, normalised: (0.000, 0.829) (0.072, 0.781) (0.150, 0.744) (0.239, 0.701) (0.299, 0.661)
  (0.419, 0.650) (0.514, 0.648) (0.589, 0.680) (0.676, 0.680) (0.736, 0.733) (0.757, 0.829) (0.736, 0.925)
  (0.670, 0.914) (0.574, 0.850) (0.478, 0.882) (0.389, 0.956) (0.359, 1.000) (0.000, 1.000): about **19 % of the
  frame** (hand-traced, plus or minus 2 %).
- **Materials, elbow to hand.** Heavy, dusty dark-brown canvas or waxed-cloth sleeve (#1E1812 to #2E221A) with one
  burnt-orange stripe across it (#91390D, saturated #81330C) at about x 0.32 to 0.35; a stack of bracers and straps:
  a black leather strap with a steel buckle, a ribbed black rubber gauntlet section, a worn grey canvas band with a
  small white tag patch, a thin orange-edged band (#6D3622), then the device; a dark leather tactical glove with
  quilted and perforated panels, padded knuckles and stitching, dust in the creases.
- **Device form.** A chunky, armoured wrist unit on the back of the wrist: an octagonal gunmetal bezel (#181512
  housing, worn edge highlights) with bolted corner guards, a flat recessed screen and a raised emitter housing on the
  top edge (the edge toward the fingers and up). Overall box 0.510, 0.652 to 0.587, 0.810 (148 x 170 px at 1080p);
  screen 0.526, 0.696 to 0.580, 0.776 (104 x 86 px). Screen-to-housing ratio about 0.6 in each direction. Device centre
  (0.549, 0.731); the wrist joint (between the device and the glove cuff) at about (0.589, 0.744).
- **Lit elements.** Emitter slot on the top edge, 0.516, 0.652 to 0.562, 0.678, white-cyan core #F1FFFF, the brightest
  point in the picture; a cyan light bar just under it, 0.531, 0.680 to 0.559, 0.689 (#34CBE3, core #DEFFFF); a second
  light bar under the screen, 0.547, 0.781 to 0.573, 0.787 (core #E6FFFF); a vertical white-cyan slit on the right
  bezel at about x 0.580, y 0.715 to 0.751; small cyan dots at the screen's corners and thin cyan HUD lines across the
  dark teal glass (#1B3340); a vertical **amber tab** on the left side, 0.510, 0.704 to 0.522, 0.759 (#F88F1E, with
  illegible dark printing).
- **Logo** (0.542, 0.719 to 0.567, 0.764, #D5FFFF with a cyan glow): a crossbarless "A" made of two thick slanted
  strokes, with a small filled triangle (an arrowhead) set inside its lower right and a thin line running down from it,
  like a map pin or cursor. It echoes the A of the wordmark. A line of tiny illegible text sits above it.
- **Where light leaves.** Only from the emitter slot on the top edge, upward and away from the viewer toward the
  panel's cut corner. The light bars light the bezel locally (cyan rim light on the top guard and the glove's cuff).

## 5. The projection beam

- **Shape.** A fan of light from the emitter slot (base 0.516 to 0.562 wide at y 0.652 to 0.678) to the panel's
  cut edge. Left boundary from the emitter's left end (0.513, 0.655) to the panel's left edge at (0.474, 0.580);
  the beam widens to the right and its rays reach the cut edge (0.474, 0.580) to (0.616, 0.653) and continue faintly
  behind the translucent panel up to about (0.647, 0.518). Bounding box of the bright part 0.475, 0.582 to 0.634,
  0.678.
- **Content.** 10 to 14 thin bright rays (1 px, #72ECF2, core #A4F5F7) converging on the emitter; a soft translucent
  cyan fill between them (about 15 to 25 % over the scene, strongest at the base); a perspective grid (the panel's
  floor grid continued) drawn across the fan in 1 px lines with brighter dots at the crossings.
- **Glow.** White-cyan bloom ~25 to 30 px (1080p) round the emitter; the fan fades with distance from the emitter and
  is brightest along its left edge.
- **Particles.** Sparse small bright dots along the grid lines and rays (data motes), no smoke, no large sparks.

## 6. Palette

| role | hex | notes |
|---|---|---|
| Cyan, hot core | #E3FFFF (range #CDFFFF to #F1FFFF) | cores of lit lines, selected outlines, emitter, XP fill |
| Cyan, bar fill (aqua-mint) | #5FF3E7 (#50EDEA, #57F3E5) | needs bars |
| Cyan, frame lit segment (sky cyan) | #77D5F1 (#81D7F0) | lit frame segments |
| Cyan, device light bar | #34CBE3 | device bars, beam saturation |
| Cyan, beam rays | #72ECF2 (core #A4F5F7) | projection |
| Cyan, outline teal | #27C6CB (#29ADBB) | active tab outline, panel outlines |
| Cyan, structural mid | #4A8392 | slot boxes, leader lines |
| Cyan, dim structural line | #57858A, #3D6061 | compass line, plate frames |
| Teal fills | #307A84 (chip), #235B68 (active tab), #0D6A60 (tag chip), #234852 (footer) | |
| Mint status | #5BEED2 (#66EBCF, #6ADEC6) | `ONLINE`, `STABLE`, `LOCKED` |
| Text white (cool) | #F8FFFF | titles and values |
| Text body | #E3F0F1 | objectives |
| Text pale cyan | #D6F8FE, #CCE9E8 | labels, panel text |
| Text grey label | #B7C5C6 | secondary labels |
| Warm white | #F2F3F2 (wordmark), #F4F1EE (notice body) | |
| Amber, saturated | #F4931D (#F88F1E) | warning icon, device tab |
| Amber, bar | #EDA02D (core #F5B04A) | notice bar |
| Amber, text | #DAA35A (#D89327) | notice title |
| Amber, pale | #F3D193 (core #FCDFA8) | `PRIMARY //` |
| Amber, marker | #E39943 (#EAA757) | objective diamonds |
| Amber, dim frame | #A9835F to #CA9F70; track #845B35 | notice frame |
| Red | #B1382E (#C54D42) | medkit item pictures only, not UI |
| Burnt orange | #91390D | sleeve stripe (scene material) |
| Grey, light | #9C9D9C, #A6B3B2 | coordinates, checkboxes |
| Grey, outline | #494D50 (#B5C3B5 highlights) | unselected hotbar slots |
| Track, dark | #2B3E3E (needs), #1F3435 (XP) | bar tracks |
| Divider | #2D3B3D | rules in the HUD |
| HUD plate backing | #0A1418 at about 50 to 70 % | objective, level, needs plates |
| Hotbar slot backing | #202323 at about 85 % (selected #0D2522) | |
| Notice backing | #1C1C1A (warm) at about 50 % | |
| Panel backing | #0B2126 at about 70 % at the edges, about 90 % inside boxes (#0B1B1C cells, #13292E body) | |
| Visor mask | #080E11 at about 95 % | outside the frame corners |

Opacity method: backing colour = a x tint + (1 - a) x scene, solved per channel against the scene just outside the
plate (for example panel #364955 over sky #B4A0A0 gives a = 0.62 to 0.75; hotbar slot #202323 over #9C7B6D gives
a = 0.85). The scene behind is not uniform, so these are estimates.

## 7. Icons

Source crop rectangles are `x, y, w, h` in source px (HUD) or rectified px (panel); the files are in
`.../scratchpad/concepts/crops1/` and can be re-made with `icons.sh`.

| icon | description | crop file | rectangle |
|---|---|---|---|
| Objective diamond | amber double-outline diamond with a small inner mark | icon_hud_objective_diamond.png | 78, 130, 26, 26 |
| Checkbox | empty rounded square | icon_hud_checkbox.png | 100, 162, 22, 20 |
| Heart | filled heart with a check-mark cut-out | icon_hud_heart.png | 73, 339, 28, 24 |
| Lungs | filled lungs with trachea | icon_hud_lungs.png | 73, 409, 28, 26 |
| Thermometer | bulb thermometer with scale ticks | icon_hud_thermometer.png | 78, 448, 20, 28 |
| Radiation | trefoil | icon_hud_radiation.png | 73, 488, 28, 26 |
| Map player | filled triangle, apex up | icon_hud_minimap_player.png | 143, 621, 26, 24 |
| Map objective | amber diamond | icon_hud_minimap_objective.png | 100, 581, 28, 28 |
| Compass pointer | filled triangle, apex down | icon_hud_compass_pointer.png | 826, 15, 22, 18 |
| Brain | line-art brain, side view | icon_hud_brain.png | 1230, 9, 76, 64 |
| Check mark | tick before `STABLE` and `LOCKED` | icon_hud_check.png | 1553, 35, 20, 14 |
| Warning | filled triangle with `!` | icon_hud_warning.png | 1414, 689, 30, 26 |
| Energy | lightning bolt | icon_hud_energy_bolt.png | 1330, 783, 26, 26 |
| Hydration | water drop with a highlight | icon_hud_hydration_drop.png | 1330, 818, 26, 26 |
| Nutrition | fork and knife | icon_hud_nutrition_cutlery.png | 1330, 851, 26, 28 |
| Carry | shopping-bag shape with a down chevron | icon_hud_carry_bag.png | 1330, 884, 26, 28 |
| Target brackets | four corner brackets | icon_hud_target_bracket.png | 614, 434, 64, 50 |
| Hotbar pistol | rendered pistol, side view | icon_hotbar_pistol.png | 528, 858, 64, 50 |
| Hotbar rifle | rendered rifle, side view | icon_hotbar_rifle.png | 603, 858, 72, 50 |
| Hotbar medkit | red case with a white cross | icon_hotbar_medkit.png | 690, 862, 46, 40 |
| Hotbar grenade | olive fragmentation grenade | icon_hotbar_grenade.png | 760, 858, 36, 54 |
| Device logo | crossbarless A with an inner arrowhead | icon_device_logo.png | 896, 668, 62, 56 |
| Wordmark | `ASHFALL` display lettering | icon_logo_wordmark.png | 84, 14, 340, 48 |
| Tab Inventory | open box, front three-quarter | icon_panel_tab_inventory.png | 180, 108, 76, 64 (rect) |
| Tab Equipment | shield outline with a small diamond | icon_panel_tab_equipment.png | 400, 104, 76, 64 |
| Tab Implants | diamond with a circle and a vertical line through it | icon_panel_tab_implants.png | 612, 102, 76, 66 |
| Tab Stats | bar chart with a trend line | icon_panel_tab_stats.png | 818, 102, 76, 62 |
| Tab Craft | crossed spanner and screwdriver | icon_panel_tab_craft.png | 982, 102, 76, 62 |
| Tab Map | folded map | icon_panel_tab_map.png | 1140, 104, 76, 60 |
| Tab Journal | page with lines | icon_panel_tab_journal.png | 1312, 106, 76, 62 |
| Close | `X` in a square | icon_panel_close.png | 1388, 32, 72, 64 |
| Weight | bag with a padlock-like handle | icon_panel_weight_bag.png | 1238, 254, 44, 44 |
| Mouse | mouse outline (left button) | icon_panel_mouse.png | 596, 1046, 42, 54 |
| Key R | keycap with `R` (also F, X by the same pattern) | icon_panel_key_R.png | 744, 1048, 52, 50 |
| Key Esc | wide keycap with `Esc` | icon_panel_key_Esc.png | 1342, 1048, 64, 50 |
| Slot helmet | combat helmet | icon_panel_slot_helmet.png | 86, 270, 116, 106 |
| Slot jacket | padded jacket | icon_panel_slot_jacket.png | 84, 420, 116, 106 |
| Slot trousers | trousers with knee pads | icon_panel_slot_trousers.png | 92, 582, 120, 106 |
| Slot headgear | visor band or headgear | icon_panel_slot_headband.png | 458, 258, 120, 106 |
| Slot vest | armoured vest | icon_panel_slot_vest.png | 484, 385, 118, 106 |
| Slot gloves | pair of gloves | icon_panel_slot_gloves.png | 488, 525, 118, 106 |
| Slot belt item | canister or grenade on a clip | icon_panel_slot_canister.png | 470, 694, 122, 110 |
| Figure | holographic full-body figure | icon_panel_figure.png | 220, 250, 260, 600 |
| Items 01 to 15 | rifle, pistol, ammunition crate, medkit, blue energy cell, metal plates, coiled cable, circuit module, armoured case, cyan crystal, canister bottle, `MRE` ration pack, two cylinders, chip, spherical drone | icon_panel_item_01_rifle.png ... icon_panel_item_15_drone.png | rows of the grid in 3.2 |
| Weapon picture | rifle, side view, large | icon_panel_weapon_picture.png | 696, 790, 490, 140 |
| Attachment muzzle | suppressor or muzzle device | icon_panel_attach_muzzle.png | 692, 942, 150, 76 |
| Attachment optic | scope seen end-on | icon_panel_attach_optic.png | 869, 942, 150, 76 |
| Attachment module | rail module | icon_panel_attach_module.png | 1045, 942, 150, 76 |

Contact sheets: `sheet_icons_hud.png`, `sheet_icons_panel.png`, `sheet_icons_items.png` in the same folder.

## 8. Readouts with no data source in the game as it stands

- `HR 72 bpm` (heart rate)
- `O₂ 98%` (oxygen)
- `TEMP 36.6°C` (body temperature)
- `RAD 0.03 mSv/h` (radiation dose rate)
- `ENERGY 92%`
- `NEURAL SYNC 98%`
- `IMPLANT STATUS ✓ STABLE`
- `OCULAR CAL ✓ LOCKED`
- `LATTICE LINK ONLINE`
- `IMPLANT NOTICE`: `Ocular calibration drift (2.4%)` and its bar
- `LATTICE v3.7.4  [OCULAR-HUB]` and `TIR // MID-RIM COLONY` (fixed captions)
- `TIR  -41.336, 115.772` (a latitude and longitude style coordinate)
- The weapon designation `KAR-7C` and the tag `ASSAULT RIFLE` (names not in the game's data)
- The rifle cell's tiny `13`

## 9. Not verified and open points

- Lettering is not identified; cap heights are measured, letter widths and tracking are not.
- Colours come from a compressed painting; glow radii are estimates from line profiles, not a fitted falloff.
- The device's small printed text and the amber tab's printing are illegible at this resolution.
- The arm silhouette and its 19 % share were hand-traced.
- Backing opacities are solved against neighbouring scene pixels, not the pixels actually behind the plates.
- The panel pose is solved for 50 degrees only; pitch is uncertain by about 7 degrees between the two fits.
- Painting inconsistencies to correct, not copy: the hotbar has no slot 5; the stray `P` in the heart-rate row;
  bar fills that do not match their numbers; uneven inventory columns; 15 visible cells for 24 used slots; 6 px
  attachment labels.
