# Unreal core: notes, deviations and open issues

Area: `unreal/Ashfall/` project files, `Config/`, targets, `Source/Ashfall/{Ashfall.*,Core,Player,Qa}`. Written 1 December 2026.

**Status: written and checked line by line against the UE 5.9.0 preview 2 headers in `UE_ROOT`. Not compiled, not run.** Nothing was built, cooked or launched (machine rules; about 13 GB free disk).

## Project

- `EngineAssociation` is `"5.9"`. On Linux, `FDesktopPlatformLinux::EnumerateLauncherEngineInstallations` reads `~/.config/Epic/UnrealEngine/Install.ini`, keeps the `[Installations]` keys that start with `UE_` and strips that prefix. Dawn's file has `UE_5.9=/home/teknetik/Downloads/Linux_Unreal_Engine_5.9.0_preview-2` (written by the engine from `Engine/Build/InstalledBuild.txt`), so `"5.9"` resolves to this install without a launcher and without a per-machine GUID. The templates ship with `""`, which makes the editor ask on first open. If the engine moves, the editor rewrites that key on its next launch; running UBT or the editor with an explicit project path works regardless.
- Plugins enabled: EnhancedInput, CommonUI, Interchange (runtime + editor), and editor-only (`TargetAllowList: Editor`): PythonScriptPlugin, EditorScriptingUtilities, ToolsetRegistry, ModelContextProtocol, EditorToolset, SceneCaptureToolset, AutomationTestToolset, PerfToolset, ConsoleToolset, InputToolset. All six requested toolsets exist in 5.9 under `Engine/Plugins/Experimental/Toolsets`; none is on by default (ModelContextProtocol is, but is listed explicitly). SceneCaptureToolset pulls in MediaToolset as a dependency.
- `Ashfall.Build.cs`: every requested module exists in 5.9 (none dropped). `PublicIncludePaths.Add(ModuleDirectory)` makes `#include "Game/..."`, `"World/..."`, `"UI/..."` work.
- `DefaultEngine.ini`: Vulkan SM6 only (`-SF_VULKAN_SM5 / +SF_VULKAN_SM6`, as the template), Lumen GI and reflections with software tracing against mesh distance fields (`r.Lumen.HardwareRayTracing=False`, `r.Lumen.TraceMeshSDFs=1`), VSM, Nanite, `r.AllowStaticLighting=False`, distance fields, TSR (`r.AntiAliasingMethod=4`), near clip 8 cm (Unity Main Camera 0.08 m). Shader workers: `PercentageUnusedShaderCompilingThreads=75` (5 of 20 threads) plus the SCW memory-pressure cap (`bForceUseSCWMemoryPressureLimits`, 14 GB editor/cooker + 10 GB OS, 1 GB per worker) and `r.ShaderCompiler.MaxJobCacheMemoryMB=2048`. These keys are the ones `ShaderCompiler.cpp` reads from `[DevOptions.Shaders]`; there is no absolute worker-count key.
- `DefaultGame.ini` also has `+DirectoriesToAlwaysCook=(Path="/Game/Ashfall/Ported/Characters")`, because the character loads its mesh and clips by convention path with no hard reference.
- `DefaultInput.ini` removes the engine's 0.07 mouse axis scale, smoothing and FOV scaling (Enhanced Input applies `AxisConfig` sensitivity to mouse keys as a Scalar modifier, `IEnhancedInputSubsystemInterface::ApplyAxisPropertyModifiers`), so Look arrives in raw counts and the C++ applies Unity's 0.13 degrees per count. Mouse Y is positive upwards in both engines (`FSceneViewport`: `MouseDelta.Y -= CursorDelta.Y`).

## Unity values translated (source: `PlayerMotor`, `FollowCamera`, the Player's CharacterController and Main Camera in `AthenHill.unity`)

