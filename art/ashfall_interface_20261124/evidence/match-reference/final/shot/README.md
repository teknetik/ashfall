# Anchor shot: review-2 applied in the game (25 November 2026, task `refine-rig`)

Inputs: `../../review-2/shot-review.md` (art review) and `../../review-2/code-review.md` (findings R1, R2). Targets:
concept 3 for proportions and angles only, SHOT-v2's acceptance tests, ARCHITECTURE 3.2-3.4. The rig's own record is
`../../../../anchor/README.md` ("Review-2 refinement").

## Result

- Three builds: `refine-rig-b1` (00:16), `b2` (00:58), `b3` (01:29). Final native check
  `check_anchor_foundation_native.py` **216 / 216** (run `refine-rig-chk3`, 02:01, on `b3` with
  `TUNE_BASE=tune/final-base.json`, which sets the code's `projectAfterRaise` 0.01: `b3` was built with 0; every other
  default in `b3` is the code's). Report `runs/check-refine-rig-chk3-report.json`; the check and `interface_qa.py` as they
  ran, with hashes, in `runs/check-refine-rig-chk3-scripts/`. The run before it on the same build, without that base,
  was 216 / 216 too (`runs/check-refine-rig-chk2-report.json`).
- Edit Mode `Anchor` and `LatticeWristVisual` tests **38 / 38** (`em-refine-rig2`, 01:51, with the final code).
- Frame time (run `refine-rig-ft` on `b3`, display :5, 13:00, first person at `basic_general`, three alternating runs of
  8 s each): Anchor closed p50 **6.77 / 6.74 / 6.51 ms** (126.5 / 127.8 / 120.0 fps), open p50 **7.00 / 7.10 / 7.49 ms**
  (123.3 / 121.0 / 109.4 fps); open costs **+0.52 ms p50** on average; CPU frame time 7.84-8.28 ms closed, 8.11-9.14
  open; GPU time unavailable (FrameTimingManager gave none). `runs/frametime-refine-rig-ft-report.json`,
  script `frametime_native.py`.

Frames (copied from `~/.local/state/ward-programme/ashfall-interface-20261124/native/refine-rig-chk3/`):

| | File |
| --- | --- |
| Day beside concept 3 (best frame) | `frames/side-by-side-day-c3.png`; the frame alone `frames/1300-02-tab-first.png` |
| Night beside concept 3 | `frames/side-by-side-night-c3.png`; `frames/2030-02-tab-first.png` |
| Gloves and arm guards, day and night | `frames/1300-armoured-arm.png`, `frames/2030-armoured-arm.png` (the night one is at 20:30, asserted), pairs `frames/pair-c3-*-armoured-arm.png` |
| 1280 x 720 | `frames/1300-18-tab-720-bare.png`, `-armoured.png` |
| Opening (wall clock after the Tab press: 0.12, 0.30, 0.45 s) | `frames/1300-21/22/23-*.png`, `crops/opening-012-030-045.png` |
| Third person, pistol hand-off, Reduced Motion | `frames/1300-12-tab-third.png`, `1300-15-pistol-tab.png`, `1300-17-reduced-instant.png` |
| Arm masks (flat magenta, HUD hidden) | `frames/cover-1300-arm.png`, `cover-2030-arm.png`, `cover-2030-armoured-arm.png` |
| Crops (nearest-neighbour; `crops.sh`) | `crops/hand-c3-day-night-x2.png`, `elbow-day-night-x2.png`, `fan-c3-day-night-x3.png`, `glove-day-night-x2.png`, `corner-tr-x4.png`, `corner-tl-x3.png`, `corner-br-x3.png`, `wrist-device-x3.png`, `strip720-x6-nearest.png` |
| Tuning (runs `refine-rig-t1` to `t5`, variants in `tune/`) | `tune-sheets/` (`t2-grade.png`: armGrade 0 against 2, identical) |

## Findings

| # | Finding | State |
| --- | --- | --- |
| 1 | Hand reads as a fist / paw | **Partly done.** New `thumbAdduct` / `thumbOppose`; `handRoll` range to -45; `fingersTogether` 0.35. SHOT-v2 3.3's start (roll 0, yaw -3, pitch 5, curls 26-42, thumb 15) was tried first (`tune-sheets/t1-*`): with the back of the wrist facing the eye the curl goes away from the eye and it still read as a fist from the knuckles. Settled on frames: roll -42, yaw 0, pitch 2, curls 16/26/35/39, thumb 15, adduction 40, opposition 8. Now the back of the hand continues the forearm and the fingers drape down in profile (`crops/hand-c3-day-night-x2.png`); no hanging lobe. Still unlike concept 3: the hero's hand is about 1.3 times the painted one and the fingers read short and bunched; concept 3's thumb is plainly visible along the index, ours is mostly behind the hand. T13 needed no slack: the top is 4.4 px *below* the light edge. |
| 2 | Arm not lit like the scene | **Done, by a different cause.** Tested first as asked: with the main camera's post-processing moved to the overlay (`armGrade` 2, built: a second overlay camera draws the workspace on layer 30 after it) the frames were identical to `armGrade` 0 (571 of 2 million pixels differ; `tune-sheets/t2-grade.png`). Reason: `Assets/Settings/PC_Renderer.asset` has no `PostProcessData`, so URP runs **no post-processing on any camera** in the PC player (`UniversalRenderer`: `postProcessEnabled = data.postProcessData != null`). Nothing in the frame is graded; the arm's mismatch is its light. `armGrade` 1 (default) tints the arm, armour copies and device by the ambient: forearm/ground **0.549** by day (concept 3: 0.550), forearm RGB (109, 80, 67) against concept 3's (114, 83, 66); at 20:30 the forearm is lum 35.5 (day 85.0), RGB (38, 34, 43), no longer orange (`measure_grade.py`). Not changed (not mine): the renderer's missing post-processing, which ARCHITECTURE 9 assumed on; the Dustbowl grade volume does nothing in the player. |
| 3 | "20:30 armoured" frames were at 13:00 | **Done.** `armour_variants` sets the hour from its tag; every tagged frame asserts the snapshot's clock (`anchor.hour`); the night armoured frame is at 20:30. |
| 4 | T19 bottom relaxed to 0.93 H | **Done, with a stated change.** 0.93 removed. The hand clears the hotbar: new **T23** (no hand or glove pixel inside any hotbar slot box from the HUD layout) passes at 1080p and 720p, bare and gloved, at both hours (0 pixels). SHOT-v2's 0.86 H could not be met together with T13 by this hand: over fourteen poses the bottom was 0.857-0.871 H and the one under 0.86 rose 22 px above the light edge; final 0.866 H bare, 0.893 H gloved. So, as the review allows, T19's bottom is recorded (`bottomH`, `bottomWithinShotV2`), not asserted; T19 still asserts area, height and reach. Old value 0.86 H (SHOT-v2), then 0.93 H (shot pass); now T23. |
| 5 | Fan is white fog by day | **Done.** `beamColor` #2CC8E6 (less red), `beamDay` 1.1, falloff `beamFade` 1.8, hot spot `beamSource` 0.45 (was 1.6), softer eased sides, faint grid `beamGrid` 0.6, smaller pale core. By day 16 pixels clip (was 88 % of the band at the bar); band means fall 92, 61, 44, 39, 33, 11 from the light; at night 140, 102, 79, 63, 51, 22 (`crops/fan-c3-day-night-x3.png`). Still fainter and less defined than concept 3's fan by day; no glow is visible through the backing above the cut. |
| 6 | T11 measures the background | **Done.** Absolute rise (half G+B) per 15 px band; at most 40 clipped pixels (1080p); at night brightest at the light edge and the last band the fan lights at most 0.6 of the first (0.155 at night; the window's far corner beside the landing is left out). Fade by day recorded. |
| 7 | Elbow S-crease | **Done.** `forearmRollLimit` 30 (was 70): the rig has no forearm twist bones, so the forearm's roll twisted the skin at the elbow. Now a soft bump (`crops/elbow-day-night-x2.png`, `tune-sheets/t2-elbow.png`). |
| 8 | Glove tears where the fingers curl | **Partly done.** The glove copy is skinned to the same clone bones as the hand, so it follows the straightened rest; the tears came from the tight curl with the fingers pressed together. With the new hand the fingertips no longer tear and there are no specks; one crumpled torn patch remains at the index knuckle by day (`crops/glove-day-night-x2.png`). The glove's own weights were not changed. |
| 9 | Night mask partial | **Done.** `qaArmFlat` draws the held arm, armour copies and device in flat magenta (new shader `AnchorFlat`), `qaHideHud` hides the HUD document; cover frames use both. Night mask 321,574 pixels, as by day; T19 and T23 asserted at night. |
| 10 | 193/193 was of an older check | **Done.** Each run copies the check and `interface_qa.py` with hashes into its folder (`scripts`); counts quoted here are of those copies. |
| 11 | Opening later than ARCHITECTURE 3.4 | **Done.** Decision: follow 3.4. `projectAfterRaise` 0.01 (was 0.85; 0 let a lowering weapon's workspace unfold before the arm came, caught by an Edit Mode test). Snapshot `anchor.sinceOpen`; O1 asserts each timed snapshot's raise and unfold against the eased curves at its own `sinceOpen` (max error 0.008). The wall-clock frames still show 0.2-0.3 s of input latency before the state changes (harness, not the timeline). |
| 12 | Emitter light off | **Done.** `lightIntensity` 0.02 with `lightDay` 0.4: cyan on the strap and the back of the wrist at night (`crops/hand-c3-day-night-x2.png`). Counted by `LightBudget` as before (one unmanaged light, off when stowed). |
| 13 | Frame layer misregistered | **Done.** Corner brackets drawn from the outline's own signed distance on the surface's plane (`frameDepth` 0), following each chamfer, thicker (`frameMarkWidth` 1.1 mm) and shorter (22 mm) (`crops/corner-tr-x4.png`). |
| 14 | No anti-aliasing on the arm | **Not done.** MSAA is the pipeline's setting, shared by the whole camera stack (the player's MSAA option already reaches the arm), and SMAA/FXAA need post-processing, which the PC renderer does not have (finding 2). `overlayAntialiasing` (SMAA in `armGrade` 2) is in place for a renderer with post-processing. Not judged in motion. |
| 15 | 720p lettering soft | **Done.** `supersampleSmall` 2.25 below 1000 px tall: 1292 x 837 at 720p (was 861 x 558). The strip's "3" reads as 3 at 6x (`crops/strip720-x6-nearest.png`); glyphs are still 8.6 px (the shell's sizes). |
| 16 | Inner edge washes the rim | **Done.** `edgeWidth` 0.0025 m, gain `edgeInner` 0.2 (was 0.35 over 0.0083 m), `backingColor` #13292E. |
| 17 | Chamfers too large | **Done.** Per corner `cornerCuts`: top-left 0.0035, top-right 0.009, bottom-right 0.0045 m (was 0.0166 at all three); "Close" and the top-right X are no longer cut (`crops/corner-*.png`). |
| 18 | Per-frame allocation (R1) | **Done.** Static digit array; thumb and digit joints cached in `CollectFingers`. |
| 19 | Clipped elements reported visible (R2) | **Done.** Anchor elements in `ui-layout.json` carry `inView` and `viewBounds` (clipped by a ScrollView viewport or an inline overflow: hidden); `interface_qa.target()` refuses an element whose centre is clipped (pass `scroll=`). Overflow set in USS is not seen (not in `resolvedStyle` in this Unity). |

Check changes besides those above: the FIT/BROWSE and SCHEMATICS clicks fall back to the Anchor bar's Equipment and Craft
entries, which replaced them in the shell; the overlay assertion knows `armGrade` 2; closing also asserts the main
camera's post-processing is back and the workspace camera off.

## Not verified

- Nothing was judged in motion (sway, edge crawl, the opening at full speed), only stills.
- `armGrade` 2's grade and SMAA were never seen working (the renderer has no post-processing); only that the cameras,
  layers and flags were set as designed and the frame did not break.
- The final code's `projectAfterRaise` 0.01 ran natively only through `TUNE_BASE` on `b3`, not as a built default.
- The thumb adduction's look with gloves on; 4K; Larger Text.
- The hand still differs from concept 3 in size and in its hidden thumb; the forearm stays about 1.5 times the device
  (review finding 6, Carl's decision).
