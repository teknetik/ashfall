# Anchor shot: numeric measurement B

24 November 2026, task `shot-measure-b`. Measured by segmentation and model fitting in Python, independently of
measurement A (which reads landmarks from crops; not read before writing this). No game code changed, no Unity job run.
Scripts, intermediate JSON and every overlay are in [tools/b/](tools/b) and [tools/b/out/](tools/b/out); the one-page
overlay of all fits is `tools/b/out/sheet-all.png` (per picture: `all-c3.png`, `all-c4.png`, `all-g.png`).

Pictures, all at 1920 x 1080 (the paint-overs resampled from 1672 x 941 with Lanczos):

| Key | Picture |
| --- | --- |
| c3 | `concepts/concept-3-corrected-reference.png` ("slight correction") |
| c4 | `concepts/concept-4-facing-camera-reference.png` ("facing toward the camera") |
| g | `concepts/concept-3-source-game-frame.png`, our frame. Same md5 as `native/ccheck1/run/1300-02-tab-first.png`, so the rig's true values come from `native/ccheck1/report.json` (copied to `tools/b/truth_ccheck1.json`) |

c3 and c4 differ only inside the workspace: below it the two files differ by 4.7 grey levels on average and 1.2 % of
pixels by more than 24 (`diff34.py`). The arm, hand, device and fan numbers of c4 are therefore the same painting as
c3, measured again, not an independent second reading.

## 0. Bottom line

- **Workspace angle.** c4 is a screen-parallel rectangle (yaw -1.0, pitch +0.5, roll -0.2 degrees; it fits a perfect
  rectangle to 0.17 px). c3 is turned **further toward the eye than our frame**, not less: its right edge is 18.6 %
  taller than its left (ours 11.2 %). Best estimate for c3: **yaw -14 +-2 degrees (Unity `surfaceEuler.y` about +14;
  ours +8.35), pitch 0 +-1.5 (Unity x about 0; ours -2.84), roll -3 +-1.5 (ours -2.99)**. In c3 the panel faces the
  eye horizontally to within about 2 degrees and does not tip down toward it at all. The painted quad is not an exact
  perspective rectangle (6 px rms, axes skewed 2.4 degrees), which is why the range is wide.
- **Sizes.** Against our frame, c3's device is 0.77 times as wide, its hand 0.87 times as long, its wrist 0.56 times
  as thick, and its workspace about as wide (0.96) but only 0.81 times as tall (aspect 1.55 against 1.32; c4 1.76).
- **Method error on our frame.** Workspace corners 0.4 to 1.8 px; recovered angles within 0.01 degrees and aspect
  within 0.001 of the rig's values. Arm edges from eye-placed points snapped to edges: 7.8 px mean error.

## 1. Conventions

- Pixels at 1920 x 1080, x from the left, y from the top; fractions are x / 1920 and y / 1080.
- Screen angles: degrees from the +x axis, positive rising to the right (counter-clockwise on screen). A direction
  "pointing up the screen" has an angle between 0 and 180.
- Camera for every picture: vertical field of view 50 degrees, 16:9, principal point at the centre, square pixels
  (f = 1158.0 px). Checked on our frame: projecting the snapshot's lens corners reproduces the snapshot's viewport
  outline to 0.003 px (`truth.py`). The paint-overs keep our framing (wordmark, compass and scene line up after
  scaling), so the same camera is assumed for them.
- **Plane angles, the task's convention**, all from the screen-parallel pose (panel normal along the optical axis):
  - yaw > 0: the right edge is **further** from the camera in depth than the left edge;
  - pitch > 0: the top edge is **further** in depth than the bottom edge;
  - roll > 0: the panel turned counter-clockwise as the viewer sees it (its right end up).
  - In Unity's terms (lens space x right, y up, z forward; R = Ry Rx Rz, the quad's front facing local -z, the form
    `surfaceEuler` takes): **yaw = -surfaceEuler.y, pitch = +surfaceEuler.x, roll = +surfaceEuler.z**. Our rig's
    (-2.84, 8.35, -2.99) is therefore yaw -8.35 (right edge nearer), pitch -2.84 (top edge nearer), roll -2.99.
  - "Off facing the eye": the angle between the panel's normal and the line from its centre to the eye. A
    screen-parallel panel right of and above the axis is not facing the eye; it is off by its centre's line of sight.

