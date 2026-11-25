# Anchor shot v2: the specification builders follow (SHOT-v2)

24 November 2026, task `shot-spec`. This reconciles the two independent measurements of the shot,
[SHOT-measure-a.md](SHOT-measure-a.md) (landmarks) and [SHOT-measure-b.md](SHOT-measure-b.md) (fitted shapes), and
turns them into one construction for our camera. **Nothing here was built or run in Unity.** Every number below comes
from the two measurements, from crops I looked at myself, and from a lens-space model in Python. I checked that model
against our own frame's rig values first: it reproduces the surface's four corners to 2 micrometres and its
`lightInSurface` exactly (`tools/b/truth_ccheck1.json`).

Pictures: **c3** = `concepts/concept-3-corrected-reference.png`, **c4** = `concept-4-facing-camera-reference.png`
(both resampled from 1672 x 941 to 1920 x 1080), **ours** = `concept-3-source-game-frame.png` (= `ccheck1`, build
`comp1`). Pixels are at 1920 x 1080 with x from the left and y from the top unless a line says otherwise. Lens space is
the view camera's local space in metres: x right, y up, z forward. The camera has a vertical field of view of 50
degrees and is 16:9, so f = 1158.0 px at 1080p. Rotations are Unity `localEulerAngles` (R = Ry Rx Rz) of a quad whose
front faces its local -z. At 1280 x 720 every pixel value is exactly 2/3 of its 1080p value.

## 0. Bottom line

