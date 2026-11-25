# Anchor shot: arm proportions, hand, daylight fan (25 November 2026, task `a3-shot`)

Inputs: `../reports/verify-0.md` (REMAINING 1-15), the arm items of `../reports/other.json`, and the lead's five
decisions. Target for proportions and angles: `../../../../concepts/concept-3-corrected-reference.png` (concept 3). The
rig's own record is `../../../../anchor/README.md`, section "Arm proportions, hand and daylight fan".

## Files

| What | File |
| --- | --- |
| Best frame (13:00, armScale 0.75) | `frames/1300-02-tab-first.png` |
| Day beside concept 3, same scale | `side-by-side-day-c3.png` |
| Night (20:30) beside concept 3, same scale | `side-by-side-night-c3.png` |
| **Arm A/B for Carl** (armScale 1 against 0.75, same frame, beside concept 3) | `arm-ab-day.png`; frames `frames/1300-armScale-100.png`, `frames/1300-armScale-075.png`, flat masks `frames/cover-1300-armScale-*.png` |
| Gloves and arm guards, 720p, third person, pistol, Reduced Motion, timed opening | `frames/1300-armoured-arm.png`, `2030-armoured-arm.png`, `1300-18-tab-720-*.png`, `1300-12-tab-third.png`, `1300-15-pistol-tab.png`, `1300-17-reduced-instant.png`, `1300-21/22/23-open-*.png` |
| Crops | `crops/hand-c3-day-night-x2.png`, `crops/device-strap-c3-x3.png` (the device close-up the last record lacked), `crops/fan-c3-day-night-x3.png`, `crops/arm-day-night-c3.png` |
| Tuning variants (dev.anchor.set) and runs | `tune/t1-*.json` to `tune/t7-ab.json`; reports `runs/tune-rig-t1..t7-report.json` |
| Check reports | `runs/check-rig-chk1-report.json` (build rig-b3), `runs/check-rig-chk2-report.json` (final build, see Result) |
| Tools | `tools/measure.py` (arm widths, fan bands, hand), `tools/sheet.py` (labelled sheets), `tools/variants.py`, `tools/shoulder_pole.py` |

## Result

- Final build `rig-b4r` (04:50), the tree with every change below. `check_anchor_foundation_native.py` **223 / 223**
  (run `rig-chk2`, 04:54, no TUNE_BASE; report `runs/check-rig-chk2-report.json`, the check and `interface_qa.py` as they
  ran in `runs/check-rig-chk2-scripts/`, hashes 9c304d5d5f95b102 and b047a226c66b82a6). The run before it on build
  `rig-b3` (`rig-chk1`) was 221 / 223: O1 and O2 failed on a lost first frame of the opening, fixed in
  `AnchorTimeline.RaiseAfter` for `rig-b4r`.
- Edit Mode `Anchor` and `LatticeWristVisual` tests **43 / 43** (run `em-rig-em2` on the final tree; 38 before, five
  new: the device keeps its size on a scaled arm, the mount's point transform, the strap fit, the arm scale and joint
  shares, a long first frame of the opening).
