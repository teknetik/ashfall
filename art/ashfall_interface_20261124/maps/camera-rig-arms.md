# camera-rig-arms: camera, first-person arms, body pose layers, wrist device

Map of the current code, 24 Nov 2026, worktree `ashfall-interface` (branch `claude/ashfall-interface`, clean).
Read-only work: nothing was run in Unity. Scene values were read from the saved YAML; rig values from the GLB JSON chunks.

`A` = `unity/AthenHill/Assets/AthenHill`. `SCENE` = `A/Scenes/AthenHill.unity` (28 MB; line numbers given are YAML line numbers).
Every "derived" value is computed by me from file data and marked as such.

## 0. Where the brief is wrong or incomplete

| Brief says | What is there |
| --- | --- |
| `A/Scripts/ViewModelArmsRig.cs`, `ViewModelArmourMirror.cs`, `PlayerHandGrip.cs`, `PlayerWeaponPose.cs`, `SupportHandIK.cs` | All five are in `A/Scripts/Combat/`. |
| LATTICE = ocular HUD, ANCHOR = wrist device | The current code already has a wrist device and calls it **Lattice**: item `lattice_wrist_processor` in equipment slot `implant_wrist` (`A/Tests/Editor/SaveGameTests.cs:355`), model `Resources/Lattice/WristProcessor.glb`, component `LatticeWristVisuals`, state `CityState.Lattice`. Renaming it "Anchor" is a presentation change; the ids are in saves. |
| "raises on Tab" | Tab today opens `CityState.Inventory` (`A/Scripts/GameSession.cs:742-743`). F1 (`DeviceHome`) opens `CityState.Lattice` (`GameSession.cs:736`, `unity/tools/check_lattice_device_native.py:210-213`). Every Play → personal-app transition (Lattice, Inventory, Journal, Map, Slate: `GameSession.cs:716-718`) already triggers a 0.65 s wrist glance (`A/Scripts/CityHud.cs:430`). |
| "the saved scene holds the player hierarchy" | True for the camera, the player and both view models. `LatticeWristVisuals` is **not** in the scene: `CityHud` adds it to the GameSession object at runtime (`CityHud.cs:118`). `CameraConfineZone` is not in the scene file either: it is in `A/Prefabs/WardBuildings/WallHomeP.prefab:139-145`. |
| Opening a device pauses? | It does not. `GameSession.SetState` sets time scale 0 only for MainMenu, Paused and Settings (`GameSession.cs:806`). In a personal app the world runs, the player is `Blocked`, gameplay input is off. |

## 1. Camera

### 1.1 Objects and serialized numbers

`MainCamera` (root object, `SCENE:621860`), tag MainCamera, layer 0. Components: Camera, AudioListener, `FollowCamera`,
URP camera data, `CameraImpulse`, `ConversationCamera`, `PhotoMode`. One child: `View model camera`.

| Camera | Value | Where |
| --- | --- | --- |
| Main: vertical field of view | 50 | `SCENE:621891` (`field of view: 50`) |
| Main: near / far clip | 0.08 / 1600 | same block |
| Main: culling mask | 4294966783 = everything except layer 9 (ViewModel) | same block; asserted by `A/Tests/Editor/CharacterFeelTests.cs:97` |
| Main: URP | Base camera, stack = [View model camera], post-processing on, antialiasing 2 (TAA, quality 3), render shadows on, volume mask layer 0 | `SCENE:621998` |
| Overlay `View model camera` | child of MainCamera at identity (`SCENE:647070`), URP Overlay (`m_CameraType: 1`), culling mask 512 = layer 9 only, near 0.01, far 4, FOV 50 (overwritten at runtime), clear depth on, **render shadows off, post-processing off, antialiasing off** | `SCENE:646975`, `SCENE:647026`; built by `A/Editor/WeaponFeelPass.cs:274-280` |

Layers (`unity/AthenHill/ProjectSettings/TagManager.asset:8-18`): 0 Default, 5 UI, 8 unnamed (the player: `A/Editor/MainCharacterInstall.cs:201`), 9 `ViewModel`, 10 `CharacterPreview`.
`FollowCamera.worldMask` = 4294967039 = everything except layer 8 (`SCENE:621958` block), so the camera boom never collides with the player.

There is no field-of-view setting. The only writers of the main lens FOV are `FollowCamera` (aim, sprint, dodge, conversation), `PhotoMode` (`A/Scripts/Camera/PhotoMode.cs:290`), `AssemblyCameraRig` (`A/Scripts/Assembly/AssemblyCameraRig.cs:168`), `AssemblyCameraBlendOut` (`:28`), `ArmsReviewRig` (`A/Scripts/ArmPose/ArmsReviewRig.cs:50`) and the dev bridge (`A/Scripts/AthenDebugBridge.cs:23,29`, which hard-sets 50 on `View("follow")`).

### 1.2 FollowCamera (`A/Scripts/FollowCamera.cs`, no execution order attribute = 0)

Scene values (`SCENE:621958`) match the code defaults.

