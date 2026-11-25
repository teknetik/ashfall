# Anchor shot: proportions and angles measured by landmarks (shot-measure-a)

24 November 2026. These measurements come from landmarks: points and edges located by eye and by short brightness
scans. They do not come from fitting shapes. A second agent fitted shapes to the same pictures, and a third reconciles
the two sets. No code was changed and no Unity job was run.

The three pictures, all measured at 1920 x 1080:

| Key | File | Note |
| --- | --- | --- |
| **c3** | `concepts/concept-3-corrected-reference.png` | 1672 x 941, scaled to 1920 x 1080 with Lanczos (x 1.1483) |
| **c4** | `concepts/concept-4-facing-camera-reference.png` | 1672 x 941, scaled the same way |
| **ours** | `concepts/concept-3-source-game-frame.png` | the game frame Carl painted over, already 1920 x 1080 |

Coordinates are in pixels, with x measured from the left and y from the top. A fraction is x/1920 or y/1080. An angle
is measured from the horizontal, and **+ means rising to the right on screen**, unless the row says otherwise.

## Method

1. **Scaling and crops.** Both references were resampled to 1920 x 1080. Enlarged crops (x 1.6 to x 6) were cut from
   all three pictures, with a pixel grid every 5, 10 or 20 px and coordinate labels in the margins, and read with the
   Read tool. The scripts are in the scratchpad, which is not durable:
   `/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/m/`
   (`pgrid.py`, `batch.py`, `prof.py`, `pose.py`, `sens.py`, `derive.py`, `overlay.py`). The system `python3` has
   no Pillow, so they ran under `~/.local/share/uv/tools/browser-use/bin/python`. Nothing from the earlier agent's
   `tools/` or `sheets/` was used: `sheets/` is empty, and `c4_boxes.json` covers lettering, not the shot.
2. **Workspace edges.** The workspace's outer cyan rim is a hard, bright line. For each edge I chose 6 to 10 rows or
   columns, and `prof.py` found the rim crossing on each one: a local maximum of (G+B)/2 - R + 0.3 x luma, with a
   sub-pixel centroid. I then checked each crossing against the enlarged crops. The crossings on each edge fall on a
   straight line to within about 1 px. The exception is c3's left edge, which is bowed by about 3 px because it was
   painted. **Corners are virtual corners**: the intersections of the extended edge lines, which ignore the chamfers.
   In ours, the lower edge has a long cut at the lower left (section 1.3). The virtual bottom-left corner uses the true
   lower edge, the stretch parallel to the footer.
3. **Device, hand, forearm and fan.** I read these by eye from crops at x 1.3 to x 2.6 with a 10 or 20 px grid. Hard
   edges, such as the housing and the glass face, are good to about +-4 px. Skin silhouettes against the ground are
   good to about +-6 to 10 px, and the soft edges of the fan to about +-8 px. **The wrist is a defined point, not a
   visible one**: it is the middle of the hand's root, where the hand leaves the hand-side edge of the device housing,
   +-15 px. A watch-type device sits just behind the wrist joint.
4. **Workspace angles.** `pose.py` assumes a pinhole camera with a vertical field of view of 50 degrees, the game's
   (f = 1158 px), and the principal point at the frame centre. It takes the two vanishing points of the quad, then the
   plane normal, then the 3D corners up to scale. The Euler angles are in Unity's convention, relative to the lens:
   R = Ry Rx Rz with y up, so x+ tips the into-panel direction down (the top leans away), y+ turns it right (the right
   edge comes nearer), and z+ rolls the panel anticlockwise as the camera sees it.
   - **Check on ours.** The method gives a 3D aspect of 1.316 and Euler (-2.7, 8.3, -2.9). The README's starting
     surface is 0.414 x 0.314 m (aspect 1.318) at Euler(-3.9, 8.6, -3.7). I did not verify which tuning this frame was
     taken with, but the agreement supports both the corner readings and the 50-degree assumption.
   - **Sensitivity.** Moving each corner by +-3 px moves pitch and yaw by about 0.5 degrees rms and roll by 0.1.
     A lens of 45 or 55 degrees instead of 50 moves yaw by about 1.5 degrees.
5. **c3 against c4.** `diff34.py` thresholds the per-pixel difference at 24/255, maps it, and also takes the mean
   absolute difference in regions.