- Builds: `rig-b1` was killed by the memory watchdog three times (02:41-02:50, with every other agent's build); its
  content reached the player through `workspace-b1r` (02:53), used for runs rig-t1 and t2. Then `rig-b2` (tuned defaults),
  `rig-b3` (final defaults), `rig-b4r` (the timing fix the final check found; `rig-b4` killed once). That is one build
  over the three allowed.
- Tuning runs rig-t1 to t7 (`tune/*.json`, `runs/tune-rig-t*-report.json`) on the players of those builds.

## The lead's decisions

1. **The arm's proportions. Done.**
   - *Twist first.* New read-out `lattice.wrist.sections` (run rig-t1, `runs/tune-rig-t1-report.json`): the forearm's
     skin, baked in its pose, at ten stations from the elbow (0.05) to the wrist (0.95), with the forearm's roll limit at
     0, 30 (the pose's value) and 90. Across the forearm (radial) 135, 110, 113, 120, 119, 106, 93, 83, 78, 84 mm at 30; the
     wrist half (0.55-0.95) is identical at 0, 30 and 90; only the elbow end changes (at 90 the twist collapses it to 94
     mm). On screen it tapers from 338 px at the elbow to 171 px near the wrist. So the forearm does **not** widen toward
     the wrist and nothing of its width is twist: the verifier's 229/252/267 px (review-2) were taken with the earlier
     70-degree roll, whose twist narrowed the elbow end. It is the hero body's heavy forearm.
   - *Scale.* `armScale` (one tunable, `dev.anchor.set armScale`), applied uniformly about the wrist after the solve; the
     device's mount is counter-scaled so it keeps its measured size, and the arm is moved under it so its light edge, and
     the workspace, stay where they were (T1-T8, T16, T18 unchanged to the pixel: light (0.5237, 0.6552), corners within
     0.0069, light edge 75.3 px, face 66.7 px). The forearm still enters from the lower left (T17: left and bottom edges,
     10.9 degrees). Gloves and arm guards follow (skinned to the clone). The third-person body is untouched.
   - *Factor 0.75.* Mid-forearm (x 700-768 px) the forearm is 202-208 px against a device of about 172 px: **1.19 device
     widths** (1.65 at 1; concept 3 about 0.9 there and 0.98 at the wrist). The bare forearm now runs from the elbow at x
     ~610 px to the strap, as concept 3's runs from its cuff (x ~600). Finger thickness matches the painted hand's. The
     cost: the hand's area is 2.16 % of the frame against concept 3's 3.3 % (0.65 of it); the hero's fingers are short and
     thick, so a factor that matches the forearm shrinks the hand, and one that matches the hand's area (about 0.9) leaves
     the forearm at 1.5 device widths. Tried 0.68 (forearm 1.07, hand area about 1.8 %), 0.72, 0.8 (forearm 1.30, hand 2.4
     %), 0.85. **Carl chooses on `arm-ab-day.png`.** At factor 1 the new hand pose rises 40 px above the light edge (T13);
     going back to 1 would need its own hand pitch.
   - *What came with it:* `rigEuler` (0, 0, -35): below 0.8 the scaled clone's right shoulder showed at the bottom of the
     frame (run rig-t1, `S068`/`S075`); the body is turned about the left shoulder before the solve. The arm's solve does not
     change (checked: E0 against D in run rig-t3, same light, face and forearm).
2. **The hand. Partly done.** New `fingerJointShares` and `thumbJointShares` (each curl's split over the three joints;
   the old fixed 1/1.25/0.8 put the bend in the middle joint: the fist, or the pointing index). Tuned beside concept 3 over
   runs rig-t1 to t6 (`crops/hand-c3-day-night-x2.png`): handRoll -36, handPitch -14, fingerCurls 16/21/28/35 with shares
   1/0.9/0.5, fingersTogether 0.1, thumb 5 with adduction 5 and opposition -25. Now seen from its back, the fingers reach
   right and hang at the tips, the thumb lies out on the near side under them with its tip showing; not a fist, not a
   pointing finger. Still unlike concept 3: the four fingers read as two masses (the hero's fingers are thick and lie
   close; spreading them further split the skin), they hang less than the painted ones, and the hand is smaller (item 1).
   T13 holds (top 5.6 px above the light edge, limit 10); T20 holds.
3. **The light by day. Done.** The beam pass is premultiplied now (`Blend One OneMinusSrcAlpha`): by day the fan also
   veils `beamVeil` 0.4 x its strength of what is behind it (alpha 0 at night and for the glow, so night is unchanged), with
   a slower daylight fade `beamFadeDay` 0.5 and `beamDay` 1.3. Verifier's band test (`tools/measure.py fan`, 15 px bands above
   the light, x +-45, on the final frame): **G-R +69, +26, +19, +20** against concept 3's +44, +22, +13, +7 (was +52, 0,
   -10, -14). T11's bands (half G+B rise) 98, 73, 60, 61, 56, 23 by day (were 92, 61, 44, 39, 33, 11): lit to the edge,
   12 clipped pixels (limit 40). Night unchanged (140, 102, 79, 66, 54, 22). The light near the device is a little more
   saturated than the painting's (+69 against +44) (`crops/fan-c3-day-night-x3.png`). Still never over content: T9 0
   beam pixels over content, T10 100 % of glyph pixels unchanged, day, night, 720p, armoured.