| | Now (ours, `ccheck1`) | SHOT-v2 | c3 shows |
| --- | --- | --- | --- |
| Device width / frame width | 0.117 (225 px) | **0.088 (169 px)**; device origin 0.487 m deep (was 0.365) | 0.088 |
| Wrist joint (lens) | (0.0655, -0.1181, 0.412) | **(0.0685, -0.1227, 0.5342)**, 0.552 m from the eye | |
| Forearm on screen | rises 5 degrees | **rises 11 degrees**, 17.8 degrees into depth (unchanged) | 11-13 degrees |
| Hand | 0.36-0.39 H long, spread, runs off the frame | **0.33 H, fingers together, relaxed curl, inside the frame, no higher than the device's top rim** | 0.33 H |
| Workspace on screen, mean width x height | 0.461 W x 0.604 H | **0.4425 W x 0.4894 H (849.6 x 528.5 px)** | 0.4425 x 0.4894 |
| Workspace pose `surfaceEuler` | (-2.84, 8.35, -2.99) | **(2.5, 9.0, -1.1)** (owner's "small angle") | (about 1, 14, -2.5) |
| Workspace size (m) | 0.2434 x 0.1847 (aspect 1.318) | **0.3229 x 0.2091 (aspect 1.544)**, centre 0.480 m from the eye | aspect 1.54-1.55 |
| Light edge to the drawn edge above it | 59 px | **75 px** (59 px to the virtual lower edge); light 3.4 cm from the edge in 3D | 69-74 px |
| Anchor panel (logical) | 870 x 660 units (automatic) | **870 x 563 units, fixed**; texture 1292 x 837 at 1080p, 861 x 558 at 720p | |
| Smallest lettering | | **14 units** = 12.2 px at the far top-left corner at 1080p (8.2 px at 720p) | |

## 1. Measurement A against measurement B

Rule: values that agree within 1.5 % of the frame (16 px vertically, 29 px horizontally) or 2 degrees are averaged.
Where they do not, I looked at the pictures (gridded crops at 2x and 4x) and decided. Unless a row says otherwise, the
values are c3's.

| Quantity | A | B | Agree | Taken, and why |
| --- | --- | --- | --- | --- |
| Device housing width | 167 px (0.087) | 171 px (0.089) | yes | **169 px, 0.088 W** |
| Device housing height | 208 | 213 | yes | 210 |
| Device centre | bbox (1006.5, 787) | bbox (1011.5, 787.5); min-area rectangle (1014.0, 787.7) | yes | Placement uses the min-area rectangle centre **(1014, 788)**: it does not change when the device turns |
| Our device width | 228 (0.119) | 222.7 (0.116) | yes | 225.5 |
| Scale factor, ours over c3 | 1.365 by bbox; 1.52 by outline area | 1.30 by bbox; **1.335 by min-area rectangle**; 1.35 by area | the bboxes differ by 5 % of the device (under 0.3 % of the frame). A's c3 outline is tighter than its bbox (21,566 against B's 27,727 px²), so its area ratio is an outlier | **1.335**: rotation-free, and it matches the bbox mean (225.5 / 169 = 1.334) |
| Hand length / frame height | 0.319 (344 px) | 0.336 (363 px) | **no** (19 px, 1.8 %) | Looked (4x crop): the index tip is at (1437, 829) +- 5. The two wrist points differ by 12 px (A at the housing's edge, B at the middle of the hand's root). From (1079, 790): **360 px, 0.33 H +- 0.02** |
| Forearm width at the wrist | 172 px (1.03 x device) | 161 px (0.94) | yes (11 px) | 166 px, **0.98 of the device**. Not reachable: see section 2.4 |
| Forearm centre line on screen | +11.1 deg | +13.0 deg | yes | +12 deg |
| Arm entering at the left border | y 962 | y 996 | no (34 px) | Not used. That is the painted sleeve, which is not built; the bare arm's entry follows from the pose (3.2) |
| Knuckle line | 65 deg below horizontal | 75 deg | no (10 deg) | Not used as a target; the hand is specified anatomically (3.3) |
| Hand top against the device top | 31 px above | 30 px above | yes | c3 reference: 30 px above. Our target differs (2.3) |
| Workspace corners | TL (926.5, 129.8), TR (1775.0, 86.6), BR (1732.3, 657.8), BL (886.5, 611.5) | (924.2, 129.9), (1775.0, 86.5), (1731.8, 658.8), (882.5, 612.1) | yes (at most 4 px) | **TL (925.4, 129.9), TR (1775.0, 86.6), BR (1732.1, 658.3), BL (884.5, 611.8)** |
| Workspace width / W (mean of top and bottom) | 0.442 | 0.443 | yes | **0.4425 (849.6 px)** |
| Workspace height / H (mean of the sides) | 0.489 | 0.490 | yes | **0.4894 (528.5 px)** |
| Right / left edge | 1.185 | 1.186 | yes | 1.186 in c3 (the angle is not taken from c3; see 2.2) |
| Top edge slope | +2.9 deg | +2.92 deg | yes | +2.9 deg in c3 |
| c3 plane, Unity (x, y, z) | (1.8, 14.0, -2.1) | (0 +- 1.5, 14 +- 2, -3 +- 1.5); least squares (0.7, 16.0, -3.05) | yes within 2 deg (B's least-squares yaw 16 is pulled by the painted shear) | Only the signs are used: x >= 0 (the top is not tipped toward the eye) and y > 0 (the right edge is nearer) |
| Gap, light to the lower edge | 69 px, vertical, from the top of the light bar | 74.1 px, perpendicular, from the bar's centre (6 px lower); device top 60.8 px | yes once both measure from the same point (69 + 6 = 75) | c3: **71 px** from the bar's centre, about 63 px from the device's top. Our target is 75 px (2.3) |
| Emitter along the lower edge | 0.124 | 0.126 | yes | **0.125** |
| Fan: right end of the landing | x 1125, u 0.28 | x 1041 by threshold, x 1081 by fitted edge (u 0.19-0.23) | **no** (44-84 px) | Looked (4x crop): a bright boundary line runs from the bar's right end (1020, 684) to the edge at x 1120-1128, but the fill fades past about u 0.2. **Landing u 0.03 to 0.28**, brightest in the left two thirds |
| Fan sides | left leans 32 deg left of vertical; right rises 30 deg | 122 / 68 deg (fitted 139 / 52) | roughly | Reference only |
| How far the arm is turned on screen against ours | light bars: +9.1 deg | face axis +11.4; min-area rectangle +3.2; forearm top edge +2.3 | **no** | The device painted in c3 is not our device (its bars run along the top and bottom of the face, and its face is larger against its housing: face ratio 0.87, housing ratio 0.75), so the five cues disagree. Taken: the mean, **+7 +- 4 deg**. That puts our forearm at 11.2 deg on screen, inside c3's centre line (11-13) |
| c4 against c3 | identical outside the workspace and the fan | same (4.7 grey levels mean) | yes | c4's arm, hand, device and fan repeat c3's painting |

**c3 against c4.** Where the two paint-overs differ in anything other than the workspace's angle, I took
**c3**:

- size: c4 is 0.479 W x 0.480 H, aspect 1.76 at 50 degrees; c3 is 0.4425 x 0.4894;
- position: c4's left edge is 45-80 px further left;
- corner cuts: c4 has even 20 px cuts on all four corners;
- fan: c4's fan lands further left (u 0.04-0.29) and its gap is 63 px.

The owner rejected c4's flat panel ("Or not, no I like a small angle").

## 2. Targets and decisions

### 2.1 Proportions come from c3

These come from c3: the device's size and place in the frame; the forearm's direction; the hand's size and place; the
workspace's mean width and height on screen; where the light meets the lower edge (u 0.125) and the fan's landing
(u 0.03-0.28); and the gap between the light and the edge.

### 2.2 Angle comes from the owner's words

"Or not, no I like a small angle. More real." The pose is **`surfaceEuler` = (2.5, 9.0, -1.1)**:

- **y = +9** (the range given was 8 to 10). It turns the panel the same way as c3: the right edge is nearer the eye,
  and on screen the right edge is 11.7 % taller than the left. c3 is turned 14 degrees; our frame now is 8.35.
- **x = +2.5** (the range given was 2 to 3, the same sign as c3). The top edge is 2.5 degrees further from the eye
  than the bottom: the panel tips back slightly, like a lectern, and its vertical edges converge a little upward. That
  converging is the cue that makes it read as an object standing in the world. Our frame now has -2.84, which tips the
  top toward the eye, and c3 corrected that to about 0 (A +1.8; B 0 +- 1.5).
  - Cost: the workspace is above the eye line, so tipping back turns its face 12 degrees off the line to the eye,
    against 8 degrees at x = -2.5. That adds under 2 % of foreshortening, and the PANEL margins include it.
  - If lettering at the top looks soft in the game, go toward 0 before going negative.
- **z = -1.1**. This roll makes the top edge rise 2.0 degrees and the bottom edge fall 2.0 degrees on screen, so the
  panel's middle line is level: the symmetric look c3 has (+2.9 / -3.1). With z = 0 the edges would read +3.1 / -0.8,
  as if tilted.

### 2.3 Where the workspace sits against the device

- **The workspace is tied to the light, as today.** Its virtual lower edge passes **59 px above the light edge**, and
  the drawn edge directly above the light (the cut) is **75 px** above it.
  - c3 shows 71 px from the light bar's centre and about 63 px from the device's top.
  - On our device the light edge sits on the cyan bar, about 10 px below the module's top rim at the new scale. c3's
    painted light sits at the very top of its device. So 75 px gives about 65 px from our device's top: c3's
    proportion.
- **The lower-left cut stays, smaller.** The cut is concept 1's line work, so it stays. But c3's proportions put the
  whole device below the workspace, and the job concept 1's cut was doing (making room for a device that poked into
  the rectangle) is gone.
  - Decision: **`beamCut` (0.352, 0.112) becomes (0.28, 0.06)**. The cut runs from the left edge to where c3's fan
    lands (u 0.28) and rises 0.06 of the height on the left edge.
  - The fan lands on the cut from end to end, as concept 1 draws it (concept-1-spec section 5), and the visible fan
    stays near c3's length: the cut adds 16 px above the light.
  - At concept 1's proportions the fan would be 112 px long, half again c3's.
