# Ashfall UE 5.9 Modernization Results (`modern4`, 5 Dec 2026)

Implemented the top three remaining native Unreal Engine 5.9 capabilities without overwriting or modifying the protected `ashfall` / `port8` or `modern1..3` builds. All changes were packaged cleanly into a separate Linux build:

- **Packaged `modern4` build:** `~/.local/state/ward-programme/unreal-slice/builds/modern4/Linux/Ashfall.sh` (`8.2G` on disk)
- **Protected builds untouched:** `builds/ashfall/` (with `port8 -> ashfall`), `builds/modern1..3/`

---

## Pillar 1 — Motion Matching (`PoseSearch`) + Stride & Orientation Warping (`AnimationWarping`)

- **Plugins & Modules:** Enabled `PoseSearch`, `BlendStack`, `Chooser`, and `MotionWarping` in [Ashfall.uproject](file:///home/teknetik/code/ao2/unreal/Ashfall/Ashfall.uproject) and linked `PoseSearch`, `BlendStack`, `AnimationWarpingRuntime`, `RigLogicModule`, and `CinematicCamera` (+ editor counterparts) in [Ashfall.Build.cs](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Ashfall.Build.cs).
- **PoseSearch Database & Root Motion Synthesis:** [AshfallAnimBlueprintBuilder.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Npc/AshfallAnimBlueprintBuilder.cpp) and [metahuman_motion_matching.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Python/ashfall/metahuman_motion_matching.py) (`ue_pass.sh metahuman-motion-matching modern4-mm4`, `0` errors) synthesized 6 clips across all speed bands (`A_MH_MM_Idle`, `A_MH_MM_IdleAlt1`, `A_MH_MM_IdleAlt2` at `0 cm/s`, `A_MH_MM_WalkSlow` at `150 cm/s`, `A_MH_MM_Walk` at `320 cm/s`, `A_MH_MM_Run` at `600 cm/s` along the MetaHuman `+Y` forward axis) and indexed `PSS_AshfallMetaHuman` + `PSD_AshfallMetaHumanLocomotion` (`EPoseSearchMirrorOption::UnmirroredOnly`).
- **Compiled MetaHuman AnimBlueprints:** Compiled `ABP_AshfallPersonMetaHuman` (`SearchThrottleTime = 0.08 s` for crowd throughput) and `ABP_AshfallPlayerMetaHuman` (`SearchThrottleTime = 0.0 s`) using `UAnimGraphNode_Base::SetPinVisibility(false, OptIdx)` on `Database` before assigning `Node.Database`, wired through `UAnimGraphNode_PoseSearchHistoryCollector`, `UAnimGraphNode_OrientationWarping`, and `UAnimGraphNode_StrideWarping`.
- **Runtime Math & Trajectory:** [AshfallPersonAnimInstance.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Npc/AshfallPersonAnimInstance.h) / [AshfallPersonAnimInstance.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Npc/AshfallPersonAnimInstance.cpp) supply 7-sample (`-0.30..+0.75 s`) mesh-space `FTransformTrajectory` queries (`>= 85 cm/s` moving floor), smoothed `OrientationWarpAngleDeg`, and `StrideWarpScale`, plus CDO database reflection on initialization.
- **Visual Verification:** Packaged `modern4-people2` screenshots (`33-player-walk-side.png`, `34-player-run-side.png`, `31-walker-daro-side.png`) confirm natural mid-stride walking, running, and NPC pedestrian locomotion (resolving an initial RefPose regression caused by `ReconstructNode()` clearing `PinShownByDefault` object defaults).

---

## Pillar 2 — Active-Speaker `RigLogic` Facial Animation + Physical `CineCamera` Optics/DoF

- **Active-Speaker `RigLogic`:** [AshfallMetaHumanFaceAnimInstance.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Characters/AshfallMetaHumanFaceAnimInstance.h) / [AshfallMetaHumanFaceAnimInstance.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Characters/AshfallMetaHumanFaceAnimInstance.cpp) drive speech phoneme/jaw, blink, brow/warmth, and eye-gaze curves (`FAshfallFacialRigMath` + `FAshfallFaceCurveBridgeNode`) into an embedded `FAnimNode_RigLogic`, gated exclusively to the active dialogue speaker (`SetForcedLOD(1)` while speaking; `0` RigLogic cost for the 53 crowd NPCs).
- **Physical `CineCamera` Optics & Rack-Focus DoF:** [AshfallConversationCamera.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Camera/AshfallConversationCamera.h) / [AshfallConversationCamera.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Camera/AshfallConversationCamera.cpp), [AshfallCharacter.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Player/AshfallCharacter.h) / [AshfallCharacter.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Player/AshfallCharacter.cpp), and [AshfallQaBridge.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Qa/AshfallQaBridge.cpp) expose `ConversationCineCamera` (`36 x 20.25 mm` full-frame sensor, `7` diaphragm blades, `f/2.8`, smoothed focus tracking on `subjectHead`).
- **Live & Visual Verification (`modern4-people2`):** Dialogue frame with Linn (`22-conv-linn.png`) verified `cineOpticsActive: true`, `focalLengthMm: 27.82`, `aperture: 2.8`, `rigLogicActive: true`, crisp facial focus, and background/foreground DoF blur; pressing Escape cleanly reset `cineOpticsActive: false` and `rigLogicActive: false`.

---

## Pillar 3 — District Tagging, VSM-Safe ISM Consolidation & MegaLights/Scalability

- **District Tagging & `48 m` VSM-Safe ISM Batching:** [world_optimize.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Python/ashfall/world_optimize.py) (`ue_pass.sh world-optimize modern4-world-opt2`, `0` errors) backed up `L_Ward.umap` first, tagged `1,800` level actors across 6 districts (`Core: 1544`, `OuterBerms: 813`, `Works: 337`, `Growers: 267`, `Freight: 224`, `Karaveen: 73` audited), and consolidated `512` VSM-safe (`is_nanite or not cast_shadow`) ISMs into `241` `48 m` city-block static batches (`ism_components`: `5,401 -> 5,130`, `ism_instances`: `8,808 == 8,808`, `1,742` instances consolidated). Skipping shadow-casting non-Nanite ISMs and shrinking cells from `192 m -> 48 m` eliminated the VSM Non-Nanite Marking Job Queue overflow seen on initial testing.
- **MegaLights & Hardware Scalability Evaluation:** Engine source verification (`Engine/Source/Runtime/Renderer/Private/MegaLights/MegaLights.cpp`) confirmed `MegaLights` strictly requires Hardware Ray Tracing (`r.RayTracing=True`), which conflicts with Dawn's `<= 6 GiB` 12 GB RTX 3060 envelope under software SDF Lumen. [DefaultScalability.ini](file:///home/teknetik/code/ao2/unreal/Ashfall/Config/DefaultScalability.ini) keeps `@0..@3` (`Low..Epic`) within RTX 3060 guardrails (`r.MegaLights.Allowed=0`, `r.Lumen.HardwareRayTracing=0`, `r.SkeletalMeshLODBias=1`, `r.Streaming.PoolSize=1200`, `r.Shadow.Virtual.MaxPhysicalPages=2048`), while `@Cine` unlocks HWRT Lumen, MegaLights (`DownsampleMode=2`, `NumSamplesPerPixel=2`), `r.SkeletalMeshLODBias=0`, and `4000 MiB` texture streaming pools for 24–32 GB GPUs.

---

## Build, Automated Test & Packaged QA Matrix

| Check / Suite | Scope / Build | Result | Notes |
| --- | --- | --- | --- |
| `ue_build.sh AshfallEditor Development` | Editor target | `rc=0` PASS | Zero compile errors |
| `ue_build.sh Ashfall Development` | Game target | `rc=0` PASS | Zero compile errors |
| `python3 -m unittest discover -s unreal/Ashfall/Tools/tests` | Pipeline unit tests ([test_world_optimize.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/tests/test_world_optimize.py) + existing) | `70` tests OK (`skipped=1`) | Verified `classify_district`, VSM merge gate, `48 m` batch keys |
| `ue_test.sh Ashfall.MotionMatching+...` (`modern4-tests4`) | [AshfallModern4Tests.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Tests/AshfallModern4Tests.cpp) + existing | `33` passed, `0` failed, `0` notRun (`39` total) | Verified CDO `FAnimNode_MotionMatching::Database == PSD_AshfallMetaHumanLocomotion`, `0` orphan-pin warnings |
| `modern4-people2` (`check_people.py`) | Final re-packaged `modern4` | `37 / 37` PASS | `0` log errors; game VRAM `~6,214 MiB` (`-437 MiB` vs initial `6,651 MiB`); `cam_avenue` `24.12` w/ vs `25.37 FPS` w/o NPCs |
| `modern4-slice_loop2` (`check_slice_loop.py`) | Final re-packaged `modern4` | `53 / 53` PASS | `0` log errors, `0` tick cycles; game VRAM `~5,621 MiB`; `25.68 FPS` (`37.86 ms` GPU p50) |
| `modern4-start1`, `modern4-start2` (`check_startup.py`) | Initial `modern4` package | `1 / 1` PASS each | Clean startup to frame `600+` |
| `modern4-vehicles` (`check_vehicles.py`) | Initial `modern4` package | `44 / 44` PASS | Clean Yard Mule / driving / HUD |
| `modern4-interact` (`check_interact.py`) | Initial `modern4` package | `58 / 58` PASS | Clean loot / pack / stations / doors |
| `modern4-combat` (`check_combat.py`) | Initial `modern4` package | `29 / 29` PASS | Clean combat loop at 13:00 & 20:30 |
| `modern4-measure-world` (`measure_world.py`) | Initial `modern4` package (pre-tuning) | `rc=0` | `~5,994 MiB` game VRAM (`34.90 FPS` `native100 cam_gate`, `16.12 FPS` `20.5 cam_hill` due to pre-fix `192 m` VSM overflow & `@3` LOD0) |
| `modern4-measure-world2` (`measure_world.py`) | Final tuned `modern4` package | `rc=0` PASS | Game VRAM `~5,742 MiB` (`3,177 MiB` desktop -> `8,919 MiB` peak; `<= 6.0 GiB` target); `native100` `15.93–24.18 FPS`; `default` (`72.89%`) `19.61–30.20 FPS`; process RSS `4.14–4.18 GB` |
