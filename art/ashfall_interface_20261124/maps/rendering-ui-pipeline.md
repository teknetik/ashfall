# rendering-ui-pipeline

Map of the current rendering and UI-panel pipeline of Ashfall (repository `ao2`), written 24 November 2026 for the
Lattice / Anchor / System interface rebuild. Read-only survey; nothing in the repository was changed.

Path shorthand, relative to the worktree root:

- `U/` = `unity/AthenHill/`
- `A/` = `unity/AthenHill/Assets/AthenHill/`
- `SCENE` = `unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity` (28 MB, the only scene in the build)
- `URP/` = `unity/AthenHill/Library/PackageCache/com.unity.render-pipelines.universal@b9a66914c09e/` (package source, 17.6.0)
- `XML` = `/home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Data/Managed/UnityEngine/UnityEngine.UIElementsModule.xml`

How each fact was established is marked: **[file]** read from a file at the cited line, **[compiled]** proven by
compiling a probe against the project's own compiler response files, **[source]** read in the URP package source,
**[not run]** means inferred from code and never observed in a running player.

Probe files (throwaway, outside the repository):
`/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/probe/`
(`Probe.cs`, `Probe2.cs`, `compile_probe.py`, `xmldoc.py`, `scene_cams.py`).

---

## 0. Where this brief was wrong or incomplete

| Brief said | What is actually there |
| --- | --- |
| "`A/UI/CityPanel.asset` and every other PanelSettings asset" | There is exactly **one** PanelSettings asset (`A/UI/CityPanel.asset`) and exactly **one** UIDocument in the project (SCENE:254428). No prefab holds either. |
| "`Map/WorldMapRenderer.cs` ... (capture path)" | `WorldMapRenderer` has no camera and no RenderTexture. It paints with `Painter2D` into the HUD panel on top of pre-rendered PNG survey layers that an **Editor** installer bakes (`A/Editor/WorldMapInstall20261119.cs:170-202`, needs graphics). Nothing renders the map at runtime. |
| "how existing code renders ... the interface into textures" | Nothing renders the interface into a texture. The only UI-to-pixels paths are whole-screen captures (`ScreenCapture`), §3.3. |
| (project guide) "TAA on High" | TAA is requested, but URP switches TAA off for any base camera whose camera stack is not empty, and MainCamera's stack holds the view-model overlay camera. See §1.3. **[source] [not run]** |
| The brief calls the wrist device ANCHOR and the eye HUD LATTICE | Current code already uses "Lattice" for the wrist processor and for the HUD shell (`A/Scripts/Combat/LatticeWristVisuals.cs`, `A/Scripts/LatticeShell.cs`, `A/UI/LatticePack.uss`, `A/UI/LatticeTerminal.uss`, `A/Resources/Lattice/WristProcessor.glb`). Names collide with the new split. |

A Unity batch build (`AthenHill.Editor.LinuxBuild.Development`, pid 2833565, log
`~/.local/state/ward-programme/ashfall-interface-20261124/build/build-baseline.log`) was running on this worktree
during the survey. While it rewrote `U/Library/Bee/`, one reference assembly was briefly missing and the first probe
compile failed with CS0006; it passed a minute later. `unity/tools/compile_check.py` can fail the same way while a
build is running.

---

## 1. URP settings that matter

### 1.1 Which assets are live

| Thing | Value | Where |
| --- | --- | --- |
| Unity / URP | 6000.6.0f1 / 17.6.0 | `U/ProjectSettings/ProjectVersion.txt`, `U/Packages/manifest.json` |
| Graphics API (Linux) | OpenGL Core only (`m_APIs: 11000000`, not automatic) | `U/ProjectSettings/ProjectSettings.asset:545-547`; forced again at every build, `A/Editor/LinuxBuild.cs:20` |
| Colour space | Linear (`m_ActiveColorSpace: 1`) | `U/ProjectSettings/ProjectSettings.asset:49` |
| HDR display output | off (`allowHDRDisplaySupport: 0`, `useHDRDisplay: 0`) | `ProjectSettings.asset:162-163` |
| Scripting backend | Mono (player assemblies are `Variations/mono/Managed`) | `U/Library/Bee/artifacts/2400b0aPDev.dag/AthenHill.Runtime.rsp` |
| Input | Input System only (`activeInputHandler: 1`) | `ProjectSettings.asset:939` |
| Default pipeline in GraphicsSettings | none (`m_CustomRenderPipeline: {fileID: 0}`); the pipeline comes from the quality level | `U/ProjectSettings/GraphicsSettings.asset:49` |
| Quality levels | two: `Mobile` (index 0, excluded on Standalone) and `PC` (index 1). Standalone default = 1 | `U/ProjectSettings/QualitySettings.asset:10,61-62,64,132` |
| PC pipeline asset | `U/Assets/Settings/PC_RPAsset.asset` (guid 4b83569d...) | `QualitySettings.asset:105` |
| PC renderer | `U/Assets/Settings/PC_Renderer.asset`, the only entry in the renderer list | `PC_RPAsset.asset:19-21` |
| Global settings | `U/Assets/Settings/UniversalRenderPipelineGlobalSettings.asset` | `GraphicsSettings.asset:70-71` |

`Mobile_RPAsset.asset` / `Mobile_Renderer.asset` are template leftovers and never used on Linux.

**The pipeline asset is cloned at runtime.** `GameSettings.Start` instantiates the active URP asset, assigns the clone
to `QualitySettings.renderPipeline`, and edits the clone from the player's video settings
(`A/Scripts/GameSettings.cs:118-127`, restored in `OnDestroy` :279-289). So the values in `PC_RPAsset.asset` are
defaults; the running values are in the table in §1.4.

### 1.2 PC_RPAsset.asset (saved values)

| Setting | Value | Line |
| --- | --- | --- |
| Depth texture (`_CameraDepthTexture`) | **on** | 22 |
| Opaque texture (`_CameraOpaqueTexture`) | **off** in the asset; switched on per camera, on demand, by burn zones (§1.7) | 23 |
| HDR | on | 26 |
| HDR colour buffer precision | 0 = 32 bits (R11G11B10, **no alpha channel** in the camera colour target) | 27 |
| MSAA | 4 (overwritten at runtime, §1.4) | 28 |
| Render scale | 1 (overwritten at runtime) | 29 |
| Upscaling filter | 0 = Auto | 30 |
| Main light | per pixel, shadows on, 4096 map | 44-46 |
| Additional lights | per pixel, per-object limit 8 (not used by Forward+), shadows on, 2048 atlas | 47-50 |
| Reflection probes | blending, box projection, atlas all on | 54-56 |
| Shadow distance / cascades | 150 m / 4 | 57-58 |
| Soft shadows | on, quality 2 | 66, 69 |
| SRP Batcher | on; dynamic batching off | 72-73 |
| Light cookies / light layers (rendering layers for lights) | on / on | 75-76 |
| Colour grading | 1 = HDR, LUT size 32 | 79-80 |
| Alpha output from post-processing | off | 81 |
| GPU Resident Drawer | off | 85 |
| Pipeline-level volume profile | `SampleSceneProfile.asset` | 95 |

### 1.3 PC_Renderer.asset

| Setting | Value | Line |
| --- | --- | --- |
| Rendering mode | 2 = **Forward+** (`URP/Runtime/UniversalRenderer.cs:11-23`) | 72 |
| Depth priming | 0 = Disabled | 73 |
| Copy depth | 0 = After opaques | 74 |
| Intermediate texture | 1 = Always | 78 |
| Opaque / transparent / prepass layer masks | all layers | 55-63 |
| Stencil override | off | 64-70 |
| Transparent receive shadows | on | 71 |
| Renderer feature 1 | `ScreenSpaceAmbientOcclusion`: intensity 1.15, radius 0.42, downsample on, before opaques (`AfterOpaque: 0`), source 0 (depth) | 80-104 |
| Renderer feature 2 | `DecalRendererFeature` "Ward weathering decals": technique 2 = Screen Space, max draw distance 45 m, decal layers off | 3-23 |

There is no custom `ScriptableRendererFeature`, no custom `ScriptableRenderPass` and no `CommandBuffer` use anywhere in
`A/Scripts` (searched). Code that needs per-camera behaviour hooks `RenderPipelineManager.beginCameraRendering` /
`endCameraRendering` instead: `A/Scripts/CharacterPreview.cs:142-143` and `A/Scripts/Combat/CameraImpulse.cs:71-79`.