- **Corners against c3.** The virtual corners differ from c3's by -23 to +33 px (TL -15, +16; TR -23, +30; BR +21,
  +16; BL +12, +33). Two things cause this: the smaller yaw (9 degrees, not 14) and the 16 px the cut adds. Both are
  decisions above, not errors.
- **"The hand sits lower than the device"** (ARCHITECTURE 3.2) is made concrete: the hand's highest pixel is no higher
  than the device's top rim (10 px above the light edge).
  - c3's knuckles rise 30 px above its device's top. But our hero's forearm is about 1.35 times as thick against the
    device as the painted one (2.4), so the hand's root sits about 30 px lower relative to the device than in c3.
  - c3's hand, carried over onto our arm, lands at about the device's top rim. A wrist flexion of about 10 degrees
    keeps it under that line.
  - The hand also stays at least 25 px below the workspace's lower edge, where c3 leaves only 20.
- **"Brought forward"** (ARCHITECTURE 3.2) is read as "in front of, and clear of, the arm", which this pose gives on
  screen. In metres the surface is now 0.48 m from the eye, against 0.35 m in the composition pass and 0.62 m in the
  first pass.
  - It is further than in the composition pass only because the device is further (smaller in the frame, as c3 shows)
    and the surface is tied to it.
  - On screen it is c3's size.

### 2.4 A known difference that pose cannot remove

c3's forearm is about as wide as the device (0.98). Ours is 1.34 to 1.39 times as wide: it is the hero body Carl
accepted ("heavily built") wearing the fitted device. If the forearm were matched instead, the device would shrink to
0.065 W, far below c3's. So the device and the workspace keep c3's proportions, and the forearm stays about 1.35 times
the device's width (about 225 px at the strap, against c3's 166). Its top edge lines up with c3's, and its extra width
lies below, over the hotbar's top. **Do not scale the device or slim the arm to close this gap.** That would be a
change to the body or the device for Carl to decide.

## 3. Construction in lens space (vertical field of view 50 degrees, 16:9)

### 3.1 Distance from the device's size

- In our frame the device origin is at a depth of 0.3648 m and the housing is 225.5 px wide.
- For c3's 169 px with the same orientation to the eye, it must be 1.335 times as deep: **0.487 m (0.498 m from the
  eye)**.
- Cross-check against the device's real size (module 71 mm across, 78 mm along the forearm, 20.8 mm tall;
  `device/README.md`, `work/build_info.json`): 78 mm along a forearm 17.8 degrees into depth, at 0.49 m, projects to
  about 175 px. The measured housing outline cuts the bezel's corners and reads 169 px.

### 3.2 Forearm, device, elbow and shoulder

I built the arm as a rigid copy of our frame's arm (`ccheck1`): turned +7 degrees on screen, about the lens axis, and
moved back so the device has c3's size and place. Positions are bones, as the snapshot reports them.

