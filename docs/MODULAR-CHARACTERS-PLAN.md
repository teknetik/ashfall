# Ashfall — Modular Mannequin & Wardrobe Plan (4 Dec 2026)

Hardware & budget-grounded plan to replace Ashfall's fused Meshy/Rodin character shells (`Content/Ashfall/Ported/Characters/`) with a shared anatomical mannequin + modular clothing system on Unreal Engine 5.9.

---

## 1. Constraints, Budget & Hardware Scaling

| Constraint | Policy / Target |
|---|---|
| **Plugin cost** | **\$0.** Use only built-in UE 5.9 systems already on disk (`SetLeaderPoseComponent`, `SkeletalMerging`, `IKRig`, `ControlRig`, `AnimationWarping`; optional free `ChaosCloth` / `Mutable` later). No paid plugins or subscriptions. |
| **Asset spend** | **\$0–\$50 total.** Free CC0 base mannequins via Blender + MakeHuman/MPFB 2.0.17 (`makehuman_system_assets_cc0.zip`, `bodyparts05_cc0.zip`) + free CC0 Poly Haven PBR materials, plus optional \$10–\$30 targeted modular clothing or skin packs (previewed and approved before purchase). |
| **Dev VRAM ceiling (RTX 3060 12 GB)** | **<= 6.0 GiB** game VRAM alongside running Linux desktop (~3.2–5.5 GiB desktop footprint). Baseline `port8` is `5,128–5,132 MiB`. |
| **High-end scaling (RTX 4090 / 5090)** | Author `LOD0` mannequins (`25k–35k` tris) and `2K–4K` source textures once. Move global `[ConsoleVariables]` VRAM pool caps out of `DefaultEngine.ini` into `Config/DefaultScalability.ini` (`Medium`/`High` keeps ~6 GiB envelope; `Epic`/`Cinematic` unlocks larger texture/Nanite/VSM pools, `LOD0`, and optional `ChaosCloth`). |
| **Hair rule** | **Zero `HairStrands` / Alembic Groom.** Use hair cards + headwear/hoods only (saves ~150–300 MiB VRAM and 2–4 ms/frame on RTX 3060). |

---

## 2. Architecture: Shared Mannequin + Modular Slots

Skip full **MetaHuman Creator** for the Ward crowd (it pulls in `HairStrands`, `RigLogic`, `Dataflow`, `TextureGraph` and blows the 6 GiB dev cap). Instead:

1. **Unified UE5 Humanoid Skeleton (`SKEL_AshfallHumanoid`):**
   - Standard UE5 Manny/Quinn-compatible bone layout (`pelvis`, `spine_01..03`, `clavicle_l/r`, `upperarm_l/r`, `lowerarm_l/r`, `hand_l/r`, `thigh_l/r`, `calf_l/r`, `foot_l/r`, `ball_l/r`, `neck_01`, `head`, and 5-finger chains).
   - Exported cleanly from Blender/MPFB2 using MPFB's `game_engine` rig so free UE5 animations (*Game Animation Sample*) and Fab modular outfits align directly.
2. **Base Mannequin Meshes (`SK_Body_Male`, `SK_Body_Female`, optional `SK_Body_Child`):**
   - Morph targets (`Build_Heavy`, `Build_Lean`, `Age_Older`, plus facial/proportion morphs) vary silhouettes from shared meshes.
   - **6 Anatomical Body-Zone Material Slots** (`MAT_Body_Head`, `MAT_Body_Torso`, `MAT_Body_Arms`, `MAT_Body_Hands`, `MAT_Body_Legs`, `MAT_Body_Feet`) paired with an 8-bit `EAshfallBodyMaskZone` bitmask (`Head`, `Torso`, `UpperArms`, `Forearms`, `Hands`, `Pelvis`, `Legs`, `Feet`).
   - Equipping a garment hides covered body material sections (`ShowMaterialSection`) and drives `Hide*` scalar parameters on `M_AshfallSkin` dynamic material instances — preventing skin poke-through and cutting shaded skin pixels.