| Unity | Unreal |
| --- | --- |
| walkSpeed 3.4, runSpeed 6 m/s (Left Shift) | `WalkSpeed` 340, `RunSpeed` 600 cm/s (`MaxWalkSpeed` switched per frame) |
| gravity 22 m/s², jumpHeight 1.2 m | `GravityScale = 2200 / |world gravity|`, `JumpZVelocity = sqrt(2·2200·120) = 726.6` cm/s |
| terminal fall 35 m/s | `MaxFallSpeed` 3500, clamped in Tick |
| turnSpeed 14 (slerp 1-exp(-14dt) towards the input direction) | same formula on the actor rotation; `bOrientRotationToMovement` off |
| velocity set directly, full air control | `MaxAcceleration`/braking 20000 cm/s², `AirControl` 1, `FallingLateralFriction` 0 |
| CharacterController height 1.8, radius 0.35, stepOffset 0.3, slopeLimit 45 | capsule half height 90, radius 35, `MaxStepHeight` 30, walkable floor 45° |
| boom 4.2, maxBoom 10, zoomStep 0.7 per notch, snap to first person under 0.05 | `Boom` 420, `MaxBoom` 1000, `ZoomStep` 70, snap under 5 cm |
| targetHeight 1.5, firstPersonHeight 1.65 (lerped by clamp01(boom m)) | same, spring arm socket height set per frame |
| sweepRadius 0.23, min 0.12, hit − 0.04, recoverySpeed 7 | own sphere sweep (ECC_Camera); snaps in, eases out at 7 |
| sensitivity 0.13 °/count, pitch ±80, invertY, default yaw −90 pitch 17 | `LookSensitivity`, `PitchLimit`, `bInvertY`, `SensitivityScale`, `DefaultViewYaw/Pitch` |
| body hidden (shadow kept) when the lens is within 0.65 m | `SetHiddenInGame` + `bCastHiddenShadow` |
| Main Camera vertical FOV 50 | horizontal 79.32° at 16:9 |
| colonist rig scale 0.95854, soles +2.37 cm, stride speeds walk 1.6 / run 4.65 m/s, idle ≤ 0.05 m/s | `MeshUniformScale`, `MeshSoleOffset`, `WalkStrideSpeed`, `RunStrideSpeed`; mesh yaw −90 (glTF +Z imports as Unreal +Y) |

## Deviations from the contract and from Unity

1. **QA command field is `action`, not `name`.** Unity `NativeQa` and `native_client.py` send `{"action": ..., "id": ...}`; the bridge reads `action` and passes it as `Name` to `UAshfallSessionSubsystem::HandleQaCommand`. Ids are validated as in Unity (1–64 of `[A-Za-z0-9_-]`, else `bad_id`). `ack.json` is `{ "id", "success", "error": null | { "code", "message" } }`, as Unity writes it.
2. **`profile.json` keeps Unity's per-frame array** (`dt`, `draws`, `tris`, `mainMs`, `renderMs`, `cpuMs`, `gpuMs`, `speed`, …; −1 = unavailable), because the harness (`qa.py summarize_profile`) reads `dt` itself. NativeQa never wrote a summary; the requested p50/p95/p99/max, counts over 50/100 ms, GPU frame time and memory go to a new `profile-summary.json`. GPU time is `RHIGetGPUFrameCycles(0)`; it may read 0 (reported as −1/null) until GPU stats are enabled on Vulkan; not verified.
3. **`capture`** writes `<qa dir>/<basename(name)>.png` like Unity, or an explicit `path`, includes UI (`FScreenshotRequest::RequestScreenshot(path, bShowUI=true, false)`), and acknowledges only once the file exists and its size held for a frame (10 s timeout → failure). No other command is read while a capture is pending.
4. **`setActive`** keeps Unity's `{prefix, active}` and writes `set-active.json {prefix, active, changed}`; it also accepts `tag` or `label`. Prefix matches the actor's name-or-label **or any actor tag**; the importer tags every placed actor with its Unity name (container actors: the Unity root name), which is what matches outside the editor. Deactivation hides, removes collision and stops ticking, and remembers the previous state for re-activation.
5. **`timeState`** writes `time-state.json {hour, paused, speed}`, `speed` from `UAshfallTimeSubsystem::GetTimeScale()` (fix round, now in the contract).
6. Also implemented because the harness uses them: `cameraYaw`, `cameraPitch`, `cameraBoom` (metres), `memorySnapshot`. `uiSnapshot` is offered to the session first; if nobody handles it the bridge writes a placeholder `ui-layout.json` so `native_client.snapshot()` still works. `quit` acknowledges, then `FPlatformMisc::RequestExit(false)`.
7. `view` finds an `ACameraActor` by tag, then by name-or-label; `"follow"` returns to the pawn. Unity's player-relative `character`/`portrait` review cameras are not reproduced.
8. `--athen-qa-background` is parsed and reported (`environment.json runInBackground`); Unreal games keep running unfocused by default, so it changes nothing.
9. `environment.json` has `engine` and `buildConfiguration` instead of `unity`; other names as Unity. `quality` is the Scalability single level (−1 = custom).

