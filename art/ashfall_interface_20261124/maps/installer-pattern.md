# installer-pattern: how Editor passes, the scene, UI assets and the Unity wrappers work today

Map of the current code only. Nothing here is a design. Read 24 Nov 2026 at commit `bca667dff`
(branch `claude/ashfall-interface`, clean tree).

Path shorthand, all relative to ROOT (`/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface`):

- `E/` = `unity/AthenHill/Assets/AthenHill/Editor/`
- `A/` = `unity/AthenHill/Assets/AthenHill/`
- `SCENE` = `unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity`
- `$W` = `/home/teknetik/.local/state/ward-programme` (outside the repository, read-only for this map)

## 0. Where the task brief is wrong or incomplete

| Brief says | What is actually there |
| --- | --- |
| `lattice-20261124` holds `pass.sh, editmode.sh, build_to.sh, native_check.sh` | There is **no `pass.sh`** in `$W/lattice-20261124`. It has `editmode.sh`, `build_to.sh`, `native_check.sh`, `baseline.sh` and variants. The newest `pass.sh` on the machine is `$W/crafting-jobs-20261124/pass.sh`. |
| Those wrappers can be used for this work | Every wrapper in `$W/lattice-20261124` hard-codes `R=/home/teknetik/.codex/worktrees/lattice-interface/ao2` (the Codex worktree): `editmode.sh:3`, `build_to.sh:4`, `native_check.sh:4`. `$W/unity.sh:8` hard-codes `cd /home/teknetik/code/ao2` (the main checkout). **None of them runs against ROOT as written.** A copy with `R` changed is needed (section 6). |
| `build_to.sh NAME` "copies the result to `Builds/batch-NAME`" (ROOT `AGENTS.md:19-24`) | `$W/lattice-20261124/build_to.sh` does not copy anything. `NAME` only names the log files; the player is left in `Builds/LinuxDevelopment` (`build_to.sh:27-28`). |
| LATTICE = ocular HUD, ANCHOR = the wrist device | In the current code the **wrist device is already called Lattice**: `A/Scripts/Combat/LatticeWristVisuals.cs`, `A/Resources/Lattice/WristProcessor.glb`, `A/Scripts/LatticeShell.cs`, `A/Resources/LatticeShell.uss`, the instance name `"Lattice wrist processor"` (`LatticeWristVisuals.cs:180`). The rename is a real collision, not a greenfield. |
| The wrist device is raised "on Tab" | Today **F1** opens the wrist processor and **Tab** opens the Field Pack (`unity/README.md:67-68`). A 0.65 s wrist-raise pose already exists (`LatticeWristVisuals.cs:14`, `:62-69`, `:311-316`). |
| `HudArtImporter.cs` is listed with the installers | It is not an installer. It is an `AssetPostprocessor` for `UI/Art/` textures plus the batch build entry points (`E/HudArtImporter.cs:7-21`, `:22-36`). |
| `unity/guard.sh` (named in `unity/EDITING.md:1857` and ROOT `AGENTS.md`) | Does not exist at that path. The only `guard.sh` is `art/npc_rebuild_20261122/unity/guard.sh`. |
| `unity/EDITING.md` describes the interface | It describes the September field interface (`:344-388`), the hotbar/journal (`:1109-1131`) and the body maps (`:1741-1764`). It has **no section for the 24 Nov Lattice wrist device, shell, navigation or terminal screens**; only `unity/README.md:67-70` and `:88-93` mention them. |

Also stale but harmless: `unity/README.md:19-24` still describes the September player and NPC models, and
`README.md:5-6` says the game starts "at West Gate".

## 1. The pattern an Editor pass follows

### 1.1 Assembly and class shape

- There is **no asmdef in `E/`**. Editor passes compile into `Assembly-CSharp-Editor`. Runtime code is
  `AthenHill.Runtime` (`A/Scripts/AthenHill.Runtime.asmdef`, `autoReferenced: true`). Edit Mode tests are
  `AthenHill.EditModeTests` (`A/Tests/Editor/AthenHill.EditModeTests.asmdef`) and reference only
  `AthenHill.Runtime`, URP and the Input System. **A test cannot call an installer class.** Any logic a test must
  reach has to live in runtime code.
- Namespace `AthenHill.Editor`, one `public static class` per pass, file name = class name, 222 `.cs` files in `E/`.
- Naming since 19 Nov 2026: `<Thing>Pass<yyyymmdd>` or `<Thing>Install<yyyymmdd>`
  (`LoadoutFixPass20261120`, `WorldMapInstall20261119`, `ShowcaseCameraInstall20261119`). Older ones have no
  date (`MainCharacterInstall`, `CharacterPreviewInstaller`).
- A `<summary>` block at the top is the pass's contract: date, Carl's note, what it changes, whether it touches the
  scene, the exact batch line, the record folder and the evidence folder
  (`E/LoadoutFixPass20261120.cs:11-24`, `E/WorldMapInstall20261119.cs:16-35`,
  `E/ShowcaseCameraInstall20261119.cs:14-27`).
- Constants at the top: scene path, asset paths, evidence path, record path
  (`E/LoadoutFixPass20261120.cs:27-30`, `E/WorldMapInstall20261119.cs:38-44`,
  `E/ShowcaseCameraInstall20261119.cs:30-35`).
- Optional `[MenuItem("Athen Hill/...")]` wrappers that call the same step methods
  (`E/WorldMapInstall20261119.cs:66-69`, `E/ShowcaseCameraInstall20261119.cs:37-39`).
- Each step is a `static string Step()` that returns a one-line result and **throws on failure**.

### 1.2 The `RunBatch` entry point and `--steps`

Canonical form (`E/LoadoutFixPass20261120.cs:110-130`, identical shape at `E/WorldMapInstall20261119.cs:289-311`
and `E/ShowcaseCameraInstall20261119.cs:185-207`):

```csharp
public static void RunBatch()
{
    var args = Environment.GetCommandLineArgs();
    string Arg(string k, string d) { int i = Array.IndexOf(args, k); return i >= 0 && i + 1 < args.Length ? args[i + 1] : d; }
    try
    {
        foreach (var st in Arg("--steps", "verify").Split(','))
        {
            string result = st switch { "install" => Install(), "verify" => Verify(), "rollback" => Rollback(),
                                        _ => throw new Exception("unknown step " + st) };
            Debug.Log("LoadoutFixPass20261120 " + st + ": " + result);
        }
        EditorApplication.Exit(0);
    }
    catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
}
```

Facts that follow from it:

- Invoked as `-executeMethod AthenHill.Editor.<Class>.RunBatch --steps a,b,c`. `--steps` is read from the raw
  command line; the default when omitted is `verify` (read-only).
- Steps run **in the order given**, in one Unity process, and the first exception stops the run with exit code 1.
- **The pass exits Unity itself** with `EditorApplication.Exit`. The pass wrappers do **not** pass `-quit`
  (`$W/crafting-jobs-20261124/pass.sh:23-24`, `$W/unity.sh:9`). A new pass that forgets `Exit` hangs until the
  wrapper's `timeout 3600`.
- Extra flags are read the same way (`--keys` for `RifleHandsPass20261120 rebaseline`, `--armour placeholder`
  at `E/HeroBasePass20261120.cs:61`).
- Later passes also write a result file named after the steps
  (`E/BackLoadoutPass20261122.cs:432`: `<steps joined by _>-result.txt` in the evidence folder).