| Field | Value | Meaning | Line |
| --- | --- | --- | --- |
| `boom` | 4.2 | follow distance; 0 = first person | 9 |
| `maxBoom`, `zoomStep` | 10, 0.7 | wheel zoom range and metres per notch; below 0.05 snaps to 0 | 11, 107 |
| `targetHeight` | 1.5 | pivot height in third person | 10, 110 |
| `firstPersonHeight` | 1.65 | eye height in first person | 11, 110 |
| `sweepRadius` | 0.23 | sphere cast radius for boom and shoulder | 10, 116, 121 |
| `yaw`, `pitch` | −90, 17 | start orientation; pitch limit ±80 (±70 while aiming) | 12, 98 |
| `sensitivity` | 0.13 × Settings › Controls sensitivity; invert Y option | 12, 98-99 |
| `recoverySpeed` | 7 | boom eases back out after a wall pull-in (pull-in is instant) | 12, 122 |
| `aimBoom`, `aimShoulder`, `aimFieldOfView`, `aimBlendSpeed` | 2.1, 0.55 (to the camera's **right** only), 48, 10 per second (unscaled) | over-the-shoulder aim | 17-19, 93, 109, 112-118 |
| `sprintFovKick`, `dodgeFovKick` | 3.5, 5.5 degrees; attack 12, return 7; 0 under Reduced Motion or while aiming | 22-26, 124-128, 162-168 |

How one frame is composed (`LateUpdate`, 86-141):

1. Returns at once while photo mode is open (88), while `CinematicCamera.BenchActive` (90: hides the player, suspends the conversation camera) and while `FixedView` or no target (92: shows the player, suspends conversation).
2. Look input (`GameInput.Look`, zero unless gameplay input is enabled and the cursor locked: `A/Scripts/GameInput.cs:34`) turns yaw and pitch (95-100). Recoil recovery (101-102).
3. Confine (105) and wheel zoom (106-107; `GameInput.Zoom`, `GameInput.cs:36`).
4. Pivot = `PlayerMotor.RenderPosition` (the interpolated position, `A/Scripts/PlayerMotor.cs:49`) + up × lerp(1.65, 1.5, clamp01(activeBoom)) (108-110). So between boom 0 and 1 m the pivot slides from eye height to 1.5 m.
5. Aim: `activeBoom = lerp(boom, min(boom, aimBoom), aimBlend)`; shoulder offset to the right, swept (109, 112-118).
6. Boom sphere cast backwards against `worldMask`; never closer than 0.12 (119-122).
7. Kinetic FOV (124-128), then lens FOV = lerp(base + kinetic, 48, aimBlend), clamped 10-120 (131, 181-185).
8. `ConversationCamera.Compose` may overlay position, rotation and FOV (132).
9. The lens FOV is written only while aiming, talking or kicking; otherwise `baseFieldOfView` follows whatever the lens has (133-138). `OnDisable` restores it (151-156).
10. `transform.SetPositionAndRotation` (139).
11. `HidePlayer(distance < 0.65)`, or the conversation camera's `HidesPlayer` while it frames (140).

**First person** is not a mode switch: `FirstPerson => boom <= 0.01 && !FixedView` (32). It is entered by wheeling in until boom is 0, or by a `CameraConfineZone` (boom forced to 0, the old boom given back on leaving: 105). There is no key for it.

**Hiding the body** (144-150): `playerRenderers` is every Renderer under `target` (the `Player` root) **found in Awake** (80-82). Hiding sets each to `ShadowCastingMode.ShadowsOnly`; the rig, animation and movement keep running, so the body's shadow still shows its pose. Renderers created later are not in the list: `PlayerGearVisuals` copies the mode onto its spawned modules each frame (`A/Scripts/PlayerGearVisuals.cs:66-88`) and `LatticeWristVisuals` hides the body's wrist processor itself in first person (`A/Scripts/Combat/LatticeWristVisuals.cs:102`).

Public surface other code uses: `yaw`, `pitch`, `boom` (written by `GameSession.cs:460,790`, `A/Scripts/BurnZones/Expedition.cs:368`, `A/Scripts/NativeQa.cs:76-78`), `aimMode` (written **every Update** by `PlayerCombat`, `A/Scripts/Combat/PlayerCombat.cs:408`, so any other writer is overwritten), `FixedView`, `Confined`, `FirstPerson`, `Distance`, `PlayerHidden`, `KineticFovOffset`, `ApplyShotKick` (two overloads, 47 and 57), `ShowPlayerForPhoto` (143), `conversation`, `photo`, `worldMask`.

### 1.3 Every existing way to take over or reframe the camera

| Mechanism | API | What it owns | Restores | Notes |
| --- | --- | --- | --- | --- |
| Aim mode | `FollowCamera.aimMode` (set by `PlayerCombat.cs:408` from `Aiming = play && Armed && input.Held("Aim")`, `:407`) | boom ≤ 2.1, right shoulder 0.55, FOV 48 | blends back at 10/s | The only shoulder framing in `FollowCamera`. Right side only. |
| Confine zone | `FollowCamera.Confined` (bool property, 34); `CameraConfineZone` (`A/Scripts/Home/CameraConfineZone.cs`): box in local space (`center`, `size`), tests the player's chest (`chestHeight` 1.1) each LateUpdate (19-26); `Inside` | forces boom 0, blocks wheel zoom (`FollowCamera.cs:105-106`) | old boom on exit; `OnDisable` clears (27) | Ignored while `FixedView` (24). One instance, the container home (`A/Prefabs/WardBuildings/WallHomeP.prefab:139-145`: centre (0.02, 1.63, 0), size (5.87, 2.26, 2.21)). |
| Fixed view | `FollowCamera.FixedView` (public bool, 14) | FollowCamera writes nothing; whoever set it places the transform and lens | caller's job; `GameSession.ResetPlayer` clears it (`GameSession.cs:790`) | Shows the player, suspends the conversation camera (92). `FirstPerson` reads false. Photo mode cannot open (`PhotoMode.cs:102-103`). Users: `AthenDebugBridge.View(name)` (dev builds, `A/Scripts/AthenDebugBridge.cs:20-30`), `ArmsReviewRig`. `lensTouched` is kept so the next normal frame puts the base FOV back (91). |
| Conversation camera | `ConversationCamera` (`A/Scripts/Camera/ConversationCamera.cs`): `float Compose(Vector3 playerFeet, bool firstPersonView, ref Vector3 position, ref Quaternion rotation, ref float fieldOfView)` (86), `Suspend()` (121), static `Enabled` (15), `framingEnabled` (20); read-outs `Weight`, `Engaged`, `Framing`, `EyeLine`, `Subject`, `Side`, `HidesPlayer`, `FocusDistance`, `ShotFraction` (55-66) | An overlay on the pose FollowCamera just computed; never changes yaw, pitch, boom | weight eases back to 0 over `blendSeconds` 0.6 (unscaled); Reduced Motion cuts (90, 99) | Wanted only in `CityState.Dialogue` with an `ActiveNpc` and photo mode closed (83). Shot: FOV 40, 1.25 m behind the player's head, 0.05 m above, shoulder up to 0.75 m, either side (`A/Scripts/Camera/ConversationFraming.cs:28`, `SCENE:622107`). Turns the body through `PlayerMotor.TalkYaw` (96; `PlayerMotor.cs:31,87`). First person: depth of field only (105, 134). Sets `CinematicCamera.ConversationEngaged` (101, 125). Falls back to an eye-line shot when walled in (153-162). |
| Photo mode | `PhotoMode` (`A/Scripts/Camera/PhotoMode.cs`, order 1000): `bool Open()` (141), `Close()` (210), `IsOpen`, static `Active`, `Current` | whole transform and lens, time scale 0, input map, overlay camera stack cleared (160-167), player renderers, clock, own volume | `RestoreLedger` replays in reverse (215; `A/Scripts/Camera/PhotoModeModel.cs:181-199`) | Opens only from plain Play (102-103). Sets `CinematicCamera.PhotoActive` (144, 214). |
| Bench camera | `CinematicCamera.BenchActive`; `AssemblyCameraRig` (`A/Scripts/Assembly/AssemblyCameraRig.cs`): `Enter(Camera, reducedMotion, firstShot)` (39), `Exit(cut)` (65), `SetShot` (75), `Focus` (92), `ZoomTo` (103), `Tick` (123), static `KeepInView` (106) | whole transform and lens for minutes; clears the overlay stack (47-52); near plane lowered to 0.03 (53-54); own depth-of-field volume (55) | ledger; then `AssemblyCameraBlendOut.Begin(lens, fromPose, fromFov, seconds)` carries the eye back to wherever FollowCamera now writes (`A/Scripts/Assembly/AssemblyCameraBlendOut.cs:15-21`, order 900) | The blend-out helper is generic: it reads the pose FollowCamera wrote this frame and lerps from a saved pose; it destroys itself if `CinematicCamera.UnderControl` (24). |
| Ownership flags | `CinematicCamera` (`A/Scripts/Camera/CinematicCamera.cs:11-15`): `UnderControl => PhotoActive || ConversationEngaged || BenchActive`; setters are `internal` | read by `CameraImpulse.Suppressed` (`A/Scripts/Combat/CameraImpulse.cs:50`), `AssemblyCameraBlendOut` (24), `ShowcaseQa` (`A/Scripts/Camera/ShowcaseQa.cs:14`) | statics reset on load (18-19) | A new owner needs a new flag here and in `UnderControl`; `FollowCamera` only early-returns for `BenchActive` and photo (88-90). |
| Shake | `CameraImpulse.Add(trauma)`, `AddAt(position, trauma, radius)` (`CameraImpulse.cs:128,136`) | Offsets the main camera only between `beginCameraRendering` and `endCameraRendering` of that camera (213-245) | restored after the base camera renders | Off when state ≠ Play (220), under Reduced Motion, or `CinematicCamera.UnderControl`. The overlay camera is a child of MainCamera but renders after the base camera's end callback, so first-person arms are not shaken (inference from the callbacks, not run). |
| Kicks | `FollowCamera.ApplyShotKick(degrees, recoverFraction, recoverSeconds)` and the 5-argument overload (47, 57) | pitch and yaw steps that partly recover | built in | No-op under `FixedView`. Tested by `A/Tests/Editor/CraftingSliceTests.cs:166-180`. |
| Post volume | `TransientVolume(name, priority, layer, exposure)` (`A/Scripts/Camera/TransientVolume.cs:19`), `SetDepthOfField` (38), `SetExposure` (54), `Dispose` (63), static `LayerFor(camera)` (77), `SceneExposure` (88) | a global runtime volume with its own DepthOfField (and optional ColorAdjustments) | `Dispose` destroys object, profile and components | Priorities in use: scene grade 20, conversation 1000, bench 1000, photo 1001. |
| Dev review rigs | `ArmsReviewRig` (`A/Scripts/ArmPose/ArmsReviewRig.cs`, order 950, editor/development builds only: 22) | main camera rides at an offset in the colonist's frame; steering goes to a proxy by swapping `PlayerMotor.view`, `PlayerCombat.view`, `PlayerWeaponPose.view` (29-31) | `OnDisable` (52-61) | Seven inactive objects under `Character arms review cameras` in the scene. Shows that movement direction, aim line and camera can be separated. |

Nothing today reframes the third-person camera for a personal app: with Inventory open the follow camera simply holds its last pose (look input is zero because gameplay input is off).

## 2. First-person rendering

### 2.1 What is drawn

- The view-model arms are **separate objects**, not the body. Two root-level scene objects, both on layer 9:
  `First-person view model` (pistol, `SCENE:221902`) and `First-person rifle view model` (`SCENE:333764`). Each has `FirstPersonViewModel` + `ViewModelArmsRig` on the root and an inactive `Visuals` child.
- Under `Visuals`, each has a `Player arms rig`: an instance of `A/Art/Armour/TutorialSet/TS_FPArms.glb` (guid `ddbbae3df152eecc29bc8c6c77c78372`) at scale 0.95854. That file is the body's **whole 54-joint skeleton** with a skinned mesh of the arms only (21.8k triangles, material `PlayerSkin`: `art/hero_base_20261120/README.md:21`). Bone names and rest values are identical to the body's (section 5).
- They render through the overlay camera (layer 9 only), so they never clip into walls (`A/Scripts/Combat/FirstPersonViewModel.cs:4-8`). Arms cast no shadows (asserted, `A/Tests/Editor/FPHandsV2Tests.cs:32`).
- **Field of view**: there is no separate view-model FOV. `overlayCamera.fieldOfView = viewCamera.fieldOfView` each frame while a weapon is visible (`FirstPersonViewModel.cs:170`) and during the wrist check (`LatticeWristVisuals.cs:262`). So the arms see 50°, 48° while aiming, up to 55.5° in a dodge.
- **With no weapon drawn there are no first-person arms at all**: both `Visuals` are inactive and the body is shadows-only. The only exception is the 0.65 s wrist check (section 6), which shows a clone of the pistol arms rig.

Hierarchy (from the scene; `tr=` are Transform file IDs):

```
First-person view model [L9]  {FirstPersonViewModel, ViewModelArmsRig}
  Visuals [L9, inactive]
    Weapon mount [L9]  {ViewModelArmourMirror}          <- FirstPersonViewModel.rig (tr 495223333)
      View model pistol [L9] {WeaponModVisuals}         <- FirstPersonViewModel.pistol (tr 1239991623)
        Support grip [L0]   (left-hand IK target, tr 625834160)
        Shooting grip [L0]  (right-hand IK target, tr 1722785639)
        Muzzle / View model muzzle flash, ScrapPistol (mesh), FP hands v2 prefab (inactive, rollback)
    Player arms rig [L9] {Animation, PlayerHandGrip, SupportHandIK(left)}   <- ViewModelArmsRig.arms (tr 1027414582), scale 0.95854
      Right arm IK [L9] {SupportHandIK(right)}
      <TS_FPArms.glb instance>  + "FP armour field_armguards", "FP armour field_gloves" (skinned copies, inactive)

First-person rifle view model [L9]  {FirstPersonViewModel(rifle=1), ViewModelArmsRig}
  Visuals [L9, inactive]
    Player arms rig [L9] {Animation, PlayerHandGrip, SupportHandIK(left), ViewModelArmourMirror}  (tr 64412400)
      RH right arm IK [L9] {SupportHandIK(right)}
      <TS_FPArms.glb instance> + FP armour copies
    RH weapon mount [L9]                                 <- FirstPersonViewModel.rig (tr 855513725)
      View model rifle [L9]
        View model pivot   <- FirstPersonViewModel.pistol for the rifle (tr 319292103)
        RH shooting grip (tr 1050471467), RH support grip (tr 1848217920), Support grip (old), Rifle muzzle, FieldRifle (mesh)
```

Note the asymmetry: the pistol's `ViewModelArmourMirror` sits on `Weapon mount`, the rifle's on `Player arms rig` (`SCENE:177340`, `SCENE:24374`).

### 2.2 Show and hide (`FirstPersonViewModel.LateUpdate`, 97-171)

- `want = follow.FirstPerson && combat.Armed && alive && combat.RifleActive == rifle && session.State == CityState.Play` (102).
- `draw` moves 0 ↔ 1 over `drawSeconds` (pistol 0.28, rifle 0.35; scaled time) (104). `Visible = draw > 0` (105); `visuals.SetActive(Visible)` (106).
- The overlay camera is switched **every frame by both view models** to `OverlayWanted()` = any view model on that camera visible, or `wristCheck.FirstPersonCheckVisible` (61-66, 108). It is disabled in `Start` (94). `unity/tools/check_lattice_device_native.py:392` asserts it stays off while unarmed.
- So opening any window (state ≠ Play) lowers the weapon over 0.28/0.35 s and then turns the overlay off; closing it raises the weapon again. `Armed` itself is not cleared by opening an app (it is cleared only at `PlayerCombat.cs:289, 297, 326, 396, 403`).

### 2.3 Weapon placement, lower, hand-off

`FirstPersonViewModel` places the **weapon mount**, not the arms: each frame it builds a camera-space target pose and moves `rig` so that `pistol` lands on it (164-169).

| | Pistol (`SCENE:221920`) | Rifle (`SCENE:333782`) |
| --- | --- | --- |
| `hipOffset` / `hipEuler` | (0.13, −0.16, 0.46) / (3, −5, −8) | (0.26, −0.24, 0.58) / (−4.29, −0.98, −6.02) |
| `aimOffset` / `aimEuler` | (0, −0.085, 0.46) / 0 | (0.011, −0.1723, 0.33) / (−3.27, 0, 0) |
| `holsterOffset` / `holsterEuler` | (0.05, −0.32, 0.1) / (35, −10, −20) | same |
| `aimSeconds`, `drawSeconds` | 0.16, 0.28 | 0.16, 0.35 |
| `recoilBack`, `recoilPitch` | 0.05, 6 | 0.035, 3.5 |
| hold clip | `pistol_hold` (guid 9c49ff5c…) | `rifle_hold` (guid 0542157d…) |

Pose = lerp(hip, aim, `aim`) + walk bob + look sway + verb pose + recoil + handling sway, then smoothstep from the holster pose by `draw` (147-163). `AimBlend` (67) and `DrawBlend` (69) are public read-outs; `Kick()` (96) is public. Reduced Motion zeroes sway and bob and keeps 30 % of idle sway (119, 127, 148, 159).

The arms rig's `Animation` has no clips serialized (`SCENE:24338`, `SCENE:358906` blocks); `Start` adds the hold clip and plays it looped at speed 0.35 while visible (88-92, 110). The hold clip is a full-body clip sampled onto the arms rig's full skeleton; the IK then overrides both arms.

### 2.4 Arms anchors (`A/Scripts/Combat/ViewModelArmsRig.cs`, order 450)

`LateUpdate` (28-33) runs only while the view model is `Visible`. `Place(camPos, camRot, aim, draw)` (36-49) sets the arms **root** to a camera-space anchor; static `Pose(...)` (59-70) and `FollowFor(follow, drawFollow, draw)` (51-56) are pure and tested.

| | Pistol (`SCENE:221982`) | Rifle (`SCENE:333844`) |
| --- | --- | --- |
| `anchorPosition` (camera space) | (−0.0769, −1.6026, −0.0866) | (0.0311, −1.6585, 0.0436) |
| `anchorRotation` | (0.0291, −0.0417, −0.0685, 0.9964) | (0.0302, 0.3079, −0.0557, 0.9493) (about 36° yaw: the bladed stance) |
| `aimAnchor` | off | on: (−0.0034, −1.6285, −0.1784), (0.0277, 0.3491, −0.0569, 0.9350) |
| `followWeapon`, `drawFollow` | 0, 0 | 0.6, 1 |

The anchor is the rig **root** (the skeleton's feet origin), which is why it is about 1.6 m below the lens: the shoulders end up just under and behind the eye.

### 2.5 IK solvers that exist

There is no Animation Rigging or Cinemachine package (`unity/AthenHill/Packages/manifest.json`: glTFast 6.20.0, Input System 1.20.0, URP 17.6.0, Timeline 6.6.0). No `OnAnimatorIK`. Three hand-written two-bone solvers:

| Solver | Access | Behaviour |
| --- | --- | --- |
| `SupportHandIK` (`A/Scripts/Combat/SupportHandIK.cs`, order 500) | Component. Public fields `upper`, `lower`, `hand`, `pistolGrip`, `rifleGrip`, `pistolWeight`, `rifleWeight`, `scaleByAim`, `blendSeconds` 0.12, `poleHint`, `twistShare`, `restHandLocal` (12-23). **`public void Solve(Transform target, float w)`** (38) can be called directly. Static `TwistDegrees(q, axis)` (81). | Its own `LateUpdate` (25-37) needs `combat` and only targets the pistol or rifle grip of the armed weapon. `Solve`: hand position lerped to the target by `w`; elbow angle from the cosine rule about the current bend axis (41-49); shoulder swings the hand onto the target (51-52); with a non-zero `poleHint` (a direction in `upper.parent` space, i.e. the shoulder bone's space) the chain is rolled so the elbow points that way (55-63); hand rotation slerped to the target's rotation (65); `twistShare` moves that share of the wrist twist into the forearm bone, because the rig has no twist bones (67-78). Incremental: it rotates from the current pose, so the bones must have been re-posed earlier in the frame. |
| `ArmPoseCorrector.TwoBone` / `AimBone` | `private static` (`A/Scripts/ArmPose/ArmPoseCorrector.cs:224, 282`). Public entry is only `PistolAim(aimDir, w)` (202). | Position-only two-bone with a world pole; `AimBone` handles mirrored hierarchies. |
| `LatticeWristVisuals.ArmChain` | `private readonly struct` (`LatticeWristVisuals.cs:326-368`): `Left(root)`, `Right(root)`, `Pose(target, pole, screenUp, weight)`, `PointAway(dir)`. | Finds bones by name `LeftArm`/`LeftForeArm`/`LeftHand`. Analytic two-bone with a world pole; then **rolls the forearm so its dorsal side faces `screenUp`**, clamped ±90° (362-365); hand local rotation slerped toward identity by `weight × 0.75` (366). |

IK components in the scene:

| Object | Arm | Target | `poleHint` (shoulder-bone space) | `twistShare` | Scene line |
| --- | --- | --- | --- | --- | --- |
| `Player` (body) | left | `Berms held rifle/Support grip`; pistol weight 0; `scaleByAim` = the body's `PlayerWeaponPose` | 0 | 0 | `SCENE:61057` |
| Pistol view model `Player arms rig` | left | `View model pistol/Support grip` | (−0.030, 0.633, −0.774) | 0 | `SCENE:358942` |
| Pistol view model `Right arm IK` | right | `View model pistol/Shooting grip` | (−0.068, 0.758, −0.649) | 0 | `SCENE:481796` |
| Rifle view model `Player arms rig` | left | `RH support grip` | (0.492, 0.355, −0.795) | 0.6 | `SCENE:24392` |
| Rifle view model `RH right arm IK` | right | `RH shooting grip` | (0.289, 0.102, −0.952) | 0.6 | `SCENE:6441` |

The grip points and poles are written by editor installers and are reset when those are re-run: pistol by `A/Editor/PlayerFace20261003.cs` (anchor 360-361, poles 368-369), rifle by `A/Editor/RifleHandsPass20261120.cs` (tunables 48-101; `LeftPoles` 83, `FingerRadius` 101). `art/rifle_hands_20261120/README.md:126-127`: do not re-run `MainCharacterInstall`/`TutorialSetInstall` with the rifle pass installed; `rollback` first, `install` after.

### 2.6 Armour on the first-person arms

`ViewModelArmourMirror` (`A/Scripts/Combat/ViewModelArmourMirror.cs:12-20`): each `mirrors[i]` (a skinned copy on the view-model arms) is active exactly while `sources[i]` (the third-person piece under the body) is active. Two pieces today: `field_armguards`, `field_gloves`. The body pieces are toggled by `PlayerArmourVisuals` from `CharacterModel.Changed` (`A/Scripts/PlayerArmourVisuals.cs:28-46`). The component only runs while its object is active, i.e. while that view model's `Visuals` is active.

## 3. Third-person body

### 3.1 Animation system

- Legacy `Animation` component, not Mecanim, for the player and all Meshy characters. `ActorAnimation` (`A/Scripts/ActorAnimation.cs`) supports an optional Humanoid `Animator` (9, 44, 65-71) used only by the yard mechanic.
- The player visual is a `MeshyPlayer` prefab instance (`A/Prefabs/MeshyPlayer.prefab`, root layer 8, `ActorAnimation` at `:36-66`) wrapping `colonist.glb`; `MainCharacterInstall.Height` 1.8 m (`A/Editor/MainCharacterInstall.cs:32`), rig scale 0.9585.
- Clips: `idle`, `walk`, `run`, `talk` are added looped; five jump clips clamp-forever (`ActorAnimation.cs:47-58`). Playback: `CrossFade` over `blendSeconds` 0.15 (0.065 for jump transitions) with footfall phase carried between walk and run (107-126). `CurrentClip` (23) is the name other scripts key on.
- Driven from `PlayerMotor.FixedUpdate` → `actor.SetGroundMotion(...)` (`A/Scripts/PlayerMotor.cs:90`). `Talking = state == Dialogue`, `Blocked = state != Play` (`GameSession.cs:806`).
- In the saved scene the player's `idle` and `talk` are overridden to the **same clip** (guid e310c5c5…, prefab-instance override on file ID 3969853776802358881) with idle phase and jitter off. So `ArmPoseCorrector.ProfileFor` returns the `talk` profile whenever he idles (`ArmPoseCorrector.cs:154`); the two profiles hold identical values today (`SCENE:790713` block).
- The body clips animate only the 24 game bones; the 30 finger bones have no curves (`A/Scripts/Combat/PlayerHandGrip.cs:4-5`, `art/hero_base_20261120/README.md:18-19`).
- **Upper-body layer**: `PlayerWeaponPose.Hold` (`A/Scripts/Combat/PlayerWeaponPose.cs:69-77`) adds a clip as an `AnimationState` on **layer 5**, `AnimationBlendMode.Blend`, `AddMixingTransform(mixRoot, true)` (mixRoot = `Spine02`), speed 0.5, weight driven per frame. Three such states: `pistol_hold`, `rifle_hold`, `rifle_carry`. This is the only layered-clip mechanism in the project.

### 3.2 What changes the pose after the clips

All in `LateUpdate` unless stated. Unity's order within one frame: `FixedUpdate` → `Update` → legacy Animation sampling → `LateUpdate` by execution order. Orders come only from `[DefaultExecutionOrder]` attributes; no `.meta` sets one.

| Order | Script | Bones it writes | Condition |
| --- | --- | --- | --- |
| −20 | `ArmPoseCorrector` (`A/Scripts/ArmPose/ArmPoseCorrector.cs:60`) | both collarbones, upper arms, forearms, hands (world rotations) | bound, `weight > 0`, within 45 m of `Camera.main`, a renderer visible (169-177). Per-arm weight `leftArmW = rightArmW = rifle ? 0 : 1 − PlayerWeaponPose.Weight`, further × (1 − rifleBlend) (162-168, 181-185). |
| 0 | `PlayerMotor` (`PlayerMotor.cs:94-100`) | the `visual` root's position and rotation (render interpolation), no bones | always |
| 0 | `PlayerWeaponPose` (`PlayerWeaponPose.cs:100-166`); layer weights in `Update` (78-99) | spine bones `Spine02`, `Spine01`, `Spine` (pitch share and recoil, 124-129); held weapon local rotation (135-152); `RightHand` world rotation (carry wrist share 142-149; aim alignment, recoil, sway 154-164) | weapon shown or `Weight > 0.001` |
| 0 | `PlayerHandGrip` on the body (`PlayerHandGrip.cs:45-55`) | all 30 finger bones, **absolute** each frame: `Slerp(rest, solved, w)` or `rest × Euler(curl × w, 0, 0)` (65-77) | always (weights ease to 0 when unarmed, so it writes the rest pose every frame) |
| 0 | `ActorLookAt` (`A/Scripts/ActorLookAt.cs:64-99`) | `neck`, `Head` | NPCs only; the player has none |
| 0 | `FollowCamera`, `FirstPersonViewModel`, `ViewModelArmourMirror`, `PlayerGearVisuals`, `CameraConfineZone` | camera; weapon mount; visibility only | — |
| 20 | `ArmPoseFingerPass` → `ArmPoseCorrector.LateFingers` (437-442, 190-199) | (a) `PistolAim`: two-bone IK on **both arms** and the left hand's rotation while the pistol is raised (202-222); (b) relaxed finger curl and spread, weighted by 1 − grip weight (396-433) | (a) player, pistol, `Weight > 0.001`, `pistolAimWeight` 1; (b) corrector active this frame |
| 450 | `ViewModelArmsRig` | first-person arms root only | view model visible |
| 500 | `SupportHandIK` | body: `LeftArm`, `LeftForeArm`, `LeftHand` onto the rifle's support grip, weight × `PlayerWeaponPose.Weight`; view models: both arms | armed |
| 620 | `LatticeWristVisuals` (`LatticeWristVisuals.cs:9`); `Update` restores first (93) | body: `LeftArm`, `LeftForeArm`, `LeftHand` local rotations saved, IK'd, restored next `Update` (266-286); first person: a cloned arms rig | wrist check running |

Components at the same order (all the 0s) have **no defined relative order**. In particular `FirstPersonViewModel` (0) reads `viewCamera.transform` in the same pass in which `FollowCamera` (0) writes it; `ViewModelArmsRig` (450) reads it afterwards. Not verified which runs first in the player.

Accumulation guard: `ArmPoseCorrector.Guard`/`Seal` (254-269) remember what the corrector wrote to each arm and finger bone; next frame a bone still holding exactly that value is put back to its pre-correction value, otherwise the new value becomes the base. This exists because clips without curves for a bone would let the correction creep.

Player values that matter here (`SCENE:790713`): `weight` 1, `blendSeconds` 0.2, `activeDistance` 45, idle profile `abductionTarget` 5.5, `forwardMax` 25 (keep 0.3), `elbowFlexMin/Max` 12/145, `palmTarget` 8 with `palmPull` 0.8 and `twistOnForearm` 0.5, `wristMaxBend` 15 (keep 0.35), `fingerCurl` 16, `thumbCurl` 8, `spreadPull` 0.6; pistol aim `pistolAimReach` 0.44, `pistolAimHeight` 0.08, `pistolAimSide` 0.02, `supportOffset` (−0.055, −0.03, −0.01), `aimElbowPole` (0.45, −1).

`PlayerWeaponPose` scene values (`SCENE:60867`): `raiseSeconds` 0.12, `lowerSeconds` 0.25, `holdAfterShot` 0.9, `drawRaise` 0.6 for 0.35 s, `pitchShare` 0.85, `barrelAlign` 0.8, `carryPitch` 40, `carryWristShare` 0.8, `carryWristMax` 30, `rifleCarryPitch` 45. `Weight` (50) and `CarryWeight` (52) are public read-outs; `PreviewPose` (108) is an editor entry.

### 3.3 IK components on the body

Only one: the left-arm `SupportHandIK` on `Player` (rifle support grip, scaled by aim weight). Plus the code-driven `PistolAim` and the wrist check's private `ArmChain`. Nothing poses the feet, hips or head of the player.

### 3.4 How a left-arm pose could be layered on top (facts, not a design)

Two existing patterns:

1. **A clip on a higher Animation layer with a mixing transform**, as `PlayerWeaponPose.Hold` does (69-77): `anim.AddClip`, `state.layer`, `AddMixingTransform(bone, true)`, drive `weight`/`enabled`. Layer 5 is taken by the weapon holds (mix root `Spine02`, which contains both arms). Then `ArmPoseCorrector` (−20) will "correct" the result with the idle/walk/run profile: it pulls the upper arm down to `forwardMax`, limits the wrist, and twists the forearm so the **palm faces the thigh** (step 5, 369-386). There is no public per-arm weight: `weight` is global (73), `leftArmW` is private (96) and only weapon state changes it (162-168).
2. **IK after everything**, as `LatticeWristVisuals.PoseBody` does at order 620 (266-277): save the three local rotations, pose, restore in the next `Update`. Because it runs last it overrides the corrector, the weapon pose and `SupportHandIK`. Its start pose is whatever those left.

Constraints either way:

- Fingers: `PlayerHandGrip` (0) rewrites all 15 left finger bones from rest every frame and `ArmPoseFingerPass` (20) adds the relaxed curl. A left-hand finger pose must be written after order 20, every frame. `PlayerHandGrip` has no "external pose" input; its arrays are per weapon (22-25).
- Rifle drawn: `rifle_carry` on layer 5 owns both arms whenever the rifle is drawn and not raised (`CarryWeight = 1 − Weight`, 97-98), and the corrector is off for both arms. The existing wrist check treats `Armed && Weight > 0.12` as "hands busy" in third person (`LatticeWristVisuals.cs:114`) but a lowered rifle is **not** busy by that rule, so today the left hand leaves the carried rifle for the glance.
- The body keeps animating in first person (shadow only), so a third-person raise shows in the shadow.
- `PlayerMotor.TalkYaw` (31, 87) and `FaceView`/`FaceYaw` (28, 88; written every Update by `PlayerCombat.cs:410-411`) are the existing ways to turn the body toward something.

## 4. Finger posing (`A/Scripts/Combat/PlayerHandGrip.cs`)

- Three instances: on `Player` (body), and on each view model's `Player arms rig`.
- Arrays `rightFingers`, `leftFingers`: 15 transforms each, order **index, middle, ring, pinky, thumb; joints 01-03** (15). `ArmPoseCorrector` keeps its own arrays in a different order: **thumb, index, middle, ring, pinky** (`ArmPoseCorrector.cs:71-72, 149`). Both are wired in the scene (`SCENE:60957`, `SCENE:790713`).
- Rest pose captured in `Awake` from the bones' local rotations (35-44); `RestOf(rightHand)` (64).
- Weights: `right` → 1 while `combat.Armed`; `left` → 1 while armed unless `relaxSupportWhenLowered` and the pistol is lowered (`weaponPose.Weight < 0.3`) (45-52). Exponential ease with `blendSeconds` 0.15. Read-outs `RightWeight`, `LeftWeight` (33-34).
- Pose per bone (65-77): if a solved array of the same length exists, `Slerp(rest, solved, w)`; otherwise the procedural curl `rest × Euler(curl[joint] × w, 0, 0)`, chosen by bone **name** (`thumb…` → `thumbCurl`, `index…` on the trigger hand → `triggerCurl`, else `fingerCurl`; joint from `_01_`/`_02_` in the name). So the rig contract is: finger bones named `index_01_l` style, and **+X local rotation closes the finger** (`art/hero_base_20261120/README.md:18`).
- Solved arrays are local rotations in the finger-array order: `pistolRight`, `pistolLeft`, `rifleRight`, `rifleLeft`. Lengths in the scene:

| Instance | pistolRight | pistolLeft | rifleRight | rifleLeft | curl values |
| --- | --- | --- | --- | --- | --- |
| Body (`SCENE:60957`) | 15 | **0** (procedural curl) | 15 | 15 | 55/70/45, trigger 22/28/18, thumb 12/22/18 |
| Pistol view model (`SCENE:358967`) | 15 | 15 | 0 | 0 | same |
| Rifle view model (`SCENE:24417`) | 0 | 0 | 15 | 15 | 68/82/55, thumb 18/28/22 |

- Editor entries: `PreviewGrip(rightWeight, leftWeight[, rifle])` (57-62).
- The solved grips come from contact solves in the installers (finger radii 12.5/14.5 mm in `PlayerFace20261003`, 14.5/16.5 mm in `RifleHandsPass20261120.cs:101`). Known limits recorded by those passes: thumbs only bend about one axis in the curl solver, thumb bases overlap the weapon by a few mm, the first-person pistol's support fingers stand flat beside the grip (`art/rifle_hands_20261120/README.md:168-173, 308-309`; `art/character_arms_20261120/README.md:311-313`).
- There is no open-hand, pointing, tapping or "presenting the forearm" finger pose anywhere. The only non-grip finger shaping is the corrector's relaxed curl.

## 5. Left forearm and left hand bones

Body (`A/Art/Imported/Meshy/colonist.glb`) and first-person arms (`A/Art/Armour/TutorialSet/TS_FPArms.glb`) have the **same 54 joints with identical rest translations and rotations** (read from both GLB JSON chunks). Armature node `Armature`; meshes `char1` and `TS_FPArms`.

Chain names: `Hips › Spine02 › Spine01 › Spine › LeftShoulder › LeftArm › LeftForeArm › LeftHand › {index,middle,ring,pinky,thumb}_0{1,2,3}_l`. Right side mirrors with `Right…` and `_r`. Also `neck`, `Head`, `head_end`, `headfront`.

Rest data, file scale (glTF space). In the game multiply lengths by 0.9585 (rig root scale; `SCENE:358906`, `art/hero_base_20261120/README.md:17`).

| Bone | Offset from parent (glTF, m) | Length to child | In game (derived) |
| --- | --- | --- | --- |
| `LeftShoulder` | (0.0620, 0.0270, 0.0017) from `Spine` | 0.1749 to `LeftArm` | 0.168 |
| `LeftArm` | (0, 0.1749, 0) | **0.2380** to `LeftForeArm` | 0.228 |
| `LeftForeArm` | (0, 0.2380, 0) | **0.2876** to `LeftHand` | 0.276 |
| `LeftHand` | (0.0003, 0.2876, 0.0006); rest rotation (0.0013, −0.0171, −0.0351, 0.9992), about 4.5° from the forearm | 0.1346 to `middle_01_l` | 0.129 |
| `RightArm` / `RightForeArm` | — | 0.2533 / 0.2746 | 0.243 / 0.263 |

The arms are not symmetric: the left upper arm is 15 mm shorter and the left forearm 13 mm longer than the right (file scale).

Local axes:

- **+Y runs along every arm bone toward its child** (the child offsets are pure +Y). So the forearm's long axis is local +Y, and `LatticeWristVisuals` derives it at runtime as `Fore.InverseTransformPoint(Hand.position).normalized` (`LatticeWristVisuals.cs:181`).
- **Dorsal (back of the forearm)** in `LeftForeArm` local space, Unity: `(0.864, 0, 0.503)` normalised; this is a measured constant in the code (`LatticeWristVisuals.cs:15-16`, "measured dorsal direction … in the hero rig's left forearm bind frame"; the art record says it was measured against `TS_FPArms.glb`, `art/lattice_wrist_20261124/README.md:5`).
- Derived by me from the knuckle positions (glTF values with glTFast's X flip; `ArmPoseCorrector.HandAxes` formula, `ArmPoseCorrector.cs:128-137`): in `LeftHand` Unity-local space the palm normal is about (−0.85, 0.07, −0.53), the back of the hand about (+0.85, −0.07, +0.53), the thumb/index (radial) side about (−0.50, 0, +0.86), the little-finger side about (+0.50, 0, −0.86). This agrees with the code's dorsal constant, which supports the X-flip reading; it was not checked in Unity.
- Finger joints: +X closes (section 4).
- No twist bones. Forearm twist is shared by code: `SupportHandIK.twistShare`, `ArmPoseProfile.twistOnForearm`.

What is recorded about the wrist:

- `art/hero_base_20261120/build/build.json:13-26`: left Hand joint was at 267.6 mm from the elbow, the narrowest forearm section (the real wrist) at 287.5 mm; the joint was **moved 19.9 mm** to the wrist and 894 vertices re-weighted. Right: joint 274.5, wrist 277.5, not moved.
- Why (`art/hero_base_20261120/build/build_hero.py:79-82`): "The auto-rig put the left Hand joint 20 mm up the forearm (the wrist band is on that arm)".
- The **wrist band is part of the body mesh and texture**, not an object: "a slim band with a cyan light on the left wrist" (`art/hero_base_20261120/README.md:15`); concept prompt: "a slim matte-black band on the left wrist with a tiny cyan indicator light" (`art/hero_base_20261120/concept/p_hero_sheet_v1.txt:9`). It is in `PlayerSkin` on both `colonist.glb` and `TS_FPArms.glb`. Field gloves cover it: "The body's left wrist band is under the cuff" (`art/hero_base_20261120/armour/README.md:181`).
- Hand size: wrist to middle knuckle 135 mm, finger radius about 13.5 mm, thumb 15-17 mm at file scale (`art/hero_base_20261120/PROGRESS.md:25-26`).
- In the saved scene nothing is parented under the body's `LeftArm` (Transform 2075606640), `LeftForeArm` (2075606639) or `LeftHand` (2075606638). Scene children exist only under `RightHand` (`Berms held pistol`, `Berms held rifle`), `Spine` (gear socket groups), the belt bone and the rig root (skinned armour and gear).

## 6. LatticeWristVisuals (`A/Scripts/Combat/LatticeWristVisuals.cs`)

What it is today: one rigid model instanced four times, plus a 0.65 s "glance at the wrist" when a personal app opens. Created at runtime by `CityHud` (`A/Scripts/CityHud.cs:118-119`) on the GameSession object. Order 620, `sealed`, `DisallowMultipleComponent`.

### 6.1 The model

- `Resources.Load<GameObject>("Lattice/WristProcessor")` (13, 148) → `A/Resources/Lattice/WristProcessor.glb` (99,732 bytes; glTFast import, guid 7e1befc3…). Generated by `python3 art/lattice_wrist_20261124/build_processor.py` (143 lines, pure Python, writes the GLB directly; `art/lattice_wrist_20261124/README.md:5`).
- Two nodes, both at the origin, both meshes: **`Wrist strap`** and **`Controller housing`**. The code and a test look these up **by name** (206, 208; `A/Tests/Editor/LatticeWristVisualTests.cs:16-17`).
- Model axes: **+Y dorsal, +Z from elbow to fingers** (`build_processor.py:4-5`). The origin is on the forearm's axis (the strap ring is centred on it), not on the skin.
- Size, authored metres (shown 4 % smaller because it inherits the rig's 0.9585 scale): strap ring 103 × 85 mm outside, 41 mm along the arm; housing footprint 87 × 90 mm, from 36 to 73 mm above the arm axis; lens 56 × 50 mm at 69-72 mm; "phosphor" traces at 72 mm; a 4 mm link emitter.
- 1,320 triangles (strap 768, housing 552). **Vertex attributes are POSITION and NORMAL only: no UVs, no textures.** Eight flat PBR materials made by the importer from the GLB: `Oxidised case`, `Bronze edge`, `Blackened steel`, `River canvas webbing`, `Green lens`, `Phosphor`, `Link emitter`, `Stitching`. Emissive factors are low (phosphor (0.10, 0.51, 0.19), link (0.16, 0.55, 0.48)); no light is emitted into the scene (`art/lattice_wrist_20261124/README.md:3`).
- Look today: canvas strap, bronze housing, green phosphor screen. The concept images show a larger dark angular device with a cyan screen and orange indicator lights.

### 6.2 Mounting (`Attach`, 176-189)

- Parent: the arm's `LeftForeArm` bone. Instance name `Lattice wrist processor`.
- `localPosition = axis × (Hand.localPosition.magnitude × 0.79)` (`WristFraction`, 17, 182): 79 % of the way from elbow to wrist. Derived: 0.227 m from the elbow at file scale (0.218 m in game), i.e. about 60 mm short of the wrist joint and therefore above the body's painted wrist band.
- `localRotation = Quaternion.LookRotation(axis, Dorsal)` (183): model +Z along the forearm, model +Y to the dorsal constant.
- Every child takes the forearm bone's layer (184); on the ViewModel layer its renderers stop casting shadows (185-187).
- Instances (142-169): `bodyProcessor` (third-person body), `pistolProcessor` and `rifleProcessor` (the two view-model arms rigs, found through `combat.viewModel`/`combat.rifleViewModel` and their `ViewModelArmsRig.arms`), and `checkProcessor` (on the cloned check rig). Binding waits until `session.Device != null` and `combat` exist (144).
- Visibility (100-104): worn = `session.Character.Equipped("implant_wrist") != null`. Body instance shown when worn **and not first person**; the two view-model instances shown when worn (they are only seen while that view model is visible).
- Armour fit (191-210): fit 2 if `armour_arms` is equipped, else 1 if `armour_hands`, else 0. `Wrist strap` local scale (1, 1.08, 1.31 in X and Y); `Controller housing` lifted 0, 3 or 18 mm along model +Y.

### 6.3 The wrist check (the thing a held "raise" would replace)

Trigger and release (`CityHud.cs:428-435`): `BeginCheck()` when the state goes Play → a personal app; `FinishShellReveal()` when switching between personal apps; `CancelCheck()` when leaving them.

- `BeginCheck` (62-69) does nothing under Reduced Motion or in photo mode.
- Timing (14, 311-316), **unscaled time**: weight rises with a smoothstep to 1 at 0.17 s, holds to 0.42 s, returns to 0 at 0.65 s, then cancels itself (123). It is a one-shot; it does not stay up while the app is open.
- Cancels if not worn, Reduced Motion, photo mode, or the player is dead (107-111).
- Hands busy (113-120): first person = a weapon view model still visible; third person = `combat.Armed && weaponPose.Weight > 0.12`. While busy the UI is shown at once; the check is abandoned if the pose had started or the wait exceeds 0.45 s (`MaxWeaponWait`).
- UI coupling: `Bind(session, setShellOpacity)` (54-60); `CityHud` passes a callback that sets `modal.style.opacity`. In third person the modal fades from 0.08 at 0.22 s to 1 at 0.42 s (`ThirdPersonRevealOpacity`, 305-309; 134-138). In first person it is opaque at once (68, 127).

First person (`BuildCheckRig` 212-234, `PoseFirstPerson` 236-264):

- Builds once an object `First-person Lattice check` under the session object and **clones the pistol view model's `Player arms rig`** (or the rifle's if there is no pistol rig) into it, scale = the source's lossy scale. Every `Behaviour` in the clone is disabled except `ViewModelArmourMirror` (226-227); that includes its `Animation`, `PlayerHandGrip` and both `SupportHandIK`.
- Each frame: the root goes to the lens; the rig is shifted so the left shoulder (`LeftArm` bone) sits at lens-space (−0.255, −0.32, 0.06) (246-247); the right arm is pointed down and away (252); the left wrist target runs from lens-space (−0.25, −0.42, 0.41) to the viewport point (0.26, 0.39) at depth 0.44 m (254-258); elbow pole (−0.88 right, −0.47 up) (259); the forearm is rolled so the dorsal side faces the eye (260).
- Shows the root and forces the overlay camera on, FOV copied from the main camera (261-262, 288-293). `FirstPersonViewModel.wristCheck` is set on both view models so their per-frame overlay switch keeps it on (165-166; `FirstPersonViewModel.cs:56, 66`).

Third person (`PoseBody` 266-277, `RestoreBody` 279-286):

- Wrist target = left shoulder + right × 0.22 + forward × 0.31 − up × 0.11 in the visual's axes; pole (−0.65 right, −0.75 up); dorsal toward the `Head` bone.
- Saves and restores only `LeftArm`, `LeftForeArm`, `LeftHand` local rotations. No camera change, no body turn, no finger pose.

QA surface: `NativeSnapshot()` (38-52) → `snapshot.json` `lattice.wrist` (`A/Scripts/NativeQa.cs:201-204`): `active`, `firstPerson`, `overlay`, `body`, `pistol`, `rifle`, `bodyMounted`, `pistolMounted`, `rifleMounted`, `checkMounted` (parent **name** must be `LeftForeArm`, line 41), `armourFit`, `blend`, `viewport`. Read by `unity/tools/check_lattice_device_native.py:39-40, 134, 208-229, 332, 392, 395, 403-413, 462`.

### 6.4 Things in it that look fragile (from reading; not run)

- The clone is stateful. `ArmChain.Pose` rotates from the current pose and slerps the hand toward identity each frame (359-366); nothing resets the clone to a rest pose, and its fingers keep whatever pose the source rig had when it was cloned.
- The pistol's `ViewModelArmourMirror` is on `Weapon mount`, which is **outside** the cloned subtree (section 2.1), and the glove and arm-guard copies are saved inactive (`SCENE:693957`, `SCENE:146526`). So a clone made from the pistol rig has no mirror component driving its copies. The art record's claim that the check "reuses … its glove and bracer mirrors" (`art/lattice_wrist_20261124/README.md:11`) would hold for a clone of the rifle rig, whose mirror component is on the arms rig itself. `check_lattice_device_native.py:396` ("06-first-person-guards") only asserts `armourFit == 2` and the screen being visible.
- The record itself says: "The attachment, skin clearance and pose still need that in-game review" (`art/lattice_wrist_20261124/README.md:13`).

## 7. All pose-affecting scripts in execution order

Per rendered frame. "Body" = the third-person colonist; "VM" = first-person view models.

| Phase / order | Script | Target | Writes | Reads |
| --- | --- | --- | --- | --- |
| FixedUpdate | `PlayerMotor` (`PlayerMotor.cs:60-93`) | Body | controller position; `visual.rotation` (TalkYaw > FaceView > move direction); calls `ActorAnimation.SetGroundMotion` | `view`, input, `Blocked`, `Talking` |
| Update | `PlayerCombat` (`PlayerCombat.cs:397-430`) | Body | shows/hides `heldPistol`, `heldRifle`; `follow.aimMode`; `motor.FaceView`, `FaceYaw`, `SpeedScale` | state, input |
| Update | `PlayerWeaponPose.Update` (78-99) | Body | layer-5 state weights (`pistol_hold`, `rifle_hold`, `rifle_carry`); `Weight`, `CarryWeight` | `combat.Armed`, `Aiming`, `LastShotTime` |
| Update | `LatticeWristVisuals.Update` (93) | Body | restores `LeftArm`, `LeftForeArm`, `LeftHand` if it posed them last frame | — |
| Update | `PlayerArmourVisuals`, `PlayerGearVisuals` | Body | piece `SetActive` on character change | `CharacterModel` |
| (engine) | legacy `Animation` | Body, VM arms | every curve-bearing bone of the playing clips; layer 5 over layer 0 from `Spine02` down | — |
| Late −20 | `ArmPoseCorrector` | Body (and 17 NPC actors) | collarbones, upper arms, forearms, hands | `ActorAnimation.CurrentClip`, `PlayerWeaponPose.Weight`, `combat` |
| Late 0 | `PlayerMotor.LateUpdate` | Body | `visual` position/rotation (interpolated) | `PlayerRenderPose` |
| Late 0 | `PlayerWeaponPose.LateUpdate` | Body | spine ×3, held weapon rotation, `RightHand` | `view.transform.forward` |
| Late 0 | `PlayerHandGrip` ×3 | Body, both VM arms | 30 finger bones each, absolute | `combat.Armed`, `RifleActive`, `weaponPose.Weight` |
| Late 0 | `ActorLookAt` | NPCs | neck, head | — |
| Late 0 | `FollowCamera` | Camera | main camera transform and FOV; player shadow-only switch | `PlayerMotor.RenderPosition`, input, `ConversationCamera` |
| Late 0 | `FirstPersonViewModel` ×2 | VM | weapon mount transform; `Visuals` active; overlay camera enabled and FOV; hold clip play | `follow.FirstPerson`, `combat`, state, `viewCamera.transform` |
| Late 0 | `ViewModelArmourMirror` ×2, `PlayerGearVisuals.LateUpdate`, `CameraConfineZone` | VM, Body, Camera | visibility; shadow mode of modules; `follow.Confined` | — |
| Late 20 | `ArmPoseFingerPass` | Body | both arms and left hand (pistol aim IK); finger curl and spread | `PlayerWeaponPose.Weight`, `view` |
| Late 60 | `NightActorLighting` | — | lighting only (not pose) | — |
| Late 450 | `ViewModelArmsRig` ×2 | VM | arms rig root | camera transform, `AimBlend`, `DrawBlend`, weapon transform |
| Late 500 | `SupportHandIK` ×5 | Body left arm; VM both arms ×2 | upper, lower, hand of its chain | grip transforms, `scaleByAim.Weight` |
| Late 620 | `LatticeWristVisuals.LateUpdate` | Body left arm, or the cloned check rig | see section 6 | state through `CityHud`, `follow.FirstPerson`, `weaponPose.Weight` |
| Late 900 | `AssemblyCameraBlendOut` | Camera | main camera transform and FOV during the bench hand-back | pose FollowCamera wrote |
| Late 950 | `ArmsReviewRig` | Camera (dev) | main camera transform and FOV | — |
| Late 1000 | `PhotoMode` | Camera | main camera transform and lens while open | — |
| render | `CameraImpulse` | Camera | transient offset during the base camera's render | trauma |

## 8. What the tests assert about hands and poses

Edit Mode (`A/Tests/Editor/`):

| Test file | Asserts |
| --- | --- |
| `RifleHandsTests.cs` (7 tests) | `ViewModelArmsRig.Pose`: follow 0 with equal anchors gives exactly `camPos + camRot × anchor` and `camRot × anchorRot` (13-20); aim blends linearly between hip and aim anchors (22-32); follow 1 keeps the arms rigid relative to the weapon (34-45); follow 0.6 moves 60 % (92-97). `SupportHandIK.TwistDegrees` is signed swing-twist (47-54). `SupportHandIK.Solve` with `twistShare` 0.6 keeps the hand on the target within 2 mm and 0.05° and moves 60 % of the twist to the forearm (56-81). `ViewModelArmsRig.FollowFor` values (83-90). |
| `FPHandsV2Tests.cs` (1 test, opens the saved scene) | Exactly one non-rifle `FirstPersonViewModel` (20). With `FP hands v2` inactive: at least one enabled SkinnedMeshRenderer under the view model that is not under `vm.pistol` and whose name does not start with `FP armour`; each uses a material named `PlayerSkin` and casts no shadows (26-33). A `PlayerHandGrip` under the view model with `pistolRight.Length == rightFingers.Length` and `pistolLeft.Length == leftFingers.Length` (34-37). **Exactly two** `SupportHandIK` whose `pistolGrip` is a child of `vm.pistol` (38-39). `ViewModelArmsRig.arms` set and different from `vm.rig` (40-41). |
| `PlayerRenderPoseTests.cs` (7 cases) | `PlayerRenderPose` interpolation: even motion at 30/60/144 fps against 50 Hz steps (9-39); no extrapolation (41-52); shortest-arc yaw (54-61); teleport clears history (63-77). `PlayerMotor.LateUpdate` never moves the controller root, places `visual` at `RenderPosition + authored offset`, and `OnDisable` restores the authored local offset and the simulation rotation (79-113). Uses reflection on the private field `renderPose` and the private methods `OnEnable`, `LateUpdate`, `OnDisable` (95-96, 117-120). |
| `LatticeWristVisualTests.cs` (3 tests) | `Resources/Lattice/WristProcessor` loads; at least 2 MeshFilters with meshes; children named `Wrist strap` and `Controller housing`; **no colliders** (9-19). `ThirdPersonRevealOpacity(0.17) < 0.1`, `(0.32)` in 0.4-0.6, `(0.42) == 1` (21-26). `CheckWeight`: 0 at ≤ 0, 0.35-0.6 at 0.08, exactly 1 at 0.25, 0.4-0.7 at 0.52, 0 at 0.65 (28-36). |
| `CharacterFeelTests.cs:79-102` (opens the scene) | `PlayerWeaponPose` present with `aimClip`, `mixRoot`, `rightHand`. `combat.viewModel` has `rig`, `pistol`, `muzzle`, `flash`, `visuals`, `holdClip`, `overlayCamera`, `viewCamera`; `visuals` inactive in the saved scene; **every Renderer under `visuals` is on layer `ViewModel`**; the main camera's mask excludes that layer; **the overlay camera's mask is exactly that layer**; the overlay is in the main camera's stack and is `CameraRenderType.Overlay`. |
| `ArmPoseMathTests.cs` (5 tests) | The pure measures in `ArmPoseMath` (abduction, forward, elbow out, palm facing, soft limits). |
| `CombatVerbsTests.cs` | `ViewModelMotion.StrafeRoll` and `VerbPose` (in `A/Scripts/Combat/CombatFeel.cs:135`). |
| `WorldAtmospherePolishTests.cs` | `FollowCameraFeel` FOV maths (15 references). |
| `CraftingSliceTests.cs:166-180` | `FollowCamera.ApplyShotKick` pitch arithmetic, the −70 aim clamp, and no-op under `FixedView`. |
| `ShowcaseCameraTests.cs` (21), `InterfacePresentationTests.cs` | `ConversationFraming` maths; dialogue layout rule against `ConversationCamera` state. |
| `HomeJournalHotbarTests.cs:266` | The home prefab has a `CameraConfineZone`. |
| `SaveGameTests.cs:355` | A legacy save loads with `implant_wrist == "lattice_wrist_processor"`. |

Editor verifies (not NUnit, run as batch steps): `MainCharacterInstall.Check` (`A/Editor/MainCharacterInstall.cs:177-278`: mesh from `colonist.glb`, 40k-90k triangles, ≥ 24 bones including `LeftHand`/`RightHand`, layer 8, idle height 1.8 m ± 1 cm, held pistol and rifle under `RightHand`, `mixRoot` named `Spine02`, spine list `Spine02, Spine01, Spine`, hold clips bind to every path, a view model with hands, no missing references); `RifleHandsPass20261120 verify` (44 reference values incl. pistol view-model offsets/IK/grips and `PlayerWeaponPose` settings: `art/rifle_hands_20261120/README.md:138-140`; a deliberate change needs `--steps rebaseline --keys …`, `:313-331`); `CharacterArmsPass20261120 verify` (18 correctors bound, idle arm lean within 2° of profile: `art/character_arms_20261120/README.md:332-334`); `HeroBasePass20261120 verify`.

Native checks: `unity/tools/check_rifle_quest.py:358-368` (rifle view model weapon-driven, grips named `RH shooting grip` / `RH support grip`, both hands within 2 cm at hip and aiming, from `RifleHandsQa`, `A/Scripts/Combat/RifleHandsQa.cs`); `unity/tools/check_lattice_device_native.py` (section 6.3); `unity/tools/capture_rifle_hands_native.py`, `capture_character_arms_native.py` (captures).

## 9. Extension points worth building on

| Hook | Where | Use |
| --- | --- | --- |
| Compose-over-pose pattern | `FollowCamera.cs:130-132` → `ConversationCamera.Compose` (`ConversationCamera.cs:86`) | A second reframing that never touches yaw/pitch/boom and blends back exactly. `ConversationFraming` has the shoulder-shot maths for either side. |
| Hand-back blend | `AssemblyCameraBlendOut.Begin(lens, from, fromFov, seconds)` (`AssemblyCameraBlendOut.cs:15`) | Eases from any saved pose to wherever FollowCamera is now. |
| Ownership flag | `CinematicCamera` (`CinematicCamera.cs:11-15`) | Suppresses shake; a new owner must add its flag. |
| Restore ledger | `RestoreLedger`, `CameraState` (`PhotoModeModel.cs:171-199`) | Undo steps replayed in reverse. |
| Transient depth of field | `TransientVolume` (`TransientVolume.cs:19-61`) | Blur the world behind a workspace without touching the grade. |
| Overlay keep-alive | `FirstPersonViewModel.wristCheck` + `LatticeWristVisuals.FirstPersonCheckVisible` (`FirstPersonViewModel.cs:56, 66`; `LatticeWristVisuals.cs:36`) | The only way to keep the overlay camera on with no weapon visible. |
| First-person arm without a weapon | `LatticeWristVisuals.BuildCheckRig`/`PoseFirstPerson` (212-264) | Working precedent: clone of the arms rig, shoulder placed in lens space, left arm IK with dorsal-to-eye roll. |
| Public two-bone IK | `SupportHandIK.Solve(Transform target, float w)` (`SupportHandIK.cs:38`) with `poleHint` and `twistShare` | Usable on any three-bone chain without `combat`. |
| Mount rule | `LatticeWristVisuals.Attach` (176-189), `Dorsal`, `WristFraction` (15-17), `Fit` (202-210) | Forearm frame and armour fit already measured for this rig. |
| State edges | `CityHud.cs:428-435` | The existing begin / switch / cancel calls for personal apps. |
| UI reveal callback | `LatticeWristVisuals.Bind(owner, Action<float>)` (54) | The pose drives the window's opacity. |
| Upper-body clip layer | `PlayerWeaponPose.Hold` (69-77) | Legacy layer + mixing transform. |
| Body turn | `PlayerMotor.TalkYaw`, `TalkYawSnap` (`PlayerMotor.cs:31-32, 87`) | Turn the colonist to a yaw; Reduced Motion snap. |
| Steering split | `PlayerMotor.view`, `PlayerCombat.view`, `PlayerWeaponPose.view` (as `ArmsReviewRig.cs:29-31` swaps them) | Camera can leave the steering frame. |
| Weapon state read-outs | `PlayerWeaponPose.Weight`, `CarryWeight`; `FirstPersonViewModel.Visible`, `AimBlend`, `DrawBlend`; `PlayerHandGrip.LeftWeight`; `combat.Armed`, `RifleActive` | Decide when the left hand is free. |
| QA read-out | `LatticeWristVisuals.NativeSnapshot` (38-52) | Native checks already poll it. |

## 10. What must not break

1. **Layer contract.** Main camera mask excludes layer 9; overlay mask is exactly layer 9; overlay is in the stack as an Overlay camera; every renderer under a view model's `Visuals` is on layer 9 (`CharacterFeelTests.cs:92-100`). Photo mode and the bench camera clear and restore the stack (`PhotoMode.cs:160-167`, `AssemblyCameraRig.cs:47-52`).
2. **Overlay camera switching.** Both `FirstPersonViewModel`s set `overlayCamera.enabled` every LateUpdate (`FirstPersonViewModel.cs:108`). Anything new drawn on layer 9 that is not reported through `OverlayWanted()` will be switched off on the next frame. The native check requires the overlay off while unarmed and idle (`check_lattice_device_native.py:392`).
3. **Overlay camera limits.** Near 0.01, far 4 m, no shadows, no post-processing, no antialiasing, FOV copied from the main camera. Content on layer 9 gets none of the main camera's bloom, depth of field or TAA (serialized settings; the visual consequence was not checked in a build).
4. **Body hiding list.** `FollowCamera` hides only renderers that existed under `Player` at `Awake` (`FollowCamera.cs:80-82`). A renderer added to the body later is visible from inside the head in first person unless its owner handles it (as `LatticeWristVisuals.cs:102` and `PlayerGearVisuals.cs:66-88` do).
5. **`FollowCamera` yaw, pitch, boom are gameplay state.** Movement direction (`PlayerMotor.cs:66`), the shot ray, `FootstepAudio`, saves and respawns read or write them. Reframe by overlay or by a full take-over with restore; do not edit them for presentation.
6. **`aimMode` is rewritten every Update** by `PlayerCombat.cs:408`.
7. **Rig names.** Bones are found by name: `LeftArm`, `LeftForeArm`, `LeftHand`, `RightArm`…, `Head` (`LatticeWristVisuals.cs:155, 333`); `Spine02`, `Spine01`, `Spine`, `RightHand`, `neck` (`MainCharacterInstall.cs:194, 235-237`); finger names with `_01_`/`_02_` and the `thumb`/`index` prefixes (`PlayerHandGrip.cs:73-74`). The body and the arms rig must keep identical bind poses (the armour installer refuses a piece whose bind poses differ by more than 0.01: `art/hero_base_20261120/README.md:69-70`).
8. **`colonist.glb` and `TS_FPArms.glb` keep path and GUID**; `MainCharacterInstall`, `PlayerFace20261003`, `RifleHandsPass20261120`, `CharacterArmsPass20261120`, `TutorialSetInstall` rebuild scene objects from them and overwrite Inspector edits. Order of re-runs: rifle-hands `rollback` → `MainCharacterInstall` → arms → rifle-hands `install` → rebaseline (`art/hero_base_20261120/README.md:71-73`).
9. **Wrist processor asset contract** while `LatticeWristVisuals` and its test exist: `Resources/Lattice/WristProcessor` loadable, ≥ 2 meshes, children named `Wrist strap` and `Controller housing`, no colliders, model +Y dorsal and +Z toward the fingers, origin on the forearm axis.
10. **Wrist check maths under test.** `CheckWeight` and `ThirdPersonRevealOpacity` values at fixed times (section 8). Changing the timing means changing those tests and `check_lattice_device_native.py:215` (waits for `blend >= 0.97`).
11. **`NativeSnapshot` keys** and the `LeftForeArm` parent-name rule (`LatticeWristVisuals.cs:41-51`) are read by the native Lattice check.
12. **Save ids.** Slot `implant_wrist`, item `lattice_wrist_processor`, slots `armour_arms`, `armour_hands`.
13. **Reduced Motion.** Wrist check skipped (`LatticeWristVisuals.cs:64, 107`; asserted natively at `check_lattice_device_native.py:462`); conversation camera cuts; sway, bob, FOV kicks and shake off.
14. **Weapon hand-off.** First person: an app opening lowers the weapon over 0.28/0.35 s before the overlay is free; the check waits at most 0.45 s (`LatticeWristVisuals.cs:14, 113-120`). After closing, the weapon must come back onto its solved grips (`check_lattice_device_native.py:408-413`; rifle hands within 2 cm, `check_rifle_quest.py:361, 368`).
15. **Pose restore.** Anything that poses body bones after order −20 must leave them as the Animation or `PlayerHandGrip` will rewrite them, or restore them itself (`LatticeWristVisuals.RestoreBody`), or `ArmPoseCorrector.Guard` will take the posed value as the new base (`ArmPoseCorrector.cs:254-268`).
16. **`PlayerMotor` presentation.** `LateUpdate` moves only the `visual` child and `OnDisable` restores it (`PlayerRenderPoseTests.cs:79-113`); the test reaches private members by name (`renderPose`, `OnEnable`, `LateUpdate`, `OnDisable`).
17. **`FPHandsV2Tests` structure.** One non-rifle view model; its arms renderers use `PlayerSkin`, no shadows; exactly two `SupportHandIK` with a `pistolGrip` under `vm.pistol`; any extra SkinnedMeshRenderer added under the pistol view model must be named `FP armour…` or sit under `vm.pistol`, or it will be tested as "arms".
18. **Photo mode and the bench** take the whole camera and restore it through ledgers; a new camera owner must yield to them (`PhotoMode.CanOpen` requires state Play, so photo mode cannot open over an app today: `PhotoMode.cs:102-103`).
19. **The game does not pause in personal apps** (`GameSession.cs:806`); droids, weather and survival meters keep running while the wrist is up. The brief asks for an explicit decision before changing that.