## 2. Methods, and their error on our own frame

| Element | Method | Error on our frame (against the rig's values in ccheck1) |
| --- | --- | --- |
| Workspace outline | Rough side lines read by eye only to place a +-10 px search window (`ws_fit.py`). On profiles every 3 px across each side, the frame line's ridge: the outermost local maximum of C = (G + B) / 2 - 0.5 R reaching 60 % of the profile's maximum, refined to sub-pixel. Total-least-squares line per side with 2.5-sigma rejection; 20 to 30 px skipped at each end (chamfers, cut, close button). Corners are the lines' intersections (virtual corners). | Corners 0.36, 1.46, 1.77, 1.19 px from the truth (TL, TR, BR, BL), the ridge lying about 1 px inside the drawn rim. Side fits 0.2 to 0.3 px rms. |
| Plane | Least squares on the 8 corner coordinates: a rectangle (unknown aspect) with 3 rotations and 3 position values, scale fixed (`pose.py`). Cross-checks that need no Euler order: yaw from the two side heights alone, pitch from the two widths alone, and each panel axis from the vanishing point of its pair of sides. Monte Carlo with every corner coordinate jittered by 1.5 px (400 draws); leave-one-corner-out. | Yaw, pitch, roll within 0.01 degrees; aspect 1.3186 against 1.3178; corner distances within 1 mm (if the width is 0.2434 m). Monte Carlo spread 0.35 (yaw), 0.33 (pitch), 0.08 (roll) degrees. |
| Device | Outline polygon placed by eye on 3x to 4x crops, every side then snapped to the strongest luminance edge within +-6 px; sides with a weak edge (where the housing meets the strap or shaded skin) keep the eye-placed line (`device2.py`). Same for the face (screen). Min-area rectangle of the outline. A colour mask (`device.py`) was tried and rejected: the strap is as dark as the housing, and in our frame the emitter's cyan light tints both. | Face centre 3.7 px from the snapshot's projected face centre. No truth for the housing outline; 3 to 5 of its 9 sides are eye-placed (+-5 px). |
| Fan | Emitter: the largest near-white cyan blob on the device's top rim (min(G, B) > 200, B - R > 40). Landing: along the workspace's lower edge (our frame: the beam cut), the run where the chromaticity B / (R + 8), smoothed, exceeds 0.90 (0.78 in our frame) 4 to 12 px below the edge. Fan edges: the lines from the emitter's ends to the landing's ends; also lines fitted to the fan mask's left and right boundary (`fan.py`). | Emitter left end 1.7 px, right end 17 px too far right (bloom), centre 7 px off the snapshot's light point. Landing left end 6 px, right end 33 px short of the cut's lower end (the far end of the fan is faint). Fan mask against the beam-on minus beam-off reference: IoU 0.87. |
| Forearm and hand, paint-overs | A Gaussian colour classifier (`skin.py`) found the shaded skin but not the lit skin: lit forearm R/G 1.38 against sand 1.23 to 1.30. So outline points were placed by eye on 3x to 4x crops (`c3-forearm-fine.png`, `c3-sleeve.png`, `c3-hand-fine.png`, `c3-hand-low.png`), densified every 3 to 4 px and each snapped to the strongest luminance edge within +-5 px along the normal (`arm2.py`). Lines fitted to the forearm's top and bottom edges. | Calibrated on our frame's forearm top edge, against our exact mask: 7.8 px mean absolute error, bias -4.4 px, worst 42 px; a fitted line 2.9 degrees off over a curved stretch. On c3's straight bare forearm the snapped edges fit lines to 0.8 px (top) and 3.2 px (bottom) rms. |
| Forearm and hand, our frame | Exact mask: our frame against the check's two arm-lowered cover frames (> 40 grey levels from both while they agree), less the sand that the walking NPC's moving shadow adds (luminance < 158) (`gmask.py`, `arm2.py`). The cover-arm frame itself is not the same instant (2 % of lower pixels differ by > 40), so it was not used. | Exact silhouette. The wrist point as defined below is 35 px below the rig's wrist joint (the joint lies nearer the back of the hand than the silhouette's middle). |