- Older entry points have no `--steps`: one public method per action, each wrapped by a `Batch(Func<string>)`
  that logs, writes `<method>-log.txt` and exits (`E/MainCharacterInstall.cs:36-48`:
  `InstallBatch`, `CheckBatch`, `CaptureBatch`, `CaptureRifleBatch`). `CharacterPreviewInstaller.InstallBatch`
  (`E/CharacterPreviewInstaller.cs:29-34`) and `HudArtImporter.BuildDevelopment` (`E/HudArtImporter.cs:22-29`)
  do **not** call `Exit`: they need `-quit` on the command line.

### 1.3 Step vocabulary in use

| Step | Meaning | Example |
| --- | --- | --- |
| `install` | Idempotent: creates what is missing, re-wires what exists | `E/ShowcaseCameraInstall20261119.cs:62-94` |
| `verify` | Read-only audit, writes `verify.json`, throws if any problem, never saves | `E/ShowcaseCameraInstall20261119.cs:110-168` |
| `rollback` / `uninstall` | Removes what install added, or restores recorded originals | `E/LoadoutFixPass20261120.cs:58-69`, `E/ShowcaseCameraInstall20261119.cs:96-108` |
| `import`, `files`, `assets` | Copy authored files from `art/...` into `Assets/`, import, build prefabs and materials | `E/BackLoadoutPass20261122.cs:30-32` (doc), `E/HeroBasePass20261120.cs:257` |
| `cameras` | (Re)build the pass's `cam_<pass>_*` review cameras under one named root | `E/BackLoadoutPass20261122.cs` Cameras step, `E/MainCharacterInstall.cs:157-174` |
| `survey`, `dump`, `capture` | Read-only measurement or graphics capture. Graphics steps must not get `-nographics` | `E/WorldMapInstall20261119.cs:120-123` |
| `rebaseline` | Rewrite a pass's reference values after a later pass changed them on purpose | `unity/EDITING.md:1698-1701` |

### 1.4 Idempotence, as actually implemented

Three different styles exist. A new pass should say which one it uses.

1. **Add only when missing, never replace** (Inspector tuning survives a re-run).
   `E/CharacterPreviewInstaller.cs:22-24` (find the existing `CharacterPreview`, create only if absent, then
   re-wire); `E/ShowcaseCameraInstall20261119.cs:48-54` (`AddOnce<T>`); `E/LoadoutFixPass20261120.cs:47`
   (`"already installed"`).
2. **Destroy own objects by name and rebuild** (Inspector edits are lost).
   Review camera roots: `E/MainCharacterInstall.cs:160-161`. Player gear: `E/BackLoadoutPass20261122.cs:253`
   destroys every transform under the colonist whose name starts with `"Gear "`.
   `unity/EDITING.md:1509-1510` and `:1548-1549` warn that re-running resets the values a pass owns:
   tune the source file (json, script constants, Python) and re-run, not the Inspector.
3. **Undo the previous install from a recorded file, then install** (`RifleHandsPass20261120`,
   `unity/EDITING.md:1689-1691`).

Shared rules:

- Guard against Play mode first (`E/CharacterPreviewInstaller.cs:20`, `E/ShowcaseCameraInstall20261119.cs:64`,
  `E/MainCharacterInstall.cs:87`, `E/LinuxBuild.cs:18`).
- One-time *assembly* helpers refuse to run when their product exists: `E/ImportBaseline.cs:37` throws when the
  scene file already exists. This is the "must not overwrite an edited city" rule (`unity/EDITING.md:10-15`,
  ROOT `AGENTS.md:440-442`).
- A pass that would undo a later programme is expected to refuse: `E/HeroBasePass20261120.cs:51-57`
  (`Installed` marker file `art/hero_base_20261120/rollback/installed.json`, `Guard(what)` throws), called from
  `E/ColonistBackPass20261120.cs:115`, `:254` and `E/PlayerFace20261003.cs:741`.
- Prefab-instance edits are recorded so they persist:
  `PrefabUtility.RecordPrefabInstancePropertyModifications` (`E/ShowcaseCameraInstall20261119.cs:56-60`).

### 1.5 Opening and saving the scene

- The one scene path constant is `ImportBaseline.ScenePath` (`E/ImportBaseline.cs:17`); most passes repeat the
  literal `"Assets/AthenHill/Scenes/AthenHill.unity"` (`E/WorldMapInstall20261119.cs:38`,
  `E/ShowcaseCameraInstall20261119.cs:30`, `E/MainCharacterInstall.cs:26`).
- Open: `EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single)`. Two variants: always open
  (`E/ShowcaseCameraInstall20261119.cs:67`, which discards unsaved work of an earlier step), or open only when it
  is not already the active scene (`E/MainCharacterInstall.cs:88`, `E/BackLoadoutPass20261122.cs:60`), which is
  what lets several steps of one run build on each other.
- Save: `MarkSceneDirty(scene); SaveScene(scene)` and usually `AssetDatabase.SaveAssets()`
  (`E/ShowcaseCameraInstall20261119.cs:90-91`, `E/MainCharacterInstall.cs:58`,
  `E/BackLoadoutPass20261122.cs:61`). Older code uses `SaveOpenScenes()` (`E/CharacterPreviewInstaller.cs:33`).
- **Verify never saves** (`E/ShowcaseCameraInstall20261119.cs:22-24`, `:114`). Capture steps move the player and
  change lighting in memory and deliberately do not save (`E/MainCharacterInstall.cs:378`).
- Passes that do not touch the scene say so and put `sceneChanged = false` in their report
  (`E/LoadoutFixPass20261120.cs:19`, `:102`; `E/WorldMapInstall20261119.cs:20`).
- Nested installers save and even reopen the scene themselves: `E/MainCharacterInstall.cs:138` notes that
  `PistolModsInstall.Install()` "reopens the saved scene itself", so everything before it must already be saved
  (`:117`, `:132`, `:136`) and object references must be re-fetched afterwards (`:139`).
- **The build also saves**: `LinuxBuild.Build` calls `EditorSceneManager.SaveOpenScenes()` before building
  (`E/LinuxBuild.cs:19`), and `StaticRenderChunksEditor.Rebuild` ends with `SaveOpenScenes()`
  (`E/StaticRenderChunksEditor.cs:96`).

### 1.6 What a pass records, and where

Unity's working directory in batch mode is `unity/AthenHill`, so passes write with relative paths:
`../evidence/...` is `unity/evidence/...` and `../../art/...` is ROOT `art/...`
(`E/LoadoutFixPass20261120.cs:28-29`, `E/WorldMapInstall20261119.cs:43-44`).

| Record | Where | Example |
| --- | --- | --- |
| `verify.json` (pass name, UTC, ok, problems, the audited values) | `unity/evidence/<programme>/<date>/[<item>/]` | `E/LoadoutFixPass20261120.cs:92-105`, `E/WorldMapInstall20261119.cs:273-275`, `E/ShowcaseCameraInstall20261119.cs:162-165` |
| Previous values, written once before the first change | `art/<pass>/previous/*.json` | `E/LoadoutFixPass20261120.cs:42-46` |
| Byte copy of the scene before the first install | `unity/evidence/<pass>/rollback/scene-before-first-install.unity` or `art/<pass>/unity/rollback/scene-before-install.unity` | `E/ShowcaseCameraInstall20261119.cs:65-66`, `E/BackLoadoutPass20261122.cs:33-34`, `:161-162` |
| Install log (every sub-step with measured numbers) | `unity/evidence/.../install.json` and a copy under `art/...` | `E/MainCharacterInstall.cs:149-151` |
| Per-run step results | `<steps>-result.txt` in the evidence folder | `E/BackLoadoutPass20261122.cs:432` |
| "Installed" marker | `art/<pass>/rollback/installed.json` | `E/HeroBasePass20261120.cs:46`, `:51` |
| Generated survey/record JSON next to generated art | `Assets/AthenHill/Art/WorldMap/WorldMapSurvey.json` plus evidence and art copies | `E/WorldMapInstall20261119.cs:157-166` |
| Review cameras named `cam_<pass>_*`, disabled, under one root named for the pass | scene | ROOT `AGENTS.md:419-424`, `E/MainCharacterInstall.cs:157-174` |
| Human record | `art/<pass>_<date>/README.md`, a row in ROOT `AGENTS.md` section 3, a section in `unity/EDITING.md` | `unity/EDITING.md:1546-1549` |