**Anti-aliasing as it actually runs.** MainCamera is saved with `m_Antialiasing: 2` (TAA), quality High
(SCENE:621998 block). URP's enable test is `URP/Runtime/FrameData/UniversalCameraData.cs:459-471`:
TAA needs post-processing on, MSAA 1, **and "no camera stack"**
(`!(renderType == Overlay || cameraStack.Count > 0)`). MainCamera's saved stack contains the view-model camera
(SCENE:621998 block, `m_Cameras: - {fileID: 1836298745}`), and an Edit Mode test requires it to stay there
(`A/Tests/Editor/CharacterFeelTests.cs:99`). `FirstPersonViewModel` only disables the overlay camera, it never
removes it from the list (`A/Scripts/Combat/FirstPersonViewModel.cs:94, 108`). Only photo mode and the assembly bench
clear the stack (`A/Scripts/Camera/PhotoMode.cs:161-167`, `A/Scripts/Assembly/AssemblyCameraRig.cs:47-51`). With the
default "TAA" video setting the runtime also sets MSAA to 1 (§1.4). **Reading of the code: in normal play the default
preset runs with no anti-aliasing at all**; TAA only becomes active in photo mode and at the bench. This was not
measured in a running player.

### 1.4 What `GameSettings` changes at runtime

`A/Scripts/GameSettings.cs`. Saved in PlayerPrefs under `AthenHill.Settings.v1.Video` (QA runs use a `QA.` prefix, :100).

| Player setting | Effect | Line |
| --- | --- | --- |
| Defaults | 1920x1080, preset 2 (High), render 100 %, shadows 3, **anti-aliasing = TAA**, post-processing on, frame limit 60, vSync off | 50-53 |
| Presets | Low: render **75 %**, SMAA, post-processing **off**, texture limit 1. Medium: 100 %, SMAA. High: 100 %, TAA | 60-68 |
| Render scale | `runtimePipeline.renderScale = renderPercent / 100`, range 50-100 % | 203, 215 |
| MSAA | 1/2/4/8 only when an MSAA option is picked; **1 for SMAA and TAA** | 216 |
| Shadows | distance 0/45/90/150, cascades 2/2/3/4, map 2048/4096 | 218-223 |
| Cameras | **every `UniversalAdditionalCameraData` found at `Start`** gets `renderPostProcessing = video.postProcessing`, `antialiasing = None/SMAA/TAA`, quality High | 128-130, 229-235 |

The last row is a trap: the list is taken once (`FindObjectsByType<UniversalAdditionalCameraData>()`, :128) and
re-applied on every Apply / Keep / Revert. It includes the view-model overlay camera and the pack's preview camera,
whose saved values are "post-processing off, no AA". `CharacterPreview` survives because it re-asserts its own values
every time it is switched on (`A/Scripts/CharacterPreview.cs:164-165`). The overlay camera does not, so in play it
carries post-processing = the player's setting. A camera created after `GameSettings.Start` is not in the list.

### 1.5 Post-processing

Three volume layers stack; the scene volume wins.

| Layer | Asset | Notes |
| --- | --- | --- |
| Global default | `U/Assets/Settings/DefaultVolumeProfile.asset` (referenced at `UniversalRenderPipelineGlobalSettings.asset:414-417`) | Tonemapping mode 2 (:212-218), Bloom threshold 0.9 intensity **0** (:358-369) |
| Pipeline asset | `U/Assets/Settings/SampleSceneProfile.asset` | Bloom threshold 1, intensity 0.25 (:19-24); Tonemapping mode 1 Neutral (:108-110); Vignette 0.2 (:69-71); Motion blur inactive (:147) |
| **Scene** | `A/Art/Atmosphere/Dustbowl/WardDustbowlGrade.asset` on `AAA Global Volume`, global, priority 20, weight 1 (SCENE:540976) | the values that reach the screen, below |
| Scene, burn zones | `A/Art/BurnZones/Atmosphere/BurnGrade.asset` on two `Burn grade` volumes, priority 20, weight 0 at rest (SCENE:125585, 319918) | contrast 27, saturation -13 when a burn zone raises the weight |

