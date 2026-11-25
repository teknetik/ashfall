# Anchor shot: independent art-direction review (review-2, task `review-shot`)

24 November 2026, about 23:50. Reviewer built none of it and ran no Unity job. Material judged: the builder's record
(`../shot/README.md`), its frames (`../shot/frames/`), the raw captures and report of run `shot-check3`
(`~/.local/state/ward-programme/ashfall-interface-20261124/native/shot-check3/`), SHOT-v2, and the check script in the
tree. Concept 3 and concept 4 were used for proportions and angles only (ARCHITECTURE 3.2). Every crop, overlay and
number below was made from those files with the scripts in `shot/` beside this file (`crops.py`, `measure.py`,
`layout_peek.py`, `report_dump.py`).

## Verdict

The geometry of the shot is right: the workspace's corners, share of the frame (0.221 against c3's 0.216), small angle
(right edge 1.119 times the left), the light edge, the gap, the device's size and place, the forearm's 11-degree line
and its entry from the lower left all measure within SHOT-v2 and read as c3 in a 50 % blend at the same scale
(`shot/ov-day-c3-blend.png`). No arm, hand or device pixel lies in the workspace; the content covers the rays; the mark
is inverted; the surface is clear of the compass, hotbar and meter rows at both sizes.

What is not right is the body and the light. **The hand does not read as a hand at rest**: it is a dark loose fist
seen from the thumb side, plainly unlike the relaxed open hand in c3 and c4. **The arm does not belong to the scene's
light**: by day it is half as bright against the sand as c3's, and at 20:30 it is brighter than at noon, warm orange on
a blue square, most likely because the overlay camera draws it without the scene's grade. **By day the fan reads as
white fog**, clipped at the device and flat above it. And two claims in the record do not hold: the "20:30 with gloves
and arm guards" frames are at 13:00, and the hand with gloves goes behind hotbar slot 0, which the relaxed T19 bound
was said to prevent.

## What matches (measured; not findings)

| | Game (13:00, 1080p) | Target | Note |
| --- | --- | --- | --- |
| Corners | TL (913, 140), TR (1765, 110), BR (1766, 674), BL (899, 645) | SHOT-v2 3.4 within 0.007 | differ from c3 by -23..+34 px, all from SHOT-v2's own decisions (yaw 9 not 14, the cut) |
| Share / angle | 0.221; right/left 1.119; top +2.05, bottom -1.95 deg | 0.20-0.235; 1.117; c3 +2.9/-3.1 | reads as a small angle, not c4's flat panel |
| Device | light edge 75.3 px; housing about 175 px; face (1021, 772) | 75 +- 7; c3 169; (1021, 766) | sits on the strap; mark inverted (V with the triangle in its open top) |
| Gap | 75.7 px vertical, 74.6 px to the cut | 75 / 74 +- 12 | device top about 65 px below the edge, as c3 |
| Forearm line | 11.0 deg, enters at the left and bottom edges | 8-15 deg; c3 11-13 | |
| Workspace clear of HUD | top 0.102 H (compass ends 0.044 H); bottom-right (1766, 674) vs meters from (1532, 942); 720p the same x 2/3 | | the top-right status box at 720p is 15 px above the corner: tight but clear |
| Arm in workspace | 0 px; nearest 50.5 px (33.6 at 720p) | 0; >= 12 | the vertex read-out for the device agrees |
| Lettering, 1080p | crisp with a soft halo at the far top-left and top-right corners (`shot/text-topleft.png`, `text-topright.png`) | >= 12 px | smallest measured 12.9 px (workspace hotbar strip digits) |
| Lettering, 720p | legible but soft; the strip's count "3" reads close to "8" at 8.6 px (`shot/text-hotbarstrip-720-x6.png`) | reported only | |
| Third person, Reduced Motion | the same first-person shot after the push-in; Reduced Motion instant and identical | | stills only |

## Findings, most damaging first

Ranks are global (1 = worst). Owners follow the task's file split.

### Owner: rig