## 3. Workspace

| | c3 | c4 | g (ours) | g truth |
| --- | --- | --- | --- | --- |
| TL px (fraction) | 924.2, 129.9 (0.4813, 0.1203) | 842.5, 107.4 (0.4388, 0.0995) | 923.1, 75.2 (0.4808, 0.0696) | 922.8, 74.9 |
| TR | 1775.0, 86.5 (0.9245, 0.0801) | 1761.5, 104.8 (0.9174, 0.0970) | 1822.3, 70.6 (0.9491, 0.0654) | 1823.8, 70.2 |
| BR | 1731.8, 658.8 (0.9020, 0.6100) | 1762.8, 627.2 (0.9181, 0.5808) | 1764.4, 754.7 (0.9189, 0.6988) | 1765.6, 756.0 |
| BL (virtual) | 882.5, 612.1 (0.4596, 0.5667) | 840.7, 622.4 (0.4379, 0.5763) | 897.4, 692.0 (0.4674, 0.6408) | 897.0, 693.2 |
| Left / right edge px | 484.0 / 573.9 | 515.0 / 522.4 | 617.4 / 686.6 | |
| Right / left | **1.186** | 1.014 | 1.112 | |
| Top / bottom edge px | 852.0 / 850.5 | 918.9 / 922.0 | 899.3 / 869.3 | |
| Top / bottom | 1.002 | 0.997 | 1.035 | |
| Top edge slope | **+2.92** | +0.16 | +0.29 | |
| Bottom edge slope | -3.15 | -0.30 | -4.13 | |
| Left / right edge lean from vertical (bottom to the left = negative) | -4.94 / -4.32 | -0.20 / +0.14 | -2.39 / -4.85 | |
| Mean width x height px | 851.3 x 529.0 | 920.5 x 518.7 | 884.3 x 652.0 | |
| Bounding box w x h px | 892.5 x 572.3 | 922.0 x 522.4 | 925.0 x 684.1 | |
| Share of frame area | 21.6 % | 23.0 % | 27.8 % | 27.5 % (SHOT design) |
| Centroid px | 1328.4, 371.8 | 1301.9, 365.5 | 1351.8, 398.1 | |

Uncertainty: corners +-2 px in all three (side lines fit to 0.1 to 1.1 px rms; c3's left side is the least straight
at 1.1 px).

### Recovered plane