Overlays that draw every landmark over the three pictures are `ov_c3.png`, `ov_c4.png` and `ov_ours.png` in the same
scratchpad folder. I looked at them and the landmarks sit on the features.

## 1. Workspace

### 1.1 Corners (virtual, chamfers ignored)

| Corner | c3 | c4 | ours |
| --- | --- | --- | --- |
| Top-left | 926.5, 129.8 (0.483, 0.120) | 842.4, 107.3 (0.439, 0.099) | 924.5, 75.2 (0.482, 0.070) |
| Top-right | 1775.0, 86.6 (0.924, 0.080) | 1761.5, 104.8 (0.917, 0.097) | 1822.7, 69.6 (0.949, 0.064) |
| Bottom-right | 1732.3, 657.8 (0.902, 0.609) | 1762.9, 627.2 (0.918, 0.581) | 1764.0, 754.1 (0.919, 0.698) |
| Bottom-left | 886.5, 611.5 (0.462, 0.566) | 840.9, 622.3 (0.438, 0.576) | 897.4, 693.1 (0.467, 0.642) |
| Uncertainty | +-3 px (painted; left edge bowed about 3 px) | +-2 px | +-2 px |
| Centre (where the diagonals cross) | 1294, 371 | 1299, 365 | 1329, 402 |
| Bounding box, w x h | 888.5 x 571.2 | 922.0 x 522.4 | 925.3 x 684.5 |

### 1.2 Edge readings, rim crossing in px

- **c3**
  - Top edge, y at x = 960, 1000, ... 1750: 128.1, 126.1, 121.0, 116.0, 110.8, 105.9, 100.8, 95.5, 90.3, 87.9.
  - Bottom edge, y at x = 1000 ... 1680: 617.7, 623.9, 630.1, 635.8, 640.9, 645.9, 650.9, 654.9.
  - Left edge, x at y = 160 ... 575: 924.0, 919.8, 914.2, 909.1, 904.0, 900.0, 896.1, 893.1, 890.4, 889.4.
  - Right edge, x at y = 150 ... 620: 1770.3, 1766.3, 1758.8, 1751.1, 1743.7, 1736.7, 1735.1.
  - Chamfers, read by eye: top-left about 22 x 23 px, top-right about 11 x 21, bottom-right about 31 x 32, bottom-left
    about 26 x 33.
- **c4**
  - Top edge, y at x = 900 ... 1700: 107.1, 107.0, 106.9, 106.1, 105.2, 105.0.
  - Bottom edge, y at x = 950 ... 1700: 622.9, 623.0, 624.0, 625.0, 626.1, 626.9.
  - Left edge: x = 842.3 to 841.1. Right edge: x = 1761.6 to 1762.8.
  - Four chamfers of about 20 px each.
- **ours**
  - The rim is a double line about 1.5 px apart. I used the outer line.
  - Top edge, y: 76.0 at x = 1000, 73.5 at x = 1200, 72.5 at x = 1400, 71.5 at x = 1600.
  - Left edge, x at y = 140 ... 600: 920.5, 919.0, 913.5, 909.5, 905.5, 901.5.
  - Right edge, x at y = 200 ... 700: 1811.5, 1802.5, 1794.5, 1785.5, 1777.5, 1768.6.
  - True lower edge, y: 714 at x = 1200, 728.5 at x = 1400, 742.6 at x = 1600, 749.6 at x = 1700.

### 1.3 Our lower-left cut

In ours, the lower edge is not one line. From the left edge at (901, 624) to (1190, 713), the outline runs at a slope
of 0.30 to 0.32. From there to the bottom-right chamfer near x = 1710, it runs at a slope of 0.070, parallel to the
footer row. Because the plane is flat, the steep stretch is a cut corner, about 290 px long and 89 px deep, and the
fan fills it. It removes about 10,100 px^2 from the quad. Neither paint-over has this cut: each has only a small
chamfer at the lower left.

## 2. Device (the Anchor housing, without the strap)

