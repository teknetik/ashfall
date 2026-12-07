# Ashfall Phase 1 — Characters, Skeletons & Locomotion Modernization Plan

Audited 4 December 2026 against UE `5.9.0-preview-2`, `unreal/Ashfall/Content/Ashfall/Ported/Characters/` (35 character asset folders), `unreal/Ashfall/Content/Ashfall/Data/Json/People/people.json` (54 placed NPCs/residents + player), `Source/Ashfall/Npc/AshfallArmPose.{h,cpp}`, `Source/Ashfall/Npc/AshfallPeopleAnimInstance.{h,cpp}`, `Source/Ashfall/Npc/AshfallPerson.{h,cpp}`, `Source/Ashfall/Player/AshfallCharacter.cpp`, `Source/Ashfall/Player/AshfallLocomotionAnimInstance.h`, `Source/Ashfall/Vehicles/AshfallBodyPose.{h,cpp}`, and `port/evidence/port8-bench/results.md`.

---

## 1. Audit of the 35 Character Skeletons, Clips & Bind Poses

### 1.1 Skeleton Hierarchy & Bone Naming Families

Inspecting all 35 `SKEL_*.uasset` files under `unreal/Ashfall/Content/Ashfall/Ported/Characters/` reveals **4 distinct skeleton conventions** (all sharing `Hips` as the pelvis bone under `Armature`, with imported UE component axes `+Y` forward, `+Z` up, `-X` right before the `-90°` mesh component yaw):

| Family | Count | Character Folders | Spine & Neck Bones | Finger Naming | Extra / End Bones |
|---|---|---|---|---|---|
| **`meshy_hero`** | 14 | `anso`, `brann`, `daro`, `linn`, `mira`, `nadje`, `oren`, `ossa`, `pell`, `rell`, `sel`, `tamsin`, `torr`, `vex` | `Spine02` → `Spine01` → `Spine` → `neck` (lowercase) → `Head` | `LeftHand{Thumb,Index,Middle,Ring,Pinky}{1,2,3}` + `mixamorig_{Left,Right}Hand{Thumb,Index,Ring,Pinky}4` | `head_end`, `headfront`, `LeftHand_End`, `RightHand_End`, `LeftToe_end`, `RightToe_end`; accessory `Bone_*` on `brann`/`rell` (20), `vex` (6), `mira` (4), `nadje` (2), `linn`/`sel` (1) |
| **`meshy_ward`** | 14 | `cistern_watch`, `cloth_dyer`, `courtyard_boy`, `courtyard_girl`, `courtyard_grower`, `courtyard_mender`, `freight_watch`, `gate_veteran`, `lane_patrol`, `market_baker`, `market_watch`, `pump_fitter`, `seed_sorter`, `water_tender` | `Spine02` → `Spine01` → `Spine` → `neck` (lowercase) → `Head` | `LeftHand{Thumb,Index,Middle,Ring,Pinky}{1,2,3}` | None (no `mixamorig_*4` or `_End` bones) |
| **`colonist_player`** | 1 | `colonist` (Player + cargo/vehicle clips) | `Spine02` → `Spine01` → `Spine` → `neck` (lowercase) → `Head` | `{thumb,index,middle,ring,pinky}_{01,02,03}_{l,r}` (UE/Blender lowercase) | `head_end`, `headfront` |
| **`rodin_hyper3d`** | 6 | `rodin_nadje`, `rodin_oren`, `rodin_pell`, `rodin_yard_mechanic`, **`worker_loader`**, **`worker_runner`** | `Spine` → `Spine1` → `Spine2` → `Neck` (PascalCase) → `Head` | `LeftHand{Thumb,Index,Middle,Ring,Pinky}{1,2,3}` (52-joint rig) | None; mesh origin sits at hips (`liftCm = 83.75–93.93 cm`, `scale = 0.878–0.981`) |