## Snapshot (`snapshot.json`, every 0.1 s, Unity space)

`frame`, `width`, `height`, `fps` (0.5 s window, as AthenDebugBridge), `frameMs`, `draws`, `triangles`; `player {position (feet), grounded, speed (m/s), yaw, sprinting, blocked}`; `camera {yaw, pitch, boom, distance (m), firstPerson, playerHidden, position (actual view), fieldOfView (vertical), view}`; `cursor {lockState "Locked"|"None", visible, looking, freed, modal}`; `interaction {prompt, target}`; `time {hour, paused}`; `qa {profiling, saveDir}`; then `UAshfallSessionSubsystem::AppendQaSnapshot`, which merges its fields (npc, node, choices, shop, flags, and its own `prompt`) into the existing `interaction` object (fix round: the bridge no longer patches anything afterwards).

## Spawn and space

- The importer places `APlayerStart` at its capsule centre (Unity `playerSpawn` + `units.PLAYER_START_HALF_HEIGHT_CM`, 92 cm), the Unreal convention, so `AAshfallGameMode` adds no offset (fix round: the earlier lift would have doubled it). `reset` returns to the first `APlayerStart`'s feet (location minus its capsule half height; else the BeginPlay position), yaw −90, pitch 17, follow view.
- Player yaw/pitch are stored in the Unity FollowCamera convention; Unreal control yaw = Unity yaw + 90, pitch negated (`FAshfallUnitySpace`).
- `FAshfallUnitySpace` implements section 2 (positions, directions, `(x,y,z,w) → (−x,z,y,w)`, facing +90° local yaw, vertical↔horizontal FOV).

## Character and input