| | c3 = c4 | ours |
| --- | --- | --- |
| Housing bounding box | x 923 to 1090, y 683 to 891 (0.481 to 0.568, 0.632 to 0.825) | x 920 to 1148, y 707 to 976 (0.479 to 0.598, 0.655 to 0.904) |
| Housing width x height | 167 x 208 (+-4). The height includes the near side face below the top plate (top plate alone about 683 to 810). | 228 x 269 (+-5). The bottom may run on under the hotbar from y 990. |
| Housing centre | 1006, 787 (0.524, 0.729) | 1034, 842 (0.539, 0.779) |
| Outline polygon | (923,716) (935,693) (1019,683) (1046,695) (1073,760) (1090,783) (1079,810) (1065,875) (988,891) (977,806) (954,775) | (910,735) (952,707) (1095,728) (1129,828) (1145,895) (1143,919) (1148,976) (957,976) (948,881) (929,814) |
| Glass face (octagon) bounding box | x 948 to 1073, y 708 to 791: 125 x 83, centre (1010, 750) | x 964 to 1121, y 747 to 881: 157 x 134, centre (1042, 814) |
| Long axis (along the two cyan light bars, which run along the forearm) | rises +7.8 degrees (top bar (952,701.5) to (1019,692.3); bottom bar about +9 degrees) | level, -1.3 degrees (top bar (979,733) to (1081,735); bottom bar about +1 degree) |
| Strap, elbow side of the housing | x about 850 to 925 | x about 805 to 922 |

## 3. Wrist and hand

| | c3 = c4 | ours |
| --- | --- | --- |
| Wrist (defined point, +-15) | 1085, 790 (0.565, 0.731) | 1150, 890 (0.599, 0.824) |
| Hand bounding box | x 1088 to 1440, y 652 to 891 (0.567 to 0.750, 0.604 to 0.825) | x 1138 to 1540, y 750 to 1080, **cut off by the bottom of the frame** |
| Outline polygon | (1090,704) (1149,676) (1210,655) (1249,653) (1363,687) (1398,700) (1437,760) (1440,815) (1427,833) (1410,845) (1391,866) (1252,890) (1113,866) (1090,860) | (1138,753) (1413,770) (1472,791) (1538,862) (1530,932) (1505,1037) (1480,1080) (1147,1080) |
| Knuckle line (finger joints at the back of the hand) | (1250,660) to (1300,770): runs down-right about 65 degrees below the horizontal (+-10) | (1415,785) to (1450,1030): nearly vertical, about 82 degrees below the horizontal (+-8) |
| Fingers | Together (touching) and relaxed-curled. The first finger bones point right about 15 degrees down; the second joints bend about 70 to 90 degrees, so the tips point down. Index tip (1427,831); middle tip about (1380,815); ring tip about (1330,815). The thumb lies under them, tip (1408,848). | Spread (ground visible between them), flat, rounded tips, pointing right (0 to 5 degrees down). Tips (1472,791), (1538,862), (1530,932), (1505,1037). |
| Hand length (wrist to farthest fingertip) | 344 (+-15) | 389 (+-20); the lower hand runs past the frame |
| Height relative to the device | Back of the hand rises above the housing top (652 vs 683); fingertips 40 to 60 px below the housing centre | Hand fills from the housing's mid height to below the frame |

## 4. Forearm

| | c3 = c4 | ours |
| --- | --- | --- |
| Upper edge | Bare skin: (584,796) (719,765) (857,750), meeting the strap. The paint-over's sleeve top continues it: (0,962) (233,862) (422,801) (584,796). | (0,958) (39,927) (178,843) (400,788) (622,749) (805,727), meeting the strap. Bare all the way. |
| Lower edge | (645,975) (772,946) (895,918) | Mostly below the frame or behind the HUD. Visible at about y 1048 over x 420 to 580, and y 1030 over x 841 to 934 (under the strap). |
| Centre line | (614,886) at the sleeve cuff to (876,834) at the strap: **+11.1 degrees** (rising to the right). Extended, it meets the left edge at y 1007. | About **+10 degrees** (+-3), estimated from the upper edge and the wrist cross-section, because the lower edge is off-frame |
| Width at the wrist, across the axis | **172** (+-8): (857,750) to (895,918) | **305** (+-20): (805,727) to (841,1030) |
| Width at the far end | 187 at the sleeve cuff (bare forearm ends there) | 120 px or more visible on the left edge (y 958 to 1080); real width unknown |
| Where it enters the frame | The arm (sleeve in the paint) fills the lower-left corner: left edge below y about 962, and the bottom edge from x 0 to about 640 | The bare arm fills the lower-left corner: left edge below y about 958, and the bottom edge from x 0 to about 840, with ground showing just above the bottom only at x 418 to 580 |

The paint-over keeps our arm's entry point on the left edge (962 against 958): it re-drew the arm from there inwards.

## 5. Light (fan) and gap