**Key Audit Findings:**
1. **`worker_loader` and `worker_runner` use the `rodin_hyper3d` bone convention** (`Neck`, `Spine1`, `Spine2`), not the Meshy `neck`/`Spine01`/`Spine02` convention.
2. **`colonist` finger bug in `AshfallArmPose.cpp`:** `FAshfallArmRig::Bind()` (`AshfallArmPose.cpp` L229–247) searches for `LeftHandThumb1`..`LeftHandPinky3`, which **does not match `colonist`** (`thumb_01_l`..`pinky_03_l`). As a result, `Bones.bFingers` is `false` on the player, leaving the player's fingers uncurled at bind pose whenever `A_colonist_idle` omits finger keys (`NOTES-characters.md` L54).
3. **Bind-pose & library-clip arm flare:** Meshy library clips hold upper arms flared `12°–27°` outward with raised clavicles, outward elbows, and backward palms (`AshfallArmPose.cpp` L2–6; `people.json` enables `armPose` on 32 entries). Rodin 2.5 rigs (`rodin_nadje`, `rodin_oren`, `rodin_pell`, `rodin_yard_mechanic`) share the Meshy `armPose` profile in `people.json` and have 4 engine-reduced LODs (`RegenerateLOD`, e.g. `rodin_nadje` 114,613 → 34,984 → 17,772 → 9,035 verts; `NOTES-people.md` L52–53).
4. **Limb bone naming is uniform across all 35 rigs:** `LeftShoulder`/`RightShoulder`, `LeftArm`/`RightArm`, `LeftForeArm`/`RightForeArm`, `LeftHand`/`RightHand`, `LeftUpLeg`/`RightUpLeg`, `LeftLeg`/`RightLeg`, `LeftFoot`/`RightFoot`, `LeftToeBase`/`RightToeBase`. Only `Spine01/02` vs `Spine1/2`, `neck` vs `Neck`, and finger prefixes differ.

### 1.2 Clip Inventory Across the 35 Folders

- **All 35 folders** have `SK_<id>`, `SKEL_<id>`, `PHYS_<id>`, `A_<id>_idle`, and `A_<id>_talk` (except `anso`, `daro`, `sel`, `colonist` which lack `_talk` — `31` have `_talk`).
- **`34 / 35` folders** have `A_<id>_walk` (`vex` has `idle` and `talk` only).
- **`6 / 35` folders** have `A_<id>_run`: `brann`, `colonist`, `ossa`, `torr`, `worker_loader`, `worker_runner`.
- **`1 / 35` (`colonist`)** carries 8 additional vehicle/cargo clips used via `AshfallBodyPose`: `carry_box`, `pickup_low`, `place_low`, `load_bed`, `unload_bed`, `sit_drive`, `enter_vehicle`, `exit_vehicle`.
- **Root motion:** All ported clips are **in-place** (`Hips` net displacement = `0`).

### 1.3 Features `ABP_AshfallPerson` + `CR_AshfallPersonIK` Must Preserve

| Legacy System / Symbol | Behavior to Preserve | Native UE5 Replacement |
|---|---|---|
| `UAshfallPeopleAnimInstance::SetMotion` (`Speed <= 0.05` → Idle; `bRunning`; `bTalking` overrides) | `IdleRate` jitter (`±8%`), deterministic `IdlePhase` start offset, `PlayRate = Speed / StrideSpeed`, walk/run footfall phase preservation (`bGait && bPreviousGait`) | `UAshfallPersonAnimInstance` (native C++ base) + `LocomotionSM` (`Idle` / `Moving` / `Talk`) with `SyncGroup("FootfallSync")` and `Inertialization` (`0.15 s`) |
| `FAshfallArmRig::ApplyArm` & `ApplyFingers` (`AshfallArmPose.cpp`) | Pull flared arms/shoulders/elbows/palms into 5-state envelope & curl relaxed fingers | **Retired** on UE5-retargeted clips; retained as optional `ArmCorrectionWeight` pass in `CR_AshfallPersonIK` (fixed to support `thumb_01_l` too) during transition |
| `FAshfallGaze` (`Yaw`, `Pitch`, `Weight`, `NeckShare = 0.35`, `SmoothDamp` in `AshfallPerson.cpp`) | Smooth head/neck aim toward player or conversation partner within `MaxYaw=45°`, `MaxPitch=15°`, `LookActiveDistance=40 m` | `CR_AshfallPersonIK` stage `4_HeadLookAt`: `FRigUnit_AimItem` on `neck`/`Neck` (`Weight * NeckShare`) and `Head` (`Weight`) |
| `FAshfallBodyOverride` / `AshfallBodyPose::{Apply,Clear,HandErrors}` (`AshfallBodyPose.cpp`) | Full-body clip overlay (`carry_box`, `sit_drive`, `pickup_low`, etc.) + two-hand component-space IK targets & elbow poles + `GetHandError(0/1)` & `GetHandSample()` QA gate | `ABP_AshfallPerson` `BlendPosesByBool` (`BodyOverrideClip`/`Weight`) + `CR_AshfallPersonIK` stage `3_TwoBoneHandIK` (`FRigUnit_TwoBoneIKSimplePerItem`) writing `OutLeftHandErrorCm` / `OutRightHandErrorCm` |
| Ground height (`AshfallPerson.cpp` linear `Dest.Y` lerp → `-6.9 cm` to `+2.5 cm` gaps) | Feet planted flush on stairs, curbs, and sloped paving | `CR_AshfallPersonIK` stage `2_GroundFootIK`: `FRigUnit_SphereTraceByTraceChannel` per foot → `Hips` pelvis Z drop + leg `TwoBoneIKSimplePerItem` + ankle normal align |
| `OnlyTickPoseWhenRendered` + QA Bridge (`AshfallQaBridge.cpp` L1049–1055, `check_people.py` L96–99) | Offscreen CPU culling without 0.15 s idle-glide pop-in; QA getters `GetCurrentClipName()`, `GetCurrentRate()`, `GetLayers()`, `IsRigBound()` | `bForceInstantPoseSync` on `WasRecentlyRendered` false→true transition (`RequestInertialization(0.f)` + pre-advanced phase); thin QA bridge getters preserved on `UAshfallPersonAnimInstance` |