The wrapper additionally keeps a reflink copy of the scene before every pass run
(`$W/crafting-jobs-20261124/pass.sh:22`: `$S/scene-before-$TAG.unity`).

### 1.7 What `verify` is expected to check

`unity/EDITING.md:20-25` and ROOT `AGENTS.md:419-424`: installed, prefab links intact, no missing materials,
render-chunk fingerprint unchanged, retired objects inactive, placements clear of colliders/routes/doors/NPC
points, review cameras present. It runs with `-nographics`. Concrete checks seen:

- Exactly one of a singleton (`E/ShowcaseCameraInstall20261119.cs:41-46`: exactly one `FollowCamera`).
- Components present, enabled and wired (`:117-139`).
- UI assets load (`:140-141`; `E/WorldMapInstall20261119.cs:253`, `:265` for `Resources` paths).
- **Input bindings**: the pass's key is bound to exactly its action, and action ids are unique, read straight
  from `A/Data/Controls.inputactions` as JSON (`E/WorldMapInstall20261119.cs:266-272`,
  `E/ShowcaseCameraInstall20261119.cs:143-160`). `WorldMapInstall20261119 verify` fails if anything else is
  bound to `<Keyboard>/m`; `ShowcaseCameraInstall20261119 verify` fails if Gameplay has anything but `PhotoMode`
  on `<Keyboard>/p`. **Rebinding M or P in the rebuild breaks these two verifies.**
- Chunk fingerprint still matches (`E/GateNamesPass20261119.cs:289`, `E/WardClutterPass20261122.cs:770`).
- Missing object references on the player and view model (`E/MainCharacterInstall.cs:263-271`).

Since 23 Nov 2026 a pass ends at compile check + Edit Mode + `verify`; native gameplay checks are run by Carl
from a later build (memory note "Skip native gameplay tests"). Batched native verification is described at
ROOT `AGENTS.md:415-431`.

## 2. The game scene and the rules for changing it

### 2.1 Which scene

- `unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity` is the only scene in the build:
  `unity/AthenHill/ProjectSettings/EditorBuildSettings.asset` lists it alone, and `E/LinuxBuild.cs:22` rewrites
  `EditorBuildSettings.scenes` to exactly that one scene on every build.
- Other `.unity` files are not the game: `A/Scenes/MCPProbe.unity`, `Assets/Scenes/SampleScene.unity`, the
  `Assets/TreesBundleB/*` demos.
- A sub-folder `A/Scenes/AthenHill/` exists beside the scene (scene-linked generated data).

### 2.2 Size

| Measure | Value |
| --- | --- |
| File size | 28,163,645 bytes (text YAML, **not** in Git LFS: no `.gitattributes` rule matches it) |
| Lines | 807,202 |
| `GameObject` blocks | 5,399 |
| Prefab instances | 3,419 |
| Non-prefab root transforms | about 200 |
| Render-chunk source renderers | 6,877 under 14 source roots |

Consequences: the scene cannot be merged by hand or by Git across branches. Two sessions that both save it
conflict wholesale. Every scene-saving pass must run serially on the shared Unity lock, and "installers are
re-runnable" is the project's substitute for merging (after a merge of code, re-run the passes).

Objects the interface rebuild will meet (each exists exactly once in the scene):

| Object | Notes |
| --- | --- |
| `City HUD` (`SCENE:254386-254406`) | Root object. Components: `CityHud` (`:254407-254427`), the scene's **only `UIDocument`** (`:254428-254450`), `CombatHud` (`:254467-254497`), `BurnHud` (`:254498-254515`), `BurnInspect` (`:254516-254531`). One child, `Hit feedback audio` (the AudioSource that `CombatHud.feedbackAudio` points at). |
| `MainCamera` | Root object. `Camera`, `AudioListener`, `FollowCamera`, URP camera data, `CameraImpulse`, `ConversationCamera`, `PhotoMode`. One child: `View model camera` (overlay camera in the URP camera stack). |
| `Player` | `PlayerMotor`, `PlayerCombat`, controller. Its `visual` child is the `MeshyPlayer` prefab instance. |
| `First-person view model`, `First-person rifle view model` | Root objects with `FirstPersonViewModel`, on layer 9. |
| `CitySession` | `GameSession`; several components are added to it at runtime (2.4). |
| `Character preview` | The pack's colonist camera rig on layer 10. |
| `UI Event System` | `EventSystem` + `InputSystemUIInputModule` (`E/CreateCityLoop.cs:41`). |

Layers (`unity/AthenHill/ProjectSettings/TagManager.asset`): 5 `UI`, 9 `ViewModel`
(`E/WeaponFeelPass.cs:20`), 10 `CharacterPreview` (`E/CharacterPreviewInstaller.cs:14-15`). **Layer 8 is the
player layer but has no name** (`E/ImportMeshyPlayer.cs:55`, checked at `E/MainCharacterInstall.cs:201`).
Layers 3, 6, 7 and 11-31 are free. The world-map survey camera excludes 5, 9 and 10 by number
(`E/WorldMapInstall20261119.cs:183`).

### 2.3 Source renderers, render chunks and the stale-source build guard

- `City Render Chunks` carries `StaticRenderChunks` (`A/Scripts/StaticRenderChunks.cs:5-24`): 14 `sourceRoots`
  (among them `Paving`, `Paving Joints`, `Post-war salvage`, `District rebuild`, `Ward utility lamps`,
  `Ward shop architecture`, `Reference street thresholds and detail` and seven prefab-instance roots),
  `cellSize` 24, `cellDepth` 24, `smallMaterialTriangleLimit` 5000.
- Sources = every `MeshRenderer` under those roots whose name does not start with `COL_`
  (`E/StaticRenderChunksEditor.cs:33`). Rebuild combines them into saved mesh assets in
  `Assets/AthenHill/Art/RenderChunks` under the child `Generated material chunks`, disables the source renderers
  and stores a fingerprint (`:52-97`). Rebuild deletes and recreates all generated meshes (`:82`), saves assets
  and **saves the open scenes** (`:96`).
- The fingerprint (`:34-51`) hashes, for every source: enabled state, name, `activeInHierarchy`, shadow mode,
  receive-shadows, the matrix relative to the chunk root, the mesh's asset path, name, vertex count and file
  hash, and each material's GUID and file id. Changing a material **property** does not change it; assigning a
  different material, moving, renaming, enabling or adding a renderer under a source root does.
- The guard is `VerifyRenderChunks : IPreprocessBuildWithReport` (`:99-106`): the build throws
  `BuildFailedException("City sources changed. ...")` when `editingSources` is true or the stored fingerprint
  differs. `build_to.sh:25` greps the build log for exactly that message.
- Editing rule (`unity/EDITING.md:93-100`, ROOT `AGENTS.md:444-448`): **Show Sources for Editing**, edit, then
  **Rebuild Render Chunks**; never edit meshes under `Generated material chunks`; never bypass the guard.
- **What this means for the interface rebuild:** the player, `MainCamera`, `City HUD`, `CitySession`, the view
  models and any new root object are not under a source root. Adding a wrist device, a projection rig, a HUD
  object or a camera does not touch the fingerprint and needs no chunk rebuild. A new pass's `verify` should
  still assert the fingerprint is unchanged, as `E/GateNamesPass20261119.cs:289` does. Do not parent anything
  under `AuthoredWorld`, `Paving` or the other source roots.