| | c3 | c4 | ours |
| --- | --- | --- | --- |
| Where the light leaves the device | Top edge of the upper light bar, (962,688) to (1020,684): 58 px wide, centre (991,686) | same as c3 | (966,709) to (1085,707): 119 px wide, centre (1025,708) |
| Fan base width / device width | 0.35 | 0.35 | 0.52 |
| Fan left edge | (962,688) to (913,611), leaning 32 degrees left of vertical; lands on the workspace's bottom-left chamfer | (962,688) to (875,624), leaning 54 degrees left of vertical; lands just right of the bottom-left chamfer | (966,709) to (903,627), leaning 37 degrees left of vertical; lands at the top of the cut |
| Fan right edge | (1020,684) to (1125,624): rising 30 degrees | (1020,684) to (1110,624): rising 34 degrees | (1085,707) to (1190,713): about level (-3 degrees), along the cut |
| Where it meets the workspace | Lower edge from x 913 to 1125: **0.03 to 0.28** of the lower edge, measured from the bottom-left corner | x 875 to 1110: **0.04 to 0.29** | The whole cut, x 903 to 1190: **0.01 to 0.34** |
| Emitter position along the lower edge | 0.124 (device centre 0.141) | 0.163 (device centre 0.179) | 0.147 (device centre 0.158) |
| Gap, device top to workspace lower edge, vertically above the emitter | **69** (686 to 617), +-5: 0.064 of the frame height | **63** (686 to 623), +-5: 0.058 | **59** to the cut outline (722 to 663), +-4: 0.055. 20 to the virtual lower edge. |
| Workspace's left edge against the device's left edge | 37 px further left | 82 px further left | 23 px further left |

Fan edges are soft, so these values are +-8 px, and +-10 px where a fan edge lands.

## 6. Proportions

| Quantity | c3 (corrected) | c4 (facing) | ours |
| --- | --- | --- | --- |
| Device width / frame width | **0.087** | 0.087 | **0.119** |
| Device glass-face width / frame width | 0.065 | 0.065 | 0.082 |
| Device height / frame height (with side face) | 0.193 | 0.193 | 0.249 |
| Hand length / frame height | **0.319** | 0.319 | **0.360** (and runs off the frame) |
| Forearm width at the wrist / device width | **1.03** | 1.03 | **1.34** |
| Workspace width / frame width (mean of top and bottom edge lengths) | **0.442** | **0.479** | **0.460** |
| Same, bounding box | 0.463 | 0.480 | 0.482 |
| Workspace height / frame height (mean of side lengths) | **0.489** | **0.480** | **0.604** |
| Same, bounding box | 0.529 | 0.484 | 0.634 |
| Workspace share of frame area (virtual quad) | 0.215 | 0.230 | 0.278 (0.273 without the cut) |
| Workspace width / device width | **5.08** | **5.51** | **3.87** |
| Workspace width / glass-face width | 6.79 | 7.36 | 5.63 |
| Left edge length (px) | 483 | 515 | 619 |
| Right edge length (px) | 573 | 522 | 687 |
| **Right / left** | **1.185** | **1.014** | **1.111** |
| Top edge length (px) | 850 | 919 | 898 |
| Bottom edge length (px) | 847 | 922 | 869 |
| **Bottom / top** | **0.997** | **1.003** | **0.967** |
| **Top edge slope** (dy/dx, y down) | **-0.0509** (+2.9 degrees) | -0.0027 (+0.2 degrees) | -0.0062 (+0.4 degrees) |
| Bottom edge slope | +0.0547 (-3.1 degrees) | +0.0053 (-0.3 degrees) | +0.0704 (-4.0 degrees) |
| Left edge lean dx/dy (- = bottom further left) | -0.083 | -0.003 | -0.044 |
| Right edge lean dx/dy | -0.075 | +0.003 | -0.086 |
| Plane, Unity Euler against the lens (x, y, z), 50 degrees | **(1.8, 14.0, -2.1)** | (0.4, 1.0, -0.2) | (-2.7, 8.3, -2.9) |
| Same, 45 / 55 degree lens: yaw | 15.7 / 12.6 | 1.2 / 0.9 | 9.3 / 7.4 |
| Facing direction against the eye ray to the workspace centre: yaw, pitch | -2.1, -9.8 (10.0 in all) | -15.3, -8.7 (17.5) | -9.4, -3.7 (10.1) |
| Right-edge depth / left-edge depth | 0.843 | 0.986 | 0.902 |
| 3D aspect (width / height) at 50 degrees | **1.54** | **1.76** | 1.32 (built: 1.318) |
| Corner angle under the lens (90 = consistent rectangle) | 87.7 | 89.9 | 89.8 |