- The Cancel action has `bTriggerWhenPaused = true`, so Escape reaches `OnCancelPressed` while `SetGamePaused` holds the pause screen.
- Enhanced Input objects are created at run time (`IMC_Gameplay` priority 0: WASD/arrows, Mouse2D, Left Shift, Space, E, wheel, Left Alt; `IMC_UI` priority 1: Escape and 1–6). A modal window (controller `SetModalOpen` or `UAshfallSessionSubsystem::IsModalOpen()`, polled every tick) removes the gameplay context, blocks the character and frees the cursor. Left Alt frees the cursor in play. The cursor also unlocks when the application is not foreground (Unity `Application.isFocused`). Look is ignored for 2 frames after re-locking (Unity `settleFrames`).
- Delegates (native multicast): `AAshfallCharacter::OnInteractionTargetChanged(AActor*)`, `AAshfallPlayerController::OnNumberKeyPressed(int32 1..6)`, `OnCancelPressed()`. `GetInteractionTarget()` returns `AActor*`.
- Interaction: every 0.5 s the level is scanned for actors implementing `IAshfallInteractable` (C++ implementations only); every frame the best one within `GetInteractionRadius()` (horizontal, from the feet) and ±2.5 m vertically is chosen, favouring the view direction; targets behind the view count only within 60 cm.
- Mesh and clips: explicit `CharacterMesh`/`IdleAnimation`/`WalkAnimation`/`RunAnimation`, else the mesh already on the component, else the convention `/Game/Ashfall/Ported/Characters/colonist/SK_colonist`, `A_colonist_{idle,walk,run}`. The player pawn is spawned by the game mode, never placed, so the importer cannot set it: C++ applies `MeshUniformScale` 0.9585, `MeshSoleOffset` 2.37 cm and `MeshYaw` −90 (the characters.json values) **only when it assigns the mesh itself**; a mesh already on the component (a placed or importer-configured instance) keeps its scale, offset and yaw. Without an `AnimClass` the clips play in single-node mode, rate = speed / stride (Unity ActorAnimation). `UAshfallLocomotionAnimInstance` exposes `Speed` (m/s), `bIsInAir`, `bIsRunning`, `bIsMoving`, `PlayRate` for a later ABP.

## Collision

- `AAshfallColliderSet` builds transient Box/Capsule/Sphere components (profile `BlockAll`, static, no overlap events, hidden) in `OnConstruction` and, for loaded/PIE/cooked actors, in `PostInitializeComponents`. Collider transforms are relative to the actor: place it at the origin with identity rotation and scale. Capsules run along local Z and `HalfHeight` includes the cap (Unity height × 50 cm). Call `RebuildColliders()` after editing the arrays from Python.
- The camera sweep uses `ECC_Camera` and skips shapes it starts inside (Unity SphereCast behaviour); `collider.mesh` actors block the camera channel per the contract.

## Open issues and compile risks

- Not compiled. Most likely trouble spots: the payload `BindAction(..., &OnNumber, Number)` overload choice; `UINTERFACE(MinimalAPI, BlueprintType)` with pure-virtual C++ members (as the contract specifies); `FTextureMemoryStats`/`RHIGetTextureMemoryStats` and `GNumDrawCallsRHI` needing the RHI headers in the include order used; template deduction in `FJsonSerializer::Serialize` with the pretty-print writer.
- Wheel: assumes Unity's scroll value was 1 per notch on Linux (0.7 m per notch). If R17 zoomed differently per notch, change `ZoomStep`.
- CommonUI is enabled but no CommonInput platform data or `CommonGameViewportClient` is configured; add them in config if the UI agent uses CommonUI input routing.
- Not reproduced from PlayerMotor: ground-snap spherecast (the movement component's step-down handles it within `MaxStepHeight`), dodge, aim mode, talk-yaw turning, handling approach, load/survival speed scales, the conversation camera and sprint FOV kick (all outside the slice).

## Fix round (1 December 2026)

Cancel triggers while paused; `timeState` speed from `GetTimeScale()`; the snapshot builds `interaction {target, prompt}` before `AppendQaSnapshot` and no longer patches it afterwards; game-mode spawn lift removed to match the importer's capsule-centre player start; notes aligned with the amended section 5. Checked against the game-logic headers: `UAshfallUiSubsystem` binds `OnNumberKeyPressed`/`OnCancelPressed` with `AddUObject` (handlers `void(int32)`/`void()`, matching the native delegates); the HUD polls `GetInteractionTarget()` (`AActor*`); `AAshfallNpc::Interact(AAshfallCharacter*)` matches the interface. Still not compiled.

Remaining: if the session's merge writes its own `prompt` (`InteractionPrompt`, empty unless something calls `SetInteractionPrompt`) over the bridge's, `interaction.prompt` will be empty in snapshots while the HUD shows a prompt. The session should leave `prompt` alone when it has none, or the HUD wording ("E · Talk to Mira") should come from one place.
