# Unreal importer notes (deviations, open issues, verification status)

Written 1 December 2026 by the importer agent. Code: `unreal/Ashfall/Content/Python/ashfall/`, entry
`unreal/Ashfall/Tools/run_ashfall_pass.py`, tests `unreal/Ashfall/Tools/tests/`, wrappers
`~/.local/state/ward-programme/unreal-slice/` (README there).

Status: written against the UE 5.9 preview 2 headers and Epic's toolset sources; **never run in Unreal**. The
engine-free parts (conversion maths, scene validation, decisions) pass `python3 -m unittest discover -s
unreal/Ashfall/Tools/tests` (54 tests after the wave-1 fix round). Everything that calls `unreal.*` is unproven until the first `ue_pass.sh`.

## Wave-1 fix round (1 Dec 2026): reconciled with the exporter, characters and C++ notes

- Renderer slot i -> the GLB material slot `submesh_<i>` (exporter now writes one per primitive), index fallback kept.
  Unity slots beyond `submeshCount` (Unity redraws the last submesh) are not reproduced and are counted.
- Renderers with a non-null `dynamicParent` are never placed (`scene.static_renderers`, used by every step).
- `shadowsOnly` renderers: hidden in game, cast hidden shadow. Tangents are recomputed (MikkTSpace) on import.
- Textures with a KTX2/WebP `mimeType` or an unreadable extension (`.ktx .ktx2 .webp .iff .pict .gif`) are skipped
  with a `TEXTURE SKIPPED` warning and listed as `unsupportedTextures` in verify (not a failure).
- Paths: `file` repo-relative, every other path a Unity `Assets/...` path (audio rule unchanged).
- `calibrate` compares against the exporter's `calibration` block and reports PASS/FAIL per item (see below).
- Characters: NPC id `npc_<x>` maps to characters.json id `<x>`; NPCs with no entry get no mesh (counted). The NPC
  `Mesh` component gets yaw -90 (`units.CHARACTER_MESH_YAW_DEG`), scale and lift from `unityPlacement`
  (colonist 0.9585 + 2.37 cm, Mira 0.9957 + 0), and the actor gets `visual_forward_yaw = 0` because the actor
  already faces Unity forward on +X (facing offset) and the mesh yaw turns the model front onto +X.
- `APlayerStart` sits at `playerSpawn` raised by `units.PLAYER_START_HALF_HEIGHT_CM` (92 cm, capsule centre) and the
  game mode does not lift the pawn (coordinator decision, contract section 5; `convert.player_start_location`, tested).
  NPC facing (`visual_forward_yaw` 0, mesh yaw -90) confirmed by the game-logic agent.
- Every placed actor carries its Unity object name and path as tags (containers: the Unity root name; cameras the
  `cam_*` name; landmarks their id). All lights are Movable. The collider set spawns at the origin with identity
  transform and `RebuildColliders()` is called after the arrays are set; `collider.mesh` actors use `BlockAll` plus
  explicit Block on `ECC_Camera` and `ECC_Pawn`.
- At most one `AAshfallDayCycle`: if a non-imported one exists it is kept and none is added; any directional light,
  SkyAtmosphere, SkyLight, height fog or volumetric cloud in L_Ward is reported as an error (never deleted).
- Property names checked against the headers: `boxes/capsules/spheres`, `transform/extent/radius/half_height`,
  `landmark_id`, `npc_id`, `character_id`, `visual_forward_yaw`, `mesh` (AAshfallNpc), `rebuild_colliders()`.

## Requests to other areas

**Exporter: one placeholder material per submesh (agreed; contract amended).** Interchange's glTF
reader creates polygon groups per glTF *material index* (`Parsers/GLTFCore/Private/GLTFMeshFactory.cpp`
~407-448) and names slots after the material (`Import/Private/Gltf/InterchangeGltfMesh.cpp`
`PatchPolygonGroups`). With the contract's "no materials" GLBs every primitive has index -1, so all submeshes
merge into one section and one slot, and renderer materials can no longer be assigned per submesh. Please write a
distinct, texture-less material per primitive named `submesh_<i>` (i = Unity submesh index). The importer still
imports no materials; it maps submesh i to the slot named `submesh_<i>` and falls back to slot index i, and
`meshes-report.json` flags meshes with fewer slots than `submeshCount`.