4. **Strap and HUD blocks.**
   - *Strap: partly done.* `strapFit` 0.8: the held device's meshes are copies whose strap (everything below the module's
     underside) is scaled across the forearm by armScale x strapFit, eased in over `strapBlend` 6 mm; the module keeps its
     shape (`crops/device-strap-c3-x3.png`). The hand-side ring no longer stands above the wrist; it now sits a little low
     against the wrist, whose skin the hand's extension lifts, and still shows a few pixels below it.
   - *T23: done.* Extended to the meter rows (backing and each row) and the level block (backing, row, badge), all read
     from each frame's layout. Asserted for the hand at every size, bare and armoured: 0 pixels.
   - *No arm pixel in any HUD block at 1280 x 720: not done, recorded.* T23b (hotbar and meter rows) and T23c (level
     block) are measured, not asserted. At 720p bare: slot 1 1,639 px (63 % of its box), slot 2 33 px, level block 26,148
     px; armoured slots 1-4. The arm enters through the lower-left corner, where the level block and slot 1 are. Concept 3's
     own arm (its sleeve) lies behind the level block. Poses that cleared slot 1 turned the forearm off its 8-15 degree line
     or moved the device (runs rig-t5: T17 at 7.1 and 2.8 degrees, T3 corners off); poses that dropped the upper arm out of
     the level block (rig-t6, elbow bent down) covered all of slot 1 and emptied the lower-left corner concept 3 fills. This
     needs either the HUD's lower-left blocks to move or an accepted overlap; it is the HUD writer's and Carl's call.