**1. Blocker. The hand reads as a dark loose fist, not a relaxed open hand.** (`shot/hand-x2.png`,
`shot/hand-firstpass-vs-final.png`, `shot/hand-night-glove-x2.png`; c4 shows the same hand as c3.)
At 2x the back of the hand is a broad dark block; the four fingers are fused into one curled mass with no knuckle
line or gap between them; a lobe on the thumb side hangs below the palm to y 980 like a hook (hand profile: x
1291-1339 reaches 977-980, while the fingertips at x 1411-1435 end at 903-919). c3 and c4: the back of the hand
continues the forearm, the knuckles are high, the fingers drape in a cascade, the thumb lies forward along the index.
The final tuning departs from SHOT-v2 3.3 on every hand value: `handRoll` -30 (SHOT-v2: none), `handYaw` +5 radial
(SHOT-v2: 0-5 ulnar; +5 radial is its outer limit), `fingerCurls` 14/20/26/32 (26/32/37/42), `thumbCurl` 8 (15),
`handPitch` +8 flexion, `fingersTogether` 1.0. The thumb has no adduction control (SHOT-v2 7 named this rig gap), and
`fingersTogether` 1.0 probably drives the finger meshes into each other, which is what makes the mitten.
Also consider that T13 (hand top no more than 10 px above the light edge) pushes toward flexion: c3's knuckles rise
30 px above its device. Change: start again from SHOT-v2 3.3 on the straightened rest (roll 0, yaw about -3 ulnar,
pitch 0 to +5), add a thumb adduction control so the thumb lies along the index, back `fingersTogether` off until the
fingers read as fingers, and judge at 2x beside c3 by day and at night. If the owner's "sits lower than the device"
then needs a few pixels of slack in T13, say so and ask.

**2. Major. The arm, hand, glove and device are not lit like the scene; most likely they are drawn ungraded.**
Measured on the builder's own arm masks (`shot/measure.py`):

| | Forearm mean RGB, luminance | Hand | Ground behind | Arm / ground |
| --- | --- | --- | --- | --- |
| 13:00 | (53, 43, 41), 45 | 48 | (190, 153, 115), 158 | 0.28 |
| 20:30 | (68, 48, 47), 52 | 63 | (39, 41, 48), 41 | 1.27 |
| c3 (painted, for scale) | (114, 83, 66), 89 | | (192, 156, 125), about 163 | about 0.55 |

By day the arm is a dull mauve-brown at half c3's relative brightness, as if in shade on a sunlit square; at 20:30
the arm is brighter than at noon and warm orange against a blue night (`shot/arm-night-armoured.png`,
`shot/arm-exit.png`). Likely cause, not verified: while the Anchor is shown the overlay camera has post-processing off
(`AnchorController.cs:348`, by design for the text), so everything on it, the arm and device included, skips the
exposure, tonemapping and colour grade the scene gets; the same file notes that turning those flags changes a
weapon's grade mid-motion. Change: first test it (overlay post on and off at 13:00 and 20:30, compare arm against
ground); then either draw the arm and device through the scene's grade and keep only the panel and beam ungraded (for
example a second overlay pass for the panel), or give the arm clone a per-time-of-day exposure and tint that matches
the grade. Accept when the day ratio is near c3's and the night arm is darker than the day arm.

**3. Major. The "20:30 with gloves and arm guards" frames and tests were taken at 13:00.**
`small_window('720-bare')` sets `I.at(I.DAY)` (check line 1372) and `armour_variants('2030')` runs right after it
(line 1438) without setting the night. `final-2030-armoured-arm.png` shows the 13:00 clock, the sun icon and the
sunlit square, and its acceptance values equal the day's. So a dark glove at night, the case the record says the mask
cannot see, was never captured or tested, and the README's "Day and night with gloves and arm guards" is not true.
Change: set the hour inside `armour_variants` (or pass it), assert the snapshot's time of day on every tagged frame,
re-run.

