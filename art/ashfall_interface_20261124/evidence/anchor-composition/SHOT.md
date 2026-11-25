# Anchor composition: shot specification

24 November 2026. The target is concept 1 (`../../concepts/concept-1-first-person-anchor.png`, measured in
`../../maps/concept-1-spec.md`). The current state is the af6 player (`../anchor-foundation/`, frames
`1300-02-tab-first.png` and `2030-02-tab-first.png`, snapshot numbers in its `check-report.json`). This file was
written from measurements and a geometric model only. **No code was changed, no Unity job was run, and the
construction below has not been seen in the game.**

What the owner asked for, and the reading used here:

| Owner | What it means for the shot |
| --- | --- |
| "The projection needs to start from the device." | The device sits right under the workspace's lower-left corner and the light visibly leaves the device. |
| "The ui needs to be brought forward a bit." | The workspace comes from 0.62 m to about 0.35 m from the eye, level with the wrist, and covers a little more of the frame. |
| "The prospective is hard to get right I understand" | Device, cone and surface have to be one construction in 3D. On screen the perspective stays as in concept 1. |
| "Covers the icons" (crop of the hotbar cells under the rays) | The light never draws over workspace content. |
| "It projects from the back not the front" | The surface stands between the eye and the light. The cone meets the back of the surface. It is seen clearly only between the device and the surface's lower edge, and behind the content as a soft glow through the backing. |
| Earlier: "the arm is in front of the projection" | Arm, hand, glove and device never cover the workspace. |

Coordinates: lens space is the view camera's local space in metres (x right, y up, z forward). Screen positions are
normalised: x from the left and **y from the top**, 0 to 1, as in concept-1-spec. Pixel values are given at
1920 x 1080. The HUD and the projection both scale with the window, so every normalised value holds at 1280 x 720
too. Pixel values at 720p are two thirds of the 1080p values. The camera has a vertical field of view of 50 degrees
and a 16:9 aspect.

---

## 0. Bottom line

- **Why af6 floats.** The emitter is **0.247 m in front of** the surface's plane. The plane sits 0.62 m from the eye
  and the wrist 0.37 m. The beam therefore travels 25 cm away from the viewer, behind the device and the wrist strap,
  and it is drawn **after** the surface (render queue 3002 over 3001). Its footprint also reaches 5 cm into the
  surface past the cut. The result is 22,109 beam pixels over content at 13:00 and 21,934 at 20:30: these cover the
  hotbar cells. On screen, the device centre is 0.144 of the frame height (156 px) lower than in concept 1. The beam
  origin is 265 px from the workspace outline (concept 1: 54 px), and the fist rises 0.114 above the top of the
  device (in concept 1 it sits 0.036 below it).
- **The construction.**
  - **Light edge.** The beam leaves a 3 cm light edge on the **upper rim** of the device, at lens
    (0.021, -0.062, 0.372), screen (0.534, 0.678).
  - **Workspace.** A flat 0.243 x 0.185 m rectangle, aspect 1.318 as in concept 1. Its virtual bottom-left corner is
    **computed from the light edge every frame**: C = L - R e, with e = (0.0384, -0.0132, **+0.022**) in the
    surface's own frame. That puts the light **2.2 cm behind the plane**, 4.6 cm from the virtual corner and 3.25 cm
    from the cut edge. The rotation is Euler (-2.84, 8.35, -2.99), concept-1-spec 3.3 A to within 1.1 degrees.
    The corners are 0.36 to 0.41 m from the eye (af6: 0.63 to 0.72 m). The bottom-left corner is the nearest and
    the top-right the farthest. The workspace covers 27.5 % of the frame (concept 1: 25.6 %, af6: 26.0 %).
  - **Gaps on screen.** The light is 61 px below the cut edge (concept 1: 54 px). It is 163 px and 156 px from the
    cut's two corners (concept 1: 155 px and 148 px).
  - **Arm.** The forearm is level and 18 degrees into depth, and its line rises about 5 degrees on screen. The back
    of the wrist is turned 20 degrees from the eye toward up. The hand is bent 20 degrees, knuckles down. In the
    model this puts the fist top 12 px below the light edge and 28 px below the surface's bottom edge.
- **Code changes that tuning alone cannot make.**
  - The surface pose comes from the light edge each frame. Only its rotation may lag, pivoting on the light.
  - The beam and the emitter glow draw **before** the backdrop and the surface (queues 2998 and 2999).
  - A beam origin on the device's upper rim.
  - The cone and then the reveal grow out of the light.
  - The projection waits for the arm.
  - Two new arm controls: `dorsalUp` and `handBend`.
  - The cover test must freeze the surface while it lowers the arm. A new test checks for beam pixels over content.

---

## 1. Measured: concept 1 and af6 on one grid

Method:

- Both frames were resampled to 1920 x 1080 and marked on one normalised grid (`tools/finegrid.py`, 0.005 steps,
  enlarged crops).