### 2.4 The "no runtime city" rule, and what runtime code is allowed to add

`unity/EDITING.md:3-15` and ROOT `AGENTS.md:438-442`: the city is saved scene content; no runtime script may
reconstruct it; scene assembly helpers are Editor-only. That rule is about the *city*. Runtime self-installation
of *systems* is an accepted, existing pattern:

- `GameSession.Awake` adds `GameSettings` and `QuestJournal` when the scene has none (`A/Scripts/GameSession.cs:28`).
- `CityHud.Start` adds `LatticeWristVisuals` to the session object when missing (`A/Scripts/CityHud.cs:118`)
  and builds `PackPanel`, `MerchantPanel`, `JournalPanel`, `WorldMapPanel`, `SlatePanel`, `LatticeShell` in code
  (`A/Scripts/CityHud.cs:108-120`).
- The world map states it explicitly: "The map itself needs no scene edit: the GameSession adds its WorldMap
  component at runtime, the HUD builds the window" (`E/WorldMapInstall20261119.cs:17-18`).
- `unity/EDITING.md:1519` lists the 19 Nov interface package (lower-third dialogue, Adaptive HUD) as
  "`interface` (no installer)".

## 3. How interface assets are created or imported today

### 3.1 The panel

- **One `PanelSettings`**: `A/UI/CityPanel.asset` (GUID `4bc1f1accefee0d7cbcde3f9f654e033`). Created once by
  code in `E/CreateCityLoop.cs:39` (Scale With Screen Size, reference 1920x1080, match 0.5), edited by hand
  since. Current values: `m_ScaleMode: 2`, `m_ReferenceResolution: 1920x1080`, `m_Match: 0.5`,
  `m_RenderMode: 0`, `m_TargetTexture: none`, `textSettings: none`, dynamic atlas min 1024 / max 4096 /
  **max sub-texture 512**. `unity/EDITING.md:73` names it as the place for reference resolution and scaling.
- **One `UIDocument`** in the whole scene, on `City HUD` (`SCENE:254428-254450`): `m_PanelSettings` =
  CityPanel, `sourceAsset` = `A/UI/CityHUD.uxml` (GUID `77b8571506703e3fbb499a7aa9b8ae50`), sorting order 0.
  Created by `E/CreateCityLoop.cs:40`. `CityHud`, `CombatHud` and `BurnHud` all `[RequireComponent(typeof(UIDocument))]`
  and share it (`A/Scripts/CityHud.cs:9`, `A/Scripts/Combat/CombatHud.cs:13`, `A/Scripts/BurnZones/BurnHud.cs:10`).
- The single document is load-bearing: `PhotoMode` hosts its panel "inside the HUD's own document so the scene
  keeps a single UIDocument for QA and focus handling" (`A/Scripts/Camera/PhotoMode.cs:334-336`); `NativeQa`
  takes `FindAnyObjectByType<UIDocument>()` (`A/Scripts/NativeQa.cs:41`) and uses it for picking, focus and the
  `ui-layout.json` dump (`:193-198`, `:216-217`); `E/PortDiagnostics.cs:42` does the same. Bench HUD, bark
  captions and the tutor all find `CityHud` and use its document
  (`A/Scripts/Assembly/AssemblySession.cs:209`, `A/Scripts/Npc/BarkDirector.cs:147`,
  `A/Scripts/Assembly/Tutor/BenchTutor.cs:101`).
- The serialized `UIDocument` already carries Unity 6 world-space fields (`m_WorldSpaceSizeMode: 1`,
  `m_WorldSpaceWidth: 1920`, `m_WorldSpaceHeight: 1080`, `SCENE:254445-254447`) and `CityPanel.asset` has
  `m_RenderMode` and `m_ColliderUpdateMode`. That shows the installed engine serializes a world-space panel
  mode; nothing in the project uses it, and this map did not test it.

### 3.2 Where each UI asset lives and how it gets into the build

| Asset | Path | Loaded by | In the build because |
| --- | --- | --- | --- |
| Main HUD tree | `A/UI/CityHUD.uxml` (187 lines) | the scene `UIDocument.sourceAsset` | scene reference |
| Main style | `A/UI/CityHUD.uss` (975 lines) | `<Style src>` in `CityHUD.uxml:3` | UXML dependency |
| Merchant, equipment icons, terminal, pack | `A/UI/MerchantPanel.uss`, `EquipmentIcons.uss`, `LatticeTerminal.uss` (350 lines), `LatticePack.uss` | `<Style src>` in `CityHUD.uxml:4-7` | UXML dependency |
| Start menu | `A/UI/StartupMenu.uxml` + `.uss` | `<ui:Template>` in `CityHUD.uxml:8`; style in `StartupMenu.uxml:2` | UXML dependency |
| Photo mode | `A/UI/PhotoMode.uxml` + `.uss` | serialized `PhotoMode.panelTemplate` / `panelStyle` (`A/Scripts/Camera/PhotoMode.cs:40-41`), assigned by `E/ShowcaseCameraInstall20261119.cs:75-76`, `:84` | scene reference set by an installer |
| Developer time menu | `A/UI/DeveloperTimeMenu.uxml` + `.uss` | serialized `DeveloperTimeMenu.layout` (`A/Scripts/DeveloperTimeMenu.cs:17`), assigned by `E/DayNightPass.cs:35` | scene reference set by an installer |
| Bench HUD style | `A/Data/Assembly/AssemblyHud.uss` | serialized `AssemblyBench.hudStyle` (`A/Scripts/Assembly/AssemblyBench.cs:69`), assigned by `E/AssemblyBenchInstall20261120.cs:52`, `E/BrannJobsPass20261124.cs:49`, `E/VestBenchPass20261122.cs:46` | scene reference set by installers |
| Bench tutor style | `A/Scripts/Assembly/Tutor/BenchTutor.uss` | serialized `BenchTutor.style` (`:33`), assigned by `E/BenchTutorInstall20261121.cs:38` | scene reference set by an installer |
| Lattice shell style | `A/Resources/LatticeShell.uss` (38 lines) | `Resources.Load<StyleSheet>("LatticeShell")` (`A/Scripts/LatticeShell.cs:48`) | `Resources` |
| World map style | `A/Resources/WorldMap/WorldMap.uss` (132 lines) | `Resources.Load` (`A/Scripts/Map/WorldMapPanel.cs:40`) | `Resources` |
| World map survey | `A/Resources/WorldMap/WorldMapSurvey.asset` (+ textures in `A/Art/WorldMap/`) | `WorldMapSurvey.Load()` (`A/Scripts/Map/WorldMapSurvey.cs:33`) | `Resources`; textures by reference from the asset |
| Slate style, pages, manifest | `A/Resources/Slate/Slate.uss`, `index.json`, `pages/` | `Resources.Load` (`A/Scripts/Slate/SlatePanel.cs:38-42`, `:342`) | `Resources` |
| Body-map figure | `A/Resources/UI/ImplantBody.png` | `Resources.Load<Texture2D>("UI/ImplantBody")` (`A/Scripts/CharacterLoadoutPanel.cs:350`, `A/Scripts/LatticeShell.cs:79`) | `Resources` |
| Wrist device model | `A/Resources/Lattice/WristProcessor.glb` | `Resources.Load<GameObject>("Lattice/WristProcessor")` (`A/Scripts/Combat/LatticeWristVisuals.cs:13`, `:148`) | `Resources` |
| Rifle preview model | `A/Resources/WeaponPreviews/FieldRifle.glb` | `Resources.Load` (`A/Scripts/PackPanel.cs:322`) | `Resources` |
| Catalogs | `A/Resources/CharacterCatalog.asset`, `LatticeCatalog.asset` | `Resources.Load` (`A/Scripts/GameSession.cs:121`, `:134`) | `Resources` |
| HUD art, item icons, nine-slice frames | `A/UI/Art/*` (81 files incl. fonts and licences) | `url("Art/...")` in USS (for example `CityHUD.uss:45`) | USS dependency |
| Menu art | `A/UI/MenuArt/WardArrival-v1.png` | USS | USS dependency |
| Equipment icon sheet | `A/UI/EquipmentIcons.png` | `EquipmentIcons.uss` | USS dependency |