| | c3 | c4 | g | g truth |
| --- | --- | --- | --- | --- |
| Unity `surfaceEuler` (x, y, z), least squares | (0.70, 16.04, -3.05) | (0.50, 0.99, -0.21) | (-2.83, 8.35, -2.99) | (-2.84, 8.35, -2.99) |
| Yaw / pitch / roll, least squares | -16.0 / +0.7 / -3.05 | -1.0 / +0.5 / -0.2 | -8.35 / -2.83 / -2.99 | -8.35 / -2.84 / -2.99 |
| Yaw from side heights alone; pitch from widths alone | -14.0; -0.2 | -1.0; +0.4 | -8.3; -3.5 | (geometric -8.19; -3.24) |
| From vanishing points: yaw of the x axis; pitch of the y axis | -14.1; +0.9 | -1.0; +0.4 | -8.2; -3.2 | -8.19; -3.24 |
| x axis elevation (roll) / y axis lean | -2.1 / -4.9 | -0.2 / -0.2 | -3.0 / -2.5 | |
| Skew of the painted axes from 90 degrees | 2.4 | 0.1 | 0.0 | |
| Rectangle fit rms | **6.1 px** (corners off by up to 11 px) | 0.17 px | 0.04 px | |
| Leave one corner out: yaw / pitch range | -16.4 to -3.0 / -3.0 to +15.0 | -1.3 to -1.0 / -0.1 to +0.5 | -8.39 to -8.34 / -2.88 to -2.82 | |
| Monte Carlo 1 sigma (1.5 px corners): yaw / pitch / roll | 0.47 / 0.53 / 0.09 | 0.38 / 0.36 / 0.09 | 0.35 / 0.33 / 0.08 | |
| Aspect (width / height) | 1.55 +-0.05 | 1.764 +-0.01 | 1.319 | 1.318 |
| Line of sight to the centre (horizontal, vertical) | 15.8, 8.0 | 16.3, 8.3 | 17.6, 6.5 | 17.7, 6.4 |
| Off facing the eye (horizontal / vertical) | -0.3 / 8.7 (about 2 / 8.7 at yaw -14) | 15.3 / 8.8 | 9.3 / 3.6 | 9.3 / 3.6 |
| Farthest / nearest corner distance | 1.065 | 1.251 | 1.133 | 1.133 |
| Centre distance if the width is 0.2434 m | 0.365 m | 0.324 m | 0.350 m | 0.349 m |

Reading c3: two independent cues agree on yaw (side heights -14.0, vanishing point -14.1) and on pitch near 0
(-0.2, +0.9). The least-squares -16.0 is pulled by the painted inconsistency: the top edge rises 2.9 degrees while
the bottom falls 3.1 and both sides lean about 4.6 degrees, which no rectangle under this lens produces exactly (the
axes are sheared 2.4 degrees, an "italic" panel). Dropping TL gives (-9.0, -3.0, -2.5), close to our frame; dropping
BL gives (-16.4, -2.8, -2.9); dropping either right corner leaves pitch unconstrained. Best estimate: yaw -14 +-2,
pitch 0 +-1.5, roll -3 +-1.5 (the x axis says -2.1, the y axis -4.9).

## 4. Device (the housing without the strap)

| | c3 | c4 | g |
| --- | --- | --- | --- |
| Housing bounding box px | 926-1097 x 681-894 | 924-1097 x 678-894 | 922-1145 x 708-982 |
| Width x height px (fraction of frame) | 171.0 x 213.1 (0.089 W, 0.197 H) | 172.9 x 215.4 (0.090, 0.199) | 222.7 x 273.8 (0.116, 0.254) |
| Outline centroid px (fraction) | 1003.2, 783.9 (0.5225, 0.7258) | 1003.1, 785.0 (0.5224, 0.7269) | 1016.9, 826.9 (0.5296, 0.7656) |
| Min-area rectangle: long x short px, long axis direction | 208.6 x 160.7, 98.2 (up, leaning 8 degrees left at the top) | 211.2 x 158.6, 98.3 | 274.0 x 217.9, 95.0 |
| Face (screen) centre px | 1017.9, 757.0 | 1017.5, 756.8 | 1045.0, 816.7 (snapshot 1045.2, 812.9) |
| Face up axis / across axis direction | 112.9 / 22.3 | 111.1 / 22.7 | 101.5 / 2.6 |
| Face up x across length px | 106.6 x 87.6 | 107.1 x 87.0 | 119.9 x 101.8 |

Uncertainty: +-5 px on the box sides (the left side against the strap and the bottom of the lower module are
eye-placed), +-3 degrees on the axis directions. The c3 device's face is turned about 11 degrees more
counter-clockwise on screen than ours (its up axis 112.9 against 101.5), following its steeper forearm.

## 5. Gap to the workspace and position along its lower edge

Perpendicular distances to the workspace's lower edge line (BL to BR). In our frame the edge above the device is the
beam cut, so the gap to the cut is the comparable number.

