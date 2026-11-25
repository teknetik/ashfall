# Post-processing probe (25 November 2026)

A measurement for Carl, not a change. ARCHITECTURE section 9: `Assets/Settings/PC_Renderer.asset` has
`postProcessData: {fileID: 0}`, and URP sets `postProcessEnabled = data.postProcessData != null`
(`Library/PackageCache/com.unity.render-pipelines.universal@b9a66914c09e/Runtime/UniversalRenderer.cs:318`), so the
player has never run tone mapping, bloom, grading or anti-aliasing. This probe built the game once with the package's
PostProcessData assigned (the value `Mobile_Renderer.asset` already has), captured and timed the same views on both
players, then put the asset back and rebuilt.

**State afterwards.** `PC_Renderer.asset` was copied back from `PC_Renderer.asset.orig` (in this folder).
`git status --short -- unity/AthenHill/Assets/Settings unity/AthenHill/ProjectSettings` prints nothing; no other file
there was rewritten. The working player is build `probe-post-off` (06:17, revision `bca667dff`, the tree as it is);
its captures match the OFF player (`restored.json`: cam_avenue at 13:00 world luminance 91.4 against 91.6 OFF and 31.7
ON) and its log has none of the ON warnings.

## Builds and runs

| | Player | Runs (state folder `~/.local/state/ward-programme/ashfall-interface-20261124/native/`) |
|---|---|---|
| OFF | `integrate-final` (05:00, revision `bca667dff` plus the working tree; nothing in Assets or ProjectSettings changed after it) | `probe-post-off` |
| ON | `probe-post-on` (05:55, the same tree with `postProcessData: {fileID: 11400000, guid: 41439944d30ece34e96484bdb6645b55, type: 2}`; the first attempt was killed by the memory watchdog at 86 s and retried after two minutes) | `probe-post-on`, `probe-post-night` |
| both | a copy-on-write copy of the OFF player beside the ON build, launched alternately (off, on / on, off / off, on) | `probe-post-time` |
| restored | `probe-post-off` (06:17) | `probe-post-verify` |

Every run: the interface fixture with a fifteen-kind pack, Interface Full, the QA High preset (post-processing on,
"Temporal (TAA)", uncapped, 1920 x 1080, OpenGL Core), private display :5. Scripts: `tools/probe_post_native.py`
(captures, timing, Settings panel with real keys), `tools/analyze_probe.py` (sheets, numbers), `tools/specks.py`,
`tools/log_messages.py`. Full frames of the main views are in `frames/off` and `frames/on`; the Settings and night
frames stay in the run folders above.

## What changes to the eye

Sheets, each view OFF (left) beside ON (right) at the same size:
`sheet-1300-review-cameras.png`, `sheet-2030-review-cameras.png`, `sheet-1300-hud-anchor.png`,
`sheet-2030-hud-anchor.png`, `sheet-1300-first-person-weapons.png`, `sheet-2030-first-person-weapons.png`,
`sheet-1300-settings-cam_avenue.png`, `sheet-1300-settings-hud-third.png`, `sheet-2030-night-blotches.png`;
enlarged edges in `crops-antialiasing.png` (numbers in `edges.json`).

1. **Day: much darker, harder, warmer.** The scene volume (`WardDustbowlGrade`: ACES tone mapping, post exposure -0.3,
   contrast +24, bloom, vignette, lift/gamma/gain, white balance, film grain, chromatic aberration) was authored but never
   seen. With it the world in the review cameras falls to about a third of its brightness and every shadow goes black:

   | 13:00, world area clear of the HUD | OFF | ON |
   |---|---|---|
   | mean luminance cam_hill / cam_avenue / cam_gate | 106 / 92 / 105 | 44 / 32 / 44 |
   | 5th percentile (shadows) | 27-33 | 0 |
   | pixels at or below 6 of 255 | 0 % | 25-34 % |
   | 95th percentile (highlights) | 156-163 | 100-113 |
   | mean saturation | 0.38-0.44 | 0.48-0.52 |

   Sky turns deep blue, sandstone orange-brown, shaded faces and walls read as silhouettes (`sheet-1300-hud-anchor.png`,
   the two colonists).
2. **Night: crushed and broken.** 66-83 % of the world goes to black (4-9 % OFF), and bright **yellow blotches** cover
   the sky, walls, ground and the player character's trousers (17 % of the world area in cam_avenue, 1.3 % OFF, by an R,G high /
   B low test). They are in the first frame after the view is set, unchanged 8 s later, unchanged with anti-aliasing Off
   or SMAA, and gone with post-processing off (`sheet-2030-night-blotches.png`, `night.json`): the grade itself makes
   them, not a TAA history. Cause not established; the suspects are colour values outside the grade's range in the
   night lighting (negative or non-finite values meeting the lift/white balance/ACES chain; `tools/specks.py` found no
   isolated black pixels in the OFF frames, so nothing points at NaNs yet).
3. **A weapon drawn grades the frame twice.** The first-person overlay camera keeps the Settings flags (post on), so
   URP grades the stack again at the overlay: at 13:00 the world area's mean luminance goes from 36 (unarmed, ON; 87 OFF)
   to 7 (pistol) and 7 (rifle), the sky from 49 to 1; yellow blotches appear in the day sky (`sheet-1300-first-person-weapons.png`). OFF,
   drawing changes nothing.