5. **Timing, read-out, records.**
   - *Latency: done (measured).* `anchor.latency` stamps the Tab press's input event, the hosting inside SetState and the
     first frames drawn with the arm, the light and the surface on the game's own clock. New check O2 (asserted), three
     openings on `rig-b4r`: the frame reads the key event 18-34 ms after it was stamped; the **state changes 1-3 ms after
     the key event, in the same frame**; the **arm is drawn at the end of that frame, 46-63 ms after the key** (that
     frame itself takes about 30 ms: the workspace's texture and panel are made when it is hosted); the **first light 70-101
     ms** after the key (one frame later); the **first surface 127-154 ms** (4-7 frames). The harness's own delay, from
     sending the key to the event the game stamped, is 29-43 ms (clocks tied by a snapshot read, error 0.3 ms). So the
     0.2-0.4 s the last record saw was the harness's polling, not the game. O1 on the same run: every timed snapshot on
     ARCHITECTURE 3.4's curves (max error 0.0). On `rig-b3` O1 had failed (unfold 70 ms late): the projection gate was
     asked with the raise before the step, so the first frame of every opening was lost to the unfold and a long first
     frame showed; `RaiseAfter` asks it with the raise the step reaches (Edit Mode test
     `ALongFirstFrameCountsTowardTheUnfoldAsTheControllerAsksIt`).
   - *Vertex read-out: done.* Cause found and fixed: `BakeMesh(..., true)` leaves the vertices unscaled and they went to
     the world through `TRS(position, rotation, 1)`, dropping the clone's scale (0.9585, now reported per part). With
     `localToWorldMatrix` the read-out agrees with the pixel test in every frame (new assertion V1: 0 arm vertices and 0
     arm pixels inside; at 720p bare the nearest arm vertex is 31.6 px from the outline, the pixel test's nearest arm pixel
     31.1 px).
   - *Record errors: done here.* verify-0 item 14: `../shot/crops/wrist-device-x3.png` shows the footer, not the device;
     this record's device close-up is `crops/device-strap-c3-x3.png`. The earlier record's other claims were not re-checked.

## verify-0 REMAINING

| # | State |
| --- | --- |
| 1 No frame of the current tree | **Done** for the rig: build `rig-b4r`, foundation check 223/223, every frame here from it (the A/B frames from `rig-b3`, which differs only in the opening's timing). The inventory and HUD checks belong to their writers; I did not re-run them. |
| 2 Hand | **Partly done** (decision 2). |
| 3 Fan colourless by day | **Done** (decision 3). |
| 4 Forearm 1.5-1.66 device widths | **Done**, 1.19 at the chosen factor; Carl chooses (decision 1). Slot 1 is now 63 % covered (was 82 %). |
| 5 Fingertips under the meter rows at 720p | **Done**: the hand clears them (T23 0 px at 720p bare and armoured); the HUD writer also narrowed the block (now x 1011-1248 at 720p). |
| 6 Clay skin | **Not done**: texture work on the body's skin, not the rig. The 0.75 scale raises the arm's texel density by a third. |
| 7 Glove and arm guard | **Partly**: they follow the scaled arm, so the guarded forearm is 252 px at x 768, 1.47 device widths (was 328 px, 1.9); the art is unchanged (the torn knuckle patch is the glove's). |
| 8 Opening timing | **Done**: measured on the game's clock (decision 5); a lost first frame found and fixed (`AnchorTimeline.RaiseAfter`, Edit Mode test). |
| 9 Anti-aliasing | **Not done**: no post-processing in the player (ARCHITECTURE 9), not this task's to change. |
| 10 Strap ring proud | **Partly done** (decision 4). |
| 11 Check relaxations named | See "Check changes" below. |
| 12 Vertex read-out | **Done** (decision 5). |
| 13 Night hand against the ground | **Not done**: the forearm by day and night is unchanged in tint; at 20:30 the hand reads by hue and the emitter's cyan (`crops/hand-c3-day-night-x2.png`). |
| 14 Wrong crop in the record | **Done** (decision 5). |
| 15 Not verified | Still not verified: motion (idle sway, edge crawl, the unfold at full speed), 4K, Larger Text, the thumb with gloves. |

`other.json` arm items: forearm width done (above); skin as clay not done (row 6); the arm guard reads thinner, the art
is unchanged (row 7).

## Check changes (`unity/tools/check_anchor_foundation_native.py`)

- **T19**: the hand's area lower bound 2.5 % -> **2.0 %** (old value from SHOT-v2, concept 3's 3.3 %). Reason: armScale
  0.75 scales the hand's area by 0.56; the hand's reach still holds 0.29-0.37 H. The upper bound and the other parts are
  unchanged.
- **T23**: now the hand against every HUD block (hotbar slots, meter rows, level block) from the frame's layout (it was
  the hotbar slots only). **T23b**, **T23c** (new, recorded): the whole arm against the hotbar and meter rows, and against
  the level block.
- **V1** (new, asserted): the vertex read-out agrees with the pixel test.
- **O2** (new, asserted): Tab to the state change within one frame, to the arm within two, to the first light within 150
  ms and the first surface within 250 ms of the key event, on the game's clock; the harness's delay reported apart.
- Edit Mode `LatticeWristVisualTests.HandAndFingerDefaultsAreTheShotsRelaxedOpenHand`: handPitch range 0..15 -> -25..15,
  fingersTogether 0.2..0.8 -> 0..0.8, thumbAdduct 15..60 -> 0..60, plus new assertions (knuckle share >= last joint's,
  opposition <= 0); the curl total now uses the joint shares. Reasons in the test's comments (concept 3's slightly
  extended wrist, spread fingers, thumb on the near side).
- `tune_anchor_shot_native.py`: the new keys reset with every variant; rows carry armScale, strap, sections, thumb and
  fingertips, fan falloff and veil, the cover read-out.

## Not verified

Motion of any kind; 4K; Larger Text; the HUD and inventory checks on the final build (other writers' checks); the
strap ring's exact offset in pixels (judged on crops); whether Carl prefers 1 or 0.75.