Rule of thumb that the existing code follows: **USS/UXML reached from `CityHUD.uxml` live in `A/UI/`; anything
a panel builds in code and loads by name lives in `A/Resources/`; anything a scene component needs is a
serialized field assigned by that feature's installer.** No Editor code generates UXML or USS; they are
hand-authored text. Panels built in code add their stylesheet to the shared root themselves.

### 3.3 Fonts

- Three TTF files in `A/UI/Art/`: `ColonySans.ttf`, `LiberationMono-Regular.ttf`, `LiberationMono-Bold.ttf`,
  with `FONT-LICENSE.txt` and `LiberationMono-LICENSE.txt`.
- Referenced from USS by the legacy property, with the SDF definition explicitly cleared:
  `:root { ... -unity-font: url("Art/ColonySans.ttf"); -unity-font-definition: initial; ... }`
  (`A/UI/CityHUD.uss:2`); mono at `A/UI/LatticeTerminal.uss:21`, `:24`, `:268`.
- There are **no `FontAsset` (SDF) assets and no `PanelTextSettings`** (`CityPanel.asset` `textSettings: none`).
- The build copies both licence files next to the player and **fails if either is missing**:
  `E/LinuxBuild.cs:27-28` and `E/HudArtImporter.cs:37-40` use `File.Copy` on fixed paths. Moving or renaming
  `A/UI/Art/FONT-LICENSE.txt` or `LiberationMono-LICENSE.txt` breaks the build after it has succeeded.

### 3.4 Texture import rules applied by code

Two `AssetPostprocessor`s act by folder prefix. They run on every import of a matching file, on any machine.

| Folder | Class | Settings forced |
| --- | --- | --- |
| `Assets/AthenHill/UI/Art/` | `E/HudArtImporter.cs:9-21` | type Default, **Uncompressed**, no mipmaps, alpha is transparency, clamp, bilinear, NPOT kept, **`maxTextureSize = 512`** |
| `Assets/AthenHill/UI/MenuArt/` | `E/StartupMenuArtImporter.cs:8-20` | type Default, max 4096, CompressedHQ, no mipmaps, NPOT kept, clamp, bilinear, sRGB |

- Anything larger than 512 px dropped into `UI/Art/` is silently downscaled to 512. Full-screen HUD plates,
  vignettes or large frames belong in `UI/MenuArt/` (4096) or a new folder with its own rule.
- Textures elsewhere (`A/UI/EquipmentIcons.png`, `A/Resources/UI/ImplantBody.png`) get no code rule: their
  `.meta` decides.
- `HudArtImporter.BuildDevelopment` force-reimports every texture under `UI/Art` before each development build
  (`E/HudArtImporter.cs:24-25`); `unity/EDITING.md:360-362` explains the intent (sharp, in the panel's dynamic
  atlas). The dynamic atlas only takes sub-textures up to 512 (`CityPanel.asset`).
- Generated textures have their importer set in the pass itself, including a `Standalone` BC7 override
  (`E/WorldMapInstall20261119.cs:142-151`).
- Every `.glb` import compresses its embedded textures to BC7 through `E/GltfTextureCompression.cs`
  (ROOT `AGENTS.md`, Rendering baseline row), so a new device or hologram mesh shipped as `.glb` needs no
  texture rule of its own.

### 3.5 Prefabs and scene rigs created for the interface so far

| Thing | Created by | Style |
| --- | --- | --- |
| `Character preview` rig (disabled camera, three studio lights, layer `CharacterPreview`) | `E/CharacterPreviewInstaller.cs:36-57`; wires `CityHud.characterPreview` (`:77-78`); creates the layer by editing `ProjectSettings/TagManager.asset` (`:81-94`) | scene objects, add-if-missing |
| `ConversationCamera`, `PhotoMode` on `MainCamera` | `E/ShowcaseCameraInstall20261119.cs:78-88` | components, add-if-missing |
| `View model camera` overlay under `MainCamera`, `First-person view model` root | `E/WeaponFeelPass.cs:231-287` | scene objects, destroy-and-rebuild |
| Wrist processor on the body and both view models, first-person "check" arm rig | `A/Scripts/Combat/LatticeWristVisuals.cs:142-169`, `:176-189`, `:212-234` | **runtime**, from `Resources`, nothing in the scene |
| World map survey asset | `E/WorldMapInstall20261119.cs:71-79` | `ScriptableObject` in `Resources`, no scene edit |

## 4. Installing a new player-attached object so older installers do not remove it

### 4.1 What the older installers destroy

| Installer | What it destroys or overwrites | Reference |
| --- | --- | --- |
| `ImportMeshyPlayer.Install` (step 1 of `MainCharacterInstall.Install`) | Builds a new `MeshyPlayer` object, **overwrites `Prefabs/MeshyPlayer.prefab`**, then `DestroyImmediate(old.gameObject)` on the old `player.visual`: every bone and **everything parented under any bone or under the visual** goes with it | `E/ImportMeshyPlayer.cs:57`, `:58-64`; called at `E/MainCharacterInstall.cs:103` |
| `MainCharacterInstall.Install` | Applies the scene instance back to the prefab (`:112`); the only child it rescues is `Player shadow proxy`, parked on the `Player` root during the swap (`:99-101`, `:115`). Rebuilds root `Character review cameras` (`:160-161`). Then re-runs: `CharacterMotionPass` (`:120-121`), clip retarget (`:124`), `OuterBermsPass.AttachPistol` (`:129`), `WeaponFeelPass.Install` (`:134`), `PistolModsInstall.Install` (`:138`), `RifleArmourInstall.InstallAll` (`:142`, which calls `TutorialSetInstall.Attach`), `CharacterFeelPass` idle and footsteps (`:144-145`) | `E/MainCharacterInstall.cs:85-153` |
| `WeaponFeelPass.Install` → `ViewModel` | `GameObject.Find("First-person view model")` then `DestroyImmediate` and rebuild. Reuses an existing `View model camera` child of the main camera but resets its clear flags, mask, clip planes and FOV (`:277-278`), re-adds it at the **end** of the URP camera stack (`:279`), and removes layer 9 from the main camera's mask (`:280`) | `E/WeaponFeelPass.cs:23`, `:234`, `:274-281` |
| `TutorialSetInstall.Attach` | Destroys siblings of the body renderer whose name starts with `"Armour "` (`:22`, `:73`), the rigid carrier holder (`:117`), `Support grip` objects (`:145`), `SupportHandIK`/`PlayerHandGrip` on the pistol rig (`:174-175`), the root `First-person rifle view model` (`:177-179`); calls `PlayerFace20261003.FirstPersonHands` (`:131`) | `E/TutorialSetInstall.cs` |
| `PlayerFace20261003.FirstPersonHands` | `ViewModelArmsRig` components, the pistol mount, `Right arm IK`, `Shooting grip`, `Support grip`, every `FP armour *` object | `E/PlayerFace20261003.cs:304`, `:317`, `:442-447`, `:715` |
| `RifleHandsPass20261120 install` / `rollback` | Its own `RH weapon mount`, `RH shooting grip`, `RH support grip`, `RH right arm IK`, the rifle's `ViewModelArmsRig` | `E/RifleHandsPass20261120.cs:34`, `:185-189` |
| `CharacterArmsPass20261120 install` | Adds or overwrites `ArmPoseCorrector` on every `ActorAnimation` actor; rebuilds root `Character arms review cameras` | `E/CharacterArmsPass20261120.cs:34`, `:459`, `:492` |
| `BackLoadoutPass20261122 install` | Every transform under the colonist whose name starts with `"Gear "` (this includes its own `Gear sockets ...` holders under the bones) and `PlayerGearVisuals` | `E/BackLoadoutPass20261122.cs:46`, `:250-254` |
| `HeroBasePass20261120 files` / `restore` | Replaces `colonist.glb`, `TS_*.glb`, `TS_FPArms.glb` and the source clips on disk | `E/HeroBasePass20261120.cs:63-69` |