---

## 2. UE 5.9 Preview 2 Plugin, Module & Headless Python Findings

Inspected directly under `/home/teknetik/Downloads/Linux_Unreal_Engine_5.9.0_preview-2/Engine/`:

### 2.1 Plugin & Module Verification

- **`IKRig`** (`Engine/Plugins/Animation/IKRig/IKRig.uplugin`):
  - `"EnabledByDefault": true`, `IsBetaVersion: false`, `IsExperimentalVersion: false`.
  - Dependent plugins enabled automatically: `ControlRig`, `FullBodyIK` (`PBIK`).
  - Modules: `IKRig` (Runtime), `IKRigDeveloper` (UncookedOnly), `IKRigEditor` (Editor).
- **`ControlRig`** (`Engine/Plugins/Animation/ControlRig/ControlRig.uplugin`):
  - `"EnabledByDefault": true`.
  - Dependent plugins: `RigVM`, `LevelSequenceEditor`, `PropertyAccessEditor`, `SequencerScripting`, `TweeningUtils`.
  - Modules: `ControlRig` (Runtime), `ControlRigDeveloper` (UncookedOnly), `ControlRigEditor` (Editor).
- **Optional Locomotion / Retargeting Plugins (currently `EnabledByDefault: false`):**
  - `AnimationLocomotionLibrary` (`IsBetaVersion: true`), `AnimationWarping` (non-experimental: stride/orientation warping), `BlendStack` (non-experimental). *Recommended only if Wave 2 adopts PoseSearch/Motion Matching; not required for `BlendSpace1D` + `StateMachine` + `Inertialization`.*
- **`MetaHumanCharacter`** (`Engine/Plugins/MetaHuman/MetaHumanCharacter/MetaHumanCharacter.uplugin`):
  - `IsBetaVersion: true`, `EnabledByDefault: false`. Pulls in `HairStrands`, `RigLogic`, `ChaosClothAsset`, `Dataflow`, `LiveLink`, `TextureGraph`, `AppleARKit`.

### 2.2 Required `Ashfall.uproject` & `Ashfall.Build.cs` Entries (Wave 1B)

**`unreal/Ashfall/Ashfall.uproject` (`Plugins` array additions):**
*(Explicitly listing `IKRig`, `ControlRig`, and `FullBodyIK` guarantees deterministic packaging and plugin initialization even when `EnabledByDefault` defaults vary across target configs.)*

```json
		{
			"Name": "IKRig",
			"Enabled": true
		},
		{
			"Name": "ControlRig",
			"Enabled": true
		},
		{
			"Name": "FullBodyIK",
			"Enabled": true
		},
		{
			"Name": "AnimationWarping",
			"Enabled": true
		}
```

**`unreal/Ashfall/Source/Ashfall/Ashfall.Build.cs` (`PublicDependencyModuleNames` / editor conditional):**