**C++ (already matching, recorded so nobody changes it):**
- `AAshfallColliderSet`: the importer spawns one at the origin and sets `boxes`, `capsules`, `spheres`
  (`FAshfallBoxCollider.transform/extent`, `FAshfallCapsuleCollider.transform/radius/half_height`,
  `FAshfallSphereCollider.transform/radius`). Transforms carry location and rotation with **scale 1**; the
  collider's lossy scale is baked into `Extent`, `Radius` and `HalfHeight` (world size, cm). Capsule transforms
  rotate local Z onto the Unity collider axis.
- `AAshfallLandmark.landmark_id`, `AAshfallNpc.npc_id` and `character_id` (set to the characters.json id, so
  `DefaultAnimation` finds `A_<id>_idle/_talk`). NPC actor location = Unity object position (feet). The importer
  sets the `Mesh` component's skeletal mesh and a **uniform relative scale** = heightInGame / imported model
  height; please do not overwrite that scale in C++.
- `AAshfallDayCycle` is spawned at the origin. It owns Sun and Moon, so Unity directional lights are **not**
  placed (`units.PLACE_DIRECTIONAL_LIGHTS = False`).
- Lamps are tagged `circuit.practical` / `circuit.nightOnly` (matches `AshfallLightCircuit.cpp`). Circuit lamps are
  always left enabled, even when Unity exported them switched off, because the circuit records their intensity
  at BeginPlay as full strength.
- Classes are loaded as `/Script/Ashfall.<Name>`, so the editor target must be built before `place`. When a class is
  missing, `place` logs an error and records the skip; it does not fake the actor.

## Deviations from the contract (importer side)

| Item | Contract | Importer | Why |
| --- | --- | --- | --- |
| Masters | `M_Ward<Master>` per contract master | `M_WardStandard[_Masked|_Translucent][_TwoSided]` and `M_WardDecal`; every non-decal contract master starts on the standard family (TODO list in `materials-report.json`) | blend mode and two-sidedness are material properties; separate masters are reliable from Python, instance overrides are not |
| Foliage alpha | as exported | a `foliage` material read as `opaque` uses the masked master | Ward Tree/Canopy cards are alpha-clipped in Unity; revisit if the exporter reads `_AlphaClip` |
| UV tiling | Unity `uvScale/uvOffset` | `UVTransform = (su, sv, ou, 1 - sv - ov)` | glTF/Unreal V is flipped relative to Unity (`convert.uv_unity_to_ue`); unproven until a render |
| Normal maps | `isNormalMap` | imported `TC_NormalMap`, **flip green** | Unity/glTF normal maps are +Y; Unreal expects -Y; unproven until a render |
| Texture sRGB | table `srgb` | material use wins: data slots import linear `TC_Masks`; a texture used in incompatible slots is imported for its most demanding use and the other binding is skipped (logged) | sampler types must match compression or the instance fails to compile |
| receiveShadows=false | flag | ignored, counted in the place manifest | no per-primitive equivalent for opaque deferred shading |
| shadowsOnly | renderer flag | `hidden_in_game` + `cast_hidden_shadow` | Unreal's hidden-shadow mechanism |
| Light cookies | `cookie` | not ported, counted | needs light functions (look pass) |
| Camera near/far | per camera | ignored | Unreal's near plane is global |
| Reflection probes | box `size` | `SphereReflectionCapture`, radius = half the largest side | box capture extent semantics unverified; look pass |
| Mesh colliders | complex-as-simple | the shared `SM_<key>` gets `CTF_UseComplexAsSimple`; convex Unity colliders too | one asset per mesh; visual ISMs stay `NoCollision` |
| Calibration | "throwaway level" | `/Game/Ashfall/Calibration/L_Calibration`, meshes in `/Game/Ashfall/Calibration/Meshes` | keeps calibration assets out of `Ported` |
| Player start | `playerSpawn` + 92 cm | `convert.player_start_location` | capsule centre, Unreal's convention |
| Audio clip paths | Unity `Assets/...` | also accepts repo-relative `unity/AthenHill/Assets/...` | tolerance only |
| characters.json | `{ "characters": [...] }` | also a bare list; NPC `npc_<x>` -> character `<x>` | NPC ids and character ids differ |
| Extra material slots | slot i -> `submesh_<i>` | slots beyond `submeshCount` dropped (counted) | Unity's redraw of the last submesh has no Unreal equivalent |