Survivors of a full `MainCharacterInstall`: the `Player` root and its components, `MainCamera` and its
components, `CitySession`, `City HUD`, `Character preview`, any root object the chain does not name, and any
child of `Player` that is not the visual.

### 4.2 The three ways to attach something, and what each costs

**(a) Runtime attach from `Resources` (the existing wrist device).**
`LatticeWristVisuals` is added to the session at runtime (`A/Scripts/CityHud.cs:118`), loads
`Lattice/WristProcessor` once (`LatticeWristVisuals.cs:145-149`), finds `LeftArm`/`LeftForeArm`/`LeftHand` **by
name** (`:326-337`) under the body (`:151-156`) and under each view model's arms rig (`:158-168`), and
instantiates one copy per rig under the forearm bone (`:176-189`). Position is derived from the bone geometry
(`WristFraction` 0.79 of the forearm, `Dorsal` axis measured in the hero rig's bind frame, `:16-17`, `:181-183`).
It sets the instances to the parent bone's layer and turns shadows off on layer `ViewModel` (`:184-187`).

- Nothing is saved in the scene, so **no older installer can remove it and nothing needs re-running**.
- Cost: no Inspector tuning in the saved scene; the constants are in code. The `Dorsal` vector is specific to
  the hero base rig: a new body needs it re-measured.
- A test already pins the asset contract: children named `Wrist strap` and `Controller housing`, at least two
  meshes, no colliders (`A/Tests/Editor/LatticeWristVisualTests.cs:9-19`); `Fit` looks those two names up
  (`LatticeWristVisuals.cs:202-210`).

**(b) Scene object outside the destroyed hierarchy, bound to bones at runtime.**
A new root object, or a child of `Player` (not of `Player.visual`), `MainCamera` or `CitySession`, installed by
its own pass in add-if-missing style (`E/CharacterPreviewInstaller.cs:22-24`,
`E/ShowcaseCameraInstall20261119.cs:48-54`), holding the tunable values and asset references, and resolving the
bones by name at runtime. It survives the whole player chain and keeps Inspector tuning. This is how the
`Character preview` rig and the camera components are done.

- A child added under `MainCamera` survives: `WeaponFeelPass` only looks for the child named
  `View model camera` (`E/WeaponFeelPass.cs:274`).
- A second overlay camera in the main camera's stack survives `WeaponFeelPass` (`:279` removes only null entries
  and its own overlay) but the weapon overlay is re-appended after it, so the **stack order changes** on a
  re-run: re-assert the order in the new pass's `install` and check it in `verify`.

**(c) Scene object parented under a bone or under the visual (the `BackLoadoutPass20261122` style).**
Works, and gives a fully visible, editable scene object, but it is destroyed by `ImportMeshyPlayer.Install`.
It then has to be added to the re-run chain below, exactly as the arm corrector and rifle hands were
(`unity/EDITING.md:1839-1842`). Note that the back loadout itself is **not** in
`art/hero_base_20261120/unity/install.sh`: its pieces and `PlayerGearVisuals` are lost by a `main` step until
`BackLoadoutPass20261122 install` is run again by hand.

Whichever is chosen:

- **Names under the colonist must be unique.** `A/Tests/Editor/PlayerLocomotionTests.cs:18` builds
  `GetComponentsInChildren<Transform>(true).ToDictionary(t => t.name)` over everything under the player's
  animation source in the saved scene; a duplicate name throws. `E/BackLoadoutPass20261122.cs:214` says the same
  in a comment. Never reuse a bone name; `LatticeWristVisuals`, `MainCharacterInstall.Bone` (`:57`) and the
  other installers take the **first** transform with a given name.
- **Reserved name prefixes** (objects with these names are destroyed by other passes): `"Armour "`, `"Gear "`,
  `"FP armour "`, `"RH "` names, `Support grip`, `Shooting grip`, `Right arm IK`, `Berms held rifle`,
  `Warden plate carrier` (`E/RifleArmourInstall.cs:22`), `Player shadow proxy`, `Lattice wrist processor`.
- **Do not add a larger skinned mesh under the visual.** Several installers take "the largest
  `SkinnedMeshRenderer` under the visual" as the body (`E/MainCharacterInstall.cs:64`, `:185`, `:442`;
  `E/TutorialSetInstall.cs:66-67` excludes only names starting with `"Armour "`).
- **No missing references** on the player or view model roots: `MainCharacterInstall.Check` fails on any
  (`E/MainCharacterInstall.cs:263-271`).
- A scene-saved skinned piece must share the body's bind poses (`E/BackLoadoutPass20261122.cs:202`,
  `unity/EDITING.md:1835-1838`).
- A new layer: `CharacterPreviewInstaller.EnsureLayer(name, preferred)` is public and reusable
  (`E/CharacterPreviewInstaller.cs:81-94`). It writes `ProjectSettings/TagManager.asset`, which the wrappers do
  **not** restore, so the change is kept and must be committed.
- The first-person overlay camera is switched off whenever no weapon view model is visible and no wrist check is
  showing (`A/Scripts/Combat/FirstPersonViewModel.cs:61-66`, `LatticeWristVisuals.cs:288-293`). Anything drawn
  on layer 9 for the device or a hologram needs that test extended, or its own camera.

### 4.3 Installers that rebuild the player, and the order to re-run them

From `art/hero_base_20261120/unity/install.sh:43` (`all`) and `unity/EDITING.md:1839-1842`:

1. `RifleHandsPass20261120 rollback` (must come **before** the main install; `unity/EDITING.md:1692-1693`)
2. `HeroBasePass20261120 files` (only when the body files change)
3. `MainCharacterInstall.InstallBatch` (not a `RunBatch`; no `--steps`)
4. `MainCharacterInstall.CheckBatch`
5. `CharacterArmsPass20261120 install,verify`
6. `RifleHandsPass20261120 install`
7. `RifleHandsPass20261120 rebaseline,verify`
8. `HeroBasePass20261120 cameras,verify`
9. Not in the script, needed after step 3: `BackLoadoutPass20261122 install,cameras,verify`
   (`E/BackLoadoutPass20261122.cs:29-38`)
10. Then any new pass of style (c).

Also touching the player's rig or view models when run alone: `TutorialSetInstall.InstallBatch`,
`PlayerFace20261003 --steps hands`, `WeaponFeelPass.Install`, `PistolModsInstall.InstallBatch`,
`RifleArmourInstall.InstallRifleBatch`. `unity/EDITING.md:1502` warns that a full `MainCharacterInstall` "can
overwrite later player setup". Passes that refuse to run now: `ColonistBackPass20261120 install`/`rollback` and
`PlayerFace20261003 --steps rollback` (`unity/EDITING.md:1843-1845`).