**4. Major. T19's relaxed bottom (0.86 H to 0.93 H) was fitted to the measurement, and its stated reason is false
with gloves.** The armoured hand measures 0.928 H at 1080p and 720p, just under the new 0.93. The record says 0.93
"keeps the hand above the hotbar row": the hotbar is y 980-1050, x 612-1308 (layout json); the gloved hand reaches
y 1001 at x 1267 and 997 at x 1291, behind slot 0 (`shot/hotbar-vs-hand.png`, lower strip: the glove under slot 0's
top-right corner); the bare hand touches y 980-982 at x 1300-1330, at the slot's corner. The low hand is also not only
the thicker forearm: flexion +8 and the hanging thumb-side lobe (finding 1) put the lowest pixel there. Change: after
the hand is fixed keep SHOT-v2's 0.86; if a relaxation is still needed, assert the real requirement instead of a
fraction of H: no hand or glove pixel inside any hotbar slot box from the layout, at both sizes, bare and gloved.

**5. Major. By day the fan reads as white fog, not cyan light; at night it is acceptable but solid.**
(`shot/fan-x3.png`; row profile in `measure.py`.) By day 88 % of the pixels just above the light edge clip green and
blue (a white block about 20 px tall at the bar), and from y 680 to 640 the fan adds a flat 71-83 levels of green and
blue over the sand, giving near-white cream (243, 248, 226) where c3's fan is cyan-tinted (185, 211, 202). The added
light does not fade from the device by day (83 at y 640 against 71-74 at y 660-670). No glow is seen through the
backing above the cut, and the grid that ARCHITECTURE 3.1 wants continuing the backdrop is not visible. At 20:30 it
reads as a cyan cone that fades (rise 188 at the device to 123 near the cut) but with hard straight sides and an even
fill. `beamColor` is (0.45, 0.93, 0.95): its red half sums with warm sand toward white. Change: scale the beam with
ambient brightness (as the backing is), lower the red in its additive colour so it stays cyan over sand, add a
distance falloff from the light edge, soften the sides, bring in the faint grid, and judge it by day and at night at 3x
beside c3's landing.

**8. Minor. T11 was redefined after it failed, and the new form partly measures the background.** In `shot-check1`
the old T11 (brightest pixel within 15 px of the light edge) failed at every hour: the brightest added light was 58-73
px from the light, near the cut. The new T11 divides the rise by the background's remaining headroom and averages per
15 px band; band 0 scores 0.997 because it is clipped, and the bright sand at the device leaves less headroom than the
floor near the cut. As a fix for clipping it is fair; as a test of "brightest at the device, soft" it now passes the
fan in finding 5. Change: measure the absolute rise per band (night frames, or a fixed background), cap the clipped
band at a few pixels, and require a stated fade ratio.

**9. Minor. Elbow fold.** A sharp S-shaped crease where the upper arm meets the forearm at about (330-420, 850-920),
by day and at night (`shot/elbow-day-x2.png`). This is the nearly straight 158-degree elbow plus upper-arm roll that
SHOT-v2 7 called untested on the cloned skin. Change: take less roll on the upper arm or let the elbow bend a few
degrees more (shoulder or pole), or add a corrective; check at 2x.

**10. Minor. The glove tears when the fingers curl.** Torn fingertips with gaps showing the floor between segments
and bright specks at about (1300-1330, 800-860) (`shot/glove-tips-x3.png`); the gloved hand reads as a closed claw.
The glove copy does not follow the straightened, curled finger rest. Change: check the glove copy's bind against the
straightened rest; judge with finding 1's new hand.

**11. Minor. The cover mask misses much of the arm at night, so night asserts run on a partial mask.** 155,429 arm
pixels at 20:30 against 277,155 at 13:00; the hand 1.87 % of the frame against 2.8 %. T12, T13 and T17 at night use
that mask and T19 is not asserted. Change: render the cover frames with the arm clone in a flat unlit colour (a QA
tuning key) or read depth or stencil, so the mask is exact at any hour and with a dark glove; then assert T19 at night.

**12. Minor. The 193/193 run is not of the check in the tree.** The check was saved at 23:17:12; the run's report
ends at 23:16:00. The report's T14 lists 1-unit icon labels (`pack-sort`, `close`, `pack-view-format`,
`details-action-lock`) and records T14 as failed (measured), which the in-tree code now filters (`fontSize < 4`). The
file is untracked, so there is no diff to show what else changed. Change: re-run before quoting a count.