| | c3 | c4 | g |
| --- | --- | --- | --- |
| Device top (highest outline point) | 1024.7, 680.8 | 1021.0, 678.1 | 951.3, 708.0 |
| Device top to the lower edge | 60.8 px | 54.8 px | 12.1 px to the bottom-edge line; **63.2 px to the cut** |
| Emitter centre to the lower edge | 74.1 px | 63.3 px | 27.3 px to the line; **58.9 px to the cut** (snapshot light 61.9) |
| Emitter centre along the lower edge (0 = BL, 1 = BR) | 0.126 | 0.156 | 0.160 |
| Device's horizontal span along the lower edge | 0.055 to 0.256 | 0.091 to 0.278 | 0.030 to 0.285 |

Uncertainty: +-5 px on the gaps (device outline), +-0.01 on the positions.

## 6. Fan of light

| | c3 | c4 | g | g truth |
| --- | --- | --- | --- | --- |
| Where the light leaves (emitter bar) centre px | 985.8, 692.0 (0.5134, 0.6407) | 984.5, 686.4 (0.5128, 0.6356) | 1033.8, 729.2 | light 1026.9, 730.2 |
| Emitter bar ends px, width | 953.4, 696.7 to 1014.4, 687.8; 61.6 | 954.1, 689.5 to 1012.3, 683.5; 58.5 | 978.0, 730.3 to 1092.0, 728.1; 114.1 | 977.2, 728.8 to 1074.7, 731.5; 97.5 |
| Where it meets the workspace: left end px | 901.5, 613.1 (at the BL chamfer) | 857.7, 622.5 (at the BL chamfer) | 905.5, 627.5 | cut upper end 899.8, 625.8 |
| right end px | 1041.3, 620.8 by threshold; 1080.7, 623.0 by the fitted edge | 1128.7, 623.9 (fitted edge 1120.0) | 1150.9, 704.0 | cut lower end 1182.6, 713.8 |
| Landing along the lower edge | 0.02 to 0.19 (to 0.23 by the fitted edge) | 0.02 to 0.31 | the whole cut, 0.02 to 0.89 of its length | 0 to 1 |
| Fan edge directions, left / right (emitter end to landing end) | 121.9 / 68.2 (fitted 139.4 / 52.1) | 145.2 / 27.1 (fitted 150.1 / 30.0) | 125.2 / 22.3 | |
| Spread between the edges | 54 to 87 | 118 | 103 | |

Uncertainty: emitter centre +-5 px; landing left ends +-6 px; right ends +-25 px (c3's fan fades out to the right;
our frame's measured end is 33 px short of the truth). c3 and c4 are the same painted fan (the workspace edge moved),
so c4's wider spread is the panel's lower-left corner moving left, not a different emitter.

## 7. Forearm

| | c3 (c4 within 1.5 px and 0.2 degrees) | g |
| --- | --- | --- |
| Top edge (bare skin) | through 853.0, 758.5 at 8.7 degrees (fit over x 590-862, 0.8 px rms) | near the wrist (x 300-680) 6.4 degrees, 2.6 px rms; nearer the elbow (x 6-300) 29 degrees: the silhouette curves down to the elbow, which is on screen (rig elbow 263.7, 951.0) |
| Bottom edge | through 889.2, 915.2 at 17.3 degrees (x 665-872, 3.2 px rms) | below the frame (not visible near the wrist) |
| Centre line | 13.0 degrees (bisector), through 871.3, 837.6 at the strap | 5.1 degrees from the rig (elbow to wrist joint); the silhouette alone cannot give it |
| Width at the wrist (strap edge, perpendicular) | **160.8 px** (0.149 H) | at least 309.5 px (the lower edge is cut by the frame) |
| Width at the elbow end of the bare part | 196.3 px at x 640 (the sleeve starts at x about 585) | - |
| Width at the frame edge | not measurable: the arm leaves through the lower-left corner and the HUD covers its lower edge | not measurable, same reason |
| Where it enters the frame | sleeve's top edge reaches the left border at y 996 (0.922); the arm fills the left border below that and the bottom border from x 0 to at least 360 (the bare forearm's lower edge extended); a sleeve to x about 585 | left border from y 981 (0.908) down; bottom border from x 0 to the strap at about 690, then the device and the hand to x 1501 |
| Taper (top minus bottom edge angle) | -8.5 degrees: narrows toward the wrist | - |