`art/hero_base_20261120/unity/install.sh:18` hard-codes `R=/home/teknetik/code/ao2`: run as written it acts on
the main checkout, not on ROOT.

The interface rebuild does not need to run any of this chain unless it changes the body files or wants the
player rebuilt. Styles (a) and (b) need none of it.

## 5. What must be put back after Unity runs

Unity changes these tracked files by itself; every current wrapper restores them
(ROOT `AGENTS.md:25-27`; `$W/lattice-20261124/editmode.sh:15-16`, `:22-25`; `build_to.sh:13-14`, `:21-24`;
`$W/crafting-jobs-20261124/pass.sh:20-21`, `:26-29`).

| File | What happens | How the wrappers put it back |
| --- | --- | --- |
| `unity/AthenHill/Assets/Resources/PerformanceTestRunInfo.json` (+ `.meta`) and `PerformanceTestRunSettings.json` (+ `.meta`) | Deleted or rewritten by test runs and builds | `git checkout -q -- unity/AthenHill/Assets/Resources/PerformanceTestRun*` (`editmode.sh:25`, `pass.sh:29`); `git restore --source=HEAD -- <the four files>` (`build_to.sh:24`) |
| `unity/AthenHill/ProjectSettings/ProjectSettings.asset` | `SENTIS_ANALYTICS_ENABLED` in `scriptingDefineSymbols` (currently `Standalone: APP_UI_EDITOR_ONLY;SENTIS_ANALYTICS_ENABLED`, line 841) comes and goes; `LinuxBuild.Build` also writes player settings on every build (`E/LinuxBuild.cs:20-21`) | copied to a temp folder before the run, copied back if `cmp` differs (`editmode.sh:16`, `:22`) |
| `unity/AthenHill/Assets/Settings/UniversalRenderPipelineGlobalSettings.asset` | Rewritten after a full reimport | same copy-and-compare (`editmode.sh:16`, `:23`) |

Not restored by the wrappers, so a pass that changes them changes them for good:

- `ProjectSettings/TagManager.asset` (a new layer through `EnsureLayer`).
- `ProjectSettings/EditorBuildSettings.asset` (`E/LinuxBuild.cs:22` rewrites the scene list on each build; it
  already holds only the game scene, so normally no diff).
- The scene, because `LinuxBuild.Build` and chunk rebuilds save open scenes.
- `.meta` files of `UI/Art` textures after `HudArtImporter.BuildDevelopment`'s forced reimport
  (`E/HudArtImporter.cs:24-25`): not observed to change, not verified here.

Untracked outputs (gitignored in ROOT `.gitignore`): `unity/AthenHill/Library/`, `Temp/`, `Logs/`, `Builds/`,
`Captures/` (the build writes `Captures/linux-build.json`, `E/LinuxBuild.cs:25`), `unity/evidence/**/*.log`.

After a killed Unity the wrapper also clears Unity.DataStore's shared-memory segment
(`$W/lib.sh:25-32`) and kills the whole scope (`$W/lib.sh:24`).

## 6. The wrapper commands

### 6.1 State of the wrappers for this worktree

- `$W/ashfall-interface-20261124/` exists and holds only `BRIEF.md`, `concepts/` and `maps/`. **There are no
  wrappers for ROOT yet.** They have to be copied and their `R=` (and `S=`) lines changed.
- `$W/lib.sh` (`run_capped`, `wait_for_user_player`) and the locks `$W/unity.lock`, `$W/blender-1.lock` are
  shared by every programme, including the parallel Codex run `$W/anchor-redesign-20261124` in
  `/home/teknetik/.codex/worktrees/lattice-interface/ao2`. Its last Unity job ended at 15:10:58 on 24 Nov
  (`$W/jobs.log`); no Unity or player process was running when this map was written.
- ROOT has its own `unity/AthenHill/Library` (30 GB) with the Bee response files that
  `unity/tools/compile_check.py` needs (`Library/Bee/artifacts/2400b0aE.dag/AthenHill.Runtime.rsp`,
  `Assembly-CSharp-Editor.rsp`, `AthenHill.EditModeTests.rsp`). ROOT has no `Builds/` folder yet.
- Compile gate before any Unity job: `python3 unity/tools/compile_check.py` (runtime, then Editor, then tests;
  about 1 GB for a few seconds; compile only, no asset import, `unity/tools/compile_check.py:1-13`).

Below, `S=$W/ashfall-interface-20261124` and `R=<ROOT>` are the two edits to make in each copied script.

### 6.2 An Editor pass

Template to copy: `$W/crafting-jobs-20261124/pass.sh` (lines 4-5 hold `S`, `R`, `EV`; line 11 holds a unit-name
pattern to wait on).

```
$S/pass.sh CLASS STEPS TAG
# e.g.  $S/pass.sh LoadoutFixPass20261120 install,verify loadout-1
```

What it runs (`pass.sh:8`, `:15`, `:16-19`, `:22-24`):

```
python3 unity/tools/compile_check.py                      # exit 90 if it does not compile
flock $W/unity.lock                                       # waits for no */Editor/Unity process and >= 9 GB available
cp --reflink=auto unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity $S/scene-before-$TAG.unity
run_capped unity 13G 4G timeout 3600 \
  /home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity -batchmode -nographics \
  -projectPath unity/AthenHill -logFile "$LOG" \
  -executeMethod "AthenHill.Editor.$CLASS.RunBatch" --steps "$STEPS"
```

- `CLASS` is the bare class name; the wrapper adds `AthenHill.Editor.` and `.RunBatch`. It cannot call
  `InstallBatch`/`CheckBatch` style entries (use `$W/unity.sh`-shaped calls for those, 6.5).
- Always `-nographics`. A step that renders (`WorldMapInstall20261119 survey`) cannot go through it.
- Output: the filtered log lines, then `rc=<n> log=<path>`. Exit code is Unity's (137/143 = killed by its cap or
  the watchdog, `$W/lib.sh:3`).

### 6.3 Edit Mode tests with a filter

Template: `$W/lattice-20261124/editmode.sh` (line 3 holds `S` and `R`).

```
$S/editmode.sh N [FILTER]
# e.g.  $S/editmode.sh ui-1 AthenHill.Tests.LatticeWristVisualTests
#       NOCHECK=1 $S/editmode.sh 2                  # skip the compile gate
```

What it runs (`editmode.sh:17-19`):

```
run_capped unity 13G 4G timeout 3600 \
  /home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity -batchmode -nographics -job-worker-count 4 \
  -projectPath unity/AthenHill -runTests -testPlatform EditMode [-testFilter "$FILTER"] \
  -testResults "$EV/editmode-$N.xml" -logFile "$EV/editmode-$N.log"
```

- `N` is a free tag for the result files (`$S/editmode/editmode-N.xml`, `.log`, `.status`, `.summary`).
- `FILTER` goes to Unity's `-testFilter` unchanged. All 95 test files use namespace `AthenHill.Tests`, so a class
  filter is `AthenHill.Tests.<ClassName>`.
- It prints `editmode <result> total .. passed .. failed ..` and each failed test (`:26-34`).
- `LATTICE_ALREADY_LOCKED=1` skips taking the lock (`:12-14`) for callers that already hold it.
- Variants: `editmode_light.sh` (MemoryHigh 5.5G, 8G cap, 2 workers, niced, 20 min);
  `$W/anchor-redesign-20261124/editmode.sh` (13G + 1G swap, 1 worker).
- Baseline on main per ROOT `AGENTS.md:12-17`: 849 Edit Mode tests passing.

### 6.4 A development build

Template: `$W/lattice-20261124/build_to.sh` (line 4 holds `S` and `R`).