**13. Minor. The timed opening is later than ARCHITECTURE 3.4 and nothing asserts it.** At 0.30 s after Tab the arm is
up but nothing projects (the device still shows its orange standby); at 0.45 s the reveal is about half way
(`shot/opening-012-030-045.png`). ARCHITECTURE 3.4 has the unfold done at about 0.34 s; `projectAfterRaise` 0.85 and
the 60 % cone lead push it to about 0.45 s before capture latency. The check captures 0.12, 0.30 and 0.45 s and asserts
nothing. Change: record the snapshot's `raise`, `unfold` and phase with each timed frame and assert them; decide
whether the later start is wanted.

**14. Minor. The emitter light is effectively off.** `lightIntensity` 0.006 with range 0.25 m; at night the hand and
strap beside the light bar show no cyan (hand mean (83, 58, 55)). ARCHITECTURE 3.1 wants a small cyan point light at
the emitter; c3 shows cool light on the back of the wrist. Change: raise it until the strap and the back of the wrist
pick up a little cyan at night, check it against the light budget.

**15. Minor. Frame layer misregistered against the outline.** Along the top edge and the right chamfer the frame layer
(5.5 mm in front) sits 2-3 px off the outline, so the edge reads doubled with a step where each corner mark ends
(`shot/corner-tr-x4.png` at x about 1602; `shot/text-topleft.png`). Change: draw the corner marks on the outline (no
depth offset) or keep the parallax but make the marks distinct from the edge line (thicker, shorter), as concept 1
draws them.

**16. Minor. Hard stair steps on the arm, strap and device edges.** With anti-aliasing off on the overlay while the
Anchor is shown, the silhouettes step at 2x (`shot/elbow-day-x2.png`, `shot/wrist-x3.png`). The world shows no
anti-aliasing either (render probe), so it matches; but these edges sit in the middle of the frame and will crawl with
the idle sway. Change: try MSAA on the overlay target for the geometry (it does not soften the panel texture).

**17. Minor. 720p lettering is soft.** Legible, but the strip counts at 8.6 px blur "3" toward "8". The panel texture
at 720p is 861 x 558 (about 1 texel per unit). Change: raise `supersample` at small windows (the texture is small
there) and re-judge at 6x.

### Owner: other

**6. Major. The forearm is about 1.5 times the device's width and does not taper; this is Carl's decision.**
Vertical extent of the bare forearm: 229, 252 and 267 px at x 384, 576 and 768 (`measure.py`), against a device about
169-175 px wide: about 1.5 times (c3 0.98; SHOT-v2 2.4 assumed 1.35, about 225 px). It widens toward the wrist although
the wrist is farther from the eye (0.53 m against 0.45 m) and a forearm narrows there; so it crosses behind hotbar
slots 1-4 and the whole level and XP block. With arm guards it is 327 px (1.9 times the device; the device itself is
fitted 1.18 wider). SHOT-v2 2.4 forbids slimming the body or scaling the device without Carl. Change: put the
side-by-side (`shot/arm-day-vs-c3.png`) to Carl as a decision. Before that, the rig owner should check whether the
70-degree forearm roll swells the wrist end (twist volume) rather than anatomy.

**18. Minor. The skin reads as clay at this distance.** No pore or hair detail, low-frequency "orange peel" bumps along
the forearm's top, a dashed seam on the wrist just right of the strap, a mauve-grey cast (`shot/elbow-day-x2.png`,
`shot/wrist-x3.png`). The hero body's 4096 maps were judged at third-person distances; first person shows the forearm
at 0.45-0.55 m. Some of the cast may go with finding 2. Change: a tiling skin detail map on the arm clone, or a denser
forearm and hand texture.

**20. Minor. The arm guard reads as an oversized cast.** A mottled olive tube 327 px tall at x 768 with a raised cuff
(`shot/arm-night-armoured.png`). Armour art, not the rig's; listed so it is not mistaken for a pose fault.

### Owner: inventory

**7. Major. Corner cuts eat the footer and the close button.** "Close" in the footer is cut by the bottom-right
chamfer, the top-right X is cut by the top-right chamfer (`shot/text-footer.png`, `shot/corner-tr-x4.png`), and the
item card's "Weight" row is cut by the footer at both sizes (`shot/text-details.png`; at 720p only the tops of the
letters show). The outline's corner cut is about 45 panel units (`cornerCut` 0.0166 m on a 0.3229 m surface). Change:
keep at least 48 units clear of every chamfered corner in the header and footer, and let the card's last row fit.

