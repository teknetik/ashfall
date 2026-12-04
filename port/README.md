# Ashfall Unity to Unreal port: shared contract

Written 1 December 2026. This file is the interface between the Unity exporter, the Unreal importer and the Unreal C++ code. If something here is wrong or missing, fix your side, and record the deviation in `port/NOTES-<your-area>.md` so the other side can follow. Do not silently diverge.

Plan: `~/.claude/plans/porting-this-game-to-floofy-crown-of-0404e317-8e74-4504-8368-af22e00f0bca.md`.

## 1. Layout

| Path | What | In git |
| --- | --- | --- |
| `port/README.md` | This contract | yes |
| `port/NOTES-*.md` | Per-area deviations and open issues | yes |
| `port/data/` | Game data as JSON (source of truth during the port) | yes |
| `port/tools/` | Engine-neutral helper scripts (Python) | yes |
| `port/export/` | Generated exports: `scene.json`, `meshes/`, `textures/`, `characters/`, `calibration/` | no |
| `unity/AthenHill/Assets/AthenHill/Editor/UnrealExport/` | Unity exporter (Editor-only C#) | yes |
| `unreal/Ashfall/` | Unreal project | yes, minus `Binaries/ Intermediate/ Saved/ DerivedDataCache/` |
| `~/.local/state/ward-programme/unreal-slice/` | Run wrappers and run state | no |

Engine: `UE_ROOT=/home/teknetik/Downloads/Linux_Unreal_Engine_5.9.0_preview-2` (UE 5.9.0 preview 2, installed build). Read engine source and headers there before asserting any 5.9 behaviour.

## 2. Space, units and ids

Everything in `port/export/*.json` and `port/data/*.json` is in **Unity space**: metres, Unity axes (left-handed, +Y up, +Z forward), quaternions as `[x, y, z, w]`, colours **linear** RGB(A) floats, angles in degrees. Only the Unreal importer converts.

Conversion (importer side; proven by the calibration step before any bulk import):

- Basis change `P`: Unreal `(X, Y, Z) = (-Unity.x, Unity.z, Unity.y)`. `det P = +1`.
- Position: `t_ue = 100 * P * t_unity` (centimetres).
- Linear part of a transform (rotation, scale, shear): `L_ue = P * L_unity * P^T`. For a pure rotation quaternion this is `(x, y, z, w) -> (-x, z, y, w)`.
- Mesh-local vertices arrive through glTF with the same mapping (glTFast negates X on export; Interchange maps glTF `(x, y, z)` to Unreal `(x, z, y)` and scales by 100), so a mesh placed with the converted matrix lands where Unity drew it.
- Things with a facing axis (cameras, spot and directional lights, decals): Unity faces local +Z with +Y up. After the conversion above that is Unreal local +Y. Unreal cameras and lights face local +X, so the expected fixed local offset is a +90 degree yaw (`R_actor = R_converted * Yaw(+90)`). Decal projection axis is checked against the engine source. Calibration settles all three.
- Camera field of view: Unity stores vertical FOV; Unreal uses horizontal. Convert with the 16:9 aspect.

Ids:

- **Asset key**: `<guid>_<localFileId>` from `AssetDatabase.TryGetGUIDAndLocalFileIdentifier`, lower-case guid. Used for meshes, materials and textures. Built-in Unity primitives use `builtin_<name>` (cube, sphere, cylinder, capsule, plane, quad).
- **Object path**: the scene hierarchy path, `/`-separated, with `#<siblingIndex>` appended to a name only where siblings share it.
- Unity ids are never renamed. The spawn landmark is `west_gate` although the player reads "East Gate".

## 3. `port/export/scene.json` (schema `ashfall-port/scene/1`)

Top level:

```json
{
  "schema": "ashfall-port/scene/1",
  "exportedUtc": "2026-12-01T00:00:00Z",
  "unityVersion": "6000.6.0f1",
  "scene": "Assets/AthenHill/Scenes/AthenHill.unity",
  "sceneSha256": "...",
  "cityEdgeX": -58.3,
  "sliceBox": { "min": [-30, -10, -30], "max": [60, 80, 40] },
  "sliceCameras": ["cam_gate", "cam_avenue", "cam_hill", "cam_hero", "cam_gn_spawn", "cam_gn_avenue", "cam_night_avenue_west", "cam_lb_mira", "cam_audit_basic_general_front"],
  "meshes": [], "textures": [], "materials": [],
  "renderers": [], "skinned": [], "lights": [], "lightCircuit": {},
  "decals": [], "colliders": [], "reflectionProbes": [],
  "cameras": [], "landmarks": [], "npcs": [], "audioSources": [],
  "playerSpawn": { "position": [43, 0, 0], "rotation": [0, 0, 0, 1] },
  "counts": {}
}
```

Scope: export objects on the city side (`world bounds max.x > cityEdgeX`) plus the mountain backdrop roots. Objects wholly beyond the edge are omitted and counted in `counts.omittedBerms`.

**meshes[]** (one per unique mesh referenced by an exported renderer or mesh collider)

```json
{ "key": "<guid>_<localId>", "name": "WG_ArchA_LOD0", "sourceAssetPath": "Assets/...", "sourceKind": "asset|glb|fbx|builtin",
  "file": "port/export/meshes/<key>.glb", "vertexCount": 0, "triangleCount": 0, "submeshCount": 1,
  "boundsCenter": [0,0,0], "boundsSize": [1,1,1], "uvChannels": 1, "hasVertexColors": false, "hasTangents": true }
```

All static meshes go through one path: Unity writes each as a **geometry-only** GLB (one node at identity, one mesh, submeshes as primitives in Unity submesh order, vertex colours and every UV channel kept, no textures). Each primitive carries its own texture-less placeholder material named `submesh_<i>`: Interchange groups primitives by glTF material, so without them every submesh collapses into one slot. Renderer material slot `i` maps to `submesh_<i>`. `file` is repo-relative; every other asset path in the JSON (including `audioSources[].clip`) is a Unity `Assets/...` path. If a mesh cannot be exported, keep its record with `"file": null` and an `"error"` string.

Amendments agreed after wave 1 (1 Dec 2026): `sourceKind` may also be `unsaved`, `scene` or `prefab`; meshes generated in the scene use the key `unsaved_<name>_<hash>`. Renderers carry `dynamicParent` (non-null means a prop carried by an actor: the importer skips it). `shadowsOnly` renderers are placed hidden but shadow-casting. NPCs carry `beyondCityEdge`. The calibration file has a `calibration` block with the expected world positions and facing directions. The importer recomputes tangents, so exported tangents are not relied on.

**textures[]**

```json
{ "key": "<guid>_<localId>", "name": "...", "file": "<repo-relative path to a real image file>",
  "sourceAssetPath": "Assets/...", "embeddedInGlb": false, "width": 2048, "height": 2048, "srgb": true, "isNormalMap": false }
```

`file` is the original image under `Assets/` when one exists. Textures embedded in a GLB are extracted (bytes copied out of the GLB container, not re-encoded) to `port/export/textures/<key>.<png|jpg>`.

**materials[]**

```json
{ "key": "<guid>_<localId>", "name": "...", "assetPath": "Assets/....mat or .glb", "shader": "<Unity shader name>", "shaderPath": "Assets/... or Packages/...",
  "master": "standard|masonry|paving|weathered|foliage|window|decal|ground|sky|particle|unlit|other",
  "pbr": {
    "baseColor": [1,1,1,1], "baseColorTex": "<texKey|null>",
    "normalTex": "<texKey|null>", "normalScale": 1.0,
    "metallic": 0.0, "roughness": 0.5,
    "metallicTex": "<texKey|null>", "metallicChannel": "R|B",
    "roughnessTex": "<texKey|null>", "roughnessChannel": "G|A", "roughnessTexIsSmoothness": false,
    "occlusionTex": "<texKey|null>", "occlusionChannel": "R|G", "occlusionStrength": 1.0,
    "emissiveColor": [0,0,0], "emissiveTex": "<texKey|null>",
    "alphaMode": "opaque|mask|blend", "alphaCutoff": 0.5, "doubleSided": false,
    "uvScale": [1,1], "uvOffset": [0,0]
  },
  "raw": { "floats": {}, "colors": {}, "vectors": {}, "textures": { "_Prop": { "tex": "<texKey>", "scale": [1,1], "offset": [0,0] } }, "keywords": [] } }
```

`pbr` is the exporter's best normalised reading (URP Lit: `_MetallicGlossMap` R = metallic, A = smoothness; glTFast graph: metallicRoughness G = roughness, B = metallic). `raw` carries every serialized property so the custom masters can be built later. `master` by shader:

| Shader (file or name contains) | master |
| --- | --- |
| URP `Lit`, `Simple Lit`, glTF `pbrMetallicRoughness`, `Bench Surface`, `Courtyard Thin Surface` | standard |
| `Masonry Lit` | masonry |
| `Ward Paving Lit` | paving |
| `Weathered Lit` | weathered |
| `Ward Tree`, `Ward Canopy`, `Ward Ground Cover`, `Wind Grass` | foliage |
| `Ward Window Interior` | window |
| `WardDecal`, `WFD_Decal` | decal |
| `Berms Ground*`, `Desert Terrain*`, `Ward Desert Terrain*`, `Hill Ground` | ground |
| `*Sky*`, `Desert Atmosphere` | sky |
| URP `Particles/*`, `Burn*`, `Drifting Dust` | particle |
| URP `Unlit`, `Checkpoint Lettering` | unlit |
| anything else (`Lamp Pool`, `Anchor*`, unresolved) | other |

**renderers[]** (static `MeshRenderer`s; take the true set from `StaticRenderChunks.sources[]` with `sourceVisibility[]` for chunked sources, never the merged chunk meshes; LOD0 only for objects under a `LODGroup`)

```json
{ "path": "Root/Child", "root": "<top-level object name>", "mesh": "<meshKey>", "materials": ["<matKey>"],
  "matrix": [16 floats, row-major localToWorldMatrix],
  "position": [0,0,0], "rotation": [0,0,0,1], "lossyScale": [1,1,1], "mirrored": false,
  "castShadows": "on|off|twoSided|shadowsOnly", "receiveShadows": true, "layer": "Default",
  "chunked": false, "lodGroup": "<path|null>", "lodCount": 0,
  "prefab": "<prefab asset path|null>",
  "inSliceBox": true, "seenBy": ["cam_hill"] }
```

`matrix` is authoritative. `mirrored` is true when its determinant is negative. `seenBy` lists the slice cameras whose frustum contains the renderer bounds (no occlusion test).

**skinned[]**: `{ "path", "root", "sourceAssetPath", "position", "rotation", "lossyScale", "isPlayer": false, "npcId": null }`. Informational; characters are imported from their own GLBs (`port/export/characters/`).

**lights[]**

```json
{ "path": "...", "type": "point|spot|directional", "color": [1,1,1], "intensity": 1.0, "range": 10.0,
  "spotAngle": 60.0, "innerSpotAngle": 30.0, "position": [0,0,0], "rotation": [0,0,0,1],
  "shadows": "none|hard|soft", "enabled": true, "circuit": "practical|nightOnly|null", "cookie": "<texKey|null>" }
```

`color` is linear and excludes intensity. `intensity` is the authored Unity value (for circuit lamps, the value `CityLightCircuit` treats as full strength).

**lightCircuit**: `{ "fadeFullDistance": 90, "fadeCullDistance": 150, "shadowDistance": 32, "minStrength": 0.04, "emissiveMaterials": ["<matKey>"] }` read from `CityLightCircuit`.

**decals[]**: `{ "path", "material": "<matKey>", "position", "rotation", "size": [width, height, depth], "pivot": [0,0,0], "fadeFactor": 1.0, "drawDistance": 0, "startAngleFade": 0, "endAngleFade": 0 }` (URP `DecalProjector`, projecting along local +Z).

**colliders[]**: `{ "path", "type": "box|capsule|sphere|mesh", "matrix": [16], "center": [0,0,0], "size": [1,1,1], "radius": 0.5, "height": 2.0, "direction": 1, "mesh": "<meshKey|null>", "convex": false, "isTrigger": false, "layer": "Default" }`. Triggers are exported and flagged; the importer skips them for blocking collision.

**reflectionProbes[]**: `{ "path", "position", "size": [x,y,z], "cubemap": "<texKey|null>", "intensity": 1.0 }`.

**cameras[]** (every `cam_*` object, enabled or not): `{ "name": "cam_hill", "path", "position", "rotation", "fovVertical": 60.0, "near": 0.1, "far": 1600.0 }`.

**landmarks[]** (the ids `AthenDebugBridge.Goto` accepts): `{ "id": "west_gate", "position", "rotation" }`.

**npcs[]**: `{ "id": "npc_mira", "path", "position", "rotation", "definition": "Assets/AthenHill/Data/npc_mira.asset", "model": "<asset path>" }`.

**audioSources[]**: `{ "path", "clip": "<Assets/... path|null>", "position", "volume": 1.0, "loop": true, "spatialBlend": 1.0, "minDistance": 1.0, "maxDistance": 30.0, "playOnAwake": true, "mixerGroup": "Ambience" }`.

**counts**: totals per array plus `omittedBerms`, `meshExportErrors`, `renderersWithoutMesh`, `unresolvedMaterials`.

Calibration export uses the same schema in `port/export/calibration/scene.json`, containing one asymmetric object (distinct extents on all three axes with a marker in the +X +Y +Z corner), one camera, one spot light and one decal.

## 4. `port/data/` (game data)

Rule: a data file **mirrors the C# serialized field names** of the ScriptableObject it comes from, so the C# class is the schema. Object references become repo-relative asset paths (or `null`); enums become their names; colours become linear float arrays. Each file starts with `"schema": "ashfall-port/data/<type>/1"` and `"source": "<asset path>"`.

| File | Source |
| --- | --- |
| `city_catalog.json` | `Assets/AthenHill/Data/CityCatalog.asset` (whole catalog) |
| `npc_mira.json` (and the other `npc_*.json`) | `Assets/AthenHill/Data/npc_*.asset` |
| `daynight_ward_dustbowl.json` | `Assets/AthenHill/Art/Atmosphere/Dustbowl/WardDustbowl.asset` |
| `barks_*.json` | `Assets/AthenHill/Data/Barks/*.asset` |

`Assets/AthenHill/Data/Controls.inputactions` is already JSON and is read directly.

## 5. Unreal project conventions

- Module `Ashfall` (runtime), classes prefixed `Ashfall`. Content under `/Game/Ashfall/`.
- Ported assets: `/Game/Ashfall/Ported/Meshes/SM_<key>`, `/Game/Ashfall/Ported/Textures/T_<key>`, `/Game/Ashfall/Ported/Materials/MI_<key>`. Master materials `/Game/Ashfall/Materials/M_Ward<Master>`. Map `/Game/Ashfall/Maps/L_Ward`. Data assets `/Game/Ashfall/Data/`.
- Material Parameter Collection `/Game/Ashfall/Materials/MPC_Ward`: scalars `LampStrength`, `NightAmount`, `TimeOfDay01`; vector `Wind` (xyz direction, w strength). The day cycle writes them; master materials read them.
- Visual meshes have **no collision**. Blocking collision comes only from exported colliders, as in Unity.
- Source ownership:

| Path | Owner |
| --- | --- |
| `Ashfall.uproject`, `Config/`, `Source/*.Target.cs`, `Source/Ashfall/Ashfall.Build.cs`, `Source/Ashfall/Ashfall.{h,cpp}`, `Source/Ashfall/Core/`, `Source/Ashfall/Player/`, `Source/Ashfall/Qa/` | core |
| `Source/Ashfall/Game/`, `Source/Ashfall/World/`, `Source/Ashfall/UI/`, `Source/Ashfall/Tests/` | game logic |
| `Content/Python/ashfall/`, `Tools/` | importer |

Cross-area C++ API (both sides code against exactly this; headers live with their owner):

```cpp
// Core/AshfallInteractable.h  (core)
UINTERFACE(MinimalAPI, BlueprintType) class UAshfallInteractable : public UInterface { GENERATED_BODY() };
class ASHFALL_API IAshfallInteractable {
    GENERATED_BODY()
public:
    virtual FText GetInteractionPrompt() const = 0;
    virtual FVector GetInteractionLocation() const = 0;
    virtual float GetInteractionRadius() const { return 250.f; }   // cm
    virtual void Interact(class AAshfallCharacter* Instigator) = 0;
};

// Core/AshfallLandmark.h  (core)  placed by the importer, one per scene.json landmark
class ASHFALL_API AAshfallLandmark : public AActor { UPROPERTY(EditAnywhere) FName LandmarkId; };

// Core/AshfallColliderSet.h  (core)  one actor; the importer fills the arrays, the actor builds components
USTRUCT() struct FAshfallBoxCollider     { UPROPERTY(EditAnywhere) FTransform Transform; UPROPERTY(EditAnywhere) FVector Extent; };          // half extents, cm
USTRUCT() struct FAshfallCapsuleCollider { UPROPERTY(EditAnywhere) FTransform Transform; UPROPERTY(EditAnywhere) float Radius; UPROPERTY(EditAnywhere) float HalfHeight; };
USTRUCT() struct FAshfallSphereCollider  { UPROPERTY(EditAnywhere) FTransform Transform; UPROPERTY(EditAnywhere) float Radius; };
class ASHFALL_API AAshfallColliderSet : public AActor {
    UPROPERTY(EditAnywhere) TArray<FAshfallBoxCollider> Boxes;
    UPROPERTY(EditAnywhere) TArray<FAshfallCapsuleCollider> Capsules;
    UPROPERTY(EditAnywhere) TArray<FAshfallSphereCollider> Spheres;
};
// Mesh colliders: the importer places hidden static mesh actors tagged "collider.mesh" with complex-as-simple collision.

// Player/AshfallCharacter.h, Player/AshfallPlayerController.h  (core)
class ASHFALL_API AAshfallCharacter : public ACharacter { /* movement, camera, interaction trace */ };
class ASHFALL_API AAshfallPlayerController : public APlayerController {
public: void SetModalOpen(bool bOpen);   // frees/locks the cursor and blocks gameplay input
};

// Game/AshfallSessionSubsystem.h  (game logic)
class ASHFALL_API UAshfallSessionSubsystem : public UGameInstanceSubsystem {
public:
    static UAshfallSessionSubsystem* Get(const UObject* WorldContext);
    bool IsModalOpen() const;
    int32 GetCredits() const;
    int32 GetItemCount(FName ItemId) const;
    void AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const;                                   // session fields for snapshot.json
    bool HandleQaCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError);     // dev.* owned by game logic; false = not mine
};

// World/AshfallTimeSubsystem.h  (game logic)
class ASHFALL_API UAshfallTimeSubsystem : public UWorldSubsystem {
public:
    float GetHour() const;  void SetHour(float Hour);
    void SetTimeScale(float Scale);  float GetTimeScale() const;  void SetPaused(bool bPaused);  bool IsPaused() const;
};

// Game/AshfallNpc.h  (game logic)  placed by the importer at each scene.json npc
class ASHFALL_API AAshfallNpc : public AActor, public IAshfallInteractable { UPROPERTY(EditAnywhere) FName NpcId; /* skeletal mesh component "Mesh" */ };
```

Scene conventions the importer follows and the C++ relies on:

- Review cameras: `ACameraActor` with actor label and one actor tag equal to the Unity name (`cam_hill`).
- Lamps: light actors tagged `circuit.practical` or `circuit.nightOnly`. The light circuit records each tagged light's intensity at `BeginPlay` as its full strength.
- Lamps are Movable. The level holds at most one `AAshfallDayCycle` and no other sun, sky atmosphere, sky light or fog (Unity directional lights are not placed).
- Every placed actor also carries an actor tag with its Unity object name (container actors: the Unity root name), so `setActive` can match outside the editor.
- `AAshfallColliderSet` sits at the origin with no rotation or scale; world size is baked into the extents. `collider.mesh` actors block the camera channel as well as pawns.
- Characters face Unreal +Y after import, so the mesh component gets a -90 degree yaw. Scale and foot lift come from `characters.json` (player 0.9585 and 2.37 cm; Mira 0.9957). The importer sets them; C++ must not overwrite them.
- `HandleQaCommand` returns true when it handled the command; an empty `OutError` then means success. `AppendQaSnapshot` merges into objects that already exist in the snapshot instead of replacing them.
- Player start: `APlayerStart` at `playerSpawn` raised by 92 cm, so it sits at the capsule centre (Unreal's convention). The game mode does not lift the pawn.
- Light units: Unity intensities are converted with constants kept in one place (`Content/Python/ashfall/units.py`) and re-tuned in the look pass.

Runtime data and audio paths:

- The importer copies `port/data/*.json` to `unreal/Ashfall/Content/Ashfall/Data/Json/`. C++ reads them at run time from `FPaths::ProjectContentDir() / "Ashfall/Data/Json/<file>"`. `DefaultGame.ini` stages that folder as non-UFS (`+DirectoriesToAlwaysStageAsNonUFS=(Path="Ashfall/Data/Json")`).
- Audio referenced by data (voice lines, footsteps, ambience) is imported as SoundWaves. Mapping from a Unity asset path: strip the prefix `Assets/AthenHill/Audio/`, drop the extension, replace every character outside `[A-Za-z0-9_/]` with `_`, and prefix `/Game/Ashfall/Ported/Audio/`. Example: `Assets/AthenHill/Audio/ElevenLabs/NpcVoices/npc_mira-greeting.wav` becomes `/Game/Ashfall/Ported/Audio/ElevenLabs/NpcVoices/npc_mira_greeting`.
- Audio whose Unity path is not under `Assets/AthenHill/Audio/` (for example `Assets/AthenHill/Resources/PipVoice/` or `Assets/AthenHill/Art/KaraveenVehicles20261128/Audio/MissionVoices/`): strip `Assets/AthenHill/`, sanitise the same way, and prefix `/Game/Ashfall/Ported/Audio/_Other/`. A WAV whose source file is newer than its SoundWave is re-imported.
- Replacement assets (2 Dec 2026): `art/rodin_upgrades_20261201/ready/manifest.json` maps a Unity `source_asset` to a Rodin GLB that carries its own materials and 4K textures. They import to `/Game/Ashfall/Ported/Replacements/<id>/` and are applied by a manifest-driven step that can be switched off again per asset; the original imported asset is kept. Uniform scale only (AGENTS.md section 5): if a replacement does not fit its opening, colliders or attached parts at a uniform scale, it is not applied and is reported instead.
- Characters: `port/export/characters/characters.json` lists `{ "id", "file", "heightInGame", "clips": { "<role>": "<clip name in the GLB>" } }`. They import to `/Game/Ashfall/Ported/Characters/<id>/`: skeletal mesh `SK_<id>`, animations `A_<id>_<role>`.
- The QA snapshot and every QA command argument stay in **Unity space** (metres, Unity axes), so the existing Python harness and landmark values keep working. Only the C++ bridge converts.

## 6. QA mailbox (Unreal side mirrors `Assets/AthenHill/Scripts/NativeQa.cs`)

Development builds only. Started by `--athen-qa <dir>` (accept `-athen-qa=<dir>` too). Each frame: if `<dir>/command.json` exists, parse, delete, run, write `ack.json` as `{ "id", "success", "error" }`. Write `snapshot.json` every 0.1 s and `environment.json` once. The command name is in the field `action`, as Unity's `NativeQa` and `native_client.py` send it. Same command names and argument names as Unity for: `goto`, `view`, `reset`, `capture`, `resize`, `quit`, `timeSet`, `timeSpeed`, `timePause`, `timeState`, `profileStart`, `profileStop`, `setActive`. Unknown commands are offered to `UAshfallSessionSubsystem::HandleQaCommand`, then fail with a clear error.

## 7. Machine rules (every agent)

- Dawn has 32 GB RAM and a 12 GB GPU shared with Carl's desktop, and the disk is nearly full. **Do not launch Unity, Unreal, a build, a cook or a player** unless your brief says so. One heavy job at a time, through the wrappers, under the shared lock.
- No git commit, branch switch, stash, reset or push. Do not touch files outside your ownership. Do not delete anything outside `port/export/`.
- **The shared Source tree must compile at all times, and `ue_integrate.sh` is the only way C++ gets into it** (rule of 2 Dec 2026, made mechanical at 06:00 after instructions alone failed four times). Never write, copy or edit a file under `unreal/Ashfall/Source` yourself. Work in your staging folder `~/.local/state/ward-programme/unreal-slice/<area>/staging/`, which mirrors `unreal/Ashfall/Source/Ashfall/` (`staging/UI/Foo.cpp`, `staging/Tests/Bar.cpp`; deletions listed in `staging/.delete`). When one coherent change is complete run `~/.local/state/ward-programme/unreal-slice/ue_integrate.sh <area>`: under the job lock it copies your staged files in, builds the editor target and the game target, and either keeps them (exit 0, the green snapshot `unreal-slice/green/Source` is refreshed) or puts the tree back exactly as it was and prints the errors (exit 1). Anything found edited in place is saved under `unreal-slice/red/<time>/` and reverted. Start every staged file from the current tree or from `green/Source`. A file outside your own folders is shared: a staged copy that removes lines from the current file is refused (exit 76) until you re-copy the current file and re-apply your edit, or pass `--allow-removals` after reading the diff. `--dry-run` lists what would be copied. A private `clang -fsyntax-only` check of your staged files is allowed outside the lock if it runs one compiler process at a time under `nice -n 19`; it does not replace the integration build. Python under `Content/Python` is not covered: keep its unit tests passing.
- **GPU hold**: while `~/.local/state/ward-programme/unreal-slice/GPU_HOLD` exists, GPU jobs (`ue_game.sh`, `ue_native_check.sh`, `--rhi` passes, measurements) exit 88. Do other work; do not look for a way round it. See AGENTS.md "Desktop crashes" for why.
- Keep a "State / next steps" block at the top of your `port/NOTES-<area>.md` current after every milestone: sessions have been cut off five times and that block is how the work resumes.
- Keep run state out of `/tmp` (it is RAM).
- Report what you ran and what you only inspected. Do not claim something works that has not been compiled or run.
