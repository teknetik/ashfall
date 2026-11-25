# Anchor rig

Built 24 November 2026 for the Ashfall interface programme (ARCHITECTURE.md section 3), then revised the same day after
an independent review (section "Review fixes" below). Code compiles (`unity/tools/compile_check.py`: runtime, Editor,
tests). **Nothing here has been run in Unity or in a player, and no game frame has been looked at.** The shader bodies
were syntax-checked with glslang's HLSL front end against a stub include, and the geometry and shader maths were ported
to numpy and drawn over concept 1 (previews listed at the end).

## Match-reference shot (24 November 2026, evening)

The shot was rebuilt to the owner's paint-overs (concept 3 and 4: proportions and angles only) from the reconciled
measurements in `../evidence/match-reference/SHOT-v2.md`; evidence and frames are in `../evidence/match-reference/shot/`
(README there). In short:

- **Panel (SHOT-v2 PANEL, fixed):** `panelWidth` 870, `surfaceSize` 0.3229 x 0.2091 m (aspect 1.544), so the workspace
  is **870 x 563 units**; texture 1292 x 837 at 1080p and 861 x 558 at 720p (`supersample` 1.5). The shell lays out for
  this. `AnchorSurface.PanelSize()` falls back to 870 x 563.
- **Workspace at a small angle:** `surfaceEuler` (2.5, 9, -1.1): yaw 9 (right edge nearer), the top tipped back 2.5
  degrees, rolled so the middle line is level; 21.6 % of the frame; centre 0.48 m from the eye; tied to the device's light
  edge with `lightInSurface` (0.0416, -0.0261, 0.022), lit from behind as before; the beam cut is smaller (0.28, 0.06).
- **Arm:** shoulder (-0.3635, -0.2099, 0.3104) off screen at the lower left, `wristTarget` (0.0685, -0.1227, 0.5342)
  (0.55 m from the eye, so the device is 0.088 of the frame wide), `elbowPole` (-0.485, 0.366, 0.794). The IK asked the
  forearm for a 143-degree roll in this pose (it was clamped at 90, which turned the device's face up): the forearm now
  takes at most `forearmRollLimit` (70) and the upper arm takes the rest about its own axis (humeral rotation at the
  shoulder, off screen), in up to three passes from the rest pose. Snapshot `arm.rollFirst`, `upperRoll`,
  `forearmRoll`, `faceToEye` (34 degrees).
- **Hand (new controls, written after the solve):** `handPitch` (flexion +), `handYaw` (radial +), `handRoll` (back of
  the hand toward the thumb +), each clamped to a natural range (pitch -25..70, no hyperextension; yaw -35..20; roll
  -30..30), applied in the forearm's anatomical frame built from the measured dorsal direction and the thumb's actual
  side. Per-finger curl `fingerCurls` (index, middle, ring, little) and `thumbCurl`; `fingersTogether` draws the
  fingers' first joints in toward the middle finger in the palm's plane. The clone's finger rest was the pistol rig's
  support grip (31-37 degrees of curl per finger), so a relaxed curl on it still read as a fist: with
  `fingerRestStraight` the fingers are first straightened (each joint lined up with the bone before it by the shortest
  arc, which keeps the +X curl axis); snapshot `lattice.wrist.fingerStraightened`. Settled on frames: pitch 8, yaw 5,
  roll -30, curls 14/20/26/32, thumb 8.
- **Light:** the fan lands on the drawn lower outline from u 0.03 to 0.28 (`beamFoot`), the cut from end to end; it is
  two additive sheets (to the edge and to a strip `beamReach` up the back) with soft sides (`beamSoftness` 0.22), broad
  soft streaks (`beamRays` 7, `beamStreaks` 0.35) and no thin hard rays; hottest at the device, fading toward its right
  end; drawn before the surface as before.
- Look values in metres were multiplied by 1.38 for the farther surface (`cornerCut`, `edgeWidth`, `frameCornerLength`,
  `backdropGridStep`, `backdropDepth`, `frameDepth`, `cutGlowWidth`, `beamReach`); `emitterGlowSize` 0.027; `cutGlow` 0.3.
- Retired: `fingerCurl` (replaced by `fingerCurls`). `ArmChain.Pose` takes `upperRoll` and returns `rollNeeded`.

Sections below that give the first composition's numbers (concept 1's pose, 870 x 659 automatic, the 0.352 x 0.112 cut)
describe the earlier state; the values above and `AnchorTuning.cs` are current.

## Arm proportions, hand and daylight fan (25 November 2026, task `a3-shot`)

The lead's decisions after verify-0 (`../evidence/match-reference/final/reports/verify-0.md`); evidence, frames and the
item-by-item record are in `../evidence/match-reference/final/a3-shot/README.md`. What changed in the rig:

- **The forearm's width was not twist.** New QA read-out `lattice.wrist.sections` (only while `qaSections` is set: it
  bakes the arms mesh in every snapshot frame): the held forearm's skin baked in its
  pose, its extent across (radial), back to palm (dorsal) and on screen at ten stations from the elbow to the wrist. With
  the forearm's roll at 0, 30 and 90 degrees the wrist half is identical (radial 106, 93, 83, 78 mm at 0.55-0.85) and the
  mesh tapers from 135 mm at the elbow to 78 mm near the wrist; the roll only changes the elbow end (at 90 it collapses
  it to 94 mm, the candy-wrapper of a rig without twist bones). The verifier's "widens toward the wrist" was the old
  70-degree roll narrowing the elbow end. The forearm is simply the hero body's heavy forearm.