- The af6 arm mask comes from the check's own beam-off cover frames (`tools/measure_frames.py`). A pixel counts as
  arm when the frame with the arm held differs by more than 40 grey levels from both arm-lowered frames while those
  two agree with each other.
- The af6 beam mask is `1300-02-tab-first` (beam on) minus `cover-1300-arm` (beam off, same pose), taking pixels
  that gain more than 30 in green plus blue.
- The af6 snapshot gives the lens positions (`check-report.json` "arm") and the surface quad.
- Concept values come from concept-1-spec sections 3 to 5, checked against the crops.
- Marked pictures: `marked-concept.png`, `marked-af6.png`, `measure-sheet.png`. Masks: `masks-1300.png` (red is the
  arm, magenta is beam over content).

| Element | Concept 1 | af6 (13:00; 20:30 is the same pose) | af6 minus concept |
| --- | --- | --- | --- |
| Device box (housing) | 0.510..0.587 x 0.652..0.810 | 0.533..0.615 x 0.810..0.94 (lower edge under the hotbar) | right 0.02 to 0.03, **down 0.158** at the top |
| Device centre | (0.549, 0.731) | (0.574, 0.875) | (+0.025, **+0.144**) = 48 px right, **156 px lower** |
| Where the light leaves | emitter slot on the top edge, centre (0.539, 0.665) | device `Emitter` node (0.606, 0.875), on the right bezel facing the hand. The rays come into view only above the wrist strap at (0.590, 0.785) | node (+0.067, +0.210); visible start (+0.051, +0.120) |
| Wrist joint | (0.589, 0.744) | (0.598, 0.883) | (+0.009, +0.139) |
| Fist box | 0.588..0.757 x 0.688..0.931 | 0.615..0.744 x 0.696..1.0 | top +0.008, right -0.013 |
| Fist top relative to the device top | 0.036 **below** | 0.114 **above** | 0.150 |
| Forearm entry | left edge from y 0.83 to 1.0, and the bottom edge from x 0 to 0.36 | bottom edge only, from x 0.19 to 0.60; elbow off-screen at (0.14, 1.14) | the forearm comes up from below instead of across from the left |
| Forearm line on screen | rises 8 to 11 degrees | rises 17 degrees | +7 degrees |
| Arm share of frame | 19 % (hand-traced) | 8.0 % (mask) | -11 points |
| Workspace TL | (0.5156, 0.1126) | (0.4984, 0.0722) | (-0.017, -0.040) |
| Workspace TR | (0.9575, 0.0983) | (0.9557, 0.0574) | (-0.002, -0.041) |
| Workspace BR | (0.9121, 0.6993) | (0.9219, 0.6741) | (+0.010, -0.025) |
| Workspace BL (virtual) | (0.4659, 0.6642) | (0.4875, 0.6176) | (+0.022, -0.047) |
| Cut edge | (0.474, 0.580) to (0.616, 0.653) | (0.489, 0.557) to (0.640, 0.638) | about 0.02 higher |
| Workspace share | 25.6 % | 26.0 % | +0.4 points |
| Left / right edge on screen | 603 / 655 px (right 8.6 % taller) | 589 / 669 px (right 13.5 % taller) | stronger perspective |
| Top and bottom edge slopes | +1.0 and -2.5 degrees | +1.0 and -4.2 degrees | bottom 1.7 degrees steeper |
| Light to workspace outline | 54 px | 265 px from the node; 180 px from where the rays come into view | +211 px |
| Light to the two cut corners | 155 px and 148 px | 412 px and 265 px | about 2.2 times |
| Beam extent | bright fan 0.475..0.634 x 0.582..0.678 (305 x 104 px), ending at the cut edge and continuing faintly behind the panel to about (0.647, 0.518) | 0.468..0.692 x 0.479..0.949, of which 0.490..0.642 x 0.479..0.632 lies over content | the fan is 3 times taller and enters the content |
| Beam pixels over content | none in front (the rays behind the panel are faint) | 22,109 (13:00) and 21,934 (20:30), 32 % of all beam pixels | must become 0 |
| Light relative to the surface plane (3D) | not measurable from the painting | **0.247 m in front of** the plane. 0.278 m from the virtual corner and 0.251 m from the cut edge | — |
| Corner distance from the eye | 0.63 to 0.71 m (the 3.3 A solve) | 0.632 (BL) to 0.715 (TR) m | same pose |
| Smallest lettering (cap height) | 6.3 px (attachment labels; the spec calls them too small) | 5.5 px at 1080p and 3.6 px at 720p (9-unit hotbar labels at 0.87 px per unit) | — |

Further findings:

1. **The surface pose ignores the arm.** It is placed from the lens (`surfaceCenter`), and the arm is placed from
   the lens separately. Nothing ties the corner to the device. During a turn, `surfaceLag` (14/s) delays the
   surface's rotation but not the arm. At 90 degrees per second that is about 6 degrees of lag, roughly 4 cm of
   drift at 0.35 m.