How to read the angles:

- **c3** ("small angle, more real"). It is turned about **14 degrees of yaw against the screen plane**, toward the
  viewer: the right edge is 16 % nearer. Its eye ray is 16 degrees off-axis, so in yaw it nearly faces the eye (2
  degrees off). Its pitch is about 0 against the screen (+1.8, so the top is very slightly back), which leaves it
  about 10 degrees off facing the eye, which looks up at it by 8 degrees. Its roll is -2 degrees.
- **c4** ("facing the camera"). It is **flat to the screen** (within 1 degree), not turned toward the eye.
- **Ours.** It is 8.3 degrees of yaw toward the viewer, with the top leaning toward the viewer by 2.7 degrees.

## 7. What differs between c3 and c4 apart from the workspace's angle

The diff map shows differences only inside the workspace and the fan. The arm, sleeve, hand and device, the HUD
(compass, mission block, vitals, hotbar, the panel at the bottom right), the background figure, the ring and the
ground are identical within fine noise. The mean absolute difference is 3 to 6 out of 255 per region, no outline is
displaced, and the only speckle is on the sleeve's texture. The compass region reads 10/255 only because the
workspace overlaps it. Within the workspace and the fan, these differ:

1. **The workspace's size and proportions, not just its angle.** On screen, c4 is 920 x 519 (mean edge lengths) and
   c3 is 848 x 528. With a 50-degree lens, c4's rectangle has an aspect of 1.76 and c3's 1.54, which is 14 % apart.
   c3 is therefore not c4 turned: c4's panel is wider relative to its height. Neither matches ours (1.32). The two
   centres coincide to within 6 px ((1299,365) against (1294,371)), so the turn is about the centre.
2. **Position of the edges.** c4's left edge is at x 841 against c3's 886 to 926, and its right edge at 1762 against
   c3's 1732 to 1775. c4's top is at y 105 to 107 against c3's 87 to 130, and its bottom at 622 to 627 against 611 to
   658.
3. **Corner cuts.** c4 has four equal cuts of about 20 px. c3's are uneven: about 22, 11 x 21, 31 x 32 and 26 x 33 px
   (top-left, top-right, bottom-right, bottom-left).
4. **The fan's upper end and the gap.** The fan's base on the device is identical in both. Its left edge lands at x
   about 875 in c4 against 913 in c3, so c4's fan is wider and leans further left. Its right edge lands at about 1110
   against 1125. The gap is 63 px in c4 against 69 in c3.
5. **Contents inside the workspace.** These are the same entries in the same order in both: header, eight
   application tabs, backpack line, filters, six cells, the hotbar row, the item card and the footer. They are laid out
   again for the flat plane. I did not compare the lettering glyph by glyph.

Nothing outside the workspace and the fan was changed between the two pictures.

## 8. Uncertainty, and what I did not verify

- **Least sure:**
  - The **wrist** point, +-15 px. It is hidden under the device; I defined it as the root of the hand at the
    housing's hand-side edge.
  - The **hand length**, +-15 to 20 px. It is ill-defined with curled fingers; I used the wrist to the farthest
    fingertip.
  - **Our forearm width**, +-20 px. Its lower edge is off-frame or behind the hotbar.
  - The **knuckle line**, +-10 degrees.
  - The **fan edges**, +-8 to 10 px.
  - The **device height**: c3's includes the near side face, and ours may continue under the hotbar.
  - **c3's angles**, about +-2 degrees beyond the +-0.5 from corner error. The painted quad is 2.3 degrees away from
    a true rectangle under a 50-degree lens, and its left edge is bowed.
  - **All yaw values**, about +-1.5 degrees for +-5 degrees of lens.
- **Most sure:**
  - The workspace corners in c4 and ours, +-2 px, and in c3, +-3 px. These give the edge-length ratios to +-0.01 and
    the top slope to +-0.003.
  - The device's glass face, +-3 px, and its housing width, +-4 px.
- **Not verified:**
  - That the paint-overs were drawn for a 50-degree lens.
  - Which tuning our frame was captured with.
  - Anything below the hotbar or behind HUD panels.
  - Lettering inside the workspaces.