| Point | Lens (m) | 1080p px | 720p px |
| --- | --- | --- | --- |
| Device origin (`arm.device`) | (0.0207, -0.1031, 0.4870) | (1009.3, 785.3) | (672.9, 523.5) |
| Light edge centre (`BeamEdge`, `composition.light`) | (0.0177, -0.0712, 0.4921) | (1001.7, 707.5) | (667.8, 471.7) |
| Light edge ends | | (962.9, 710.9) and (1039.3, 704.2): 76.7 px long, rising 5.0 deg | x 2/3 |
| Device face centre (`arm.face`, `faceViewport`) | (0.0251, -0.0932, 0.4764) | (1021.1, 766.5) | (680.7, 511.0) |
| Projector lens (`Emitter` node) | (0.0514, -0.0954, 0.4916) | (1081.1, 764.7) | (720.7, 509.8) |
| Wrist joint (`LeftHand`, **`wristTarget`**) | **(0.0685, -0.1227, 0.5342)** | (1108.5, 806.1) | (739.0, 537.4) |
| Elbow | (-0.1922, -0.1529, 0.4497) | (465.1, 933.6) | (310.1, 622.4) |

- **Forearm direction** (elbow to wrist): (0.946, 0.109, 0.306). It goes 17.8 degrees into depth, as now, and rises
  11.2 degrees on screen (now 5.1). The bone is 0.2757 m long.
- **Device orientation**:
  - face normal (0.291, 0.658, -0.695), 36.6 degrees off the line to the eye, with the far (little-finger) side up.
    That is the current look carried over; keep `dorsalUp` at whatever gives this, starting from 20;
  - long axis on screen +6.8 degrees; light edge +5.0 degrees;
  - the mark stays inverted (ARCHITECTURE 3.3).