**19. Minor. Play notices appear inside the workspace.** The pistol hand-off frame shows "Scrap pistol drawn. Left
mouse fires; hold right mouse to aim." under the application bar while the pistol is lowered and the pointer is on
the workspace; the armoured frame shows the dev echo "dev.carry.equip field_armguards on armour_arms" in the same line.
Change: keep weapon and dev notices out of the Anchor's notice line (or show only Anchor-relevant notices there).

### Owner: hud, pages

No shot finding. The forearm crossing behind hotbar slots 1-4 and the level block is the arm's width (finding 6), not
the HUD's layout.

## The check: relaxations and whether the frames justify them

| Change from SHOT-v2 5 | Old | New | Justified by the frames? |
| --- | --- | --- | --- |
| T19 bottom | 0.86 H | 0.93 H, day only | **No.** Set just above the gloved 0.928 H; the stated reason (above the hotbar) is false with gloves (finding 4); part of the lowness is the pose (finding 1). |
| T19 at 20:30 | asserted | measured only | **Partly.** The mask limit is real (finding 11), but the remedy is a better mask, and the "20:30 armoured" frames are at 13:00 (finding 3). |
| T18 face gap with arm guards | 69 px | 81.3 px (63 x 1.18 + 7) | **Yes.** The device is fitted 1.18 wider over guards; measured 79.1 px; the device reads right on the guard. |
| T11 | brightest pixel within 15 px of the light | mean headroom share per 15 px band | **Partly.** Fair for clipping; it now passes a clipped, flat fan by day (findings 5, 8). |
| T12 | arm-mask pixels in the outline | only pixels connected to the frame border, device or wrist; surface lag 0 in the cover frames; threshold 24 any channel (was grey 40) | **Yes**, with a note: the stricter threshold helps; the lag lock means the lagged surface against the swaying arm is not tested, but the clearance is 50 px by day and 34 px at 720p. |
| Hand values | SHOT-v2 3.3 | roll -30, yaw +5 radial, curls 14/20/26/32, thumb 8, pitch 8 | **No.** The result does not read as SHOT-v2 3.3's hand (finding 1). |

## Not verified

- Nothing was seen in motion: the sway of the lagged surface against the arm, the push-in, the pistol lowering, the
  unfold at full speed and edge crawl were judged from stills only.
- The cause of finding 2 (ungraded overlay) is inferred from the code and the measurements; no frame with the overlay's
  post-processing on was made.
- Gloves and arm guards at night: no such frame exists (finding 3).
- 4K, Larger Text and frame cost with the Anchor open were not looked at.
- The check's 193/193 was not re-run on the file in the tree (finding 12).
- Concept 4 was looked at whole (its arm, hand, device and fan repeat c3's); `shot/ov-day-c4-edges.png` was made but
  its workspace angle is the one the owner turned down, so it was not used.

## Scratch files (`review-2/shot/`)

`ov-day-c3-blend.png`, `ov-day-c3-edges.png`, `ov-day-c4-edges.png`, `arm-day-vs-c3.png`, `arm-night-armoured.png`,
`arm-edges-c3.png`, `hand-x2.png`, `hand-night-glove-x2.png`, `hand-firstpass-vs-final.png`, `device-x2.png`,
`device-armoured-x2.png`, `fan-x3.png`, `text-topleft.png`, `text-topright.png`, `text-footer.png`, `text-details.png`,
`text-hotbarstrip-1080-x4.png`, `text-hotbarstrip-720-x6.png`, `corner-tr-x4.png`, `arm-exit.png`, `elbow-day-x2.png`,
`wrist-x3.png`, `glove-tips-x3.png`, `hotbar-vs-hand.png`, `opening-012-030-045.png`, `ov-1080-vs-720.png`,
`state-*.png`, `pistol-drawn-half.png`, `c3-1920.png`; scripts `crops.py`, `measure.py`, `layout_peek.py`,
`report_dump.py`.