2. **The device's own `Emitter` node faces the hand.** It sits at (0, 0.0093, 0.0267) in the device frame, on the
   distal slope, throwing 35 degrees above the forearm axis (device README). With the back of the wrist toward the
   eye, that lens is at the right side of the device face on screen, halfway up, not on its top edge. A beam from it to a corner
   above the device crosses the device's own face and the strap, which are nearer the eye. That is why af6's rays
   only appear at the wrist's silhouette. In concept 1 the light leaves a slot on the **top** edge, which has a
   cyan bar under it. The Anchor device has a cyan light bar along its upper rim.
3. **Arm pose.** The af6 forearm points 33 degrees into depth (axis (0.836, 0.036, 0.548)). Perspective raises the
   far end on screen, and the straight hand (`handStraighten` 1) carries on up and away. The device face is seen 39
   degrees off the eye, because the code rolls the back of the wrist toward the eye only within the plane
   perpendicular to a receding forearm.

---

## 2. The construction

Scripts (in `tools/`, numpy, scipy and Pillow through `uv run --offline --with numpy --with scipy --with pillow`):

- `check_projection.py`: numpy only, no arm model. It recomputes every workspace number below from L and the
  tuning. Use it against the code's arithmetic.
- `construct.py`: the arm model, the projection, and the af6 calibration.
- `design.py`: the workspace fit, the light placement and the arm search.
- `candidates.py 7`: the chosen arm. It writes `final.json`, also kept as `data/final.json`, and the overlay
  pictures `final-over-concept.png` and `final-over-af6.png`.
- `table_numbers.py`: the comparison arithmetic.

### 2.1 How the owner's rules become geometry

1. **Lit from behind means the light lies behind the plane.**
   - Let n be the surface's back normal (local +z of the quad, whose front faces local -z). The light edge L must
     satisfy n·(L - C) > 0. The design value is +0.022 m.
   - The footprint lies on the plane. So every point of the cone between L and the footprint is on the far side of
     the plane, and the content covers the rays in 3D as well as in draw order.
   - The cone is seen directly only where its eye rays cross the plane outside the surface outline. That region is
     the window between the light and the cut edge. Inside the outline it shows only through the backing: 16 %
     transmission by day (backing 0.84) and 32 % at night (backing 0.68).
2. **The corner is tied to the light in 3D.**
   - C = L - R e, where e is a constant in the surface's frame. The light edge's centre is 3.84 cm along the bottom
     edge from the virtual corner, 1.32 cm below the bottom edge's line, and 2.2 cm behind the plane.
   - The gap from the light to the nearest surface (the cut edge) is 3.25 cm in 3D.
3. **Brought forward.**
   - The surface is concept 1's rectangle scaled toward the eye until its plane passes 2.2 cm in front of the light,
     with the light kept at af6's emitter depth (z 0.372).
   - Scaling about the eye keeps the screen quad, so the perspective on screen stays the concept's.
   - Scale factor 0.359. Centre (0.105, 0.038, 0.332), 0.351 m from the eye (af6: (0.196, 0.076, 0.586), 0.62 m).
     The size grows a little on screen: 27.5 % of the frame.
4. **Receding.**
   - The corner nearest the eye is BL (0.359 m). TL is 0.371, BR 0.394 and TR 0.405, the farthest.
   - As in concept 1's solved pose, the right side is nearer in z (0.31 against 0.355) but farther from the eye,
     because the surface faces the eye about 10 degrees short.
   - On screen the right edge is 11 % taller than the left (concept 1: 8.6 %).
   - A variant whose right edge looks shorter is in 2.7. It departs from the concept, so it is offered rather than
     chosen.
5. **The light origin is the upper rim (see 1, finding 2).**
   - The beam's light edge is the middle of the device face's upper rim: 2.9 cm across the forearm on the side that
     is up on screen, 1.2 cm above the module's underside, 3 cm long along the forearm (`emitterWidth`).
   - The device's own `Emitter` node keeps its lens glow and lamps. It also lies behind the plane (0.0185 m), so
     nothing it emits can cover content either.
   - If the device agent prefers to give the model a node named `BeamEdge` (or to move `Emitter` to the rim), the
     code should use that node instead of the tuned offset.
6. **The arm never covers the workspace.** The device, hand and forearm lie below the bottom edge and the cut on
   screen. In 3D they are behind the plane: the device face by 5 mm and the knuckles by 8 cm. Any overlap would
   therefore show the surface over the arm, and the pixel test catches it either way.

### 2.2 Workspace (surface)