## Facing offsets and calibration

All facing offsets are in `convert.FACING_OFFSETS` (camera, light, decal; all +90 yaw). `calibrate` writes
`calibration-report.json` (run dir and `import-state/`) with PASS/FAIL per item: `meshLocalBounds` (glTF axis
mapping), `matrixAgreement` (exported matrix vs `markerCornerWorld`), `markerCornerWorld`, `boxCornerWorld0/1`
(the placed actor's engine transform applied to the converted local points), `cameraForward`, `cameraUp`,
`spotForward`, `decalForward`. Any FAIL or a missing `calibration` block fails the step. The decal check cannot see the projection *sign*; confirm in a render (a decal on the far face means the
decal entry should become a -90 yaw).

## `unreal.*` names not proven by a run

Verified in headers: every BlueprintCallable function and EditAnywhere/BlueprintReadWrite property used.
Not provable without running (each is guarded or fails loudly with the name):
- Struct types reached only as referenced types: `unreal.CollectionScalarParameter`/`CollectionVectorParameter`
  (USTRUCT() without BlueprintType; wrapped because `UMaterialParameterCollection.ScalarParameters` is
  EditAnywhere, per `PyWrapperTypeRegistry::GatherWrappedTypesForPropertyReferences`). If missing, `MPC_Ward`
  creation fails and needs a C++ helper or one manual edit.
- Enum spellings: `LightUnits.CANDELAS` (ELightUnits has no BlueprintType, referenced-type wrap),
  `LevelEditorUnsavedChangesPolicy.DISCARD` (new in 5.9), `TextureGroup.*`, `MaterialSamplerType.SAMPLERTYPE_*`,
  `MaterialUsage.MATUSAGE_*`, `CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE`, `InterchangeForceMeshType.IFMT_*`.
- Python spellings of camel-case breaks: `generate_lightmap_u_vs`, `use_mikk_t_space`,
  `import_collision_according_to_mesh_name`, `Transform.scale3d` (all with fallbacks).
- Return shapes of out-parameter functions: `InterchangeManager.import_asset` -> `(bool, objects)`,
  `SubobjectDataSubsystem.add_new_subobject` -> `(handle, fail_text)`, `k2_gather_subobject_data_for_instance`,
  `ISM.get_instance_transform` -> `(bool, transform)`, `Actor.get_actor_bounds` -> `(origin, extent)`.
- `SkeletalMeshComponent.set_skeletal_mesh_asset` (BlueprintSetter of a property; fallbacks
  `set_skinned_asset_and_update`, then the property).
- Material pin names: `RGBA` output on VectorParameter (MaterialExpressions.cpp ~8154) and TextureSample (~2617);
  texture UV input `UVs` or `Coordinates` (both tried).
- `FSoundAttenuationSettings` field names `attenuate`, `spatialize`, `attenuation_shape_extents`,
  `falloff_distance` (try_set with warnings).

## RHI needs (reading of the engine source, unproven)

All importer steps are written for `-nullrhi`: Interchange texture and mesh import (compression and the Nanite
build are CPU work), material graph creation and save (shader maps are compiled for the cook's platform later),
level placement, verify and the numeric calibration checks. Real RHI is needed for: thumbnails, reflection capture
and lighting builds (the importer does none), screenshots of the calibration level (decal projection sign,
UV/normal-map orientation), and the native checks. `ue_pass.sh --rhi` swaps `-nullrhi` for `-RenderOffscreen`.

## Open issues

- Mirrored instances share ISM components with the same key only (mirrored is part of the group key); per-instance
  negative determinants are assumed to render correctly in 5.9's GPU Scene. Check `cam_*` views with mirrored props.
- Masters for masonry, paving, weathered, foliage (wind), window (interior mapping), ground and sky are the standard
  graph for now; raw properties they ignore are listed per material in `materials-report.json`.
- Light intensity factors (`units.py`) are first guesses (pi * scale, candelas); tuned in the look pass.

## Wave 2: first real import (1 Dec 2026, 16:32-16:58)

All through `ue_pass.sh` (headless `-nullrhi` except `capture`). Run folders under
`~/.local/state/ward-programme/unreal-slice/runs/`.

| Run | Steps | Wall | anon peak | Result |
| --- | --- | --- | --- | --- |
| cal1 | calibrate | 13 s | 1.9 GB | 9/9 items PASS (errors <= 3e-5 cm, direction dots 1.0) |
| s1 (killed) | textures, meshes | 581 s | 16.3 GB + 3 GB swap | 1,037 textures, 1,080 meshes saved; watchdog kill (memory pressure) |
| s1b / s1c | meshes, materials, inspect | 344 s + 24 s | 6.9 GB / 5.0 GB | 1,822 meshes, 647 MIs, inspect clean |
| s1p / s1v | inspect, data, characters, place, verify | 49 s + 44 s | 7.0 GB | verify PASS |
| cap1 (killed) | capture --rhi | 84 s | 9.4 GB, VRAM 11.9 GB | Vulkan out of device memory; watchdog kill |
| cap2 | capture --rhi | 37 s | 6.5 GB, VRAM 9.5 GB system | 3 PNGs |

Bugs found and fixed in the live runs:
- Interchange's project glTF stack writes to `<scene>/StaticMeshes/` sub-folders and `ImportAsset` returned an empty
  object list: the generic pipeline now sets `scene_name_sub_folder` / `asset_type_sub_folders` false, and the importer
  finds the asset by name as a fallback.
- `-nullrhi` editors refuse `RecompileMaterial`: masters are saved uncompiled under `-nullrhi` (they compiled on the
  first RHI load, in `cap1`).
- Memory grew ~5 MB per imported asset (packages stay loaded; GC frees nothing): saved packages are now unloaded
  (`EditorLoadingAndSavingUtils.unload_packages`). After the fix the mesh step held 3-4 GB flat.
- Slice set = `inSliceBox or seenBy` (exporter definition, 6,009 static renderers), mesh colliders use the
  exporter's own collider `inSliceBox` flag (the GLBs exist only for those).
- `unreal.load_class` returns a UClass that `isinstance` rejects: project classes are now the Python wrapper types.
- Inspect: Unity mesh bounds include vertices no triangle uses and the build drops degenerate triangles; 15 shrunk
  boxes, 8 meshes with dropped degenerates and 3 meshes with no real triangles are warnings, not errors.
- Capture: one SceneCapture2D at a time, viewport realtime off, streaming pool 700 MB, medium GI/shadow/texture
  scalability; the first attempt (pool 3000, fully-loaded textures, three persistent capture states) ran out of VRAM.

Calibration proved: the basis change, the glTF axis mapping (mesh-local bounds exact, both slots `submesh_0/1`),
the placed world positions of marker and box corners, and the camera/spot/decal facing offsets (+90 yaw) against
the exporter's `calibration` block. Nothing in `convert.py`/`units.py` needed correcting. The decal projection *sign*
and the UV/normal-map orientation are still unproven in pixels.

Counts (slice): textures 1,061 assets (1,057 + 4 defaults), 0 failed; meshes 1,822 (+55 skipped empty in source),
717 Nanite, every mesh's slots named `submesh_<i>` in order, 0 Nanite mismatches; materials 647 MIs + 7 masters + MPC;
audio 382 SoundWaves; data 32 JSON; characters colonist + mira (all clips). L_Ward: 5,954 instances in 3,362 ISM
components under 77 root containers (6,009 slice renderers - 55 on empty meshes), 1,192 primitive colliders + 55 mesh
colliders (128 outside the slice), 232 lights (2 directional skipped), 811 decals, 987 cameras, 177 landmarks, 12 NPCs
(mesh on Mira only; 11 have no character yet), 6 probes, 15 ambient sounds (11 without clip, 2 outside the audio
folder), 1 player start, 1 day cycle. Sizes: Content/Ashfall 4.1 GB, DDC 6.8 GB.

First look (cap2: preview sun pitch -50, editor world, so no game day cycle): geometry is where Unity has it, the
East Gate lettering reads correctly (no mirroring), shops, hill, hero tree, birches, shade sails, lamps and Basic
General with Mira are in place and textured. Wrong: the basin mountains are white (`SandstoneBasinV3`, ground master,
no pbr textures; needs the terrain master), white sand banks at wall feet (`WFD_Sand`, textured in Unity; cause not
yet found), shop masonry reads dark in shade, the shade sail is plain off-white.