3. **Modular Clothing Slots (`Characters/` C++ Module):**
   - `EAshfallClothingSlot`: `Hair`, `FacialHair`, `Headwear`, `TorsoInner`, `TorsoOuter`, `Legs`, `Footwear`, `Gloves`, `BackGear`, `BeltAccessory`.
   - `UAshfallClothingItemData` (`UPrimaryDataAsset`): slot, `TSoftObjectPtr<USkeletalMesh>`, optional material override, default tint/wear/dust/roughness style, `BodyMaskBits`, and `LinkedEquipmentId` bridge to `FAshfallCharacterModel`.
   - `UAshfallOutfitPresetData` (`UDataAsset`): archetype, base body mesh, skin material/tint, body morph target weights, and slot-to-item map with per-slot style overrides.
   - `UAshfallWardrobeComponent` (`UActorComponent`): spawns/reuses per-slot `USkeletalMeshComponent`s bound via `SetLeaderPoseComponent(LeaderMesh)` (propagating first-person `SetBodyHidden`, driving `M_AshfallSkin` masking + section visibility, and applying morph targets).
4. **Shared Parameterized Materials (`M_AshfallSkin` + `M_AshfallClothing`):**
   - `FAshfallGarmentStyleOverride` (`PrimaryTint`, `SecondaryTint`, `WearAmount`, `DustAmount`, `RoughnessBias`) lets 12–16 base garments dress all 54 Ward residents distinctly across districts (`Core`, `Freight`, `Works`, `Growers`, `Karaveen`, `Watch`).

---

## 3. Phased Execution Roadmap

- **Phase A — Base Mannequin Generator (`\$0`, Wave 1):**
  - `unreal/Ashfall/Tools/characters/export_mpfb_mannequins.py` generates `SK_Body_Male.fbx`, `SK_Body_Female.fbx`, and `mannequin-manifest.json` under `unreal/Ashfall/SourceArt/Characters/Mannequins/` using Blender 5.2 + MPFB 2.0.17 (`game_engine` rig, 6 `MAT_Body_*` slots via vertex-group weights, shape-key morphs).
- **Phase B1 — Modular Wardrobe C++ Core & Unit Tests (`\$0`, Wave 1):**
  - Isolated `Source/Ashfall/Characters/` (`AshfallWardrobeTypes.h`, `AshfallWardrobeData.{h,cpp}`, `AshfallWardrobeComponent.{h,cpp}`) + `Tests/AshfallWardrobeTests.cpp` (`Ashfall.Wardrobe.*`), integrated safely via `ue_integrate.sh wardrobe` with zero overlap against active Wave 4 tasks.
- **Phase B2 — Actor Integration, SkeletalMerging & Scalability (`\$0`, Post-Wave-4):**
  - Enable built-in `SkeletalMerging` plugin in `Ashfall.uproject` for merging NPC crowd outfits into single draw calls at spawn.
  - Wire `UAshfallWardrobeComponent` onto `AAshfallCharacter` (extending `SetBodyHidden`) and `AAshfallPerson` (adding `"modular"` variant in `SetVariant` / `people.json` for live A/B comparison).
  - Add `Config/DefaultScalability.ini` so RTX 3060 stays `<= 6 GiB` while RTX 5090 / `Epic` unlocks full texture/VSM/Nanite pools.
  - Import `SK_Body_Male` / `SK_Body_Female`, create `IKR_AshfallHumanoidMannequin`, and retarget locomotion + `colonist` cargo/driving clips onto `SKEL_AshfallHumanoid`.
- **Phase C — Player Pilot (`\$0` or optional `\$15–\$25` skin/base):**
  - Dress `colonist` on `SK_Body_Male` matching `concept_art/main_male_human_player_character.jpg`.
  - Verify Lumen close-ups, first-person toggle, Foot IK, `check_slice_loop.py`, `check_vehicles.py`, `check_combat.py`, and VRAM.
- **Phase D — 12 Speaking Hero NPCs + Core Wardrobe (`\$0–\$35` optional packs):**
  - Build 12–16 modular Ward garments + hair cards/beards + presets for `mira`, `torr`, `linn`, `vex`, `tamsin`, `brann`, `daro`, `nadje`, `oren`, `ossa`, `pell`, `rell`.
- **Phase E — Crowd Rollout (54 Residents) & Legacy Cleanup:**
  - Roll out presets/palettes across remaining 42 Ward residents via `SkeletalMerging` (or `Mutable` if procedural variation is needed), connect player equipment (`FAshfallCharacterModel`) to visual slots, and retire unused Meshy/Rodin shells to reclaim VRAM and disk.