| Quantity | Value |
| --- | --- |
| `surfaceEuler` (Unity localEulerAngles under the lens, R = Ry Rx Rz; the quad's front faces local -z) | (-2.84, 8.35, -2.99) degrees. Concept-1-spec 3.3 A is (-3.9, 8.6, -3.7) |
| R columns in lens space | x (0.9884, -0.0521, -0.1425); y (0.0444, 0.9974, -0.0565); back z (0.1450, 0.0495, 0.9882). Front normal (-0.145, -0.050, -0.988) |
| `surfaceSize` | 0.2434 x 0.1847 m (aspect 1.318, as concept 1) |
| `lightInSurface` e (new key) | (0.0384, -0.0132, 0.0220) m from the virtual bottom-left corner: x along the bottom edge, y up the left edge, z behind |
| `beamCut` | (0.352, 0.112), unchanged. The cut edge lands on concept 1's within 0.01, and `AnchorHost.uss` already pads the bottom 88 units for it |
| `openEaseDegrees` | 0. The pose above is the open pose; any ease would have to pivot on the light |
| Centre, for comparison only | (0.1049, 0.0381, 0.3324), 0.351 m from the eye |
| Corners in lens space | TL (-0.0113, 0.1365, 0.3445); TR (0.2293, 0.1238, 0.3099); BR (0.2211, -0.0604, 0.3203); BL (-0.0195, -0.0477, 0.3550) |
| Cut corners in lens space | upper (-0.0186, -0.0271, 0.3538); lower (0.0652, -0.0522, 0.3428) |

### 2.3 Light edge and cone

| Quantity | Value |
| --- | --- |
| Light edge centre L (lens) | (0.0211, -0.0618, 0.3720). Screen (0.534, 0.678), which is (1026, 732) px. Concept 1's slot: (0.539, 0.665) |
| Light behind the plane | 0.022 m. The device `Emitter` node: 0.0185 m |
| 3D gap from the light to the cut edge / to the virtual corner | 0.0325 m / 0.0462 m (af6: 0.251 m / 0.278 m) |
| Where the eye ray through L meets the plane (the unfold origin) | surface UV (0.165, -0.045), just under the bottom edge's line, below the middle of the cut |
| Visible window | triangle from the light to the cut ends (0.4684, 0.5821) and (0.6148, 0.6632). The light is 61 px below the cut edge (41 px at 720p) |
| Footprint on the back of the surface | the cut edge plus a strip `beamReach` = 0.055 m (0.30 h) inward. Screen corners: (0.468, 0.582), (0.615, 0.663), (0.644, 0.497), (0.494, 0.420). Only its outline-clipped part shows, through the backing |
| Rays | the existing 12 rays per side and the arcs. The rays converge on the 3 cm light edge, laid out along the cut so that they do not cross (as `BuildBeam` does now) |
| Emitter glow | `emitterGlowSize` 0.02 m, about 31 px in radius on screen, so it stays inside the 61 px window. Drawn before the surface |
| Landing light on the surface front | at most 3 mm (about 11 px) along the cut edge. That stays inside the 14-unit band the 88-unit bottom padding keeps clear above the 74-unit cut |
| Concept 1 floor grid | the beam's arcs continue the backdrop grid, as now. The figure's floor grid belongs to the shell package's layout |

### 2.4 Device, forearm and hand (model values; tune on frames)

The arm model copies `ArmChain.Pose` (the same IK, the roll of the back of the wrist toward the eye, and the hero
rig's lengths 0.2281 and 0.2757 m). It was calibrated on af6:

- elbow, device origin and Emitter node: within 1 to 4 mm of the snapshot;
- device face: within 0.014 on screen;
- fist top: 0.697 against 0.696 measured;
- forearm top at the device: 0.784 against 0.785.

Expect about ±0.02 in a new pose. Gloves and arm guards were not modelled, and neither was a closed fist.

| Quantity | af6 | Design |
| --- | --- | --- |
| `shoulder` (lens) | (-0.212, -0.283, 0.084) | (-0.202, -0.243, 0.138) |
| `wristTarget` | (0.070, -0.150, 0.420) | (0.068, -0.116, 0.412) |
| `elbowPole` | (-0.706, 0.616, 0.349) | (-0.723, 0.490, 0.486) |
| Forearm axis (elbow to wrist) | (0.836, 0.036, 0.548): 33 degrees into depth, rising 2 degrees | (0.951, 0.000, 0.309): 18 degrees into depth, level |
| `dorsalUp` (new): back of the wrist turned from the eye toward lens up | none (0) | 20 degrees. The face is then seen 31 degrees off the eye (af6: 39) |
| `handBend` (new): hand turned about the back-of-wrist axis, knuckles down on screen | none (0) | 20 degrees (radial deviation; the little-finger side is up in this pose) |
| `fingerCurl` / `thumbCurl` | 24 / 10 | 70 / 35, a closed fist as in concept 1. This was not in the model: judge it on frames |
| Elbow on screen | (0.140, 1.138), below the frame | (0.142, 0.882): the sleeve comes in at the lower left |
| Wrist on screen | (0.598, 0.883) | (0.600, 0.803) |
| Device face centre | (0.581, 0.894) model; (0.576, 0.880) measured | (0.545, 0.756). Concept 1: (0.549, 0.731) |
| Device bezel box (model) | 0.531..0.629 x 0.792..1.011 | 0.496..0.597 x 0.674..0.850 |
| Knuckles | (0.682, 0.838) | (0.715, 0.856) |
| Fist box (model) | 0.557..0.751 x 0.697..0.987 | 0.579..0.773 x 0.689..1.02 |
| Fist top against the light edge / the bottom edge | 0.11 above the device top | 0.011 (12 px) below the light; 0.026 (28 px) below the bottom edge |
| Forearm line on screen | 17.3 degrees | 5.5 degrees (concept 1: 8 to 11) |
| Beam base hidden by the forearm (36 sampled points along the first 60 % of the visible cone) | the rays are hidden up to the strap | 0 of 36 |
| Clearance from the outline (1080p) | device 164 px (snapshot vertices); arm 61 px (mask) | model: fist 27.5 px; bezel 36.5 px; forearm 51 px |

Without the two new controls (`dorsalUp` 0, `handBend` 0, everything else as designed), the model puts the fist top
0.070 **above** the light and 72 px **inside** the workspace outline. They are needed, or an equivalent hand pose.

### 2.5 Resulting screen layout (the same normalised values at 1920 x 1080 and 1280 x 720)

| Element | Design | Concept 1 | Design minus concept |
| --- | --- | --- | --- |
| TL | (0.4803, 0.0752) | (0.5156, 0.1126) | (-0.035, -0.037) |
| TR | (0.9464, 0.0715) | (0.9575, 0.0983) | (-0.011, -0.027) |
| BR | (0.9164, 0.7022) | (0.9121, 0.6993) | (+0.004, +0.003) |
| BL (virtual) | (0.4669, 0.6442) | (0.4659, 0.6642) | (+0.001, -0.020) |
| Cut edge | (0.468, 0.582) to (0.615, 0.663) | (0.474, 0.580) to (0.616, 0.653) | within 0.01 |
| Share | 27.5 % | 25.6 % | +1.9 points |
| Left / right edge | 615 / 683 px | 603 / 655 px | right 11 % taller (concept 8.6 %) |
| Top and bottom edge slopes | +0.3 and -4.2 degrees | +1.0 and -2.5 degrees | a flat rectangle cannot copy the painted lean (fit residuals 18 to 33 px; concept-1-spec 3.3) |
| Clearance below the compass (its bottom is at 0.049) | 24 px (16 at 720p) | 53 px | the top was raised to make room for the larger panel |
| Right margin | 0.054 (103 px) | 0.043 | — |
| Light edge | (0.534, 0.678) | (0.539, 0.665) | (-0.005, +0.013) |
| Light to the cut corners | 163 px, 156 px | 155 px, 148 px | +8 px |
| Device face | (0.545, 0.756) | (0.549, 0.731) | (-0.004, +0.025) |
| Lowest point of the workspace | 0.702 | 0.699 | far above the hotbar (top at 0.933) |
| Workspace logical size (automatic) | about 900 x 683 units, 0.88 to 1.09 px per unit from left to right | — | 9-unit text stays at about 5.6 px cap on the left: see test T14 |

### 2.6 The arithmetic, worked for the bottom-left corner

```
R = Ry(8.35) Rx(-2.84) Rz(-2.99)    columns x (0.9884,-0.0521,-0.1425)  y (0.0444,0.9974,-0.0565)  z (0.1450,0.0495,0.9882)
R e = 0.0384 x + (-0.0132) y + 0.0220 z = (0.0406, -0.0141, 0.0170)
C   = L - R e = (0.0211,-0.0618,0.3720) - (0.0406,-0.0141,0.0170) = (-0.0195, -0.0477, 0.3550)
screen x = 0.5 + 0.5 (X/Z) / (tan25 * 16/9) = 0.5 + 0.5 (-0.0549) / 0.8290 = 0.4669
screen y = 0.5 - 0.5 (Y/Z) / tan25         = 0.5 + 0.5 ( 0.1344) / 0.4663 = 0.6441
light behind the plane = z . (L - C) = 0.0220 m
centre = L + R (w/2 - e.x, h/2 - e.y, -e.z) = L + R (0.0833, 0.1056, -0.0220) = (0.1049, 0.0381, 0.3324)
```

`python3 tools/check_projection.py [Lx Ly Lz]` prints all of this for any light position, so the code's output can
be checked number for number.

### 2.7 Choices left open, with what each would change

- **Perspective read.**
  - The design keeps concept 1's look: the right edge is 11 % taller on screen.
  - If the owner reads "receding to the right" as the right side looking farther away, turn the yaw down. The
    rotation pivots on the light, so the light stays 0.022 m behind the plane in every case. Same size, same L:

    | Yaw | Right / left edge on screen | Share | TR | BR |
    | --- | --- | --- | --- | --- |
    | 8.35 (design) | 1.111 | 27.5 % | (0.946, 0.072) | (0.916, 0.702) |
    | 4 | 1.050 | 26.0 % | (0.932, 0.093) | (0.903, 0.693) |
    | 0 | 0.999 | 24.5 % | (0.918, 0.110) | (0.890, 0.685) |
    | -2 | 0.975 | 23.8 % | (0.911, 0.119) | (0.884, 0.681) |

    To keep 27.5 % at yaw -2, the size has to grow by about 7.5 % (0.262 x 0.199 m). Re-check the fist clearance
    and the compass with `check_projection.py` after any change.
- **Panel size.**
  - 27.5 % is limited by the compass above and the fist below.
  - The aspect could go to 1.40 for 27 % with the top at 0.081 (34 px below the compass), at the cost of a layout
    aspect the shell package does not expect.
- **The device's projector lens** faces the hand by design. The rim light edge is a code choice that matches
  concept 1's top slot. The device agent may prefer to move or add a node (2.1, point 5).

---

## 3. Code changes (not only tuning)

`A` = `unity/AthenHill/Assets/AthenHill`.

| File | Change |
| --- | --- |
| `A/Scripts/Interface/Anchor/AnchorTuning.cs` | New keys:<br>- `lightInSurface` (Vector3, default (0.0384, -0.0132, 0.022));<br>- `followLight` (bool, default true);<br>- `lightFallback` (lens Vector3, default (0.0211, -0.0618, 0.372)): used when the arm is not shown, and by QA to freeze the surface;<br>- `beamEdge` (device frame: across 0.029, up 0.012, along 0; the across sign is picked at runtime, see below);<br>- `beamReach` (0.055, replaces `beamWidth`);<br>- `beamLead` (0.35);<br>- `cutGlowWidth` (0.003);<br>- `dorsalUp` (20), `handBend` (20);<br>- QA only: `unfoldHold` (-1 = off; 0..1 holds `Unfold01` for a capture).<br>New defaults: `surfaceEuler`, `surfaceSize`, `shoulder`, `wristTarget`, `elbowPole`, `fingerCurl`, `thumbCurl`, `emitterGlowSize` 0.02 and `openEaseDegrees` 0, as in section 2.<br>Retired: `surfaceCenter` (the position now comes from the light) and `unfoldOrigin` (now computed). |
| `A/Scripts/Interface/Anchor/AnchorController.cs` | **The surface follows the light every frame.**<br>- In LateUpdate (order 630, after the arm is posed at 620): L = the beam edge's world position when `followLight` is set and the held arm is shown; otherwise `lens.TransformPoint(lightFallback)`.<br>- R = lagRotation * Euler(`surfaceEuler`); C = L - R * `lightInSurface`; position = C + R (w/2, h/2, 0).<br>- Only the rotation lags (it pivots on L). The position never lags, so arm sway, armour fit (`deviceFitArms` 1.18) and turns cannot pull the corner off the device.<br>- `PrepareTexture` uses the same function with the fallback light.<br>**Timeline.** `projectionFree` also requires `Raise01` >= 0.85 in first person (unless Reduced Motion): the projection cannot start before the device is there. With a drawn weapon this adds up to 0.35 s.<br>**Pass to the projection:** L, the light edge's axis (the device's +Z), the unfold origin UV (where the eye ray through L meets the plane: (0.165, -0.045)) and `beamLead`.<br>**QA (snapshot `anchor`):**<br>- `light` (viewport x, y, depth) and `lightLens`;<br>- `lightInSurface` measured as R^T (L - C), and `lightBehind` (m);<br>- `cutEnds` and `footprint` (viewport);<br>- `unfoldOrigin` (UV);<br>- `cornerDistance` (m) and `followLight`. |
| `A/Scripts/Interface/Anchor/AnchorProjection.cs` | **Draw order.** `QueueBeam` 2998 and `QueueGlow` 2999, before `QueueBackdrop` 3000 and `QueueSurface` 3001. Remove the comment that argues the opposite. Depth test stays LEqual with no depth write, so the arm still hides the beam.<br>**Cone grows out of the light.** During `Unfold01` 0 to `beamLead`, each footprint point is `lerp(lightPoint, footprintPoint, Smooth(unfold / beamLead))`. The rest of the build is as now, with `beamReach` for the strip depth.<br>**Unfold origin.** `_UnfoldOrigin` is set every frame from the controller (a UV outside 0..1 is allowed; the disc radius already uses the farthest corner).<br>The surface reveal starts once the cone has reached the plane (unfold >= 0.6 x `beamLead`). |
| `A/Resources/Interface/Shaders/AnchorBeam.shader` | Queue tag `Transparent-2`, with the header comment reversed: the cone lies behind the surface and is added before it. No change to the ray maths. Do **not** fade rays where they cross content; the surface's alpha does that, as it should. |
| `A/Resources/Interface/Shaders/AnchorHologram.shader` | A landing light along the cut edge only, `exp(min(dCut, 0) / cutGlowWidth)`, inside the band the layout keeps empty. Here `dCut` is the signed distance to the cut line alone. Nothing else changes: the premultiplied alpha (content over backing) is what hides the beam behind the content. |
| `A/Scripts/Combat/LatticeWristVisuals.cs` | **`ArmChain.Pose` gets `dorsalUp`:** after projecting the eye direction onto the plane perpendicular to the forearm, rotate it about the forearm toward the projected lens up by min(`dorsalUp`, the angle between them), then roll as now.<br>**And `handBend`:** after the straighten, `Hand.rotation = AngleAxis(s * handBend, dorsalWorld) * Hand.rotation`, with the sign s chosen so the knuckle end's lens y goes down.<br>**`BeamEdge`:** a child of the device named `BeamEdge` if the model has one. Otherwise make one at device-local (+/-`beamEdge.x`, `beamEdge.y`, `beamEdge.z`), choosing the sign whose world point is higher in lens y. This choice survives glTFast's X mirror. Re-place it every pose and expose it next to `Emitter`. The device's own `Emitter`, its lights and the mark are not touched, and the roll of at most 20 degrees cannot flip the mark.<br>**Snapshot:** `arm.face`, `beamEdge`, `beamEdgeViewport`, `faceViewport`. |
| `A/Tests/Editor/AnchorTests.cs` | Replace "pose against concept 1" with these tests:<br>- the surface placed from `lightFallback` reproduces section 2.5's corners within 0.003;<br>- `lightBehind` equals e.z;<br>- moving L by d moves every corner by d (1e-5);<br>- the unfold origin equals the plane hit of L;<br>- the beam and glow queues are below the surface queue;<br>- at `Unfold01` 0 the cone's far points equal the light. |
| `A/Tests/Editor/LatticeWristVisualTests.cs` | `dorsalUp` turns the back of the wrist toward lens up by the angle given. `handBend` lowers the knuckles' lens y. `BeamEdge` is the higher of the two rim points. |
| `unity/tools/check_anchor_foundation_native.py` | Section 4. Three changes to the existing tests:<br>- `pixel_cover` must set `followLight` 0 and `lightFallback` = the snapshot's `lightLens` before lowering the arm, and restore both afterwards. Otherwise the surface moves with the arm and the comparison means nothing.<br>- The beam crop uses `light`, not `emitterViewport`.<br>- "the device is in the lower middle" checks `light`. |
| `art/ashfall_interface_20261124/anchor/README.md` | Tuning keys, the draw order and the pose rule, once built. |

What stays as it is: pointer mapping (a ray against the plane, using the pose), texture sizing, hosting, HUD
occlusion, the third-person push-in, and Reduced Motion (fades).

---

## 4. Acceptance tests (from a capture plus the snapshot)

Each test runs at 13:00 and 20:30, at 1920 x 1080 and 1280 x 720, bare arm and with gloves and arm guards, unless
noted. Pixel tolerances are given at 1080p and scale by 2/3 at 720p. "Outline" means the quad less the beam cut. The
last column is the af6 value today.

| # | Test | How it is computed | Pass | af6 |
| --- | --- | --- | --- | --- |
| T1 | Light edge position | snapshot `anchor.light` | (0.534, 0.678) ± 0.015 | node (0.606, 0.875) |
| T2 | Corners tied to the light (3D) | Each corner rebuilt in lens space from the snapshot's viewport (x, y, depth), minus `lightLens`, with the camera still | within 2 mm of TL (-0.0324, 0.1983, -0.0275), TR (0.2082, 0.1856, -0.0621), BR (0.2000, 0.0014, -0.0517), BL (-0.0406, 0.0141, -0.0170) | not tied |
| T3 | Corners on screen | snapshot corners | section 2.5 ± 0.015 | 0.025 to 0.047 off |
| T4 | Lit from behind (3D) | snapshot `lightBehind`; `lightInSurface` measured back | 0.015 to 0.030 m; measured e within 2 mm of the tuned e | -0.247 m |
| T5 | 3D gap | the light to the cut edge, the light to the virtual corner (lens) | 0.025 to 0.045 m; 0.035 to 0.060 m | 0.251; 0.278 m |
| T6 | Screen gap | the light to the outline (the cut edge), and to each cut corner | 50 to 80 px; 130 to 190 px each | 265 px; 412 and 265 px |
| T7 | Share of the frame | shoelace area of the quad | 0.26 to 0.30 | 0.260 |
| T8 | Perspective | right edge / left edge on screen; corner distances | 1.04 to 1.15; BL the smallest distance, TR the largest | 1.135; BL smallest |
| T9 | **No beam over content** | Arm held, surface fixed. Two frames with `beamIntensity` 1 and 0, and `backingDay` = `backingNight` = 1 for these frames only. Count pixels inside the outline, inset by 3 px, whose green plus blue rises by more than 24 | <= 40 px | about 22,000 px |
| T10 | Content covers the rays at normal backing | The same pair at normal backing. For glyph pixels (inside the `screen` boxes of visible workspace text elements, at least 40 levels brighter than the median of their box in the beam-off frame), the change | 99.5 % of glyph pixels change by <= 12 levels | rays over the hotbar labels |
| T11 | The beam is seen and starts at the device | The same pair. Inside the window triangle (light, cut ends), inset by 4 px, the share of pixels gaining more than 30 in green plus blue. And the brightest beam pixel in the window, measured from the light edge's projection | >= 30 % of the window; <= 15 px | the rays come into view about 100 px above the node |
| T12 | **The arm never covers the workspace** | `pixel_cover` with the surface frozen (section 3): arm pixels inside the outline, inset by 3 px. And the shortest distance from any arm-mask pixel to the outline | <= 150 px (walker noise, as now); >= 12 px (8 at 720p) | 0 px; 61 px (the fist under the bottom edge) |
| T13 | Hand lower than the device | Arm mask right of the wrist (x > wrist + 0.01): the topmost pixel against the light's y, and against the bottom edge at that x | >= 9 px below the light; >= 16 px below the bottom edge | 0.11 above the device top |
| T14 | Smallest lettering | For visible workspace text elements in `ui-layout.json`: fontSize x min(screen w / bounds w, screen h / bounds h) x 0.70 | >= 7.0 px at 1080p; >= 4.7 px at 720p. **The shell package owns the font sizes:** at about 0.88 px per unit on the left side, this means fonts of at least 12 units there | 5.5 / 3.6 px (fails) |
| T15 | Clear of the compass and in the frame | min(TL.y, TR.y); max x; `hud.anchorHidden` | >= 0.062; <= 0.97; the compass is not in the list | 0.057 (fails); 0.956 |
| T16 | Device under the corner | `faceViewport` (new) | (0.545, 0.756) ± 0.02, and the bezel box (projected device bounds) outside the outline by at least 20 px | (0.576, 0.880) |
| T17 | Forearm across from the lower left | Arm mask touches the left edge between y 0.75 and 1.0, or the bottom edge at x <= 0.12. Forearm line on screen from the snapshot (elbow to wrist) | either; 3 to 12 degrees | bottom edge from x 0.19; 17.3 degrees |
| T18 | Grows out of the device | With `unfoldHold` 0.15: the cone's far end lies between the light and the cut edge, and nothing of the surface is revealed. With 0.5: `anchor.unfoldOrigin` = (0.165, -0.045) ± 0.01 UV, and the revealed region contains the cut's middle but not the top-right corner | yes | disc from (0.17, 0.06) |
| T19 | Follows the arm | Shift `wristTarget` by (0.01, 0.01, 0) with `dev.anchor.set`. The change in `lightLens` must equal the change in every lens-space corner | within 1 mm | — |

T9 is the owner's "covers the icons" rule, and T12 is his "arm in front" rule. T9 and T11 together are "it projects
from the back": the light is seen in the window, and never over content.

---

## 5. Not verified, and risks

- **Nothing here has been seen in the game.** The design is a numeric construction with overlays on the concept and
  on af6 (`final-over-concept.png`, `final-over-af6.png`, `measure-sheet.png`). Judge it on frames beside the
  concept before accepting.
- **The arm model is approximate.** It was calibrated on one pose: ±0.02 expected; the fist top within 0.003, the
  device face within 0.014. These were not modelled: gloves and arm guards (larger by up to 18 %), the closed fist
  (`fingerCurl` 70), and the real hand silhouette. The fist clearance is only 28 px in the model. Tune
  `wristTarget`, `dorsalUp` and `handBend` in look mode against T12 and T13.
- The device's rim was taken from its bounding box (2.9 cm across, 1.2 cm up) and not measured on the mesh. The
  device agent is still revising the model.
- A flat rectangle cannot copy concept 1's italic lean: the fit is 18 to 33 px off at the corners (the same limit as
  concept-1-spec 3.3).
- The top edge is 24 px below the compass at 1080p (16 px at 720p), against 53 px in concept 1. The larger panel
  takes that room.
- The glow through the backing at night (32 % transmission) will show faint rays behind content in the backing's
  gaps. This is as in concept 1 and is allowed by the rule. T10 bounds it on glyphs only.
- With `dorsalUp` 20 the device face is seen 31 degrees off the eye (af6: 39). The mark should read better, but it
  was not checked.
- Text size (T14) fails today and is not fixed by composition.
- Not computed: the alternative perspective in 2.7, frame time, and motion (sway, turns, the opening animation).

## Files in this folder

- `SHOT.md`: this file.
- `owner-note-covers-icons.jpg`: the owner's crop.
- Pictures:
  - `marked-concept.png` and `marked-af6.png`: the measured elements;
  - `masks-1300.png`: the arm mask in red, beam over content in magenta, the other beam pixels in green;
  - `final-over-concept.png` and `final-over-af6.png`: the construction drawn over each;
  - `measure-sheet.png`: all four together.
- `data/`:
  - `final.json`: the construction (tuning, lens and screen positions, checks);
  - `measure_frames.json`: af6 masks;
  - `table_numbers.json`: the comparison arithmetic.
- `tools/`:
  - `check_projection.py`: standalone;
  - `construct.py` and `design.py`: the model and the solve;
  - `candidates.py`: `candidates.py 7` is the chosen arm;
  - `measure_frames.py`, `table_numbers.py`, `markup.py`, `finegrid.py`, `text_sizes.py`.

  Run them with `uv run --offline --with numpy --with scipy --with pillow python <script>`.
  `measure_frames.py` reads the af6 cover frames from
  `~/.local/state/ward-programme/ashfall-interface-20261124/native/check6/run/`.