- **Shoulder (recommended): (-0.3635, -0.2099, 0.3104)**, off screen at (-396, 1323) px, 0.2281 m from the elbow (the
  rig's upper arm). **`elbowPole` (-0.485, 0.366, 0.794)**.
  - The arm is then nearly straight (157.6 degrees inside the elbow) and reaches in from the lower left. The upper arm
    fills the frame's lower-left corner the way c3's arm mass does.
  - That is also physically honest: a wrist held about 0.55 m from the eye means an extended arm.
  - The shoulder sits in front of the eye: a framing choice the overlay rig allows. Only the forearm, the elbow and the
    first part of the upper arm are seen.
- **Shoulder (rigid copy, the alternative): (-0.1818, -0.2793, 0.2602)**, pole (-0.779, 0.398, 0.485), elbow 105.8
  degrees. It keeps today's bend but drops the upper arm almost straight down from the elbow, which leaves the frame's
  bottom-left corner empty. c3 does not.

### 3.3 Hand (natural anatomy: open, relaxed, fingers together, no higher than the device)

**In words.** The back of the hand continues the forearm's line with a slight droop at the wrist. The hand is open,
not a fist. The four fingers lie side by side and touch, curling in a gentle cascade:

- the index curls least, its tip pointing down and a little back;
- the middle, ring and little fingers curl progressively more, under the index;
- no fingertip touches the palm.

The thumb lies relaxed along the index's side, below it in view, with its tip under the index's middle segment. The
hand points right and a little up with the forearm, and the curled fingers bring the fingertips below the device's
centre line. Nothing is splayed and nothing is near the lens: the hand is about 0.55 m away.

**In numbers, against the forearm.**

- Wrist flexion +8 to +15 degrees (start at +10). Flexion moves the hand toward the palm, which faces away and down, so
  on screen it lowers the hand.
- Deviation 0 to 5 degrees ulnar (start at 3); never more than 5 degrees radial.
- No extra roll.
- Finger joint angles, MCP / PIP / DIP, in degrees:

  | Finger | MCP | PIP | DIP | Total |
  | --- | --- | --- | --- | --- |
  | index | 26 | 32 | 21 | 79 |
  | middle | 32 | 40 | 26 | 98 |
  | ring | 37 | 46 | 30 | 113 |
  | little | 42 | 52 | 34 | 128 |

- Thumb: first joint 15 degrees, held against the index.

**In rig terms (AnchorTuning).**

- Finger values: `fingerCurls` (12, 15, 18, 22) becomes **(26, 32, 37, 42)**. The rig applies 1.25 of the value at the
  middle joint and 0.8 at the last, which gives the table above. `thumbCurl` 10 becomes **15**, and
  `fingersTogether` 0.6 becomes **1.0**.
- Hand angles: `handBend` 20 becomes **0**. 20 is 20 degrees of radial deviation, the anatomical limit, and it is what
  forced the knuckles down. `handYaw` 0 becomes **-3**, `handPitch` 0 becomes **+10**, and `handRoll` stays 0.
  `handStraighten` stays 1.
- `handBend` and `handYaw` turn about nearly the same axis, so their sum is the deviation. Keep that sum between -10
  and +5.
- The thumb has no adduction parameter. If it spreads, that is a rig gap to report, not something to tune around.

**Where it lands (prediction, +-40 px).**

- Hand root at about (1110, 823), behind the device's hand-side edge.
- Farthest fingertip about (1450, 845). c3 has (1435, 825).
- Hand top no higher than about y 697, the device's top rim, and at least 25 px below the workspace's lower edge, which
  is at y 651-665 over x 1100-1450.
- c3 reference:
  - hand bbox x 1064-1440, y 651-893 (372 x 243 px);
  - area 3.3 % of the frame;
  - centroid (1246, 777), 20 px below c3's face centre;
  - thumb tip (1403, 846).

### 3.4 Workspace rectangle

| | Value |
| --- | --- |
| `surfaceEuler` | **(2.5, 9.0, -1.1)** |
| `surfaceSize` | **0.3229 x 0.2091 m** (aspect 1.544) |
| `lightInSurface` (from the virtual bottom-left corner: along the bottom, up the left edge, behind the plane) | **(0.0416, -0.0261, 0.022)**: the light edge sits under u = 0.129 of the width (0.125 on screen), 2.61 cm below the virtual lower edge in the plane and 2.2 cm behind it (lit from behind, as now) |
| 3D gap | light to the virtual lower edge 0.034 m; to the cut 0.039 m (closest point); to the virtual corner 0.054 m |
| Centre | (0.136, 0.058, 0.457), 0.480 m from the eye; front normal 12.1 deg off the line to the eye |
| Corners, lens (m) | TL (-0.0207, 0.1655, 0.4864); TR (0.2981, 0.1592, 0.4356); BR (0.2926, -0.0496, 0.4273); BL (-0.0262, -0.0433, 0.4780) |
| Corner minus light (m), for the check's `DESIGN_REL` | TL (-0.0384, 0.2367, -0.0057); TR (0.2804, 0.2304, -0.0565); BR (0.2749, 0.0216, -0.0649); BL (-0.0439, 0.0279, -0.0141) |
| Corner distance from the eye | TL 0.514, TR 0.551, BR 0.520, BL 0.481 m (BL nearest, TR farthest) |

Virtual corners on screen:

| Corner | 1920 x 1080 | fraction (x, y from the top) | 1280 x 720 |
| --- | --- | --- | --- |
| Top-left | (910.7, 145.9) | (0.4743, 0.1351) | (607.2, 97.3) |
| Top-right | (1752.4, 116.7) | (0.9127, 0.1081) | (1168.3, 77.8) |
| Bottom-right | (1753.1, 674.5) | (0.9131, 0.6245) | (1168.8, 449.7) |
| Bottom-left (virtual) | (896.6, 644.9) | (0.4670, 0.5972) | (597.8, 430.0) |
| Cut, lower end (u 0.28 on the bottom) | (1117.6, 652.6) | (0.5821, 0.6043) | (745.0, 435.0) |
| Cut, upper end (0.06 H up the left edge) | (897.5, 614.5) | (0.4674, 0.5690) | (598.3, 409.7) |

- **Edges on screen** (px): top 842.2, bottom 857.0, left 499.2, right 557.8.
- **Shape ratios**: right / left 1.117; bottom / top 1.018; top edge +2.0 deg, bottom edge -2.0 deg.
- **Share of the frame**: 0.216 (the outline less the cut: 0.215); c3 0.216.
- **Bounding box**: x 897-1753, y 117-675. It is clear of the compass, and HUD groups inside this box are hidden or
  laid out round it while the Anchor is open.
- **Gaps from the light edge** (1080p):
  - to the drawn outline directly above it: 75.0 px vertically, 73.9 px perpendicular to the cut;
  - to the virtual lower edge: 59.0 px;
  - to the cut's upper and lower ends: 139.7 and 128.2 px.

The device's top rim (about y 697) lies about 65 px below the edge above it. The hand's allowed top (y 697 or lower)
lies at least 30 px below the lower edge.

### 3.5 Fan of light

- **From the light edge to the cut.** The fan runs from the light edge ((962.9, 710.9) to (1039.3, 704.2)) to the cut:
  - left end at u 0.03: (920.4, 618.5), lens (-0.0163, -0.0323, 0.4769);
  - right end at u 0.28, the cut's lower end: (1117.6, 652.6), lens (0.0631, -0.0451, 0.4638).
- **Shape.** The left side leans 25 degrees left of vertical; the right side rises 33 degrees. c3 has 32 and 30.
- **Brightness.** The fan is brightest from the light up the left two thirds of its width and fades toward its right
  end, as c3 does.
- **Behind the content.** The light is 2.2 cm behind the plane, the cone meets the back of the surface, and the fan is
  drawn before the surface. It is seen clearly only between the light and the cut, and as a soft glow through the
  backing (`beamReach` up the back). This is unchanged from the composition pass.

### 3.6 Tuning values, current to new (all AnchorTuning)

| Field | Now | SHOT-v2 |
| --- | --- | --- |
| `surfaceEuler` | (-2.84, 8.35, -2.99) | (2.5, 9.0, -1.1) |
| `surfaceSize` | (0.2434, 0.1847) | (0.3229, 0.2091) |
| `lightInSurface` | (0.0384, -0.0132, 0.022) | (0.0416, -0.0261, 0.022) |
| `lightFallback` | (0.0211, -0.0618, 0.372) | (0.0177, -0.0712, 0.4921) |
| `panelWidth` | 0 (automatic) | 870 (section 4) |
| `beamCut` | (0.352, 0.112) | (0.28, 0.06) |
| `beamFoot` | (0.03, 0.27) | (0.03, 0.28) |
| `shoulder` | (-0.202, -0.243, 0.138) | (-0.3635, -0.2099, 0.3104) |
| `wristTarget` | (0.0655, -0.1181, 0.412) | (0.0685, -0.1227, 0.5342) |
| `elbowPole` | (-0.723, 0.49, 0.486) | (-0.485, 0.366, 0.794) |
| `fingerCurls` | (12, 15, 18, 22) | (26, 32, 37, 42) |
| `thumbCurl` | 10 | 15 |
| `fingersTogether` | 0.6 | 1.0 |
| `handPitch`, `handYaw`, `handBend`, `handRoll` | 0, 0, 20, 0 | +10, -3, 0, 0 |
| `dorsalUp` | 20 | tune to the face normal in 3.2 (start at 20) |
| `deviceScale`, device mount | 1, attach.json | unchanged |

**Look values in metres.** These keep their on-screen size if they are multiplied by **1.38**, because the surface's
centre went from 0.330 m to 0.457 m deep:

| Field | Now | x 1.38 |
| --- | --- | --- |
| `cornerCut` | 0.012 | 0.0166 |
| `edgeWidth` | 0.006 | 0.0083 |
| `frameCornerLength` | 0.03 | 0.0415 |
| `backdropGridStep` | 0.02 | 0.0277 |
| `backdropDepth` | 0.006 | 0.0083 |
| `frameDepth` | 0.004 | 0.0055 |
| `cutGlowWidth` | 0.003 | 0.0041 |
| `beamReach` | 0.03 | 0.0415 |

`emitterGlowSize` goes from 0.02 to 0.027: it is at the device, so it scales by the device's 1.335. These change no
proportion; skip them if the look is judged on frames and found right as it is.

## 4. PANEL

The values two builders (rig, and shell with inventory) treat as fixed:

| | Value |
| --- | --- |
| **Logical size** | **870 x 563 units** (aspect 1.5442, the surface's) |
| **Render texture** | **1292 x 837** at 1920 x 1080; **861 x 558** at 1280 x 720. That is supersample 1.5 times the larger projected extent (861.4 px at 1080p, 574.3 at 720p), with the panel's aspect |
| Texels per unit | 1.485 at 1080p, 0.990 at 720p; at least 1.35 texels per screen pixel anywhere on the surface |
| **Panel units to screen pixels, 1080p** | vertical 0.874 (far top-left corner), 0.936 (centre), 1.007 (bottom-right); horizontal 0.871, 0.973, 1.096 |
| **Panel units to screen pixels, 720p** | vertical 0.583, 0.624, 0.671; horizontal 0.581, 0.649, 0.731 |
| **Smallest lettering** | **14 units** (the kit's caption step), anywhere on the panel |
| 14 units on screen, 1080p | 12.2 px (top-left), 13.1 (centre), 14.1 (bottom-right); cap height (x 0.70) 8.6 / 9.2 / 9.9 px |
| 14 units on screen, 720p | 8.2 / 8.7 / 9.4 px; cap 5.7 / 6.1 / 6.6 px |
| What 13 units would give | 11.4 px at the top-left at 1080p: under 12, so no lettering the player must read is below 14 units anywhere |
| Cut on the panel | the bottom-left triangle u 0 to 0.28 (244 units) along the bottom and 34 units up the left edge. Nothing the player reads goes under it; the footer and anything along the bottom start right of u 0.30 |

**Why the size changes, and how little.**

- **The height must change.** The paint-over's workspace is wider than tall: 849.6 x 528.5 px on screen, 1.544 in
  3D at the owner's angles, where ours is 1.318. A logical size of 870 x 660 on that surface would stretch every glyph
  17 % vertically. Making the surface 1.318 instead would leave it 0.57-0.60 of the frame tall, where c3 is 0.49.
- **The width stays 870**, so one unit is still about one HUD pixel at 1080p and the kit's sizes keep their meaning.
  The alternative of keeping the height (1019 x 660 units) would put a 14-unit caption at 10.4 px at the top-left
  corner: under the minimum.
- **870 is about the largest width that works.** At 900 the caption would be 11.8 px at the far corner.
- **The width is fixed, not automatic.** Automatic would give 861 x 557 and move with every tuning step. Fixing 870
  makes PANEL stable while the rig is tuned.

**Exactly what changes:**

| Where | Now | New |
| --- | --- | --- |
| `AnchorTuning.panelWidth` | 0 (automatic: 870 x 660 in `tune4`, 901 x 684 in `ccheck1`) | **870** |
| `AnchorTuning.surfaceSize` | (0.2434, 0.1847), aspect 1.318 | **(0.3229, 0.2091)**, aspect 1.544; logical height 660 becomes 563 |
| `AnchorSurface.PanelSize()` fallback (`AnchorSurface.cs:66`) | (870, 660) | (870, 563) |
| Texture at 1080p / 720p | 1351 x 1025 / 901 x 684 (`ccheck1`) | 1292 x 837 / 861 x 558 (follows from the above; `supersample` 1.5, `maxTextureSize` 4096, `minTextureWidth` 512 unchanged) |
| `AnchorHost.uss` comments and bottom padding | "about 870 x 660 units", "about 74 of the panel's 660 units" | 870 x 563; the cut is 34 units high over the left 244 units |
| `anchor/APPS.md` | "nominal 1240 x 830" (a design value the game never drew) | 870 x 563 |

`AnchorGeometry.LogicalWidth`'s fallback of 870 is unchanged.

**What follows for the shell (arithmetic only).**

- With today's header, bar and notice (body padding 140 units on top) and the footer (58 at the bottom), the body is
  563 - 198 = **365 units tall**, against 462 before.
- CONTENT-v2's fractions of W still hold. Its unit values in v were measured at 660 units: multiply them by 563 / 660
  = 0.853, or re-fit them.
- Larger Text must still fit 870 x 563.

## 5. Acceptance tests (from a capture and the QA snapshot)

Pixel values are at 1080p; at 720p they are x 2/3. Snapshot viewport y counts from the bottom (the check's `top()`
converts it). The arm mask is the check's `pixel_cover` mask: the arm held against the arm lowered, with the surface
frozen. The **hand** is the arm-mask pixels with x greater than `arm.wristViewport` x + 0.01 W (as T13 does today).
Numbers follow the existing tests in `check_anchor_foundation_native.py`; T18 to T22 are new.

| Id | Test | Pass |
| --- | --- | --- |
| T1 | Light edge position (`composition.light`) | (0.5217, 0.6551) +- 0.015 (`DESIGN_LIGHT`) |
| T2 | Corners tied to the light in 3D (`cornersLens` - `lightLens`) | within 2 mm of `DESIGN_REL` in 3.4 |
| T3 | Workspace corners (`anchor.corners`) | within +- 0.015 of `DESIGN_CORNERS` = (0.4743, 0.1351), (0.9127, 0.1081), (0.9131, 0.6245), (0.4670, 0.5972) |
| T4 | Lit from behind | light 0.015-0.030 m behind the plane; measured e within 2 mm of `lightInSurface` (unchanged) |
| T5 | 3D gap | light to the cut 0.030-0.050 m; to the virtual corner 0.045-0.065 m |
| T6 | Emitter to the edge on screen | light to the cut edge (segment distance) 74 +- 12 px; vertical gap to the outline above the light 75 +- 12 px; to each cut end 110-160 px |
| T7 | Share of the frame | 0.20-0.235 |
| T8 | Angle | right / left edge height 1.117 +- 0.025 (yaw 8 to 10 gives 1.104-1.131); BL the nearest and TR the farthest corner |
| T9 | No light over content (opaque backing) | beam pixels inside the outline, inset 3 px, less the empty band along the cut: <= 40 (unchanged) |
| T10 | Content covers the rays | >= 99.5 % of glyph pixels unchanged with the beam on (unchanged) |
| T11 | Beam seen in the window between the light and the cut, brightest at the light | unchanged |
| T12 | No arm, hand or device pixel in the workspace | arm pixels inside the outline <= `PIXEL_NOISE`, and the nearest arm pixel >= 12 px outside it (unchanged) |
| T13 | The hand no higher than the device; clear of the workspace | the hand's highest pixel is no more than 10 px above the light edge's y, and >= 25 px below the outline's lower edge at its x |
| T14 | Smallest lettering (measured, shell package) | font size x local vertical scale >= 12 px at 1080p for every visible Anchor text element (cap >= 8.4 px); report at 720p |
| T15 | Clear of the compass and in the frame | top >= 0.062, x <= 0.97, compass not hidden (unchanged; now top 0.108, x 0.913) |
| T16 | Device under the workspace | face centre (`faceViewport`) at (0.5318, 0.7097) +- 0.02 (`DESIGN_FACE`); device >= 35 px outside the outline (was 20) |
| T17 | Forearm across from the lower left | it touches the left edge low or the bottom edge at x <= 0.12, and the elbow-to-wrist line rises 8-15 deg (was 3-12) |
| T18 | Device size | light-edge length (`composition.lightEdge`) 75 +- 7 px; face centre to light edge centre 63 +- 6 px; measured only: housing bbox width 169 +- 10 px if a device mask exists |
| T19 | Hand size, inside the frame | hand area 2.5-4.2 % of the frame; bbox height <= 0.26 H (281 px); bbox bottom <= 0.86 H (929 px); farthest hand pixel from the wrist joint 0.29-0.37 H (313-400 px) |
| T20 | Hand below the device's middle | hand centroid y >= face centre y + 5 px |
| T21 | Pitch and roll | bottom / top edge 1.006-1.030 (x from +1 to +4); top edge slope +0.5 to +3.5 deg, bottom edge -0.5 to -3.5 deg |
| T22 | Where the light meets the edge | the light edge centre, projected onto the BL-BR line, at 0.10-0.155 of its length |

T13 and T19 catch the old defect (a huge splayed hand near the lens): today's hand fails both, at more than 5.2 % of
the frame and running off its bottom.

## 6. Not from the paint-overs

A builder may be tempted to copy these from c3 or c4. Do not.

- **The sleeve** (bunched leather, its cuff and its slimness). The arm is bare unless gloves or arm guards are worn.
- **The bare hand's skin and painted shading.** Gloves appear when worn.
- **The painted arm's thinness** against the device (2.4). Do not slim the body or scale the device.
- **The painted device.** That means its shape, its bars along the top and bottom of the face, its larger screen, the
  word on its screen, and its light leaving from the very top rim. The device is the Blender model, the light leaves
  from its cyan bar (`BeamEdge`), and the mark stays inverted.
- **All lettering and wording in the workspace.** For example `ANCHOR // INVENTORY`, `LINK DEGRADED WARD 13:00`,
  `NCU 2 / 6`, the `Tab` chip, `CRAFTING`, `MISSIONS`, `WATER CANTEEN`, `+35 Vitality`, and the footer.
- **The entries.** The pictures show eight applications; the game keeps nine: Inventory, Equipment, Implants, Stats,
  Craft, Map, Journal, Diagnostics, Assistant.
- **The layout inside the workspace.** That includes the single row of six cells, the hotbar row placed in the
  workspace, the item card's arrangement, colours and line work (double rims, uneven corner chamfers, chip shapes).
  Content follows concept 1 and CONTENT-v2.
- **The HUD as painted.** It is our own source frame repainted. The HUD follows concept 2.
- **The straight lower edge without a cut.** Concept 1's cut stays, resized (2.3).
- **c4's screen-parallel panel and its 1.76 aspect.** The owner turned that down.
- **c3's exact yaw of 14 degrees and its "italic" shear.** The painted quad's axes are 2.4 degrees off square, which
  no rectangle can match. Do not shear the mesh. The yaw is 9 degrees by the owner's words.
- **The fan's painted style** (hard rays, grid, glow strength). Only where it lands and its proportions are used.
- **The scene.** The background, the walking figure, the ring and the time of day are not part of the shot.

## 7. Limits, and what was not verified

- **Nothing was run in Unity.** No frame of this pose exists, and every on-screen number is a projection from the
  model.
- **The device's size** comes from scaling our frame. It assumes the device is seen at the same angle, and the arm's
  7-degree turn changes that slightly. The cue for the turn is uncertain (+- 4 degrees), because the painted device is
  not ours.
- **The light edge's position** on our device relative to its top rim (about 10 px at the new scale) was taken from
  one frame.
- **The hand's landing** is a prediction from a rigid copy of our frame's hand root. Whether the rig's finger, thumb
  and wrist parameters produce the anatomy in 3.3 has to be judged on frames, and the thumb may need a parameter that
  does not exist.
- **The nearly straight elbow** (158 degrees) and the shoulder in front of the eye are untested on the cloned arm's
  skinning. The rigid-copy shoulder is the fallback.
- **The PANEL margins** are computed from the plane's projection, not from rendered glyphs. Whether 870 x 563 fits
  the nine applications, with Larger Text, is for the shell package to show on frames.
- **The paint-overs' lens** is assumed to be ours (50 degrees). Their framing matches ours, which supports that but
  does not prove it.
- **The scripts** live in the scratchpad, which is not durable:
  `/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/spec/`.
  - `model.py` holds the camera, the surface model checked against `ccheck1`, and the device frame.
  - `solve2.py` takes the arm turn, scale, pitch, yaw, gap and cut, and solves the workspace.
  - `final.py` prints the numbers in this file.
  - `overlay.py` draws the construction. Its outputs, `ov_c3_final.png` and `ov_g_final.png`, show the construction
    over c3 and over our frame; I looked at both.
  - Run them with `uv run --offline --with numpy --with pillow python <script>`.
  - Every number this file needs is written above, so nothing depends on those files.