```csharp
		// Runtime modules needed for UAshfallPersonAnimInstance, FAnimNode_ControlRig, FAnimNode_RetargetPoseFromMesh:
		PublicDependencyModuleNames.AddRange(new string[] {
			"AnimGraphRuntime",
			"AnimationCore",
			"ControlRig",
			"RigVM",
			"IKRig"
		});

		if (Target.bBuildEditor)
		{
			PrivateDependencyModuleNames.AddRange(new string[] {
				"UnrealEd",
				"AnimGraph",
				"BlueprintGraph",
				"AnimationBlueprintLibrary",
				"IKRigEditor",
				"ControlRigDeveloper",
				"ControlRigEditor"
			});
		}
```

### 2.3 Headless Python Capabilities & UE 5.9 Preview 2 Limitations

Verified against `IKRigController.h`, `IKRetargeterController.h`, `IKRetargetBatchOperation.h`, `ControlRigBlueprintFactory.h`, `ControlRigBlueprintEditorLibrary.h`, `RigVMEditorBlueprintLibrary.h`, `RigVMController.h`, `AnimBlueprintFactory.h`, `AnimationBlueprintLibrary.h`, and `AnimationGraph.h`:

| Asset Type | Headless Python Support in UE 5.9 Preview 2 | Verified Entry Points | Limitation / Workaround |
|---|---|---|---|
| **`UIKRigDefinition`** | **Full** | `IKRigDefinitionFactory.create_new_ik_rig_asset`, `IKRigController.get_controller`, `set_skeletal_mesh`, `set_retarget_root`, `set_root_motion_bone`, `add_retarget_chain`, `add_solver("/Script/IKRig.IKRigFullBodyIKSolver")`, `add_new_goal`, `connect_goal_to_solver`, `validate_ik_rig` | None. Fully scriptable under `-nullrhi`. |
| **`UIKRetargeter` + Batch Retarget** | **Full** | `IKRetargetFactory`, `IKRetargeterController.get_controller`, `set_ik_rig`, `set_preview_mesh`, `add_default_ops`, `auto_map_chains`, `set_source_chain`, `auto_align_all_bones`, `snap_bone_to_ground`, `validate_retargeter`, `IKRetargetBatchOperation.run_batch_retarget_with_results` | None. Fully scriptable under `-nullrhi`. |
| **`UControlRigBlueprint`** | **Full** | `ControlRigBlueprintFactory.create_new_control_rig_asset`, `ControlRigBlueprintLibrary.{set_preview_mesh,get_controller,get_model,recompile_vm,request_control_rig_init}`, `add_member_variable`, `RigVMController.{add_unit_node_from_struct_path,add_link,set_pin_default_value}` | Pin sub-paths on nested struct inputs (e.g. `FRigUnit_AimItem.Primary.Target`) should be verified via `rig_pipeline.py` on live Editor; complex math sub-graphs are cleaner if wrapped in RigVM collapsed graphs or Editor GUI fine-tuning after initial Python generation. |
| **`UBlendSpace1D`** | **Shell + Basic** | `BlendSpaceFactory1D` (`target_skeleton`, `preview_skeletal_mesh`) | Adding sample points cleanly is Editor-UI or C++ (`UBlendSpace::AddSample`). |
| **`UAnimBlueprint`** | **PARTIAL — CRITICAL LIMITATION** | `AnimBlueprintFactory` creates the `UAnimBlueprint` asset shell (`target_skeleton`, `parent_class=UAshfallPersonAnimInstance`) | **UE 5.9 Preview 2 exposes NO Python/Blueprint API to create or wire `UAnimGraph` nodes (`UAnimGraphNode_StateMachine`, `UAnimGraphNode_ControlRig`, `UAnimGraphNode_Inertialization`), states (`UAnimStateNode`), or transitions (`UAnimStateTransitionNode`).** `UAnimationGraph` only exposes `GetGraphNodesOfClass`, and `UAnimationBlueprintLibrary` only edits `UAnimSequence`/`USkeleton` metadata. |