4. **The arm is not graded.** With the Anchor open (`armGrade` 1, the default) the arm, device and workspace are drawn
   by the overlay camera after the grade: the forearm skin samples (174, 104, 70) in both builds while the wall behind it
   goes from luminance 9.7 to 1.2. The arm stands out bright against a world that went dark. `armGrade` 2 (the graded
   pass, ARCHITECTURE 3.3) was not tried.
5. **HUD and workspace lettering are untouched**; the HUD and the Anchor surface are drawn after post-processing, so
   their colours are identical pixel for pixel. What changes is what shows through the translucent backings: they go
   near black over the darker world, so lettering contrast holds or rises (vitals WCAG 12.1 to 14.0 at 13:00, needs
   12.3 to 13.5; hotbar 5.5 to 5.2; workspace backpack 9.4 to 9.4; `stats.json`). Everything still reads; the backings
   lose the tinted-glass look they were tuned to.

## Anti-aliasing and the Settings options

Toggled with real keys (Escape, Settings, Video, Apply, Keep), captured at cam_avenue and the third-person HUD at 13:00.

- **OFF player:** post-processing off, anti-aliasing Off and SMAA give identical frames (luminance 91.4-91.6, wall edge
  rise 0.84-0.86 px). The options do nothing.
- **ON player, post-processing off:** back to the OFF look exactly (luminance 91.5, edge 0.85 px).
- **ON, "Temporal (TAA)" (the High preset default): no anti-aliasing at all.** URP refuses TAA on any camera with a
  camera stack (`TemporalAA.cs:363-367`), and the main camera always has the first-person overlay in its stack, even
  while it is disabled. The player logs "Disabling TAA because camera is stacked." (throttled to one line a second;
  654 lines in a 5-minute run). Wall edge rise 0.90 px, staircase 0.55: the same hard steps as OFF.
- **ON, anti-aliasing Off:** 0.87 px, the same.
- **ON, SMAA:** works: rise 1.57 px, peak step 0.75, staircase 0.19 (`crops-antialiasing.png`, sixth and seventh rows).
- The arm, device and workspace (overlay camera, no post, no AA in `armGrade` 1) keep their hard edges in every case.
- MSAA choices were not tried.

## Frame time

Alternating launches of both players, three rounds, 6 s windows, median of the three runs' p50 (`frametime.json`).
GPU time is unavailable on this OpenGL player; the profile's CPU time tracks the frame time.

| View | OFF p50 | ON p50 | Change |
|---|---|---|---|
| cam_hill 13:00 | 15.31 ms (64.8 fps) | 15.67 ms (63.7) | +0.36 ms |
| cam_avenue 13:00 | 13.90 ms (70.0) | 13.55 ms (68.7) | -0.35 ms |
| cam_gate 13:00 | 11.39 ms (87.0) | 12.16 ms (82.0) | +0.77 ms |
| cam_hill 20:30 | 16.19 ms (61.5) | 16.45 ms (60.6) | +0.26 ms |
| cam_avenue 20:30 | 13.73 ms (71.4) | 13.93 ms (70.2) | +0.20 ms |
| cam_gate 20:30 | 11.52 ms (86.0) | 11.75 ms (84.4) | +0.23 ms |
| Anchor open, 13:00 | 19.11 ms (48.5) | 19.37 ms (49.1) | +0.26 ms |

About +0.2 to +0.8 ms in six of seven views, inside this desktop's ±1-1.5 ms drift but consistent in sign. That is
the cost of the stack with TAA refused; SMAA's own cost was not timed. The single-session runs agree (`frametime.json`,
`captureRun*`).

## Errors

No exceptions in either player. The ON player adds warnings: "Disabling TAA because camera is stacked." (above), and
`GaussianDepthOfField`, `BokehDepthOfField` and `PaniniProjection` "not supported or has been stripped from the build
... PostProcessing render passes will not execute". The build stripped those shaders, so depth of field would not draw
even with post-processing on; `ConversationCamera`, `PhotoMode` and `AssemblyCameraRig` use it. Not looked at in frames.

## What would need looking at again if it were switched on for good

1. **Exposure and grade against the lighting.** Everything was lit and judged without tone mapping. Either the volume
   (ACES, exposure -0.3, contrast +24, vignette) or the lighting has to be re-balanced; as it stands a third of a day frame
   is black.
2. **The night lighting passes** (night readability, light budget pools, lamps): crushed to 66-83 % black, and the
   yellow blotches must be found and fixed before anything else.
3. **The view-model camera:** it must not post-process again (the weapon overlay keeps `renderPostProcessing` from
   `GameSettings.ApplyQuality`, which sets it on every camera).
4. **The arm's tint:** `armGrade` 1 leaves the arm ungraded against a graded world; the per-hour tints would need re-tuning
   or `armGrade` 2 judged.
5. **HUD contrast and backings:** lettering still reads, but the translucent backings and the workspace's backlight
   were tuned against the brighter, ungraded world.
6. **Anti-aliasing:** the default "Temporal (TAA)" never runs because of the camera stack; SMAA is the option that works.
   The Settings default and labels would need to say so.
7. **Depth of field** shaders are stripped from the build (conversation camera, photo mode, bench).

## Not verified

GPU frame time (unavailable); SMAA and MSAA cost; `armGrade` 2; the conversation camera, photo mode and bench; 1280 x 720;
Larger Text and Reduced Motion under ON (the HUD is drawn after post-processing, so no change is expected). The Warden
radio line and notices differ slightly in timing between runs; they are game content, not developer lines.