- **`armScale` (0.75):** the first-person clone is solved at its own size, then scaled uniformly about the wrist
  (`HoldDevicePlace`). The Anchor device's mount is counter-scaled (`MountAnchor(..., armScale)`), so it keeps its size,
  and the arm is moved under it so its light edge stays where the unscaled bare arm puts it (this also does the armour
  fit's lift, which `fitHoldsLight` did before). Gloves and arm guards are skinned to the clone and follow. The body
  seen in third person is not touched. Settable with `dev.anchor.set armScale`.
- **`strapFit` (0.8) and `strapBlend`:** the held device's meshes are replaced by copies whose vertices below the
  module's underside are scaled across the forearm by armScale x strapFit (`StrapPoint`, eased in over 6 mm), so the
  strap closes round the thinner wrist and its hand-side ring no longer stands proud; the module keeps its shape. The
  other devices (body, weapon rigs) keep the shared mesh.
- **`rigEuler` (0, 0, -35):** the clone's body turned about the left shoulder before the solve. Scaling about the wrist
  brings the whole clone nearer, and below 0.8 its right shoulder showed at the bottom of the frame.
- **Hand:** new `fingerJointShares` (1, 0.9, 0.5) and `thumbJointShares` (1, 0.8, 0.6) split each curl over the three
  joints (the old fixed split 1, 1.25, 0.8 put the bend in the middle joint: a fist, or a pointing index). Pose tuned
  beside concept 3 over runs rig-t1 to t6: `handRoll` -36, `handPitch` -14 (a little extension), `fingerCurls`
  16/21/28/35, `fingersTogether` 0.1, thumb 5 with `thumbAdduct` 5 and `thumbOppose` -25 (the thumb out on the near side
  under the fingers). Snapshot `thumbTipViewport`, `fingertipsViewport`.
- **Daylight fan:** `beamVeil` 0.4 (by day the fan also veils 0.4 x its strength of what lies behind it: the beam pass is
  now premultiplied, `Blend One OneMinusSrcAlpha`, with alpha 0 at night and for the glow, so night is unchanged),
  `beamFadeDay` 0.5 (slower falloff in daylight), `beamDay` 1.3. Snapshot `anchor.beamFade`, `anchor.beamVeil`.
- **Opening latency:** `AnchorController.Latency` (snapshot `anchor.latency`): the Tab press's input-event time, the
  frame that read it, the hosting inside SetState, and the first frames drawn with the arm, the light and the surface,
  all on the game's own clock (`Time.realtimeSinceStartupAsDouble`, frame numbers).
- **Vertex cover read-out fixed:** the skinned meshes were baked unscaled (`BakeMesh(..., true)`) and taken to the world
  through `TRS(position, rotation, 1)`, which dropped the clone's 0.9585 scale; now `localToWorldMatrix`. The read-out
  then agrees with the pixel test (`lossyScale` is reported per part).

## Review-2 refinement (25 November 2026, task `refine-rig`)

The two independent reviews of the shot (`../evidence/match-reference/review-2/shot-review.md`, `code-review.md`) were
applied in the game; evidence, frames and a finding-by-finding record are in `../evidence/match-reference/final/shot/`.
What changed in the rig:

- **Hand.** New `thumbAdduct` (the thumb's first bone turned toward the index's direction, never past it) and
  `thumbOppose` (about the index's direction, toward the palm or the back); `handRoll` may go to -45. Tuned on frames
  beside concept 3: roll -42 (the back of the hand up, so the relaxed fingers are seen curling down in profile; with roll
  0 the curl goes away from the eye and reads as a fist seen from the knuckles; -42 also keeps the hand's top under the
  light edge), yaw 0, pitch 2, curls 16/26/35/39, thumb 15 with adduction 40 and opposition 8, `fingersTogether` 0.35
  (1.0 fused the finger meshes). Digit joints are cached when the fingers are collected (no name scans or allocations per
  frame).
- **Elbow.** `forearmRollLimit` 30 (was 70): the rig has no forearm twist bones, so the forearm's roll twisted the skin at
  the elbow into an S-shaped crease; the upper arm takes the rest.
- **The arm's light (finding 2).** The PC renderer (`Assets/Settings/PC_Renderer.asset`) has **no PostProcessData**, so
  URP runs no post-processing on any camera in the player: there is no scene grade for the arm to miss. Verified on frames:
  with the main camera's post-processing moved to the overlay (`armGrade` 2, implemented: a second overlay camera draws
  the workspace on `panelLayer` 30 after it) the frames were identical to `armGrade` 0. The arm's mismatch is its light:
  seen from behind against a high sun it is mostly in its own shade. `armGrade` 1 (default) multiplies the base colour of
  the arm, its armour copies and the device by `armTintDay` (1.45, 1.22, 1.05) to `armTintNight` (0.66, 0.64, 0.70) by
  the ambient (the backing's input), through property blocks. Mode 2 stays for a renderer with post-processing.
- **Beam.** Less red in `beamColor` (#2CC8E6), `beamDay` (1.1 of `beamIntensity` in full daylight), `beamFade` (falloff
  from the light edge), `beamSource` (0.45, was a fixed 1.6 hot spot), `beamGrid` (0.6, a faint grid), softer sides
  (`beamSoftness` 0.26, eased twice), a smaller pale core in the glow.
- **Workspace look.** Per-corner chamfers `cornerCuts` (top-left 0.0035, top-right 0.009, bottom-right 0.0045 m; was
  0.0166 at all three); corner brackets drawn from the outline's own signed distance on the surface's plane
  (`frameDepth` 0, `frameCornerLength` 0.022, `frameMarkWidth`, `frameMarkInset`), following the chamfer; inner edge light
  `edgeWidth` 0.0025 m with gain `edgeInner` 0.2; `backingColor` #13292E.
- **Light.** `lightIntensity` 0.02 with `lightDay` 0.4 (a little cyan on the strap and the back of the wrist at night).
- **Timing.** `projectAfterRaise` 0.01: the unfold starts about 0.09 s after the raise begins and is done by about
  0.35 s (ARCHITECTURE 3.4); it was held back to about 0.45 s. Above 0 so a drawn weapon still lowers before anything
  projects. Snapshot `anchor.sinceOpen` (seconds since the Anchor was wanted, on the timeline's clock).
- **720p.** `supersampleSmall` 2.25 below 1000 px tall (the 1080p texture, 1292 x 837).
- **QA.** `qaArmFlat` (the held arm, armour copies and device in one flat unlit colour, shader `AnchorFlat`) and
  `qaHideHud` (the HUD document at opacity 0) for exact arm masks at any hour and behind the hotbar; snapshot
  `anchor.grade`, `anchor.hour`, `anchor.ambient`, `anchor.beamLevel`, `lattice.wrist.armTint`, `armFlat`,
  `thumbViewport`, `indexViewport`; `ui-layout.json` Anchor elements carry `inView` and `viewBounds` (clipped by a scroll
  viewport), and `interface_qa.target()` refuses a clipped element.

## What it does

When the state becomes a personal application (`CityState` Inventory, Journal, Map, Slate or Lattice), `CityHud`
asks the Anchor to host the HUD's `modal` element in a second UI Toolkit panel that renders into a texture. The left
forearm comes up (a clone of the pistol view model's arms rig, posed in lens space), the wrist device projects, and the
texture appears on a tilted surface above the wrist, drawn by the existing first-person overlay camera (layer 9,
`View model camera`) with exact pointer input. When the state leaves the personal applications the modal goes back to
the HUD at once, the projection collapses (showing the texture's last frame) and the arm lowers. In third person the
camera pushes in to the eye first and pulls back only after the picture has stowed.

`GameSession.SetState` is unchanged and instant; the picture catches up on unscaled time:

| Step | Normal | Reduced Motion |
| --- | --- | --- |
| Third-person push-in | 0.25 s; the arm, the unfold and the pointer wait until it has gone `pushArmThreshold` (0.85, about 0.21 s) | cut |
| Arm raise | 0.22 s, once the arm is free | cut |
| Unfold | 0.26 s, from 0.08 s after the projection may start | 0.08 s fade |
| Pointer accepted | from 0.18 s after the projection may start | as soon as it has started |
| App switch pulse | 0.12 s (content brightness) | cut |
| Retract | collapse 0.12 s, arm 0.18 s | cut |
| Third-person pull-back | 0.25 s, only after the arm and the surface are gone | cut |

"Arm free": first person, no weapon view model visible (a drawn weapon lowers over its own 0.28 / 0.35 s first);
third person, the push-in has passed `pushArmThreshold`. In first person the projection starts at once and does not
wait for the arm. In third person nothing of the Anchor is drawn until the camera is at the eye, and the camera stays at
the eye until nothing of it is drawn, so the first-person arm and the surface never float over a third-person view of
the colonist.

## Files

New (`A` = `unity/AthenHill/Assets/AthenHill`):

| File | Role |
| --- | --- |
| `A/Scripts/Interface/Anchor/AnchorController.cs` | MonoBehaviour on the GameSession object (order 630), created by `CityHud.Start`. Timeline, push-in, hosting entry point, background-click hold, overlay camera ownership, surface pose with lag, backing opacity, logical panel size, texture release, pointer mapping, QA projection. `AnchorController.Current`. |
| `.../AnchorTimeline.cs` | Pure timeline (`Raise01`, `Unfold01`, `Switch01`, `PointerAccepted`, `Phase`: Stowed, Raising, Projecting, Open, Retracting; `Step` with a `projectionFree` flag) and `StepPush`. |
| `.../AnchorGeometry.cs` | Pure surface geometry: lens pose, corners, ray to UV, UV/panel/texture conversions, outline distance, texture sizing, logical width, quad-rectangle overlap. |
| `.../AnchorSurface.cs` | The second panel: cloned PanelSettings (sorting order 10), render texture and a 16 x 16 idle target, UIDocument `Anchor workspace`, `#anchor-host`, `Host`/`Unhost` of the modal, style sheet copy, layout class mirroring, keyboard focus recovery. |
| `.../AnchorProjection.cs` | Surface, backdrop and frame quads, beam pyramid, emitter glow, emitter point light. |
| `.../AnchorTuning.cs`, `AnchorTuningAsset.cs` | Every tunable number; optional asset at `Resources/Interface/AnchorTuning`. |
| `.../AnchorQa.cs` | Snapshot block, the Anchor half of `ui-layout.json` and of `pointer.json`. |
| `.../AnchorDevCommands.cs` | `dev.anchor.set`, `dev.anchor.dump` (development players only). |
| `A/Resources/Interface/Shaders/AnchorHologram.shader` | `Ashfall/Anchor Hologram`: surface (`_Mode` 0) and frame layer (`_Mode` 1). |
| `A/Resources/Interface/Shaders/AnchorBackdrop.shader` | `Ashfall/Anchor Backdrop`: perspective grid. |
| `A/Resources/Interface/Shaders/AnchorBeam.shader` | `Ashfall/Anchor Beam`: beam (`_Mode` 0) and emitter glow (`_Mode` 1). |
| `A/Resources/Interface/AnchorHost.uss` | `#anchor-host` and `#modal.anchor-hosted`: fills the workspace, clears the modal's own plate, pads the bottom clear of the beam cut. |
| `A/Tests/Editor/AnchorTests.cs` | Timeline (including the third-person wait), pose against concept 1, ray/panel round trip, outline, texture size, logical width, quad overlap, tuning setter, shaders and USS load. |

Where the shaders and the host style sheet live: the task that created this package placed them under
`A/Resources/Interface/` ("keep shaders under Resources so they ship; load them with Resources.Load<Shader>").
ARCHITECTURE section 8 gives `Resources/Interface/*` to the Design kit and `Shaders/Interface/*` to the Anchor rig, and
section 3.1 wants shaders referenced from an asset under Resources. Moving them now would need that asset (a material
or ScriptableObject with shader references), which only Unity can write (its references are GUIDs from `.meta` files that
do not exist yet); until the installer makes one, moved shaders would not ship. So they stay, these four files belong to
the Anchor rig, and the installer may move them behind a Resources asset later (change the three paths in
`AnchorProjection` and the one in `AnchorSurface`).

Changed:

| File | Change |
| --- | --- |
| `A/Scripts/Combat/LatticeWristVisuals.cs` | Held pose from `AnchorController.Raise01`; rest pose reset (from bind poses) before every solve; relaxed finger curl after it; glove and arm-guard copies on the clone driven from the worn pieces; `Emitter`; `Resources/Anchor/AnchorDevice` when present; body device goes shadow-only when the body is hidden (it was switched off in first person). `CheckWeight`, `ThirdPersonRevealOpacity`, `BeginCheck`, `CancelCheck`, `FinishShellReveal` removed. Snapshot keys kept, keys added. |
| `A/Scripts/Combat/FirstPersonViewModel.cs` | `wristCheck` removed; `OverlayWanted()` asks `AnchorController.OverlayWantedOn(overlayCamera)`. |
| `A/Scripts/FollowCamera.cs` | `AnchorController.ComposeCamera` after the conversation compose; body hidden by the 0.65 m rule measured from the eye while pushed. |
| `A/Scripts/Camera/CinematicCamera.cs` | `AnchorEngaged`, part of `UnderControl` (no shake). |
| `A/Scripts/CityHud.cs` | Components added with `TryGetComponent`; hosting at the top of `Refresh`; `Find`/`Find<T>` lookups that also search the hosted modal (used by `Show`, `Text`, close, scroll, focus); shade hidden while hosted; modal held (no drag) while hosted, the hold shared with the dialogue lower third; focus, `AppKeyboardBusy`, `LockKeyOwned` read the modal's panel; `GuardNavigation`/`GuardPlay` also on `#anchor-host`; pointer-over-interface includes the surface; HUD groups under the projected surface hidden while it is shown (`UpdateAnchorOcclusion`); `PackPanel` constructed with the modal as its root; state edges call `anchor.OnStateChanged`; `hud.anchorHidden` in the QA state. |
| `A/Scripts/NativeQa.cs`, `A/Scripts/DevBridgeCommands.cs` | QA hooks (below). |
| `A/Tests/Editor/LatticeWristVisualTests.cs` | Glance tests replaced by held-pose tests. |
| `A/Scripts/LatticeShell.cs` | Program drag-and-drop callbacks registered on the modal instead of the document root. **Outside this package; smallest change.** |
| `A/Scripts/Map/WorldMapPanel.cs`, `A/Scripts/Slate/SlatePanel.cs` | `SetText` also searches the modal. **Outside this package; one line each.** |
| `unity/tools/check_draggable_ui.py` | The modal drag is checked in Paused only; Inventory and Journal now show the modal on the workspace, where it is held. **Outside this package; one line and a comment.** |

## Hosting: what other code must know

- While a personal application is open, `#modal` is **not** under the HUD document's root. `root.Q("…")` from the HUD
  root does not find modal content then. Search the modal itself (`modal.Q`), or hold the element from construction.
- `PackPanel` (and so `CharacterLoadoutPanel` and `ItemDetailsView`) is now constructed with the **modal** as its root,
  so its lookups, `panel.Pick`, drag labels, focus controller and root-level pointer callbacks follow the modal into
  whichever panel it is in. Everything it looks up lives inside the modal (checked against `CityHUD.uxml`).
- Style sheets: on every hosting the workspace root receives the style sheets of the HUD root and of every ancestor of
  the modal (so sheets added at runtime by LatticeShell, the map and the Slate come along), plus `AnchorHost.uss`.
  `:root` rules apply to the workspace root.
- Classes on `#anchor-host`: `anchor-workspace` (always, for the shell package's workspace rules), `compact` (always:
  the HUD sets it on a root narrower than 1780 units, and the workspace always is), and `small-window` and
  `lattice-large-text` mirrored from the HUD root every frame (`small-window` is CityHud's Screen rule, under 1500 x 900
  pixels). The HUD-sheet rules that start with `.compact` or `.small-window` therefore apply to the hosted modal.
- **Logical size.** `panelWidth` 0 (the default) sizes the workspace so one of its units is drawn as large as one HUD
  unit: the surface's projected width in pixels divided by the HUD's pixels per unit (CityPanel scales with the screen
  size from 1920 x 1080). With the concept pose at 50 degrees that is about **870 x 659 units** at 1080p and at 720p
  (870 px and 580 px on screen), so 12 px text stays 12 px at 1080p. A positive `panelWidth` fixes it. The applications
  laid out for the 1920-wide desktop do not fit in 870 x 659 (`#inventory-content` is 690 tall, `.pack-col` 450 wide,
  `.you-col` at least 470): they overflow until the "Anchor shell and inventory" package restyles them for the
  workspace. That package should agree this unit-to-pixel ratio and judge it on 1080p and 720p frames.
- The modal is held by `HudWindowLayout.Hold` while hosted: no drag, offset zero, saved screen placement untouched.
  The hold is one flag with two owners in CityHud (hosting and the dialogue lower third); each passes both conditions.
- **Keyboard focus.** Keys reach a runtime panel only while the EventSystem has it selected (ugui `PanelEventHandler`).
  Focusing a hosted element selects the workspace. Two things could take that away while hosted, and both are handled:
  - a click off the surface is a background click, and the scene's `InputSystemUIInputModule` has
    `deselectOnBackgroundClick` on (AthenHill.unity), which would deselect and blur the workspace. The controller turns
    it off while the modal is hosted and puts the saved value back afterwards;
  - a click that lands on a pickable HUD element (labels in Field Notes or the log, or anywhere before the pointer is
    accepted) selects the HUD panel, whose selection blurs the workspace (`PanelEventHandler.OnDeselect`,
    ugui `PanelEventHandler.cs:110-113`). `AnchorSurface.Tick` notices that the workspace lost focus to nothing while
    the EventSystem's selection moved off the workspace's object, and gives focus back to the element that had it on
    the next frame. A blur inside the workspace (code calling `Blur`, a click on something that takes no focus) keeps
    the selection on the workspace and is left alone, as before.
- `GuardNavigation` (Tab cycles the modal's own `UiNavigation.TabStops`) and `GuardPlay` are registered on
  `#anchor-host` as well as on the HUD root; the host is in no panel while not hosted, so nothing runs twice.
- **HUD over the surface.** The HUD panel draws after the cameras, so HUD groups over the projected surface would sit
  on it. While the surface is shown, `CityHud.UpdateAnchorOcclusion` hides (inline `visibility: hidden`) every HUD group
  whose box overlaps the projected quad (a separating-axis test against `ViewportCorners`, not the quad's bounding box)
  and gives each back when it no longer does; adaptive groups get their own opacity back from `UpdatePanels` on the
  next frame. With the concept pose that should be Field Notes and the buttons under it (not seen on a frame). This is a
  stopgap for the Ocular HUD package's Device state, which should replace it.

## Pointer convention (established from Unity's own code in this project's package cache)

`PanelSettings.SetScreenToPanelSpaceFunction` receives the pointer in **window pixels with a top-left origin** (the
UI Toolkit screen convention; `PanelRaycaster` flips the EventSystem's bottom-left position before calling the panel)
and returns **render-texture pixels with a top-left origin**; the panel divides by its own scale. **NaN, NaN** means
"not over this panel". Sources: `Library/PackageCache/com.unity.dt.app-ui@…/Runtime/Core/WorldSpaceUIDocument.cs:60-88`
(flips `y` for `ScreenPointToRay`, returns `textureCoord` with `1 - v` times the texture size, NaN when missed) and
`com.unity.ugui@…/Runtime/UGUI/EventSystem/UIElements/PanelRaycaster.cs:74-98` (flip, then `TryPick` through the panel).
The EventSystem sorts raycast results by `sortOrderPriority` (= panel sorting order) first (`EventSystem.cs:240-244`),
so the workspace (10) wins over the HUD (0) where the pointer is on the surface.

The Anchor's function intersects a ray from the overlay camera through the pointer with the surface's plane. Before
the pointer is accepted, or when the plane is behind the camera, it returns NaN. A point on the plane but off the
surface is returned as is: the panel treats it as outside (its own rectangle test), and a captured drag keeps a usable
position. Surface UV has v up (the quad's UVs); panel space and texture pixels have y down.

## Rendering

- Texture: ARGB32 sRGB, 24-bit depth with stencil, mip maps (auto), trilinear, anisotropic 8, cleared to transparent;
  sized from the surface's projected size times `supersample` (1.5), kept at the panel's aspect, made again when the
  window size changes. About 1305 x 989 at 1080p. **Released** when the collapse has finished (Stowed) and made again on
  the next opening, before the modal is hosted; not kept for the session (about 8 MB at 1080p, 30 MB at 4K).
- While not hosted the settings point at a 16 x 16 idle target with colour and depth clears off, never at no texture:
  a panel with no target texture is a screen overlay, and one left behind (UI Toolkit disposes empty panels later)
  would otherwise clear the game frame.
- Sampling: the content is read with a mip bias of `-log2(supersample)` (`_ContentBias`), so the trilinear filter does
  not blend in mip 1 for the 1.5 texels per pixel; the mips are kept for the glow read at `glowMip`.
- Overlay camera while shown: field of view copied from the main camera (as FirstPersonViewModel does) and enabled
  through `FirstPersonViewModel`'s per-frame switch. Post-processing off and anti-aliasing none, re-asserted every frame,
  **only while no weapon view model is drawn on it**: a weapon still lowering (or drawing back in during the collapse)
  keeps the overlay's own flags, so it never changes grade mid-motion. The cost: for the rest of a lowering (up to about
  0.27 s of the rifle's 0.35 s) the opening surface is drawn with the weapon's flags. Restored when the weapon takes the
  camera or the Anchor stows. Whether those flags are actually on in a player is not measured (ARCHITECTURE section 9).
- Draw order (render queues, since the composition pass of 24 Nov 2026): **beam 2998, emitter glow 2999**, backdrop
  3000, surface 3001, frame 3003. The workspace is lit from behind (owner: "It projects from the back not the front"):
  the light edge lies 2.2 cm behind the surface's plane, so the cone meets the back of the surface, and the surface is
  drawn over it. The content covers the rays; they are seen directly only in the gap between the device and the cut
  edge, and through the backing as a soft glow (16 % by day, 32 % at night). Nothing fades the rays where they cross
  content: the surface's own premultiplied alpha does it. A narrow landing light (`cutGlow`, at most `cutGlowWidth`
  = 3 mm) runs along the cut edge on the front, inside the band the layout keeps empty. The arm and the device are opaque
  on the same camera and occlude the beam by depth (LEqual, no depth write).
- **Pose rule (composition pass).** The surface is placed from the device's light edge every frame (order 630, after
  the arm at 620): L = the `BeamEdge` on the held device (or `lightFallback` in lens space when the arm is not shown or
  `followLight` is off); R = lens rotation (lagged by `surfaceLag`) times `surfaceEuler`; virtual bottom-left corner
  C = L - R `lightInSurface`; centre C + R (w/2, h/2, 0). Only the rotation lags, pivoting on L, so arm sway, the armour
  fit and turns cannot pull the corner off the device. `BeamEdge`: a child of that name on the device model wins;
  otherwise one is made on the upper rim, on the cyan light bar (`AnchorGlowCyan` sub-mesh: outer edge across, top,
  middle along; its length is the light edge's length) or at the tuned `beamEdge`, on whichever side is higher in the
  view. The projection waits until the arm is `projectAfterRaise` (0.85) raised (not under Reduced Motion); the cone
  grows out of the light over the first `beamLead` (0.35) of the unfold, and the surface reveal starts once the cone has
  gone 60 % of the way, from the point where the eye's ray through the light meets the plane (about UV (0.165, -0.045)).
- Backing opacity: `lerp(backingNight, backingDay, sunVisibility x (1 - player inside))` from `CityTimeOfDay` and every
  `InteriorLighting.PlayerInside`.
- Emitter light: point light on layer 9 (only the overlay camera sees it), no shadows, rendering layer bit
  `lightRenderingLayer` (5), which is added to every renderer of the held arm clone; switched off (not dimmed) when the
  beam is off. `LightBudget` counts it as an unmanaged light while it is on.
- Stowed: the workspace UIDocument's GameObject is inactive (no panel tree, no drawing), the projection root is
  inactive (no renderers, no light), the overlay camera is off unless a weapon wants it, the texture is released.

## Device contract (for the device work)

- `Resources/Anchor/AnchorDevice` (prefab or model) replaces `Resources/Lattice/WristProcessor` everywhere it is
  mounted (body, both weapon rigs, the held arm). Model axes: +Y to the back of the forearm, +Z toward the fingers.
- A child named exactly `Emitter` marks where the beam leaves. Without it an `Emitter` is made at `emitterOffset`.
- Mount data: a JSON TextAsset at `Resources/Anchor/AnchorDeviceAttach` with any of
  `{"wristFraction": 0.79, "offset": [x, y, z], "euler": [x, y, z], "scale": 1}` (device model space, metres and
  degrees). `device/attach.json` in this folder is not read at runtime; copy it there in that shape.
- `Fit` (strap scale, housing lift by worn armour) looks up `Wrist strap` and `Controller housing` and does nothing on a
  model without them.

## QA hooks

- `NativeQa` takes the HUD document from `CityHud` explicitly.
- `snapshot.json` key `anchor`: `phase`, `raise`, `unfold`, `push`, `switchPulse`, `pointerAccepted`, `visible`,
  `available`, `modalHosted`, `surfaceShown`, `textureSize`, `panelSize`, `corners` (viewport x, y, depth: top-left,
  top-right, bottom-right, bottom-left), `emitter` (viewport), `overlay {enabled, postProcessing, antialiasing,
  fieldOfView, ownedByAnchor}`, `engaged`, `tuningRevision`. `session.focused` reads the workspace's focus while
  hosted. `hud.anchorHidden` lists the HUD groups hidden under the surface. Composition pass: `light`, `lightLens`
  and `anchor.composition` {`light` (viewport), `lightLens`, `followLight`, `lightFollowed`, `lightOnDevice`,
  `lightInSurface` (measured R^T (L - C)), `lightInSurfaceTuned`, `lightBehind`, `cornersLens`, `cornerDistance`,
  `cutEnds`, `cutEndsLens`, `virtualCornerLens`, `outline` (viewport: TL, TR, BR, cut lower end, cut upper end),
  `footprint`, `coneFar`, `coneGrowth`, `surfaceReveal`, `revealRadius`, `beamWeight`, `beamDrawn`, `unfoldShown`,
  `unfoldHold`, `unfoldOrigin`, `surfaceSize`, `beamCut`}. `lattice.wrist` adds `beamEdge`, `beamEdgeMade`,
  `beamEdgeLocal`, `beamEdgeLength`, `beamEdgeViewport`, `faceViewport`, `bar`, `glass` and, under `arm`, `beamEdge`,
  `face`, `elbowViewport`, `wristViewport`, `knucklesViewport`; its `cover` read-out now tests against the outline
  (the quad less the cut).
- `lattice.wrist` keeps every key; `blend` is now the held raise (0..1, stays up while open), `active` is "raised at
  all", `firstPerson` is "held arm shown" (also true in third person once pushed in). Added: `held`, `bodyPosed`,
  `bodyShadowOnly`, `device`, `anchorDevice`, `emitter`, `emitterViewport`, `fingers`, `armourCopies`,
  `armourCopiesShown`, `restBones`.
- `ui-layout.json`: elements of the workspace panel follow the HUD's, each with `"panel": "anchor"`, `bounds` in the
  workspace's panel units, `screen` `[x, y, w, h]` (window pixels, top-left origin, bounding box of the projected
  rectangle) and `screenCenter` `[x, y]` (exact projected centre: click here). `visible` also requires the surface to
  be shown **and the pointer accepted** (in the first 0.18 s of an opening clicks still fall through to the HUD).
  `focused` and `modalTabStops` follow the modal wherever it is.
- `pointer.json` key `anchor`: `hosted`, `pointerAccepted`, `onSurface`, `panelX`, `panelY` (workspace units) and
  `picked`/`pickedType` (the workspace element under the pointer). The top-level `picked` is still the HUD panel's;
  where `anchor.picked` is set, the workspace wins the click.
- `dev.anchor.set {"key": "surfaceEuler", "value": [-4, 9, -3.5]}`; numbers for float/int/bool (0/1), arrays of 2, 3 or
  3-4 for Vector2, Vector3 and Color. `dev.anchor.dump` writes `anchor-tuning.json` into the QA folder. No Dev notice.

## Tuning keys

Surface: `surfaceEuler`, `surfaceSize`, `lightInSurface`, `followLight`, `lightFallback`, `openEaseDegrees`,
`surfaceLag`, `panelWidth` (870 fixed; 0 = automatic), `cornerCut`, `beamCut`, `unfoldHold` (QA: -1 off, 0-1 holds the
unfold). Arm: `shoulder`, `wristTarget`, `wristLow`, `elbowPole`, `rightArmAway`, `fingerCurls` (Vector4: index,
middle, ring, little; dev.anchor.set takes four numbers), `thumbCurl`, `fingerRestStraight`, `fingersTogether`,
`handPitch`, `handYaw`, `handRoll`, `handStraighten`, `dorsalUp`, `forearmRollLimit`, `handBend`, `fingerJointShares`,
`thumbJointShares`, `thumbAdduct`, `thumbOppose`, `armScale`, `strapFit`, `strapBlend`, `rigEuler`. Device:
`deviceWristFraction`, `deviceOffset`, `deviceEuler`, `deviceScale`, `emitterOffset`, `beamEdge`, `beamEdgeFromBar`.
Timing: `raiseSeconds`, `unfoldDelay`, `unfoldSeconds`, `pointerSeconds`, `switchSeconds`, `retractSeconds`,
`collapseSeconds`, `reducedFadeSeconds`, `pushSeconds`, `pushArmThreshold`, `projectAfterRaise`. Texture: `supersample`,
`maxTextureSize`, `minTextureWidth`, `flipTextureV`, `contentPremultiplied`. Look: `backingColor`, `backingDay`,
`backingNight`, `edgeColor`, `edgeCore`, `edgeWidth`, `edgeIntensity`, `glowStrength`, `glowMip`, `shimmer`,
`contentGain`. Layers: `backdropDepth`, `backdropScale`, `backdropGridStep`, `backdropIntensity`, `gridColor`,
`frameDepth`, `frameIntensity`, `frameCornerLength`. Beam: `beamFoot`, `beamReach`, `beamIntensity`, `beamRays`,
`beamSoftness`, `beamStreaks`, `beamColor`, `beamFill`, `emitterGlowSize`, `emitterWidth`, `beamLead`, `cutGlow`,
`cutGlowWidth`, `beamDay`, `beamFade`, `beamFadeDay`, `beamVeil`, `beamSource`, `beamGrid`. Light: `lightColor`, `lightIntensity`, `lightRange`, `lightRenderingLayer`. Retired by the composition
pass: `surfaceCenter` (the position comes from the light), `unfoldOrigin` (computed), `beamWidth` (`beamReach`); by the
match pass: `fingerCurl` (`fingerCurls`).

The values tuned in the composition pass, and the acceptance tests that hold them, are in
`../evidence/anchor-composition/README.md`.

Starting values: the surface is concept-1-spec 3.3 A (flat rectangle at 50 degrees: centre (0.196, 0.056, 0.586),
0.414 x 0.314 m, `Quaternion.Euler(-3.9, 8.6, -3.7)` on a quad facing its local -z); its corners reproject onto
concept 1's panel within 0.025 of the frame (the worst corner is 0.024; `AnchorTests` asserts 0.025). The beam cut is
concept 1's (0.352, 0.112). The wrist target is concept 1's wrist joint (0.589, 0.744 from the top) at 0.34 m; the
shoulder (-0.23, -0.30, 0.05) leaves the elbow bent about 48 degrees. All of these need judging on game frames.

## Review fixes (24 Nov 2026)

1. Components are added with `TryGetComponent` (the `GetComponent ?? AddComponent` form never added anything in Editor
   Play mode, where a missing component is a fake-null object, and the HUD's `Start` threw).
2. Keyboard focus after hosting: background clicks no longer deselect the workspace; a deselect through the HUD panel
   is undone on the next frame; Tab cycling and the play guard also run in the workspace panel.
3. Third person is symmetric: the projection waits for the push-in, and the camera stays at the eye until the picture
   has stowed.
4. Workspace size: automatic logical width (one unit per HUD unit on screen, about 870 x 659), `compact` always on,
   `small-window` and `lattice-large-text` mirrored every frame, `anchor-workspace` for the shell package. The 1920-wide
   applications still overflow until they are restyled (see Hosting).
5. QA: `pointer.json` has the workspace pick; Anchor elements are `visible` only once the pointer is accepted;
   `check_draggable_ui.py` no longer drags the modal in Inventory and Journal.
6. Unhost points the settings at a 16 x 16 idle target with clears off instead of at no texture.
7. Content sampled with a negative mip bias so text keeps the supersample's sharpness.
8. The beam draws after the surface.
9. HUD groups under the projected surface are hidden while it is shown.
10. The overlay camera's flags are taken only once no weapon is drawn on it.
11. Shader location: kept, with the reason above.
12. The modal hold passes both of its owners' conditions.
13. The panel texture is released after the collapse; this README and the test agree on 0.025.

## Not verified (assumptions about Unity that have not been run)

- That a `PanelSettings` with `targetTexture` sizes `ScaleWithScreenSize` from the texture, not the window. The code
  maps through the panel's actual laid-out size, so input and QA stay right either way; only text size would differ.
- That the screen-to-panel function's return is divided by the panel scale (from App UI's use, not the docs).
- That disabling the workspace UIDocument stops all drawing of that panel and that re-enabling it is cheap enough on
  every open (it may create a new panel each time: a possible hitch on open, not measured). Releasing the texture after
  each collapse adds a render texture allocation to every opening.
- That moving `#modal` between panels keeps every inline style, callback, scheduled item and manipulator working, and
  what re-styling the whole subtree costs per open and close.
- That the render texture's mips are generated after UI Toolkit draws into it (`autoGenerateMips`); without mips the
  glow (low mip) is just a blur-free copy.
- That UI Toolkit writes premultiplied colour into a transparent target (`contentPremultiplied`; if colours look dark
  at soft edges, set it to 0), and that the texture is upright on OpenGL Core (`flipTextureV`).
- That an overlay camera with post-processing off draws after the base camera's grade (rendering map 1.6).
- That `Light.renderingLayerMask` restricts the emitter light on Forward+ with rendering layers on (InteriorLighting
  relies on the same), and that lights on layer 9 are culled from the main camera.
- The rest pose from bind poses (`bind[parent] x bind[bone]^-1`), validated per bone against its actual offset with a
  fallback to the cloned values; finger curl about local +X.
- Focus recovery: that a panel-level blur (`Panel.Blur` from `PanelEventHandler.OnDeselect`) sends `FocusOutEvent` with
  no related target to the element that had focus, and that while a workspace element has focus the EventSystem's
  selected object is the workspace's `PanelEventHandler` object (the code learns which object that is from this; it
  cannot read the panel's `selectableGameObject`, which is internal). If the first is false, the HUD-click case is not
  recovered (background clicks still are, through the input module flag).
- That `InputSystemUIInputModule.deselectOnBackgroundClick` can be changed at runtime and takes effect on the next
  click (it is read in `ProcessPointerButton`, InputSystemUIInputModule.cs:656).
- That `SAMPLE_TEXTURE2D_BIAS` on OpenGL Core gives the expected LOD shift (it maps to `texture(…, bias)`), and that the
  sharper mip-0 read does not shimmer when the surface moves with the view lag.
- The HUD occlusion test reads the surface pose of the previous frame (CityHud's LateUpdate runs before the
  controller's), so for one frame after a fast turn a group may show or hide late.
- Native checks that will change by design: `check_lattice_device_native.py` (third person `firstPerson` is now true
  once pushed in; Reduced Motion now raises the arm at once instead of skipping it; the green phosphor test depends on
  the device), every check that clicks Anchor content through `hud` bounds (they must click `screenCenter`, and wait
  for `visible`), every check that confirms the element under the pointer through `pointer.json`'s top-level `picked`
  while an application is open (read `anchor.picked`), and `check_draggable_ui.py` (re-based: no modal drag in
  Inventory and Journal).

## Offline previews (numpy, not game frames)

`/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/anchor/`:
`anchor-preview-over-concept.png`, `anchor-preview-night.png`, `anchor-preview-day.png`, `anchor-preview-unfold-0.png`,
`anchor-preview-unfold-1.png` (script `preview.py`). A synthetic panel, the emitter placed by hand where concept 1's
device is; they check the pose, outline, beam placement and reveal, nothing about URP, the arm or the real UI. They
draw the beam before the surface, as the first version did; the order is now the other way round. `fix_numbers.py` in
the same folder computes the corner error and the logical width at 1080p and 720p.