**Mitigation for the `AnimBlueprint` Python Limitation:**
1. **`rig_pipeline.py`** creates the `IKRig`, `IKRetargeter`, `CR_AshfallPersonIK`, `BS_AshfallLocomotion1D`, and `ABP_AshfallPerson` shell + writes `abp-spec.json`.
2. **Wave 1B/2 Options for wiring `ABP_AshfallPerson`:**
   - **Recommended:** Add a small `WITH_EDITOR` C++ helper `UAshfallAnimBlueprintBuilder` (`BlueprintFunctionLibrary` using `AnimGraph`, `BlueprintGraph`, `ControlRigDeveloper`, `Kismet2/BlueprintEditorUtils`) so `rig_pipeline.py` can invoke `unreal.AshfallAnimBlueprintBuilder.build_person_abp(abp, cr_bp, bs)` headlessly and reproducibly.
   - **Fallback:** Wire the 3-state `LocomotionSM` + `BlendPosesByBool` + `Inertialization` + `ControlRig` node once in the UE 5.9 Editor GUI using `abp-spec.json`.

---

## 3. Target Rigging, Retargeting & `AnimBlueprint` Architecture

### 3.1 Canonical Humanoid `IKRig` & Offline vs Runtime Retargeting

```mermaid
flowchart LR
    UE5["Canonical UE5 Locomotion Set (Manny / Game Anim Sample)"] --> RTG["RTG_Humanoid_to_<Family> (IKRetargeter)"]
    RTG -->|"Offline Batch Retarget (Zero runtime solver cost)"| Clips["Per-Family Retargeted Clips (A_Retarget_*)"]
    Clips --> ABP["ABP_AshfallPerson (LocomotionSM + Inertialization)"]
    ABP --> CR["CR_AshfallPersonIK (ControlRig: FootIK + HandIK + LookAt)"]
    CR --> Out["Final Pose (54 NPCs + Player)"]
```

- **Why offline `IKRetargetBatchOperation` per family (4 families) beats runtime `RetargetPoseFromMesh` on 54 NPCs:**
  - Running 54 simultaneous runtime `IKRetarget` processors every tick adds unnecessary worker-thread CPU cost and requires keeping a hidden source pose component per actor.
  - Instead, `rig_pipeline.py` creates **4 family `IKRig`s** (`IKR_MeshyHero`, `IKR_MeshyWard`, `IKR_Colonist`, `IKR_RodinHyper3D`) + **`IKR_AshfallHumanoid`**, then runs `IKRetargetBatchOperation` **once per family** (4 batch runs total) to bake clean UE5 locomotion cycles (`Idle`, `Walk_Start`, `Walk_Loop`, `Walk_Stop`, `Run_Loop`, `Turn_L/R`, `Talk`) directly onto each skeleton family — or **even better**, consolidates `meshy_hero` + `meshy_ward` onto a single compatible `USkeleton` where possible.
  - Because `CR_AshfallPersonIK` uses uniform limb bone names (`LeftArm`, `LeftUpLeg`, `LeftFoot`, etc.) and branches/resolves `neck` vs `Neck` (`Spine02` vs `Spine2`) at rig-init time, **one shared `CR_AshfallPersonIK` design** works across all 35 character meshes!

### 3.2 `ABP_AshfallPerson` / `ABP_AshfallPlayer` State Machine & `CR_AshfallPersonIK` Graph

- **Shared `UAshfallPersonAnimInstance : public UAshfallPeopleAnimInstance` Base & Proxy Bridge:**
  - Subclasses `UAshfallPeopleAnimInstance` with `FAshfallPersonAnimProxy : public FAshfallPeopleAnimProxy` (`Evaluate()` returns `false` so UE5 evaluates the AnimGraph natively, while `Cast<UAshfallPeopleAnimInstance>` in `AshfallBodyPose` and `AshfallQaBridge` remains 100% compatible).
  - Template per-family AnimBlueprints (`ABP_AshfallPerson_{meshy_hero,meshy_ward,rodin_hyper3d}`, `bIsTemplate = true`) share `CR_AshfallPersonIK` across all 35 character `USkeletalMesh` assets without modifying any `/Game/Ashfall/Ported/Characters/*` files, while `ABP_AshfallPlayer` binds `SKEL_colonist`.
- **`LocomotionSM`:**
  - `Idle`: `SequencePlayer(ResolvedIdleClip)` with `PlayRate = ResolvedIdleRate`, `StartPosition = StartPosition`.
  - `Moving`: `SequencePlayer(ActiveLocomotionClip)` with `SyncGroup("FootfallSync")` and `PlayRate = Speed / StrideSpeed` so planted feet never slide across walk/run transitions.
  - `Talk`: `SequencePlayer(ResolvedTalkClip)` with `PlayRate = ResolvedIdleRate`.
  - Transitions: `0.15 s` **Inertialization** (`bIsMoving` = `Speed > 0.05f`, `bIsTalking` overrides).
  - Offscreen frustum entry: when `bForceInstantPoseSync` fires on `WasRecentlyRendered` false→true while `bIsMoving`, `StartPosition` pre-advances phase from `Travelled / Stride` (zero 0.15 s idle-glide pop-in).