Effective grade from `WardDustbowlGrade.asset` (the line is where that component's block starts):

| Effect | Values | Line |
| --- | --- | --- |
| **Tonemapping** | mode 2 = **ACES** (enum at `URP/Runtime/Overrides/Tonemapping.cs:8-20`) | 143 |
| **Bloom** | threshold **1.05**, intensity **0.32**, scatter 0.58, tint (1, 0.94, 0.85) | 28 |
| Colour adjustments | post exposure -0.3 (then driven per hour, see below), contrast 24, saturation -6, filter (1, 0.985, 0.965) | 183 |
| Vignette | intensity 0.26, smoothness 0.52, near-black | 234 |
| Film grain | type 4, intensity 0.1, response 0.78 | 3 |
| Chromatic aberration | 0.035 | 318 |
| White balance, lift/gamma/gain, shadows/midtones/highlights | mild warm/cool split | 78, 262, 284 |

Runtime drivers of the grade:

- `CityTimeOfDay` clones the scene profile into a runtime profile and writes `ColorAdjustments.postExposure` every
  update from the day/night profile (`A/Scripts/CityTimeOfDay.cs:80-89, 153`). Exposure is therefore not constant.
- `TransientVolume` adds depth of field and exposure compensation from the conversation camera, photo mode and the
  assembly bench (`A/Scripts/Camera/TransientVolume.cs:22-60`; users at `A/Scripts/Camera/ConversationCamera.cs:189`,
  `A/Scripts/Camera/PhotoMode.cs:187,293-294`, `A/Scripts/Assembly/AssemblyCameraRig.cs:173`).
- `BurnZone` raises the burn grade weight (`A/Scripts/BurnZones/BurnZone.cs:42, 106, 305`).

Camera volume layer mask is `Default` only on every camera (SCENE camera table, §3.1).

### 1.6 Where the interface is drawn relative to all of the above **[source]**

- Screen-space overlay UI Toolkit panels are drawn by URP **after** the final blit, on the last base camera, into
  the back buffer: `URP/Runtime/UniversalRendererRenderGraph.cs:1496-1533` (`RenderOverlayUIToolkitAndUGUI`).
  So today's whole interface is untouched by tonemapping, bloom, exposure, vignette, grain, chromatic aberration,
  depth of field, anti-aliasing and render scale (it is drawn at window resolution even on the 75 % Low preset).
- Anything drawn **by a scene camera** (a mesh showing a panel texture, a world-space panel, a hologram mesh, line
  geometry) goes through that camera's post stack: ACES, bloom above about 1.05 scene-linear, time-of-day exposure,
  vignette, grain, chromatic aberration, conversation/photo depth of field, and it is rendered at render scale.
- Post-processing runs **once per camera in the stack that has it enabled**, not once per frame:
  `applyPostProcessing = cameraData.postProcessEnabled && this.postProcessEnabled`
  (`URP/Runtime/UniversalRendererRenderGraph.cs:648`), per camera in `RenderCameraStack`
  (`URP/Runtime/UniversalRenderPipeline.cs:1118-1178`). Because §1.4 forces the overlay camera's flag to the player's
  setting, the frame appears to be post-processed after the base camera and again after the view-model camera
  whenever the overlay is enabled (first person with a weapon drawn, or the wrist check). **[not run]**

### 1.7 Scene colour on demand: the one precedent

The opaque texture is off for the pipeline, but `BurnZone.SetHaze` turns it on for the player's view camera only
while a heat pocket is near and Reduced Motion is off: `cameraData.requiresColorOption = CameraOverrideOption.On`,
and back to `UsePipelineSettings` afterwards, guarded by an owner flag so two zones do not fight
(`A/Scripts/BurnZones/BurnZone.cs:323-337`). `A/Shaders/BurnZones/HeatHaze.shader` then refracts
`SampleSceneColor` (:41, :128), limited by scene depth (:40, :78), and draws nothing when the texture is the 1x1
placeholder or the strength is 0 (header comment :1-9). `_CameraOpaqueTexture` is taken after opaques, so it does
not contain transparent surfaces or the interface.

---

## 2. Every UIDocument and PanelSettings

### 2.1 The one PanelSettings: `A/UI/CityPanel.asset` (guid 4bc1f1ac...)

| Field | Value | Line |
| --- | --- | --- |
| Theme | `U/Assets/UI Toolkit/UnityThemes/UnityDefaultRuntimeTheme.tss` | 15 |
| Target texture | none | 17 |
| Render mode | 0 = ScreenSpaceOverlay | 18 |
| Collider update mode / collider is trigger (world-space only) | 0 / 1 | 19-20 |
| Scale mode | 2 = ScaleWithScreenSize | 21 |
| Pixels per unit (world-space only) | 100 | 23 |
| Scale | 1 | 24 |
| Reference resolution | **1920 x 1080** | 27 |
| Screen match mode / match | 0 = MatchWidthOrHeight / **0.5** | 28-29 |
| Sorting order | 0 | 30 |
| Target display | 0 | 31 |
| Clear depth-stencil / clear colour | 1 / 0 | 33-34 |
| Vertex budget | 20000 | 36 |
| Extra vertex channels | 0 (none) | 37 |
| Texture slot count | 8 | 38 |
| Dynamic atlas | 1024 to 4096, max sub-texture 512, all filters | 39-43 |
| Force gamma rendering | 0 | 53 |
| Text settings | none (no `PanelTextSettings`, no authored `FontAsset` in the project) | 54 |

Created once by `A/Editor/CreateCityLoop.cs:39-40` (a one-time installer; re-running it would call
`AssetDatabase.CreateAsset` on the same path).

Consequences of the scale settings: the panel is 1920 x 1080 panel units at any 16:9 size (scale 2 at 3840 x 2160).
At other aspects both dimensions move (for example 2560 x 1080 gives about 2217 x 935 units). The HUD already reacts
to this: `root.EnableInClassList("compact", root.resolvedStyle.width < 1780)` and a `small-window` class from
`Screen.width < 1500 || Screen.height < 900` (`A/Scripts/CityHud.cs:320-325`). "UI scaling" today is a USS class
(`lattice-large-text`, `A/Scripts/CityHud.cs:330`), not `PanelSettings.scale`.

### 2.2 The one UIDocument: SCENE:254428, on GameObject `City HUD` (SCENE:254386, layer 0)

| Field | Value | Line |
| --- | --- | --- |
| Panel settings | CityPanel.asset | SCENE:254440 |
| Source asset | `A/UI/CityHUD.uxml` (guid 77b85715...) | 254442 |
| Sorting order | 0 | 254443 |
| Position | 0 | 254444 |
| World-space size mode / width / height | 1 / 1920 / 1080 (unused in overlay mode) | 254445-254447 |
| Pivot, world-space collider | 0, none | 254448-254450 |

Components sharing that GameObject and therefore that document root:

| Component | Scene line | Script | Uses the document via |
| --- | --- | --- | --- |
| `CityHud` | 254407 | `A/Scripts/CityHud.cs` | `[RequireComponent(typeof(UIDocument))]` :9, root at :68 |
| `CombatHud` | 254467 | `A/Scripts/Combat/CombatHud.cs` | :13, :80 |
| `BurnHud` | 254498 | `A/Scripts/BurnZones/BurnHud.cs` | :10, :51 |
| `BurnInspect` | 254516 | `A/Scripts/BurnZones/BurnInspect.cs` | no document use of its own |

Everything else is hosted inside the same root, not in documents of its own:

| Guest | How it gets in |
| --- | --- |
| Start menu | `<ui:Template>` / `<ui:Instance>` of `StartupMenu.uxml` inside `CityHUD.uxml:8, 45` |
| Stylesheets | `CityHUD.uss`, `MerchantPanel.uss`, `EquipmentIcons.uss`, `LatticeTerminal.uss`, `LatticePack.uss` declared at `CityHUD.uxml:3-7` |
| Photo mode panel | `A/Scripts/Camera/PhotoMode.cs:330-367`; the comment at :336 states the rule: "Hosted inside the HUD's own document so the scene keeps a single UIDocument for QA and focus handling." |
| Developer time menu | `A/Scripts/DeveloperTimeMenu.cs:44-45` (`CloneTree`) |
| Bench HUD, bench tutor, bench voice captions | `A/Scripts/Assembly/AssemblySession.cs:209`, `A/Scripts/Assembly/Tutor/BenchTutor.cs:101,234,280`, `A/Scripts/Assembly/BenchVoice.cs:94` |
| Bark captions | `A/Scripts/Npc/BarkDirector.cs:147` |
| Lattice shell, world map, slate | stylesheets from `Resources` added to the root: `A/Scripts/LatticeShell.cs:48-49`, `A/Scripts/Map/WorldMapPanel.cs:40-41`, `A/Scripts/Slate/SlatePanel.cs:38-39` |

Code that assumes there is exactly one UIDocument (a second document makes these ambiguous):

| Place | What it does |
| --- | --- |
| `A/Scripts/NativeQa.cs:41` | `document = FindAnyObjectByType<UIDocument>()`, then used for pointer picking (:193-198), the whole `ui-layout.json` walk (:216-217) and HUD hiding (:50, :115) |
| `A/Scripts/NativeVisualReview.cs:25-37` | hides "the HUD" by setting that one document's root opacity |
| `A/Editor/PortDiagnostics.cs:42` | `FindAnyObjectByType<UIDocument>()` |
| `A/Scripts/Camera/PhotoMode.cs:304-315` | hides every UIDocument's top-level children (copes with several, but only with UIDocuments, not with meshes) |
| `A/Scripts/Camera/PhotoMode.cs:334` | falls back to `FindAnyObjectByType<UIDocument>()` |
| 14 Edit Mode test files | clone `CityHUD.uxml` with no panel, e.g. `A/Tests/Editor/InterfacePresentationTests.cs:213` (list in §8) |

Other scene facts that touch panel input: a uGUI `EventSystem` plus `InputSystemUIInputModule` exists on
`UI Event System` (SCENE:67690; module at 67708, EventSystem at 67739). There is no `PanelInputConfiguration` in the scene.

---

## 3. 3D into the interface, and the interface into textures

### 3.1 Scene cameras (754 Camera components; 749 are disabled or inactive review cameras, `cam_*` or unnamed prefab instances)

| Camera | Scene line (Camera / URP data) | Enabled | Type | Culling mask | Clear | FOV / near / far | Post / AA (saved) | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `MainCamera` (tag MainCamera) | 621891 / 621998 | yes | Base | `0xFFFFFDFF` = everything except layer 9 | skybox | 50 / 0.08 / 1600 | on / TAA High | stack = [View model camera]; depth texture "use pipeline" (on), opaque texture "use pipeline" (off); carries `FollowCamera`, `CameraImpulse`, `PhotoMode`, `ConversationCamera` (621958-622107) |
| `View model camera` | 646975 / 647026 | yes in file, disabled at `Start` | **Overlay** | `512` = layer 9 only | depth only | 50 / 0.01 / 4 | off / none | no shadows, no depth texture; enabled only while something is on the overlay (`A/Scripts/Combat/FirstPersonViewModel.cs:66, 107-108`) |
| `Preview camera` | 744242 / 744198 | no | Base, depth -20 | `1024` = layer 10 only | solid colour | 24 / 0.3 / 20 | off / none, volume mask 0 | target texture = scene-embedded `Colonist preview` RenderTexture (SCENE:72270, 640 x 960, MSAA 4), replaced at runtime |
| `portrait`, `character` | 110239, 429646 | no | Base | all | skybox | 35 / 0.08 / 650 | on / TAA | disabled leftovers |

`CityHud` remembers MainCamera's culling mask and clear flags at `Start` and writes them back when the start menu
closes (`A/Scripts/CityHud.cs:69, 282-289`; the menu sets the mask to 0). A culling-mask change made by other code
before that restore is lost.

### 3.2 3D into the interface: `CharacterPreview` (the only instance)

`A/Scripts/CharacterPreview.cs`, component at SCENE:211122 (`previewLayer: 10`, `excludeLayers: 512`,
`resolution: 640 x 1040`, `msaa: 4`, FOV 24, distance 5).

1. `SetActive(true)` (:147-169) creates, once per session, a `RenderTexture(640, 1040, 24, ARGB32)` with MSAA 4
   (:156) and points the preview camera at it: culling mask `1 << previewLayer`, solid colour clear to
   `(0,0,0,0)`, **`allowHDR = false`**, post-processing off, AA none, colour/depth texture off, volume mask 0,
   shadows on (:161-165). HDR off plus an ARGB32 target is what keeps a usable alpha channel (the pipeline's HDR
   buffer has none, §1.2).
2. It does not move the player to a studio. In `beginCameraRendering` for the preview camera only (:258-278) it
   moves the player's renderers to layer 10, turns `ShadowsOnly` renderers back on, disables the sun and sky fill
   (`muteLights`), disables every other light within `range + 1.2 m` of the player, and enables three studio lights
   (children of the camera, light culling mask 1024). `endCameraRendering` undoes all of it (:279-289). The world
   camera never sees the swap; an Edit Mode test pins this (`A/Tests/Editor/PackPanelTests.cs:256-296`).
3. Weapon inspection (:83-122): builds a display-only copy of the weapon (mesh filters and baked skinned meshes,
   renderers disabled, layer 10, parked at y = -10000), scales it to 0.34 m (pistol) or 0.9 m, and enables its
   renderers only inside the preview pass. Weapon mod children follow `WeaponLoadout`.
4. Shown in the pack as a background image:
   `previewView.style.backgroundImage = new StyleBackground(Background.FromRenderTexture(preview.Texture))`
   (`A/Scripts/PackPanel.cs:328`). Drag-to-rotate is plain pointer capture on that element (:95-99, :831-839) feeding
   `preview.Drag(pixels)` (`CharacterPreview.cs:209`).
5. Panel-to-3D registration already exists: `TryPartPoint(part, out uv)` projects named bones through the preview
   camera into 0..1 picture coordinates for the armour body map (:170-208).

Costs and limits: one extra full URP camera render per frame while the pack shows it; the list of lights to mute is
collected when the preview is switched on (:255-256), so a light created afterwards is not muted.

### 3.3 The interface into pixels (whole-screen only)

| Path | Code | Contains |
| --- | --- | --- |
| QA capture | `ScreenCapture.CaptureScreenshot(...)`, `A/Scripts/NativeQa.cs:89` | the finished back buffer, interface included |
| Photo mode 1x | hide panel and interface, wait a frame, `ScreenCapture.CaptureScreenshotAsTexture()`, `A/Scripts/Camera/PhotoMode.cs:436-453` | back buffer; interface hidden by setting `display: none` on every UIDocument's top-level children (:304-315) |
| Photo mode supersampled | `new RenderTexture(w, h, R8G8B8A8_SRGB, 24)`, `RenderPipeline.SubmitRenderRequest(lens, new StandardRequest { destination = rt })`, `ReadPixels`, PNG on a worker thread, `PhotoMode.cs:467-507` | **the camera only**: overlay panels are not in it, but anything the camera itself draws (a world-space panel, a hologram mesh) would be |
| Map survey (Editor only) | orthographic camera into a 2x RenderTexture, blit down, `EncodeToPNG`, `A/Editor/WorldMapInstall20261119.cs:170-202`; result in `A/Resources/WorldMap/WorldMapSurvey.asset` and `A/Art/WorldMap/*.png` | baked textures shown by `WorldMapRenderer` as element backgrounds (`A/Scripts/Map/WorldMapRenderer.cs:51-75`) |

No code sets `PanelSettings.targetTexture`, no code blits a panel, and there is no world-space panel.

### 3.4 World-space annotations that already exist (screen-space elements that follow world points)

All use the same two calls: `Camera.WorldToViewportPoint` for the visibility test, then
`RuntimePanelUtils.CameraTransformWorldToPanel(root.panel, world, worldCamera)` for the position.

| What | Where |
| --- | --- |
| NPC name tags, with a line-of-sight raycast | `A/Scripts/CityHud.cs:488-500`, `InSight` at :645-654 |
| Droid health bars and target markers | `A/Scripts/Combat/CombatHud.cs:417-425, 497-502` |
| Burn-zone markers | `A/Scripts/BurnZones/BurnHud.cs:190-196` |
| Bench tutor pointers | `A/Scripts/Assembly/Tutor/BenchTutor.cs:291-292` |
| Compass (camera heading to strip offset) | `A/Scripts/CityHud.cs:655-668`, `A/Scripts/Combat/CombatHud.cs:232` |

Vector drawing in the panel (`generateVisualContent` + `Painter2D`) is already used in four places:
`A/Scripts/Map/WorldMapRenderer.cs:35-40` (three layered canvases), `A/Scripts/LatticeShell.cs:99`,
`A/Scripts/Journal/FreightSketch.cs:14`, `A/Scripts/CharacterLoadoutPanel.cs:365` (body-map leader lines).

### 3.5 The existing wrist device rendering

`A/Scripts/Combat/LatticeWristVisuals.cs` instantiates `Resources/Lattice/WristProcessor` onto the left forearm of
the body rig and of both first-person arm rigs (`BindHardware` :142-173, `Attach` :176-189), copies the forearm's
layer onto it (:184) and turns shadow casting off on the ViewModel layer (:185-187). Its brief first-person "wrist check" renders through the
existing overlay camera (`FirstPersonViewModel.wristCheck`, `A/Scripts/Combat/FirstPersonViewModel.cs:55, 66`).
It is skipped under Reduced Motion and in photo mode (:64, :107). Another mapper owns the behaviour; the rendering fact
is that a first-person wrist object already lives on layer 9 and is drawn by the overlay camera.

---

## 4. Layers and rendering layers

### 4.1 GameObject layers (`U/ProjectSettings/TagManager.asset:7-39`; layer index = line number - 8)

| # | Name | Objects in SCENE | Used for |
| --- | --- | --- | --- |
| 0 | Default | 4408 (plus 848 prefab-stripped) | the world, cameras, volumes, the HUD object |
| 1 | TransparentFX | 0 | unused |
| 2 | Ignore Raycast | 0 | unused. Note that the project's physics masks are explicit, so this layer is **not** ignored by them |
| 4 | Water | 0 | unused |
| 5 | UI | 0 | unused |
| 8 | *(unnamed)* | 89 | **the player**: `Player` root and its worn pack, belt, pouch and scabbard mounts. Every gameplay physics mask is `~(1 << 8)`: `FollowCamera.worldMask` (`A/Scripts/FollowCamera.cs:13`), `PlayerMotor.worldMask` (`A/Scripts/PlayerMotor.cs:13`), `PlayerCombat.shotMask` (`A/Scripts/Combat/PlayerCombat.cs:46`), `DroidBolt.worldMask` (`A/Scripts/Combat/DroidBolt.cs:14`), `FeralDroid.groundMask` (:53), `FootstepAudio.groundMask` (:40), `SalvageCache.groundMask` (:40), `PackDrop` (:93), `GameSession.TalkSightMask` (:172), name-tag sight (`CityHud.cs:650`), `BarkDirector` (:241) |
| 9 | ViewModel | 54 (plus 113 prefab overrides) | first-person arms, weapons, mods, muzzle cards. MainCamera excludes it, the overlay camera draws only it, `CharacterPreview.excludeLayers` skips it. Created by `A/Editor/WeaponFeelPass.cs:50-57`. Pinned by `A/Tests/Editor/CharacterFeelTests.cs:94-100` |
| 10 | CharacterPreview | 0 at rest | transient: the player joins it only inside the preview camera's pass; weapon display copies sit on it with renderers off. Created by `A/Editor/CharacterPreviewInstaller.cs:14, 81-94` |
| 3, 6, 7, 11-31 | *(empty)* | 0 | free |

Sorting layers: `Default` only (`TagManager.asset:40-43`).

### 4.2 Rendering layers (light layers)

Names: `Default`, `Light Layer 1` ... `Light Layer 7` (`TagManager.asset:44-52`; URP global settings
`UniversalRenderPipelineGlobalSettings.asset:94-102`). `m_SupportsLightLayers: 1` (`PC_RPAsset.asset:76`).

| Bit | Value | Used by |
| --- | --- | --- |
| 0 | 1 | everything (1812 renderers and 119 lights with explicit mask 1). `LightBudget` only gives a demoted lamp a pool if the lamp lights bit 0 (`A/Scripts/Lighting/LightBudget.cs:204`) |
| 7 | 128 | **interior lighting**: 17 scene lights have mask 128 and 7 renderers 129. `InteriorLighting` adds bit 7 to room renderers and to actors while they are inside, and sets interior lamps to that bit only (`A/Scripts/InteriorLighting.cs:67-68, 152`). `AssemblyFeedback` also sets bit 7 on its line (`A/Scripts/Assembly/AssemblyFeedback.cs:67`) |
| 1-6 | 2-64 | not used anywhere in the scene or scripts |

Light culling masks in the scene: 133 lights "everything", 3 lights `1024` (the preview studio lights). The preview
does not rely on the light culling mask; it enables those lights only inside its own pass (§3.2).

---

## 5. Shader conventions and how shaders reach the player

### 5.1 Conventions

- 27 `.shader` files, **all hand-written ShaderLab with HLSL** (`HLSLPROGRAM`), plus 2 Shader Graphs, both decals
  (`A/Art/Weathering/WardDecal.shadergraph`, `A/Art/WallFootDrifts/Shaders/WFD_Decal.shadergraph`). There is no UI
  shader of any kind in the project.
- Naming: `Shader "Athen Hill/<Name>"`. SubShader tags always include `"RenderPipeline"="UniversalPipeline"`.
- Includes by package path, e.g. `#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"`.
- Material properties live in `CBUFFER_START(UnityPerMaterial)` (SRP Batcher compatible); textures with
  `TEXTURE2D` / `SAMPLER`; functions named `Vert` / `Frag`; structs `Attributes` / `Varyings`.
- Lit shaders are forks of URP Lit split into pass includes
  (`A/Shaders/WardCanopy/*.hlsl`, `WardGroundCover/`, `WardTree/`, `BenchSurface/`, `BurnZones/BurnCommon.hlsl`).

Three examples read in full:

| Shader | Pattern worth copying |
| --- | --- |
| `A/Shaders/LampPool.shader` | Additive screen-space effect on a box: `Queue = Transparent-120`, `LightMode = UniversalForward`, `Blend One One`, `ZWrite Off`, `ZTest GEqual`, `Cull Front` (:23-31). Reconstructs world position from the **camera depth texture** (`DeclareDepthTexture.hlsl`, `SampleSceneDepth`, `ComputeWorldSpacePosition`, :36-37, :65-71) with the reversed-Z / OpenGL branch (:66-70), derives a normal from `ddx/ddy` (:97), applies fog (:101-102). Colours are passed as **vectors**, not `Color` properties, to avoid gamma conversion (:11, :18) |
| `A/Shaders/DriftingDust.shader` | Minimal unlit alpha-blended card, no LightMode tag, distance fade computed in the vertex stage (:6-8, :22-31) |
| `A/Shaders/BurnZones/HeatHaze.shader` (header and pass setup read) | Refraction of the scene colour on a box's back faces: `Queue = Transparent-100`, `ZTest Always`, `Cull Front`, depth-limited (:24-41, :78, :128); fails safe when the opaque texture is absent (:1-9). See §1.7 |
| `A/Shaders/CheckpointLettering.shader` | World-space lettering from a font atlas alpha: `LightMode = SRPDefaultUnlit`, alpha blend, `ZTest LEqual`, fog (:5-9, :21-22). The only existing "text in the world" shader |

Global shader state driven from scripts exists (`_AthenAtmosphereTime`, read back at `A/Scripts/NativeQa.cs:204`; the
terrain time/haze globals, saved for restore at `A/Scripts/CityTimeOfDay.cs:68-69`).

### 5.2 How shaders are kept in player builds

- `A/Editor/LinuxBuild.cs:20-24` builds exactly one scene (`ImportBaseline.ScenePath`, `A/Editor/ImportBaseline.cs:17`)
  for OpenGL Core, Development or Release, to `Builds/LinuxDevelopment` or `Builds/Linux`.
- **Runtime code never calls `Shader.Find`** (0 hits in `A/Scripts`). A shader ships because a **material asset** is
  referenced by a serialized field in the scene, or by something under a `Resources` folder. Example:
  `LightBudget.poolMaterial` (`A/Scripts/Lighting/LightBudget.cs:45`), instanced at runtime with `new Material(poolMaterial)` (:221).
  The other runtime `new Material(...)` calls copy a serialized material too (`CityTimeOfDay.cs:78`, `CityLightCircuit.cs:51`).
- `m_AlwaysIncludedShaders` holds only seven Unity built-ins, nothing from the project
  (`U/ProjectSettings/GraphicsSettings.asset:29-36`); there is no `.shadervariants` collection and no preloaded list (:37).
- URP strips unused variants, unused post-processing variants and debug variants
  (`UniversalRenderPipelineGlobalSettings.asset:335-341`, also :16-31).
- `Resources` folders: `A/Resources` (catalogs, `LatticeShell.uss`, `Lattice/WristProcessor.glb`, `Slate/`, `UI/ImplantBody.png`,
  `WeaponPreviews/FieldRifle.glb`, `WorldMap/`) and `U/Assets/Resources`. Stylesheets and textures are already loaded
  from there (`A/Scripts/LatticeShell.cs:48, 79`, `A/Scripts/Map/WorldMapPanel.cs:40`, `A/Scripts/Slate/SlatePanel.cs:38-42`).
- Fonts are raw TTFs referenced from USS (`-unity-font: url("Art/ColonySans.ttf")`, `A/UI/CityHUD.uss:2`), plus
  `LiberationMono-*.ttf`; `LinuxBuild.cs:27-28` copies their licences beside the player.

So a new material for a panel, a hologram mesh or a custom UI filter must be referenced from the saved scene, from a
`Resources` asset, or from a USS/PanelSettings asset that the scene references. A shader that only code names will
be missing from the player and will not be caught by a compile or by Edit Mode tests.

---

## 6. UI Toolkit API availability, verified by compiling

Method: `unity/tools/compile_check.py` replays the Bee response files in `U/Library/Bee/artifacts/*.dag/` with the
Editor's Roslyn. The probe did the same with the references and defines only (no project sources), once against
the **Editor** configuration (`2400b0aE.dag/AthenHill.Runtime.rsp`, Editor `Managed/UnityEngine` assemblies) and
once against the **development player** configuration (`2400b0aPDev.dag/AthenHill.Runtime.rsp`, which references
`PlaybackEngines/LinuxStandaloneSupport/Variations/mono/Managed/UnityEngine.UIElementsModule.dll`). Results were
identical in both. "Exists" below therefore means "public in the Linux player assembly". It does not prove the
feature renders correctly on OpenGL Core; none of these APIs is used by the project today.

### 6.1 Panel to texture, and screen-to-panel mapping

| API | Result | Signature / caveat |
| --- | --- | --- |
| `PanelSettings.targetTexture` | **exists** | `RenderTexture targetTexture { get; set; }`. XML: "Specifies a Render Texture to render the panel's UI on." |
| `PanelSettings.SetScreenToPanelSpaceFunction` | **exists** | `void SetScreenToPanelSpaceFunction(Func<Vector2, Vector2>)`. XML: "For overlay panels, this function returns the input value. ... Set to null to revert to the default behavior." |
| `PanelSettings.SetScreenToPanelSpaceFunction3D` | **exists** | `void (Func<Vector2, Vector3>)`, same summary |
| `PanelSettings.clearColor`, `colorClearValue`, `clearDepthStencil`, `depthClearValue` | exist | bool, Color, bool, float |
| `PanelSettings.scaleMode`, `scale`, `referenceResolution`, `screenMatchMode`, `match`, `sortingOrder` (float), `targetDisplay` | exist | |
| `PanelSettings.textureSlotCount` | exists | type is the enum `TextureSlotCount` (e.g. `.Eight`), not an int |
| `RuntimePanelUtils.ScreenToPanel(IPanel, Vector2)`, `CameraTransformWorldToPanel`, `CameraTransformWorldToPanelRect` | exist | already used by the project (§3.4) |
| `IPanel.Pick(Vector2)`, `PickAll(Vector2, List<VisualElement>)` | exist | panel-space point in; already used (`A/Scripts/CityHud.cs:297`) |

### 6.2 World-space panels

| API | Result | Signature / caveat |
| --- | --- | --- |
| `PanelSettings.renderMode`, `PanelRenderMode.WorldSpace`, `.ScreenSpaceOverlay` | **exist** | XML: WorldSpace "Renders the panel as an object within the 3D world." There is **no** `ScreenSpaceCamera` mode (CS0117) |
| `UIDocument.worldSpaceSizeMode` | exists | type is the **top-level** enum `WorldSpaceSizeMode { Dynamic, Fixed }`. The nested `UIDocument.WorldSpaceSizeMode` is obsolete **as an error** (CS0619) |
| `UIDocument.worldSpaceSize` | exists | `Vector2`, used when the mode is Fixed |
| `UIDocument.pivot`, `pivotReferenceSize`, `position`, `sortingOrder` (float), `parentUI`, `runtimePanel` | exist | `runtimePanel` is `IRuntimePanel` with `panelSettings` and `selectableGameObject` |
| `UIRenderer` | exists | derives from `Renderer` (has `sortingOrder`, `renderingLayerMask`, `sharedMaterial`). XML: "added automatically by the UIDocument when the PanelSettings asset is configured in world-space" |
| `PanelSettings.pixelsPerUnit`, `colliderUpdateMode`, `colliderIsTrigger` | **not public** (CS1061) | they exist only as serialized fields (`A/UI/CityPanel.asset:19-20, 23`): set them in the asset, not from runtime code |
| `UIDocument.worldSpaceCollider` | not public (CS1061) | serialized only (SCENE:254450) |
| `PanelInputConfiguration` (component) | **exists** | `processWorldSpaceInput` (bool, default on), `interactionLayers` (LayerMask), `maxInteractionDistance` (float), `eventCameras` (Camera[]), `defaultEventCameraIsMainCamera` (bool, default on), `panelInputRedirection` (`Never` / `AutoSwitch` / `Always`), `autoCreatePanelComponents` |
| | | XML on `interactionLayers`: "Any UIDocument with one or more Collider on the Interaction Layers, or with GameObject children with colliders on the Interaction Layers, sends pointer events corresponding to the input rays to its panel. **Other Colliders on those layers block panel events.**" |
| | | XML on `PanelInputRedirection.AutoSwitch`: "As long as an EventSystem is active, it serves as the source of input for all UI." The scene has an active EventSystem (SCENE:67739) with `InputSystemUIInputModule` (SCENE:67708) |
| `UIToolkitInputConfiguration.SetRuntimeInputBackend` | obsolete as an error | "This method has no effect and can be safely removed." |

### 6.3 Drawing: Painter2D and MeshGenerationContext

| API | Result | Signature / caveat |
| --- | --- | --- |
| `MeshGenerationContext.painter2D` | exists | already used |
| `DrawVectorImage(VectorImage, Vector2 offset, Angle rotation, Vector2 scale)` | **exists** | also an overload with a trailing `int userData` |
| `DrawText(string, Vector2, float fontSize, Color, FontAsset font = null)` | **exists** | the font parameter is optional; XML: null uses the element's font. `DrawTextStandard(...)` also exists |
| `AllocateTempMesh(int vertexCount, int indexCount, out NativeSlice<Vertex>, out NativeSlice<ushort>)` | **exists** | max 65535 vertices |
| `AllocateTempMesh(ExtraVertexChannels, int, int, out UIMesh)` | exists | `UIMesh` carries `vertices`, `indices`, `normal`, `tangent`, `uv1`-`uv3` |
| `DrawMesh(NativeSlice<Vertex>, NativeSlice<ushort>, Texture)` and overloads with `TextureOptions` (`PremultipliedAlpha`, `SkipDynamicAtlas`), `int userData`, `ref UIMesh` | exist | |
| `Allocate(int, int, Texture)` returning `MeshWriteData` | exists | the older path |
| `Painter2D`: `strokeGradient`, `fillGradient`, `fillTexture`, `SetDashPattern(float, float)`, `SetDashPattern(ReadOnlySpan<float>)`, `dashOffset`, `PushClip()` / `PopClip()`, `miterLimit`, `lineCap`, `lineJoin`, `Fill(FillRule)`, `Arc`, `ArcTo`, `BezierCurveTo`, `QuadraticCurveTo` | all exist | `WorldMapRenderer` hand-rolls dashes (`:291-299`); a native dash pattern is available |
| `new Painter2D()` (detached), `SaveToVectorImage(VectorImage)`, `Dispose()` | exist | runtime vector images can be built in code |
| `VisualElement.AddMeshModifier(MeshModificationCallback, bool recursive, int order)`, `RemoveMeshModifier`, `ClearMeshModifiers` | **exist** | XML: "runs after this element's mesh generation completes, before its vertex data is copied to the GPU ... Panel-wide post-processing is achieved by registering recursively on the panel root element." `MeshModificationContext.draws` yields `DrawData` with `vertices`, `indices`, `renderType` (Solid / Texture / SdfText / BitmapText / Gradient), `phase` (Background / Border / Content / Mask), `userData`, `GetUv1(bool)` ... |

### 6.4 Materials, filters, vector images, text, hints

| API | Result | Signature / caveat |
| --- | --- | --- |
| `IStyle.unityMaterial` | **exists** | `StyleMaterialDefinition`; accepts `new MaterialDefinition(Material)`, a `Material` implicitly, or `StyleKeyword.Null`. `resolvedStyle.unityMaterial.material` readable |
| `MaterialDefinition` | exists | `FromMaterial(Material)`, per-element overrides `SetFloat/SetColor/SetVector/SetTexture(string, ...)` and getters |
| `PanelSettings.extraVertexChannels` / `IPanel.extraVertexChannels` | exists | flags `Normal`, `Tangent`, `TexCoord1`-`3`. XML: "Optional per-vertex channels that custom **ShaderGraph** shaders attached to this panel can read." |
| Shader Graph "UI" target | present in the installed packages | `U/Library/PackageCache/com.unity.shadergraph@8755d5a372ae/Editor/Generation/Targets/UITK/` and `URP/Editor/ShaderGraph/Includes/UITKPass.hlsl`, templates `UITKBasicTemplate.shadergraph`, `UITKFullTemplate.shadergraph`. The graph gets vertex and fragment stages, tint and opacity separately, optional world position |
| Hand-written UI shaders | possible but undocumented | must include the Editor's `Resources/CGIncludes/Internal/UnityUIE.cginc` (1,072 lines; keywords `_UIE_TEXTURE_SLOT_COUNT_*`, `_UIE_RENDER_TYPE_*`, `_UIE_FORCE_GAMMA`) and follow `uie_std_vert` as `UITKPass.hlsl` does |
| `IStyle.filter` | **exists** | `StyleList<FilterFunction>`; assign a `List<FilterFunction>` |
| `IStyle.backdropFilter` | **exists** | same type; XML: "Filter effects to apply to the area behind the element." URP supports it for overlay panels through a composite path (`URP/Runtime/Passes/DrawScreenSpaceUIPass.cs:49-55`) |
| `FilterFunctionType` | exists | `Blur` (sigma), `Contrast`, `DropShadow` (offsetX, offsetY, blur sigma, colour), `Grayscale`, `HueRotate`, `Invert`, `Opacity`, `Sepia`, `Tint`, `Custom`. **No** `Brightness` or `Saturate` |
| Custom filters | exist | `FilterFunctionDefinition` (ScriptableObject: `filterName`, `parameters`, `passes`), `PostProcessingPass { material, passIndex, parameterBindings, writeMargins, applySettingsCallback(MaterialPropertyBlock, FilterPassContext), computeRequiredReadMarginsCallback }`; shader include `Resources/CGIncludes/UnityUIEFilter.cginc` |
| `VectorImage` at runtime | **exists** | `ScriptableObject.CreateInstance<VectorImage>()`, `width`, `height`; `new StyleBackground(VectorImage)`, `Background.FromVectorImage`, `Image.vectorImage`. The built-in `Unity.VectorGraphics` module (with `SVGParser`) is referenced by the runtime assembly |
| `IStyle.textShadow` | exists | `TextShadow { offset, blurRadius, color }`; already used in USS (`A/UI/CityHUD.uss:85, 949` and 11 more) |
| `IStyle.unityTextOutlineWidth` / `unityTextOutlineColor` | exist | used once in USS (`A/UI/StartupMenu.uss`) |
| `IStyle.unityTextGenerator`, `unityTextAutoSize`, `letterSpacing` | exist | |
| `VisualElement.usageHints` | **exists** | flags `DynamicTransform`, `GroupTransform`, `MaskContainer`, `DynamicColor`, `DynamicPostProcessing`, `LargePixelCoverage`. XML: "can only be set when the VisualElement is not yet part of a Panel. Once part of a Panel ... attempts to change it will throw an exception." The project sets `DynamicTransform` at construction on name tags and compass ticks and labels (`A/Scripts/CityHud.cs:152, 163-164`), nowhere else |
| `IStyle.rotate` with an axis, `translate` with z, `scale`, `transformOrigin`, `aspectRatio` | exist | `new Rotate(Angle, Vector3 axis)` and `new Translate(x, y, z)` compile |
| `Background.FromRenderTexture` | exists | already used (`A/Scripts/PackPanel.cs:328`) |
| CSS-style `mask`, `mix-blend-mode`, `background-blend-mode`, `box-shadow`, `perspective`, `clip-path` | **do not exist** (CS1061) | |

### 6.5 URP calls checked in the same way (all compile against the player)

`GetUniversalAdditionalCameraData`, `renderType = CameraRenderType.Overlay`, `cameraStack`, `SetRenderer(int)`,
`requiresDepthTexture`, `requiresColorTexture`, `volumeLayerMask`, `renderPostProcessing`, `antialiasing`,
`allowHDROutput`, `RenderPipeline.StandardRequest` / `SupportsRenderRequest`,
`UniversalRenderPipeline.maxVisibleAdditionalLights`, `UniversalRenderPipelineAsset.supportsCameraDepthTexture`,
`supportsCameraOpaqueTexture` (settable at runtime), `supportsHDR`.

---

## 7. Findings: which technical routes are open on this build

These are findings about what the build allows, not recommendations.

### 7.1 (a) A panel rendered to a texture and shown on a mesh, with exact pointer mapping

Open at the API level: `PanelSettings.targetTexture` and `SetScreenToPanelSpaceFunction` are public in the player
assembly (§6.1). Constraints found:

1. It needs a **second PanelSettings asset and a second UIDocument**. The project has one of each and several places
   assume that (§2.2 table). Guests that live in the HUD root today (photo panel, bench HUD, captions) would stay
   on the screen panel unless moved.
2. The pointer function receives screen coordinates and must return panel coordinates. The XML documentation gives
   no convention for "pointer is not over the panel"; that was not established here.
3. The existing "pointer is over UI" test picks only in the HUD's own panel
   (`root.panel.Pick(RuntimePanelUtils.ScreenToPanel(root.panel, point))`, `A/Scripts/CityHud.cs:292-299`).
4. The mesh that shows the texture is drawn by a scene camera, so §1.6 applies to it:
   - on **MainCamera**: ACES tonemapping, bloom above about 1.05, time-of-day exposure, vignette 0.26, grain 0.1,
     chromatic aberration, conversation/photo depth of field, render scale (75 % on Low), and by the reading in
     §1.3 no anti-aliasing with the default setting;
   - on the **view-model overlay camera** (layer 9): drawn over the world with its own depth, FOV copied from the
     main camera, near 0.01 / far 4, no shadows, no depth texture; its post-processing flag follows the player's
     video setting (§1.4), and TAA does not run on overlay cameras.
5. A camera that renders 3D **into** a texture for the panel (weapon, body, map terrain) must follow the
   `CharacterPreview` recipe to keep alpha: `allowHDR = false`, ARGB32 target, post-processing off, volume mask 0,
   and re-assert those values after `GameSettings` has run (§1.4, §3.2).
6. The panel's dynamic atlas only takes textures up to 512 px (`CityPanel.asset:39-43`); a large RenderTexture
   background is drawn from its own texture slot (8 slots per batch, :38).
7. Which texture format and colour-space handling the panel wants for a target texture was not established.

### 7.2 (b) A true world-space UI Toolkit panel

Open at the API level: `PanelRenderMode.WorldSpace`, `UIDocument.worldSpaceSize` / `worldSpaceSizeMode` / `pivot`,
`UIRenderer`, `PanelInputConfiguration` (§6.2). Constraints found:

1. Size in metres comes from **pixels per unit**, and the collider behaviour from two more fields, none of which is
   public API: they must be set in the PanelSettings asset (or by an Editor script through `SerializedObject`).
2. Input is a physics raycast against colliders on `interactionLayers`, from `eventCameras` (default: the camera
   tagged MainCamera) up to `maxInteractionDistance`. In this project:
   - every gameplay ray uses the mask `~(1 << 8)` (§4.1), so a **non-trigger** collider on any layer but 8 would
     stop bullets, the camera boom, footsteps, name-tag sight lines, droid bolts and loot placement. Most of those
     casts pass `QueryTriggerInteraction.Ignore`, and the asset default is "collider is trigger: 1";
   - "Other Colliders on those layers block panel events" (XML), so the choice of interaction layer matters;
   - the scene already has a uGUI EventSystem with the Input System UI module, so with the default redirection
     mode panel input flows through it. How that interacts with the game's own cursor lock and `GameInput` was not
     examined here.
3. `UIRenderer` is a `Renderer`, so the panel is scene geometry and §1.6 applies exactly as in 7.1 point 4. Which
   camera draws it follows the GameObject's layer and the cameras' culling masks (MainCamera: all but 9; overlay:
   9 only). Which URP pass and queue it lands in, and whether it writes depth, was not established.
4. The supersampled photo-mode capture renders the camera directly (§3.3), so a world-space panel would appear in
   that picture unless hidden; `PhotoMode.HideInterface` does hide UIDocument roots (:304-315).
5. No precedent in the project: no world-space panel, no `PanelInputConfiguration`, and the UI shader variants a
   world-space panel needs have never been built into this OpenGL Core player.

### 7.3 (c) Custom per-element shaders

Open at the API level by three routes (§6.4): `style.unityMaterial` with a UI Shader Graph, custom `filter` /
`backdropFilter` passes with a material, and mesh modifiers that rewrite generated vertices (with extra vertex
channels). Constraints found:

1. The supported authoring route for element materials is **Shader Graph with the UI material type**. The project's
   convention is hand-written HLSL (27 of 29 shaders) and it has no UI shader at all. A hand-written UI shader
   would have to track `UnityUIE.cginc`, which is internal.
2. Extra vertex channels are a per-panel opt-in (`CityPanel.asset:37` is 0).
3. Filters render the element into intermediate textures. `usageHints` (`DynamicPostProcessing`,
   `LargePixelCoverage`) exist for this but can only be set before the element joins a panel.
4. `backdropFilter` on overlay panels makes URP take a composite path that copies the scene
   (`URP/Runtime/Passes/DrawScreenSpaceUIPass.cs:49-55`). For scene-camera shaders the opaque texture is off by
   default (`PC_RPAsset.asset:23`) and available only where code requests it per camera, as the heat haze does (§1.7).
5. Shipping: the material must be referenced by the scene, a `Resources` asset or a referenced stylesheet (§5.2).
   URP variant stripping is on. Nothing verifies this short of a player build.

### 7.4 Constraints of OpenGL Core, Forward+ and the light cap

- **32 lights.** On OpenGL Core `UniversalRenderPipeline.maxVisibleAdditionalLights` returns the mobile constant
  (`URP/Runtime/UniversalRenderPipeline.cs:220-233`; `k_MaxVisibleLightCountMobile = 32`,
  `U/Library/PackageCache/com.unity.render-pipelines.universal-config@b1357eef5cd3/Runtime/ShaderConfig.cs:19`;
  desktop would be 256).
- **LightBudget owns the cap.** `A/Scripts/Lighting/LightBudget.cs:8-19, 48`: at most `hardCap = 28` local lights in
  view. Every enabled non-directional light it does not manage is found by a rescan every 2 s (:253-260), counted
  while inside the camera frustum (:291-293) and **subtracted from the lamp budget**. A real light on the wrist or
  on a hologram therefore demotes one city lamp to a pool whenever it is on. It ranks for `Camera.main`, or failing
  that the highest-depth camera without a target texture (:262-269).
- **Rendering layers are available** for restricting a light to chosen renderers (bits 1-6 are free, §4.2).
  A lamp not on bit 0 gets no pool (:204).
- **Preview interaction.** A light near the player that exists when the pack's preview is switched on is muted for
  the preview pass; one created afterwards is not, and would light the inventory figure (§3.2).
- **Depth texture always, opaque texture on request** (§1.2, §1.7). Depth-based effects in the style of
  `LampPool.shader` work everywhere. Scene colour behind a surface exists only while a camera's
  `requiresColorOption` is On, which costs a copy of the opaque frame; `BurnZone` currently owns that switch on the
  view camera and resets it to `UsePipelineSettings` when its haze ends (`A/Scripts/BurnZones/BurnZone.cs:330, 335`).
- **No alpha in the HDR colour buffer** (R11G11B10) and alpha output from post-processing is off.
- **Forward+**: the per-object light limit (8) does not apply; transparent surfaces are lit through the same
  clusters. SSAO and screen-space decals act on opaque depth only.
- **Shaders compile for OpenGL Core only.** The LampPool shader shows the depth convention branch this needs
  (`#if UNITY_REVERSED_Z ... #else lerp(UNITY_NEAR_CLIP_VALUE, 1, depth)`, `A/Shaders/LampPool.shader:66-70`).
- **Frame budget.** The project guide records the player as GPU-bound at 56-60 fps on the reference RTX 3060 at
  hill and avenue views. Each extra camera (overlay, preview, a panel camera) is a full URP camera pass;
  `FirstPersonViewModel` already disables the overlay camera whenever nothing needs it (:107-108) for that reason.

---

## 8. Hooks worth building on

| Hook | Where | What it gives |
| --- | --- | --- |
| World point to panel point | `A/Scripts/CityHud.cs:488-500`, `A/Scripts/Combat/CombatHud.cs:417-425` | the working pattern for world-anchored HUD elements, with sight test (`CityHud.cs:645-654`) |
| 3D subject into a panel texture | `A/Scripts/CharacterPreview.cs:147-169, 258-289` | isolated render of the player or a weapon with studio lights, alpha, no post-processing |
| Bone to picture coordinates | `A/Scripts/CharacterPreview.cs:172-208` (`TryPartPoint`) | annotation anchors on a rendered figure |
| Display-only weapon copy with mods | `A/Scripts/CharacterPreview.cs:83-122` (`SetWeapon`) | the "inspect a weapon in 3D" data path already exists |
| Overlay camera for first-person objects | `A/Scripts/Combat/FirstPersonViewModel.cs:61-66, 107-108`; SCENE:646975 | layer 9 objects drawn over the world; on-demand enabling via `OverlayWanted()`, already extended by `wristCheck` |
| Wrist device mount | `A/Scripts/Combat/LatticeWristVisuals.cs:142-189` | a physical object on the left forearm of the body and both first-person rigs |
| Vector painting | `A/Scripts/Map/WorldMapRenderer.cs:28-49, 136-352` | layered `generateVisualContent` canvases with selective `MarkDirtyRepaint` (:98-113) |
| Restore ledger | `A/Scripts/Camera/PhotoMode.cs:74, 146-218` | the project's pattern for taking over camera, stack, time scale, volumes and interface and undoing it in reverse |
| Transient volume | `A/Scripts/Camera/TransientVolume.cs:22-60, 75-97` | add depth of field / exposure without touching the saved grade; `SceneExposure` reads the current time-of-day exposure |
| Per-camera pass hooks | `A/Scripts/CharacterPreview.cs:142-143`, `A/Scripts/Combat/CameraImpulse.cs:71-79` | the project's substitute for renderer features |
| Layer creation | `A/Editor/CharacterPreviewInstaller.cs:81-94` (`EnsureLayer`), `A/Editor/WeaponFeelPass.cs:50-57` | Editor-side layer installers (see the hazard about layer 8) |
| Scene colour on demand | `A/Scripts/BurnZones/BurnZone.cs:323-337`, `A/Shaders/BurnZones/HeatHaze.shader:24-41, 128` | per-camera opaque texture switched on only while needed, with a fail-safe shader |
| Depth-reading additive shader | `A/Shaders/LampPool.shader` | a tested OpenGL Core pattern for light-like effects that cost no light slot |
| Camera culling-mask toggle | `A/Scripts/CityHud.cs:282-289` | how the start menu blanks the world (and why later mask edits can be overwritten) |
| Compile probe | `/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/probe/compile_probe.py` | `python3 compile_probe.py PDev File.cs` checks any API against the player assemblies in seconds |

---

## 9. What must not break

1. **The single UIDocument assumption** until its users are changed deliberately: `A/Scripts/NativeQa.cs:41`
   (every native QA script reads `ui-layout.json` and `pointer.json` through it), `A/Scripts/NativeVisualReview.cs:25-37`,
   `A/Editor/PortDiagnostics.cs:42`, `A/Scripts/Camera/PhotoMode.cs:334`. `FindAnyObjectByType` returns an arbitrary
   document once there are two.
2. **Element names and USS in `CityHUD.uxml`** as loaded without a panel by Edit Mode tests:
   `CharacterLoadoutPanelTests`, `GateNamesTests`, `HudPanelsTests`, `InterfacePresentationTests`,
   `GameplayV2FixesTests`, `GameplayV2Batch2Tests`, `HomeJournalHotbarTests`, `MerchantPanelTests`,
   `SalvageShopTests`, `TimedCraftingTests`, `PackPanelTests`, `WeaponConditionTests`, `LoadoutFixTests`,
   `SteadyHandsCraftTests` (all in `A/Tests/Editor/`).
3. **View-model camera contract**, asserted by `A/Tests/Editor/CharacterFeelTests.cs:94-100`: layer `ViewModel`
   exists and is > 0, MainCamera's mask excludes it, the overlay camera's mask is exactly `1 << layer`, the overlay
   is in MainCamera's `cameraStack`, and its render type is Overlay. Adding a second layer to the overlay camera's
   mask fails this test.
4. **Preview contract**, asserted by `A/Tests/Editor/PackPanelTests.cs:256-296`: preview camera mask is exactly
   `1 << previewLayer`; the layer swap, light muting and studio lights happen only inside that camera's pass and
   are fully undone; first-person arms (layer 9), shadow-only proxies and effects stay out.
5. **Layer 8 is the player's layer even though it has no name.** Do not name it for something else, do not put
   interface objects with colliders on it by accident, and do not create a layer with
   `CharacterPreviewInstaller.EnsureLayer(name, preferred)` when `preferred` is taken: its fallback loop starts at
   index 8 and treats the unnamed slot as free (`A/Editor/CharacterPreviewInstaller.cs:88-89`).
6. **Physics masks.** Any new collider that is not a trigger and not on layer 8 is "world" to shots, the camera
   boom, movement, footsteps, name tags and droids (§4.1).
7. **`GameSettings` owns the pipeline clone and the cameras' post/AA flags** (`A/Scripts/GameSettings.cs:118-139,
   211-236`). Edits to `PC_RPAsset.asset` for render scale, MSAA or shadows are overwritten at start; a camera that
   needs its own post/AA values must re-assert them the way `CharacterPreview.SetActive` does. The saved video
   settings key (`AthenHill.Settings.v1.Video`) and its anti-aliasing codes (1/2/4/8, 16 SMAA, 32 TAA, :54-57)
   are player data.
8. **`CityHud` restores MainCamera's culling mask and clear flags from its `Start` snapshot**
   (`A/Scripts/CityHud.cs:69, 282-289`). Change the mask in the saved scene, or after the menu has closed.
9. **The light budget.** At most 28 local lights in view; every additional enabled light costs a city lamp
   (§7.4). `A/Tests/Editor/LightBudgetTests.cs` covers the arithmetic.
10. **Photo mode's undo ledger** (`A/Scripts/Camera/PhotoMode.cs:146-218`): it saves and restores the camera
    stack, time scale, input mode, volumes, player renderers and interface. Anything new that is visible to the
    main camera also appears in the supersampled capture (§3.3).
11. **Shader inclusion.** New materials must be referenced from the scene, `Resources` or a referenced stylesheet;
    there is no always-included list and no `Shader.Find` fallback (§5.2). Only a player build shows a missing one.
12. **The build entry point** `AthenHill.Editor.LinuxBuild.Development` / `.Release` (`A/Editor/LinuxBuild.cs:12-29`):
    OpenGL Core only, the one scene, font licences copied from `A/UI/Art/`. Renaming or moving those two licence
    files breaks the build at the copy step.
13. **Scale behaviour**: 1920 x 1080 reference, match 0.5; the HUD's `compact` and `small-window` classes
    (`A/Scripts/CityHud.cs:320-325`) and the `lattice-large-text` class (:330) are how layout adapts today.
14. **`BurnZone` owns `requiresColorOption` on the view camera** (`A/Scripts/BurnZones/BurnZone.cs:323-337`). It
    sets it back to `UsePipelineSettings` when its haze ends, so a second user of scene colour on that camera would
    lose the texture at that moment unless the two are coordinated.
15. **The time-of-day runtime profile** (`A/Scripts/CityTimeOfDay.cs:80-89`): the scene volume's profile is replaced
    by a runtime copy; code that reads the grade must read `gradingVolume.profile`, not the asset.