Uncertainty: +-8 px on edge positions and widths, +-1.5 degrees (c3) to +-3 degrees (g's curved top) on angles.

## 8. Wrist and hand

Wrist point: the middle of the hand's cross-section along the device's hand-side edge. Hand length: the largest
distance from the wrist point to the hand's outline. Finger direction: from the wrist point to the mean of outline
pixels beyond 85 % of that length.

| | c3 (c4 identical) | g |
| --- | --- | --- |
| Wrist point px (fraction) | 1073.2, 790.8 (0.5589, 0.7322) | 1147.7, 907.4 (0.5978, 0.8402); rig wrist joint 1144.1, 872.0 |
| Wrist cross-section | 160.6 px, from 1063.6, 711.1 to 1082.7, 870.6 | 289.1 px, from 1141.1, 763.0 to 1154.4, 1051.8 |
| Hand bounding box | 1064-1435 x 651-893 (372 x 243 px) | 1142-1563 x 762-1076 (422 x 315 px, cut by the frame's bottom) |
| Hand area | 67,961 px (3.3 % of frame) | 108,665 px (5.2 %) |
| Hand length | 362.9 px to the index fingertip at 1435, 819 | 416.9 px to 1563, 944 |
| Finger direction | 1.7 degrees overall; the index's first segment points down-right at about -20 and its tip curls down to about -70 | -6.6 degrees |
| Knuckle line (read by eye on the 4x crops, +-15 px) | 1255, 655 to 1285, 765: nearly vertical on screen (-75 degrees) | 1400, 785 to 1425, 1045 (+-20 px; -84 degrees). The snapshot's "knuckles" point 1493.2, 972.4 lies on the third finger |
| Together or spread | together: no gaps along the fingers; the curled middle, ring and little fingertips show small gaps of sand between them | spread: sand visible between all four fingers, gaps about 10 to 25 px |
| Curled or flat | relaxed, loosely curled: index the least curled (bent at its middle joint), the other three curled under, the thumb lying along the bottom with its tip at about 1398, 845 | curled toward the camera, fingertips foreshortened; thumb hidden |
| Hand's top against the device's top | **30 px above** it (index knuckle at y 651, device top 681); 19 px below the workspace's lower edge at that x | 54 px below it (762 against 708) |

Uncertainty: outline +-5 px, hand length +-8 px, finger and knuckle directions +-5 degrees.

## 9. Ratios

| Ratio | c3 | c4 | g (ours) | c3 / g |
| --- | --- | --- | --- | --- |
| Device width / frame width | 0.0891 | 0.0901 | 0.1160 | 0.77 |
| Device height / frame height | 0.197 | 0.199 | 0.254 | 0.78 |
| Hand length / frame height | 0.336 | 0.336 | 0.386 | 0.87 |
| Forearm width at the wrist (strap edge) / device width | 0.94 | 0.94 | at least 1.39 (cut by the frame) | at most 0.68 |
| Wrist cross-section (hand side) / device width | 0.94 | 0.93 | 1.30 | 0.72 |
| Workspace mean width / frame width | 0.443 | 0.479 | 0.461 | 0.96 |
| Workspace bounding-box width / frame width | 0.465 | 0.480 | 0.482 | 0.96 |
| Workspace mean height / frame height | 0.490 | 0.480 | 0.604 | 0.81 |
| Workspace bounding-box height / frame height | 0.530 | 0.484 | 0.633 | 0.84 |
| Workspace mean width / device width | 4.98 | 5.32 | 3.97 | 1.25 |
| Left edge / right edge px | 484.0 / 573.9 | 515.0 / 522.4 | 617.4 / 686.6 | |
| Right / left | 1.186 | 1.014 | 1.112 | |
| Top edge / bottom edge px | 852.0 / 850.5 | 918.9 / 922.0 | 899.3 / 869.3 | |
| Top / bottom | 1.002 | 0.997 | 1.035 | |
| Top edge slope (degrees) | +2.92 | +0.16 | +0.29 | |
| Workspace share of frame | 0.216 | 0.230 | 0.278 | 0.78 |
| Device top to workspace lower edge (px) | 61 | 55 | 63 (to the cut) | 0.96 |
| Emitter along the lower edge | 0.13 | 0.16 | 0.16 | |
| Recovered yaw / pitch / roll (task convention) | -14 / 0 / -3 (least squares -16.0 / +0.7 / -3.1) | -1.0 / +0.5 / -0.2 | -8.35 / -2.83 / -2.99 | |

What the scale ratios imply, as arithmetic only: if the device keeps its real size, c3's device at 0.77 times our
on-screen width would sit about 1.3 times as far from the eye as ours. The wrist (0.56 times) and the hand (0.87
times) give different factors, because the painted arm is slimmer relative to the device and the hand than our hero
rig's. A workspace of c3's on-screen size whose lower edge stays a few centimetres from a device 1.3 times further away
would have to be about 1.3 times our 0.2434 m in width. None of this is a pose; it is offered for the shot task.

## 10. Numbers I am least sure of

1. **c3's yaw.** The quad is not a perspective rectangle (6 px rms, 2.4 degrees of skew). Two cues give -14; least
   squares gives -16; leaving out the top-left corner gives -9. Measurement A's corner readings should be compared
   with these corners first: a 10 px difference at c3's TL moves the angle by several degrees.
2. **c3's fan right edge and landing** (1041 to 1081 px): the painted light fades out; the threshold and the fitted
   edge disagree by 40 px.
3. **The device's housing outline** where it meets the strap and shaded skin (eye-placed sides, +-5 px), and with it
   the device-to-edge gaps.
4. **Forearm width at the frame edge**: not measurable in any picture (the lower edge leaves the frame or is under the
   HUD). Our frame's forearm width at the wrist is only a lower bound.
5. **Knuckle lines**: read by eye, not segmented.
6. The paint-overs' camera is assumed equal to ours; their framing matches, but a painter does not hold a lens.

Not verified: nothing here was checked in the game; c4's arm, hand, device and fan are the same painting as c3's;
the colour classifier and the device colour mask were tried and rejected (outputs kept in `tools/b/out/`).

## Files

- `tools/b/common.py`: loading, resampling, line fits, the camera.
- `tools/b/truth.py`, `truth_ccheck1.json`: our frame's rig values and the camera check.
- `tools/b/ws_fit.py`, `pose.py`: workspace outline and plane (`out/ws-*.json`, `out/pose.json`, `out/ws-*.png`).
- `tools/b/device2.py` (and the rejected `device.py`): device (`out/device2.json`, `out/device2-*.png`).
- `tools/b/fan.py`: fan (`out/fan.json`, `out/fan-*.png`).
- `tools/b/skin.py`, `gmask.py`, `arm2.py` (and the rejected `arm.py`): forearm and hand (`out/arm2.json`, `out/arm2-*.png`).
- `tools/b/summarise.py`: `out/summary.json`, `out/all-*.png`, `out/sheet-all.png`.
- Helpers: `grid.py`, `montage.py`, `maskview.py`, `sample.py`, `diff34.py`, `ws_mask.py` (the first, rejected workspace mask).

Run any of them with `uv run --offline --with numpy --with scipy --with pillow python <script>` from `tools/b/`
(cached packages; OpenCV is not available offline, so none is used). Order: `truth.py`, `ws_fit.py`, `pose.py`,
`fan.py`, `device2.py`, `skin.py`, `gmask.py`, `arm2.py`, `summarise.py`.