- **Post-Locomotion Layers:**
  1. `BlendPosesByBool` (`bHasBodyOverride` / `BodyOverrideWeight > 0.001`) sampling `BodyOverrideClip` at `BodyOverrideTime` (preserves `carry_box`, `sit_drive`, `pickup_low`, `place_low`, `load_bed`, `unload_bed`).
  2. `Inertialization` node.
  3. `ControlRig` (`CR_AshfallPersonIK`), executing 4 native C++ `FRigUnit` stages in component space across all 35 rigs:
     - `FRigUnit_AshfallArmPoseCorrect`: optional `ArmCorrectionWeight` envelope + relaxed finger curl supporting both `LeftHandThumb1..3` (Meshy/Rodin) and `thumb_01_l..pinky_03_l` (`colonist`).
     - `FRigUnit_AshfallFootGroundIK`: per-foot downward `ECC_Visibility` sphere traces relative to rig center ground → `Hips` pelvis Z drop (`<= 35 cm`) + component-space 2-bone leg IK on `LeftUpLeg/LeftLeg/LeftFoot` & `RightUpLeg/RightLeg/RightFoot`.
     - `FRigUnit_AshfallHandTwoBoneIK`: `HandIKWeight > 0` → `AnimationCore::SolveTwoBoneIK` in component space for `LeftHandTargetCS`/`RightHandTargetCS` + writes `LeftHandErrorCm`, `RightHandErrorCm`, `HandSampleCounter` via `OutputMapping` curves.
     - `FRigUnit_AshfallHeadLookAt`: `LookAtWeight > 0` → component-space neck (`neck`/`Neck`) + `Head` gaze aim (`NeckShare = 0.35`).

---

## 4. MetaHuman Hero NPC Evaluation & Strict RTX 3060 VRAM/LOD Budget

### 4.1 Measured `port8` Baseline vs 6 GiB Cap

From `port/evidence/port8-bench/results.md`, `port/evidence/port8-measure-world/results.md`, and `unreal/Ashfall/Config/DefaultEngine.ini`:
- **Measured `port8` VRAM process peak:** `5,128–5,132 MiB` (`1920×1080`, `55` visible skinned meshes, `4,959–4,983 MiB` RSS).
- **Target GPU budget:** 12 GB RTX 3060 sharing memory with desktop (~4.5–5.5 GB OS/desktop) → **hard game VRAM cap `<= ~6 GiB` (`6,144 MiB`)**.
- **Available VRAM headroom:** **`~870–1,010 MiB` maximum** across all Tier 1/2 upgrades combined (MetaHumans + Niagara + MetaSounds + World Partition HLODs).
- **Enforced `DefaultEngine.ini` pools (must NOT be raised):** `r.Streaming.PoolSize=1200`, `r.Streaming.LimitPoolSizeToVRAM=1`, `r.Nanite.Streaming.StreamingPoolSize=256`, `r.LumenScene.SurfaceCache.AtlasSize=4096`, `r.Shadow.Virtual.MaxPhysicalPages=2048`.

### 4.2 MetaHuman Feasibility & Strict Guardrails

Evaluating MetaHumans for the 6 hero speaking NPCs (`npc_mira`, `npc_torr`, `npc_linn`, `npc_vex`, `npc_tamsin`, `npc_brann`) + optionally the Player:

| Dimension | Unconstrained MetaHuman Default | Ashfall Hard Gate (Mandatory) | Estimated Impact per Hero |
|---|---|---|---|
| **Hair / Groom** | `HairStrands` Alembic Groom (~100K+ strands, compute sim + voxel VSM cost) | **PROHIBITED.** Disable `HairStrands` / groom components completely; use **baked hair cards (`LOD2+`) or helmet/cap meshes** only. | Saves ~150–300 MiB VRAM & 2–4 ms/frame GPU |
| **Mesh LODs** | LOD0 (~100K+ tris face + body) | **Force `MinLOD = 2`** (`LOD2` ~15–25K tris even in conversation close-ups; `LOD3` at `> 12 m`; `LOD4` at `> 25 m`; `MaxDrawDistance = 45 m`). | Keeps 6 heroes within ~60K–90K total visible skinned tris |
| **Textures** | 4K/8K face diffuse/normal/cavity/roughness + 4K body + clothing (~250–400 MiB/char) | **Cap `MaxTextureSize = 2048` (face) and `1024` (body/cloth)** via TextureGroup + shared body/skin detail normal atlases. `r.Streaming.PoolSize=1200` remains capped. | **~45–65 MiB** streamed VRAM per active hero (~270–390 MiB for all 6 if co-located) |
| **Facial Rig (`RigLogic`)** | 500+ active facial joints + corrective RBFs every tick | **Disable `RigLogic` evaluation at `LOD >= 3` or distance `> 10 m`** (`LODThreshold = 2` on facial post-process/RigLogic); only active during dialogue / close proximity. | Negligible CPU outside close-up dialogue |
| **Crowd Residents** | 48 non-hero residents | **NEVER MetaHumans.** Keep existing Meshy / Rodin 2.5 meshes with 4 LODs (`RegenerateLOD`, e.g. `LOD2` ~17K, `LOD3` ~9K verts) + retargeted clips. | `0` extra character VRAM for crowd |

### 4.3 Final Wave 3 Recommendation (Decision: **DEFER MetaHumans — Do NOT Import in Wave 3/4**)

1. **Concrete Decision:** **No MetaHuman assets imported in Wave 3 (nor Wave 4 crowd rollout).** `MetaHumanCharacter` remains disabled (`IsBetaVersion: true` in UE 5.9 Preview 2, pulls in 7 extra plugins including `HairStrands`/`RigLogic`/`ChaosClothAsset`/`Dataflow`).
2. **Rationale (RTX 3060 6 GiB Envelope):**
   - `port8` baseline already consumes `5,128–5,132 MiB` VRAM, leaving `~870–1,010 MiB` total headroom shared across Niagara FX, Lumen/Sky, and MetaSounds upgrades. Even with `MinLOD = 2` and no groom strands, 6 co-located MetaHuman hero NPCs would consume `~270–390 MiB` of that shared budget.
   - Meanwhile, our native UE5 `CR_AshfallPersonIK` + `ABP_AshfallPlayer` + `ABP_AshfallPerson_{meshy_hero,meshy_ward,rodin_hyper3d}` rollout already upgrades all **35 existing meshes (54 NPCs + Player)** with grounded foot IK, head look-at, two-bone hand IK, and `colonist` finger curl at **`~0 MiB` additional VRAM**.
3. **Optional Post-Wave-4 Hero Pilot Gate (Only if Budget Remains):** Re-open only if post-Wave-4 `measure_slice.sh` (with Niagara + Lumen + MetaSounds active) stays `< 5,500 MiB` peak VRAM, starting with at most 2 heroes (`npc_vex`, `npc_mira`) under mandatory `MinLOD = 2`, hair cards only (zero `HairStrands`), `2048/1024` texture caps, and `RigLogic` `LODThreshold = 2` (hard abort if VRAM exceeds `5,650 MiB`).

---

## 5. Wave 2 / Wave 3 Execution Commands

1. **Headless `SKEL_*` / clip audit (35/35 characters):**
   `~/.local/state/ward-programme/unreal-slice/ue_pass.sh rig-audit wave2-rig-audit`
2. **Generate `IKR_*`, `RTG_*`, `CR_AshfallPersonIK`, `BS_AshfallLocomotion1D`, `ABP_AshfallPlayer`, and per-family `ABP_AshfallPerson_{meshy_hero,meshy_ward,rodin_hyper3d}`:**
   `~/.local/state/ward-programme/unreal-slice/ue_pass.sh rig wave3-rig`
3. **Automation & Native QA Gates:**
   ```bash
   ~/.local/state/ward-programme/unreal-slice/ue_test.sh Ashfall.Rig+Ashfall.Player+Ashfall.Character
   ~/.local/state/ward-programme/unreal-slice/ue_game.sh wave3-rig-loop unreal/Ashfall/Tools/qa/check_slice_loop.py
   ~/.local/state/ward-programme/unreal-slice/ue_game.sh wave3-rig-veh unreal/Ashfall/Tools/qa/check_vehicles.py
   ```