```
$S/build_to.sh NAME
```

What it runs (`build_to.sh:6-12`, `:17-19`):

```
wait_for_user_player; python3 unity/tools/compile_check.py      # exit 90 if it does not compile
flock $W/blender-1.lock; flock $W/unity.lock                     # then waits for no Unity and >= 14 GB available
run_high build 22G 8G timeout 5400 \                             # run_capped with MemoryHigh=14G added
  /home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity -batchmode -nographics -quit -job-worker-count 4 \
  -projectPath unity/AthenHill -executeMethod AthenHill.Editor.HudArtImporter.BuildDevelopment \
  -logFile "$EV/build-$NAME.log"
```

- Output player: `<R>/unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64` (`E/LinuxBuild.cs:23`).
  `NAME` only names `$S/build/build-NAME.log`, `.result`, `.revision`, `.dirty`. There is no
  `Builds/batch-NAME` copy in this script.
- `HudArtImporter.BuildDevelopment` reimports `UI/Art`, opens the scene, calls `LinuxBuild.Development()` and
  copies the font licence (`E/HudArtImporter.cs:22-29`). The Codex variant calls
  `AthenHill.Editor.LinuxBuild.Development` directly with 2 workers, 22G + 3G swap and a 12 GB gate
  (`$W/anchor-redesign-20261124/build.sh`).
- The build forces OpenGL Core (`E/LinuxBuild.cs:20`), saves open scenes (`:19`) and fails on stale render
  chunks (2.3). Success line grepped by the wrapper: `Build Finished, Result: Success` (`build_to.sh:25-27`).
- ROOT `AGENTS.md:12-17` "One build only": the playable build is `Builds/batch-final-20261124` in the main
  checkout; a new build is meant to replace the previous player, not sit beside it.

### 6.5 Related

- Native check: `$S/native_check.sh NAME SCRIPT.py BUILD [ENV=VALUE ...]` where `BUILD` is a folder under
  `<R>/unity/AthenHill/Builds/` (for example `LinuxDevelopment`); private display `:5`, 12G + 1G
  (`$W/lattice-20261124/native_check.sh:3-6`, `:17-19`).
- Generic serial call for a non-`RunBatch` method: `$W/unity.sh LOG Namespace.Class.Method [args]`
  (17G + 3G, timeout 5400, adds no `-nographics` and no `-quit`; **always acts on `/home/teknetik/code/ao2`**,
  `$W/unity.sh:8-9`).
- Machine rules that the wrappers encode (ROOT `AGENTS.md:469-491`): one Unity or player job at a time, every
  job in its own memory-capped scope, `-nographics` for anything that does not render, no builds or GPU jobs
  while Carl's own player runs (`$W/lib.sh:41-57`), state kept out of `/tmp`, find Unity by `/proc/*/exe` not by
  `pgrep -x Unity`.

## What must not break

1. **The single `UIDocument`.** One document, on `City HUD`, with `CityPanel.asset` and `CityHUD.uxml`
   (`SCENE:254428-254450`). `NativeQa` (`A/Scripts/NativeQa.cs:41`), `PortDiagnostics`, photo mode, bench HUD,
   barks and the tutor all assume it is the only one and belongs to `CityHud`. A second `UIDocument` (for a
   world-space or render-texture panel) makes `FindAnyObjectByType<UIDocument>()` ambiguous and breaks the QA
   picking and layout dump unless those callers are changed first.
2. **`CityHud`, `CombatHud`, `BurnHud`, `BurnInspect` share one GameObject** and each requires the
   `UIDocument`. Their serialized references (`session`, `worldCamera`, `characterPreview`, audio clips,
   `SCENE:254419-254531`) are scene data: replacing the object loses them.
3. **`CityHUD.uxml` is the root of the UI asset graph.** The four extra stylesheets and the start menu template
   reach the build only through `CityHUD.uxml:3-8`. Remove a `<Style>` line and that sheet silently drops out of
   the player. `E/NpcLifeInstall20261119.cs:270-271` and 15 Edit Mode test files read the UXML/USS text.
4. **`Resources` paths are string contracts**: `LatticeShell`, `UI/ImplantBody`, `Lattice/WristProcessor`,
   `WeaponPreviews/FieldRifle`, `WorldMap/...`, `Slate/...`, `CharacterCatalog`, `LatticeCatalog` (3.2). Moving
   or renaming any of them compiles and then fails at runtime, and `WorldMapInstall20261119 verify` (`:253`,
   `:265`) and `LatticeWristVisualTests` fail.
5. **Font and licence files** at `A/UI/Art/FONT-LICENSE.txt` and `LiberationMono-LICENSE.txt`: the build copies
   them by fixed path after building (`E/LinuxBuild.cs:27-28`).
6. **The `UI/Art` 512 px rule** (`E/HudArtImporter.cs:20`). New large art put there is downscaled without a
   warning.
7. **Key bindings asserted by old verifies**: `UI/Map` alone on M (`E/WorldMapInstall20261119.cs:266-270`),
   `Gameplay/PhotoMode` alone on P and the 17 `Photo` map actions (`E/ShowcaseCameraInstall20261119.cs:35`,
   `:143-158`), unique action ids in `Controls.inputactions`.
8. **The render-chunk fingerprint.** Nothing in the rebuild should add, move, rename or re-material a
   `MeshRenderer` under the 14 source roots; if it does, rebuild chunks or the build fails
   (`E/StaticRenderChunksEditor.cs:99-106`).
9. **The scene file is unmergeable** (28 MB, 807k lines). One scene-saving job at a time, on the shared lock;
   keep the wrapper's before-copy; prefer code, `Resources` and USS over scene edits so most of the rebuild
   never saves the scene.
10. **Unique transform names under the colonist** (`A/Tests/Editor/PlayerLocomotionTests.cs:18`) and the
    reserved prefixes of 4.2.
11. **Bone names as an interface**: `LeftArm`, `LeftForeArm`, `LeftHand`, `Head`, `RightHand`, `Spine`,
    `Spine01`, `Spine02`, `Hips` are looked up by name by runtime code and installers
    (`LatticeWristVisuals.cs:155`, `:333`; `E/MainCharacterInstall.cs:194`, `:235-237`).
12. **The wrist asset contract**: child names `Wrist strap` and `Controller housing`, no colliders
    (`A/Tests/Editor/LatticeWristVisualTests.cs:9-19`, `LatticeWristVisuals.cs:202-210`); the equipment slot id
    `implant_wrist` decides whether it is shown (`LatticeWristVisuals.cs:101`); Reduced Motion and photo mode
    cancel the raise (`:64`, `:107`).
13. **The overlay camera's on/off rule** (`A/Scripts/Combat/FirstPersonViewModel.cs:61-66`) and the camera
    stack order that `WeaponFeelPass` rewrites (`E/WeaponFeelPass.cs:279`).
14. **The player re-run order** of 4.3, and the fact that `MainCharacterInstall` destroys everything under the
    old visual (`E/ImportMeshyPlayer.cs:64`).
15. **`RunBatch` must call `EditorApplication.Exit`**; the pass wrappers pass no `-quit`.
16. **Verify steps never save**, and passes that do not change the scene must not open-and-save it.
17. **Put back after every Unity run**: the four `PerformanceTestRun*` files, `ProjectSettings.asset`,
    `UniversalRenderPipelineGlobalSettings.asset` (section 5).
18. **Wrappers point at other checkouts.** `$W/unity.sh`, `art/hero_base_20261120/unity/install.sh:18`, the
    phase 2 `seq.sh:3` and every script in `$W/lattice-20261124` act on a checkout that is not ROOT. Running one
    unedited changes the wrong tree.
