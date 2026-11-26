# Editing Athen Hill in Unity

Engine editability is a project requirement, added by the user on 7 September 2026.

The port must save an ordinary Unity scene, modular prefab instances, materials,
animation assets and editable UI assets. Gameplay scripts expose tuning in the
Inspector. Dialogue, prices, NPC placement and routes belong in serialized data.
The city must not be recreated by a runtime scene-generation script.

Import/assembly helpers are Editor-only conveniences. Once a scene exists,
assembly must refuse to overwrite it. Subsequent changes use normal scene/prefab
editing or narrowly scoped operations. Original imported GLBs remain intact;
make prefab/material variants for adaptations. Generated render batches, if
needed, retain their editable source objects and have an explicit rebuild action.
Do not silently overwrite user edits or replace the city with one mega-mesh.

The saved city, controls, dialogue, trading, travel and audio are verified.
Native keyboard checks exercise the same scene used in the Editor.

**Batched verification (since 1 October 2026, [AGENTS.md §7](../AGENTS.md)).** Each pass
installs into the saved scene, runs its own `-nographics` *verify* step (installed, prefab
links, no missing materials, chunk fingerprint, retired objects inactive), validates its
placements against colliders, routes, doors and NPC points, and adds `cam_<pass>_*` review
cameras at player height. It does not build the player or run native tests. One combined
native test per batch then makes a development build, captures every review camera at 13:00
and 20:30, alternates frame-time runs against the previous batch's build, and runs the city
loop and the range tutorial check. Results for 1 October:
[batch 1](evidence/combined/20261001/batch1/README.md) (perimeter walls, hydroponics,
training range, night life, basin mountains, city paving) and
[batch 2](evidence/combined/20261001/batch2/README.md) (West Gate arches, rooftops, Berms
road, first texture-memory changes). The per-pass build and capture commands in older
sections below predate this process. Pass run orders call the memory-capped programme
wrappers (`$O/unity.sh`, `blender.sh`, `heavy.sh`, with `$O` =
`~/.local/state/ward-programme`) that the AGENTS.md §8 machine limits require.

## Assets available now

Open `unity/AthenHill` in Unity 6000.6.0f1, then open
`Assets/AthenHill/Scenes/AthenHill.unity`.

- Expand **AuthoredWorld** to select individual meshes and collision proxies.
  Imported prefabs support scene overrides; use prefab variants for reusable changes.
- **Paving** is editable scene geometry and a render-chunk source; since 1 October 2026 it
  uses the flag material described in "City paving" below. **Paving Joints** is inactive.
- **PlayerCandidate** and **NpcImportAudition** prefab variants live in
  `Assets/AthenHill/Prefabs`. ActorAnimation exposes all four clip references,
  walk/run stride speeds and crossfade duration.
- **Player** has a CharacterController and PlayerMotor. Change capsule dimensions,
  walking/running speed, jump height, gravity, step height, ground snap and turning in the Inspector.
- **MainCamera / FollowCamera** exposes boom distance, target height, sweep radius,
  mouse sensitivity, pitch and yaw, wheel zoom step, maximum distance and first-person
  eye height. A boom of zero enters first person. Fixed camera objects are normal Unity Cameras.
- **Controls.inputactions** opens in Unity's Input Actions editor. Gameplay and UI
  are separate maps, ready for modal UI behavior.
- **Landmarks** holds editable world-space marker objects. Moving a marker changes
  the debug destination; it does not move the city geometry automatically.

Save scene and prefab edits outside Play mode. Imported GLBs are preserved source
assets; changing a material on a variant is safer than editing importer sub-assets.

## Dialogue, trading and HUD

- Select **CitySession** for interaction range, player/input/camera references,
  reduced motion and mute defaults. **CityCatalog.asset** holds starting credits,
  starting inventory, item descriptions/prices, destination names and transition time.
- Each **Data/npc_*.asset** holds that colonist's name, role, dialogue nodes and
  choices. Preserve IDs when changing wording so existing branches remain connected.
- Move NPC prefab instances under **Colonists** in Scene View. Their interaction
  position follows the object. Select a walker to adjust speed and its waypoint list;
  move the numbered objects in its route group to reshape the path.
- Open **UI/CityHUD.uxml** in UI Builder. Base layout and Outer Berms combat HUD rules live in **UI/CombatAndBase.uss**; item artwork classes live in **UI/ItemIcons.uss** and **UI/EquipmentIcons.uss**. The Ashfall interface stylesheets live under **Resources/Interface/**: `Tokens.uss` (generated from `art/ashfall_interface_20261124/design/tokens.json` via `design/tools/gen_tokens.py`), `Kit.uss`, `Ocular.uss` (Lattice HUD), `Anchor.uss` / `AnchorHost.uss` (wrist workspace), `Station.uss` (dialogue, counters, loot, locker, rest, benches, Lattice Jack), and `System.uss` (pause, settings, credits, photo mode, knock-down). `UI/StartupMenu.uxml` + `UI/StartupMenu.uss` style the start menu; `Data/Assembly/AssemblyHud.uss` styles the hand-assembly bench HUD. Keep element names used by `CityHud` and QA bindings when rearranging controls. **CityPanel.asset** controls reference resolution and scaling; **Resources/Interface/AnchorTuning.asset** (or `AnchorTuning.cs` defaults) tunes wrist arm scale, strap fit, beam and projection backing.
- Interface audio clips live in **Resources/Audio/Interface/** (49 mastered WAVs wired via `CityAudio.cs`). Keep `Resources/Interface/icons.json` byte-identical to `art/ashfall_interface_20261124/design/vector/icons.json` (`DesignKitTests` verifies sync).
- Import/assembly commands create initial assets only; they refuse to recreate an
  existing city loop. Editing the scene does not require rerunning the scripts or
  changing the original TypeScript files.

**Hill visit area**, **Lattice interaction** and **Ring interaction** are editable
scene markers referenced by CitySession. Move the associated marker when relocating
its landmark; interaction ranges are also Inspector properties.

## Sound and render optimization

- **Audio/City.mixer** opens Unity's Audio Mixer with Music, Ambience, SFX and UI groups.
  **City Audio** references ordinary AudioSources. Volumes, clips, looping and
  spatial falloff are editable on those sources. Footstep cadence is on CityAudio.
  Lattice/Ring hum sources are children of their interaction markers.
- **Audio/ElevenLabs** contains the current generated WAV assets. **City Audio**
  exposes three footstep variations, trade/offline/travel cues, music fade time and
  dialogue/travel music levels. The music source's Volume is its full gameplay
  level. **Market murmur** is a positional source near Mira. Long music streams
  from the build; short effects are decompressed for immediate playback.
- Select **City Render Chunks**, then **Show Sources for Editing** before changing
  city meshes. Select individual objects under AuthoredWorld as usual. Click
  **Rebuild Render Chunks** when finished. This saves grouped render meshes and
  disables only the source renderers, preserving their transforms and colliders.
  Do not edit meshes under **Generated material chunks**; they are disposable.
  The build check refuses stale chunks instead of silently baking over edits.
  Since 1 October 2026 the rebuild also records each chunk mesh's UV distribution metric,
  which mipmap streaming uses to choose mips (see "Texture compression and streaming").

- **Materials/World** and **Materials/Actors** contain native editable material
  variants. Adjust their textures, colours and shader properties directly. The
  original GLB sub-assets are retained. Changes to material properties propagate
  to render chunks; assigning a different material requires rebuilding chunks.
- **Sun**, **Skylight Fill**, **City sky reflection** and **DesertSky.mat** expose
  lighting and sky controls. The reflection probe captures the sky; rebake it after
  changing the sky. PC_RPAsset controls shadows, MSAA and render scale.
- Character/portrait review cameras retain editable offsets and follow the actor
  when selected through the development bridge.

The source-edit round-trip check moved a crate, rebuilt, hid it, rebuilt, and
restored it. It preserved the imported mesh, prefab connection and 264 colliders.
This verifies the optimization workflow without requiring manual code changes.

## Texture compression and streaming (1 October 2026)

The texture-memory pass (`Editor/TextureMemoryPass.cs`, sources `art/texture_memory_20261001`) compressed 434 scene
textures without downsampling any source or changing a material, prefab, scene reference or GUID. The city paving pass
set the streaming budget and the render-chunk UV metrics. Numbers: `evidence/texture-memory/20261001/README.md`.

- **Embedded glTF/glb images are compressed at import.** `Editor/GltfTextureCompression.cs` is a glTFast import add-on
  that compresses power-of-two embedded PNG/JPEG images to BC7. It keeps the channels, sRGB/linear flag, mips and
  sub-asset IDs, so references don't change. It acts whenever a .glb is (re)imported and is on by default
  (`GltfTextureCompression.DefaultOn`); `ATHEN_GLTF_COMPRESS=0` turns it off for one Unity run. Don't switch it off
  permanently: a reimport would bring back about 2.6 GB of uncompressed textures. Embedded textures are **not**
  mipmap-streamed (flagging them for streaming during import crashed Unity's streaming manager), and NPOT embedded
  images stay uncompressed, so export power-of-two maps from Blender.
- **TextureImporter textures must be power-of-two to compress.** Unity 6000.6 leaves a non-power-of-two texture with
  mipmaps uncompressed (RGBA32) even with CompressedHQ or an explicit BC7 override. Either author power-of-two maps, or
  set `npotScale = ToLarger` together with a Standalone BC7 (colour and masks) or BC5 (normals) override, as
  `TextureMemoryPass.ApplyImporters` does for the 20 maps it changed (also streamed). Don't use ToLarger on normals
  created from a height map ("Create from Grayscale"): it weakens the bumps.
- **UV distribution metrics.** `StaticRenderChunksEditor.Rebuild` calls `Mesh.RecalculateUVDistributionMetrics()` on
  every chunk mesh. Before 1 October every chunk kept the default metric 1, so streaming chose far too coarse mips for
  chunked materials (the old paving was held at mip 2). glTFast never computes the metric, so .glb meshes (masonry kit,
  shops, hall) still report 1; a fix in the add-on was tested but is not enabled, because it changes every pass's
  streaming and needs its own A/B.
- **Streaming budget.** PC quality `streamingMipmapsMemoryBudget` is **5,632 MB** (max level reduction 2), raised from
  4,096 by the paving pass when about 4.4 GB of non-streamed textures left every streamed texture pinned at its initial
  two-mip reduction. After compression, non-streamed textures are about 1.6 GB and resident textures about 2.2 GB at the
  three measured views; the texture-memory evidence recommends 3,584 MB. Carl decides; the setting is unchanged.
- **Check memory:** `TextureMemoryPass.RunBatch --steps inventory:<tag> -nographics` writes every texture the scene
  loads (inactive objects included), with format, mips, streaming flag and MB, to
  `evidence/texture-memory/20261001/inventory-<tag>.{json,md}`. It is heavy (about 12 GB plus 3 GB swap). In a
  development player started with `--athen-qa`, `ATHEN_TEXSTREAM_PROBE=1` logs the streaming counters
  (`texture-streaming.jsonl` and `-full.json` in the QA folder; `art/texture_memory_20261001/native_probe.sh`), and
  `ATHEN_TEXSTREAM_BUDGET=<MB>` or `ATHEN_TEXSTREAM_OFF=1` override the budget for an A/B in one build
  (`Scripts/TextureStreamingProbe.cs`). The probe hitches every 8 s, so never profile frame times with it.
- **Rollback:** `--steps revert -nographics` restores the original importer `.meta` files (copies in
  `evidence/texture-memory/20261001/rollback/meta`). For glTF, set `DefaultOn = false` (or run with
  `ATHEN_GLTF_COMPRESS=0`) and `--steps gltfplain:all:restore`. Review cameras `cam_tm_*` (**Texture memory review
  cameras**) show close-ups of compressed assets.

## Sky, grass and drifting dust

The atmosphere pass is saved in the normal scene. **DesertSky.mat** now uses
**Athen Hill/Desert Atmosphere**: high/low sky colours, dust horizon, cloud coverage,
opacity, drift, sun size and distant ridge strength are editable material controls.
It reads the existing Sun direction. After a sky edit, use **Athen Hill → Atmosphere
→ Bake sky reflection**, then save the scene. The 128px reflection is baked once;
clouds do not trigger runtime probe updates.

- **Materials/World/MAT_grass** controls the olive, dry grass and exposed soil
  colours and world-space surface detail. Existing ground meshes stay intact.
- **City Atmosphere → Hill grass 1–4** are ordinary MeshRenderer objects with
  saved mesh assets. Each **GrassPatch** exposes its seed, tuft count, placement
  bounds, width/height and path/terminal exclusions. Click **Rebuild this grass
  patch** after tuning these inputs. Each patch is limited to 85 tufts; the four
  patches total 1,360 triangles and never cast another shadow pass. These objects
  are separate from the city's static render batches.
- **Materials/Atmosphere/HillGrass** controls blade colours and wind bend.
  **City Atmosphere** controls overall wind speed. Reduced Motion freezes cloud
  and grass movement and clears dust; toggling it off resumes them.
- **Drifting plaza dust** is a normal ParticleSystem with editable shape, emission,
  lifetime and velocity. It is capped at 64 particles and uses the **PlazaDust**
  material. The effect is deliberately subtle and fades near the camera.

The shared periodic noise is original numerical data in
**Art/Atmosphere/AtmosphereNoise.asset**. Sky, ground and blade detail use original
project shaders. No generated character or third-party environment asset is needed.
The add-atmosphere command refuses to overwrite an existing setup; subsequent
edits use the controls above.

## Mountains and terrain

*1 Oct 2026: the eight `Desert Landscape` sectors described here are inactive (kept for rollback) and replaced by
**Basin mountains**; see "Basin mountains" at the end of this section.*

**Desert Landscape** contains eight original Blender terrain sectors. They form a
continuous desert basin outside the city walls, with foothills, eroded escarpments,
low passes and rear ridgelines. The scene keeps their prefab link to
**Art/Terrain/DesertBasin.glb**. They are render-only and do not enter the playable
rectangle. Their shared edge normals match; each sector can be culled separately.
The full basin is 5,120 triangles. **Hill weathered stones** adds 26 small original
stones (520 triangles) in the planted quadrants, clear of the paths and terminals.

**Materials/Terrain/SandstoneBasin** exposes the sandstone texture, rock tint,
detail size, surface relief and haze density/colour. The shader blends projections
on all three axes and two texture scales to suppress stretching and repetition.
Baked vertex lighting adds valley occlusion and sky access for the fixed sun.
Re-export the Blender terrain after changing the sun direction.
The distant terrain supplies its own cavity shading and writes depth in the
forward pass; it does not repeat its geometry in the city's SSAO depth prepass.
The normal city fog and lighting remain unchanged. Camera far planes are 650 m.
The sky's old flat ridge layer is disabled because the backdrop is now geometry.

**Materials/World/MAT_grass** now blends the original **HillSoilAlbedo** and
**SandstoneAlbedo** images with slope and broad ground variation. Fine gravel,
soil, olive ground cover and exposed stone share world coordinates. The existing
ground geometry, grass, stairs and collision remain in place.

The original generation scripts are **blender/scripts/18_desert_terrain.py** and
**19_hill_stone_details.py**; execute them through the live Blender MCP connection.
The saved Blender sources are **18_desert_terrain.blend**, **19_hill_stones.blend**
and **20_terrain_city_review.blend**. The last contains the six named city cameras
for source mesh inspection; use the Unity screenshots for final materials.
**Athen Hill → Terrain → Apply desert landscape** reinstalls these generated
terrain objects and rebuilds render chunks. It preserves gameplay roots/colliders
and retains the old mesa sources with their renderers disabled. Use material and
prefab Inspector edits for normal tuning; reapplying resets the generated terrain.

Texture prompts and built-in ImageGen provenance are recorded in
**evidence/terrain/20260908/image-generation.json**. Scalar geology data can be
rebaked with **unity/tools/make_terrain_surface.py** (NumPy, SciPy, Pillow).

Do not run **Apply desert landscape** on the current scene: it deletes and re-creates the `Desert Landscape` root as
active objects with the 8 Sep material, and adds a second, active copy of **Hill weathered stones** (retired by the
hill pass).

### Basin mountains (1 October 2026)

The backdrop ring outside the walls is now the scene root **Basin mountains**: a prefab instance of
`Art/Terrain/BasinMountains/BasinMountains.glb` with eight chunks `BasinMountains_00…07` (the old sector split, 185,257
triangles in all) on `Materials/Terrain/SandstoneBasinV3.mat` (shader *Ward Desert Terrain V2*). The old
`Desert Landscape/DesertBasin_00…07` chunks stay in the scene inactive with `SandstoneBasinV2.mat`. The basin is
render-only (no colliders) and is not a render-chunk source.

- **Sources** in `art/basin_mountains_20261001` (`run_all.sh`: numpy heightfield with stream-power erosion, strata
  benches and talus → adaptive RTIN mesh → Blender glb, about 2 min through the capped wrappers). The layout is the
  8 Sep generator's (front escarpment, crest ring, distant ring). Re-export rather than editing the glb; chunk borders
  are shared vertices, so never edit one chunk alone.
- **Outer Berms edge**: inside the Berms ground footprint (X −104…−60, Z −54…48) and 0.75 m round it the new surface
  equals the old basin exactly (the Berms ground mesh was built as that surface + 4 cm), so the toe is untouched; the new
  terrain blends in by 7 m. The Berms ground mesh itself still carries the old basin's facets on its west and south
  slopes (up to about 11 m); rebuilding it from the new basin is a separate Berms ground task.
- **Haze** (V3 material Inspector; values in `art/basin_mountains_20261001/material.json`): the V2 shader has five new
  haze-shape properties whose defaults reproduce the old haze, so SandstoneBasinV2 and the Berms ground are unchanged:
  *Far haze starts* / *Density beyond the far start* (V3: 100 m / 0.28, so the haze matches the Berms ground out to
  138 m and thins beyond), *Haze height falloff* / *Height falloff base* (32 m above 6 m, so ridge tops keep their form
  at noon) and *High-sun haze tint* (a linear multiplier used only under a high, strong sun). `_RockSlope` 0.06 (V2:
  0.075) exposes more rock on the new slopes.
- **Rebuild / reinstall**: `BasinMountainsPass.RunBatch --steps material` (menu **Athen Hill → Basin mountains**)
  re-applies `material.json` and overwrites Inspector edits on V3; `--steps verify` checks the saved scene; `install`
  refuses to run twice. Rollback: deactivate **Basin mountains** and reactivate the eight `Desert Landscape` children,
  or restore `evidence/basin-mountains/20261001/rollback/`.
- **Review cameras** `cam_bm_*` (**Basin mountains review cameras**, player height on the Berms ground, rebuilt by
  `--steps addcams` from `art/basin_mountains_20261001/review_cameras.json`); skyline views use `cam_hill`,
  `cam_avenue`, `cam_courtyard`, `cam_westgate_mouth`, `cam_berms_road` and `cam_berms_overview`. Evidence and
  remaining defects (pale far massifs at noon, some serrated crests): `evidence/basin-mountains/20261001/README.md`.

## Meshy ring gate

**Meshy Ring Gate** in the south court is a saved instance of
**Prefabs/RingGate.prefab**, generated from the user's front/back/right reference
through Meshy MCP. Its model and editable URP material are under
**Art/Imported/Meshy/RingGate**. The ring, sandstone clamps, platform, four lights
and control console share one atlas. The runtime model has 12,009 triangles; the
original generation, FBX/GLB downloads and task records are retained in
**meshy/ring-gate-v1** at the repository root.

The prefab uses a static concave MeshCollider so the aperture remains open.
**Approach step** reuses the city's authored stone step with a box collider,
giving the player capsule a tread before the generated platform's narrow riser.
The **Ring interaction** marker and its hum retain their original positions and
offline behavior. Only the **Landmarks/ring_gate** debug arrival moved to the
platform in front of the console. NPC roots and waypoint routes are unchanged.

Tune the material's base color, metallic/smoothness, normal strength and emission
in the Inspector. The original arches and their collision proxies remain
inactive under **AuthoredWorld** and are excluded from the rebuilt render chunks.
Use **cam_whompah** for the unchanged comparison angle and **cam_ring_front** for
the frontal inspection. Do not rerun the installer to edit an existing gate;
it refuses to overwrite the installed prefab instance.

## Meshy source fidelity recovery

The 8 September recovery preserves the full 38,071-triangle guard and
25,656-triangle terminal. The terminal uses a derived tangent mesh and Lit PBR
material. Active salvage families and west arches use original mesh UVs and
full source maps through **Art/Imported/Meshy/Fidelity**. Original exports,
previous runtime assets, native before/after views and RTX 3060 measurements are
recorded in [the recovery report](evidence/fidelity/20260908/README.md).

**Athen Hill/Fidelity** contains the scoped migration and review commands. The
migration is already applied; use saved prefabs/materials and render-chunk controls
for normal edits. Do not repeatedly run the migration to overwrite later tuning.
Retain detailed near meshes and source maps when authoring reviewed LODs. The
old 6k guard cap and district-wide texture atlas are not current quality rules.

## Post-war salvage

*30 Sep 2026: the trash, crate, scrap and generator instances here are retired (inactive, kept for rollback) and replaced by
the kit under **Ward street dressing** — see "Street dressing" below.*

**Post-war salvage** contains 98 editable prefab instances: repaired shop fronts,
Basic General, Vanguard Hall, the community board, crates, generators, litter and
industrial scrap. **Prefabs/Salvage** has the eight reusable assets. Their imported
FBX models and original PBR maps live in **Art/Imported/Meshy/Salvage**; the older
packed textures and UV-remapped mesh copies remain in its **Atlas** subfolder
as recovery sources. Active restored visuals use **Meshy/Fidelity** materials.
The original Blender objects remain in **AuthoredWorld** with the replaced parts
inactive. Original shop lettering is reused on seven shop variants.

Select **City Render Chunks → Show Sources for Editing** before moving props or
editing materials; click **Rebuild Render Chunks** afterwards. Source prefabs and
colliders stay editable. Small material families of at most 5,000 triangles are
combined across cells, while large buildings retain spatial batches. Set **Small
Material Triangle Limit** to zero to disable that optimization.

Trash has no collision. Crates and industrial props use simple boxes; the shop
and hall shells use static mesh colliders. Basic General deliberately reuses its
original box collision and walkable porch so the counter can be approached.
Keep the clear avenue, stair approaches, doors, NPC routes and Lattice exclusion
area when editing the scatter.

The saved **cam_salvage_shop**, **cam_salvage_general**, **cam_salvage_hall**,
**cam_salvage_board**, **cam_salvage_yard** and **cam_salvage_wreck** cameras support
repeatable inspection. **SalvageCityPass.Capture** refreshes editor screenshots;
**SalvageCityPass.Build** builds both Linux players from the saved scene.

**ImportSalvageAssets.Prepare** is a source import operation: it recreates the
individual-material prefabs and now fits new imports uniformly. The fidelity
recovery uses original mesh UVs and full source materials in **Meshy/Fidelity**.
Do not follow a reimport with **SalvageAtlas.Build**: the legacy packing reduced
source detail, and the command refuses to overwrite restored fidelity materials.
Review each updated prefab in place and rebuild render chunks. Do not rerun
**SalvageCityPass.Install** on the installed scene; it refuses to overwrite it.
Normal edits use the Inspector and render-chunk rebuild controls above.

Source views, Meshy task records, and native verification are linked from
[meshy/salvage-20260908/README.md](../meshy/salvage-20260908/README.md).

## Reference-style field interface

The September 8 UI pass remains editable in **UI/CityHUD.uxml** and **CityHUD.uss**.
Identity, vitals, compass, field notes, utility strip, local log and ten square
hotbar slots (six illustrated actions and four reserves) share original bevelled frame artwork. Dialogue, shop, field pack,
notes, sector lattice, pause and credits inherit the same skin. Element names
remain the binding contract for **CityHud**.

The field pack (30 Sep 2026, after the user's Ark reference) is built by **PackPanel** from the `inventory-panel`
elements; its filters are **InventoryView.Categories** (catalog tags). The colonist view is the scene object
**Character preview** (**CharacterPreview**: framing, drag speed, resolution; child camera and Key/Fill/Rim studio
lights). During its own camera pass the player's renderers move to the **CharacterPreview** layer, the Sun and Sky fill
and any lamp reaching the colonist switch off, and the studio lights switch on; everything is restored after the pass,
and the camera only runs while the pack shows it. **Athen Hill → UI → Install field-pack colonist view** re-creates a
missing rig (it only re-wires an existing one).

**UI/Art** contains the item PNGs, original interface symbols, three nine-slice
frames and the bundled font/licence. **HudArtImporter** keeps UI textures sharp,
without mipmaps or compression; the UI panel allows them in its dynamic atlas.
The frame SVG sources are retained in **refs/ui_20260908/chrome**. Regenerate them
with `uv run --with cairosvg python unity/tools/create_ui_chrome.py` from the repo
root. Item generation sources and prompts are under **refs/ui_20260908/items**.

The compass follows the rendered camera (north is world +Z). Conversation diamonds,
credits, item counts and notes use live session data. The log scrolls through local
events; it is not a multiplayer message box. Scrollable modal content preserves
its header/footer, and inactive HUD controls cannot take focus behind a modal.
Small windows increase HUD type size and narrow the peripheral panels.

**HudWindowLayout** registers each movable HUD group and the shared modal frame.
Drag exposed frames/headers or the small bronze grips; Ctrl-drag works from a button
without activating it. Placement uses translations over the authored USS anchors,
persists through PlayerPrefs, and adapts to window size. Nameplates retain an offset
from their NPC. **Pause → Reset UI positions** restores defaults. The hotbar is
688 × 90 reference pixels with ten approximately 64-pixel square cells.
Native pointer, persistence and resize checks run with
`uv run --with python-xlib python unity/tools/check_draggable_ui.py` and save evidence
under **unity/evidence/ui/20260908/draggable**. Their QA preference namespace keeps
the player's saved layout intact.

Build via **HudArtImporter.BuildDevelopment** or **BuildRelease** in batch mode,
or the ordinary Linux build menu. Native UI verification is
`uv run --with python-xlib python unity/tools/check_ui_reference.py`; evidence is
saved under **unity/evidence/ui/20260908**. The test restores the previous display
resolution when finished. PRODUCT.md and DESIGN.md describe the current UI rules.


## District shops, gates and yard mechanic · 8 September 2026

**District rebuild** contains seven **inactive, rejected shop candidates** and two
active copies of the new west gate arch. Their editable prefabs are in **Prefabs/District**;
raw FBX sources and materials are in **Art/Imported/Meshy/District**. Replaced
shop instances have been restored under **Post-war salvage**. Relay Works and the
previous clutter pass remain active. The original walkable porch/step colliders
remain, supplemented by the restored shop meshes and open gate collision meshes.

The **District/Atlas** material packs eight new buildings beside the complete
previous salvage atlas, preserving its texels. The eight new types each have a
padded 1k tile. Shared UV meshes and static render chunks keep draw costs small.
After editing source transforms, rebuild the render chunks. **Field Supply
nameplate** reuses the original authored lettering over Meshy's distorted text.

**npc_yard_mechanic** uses **Prefabs/YardMechanic.prefab**, a validated Humanoid
Avatar, one skinned mesh, and the **YardMechanic** Animator controller. Its
**Yard mechanic route** is a separate four-point loop at the west service yard.
Edit that route and its AmbientWalker speed in the Inspector. The original
four talking NPCs and three roaming travelers retain their models and routes.
**ActorAnimation** supports this Animator as well as existing legacy Animation
actors. ImportTraveler excludes the mechanic when refreshing the three travelers.
Since 3 Oct 2026 the three walkers use **Prefabs/WardWalkers/WardWalker_Daro/Sel/Anso**
(`WardWalkerInstall`, records in `meshy/ward-walkers-20261003`); each old **Traveler** child stays
inactive under its walker. Change a walker's speed freely: its ActorAnimation plays the walk at
speed / **walkStrideSpeed** (the clip's measured ground speed). Run `WardWalkerInstall --steps rollback`
before the old ImportTraveler menu, which destroys whatever the walker's actor points at.

For deliberate source reimport, **ImportDistrictAssets.Prepare** recreates
individual materials and prefabs. Preserve full source maps and review each
candidate in place. The legacy **DistrictAtlas.Apply** refuses to overwrite
restored fidelity materials; its 1k tiles are no longer the default. Field Supply's
source geometry faces +X, corrected to +Z by the importer before fitting it.
The importer now fits uniformly inside the maximum parcel envelope. Do not
re-enable the rejected 3.5k shop candidates based on that scale correction alone:
roof geometry, door scale and the 1k atlas allocation failed close-up review.
Use full source texture resolution and inspect at pedestrian height before
promoting a revised candidate. **DistrictShopRecovery.RestoreAndBuild** selectively
restores the previous shops and builds both Linux players, preserving other edits.
**DistrictCityPass.Install** and **ImportYardMechanic.Install** are one-time
installers and reject duplicate installation. Normal editing uses the saved
instances and prefabs. **DistrictCityPass.Build** captures all district cameras
and builds both Linux players from the current saved scene.

References and input crops: **refs/district_20260908**. Source models, task IDs
and credit ledger: **meshy/district-20260908**. Dated captures, collision traversal,
rig validation and runtime reports: **unity/evidence/district/20260908**.

## West Gate arches: sealed gates at the spawn (1 October 2026)

The two `District gate` arches at the +X spawn (the Meshy instances under **District rebuild**, still drawn by their
render chunks and untouched) now carry sealed working gates set 1.6 m back in each arch passage. Scene root **Ward west
gate arches** holds one prefab instance per arch, both at x 48 with identity rotation and scale:
`Prefabs/WestGateArches/WGA_GateA.prefab` (spawn arch, centred on z 0, wicket door in the south leaf) and `WGA_GateB`
(z 12, repair plate on the north leaf). These are not the −X **West Gate outpost** in the Outer Berms.

- Each prefab is a LODGroup (LOD0 bevelled and bolted within about 15 m, LOD1 to about 45 m, plain LOD2 beyond) over the
  groups *Leaves* (timber leaves, steel skin, transom, head grille; cast shadows), *Iron* (hardware; no shadows),
  *Stone* (guard stones on Athen Hill/Masonry Lit; cast), *StoneBand* and *Lamp* (no shadows), plus `Colliders` (one box
  sealing the opening at the leaves, one per guard stone), `Bulkhead light` (warm unshadowed spot on the **Ward lighting
  clock**, practical + night-only) and `Decals` (URP projectors: cart ruts, scuffs, sand, grime skirt, jamb scrapes, a
  painted KEEP CLEAR stencil and the gate number on the transom).
- Move a gate only together with its arch: the leaves are fitted to the Meshy opening (jambs ±2.465 m about the arch
  centre), measured from the saved chunk meshes. Decals are children of each prefab.
- Collision: the leaves' box seals each arch, so the strip behind the rampart is no longer reachable and the city stays
  enclosed. No saved collider changed and nothing was retired.
- Sources: `art/west_gate_arches_20261001` (`author_gate_arches.py` → `Art/WestGateArches/Models/WGA_Gate{A,B}.glb`;
  `layout.py` → `layout.json` with placements, decals, light and cameras, validated against a scene audit;
  `make_decals.py` → rut and jamb-scrape textures; `extract_gate_mesh.py` and `measure_opening.py` measure the arch).
  Rebuild: **Athen Hill → West Gate arches → Build assets** (batch `WestGateArchesPass.RunBatch --steps build,verify`).
  **Install (one time)** refuses to run twice; `reinstall` (authoring) unhooks the lights from the clock and re-adds them.
- Materials are shared, not copied: `TR_Timber*` (training range), `WG_*` steel, rubber and decals (West Gate kit) and
  `VH_*` (Vanguard Hall). Only the decal materials `WGA_DecalCartRuts`, `WGA_DecalJambScrape` and `WGA_DecalStencil` are
  new (copies of the weathering decal template).
- The night facade tune (below) re-set the bulkhead lens to `NF_BulkheadLens` and moved and widened the bulkhead spot.
  A prefab rebuild puts `VH_LampLens` and the original 125° spot back, so re-run `NightFacadePass` `apply` afterwards.
- Review cameras `cam_wga_*` (6, **West gate arch review cameras**). The scene before the install is in
  `evidence/west-gate-arches/20261001/rollback/`; evidence: `evidence/west-gate-arches/20261001/README.md`.
- Naming: these +X arches still carry the Meshy "WEST GATE" sign, which duplicates the −X Berms gantry's sign and
  contradicts the compass. Renaming is Carl's decision.

## Prop grounding and complete foundations · 8 September 2026

The six **Hill root stone** objects now contact their local soil, coping or stair
surface. Both **Plaza bench** assemblies sit with both feet on their local surface.
The eight shop porches, Basic General porch and Vanguard Hall plinth extend under
the full building footprint and slightly below the paving. Their matching box
colliders follow the extended slabs; entrance step edges and heights are retained.
Covered interior-floor renderers are disabled to avoid overlapping top faces.

**CityGroundingPass.Apply** performs this focused repair on existing source objects
and rebuilds the editable render chunks. It checks that actor roots, routes and
interaction markers are unchanged. Normal tuning still uses source transforms and
the chunk rebuild control. **cam_grounding_*** cameras provide pedestrian-height
inspection of the stairs, benches and building sides/backs.

The accepted **RingGate.prefab** is installed at the **south Ring Gate**. The
**north Lattice Jack** is a separate travel landmark with its own original model.
Grounding evidence and native checks are in **evidence/grounding/20260908**.

## Localized Ward surface wear · 8 September 2026

**Ward surface wear** contains editable URP Decal Projectors for terminal-base
grime, standing scuffs, stair-edge sand, wall runoff and layered notices. Twelve
small clumps reuse the existing hill-grass geometry; green clumps are confined
to the aquifer service fitting. These objects add no gameplay collision.
Keep the stair centers, terminal standing spaces and service lane accessible.

**Art/Weathering** retains the original atlas, notice textures, three material
variants and editable shaders. The material variants preserve source albedo and
normals, adding a world-space scalar mask for broad variation. `CopyGltfSurface`
translates glTFast material properties before using URP Lit. Adjust **Broad dust
variation**, **Variation per metre** and **Sheltered wall base dirt** in the
Inspector; originals remain in their previous material folders.

**PC_Renderer → Ward weathering decals** uses Screen Space with Medium normal
reconstruction. Keep **Intermediate Texture = Always**: the installed URP 17.6
decal pass otherwise receives a missing color target in fixed-camera captures.
The existing OpenGL graphics API and URP pipeline remain in use.

Edit projector position, Size, Fade Factor and UV Scale/Bias directly. The
atlas's four quadrants are sand, foundation grime, scuffs and runoff. Notices
have separate exact-text SVG sources in `refs/weathering_20260908`; the source
atlas and generation prompt are there too. `prepare_weathering_assets.py`
recreates the original vector notices and pins its Lit derivative to URP 17.6.
It does not change the supplied atlas. Flat paper uses decals; curled paper
geometry is not included in this pass.

The one-time install command refuses duplicate installation. **Weathering →
Refresh and capture installed wear** captures the saved scene; **Build current
Linux players** builds both outputs. Rebuild render chunks after changing source
material assignments, as with other city edits. Projector-only placement edits
do not alter those source meshes. Evidence and remaining visual limitations are
recorded in [the weathering report](evidence/weathering/20260908/README.md).

## City paving (1 October 2026)

The city floor **Paving** (a 120 × 90 m render-chunk source; its collider `COL_Ground` is separate) and the three
visible `AuthoredWorld/AAA Environment Dressing/Plaza inset *` bands use the shader **Athen Hill/Ward Paving Lit**
(`Art/CityPaving/Shaders/`) with `Art/CityPaving/Materials/PV_CityFlags.mat` (courses east–west) and
`PV_CityFlags_Band.mat` (courses north–south, slightly cooler and darker). The flags are mapped in **world XZ** (4 m
tile, eight 0.5 m courses); every world course gets a random shift and source course, and every flag instance its own
tone. Mesh UVs are used only by the depth and meta passes. The textures (`Art/CityPaving/Textures/PV_Flags_{BaseMap,
Normal,Mask}.png` at 2k, `PV_Grain_Normal.png` at 1k) are **not streamed**, because the floor is always under the
camera (17 MB resident).

- **Edit the look:** change `art/city_paving_20261001/tuning.json` or `tuning-band.json` and run
  `CityPavingPass.RunBatch --steps assets,bandmat` (no chunk rebuild: the chunks reference the material assets). In a
  development player, `ATHEN_MATERIAL_TUNE=<file from tune_runtime.py>` applies the values at start-up without a rebuild
  (`MaterialTuneProbe` in `Scripts/TextureStreamingProbe.cs`).
- **Edit the texture:** `author_paving.py` (through `$O/heavy.sh`; about 3.6 GB peak), then `--steps assets`.
- **Retired:** `Paving Joints` (already not drawn) and the four gunmetal `Avenue service band` strips are inactive.
- **Rollback:** point **Paving** back to `Art/Weathering/Paving Local wear.mat` and the insets to `PlazaPaving Local
  wear.mat`, reactivate `Paving Joints` and the service bands if wanted, then **Show Sources for Editing** → **Rebuild
  Render Chunks**. A pre-install scene copy is in `evidence/city-paving/20261001/rollback/`.
- The pass also raised the texture streaming budget and made render chunks record UV distribution metrics; see "Texture
  compression and streaming".
- Review cameras `cam_pv_*` (**City paving review cameras**); evidence and remaining defects:
  `evidence/city-paving/20261001/README.md`.

## Phase 1 frontage, hall, Vex and roots · 8 September 2026

**Phase 1 Finery frontage** is a saved prefab with separate construction, windows,
door, roof, services and entrance-light groups. Mesh assets are in
**Art/Phase1/Finery**. The original Finery Meshy renderer/collider remain disabled
under **Post-war salvage/BLD_shop_w_01 repaired**. Its existing three sign objects
remain there; they have offset mesh pivots, so fit their renderer bounds rather
than assuming Transform.position is their visible centre. Porch, steps, canopy,
notices and prior courtyard props are preserved. The closed shop has one fitted
box proxy; opening an enterable interior is a separate gameplay/layout task.

The hall visual uses uniform scale 756.518. Its front edge stays at z−26.55 and
base y0.5; its source plinth and matching collider fit the reduced depth. The
previous transform and scene are preserved in the dated evidence.

Vex alone overrides the guard's mesh with **VexSurface/WardGuardTangents.asset**
and uses **OriginalPBR/VexOriginalPBR.mat**. The clone preserves skinning and UVs.
Do not assign **Candidate4K/VexCandidate4K.mat**: that audition introduced unwanted
markings and was rejected. The other guards retain their original assignments.

**Phase 1 tree roots** uses **Art/Phase1/Tree/TreeRoots.prefab**, with closed root
geometry and full 4K bark. The original trunk/roots remain hidden source objects;
existing collision and upper crown remain. Show sources before editing and rebuild
render chunks afterward. Do not revive disabled root renderers or shadow proxies
without reviewing overlaps. Saved Blender sources, exact import recipes, original
and final scene snapshots, and limitations are linked from
[the Phase 1 report](evidence/phase1/20260908/README.md).

## Dust-bowl grade and Karaveen caravan market (26 September 2026)

**Karaveen caravan market** is one prefab instance of **Art/KaraveenMarket/KaraveenMarket.glb**
at the origin. Each stall is a child (`Stall Produce`, `Stall Pottery Water`, `Stall Scrap Tools`,
`Stall Cloth Rugs`, `Stall Rations`, `Cookfire`, `Bunting`, `Caravan stock`); move a stall by
moving that child. `COL_*` children hold the box colliders (renderers disabled). `* Goods`
children cull by LODGroup. `LIGHT_*` children hold lantern lights, which are listed in the
*Ward lighting clock* CityLightCircuit so they follow day/night. `SMOKE_chow` holds the
cookfire flames, embers and smoke. The source and rebuild steps are in
`art/karaveen_market_20260926/README.md`; the old placeholder stalls remain disabled.

The lighting clock uses **Art/Atmosphere/Dustbowl/WardDustbowl.asset** (default 16:00) and the
global volume uses **WardDustbowlGrade.asset**. Point them back at WardAfternoonShade /
AthenHillBeautyVolume to compare. **Windborne dust** holds the dust-sheet and grit particle
systems; tune them there. Values and originals are recorded in
`evidence/dustbowl-market/20260926/pass.json`.

## West Gate exit and Warden outpost (26 September 2026)

Everything lives under **Outer Berms → West Gate outpost** (groups Gate, Outpost, Terrain dressing, Scatter,
Practical lights, Decals, West Gate review cameras). Pieces are ordinary prefab instances from
`Prefabs/WestGate`; move, rotate or delete them in the scene as usual. Gameplay roots were moved, not replaced:
Warden Ossa, Warden Rell, Warden arms locker (its cabinet visual is the child *Arms locker visual*), Checkpoint
field briefing, Range reset control and the respawn point. If you move one, move its **Landmarks** entry
(`checkpoint_*`) too. Colonists and Wardens win the E prompt within 2.4 m, so keep world interactables at least
that far from a Warden's stand point (the Edit Mode test `WestGateLandmarksResolveToTheIntendedInteraction` checks this).

- **Materials** are in `Art/WestGate/Materials` (URP Lit, editable; tiling = 1 / metres per repeat). WG_* paints,
  signs and papers come from `art/west_gate_20260926/make_textures.py`; PH_* are the Poly Haven props.
- **Berms ground** uses `Art/WestGate/Ground/BermsGround.mat` (shader *Athen Hill/Berms Ground*). Tints,
  saturation, layer sizes, height-blend depth, packed-ground darkening, macro variation, edge blend and haze are
  material controls. The splat (`BermsGroundSplat.png`: R road, G sand, B crust, A 1 − compaction) is regenerated
  by `make_ground_splat.py` from `layout.json`; the previous SandstoneBasin material is recorded in the evidence.
  *Since 1 Oct 2026 the Berms ground itself uses `BermsGroundV2.mat` (see "Berms road ground V2"); this material stays
  on the training range's earth bank and for rollback.*
- **Lights**: West Gate practicals are registered with City Light Circuit as practical *and* night-only lights.
  City Light Circuit now also drops practical shadows while its strength is below *Shadow Strength Threshold*.
- **Rebuilding**: *West Gate: build assets* rebuilds prefabs but never overwrites existing materials.
  *West Gate: install outpost* refuses to run over an installed outpost. The wreck gantry beside the gate is chunked
  AuthoredWorld content: its new visuals are under Gate/Wreck gantry, the originals are inactive sources; use
  Show Sources / Rebuild Render Chunks as usual if you change them.

## Berms road ground V2 (1 October 2026)

**Outer Berms → Berms ground** now uses `Art/BermsRoad/Ground/BermsGroundV2.mat` (shader *Athen Hill/Berms Ground V2*):
the basin's V2 ground model (scree, sand with wind ripples, rock with strata on slopes; the natural-ground values are
copied from `SandstoneBasinV3.mat` by the build step, so the toe matches the basin) plus painted features from two
splats over x −104…−60, z −54…48. `BermsRoadSplat.png` holds R road gravel, G sand, B crust and A 1 − compaction (the
channels the footstep map reads); `BermsRoadSplat2.png` holds R loose gravel, G relief height, B varnished-lag share and
A smoothed slope. The road from the outpost to the depot has two compacted wheel paths with ruts, a loose-gravel crown,
graded gravel windrows on both shoulders, sand-filled potholes and pull-off tracks; the outer 7 m of the floor fade to
the basin look. The ground mesh and its collider are unchanged.

- **Tune** colours, contrast, relief and the inner rock threshold on the material, or edit
  `art/berms_road_20261001/material.json` and re-run `--steps build` (the README lists the properties). Natural-ground
  values come from the basin material: change them on `SandstoneBasinV3.mat`, then re-run `build`.
- **Road features** (widths, ruts, windrows, potholes, spurs) are in `make_splat.py`, which reproduces the West Gate
  painting exactly off the road (`--check` proves it). If the splat changes, rebake the footstep map: `install` does it
  once and `toggle:new` re-applies it.
- **Berms road edge stones** (under Outer Berms) are ordinary `PH_Rock` prefab instances (no collider, no shadow) plus two
  cairns (one box collider each); move or delete them freely, keeping them off the road and spurs.
- `Editor/BermsRoadPass.cs` steps: `survey`, `build`, `install` (one time), `cameras`, `tune`, `verify`,
  `toggle:old|new`, `capture`. **Rollback:** `--steps toggle:old -nographics` restores the old material and footstep map
  and hides the stones; the pre-install scene is `evidence/berms-road/20261001/rollback/before-berms-road.unity`. The
  old `BermsGround.mat` stays on the range's earth bank.
- Review cameras `cam_br_*` (**Berms road review cameras**); evidence: `evidence/berms-road/20261001/README.md`.

## Warden training range (1 October 2026)

Scene root **Outer Berms/Warden training range** (groups *Firing point*, *Range officer*, *Range orders*, *Range flags*,
*Distance posts*, *Night lighting*, *Machine lane*, *Service apron*, *Backstop*, *Decals*). `TrainingRangePass` builds the
textures, URP materials and prefabs in `Prefabs/TrainingRange/` (including `TR_TrainingDrone` and the baked
`TR_WorkerDroidShell`; menu **Athen Hill → Outer Berms → Training range: build assets**); `TrainingRangeInstall` does
the one-time install, verify and editor captures. Batch:
`TrainingRangePass.RunBatch --steps build|install|verify|toggle:on|off` with `-nographics`, or
`capture:<dir>:cam_a+cam_b` with graphics and at most six cameras per run. Sources and run order:
`art/training_range_20261001/README.md`.

- Move, add or delete kit instances in the Scene view; none is a render-chunk source. Keep anything with a collider out
  of the tutorial's lines of fire (the eye at the firing line, `cam_checkpoint_plate1-3`, to each plate's aim point)
  and out of the plates' 1 m fall zone; `verify` reports `shotsBlocked`.
- The earth bank (`Backstop/Backstop earth bank`, mesh `Art/TrainingRange/Structures/TR_BermEarth.asset`) is generated
  on the Berms ground by the install from `layout.json` (`berm`); it uses the old Berms Ground material and has its own
  mesh collider. The timber revetment and the cable runs are world-space assets placed at their recorded origin
  (`authored-assets.json`); re-author them in Blender rather than moving them.
- Never move the plates, the range reset station, the briefing board, Ossa and Rell, the arms locker, encounters,
  respawn or the `checkpoint_*` landmarks. The retired range clutter (old firing bench and sandbags, the flag in front
  of the line, the plates' floating "PLATE 0n" text, rocks and shrubs on the range floor) is inactive in place;
  `evidence/training-range/20261001/install.json` lists every object.
- Night lights are on the **Ward lighting clock** (practical + night-only); the red "range live" lamp is practical only.
- Rollback: deactivate the root (the retired objects can be reactivated from the install record) or restore
  `evidence/training-range/20261001/rollback/scene-before-training-range.unity`.
- Review cameras `cam_range_*` (**Training range review cameras**). The pass's own native A/B measured +0.7 ms at the
  range's wide view, +0.17 ms looking out of the West Gate and nothing at `cam_hill`; evidence and the tutorial check:
  `evidence/training-range/20261001/README.md`.

## Outer Berms expansion (2 October 2026)

Carl: "expand the outer berms, push back the mountains if required ... spread [the loot] and enemies out a little. Make them
more challenging. Use meshy to create 2 more enemies a bit further out that use ranged weapons" and "it needs to be quite
big and spread out like 500m". The Berms are now a desert bowl about **495 x 425 m** (x −555…−60, z −217…208,
150,000 m², up from 44 x 102 m). Sources, run order and parameters: `art/berms_expanse_20261002/README.md`.

**Terrain.** Scene root **Basin expanse** (84 spatial chunks of `Art/BermsExpanse/BasinExpanse.glb`, 128 m cells near the city and
the bowl, 256 m beyond, so shadow cascades skip distant terrain; 323k triangles, on `SandstoneBasinV3`) replaces **Basin mountains**, which stays in the scene inactive for rollback: the same ring around the
city, with the western mountains rebuilt around the bowl. Under **Outer Berms/Berms expanse**:
- `Ground`: 54 tiles of `Art/BermsExpanse/BermsExpanseGround.glb` on `BermsGroundV2.mat` (outside its splat rect it shows
  the natural ground), each a LODGroup (LOD0 to about 110 m) with a MeshCollider on LOD0. The original **Berms ground**
  mesh, its road splat and everything on it are unchanged; the new tiles meet its 1 m edge exactly. Footsteps outside the
  old rect read as sand.
- `Boundary`: box walls along the playable polygon (`footprint.json` `playable`), open where the edge runs along the city
  wall (the West Gate). The old `Boundary colliders` are inactive.
- `Scatter` (rocks, boulders, stones, scrub, dead wood; Poly Haven kit prefabs) and `Trail cairns` (Warden route markers
  between the sites). Move or delete freely; keep the cairn lines readable.
- The terrain itself is generated: change `footprint.json` (bowl, floor, washes, outcrops) and run `work/rebuild.sh`, then
  `install`. Don't edit the GLBs.

**Sites** (`Sites/<name>`, each with `Props`, an encounter and salvage nodes; layout in `sites.json` via `layout.py`):
Northgate scrap, Caravan ambush, Scrapper camp, **Warden waystation**, Relay knoll (gunner nest), Aquifer derrick, Wash
scrapyard, Mesa roost, Fallen Tube pylon (lancer roost), West fans outpost (the hardest: gunners, a lancer, workers),
South ridge roost, North dunes wreck. Landmarks `berms_<site>` are the sites' approach points (QA teleports, guidance).
Props are ordinary prefab instances; big ones without colliders got a box from their renderers. The three hero
landmarks (caravan hauler wreck, aquifer derrick, Tube pylon) are Meshy pieces, `meshy/berms-landmarks-20261002`.

**Encounters.** Site encounters activate on their own when the armed player comes within *Activate Within* (75 m), park
(droids switched off, state kept) beyond *Park Beyond* (170 m) unless fighting, call the pack within *Pack Radius* when one
droid turns (18 m; the primer's nest 14 m), and re-form 420 s after clearing once the player is 90 m away. Move a spawn
child to reposition it. The primer changed: first contact is now two scrap drones past the depot rise (`Landmarks/
berms_first_contact`), the depot nest has five droids (two spawns marked "(expanse)"); the Foreman is unchanged. Ossa's
lines say so, and her completion line points at the waystation and the outer sites.

**Droids** (`Prefabs/OuterBerms`): workers 130 HP, quicker tells, 18 damage, flank approach; scrap drones 75 HP; both alert
from further and leash further. New: **FeralGunnerDroid** (2 m biped, arm gun, 150 HP: holds 17 m, aims with a laser for
0.9 s, fires 3 bolts) and **FeralLancerDrone** (hover, 95 HP: 3.4 m up, holds 21 m, charges 1.25 s, one heavy bolt with
splash). Both wrap the Meshy visual prefabs in `Prefabs/OuterBerms/Visuals` (`meshy/ranged-enemies-20261002`,
`Editor/OuterBermsRangedEnemies.cs`). Ranged tuning is on *FeralDroid → Ranged attack*; bolts are
`Prefabs/BermsExpanse/DroidBolt_Gunner|Lancer` (speed, damage, hit radius, splash). Loot tables `loot_feral_gunner`,
`loot_feral_lancer`, `loot_berms_outer`, `loot_berms_outpost` in `WardCrafting.asset`.

**Waystation.** `Sites/Warden waystation` carries `WardenWaystation` (flag `waystation:berms_mid`, saved): once the player
has walked in, a knocked-down player is brought to its respawn point when it is nearer than the gate post. The HUD shows a
red bar on a ring round the crosshair toward whatever hurt the player (CombatHud, `.damage-dir` in CityHUD.uss).

**Camera.** The gameplay camera's far clip is 1,600 m (was 650) so the far side of the bowl and the ring render.

**Batch** (`-nographics -quit`): `BermsExpansePass.RunBatch --steps survey|prefabs|loot|droids|install|verify`,
`capture:<dir>:cam_a+cam_b` (graphics, at most six), `abbuild:on|off` (expansion on/off builds from one scene snapshot,
`Builds/bx-ab-*`). `install` is re-runnable: it deletes its own roots, spawns and landmarks and re-applies its edits;
the pre-install scene is `evidence/berms-expanse/20261002/rollback/before-berms-expanse.unity` (local) and git.
Review cameras `cam_bx_*` (under `Berms expanse/Berms expanse review cameras`). Native check:
`art/berms_expanse_20261002/run/native_check.sh <out>`. Evidence: `evidence/berms-expanse/20261002/README.md`.

## Air + Water filter bank (29 September 2026)

**Air + Water filter fittings** (under *Ward shop architecture*, a render-chunk source root) is a saved instance of
`Art/Phase1/AirWater/Filters20260929/AirWaterFilters.prefab`: five parts (three vessel mounts, header with valve/gauge/ISOLATE plate, roof riser),
uniform scale 1, full-resolution maps, no colliders. The eight 9 Sep manifold/wall-mount/downfeed renderers are disabled, not deleted; canisters,
retainers, riser clamps/anchors and feed flanges remain. Use Show Sources, edit, then Rebuild Render Chunks. `AirWaterFilterPass` is a one-time
installer that refuses to run twice. Evidence, rollback scene/chunks and defects: `evidence/airwater-filters/20260929/README.md`.

## Vanguard Hall rebuild (30 September 2026)

**Vanguard Hall** (scene root) is a saved instance of `Prefabs/VanguardHall/VanguardHall.prefab` at world (−10, 0, −26.55),
uniform scale 1. It replaces the Meshy salvage hall, which stays in the scene inactive (*Post-war salvage/Vanguard Hall
repaired*), together with the retrofit *Hall banners* and the old *BLD_hall_plinth/step* and their colliders. The hall is
**not** a render-chunk source: it keeps its own LODGroup (LOD0 ~85k triangles to 26 % screen height, LOD1 ~42k) and
vertex-coloured masonry. Children: `LOD0`/`LOD1` (glTF models), `Colliders` (podium, front and rear steps, body, portal
recess, piers, entablature; boxes you can edit), `Fittings` (Poly Haven lamps, security light/camera, air conditioners,
power box; each wall lamp has a *Bulb*), `Practical lights` (portal, recess and rear lamps, two terrace uplights, mast
beacon), `Weathering decals` (runoff and wall-foot sediment on the accepted Ward atlases).

- Materials are in `Art/VanguardHall/Materials`. Stone uses **Athen Hill/Masonry Lit** (Weathered Lit + per-block
  vertex tint *_BlockTint* and occlusion *_BlockAO*); metals, bronze/brass, banner (alpha clip, linen detail normal)
  use URP Lit; glazing **VH_Glass** is Ward Window Interior with hall-sized rooms. VH_Glass and VH_LampLens are on the
  **Ward lighting clock** emissive list and the lamp/uplight lights are practical + night-only lights there.
- Geometry changes go through the source: `art/vanguard_hall_20260930/author_vanguard_hall.py` (Blender 5.2) writes
  the GLBs and `vanguard-hall.json` (colliders, fittings, uplights). Then **Athen Hill → Vanguard Hall → Build assets**
  rebuilds the prefab (existing materials keep Inspector edits; *rebuild materials* resets them). Rebuilding the prefab
  re-creates its lights, so rerun the install (authoring: `VanguardHallPass.Reinstall()`) to re-bind them to the clock,
  then re-run `NightFacadePass` `apply` to restore the wall-lamp tune (see "Night facade tune").
  **Install rebuilt hall** is one-time and refuses to run over an installed hall; **Verify saved scene** writes a report.
- **Vanguard Hall review cameras** (`cam_vh_*`) are player-height views for `tools/lookbook.py`; real-input traversal:
  `tools/check_vanguard_hall_traversal.py`. Evidence, rollback scene and remaining defects:
  `evidence/vanguard-hall/20260930/README.md`.

## Hall district shops, signs and weathering (30 September 2026)

**Ward shops (hall district)** (scene root) holds five prefab instances from `Prefabs/WardShops`: Relay Works (−18.1, −18),
Air + Water (−18.1, −9), Tool Exchange (−18.1, 9) (all yaw 90), Finery (18.1, −18) and Field Supply (18.1, −9) (yaw −90).
Each has `LOD0`/`LOD1` (glTF), `Colliders` (body, front piers, over-door blocks and door leaves set back 0.4 m so the
recesses are walkable), `Fittings` (Poly Haven lamps with bulbs, AC, power box, security light), `Practical lights`
(on the **Ward lighting clock**, practical + night-only), `Sign mounts` (the sign prefab under each) and, for the Tool
Exchange, `Display` (Meshy props on named mounts plus the display light). The shops are not render-chunk sources.
The porch and step colliders are the original `AuthoredWorld/COL_BLD_shop_*` boxes; their renderers are retired.

- Geometry changes go through `art/hall_district_20260930/author_ward_shops.py` (and `author_ward_signs.py` for signs),
  both on the shared kit `art/ward_masonry_kit`. Then **Athen Hill → Ward shops → Refresh models and materials**
  (re-imports the GLBs into the existing prefabs, keeping light bindings). *Build assets* rebuilds prefabs from the JSON
  records (then re-run *Fit Tool Exchange display props* and *Install signs*, and re-bind lights by re-running the
  install on a fresh scene). *Install rebuilt shops* is one-time; *Dry-run install* lists what it would retire.
  After *Build assets* or *Refresh models and materials*, re-run `NightFacadePass` `apply` (see "Night facade tune"):
  *Build assets* re-creates the wall lamps as point lights with `VH_LampLens` bulbs, and *Refresh* puts `WS_Glass` back
  on every shop's windows.
- Stone uses the hall's materials (`Art/VanguardHall/Materials/VH_*`, **Athen Hill/Masonry Lit**). Its weathering controls:
  *Runoff streaks* (map, tile, strength, tints), *Rust*, *Edge wear*, *Dust on upward faces*, *Old pitting*, *Battle
  damage*, *Shrapnel scars per metre*, *Grime packed on arrises*, *Occlusion darkens albedo*. The weights they scale are
  baked per vertex by the kit (see `art/ward_masonry_kit/README.md`); these meshes are probe-lit (UV1/UV2 hold wear data,
  not lightmap UVs). Shop-only materials (`WS_*`: glass, steel, paint, canvas, corrugated roof, sign parts, cyan LEDs) are
  in `Art/WardShops/Materials`.
- Retired layers stay in the scene inactive (`evidence/hall-district/20260930/shops-install.json`). The district
  retrofit's combined *Shop retrofits* meshes use filtered copies in `Art/WardShops/Retrofit`; point them back at the
  `WardRetrofit.glb` sub-meshes to restore. The accepted Air + Water filter bank is kept by prefab-instance overrides on
  `Ward shop architecture/air_water` (only *Front filter bank* and the riser anchors active).
- The Basic General sign is **Basic General sign (hall district family)**; the 29 Sep baked plate *Basic General neon
  sign* is inactive for rollback.
- Real-input QA: `tools/check_hall_district_city_loop.py` (walks Vex → Torr → Linn → Mira trade → shop porches and door
  recesses → Lattice link). Evidence and defects: `evidence/hall-district/20260930/README.md`.

## North avenue: Salvage, Repairs, Thread + Hide and Basic General (30 September 2026)

**Ward shops (north avenue)** (scene root) holds four prefab instances from `Prefabs/WardShops`: Salvage (−18.1, 18) (yaw 90),
Repairs (18.1, 9) and Thread + Hide (18.1, 18) (yaw −90), and the Basic General booth (8, 0, 15.1) (yaw 0). The shops have
the same children as the hall-district shops (`LOD0`/`LOD1`, `Colliders` with walkable door recesses, `Fittings`,
`Practical lights` on the Ward lighting clock, `Sign mounts`); Thread + Hide's `Display light` is warm and practical only.
The booth has `Colliders` for its two new front piers only: the rear, side, roof, porch and step collision is still the
six original `AuthoredWorld/COL_BLD_general_*` boxes. Mira, **Basic General counter dressing**, **Basic General back
panel**, **Basic General sign (hall district family)** and *Basic General authored frontage/Stock* are separate and
untouched; the frontage's structural groups are inactive.

- Sources: `art/north_avenue_20260930/author_north_shops.py` (the three shops, on the hall-district `Shop` class and the
  shared masonry kit), `author_basic_general.py` (the booth), signs through `art/hall_district_20260930/author_ward_signs.py
  -- salvage repairs thread_hide`. After re-running them use **Athen Hill → Ward shops → Refresh models and materials**: it
  re-imports every shop model and re-maps each prefab renderer's material slots from the model's material names (a model
  that gains or loses a material shifts its sub-mesh order; without the re-map the wrong materials land on surfaces).
  Then re-run `NightFacadePass` `apply`, as for the hall-district shops.
- One-time: **North avenue: install (one-time)** (refuses to run twice; *North avenue: dry-run install* lists what it
  would retire), then **North avenue: install signs**. **North avenue: verify saved scene** checks the group, lamps on the
  clock, retired layers, kept colliders and the untouched Basic General pieces.
- Retired layers stay inactive (`evidence/north-avenue/20260930/north-install.json`). The *Shop retrofits* meshes now use
  `Art/WardShops/Retrofit/*_north_avenue.asset` (filtered again for these three parcels); the `_hall_district` copies stay.
- New materials in `Art/WardShops/Materials`: WS_PaintOlive/Ochre/Yellow, WS_ContainerRust, WS_Cloth{Indigo,Ochre,Madder,Bone},
  WS_Hide (double-sided cloth) and WS_LedWarm (emissive, on the lighting clock).
- Real-input QA: `tools/check_north_avenue_native.py` (the whole city loop plus every new porch and door recess, profiled
  north-avenue legs, first-person stills); frame-cost A/B: `tools/profile_north_walk.py`. Evidence and defects:
  `evidence/north-avenue/20260930/README.md`.

## Ward rooftops and service lines (1 October 2026)

**Ward rooftops** (scene root) breaks the shop cornices where the avenue sees them. It has one child per shop roof
(*Relay Works roof*, *Air + Water roof*, … *Thread + Hide roof*) whose transform equals that shop's root, so the pieces
under it are in the shop's own frame (origin = facade centre at paving level, +Z towards the avenue), and **Service
lines** in world space: two conductors across each cross street between roof masts, short lines across the two narrow
alleys, and four conduit drops from the masts down the side walls into junction boxes. Pieces are prefab instances of
`Prefabs/Rooftops/RT_<id>.prefab` (tanks, dew/condensate nets, PV frame, cowls, turbine vents, whip, dish, service-line
masts, guard rails, shade frame, caged ladders, wall hooks, junction boxes; LOD0/LOD1, shadows only on the two tanks)
plus three street-kit props on the Salvage terrace (shadows off as instance overrides). Nothing was retired, no
render-chunk source changed and there are no lights.

- Move, add or delete deck pieces in the Scene view; keep them inside the parapets and 1.8 m from the Repairs flue and
  Salvage stovepipe smoke. The **spans and drops are meshes generated from the layout**, so moving a mast or junction
  box means editing `art/rooftops_20261001/layout.py` (which validates decks, roof furniture, smoke, windows and doors,
  routes and roof clearance), then `author_cables.py` (Blender) and **Athen Hill → Rooftops → Build assets**; rebuilt
  prefabs update the instances. Kit geometry: `author_roof_kit.py`; maps: `make_textures.py`.
- Materials: the shops' `VH_*` and `WS_*` and the street kit's `SD_Sack` and `SD_Rope` (shared, so their Inspector edits
  apply here too), plus `Art/Rooftops/Materials/RT_DewNet` (alpha-clipped, double-sided net; *Base Map* tiling 4 =
  0.25 m tiles), `RT_SolarCell` and `RT_Ceramic`.
- Ladders carry a box collider over their bottom 2.2 m; on the roofs only the three street-kit props keep their own
  boxes.
- **Install (one time)** refuses to run twice (authoring: `RooftopsPass.Reinstall()` replaces the root from
  `layout.json`); **Verify saved scene** writes `evidence/rooftops/20261001/verify-saved-scene.json`. Review cameras
  `cam_rt_*` (**Rooftops review cameras**): four along the avenue rows and two into the cross streets, all at 1.62 m.
  Evidence, rollback scene and remaining defects: `evidence/rooftops/20261001/README.md`.

## Hill, tree ring, terminals and hall floodlights (30 September 2026)

**Ward hill** (scene root) is a saved instance of `Prefabs/WardHill/WardHill.prefab` at the origin. It replaces the hill's
visuals only: the plinth, surface and eighteen stair colliders (`AuthoredWorld/COL_ENV_hill_*`) are unchanged, and the
retired pieces (plinth/caps/mound/paths, the old stair stones, market boxes, root stones, the spiky Hill grass patches,
Hill weathered stones, stair sand decals, the hill bench) stay in the scene inactive (`evidence/hill/20260930/install.json`).
The hill is not a render-chunk source.

- Children: `LOD0`/`LOD1` (glTF: walls, stairs, ring, paving, metal, bed soil, ring soil, roots, sand; at LOD0 the walls,
  stairs and ring cast shadows through `Shadow proxy (LOD1 meshes)`), `Planting` (one LODGroup per bed zone and the ring; ground cover casts no shadow, boulders/shrubs/twigs do), `Colliders` (stair cheek boxes,
  `COL_TreeRing` mesh collider, convex `COL_TreeRingSoil`), `Terminals` (three `WardSaveTerminal` prefab instances facing
  the tree: Meshy kiosk LODs, *Screen front/back* overlays with `HP_TerminalScreen`, a night *Screen glow*), `Practical lights` (three tree uplights). Uplights and screen glows are
  practical + night-only lights on the **Ward lighting clock**.
- The saved terminal colliders `COL_PROP_hill_market_0x_body/foot` were moved/rotated onto the new kiosks and pads (same
  objects). The kiosks are decorative, as the old boxes were: no save or reclaim interaction exists.
- Stone uses the hall's `VH_*` materials (Athen Hill/Masonry Lit), so hall weathering edits apply here too. Soils, roots,
  plants and the kiosk/floodlight materials (`HP_*`, emissive with the RealtimeEmissive flag so URP keeps `_EMISSION`) are in
  `Art/WardHill/Materials`: `WH_BedSoil`, `WH_RingLitter`, `WH_RootBark` (URP Lit) and one material per
  Poly Haven species. Foliage uses **Athen Hill/Ward Ground Cover** (`Shaders/WardGroundCover`, the Ward Tree shader with
  the wind bending by height above each group's origin): *Sway*, *Full bend at this height*, *Blade flutter* and the
  transmission sliders are per material; wind stops with Reduced Motion. Never static-batch the planting.
- Geometry changes go through `art/hill_20260930` (`author_ward_hill.py`, `scatter_hill_plants.py`, shared `hill_layout.py`),
  then **Athen Hill → Ward hill → Build assets**. Rebuilding recreates the hill prefab and its lights, so re-bind them with
  `WardHillPass.Reinstall()` (authoring only; it keeps the retired objects retired). **Install rebuilt hill** is one-time;
  **Dry-run install** lists what it would retire; **Verify saved scene** writes `evidence/hill/20260930/verify-saved-scene.json`.
- **Vanguard Hall floodlights**: `Fittings/Facade floodlight west/east` are `WardFloodlight` prefab instances (Carl's Meshy
  model, head re-aimed 15°, three LODs); the existing `Practical lights/Facade uplight west/east` spots sit at their lenses
  (same light objects, so the clock bindings are kept). The hall GLBs no longer contain the box uplights. After a hall
  re-author, run **Athen Hill → Ward hill → Install Vanguard Hall floodlights** (re-imports the hall models and edits the
  prefab in place).
- Review cameras `cam_hill_*` (under *Ward hill review cameras*); real-input check `tools/check_hill_native.py`. Evidence,
  rollback scene and remaining defects: `evidence/hill/20260930/README.md`.

## Scavenger's Arc: fabrication, loot and field orders (29 September 2026)

Gameplay v2 content is serialized data; nothing is hard-coded in the scripts. Edit these assets in the Inspector:

- **Data/CityCatalog.asset** — every item. Keep the first three rows (Basic General's stock) and all IDs.
  `rarity` (Common/Uncommon/Rare) drives loot glow, toast and tile colours; `sellOnly` + `sellPrice` puts raw salvage
  in Basic General's *Sell salvage* list (Mira never stocks it); `excludeFromTrade` keeps rare parts, refined
  components and mods out of every trade; `icon` is the USS illustration class (`scrap-icon`, `pistol-icon`, …).
  `tags` feed tag ingredients (e.g. `nanite:tier1`, `component:capacitor`, `material:conductive`).
- **Data/Crafting/WardCrafting.asset** — the Scrap Pistol's base `stats`, clamp bounds `minStats`/`maxStats` and slots
  (grip, barrel, cell); `modifiers` (per mod: slot and effects — stat + `add` or `percent`); `recipes` (inputs by item
  or tag, `group` Component/MarkI/MarkII, `unlocks`: `acquireItem` or `orderStart`, `lockedHint`); `lootTables`
  (min/max quantity, chance, `pityAfter` bad-luck protection, `guaranteeUntilCollected` for the Foreman's core);
  groups since 3 Oct 2026 also include `Armour` (RecipeGroup value 5, appended so stored numbers are unchanged);
  presentation labels for slots, tag ingredients, recipe groups and the fabricator stats table.
  Effective stat = clamp((base + Σadd) × (1 + Σpercent / 100)). PlayerCombat reads every weapon stat from this; its own
  damage/range/nano fields are only a fallback. After editing, run `AthenHill.Editor.CraftingDataExporter.Export`
  to refresh the dev-UI export and validate references.
- **Data/Crafting/WardFieldOrders.asset** — Ossa's orders (goal FitMod / CollectItem / CraftFromGroup / CraftItem, target,
  test-fire flag, encounter to activate, guidance key, brief, radio start/complete lines, credit/item/schematic
  rewards) and the Field Notes templates (`{brief} {item} {weapon} {recipe} {inputs} {count}`). Orders only move
  forward; rewards and completion lines fire once. Order list since 3 Oct 2026: Steady Hands, the four **Warden Kit**
  orders (Helm, Bracers, Gloves, Leg Plates), Long Arm, Plate Carrier, Keep the Charge, Bore It True, The Depot Foreman,
  Mark II. Saves record the current order's `id` (`FieldOrderState.id`, `#freeplay` after the last order) as well as its
  index; Restore prefers the id, so inserting orders keeps saves on the right order (saves without an id keep their index).

**Warden kit (3 October 2026).** Carl: "why after shooting the tutorial robots did I get a load of armour. that should be a
crafting mission ... should take scavenging most of the outer berms to get it." The primer no longer grants armour
(`BermsTutorial.kitItems` is empty in code and scene; the vest and boots are still the colonist's starting gear). The
helmet, arm guards, gloves and leg armour are `excludeFromTrade` (Mira sold them) and are built at Brann's bench through
four CraftItem orders straight after Steady Hands. Each order's start reveals its schematic (group Armour, `orderStart`
unlock); the first also reveals Refined Alloy Plate (3 scrap alloy + 2 nanites), and only the helm reports to Brann first.
Recipes: helmet 2 plate, 1 liner, 2 webbing, 2 rivets; arm guards 2 plate, 2 webbing, 2 rivets; gloves 2 webbing, 1 liner,
1 rivet, 2 copper filament; leg armour 3 plate, 2 liner, 3 webbing, 3 rivets (in total 7 plate = 21 scrap alloy + 14
nanites, 9 webbing, 4 liner, 8 rivets, 2 filament). New loot-only salvage (sell-only, no parts price): `strap_webbing`
(the ten outer-site heaps `loot_berms_outer`, the caravan strongbox), `padded_liner` (truck and drone wrecks, outpost
lockers), `rivet_stock` (worker, gunner and lancer droids, `loot_scrap_heap`); every entry has `pityAfter`. Dialogue:
Ossa's `warden_kit` node; Brann's `kit_brief`, `kit_report`, `kit_gather`, `kit_bench` (not yet voiced). The data is
re-applied idempotently by `art/armour_mission_20261003/apply_data.py` (run it after the `art/tutorial_set_20261002`,
`art/rifle_armour_20261002` and `art/next_level_20261002/*/apply_data.py` scripts, then
`CraftingDataExporter.Export`); design notes and drop maths in `art/armour_mission_20261003/README.md`.

**Timed crafting (3 October 2026).** Carl: "collect, craft slowly, craft it to armour". Each recipe in
`WardCrafting.asset` has **Craft Seconds** (bench time; `0` = instant, the old behaviour). Fabricate starts the timer at
the bench; the window shows a progress bar, the time left and **Cancel** (focused, so Enter cancels; Tab reaches it),
and Fabricate/Fit/Remove wait. The parts stay in the pack until the timer completes; then inputs and output change in
one transaction (`CraftingModel.TickCraft` re-validates, so parts that left the pack fail the craft with nothing changed).
Cancel, Esc/closing the window and taking damage stop it with nothing used. A craft in progress is **not saved**:
quitting or saving mid-craft keeps the parts and loses only the timer. Current times: components 4–6 s, pistol/rifle
mods 8–12 s, helmet 15, gloves 16, arm guards 20, leg armour 25, Field Rifle 20 s. Change one in the Inspector (Data →
Crafting → WardCrafting → Recipes → *Craft Seconds*) or re-apply the set with
`python3 art/timed_crafting_20261003/apply_data.py` (idempotent; run after `art/armour_mission_20261003/apply_data.py`),
then `CraftingDataExporter.Export` (it rejects times outside 0–600 s). Tests: `Tests/Editor/TimedCraftingTests.cs`;
native checks wait on `crafting.json` → `craftJob`. Rollback: set every Craft Seconds to 0 (backup of the asset before
the patch in `art/timed_crafting_20261003/backup/`). Not yet accepted by Carl.
- **Prefabs/OuterBerms/SalvageCache.prefab** — the droid drop (glow colours, light intensity, prompt).
  **SalvageHeapNode.prefab** — search time, respawn time, cancel distance, prompts, marker light/motes.
  **FeralDepotForeman.prefab** — a prefab *variant* of FeralWorkerDroid: change its overrides (health, strike, wind-up,
  stagger immunity, optics) there; worker changes flow through.
- Scene (installed by `GameplayV2Installer`): **CitySession → FieldOrders** (data, guidance targets
  `fabricator`/`depot`/`foreman`, plus `dealer` since 1 Oct 2026 when `fabricator` moved to Brann's workbench; encounter binding `foreman`), **CitySession → CraftingSession.cachePrefab**,
  **Outer Berms/Encounters/Depot Foreman · processing hall** (move the spawn child to reposition; respawn 300 s),
  **Outer Berms/Salvage heaps** (one `Salvage node · …` per searchable prop; move a node with its prop, set its loot
  table and prompt range per node), Landmarks `berms_foreman_hall` and `berms_scrap_heap`.
- `GameplayV2Installer.InstallBatch` is one-time: it refuses to run over its own marker (*CitySession/Gameplay v2 ·
  installed*) or an unsaved scene. `GameplayV2Content.BuildData/BuildOrders/BuildPrefabs` authored the assets once and
  refuse to overwrite them unless `GAMEPLAY_V2_FORCE=1` (which discards Inspector edits).
- **CitySession → WardSaveGame**: save file name and (for tools/tests) a folder override. The format is
  `WardSaveData` version 1 (JsonUtility). When adding saved state, add fields with safe defaults; bump
  `CurrentVersion` only for incompatible changes (older builds then refuse the file and start a new game).
  **CraftingSession → Fresh Seed Per New Game** (on) seeds loot per new game; turn it off to always start from
  *Loot Seed* for repeatable QA. The start menu's Continue / New Game / confirmation live in **UI/StartupMenu.uxml**.
- UI: the fabricator window and *Sell salvage* list are laid out in **UI/CityHUD.uxml** (`fabricator-panel`,
  `salvage-list`) and styled in **CityHUD.uss** (sections "Gameplay v2 · …"); `FabricatorPanel` and
  `SalvageSalePanel` fill them from data. Keep the named elements.

## Walk-in Salvage shop, Brann and the first field order (1 October 2026)

Carl: "make the salvage shop walkable. i want it part of the tutorial mission ... the salvage shop should be open to trade
and have the equipment in there and an npc to trade with and some quest dialog. from the robot tutorial part i get the
loot and go to salvage shop and get to upgrade my pistol". Since this pass, crafting happens at **Brann's workbench in
the Salvage shop** (north avenue, world (-18.1, 0, 18)); the West Gate tool cart stays as outpost dressing with its
station components disabled.

**The building.** The Salvage model's loading-bay shutter is rolled up and its ground floor is a room (6.76 x 6.06 m,
3.95 m to the deck): rough-stone dado and coursed ashlar on an inner skin 0.42 m inside the facing, stone linings at the
bay and the two closed doors, flagged floor with a checker plate at the bench and a drain, two steel beams (the east one
the yellow monorail of a chain hoist) carrying timber joists and a board deck, a counter of salvaged sheet panels with a
timber top, conduit, a breaker panel and three enamel pendants. Geometry: `art/salvage_shop_20261001/salvage_interior.py`
(called by `art/north_avenue_20260930/author_north_shops.py` `salvage()`; the exterior's random layout is unchanged).
The interior parts are separate meshes (`Salvage_Interior*_LOD0/1`). `salvage.json` carries the walk-in colliders (walls,
piers, the bay header and roller box, the closed doors, the upper storey, the counter) and the room record (bounds, lamp
points, hook, counter). Change the room in the Python, run it through `blender.sh`, then **SalvageShopPass** `models`.

**Scene root `Salvage shop interior`** (same transform as the shop; shop-local coordinates: +X south, +Z out to the
avenue, floor at y 0.5), built by `Editor/SalvageShopPass.cs` `install` (re-runnable: it replaces its own root and
re-wires the session):
- `npc_brann`: NpcAgent (definition `Data/npc_brann.asset`, not counted in the four-colonist city visit, `workbench` =
  the station) over a `Prefabs/SalvageDealer.prefab` instance (Meshy salvage hauler, re-rigged; record
  `meshy/salvage-dealer-20261001/`; `Editor/ImportSalvageDealer.cs`). He stands behind the counter facing the room.
- `Workbench` (`Prefabs/SalvageShop/SS_Workbench.prefab`, Meshy; `meshy/salvage-shop-props-20261001/`,
  `Editor/SalvageShopProps.cs`) and `Workbench station` (WorldInteractable "E · Use Brann's workbench" +
  CraftingStationMarker, station id `station_field_fabricator` so every recipe works unchanged, title "Salvage workbench").
  `CraftingSession.fabricator` points at the station.
- `Props`: four `SS_PartsRack` bays and the `SS_PartsRackHeavy` stand, street-kit and range props (tool cart, compressor,
  drums, gas bottle, hand truck, broom, stool, tote, tyre and rim, counter clutter, a Tool Exchange drone chassis on the
  counter) and a crashed scrap drone from the depot kit hanging from the hoist hook (with one box collider). Move, add
  or remove them in the Scene view; keep the path from the bay to the counter front and the bench clear (`verify`
  sweeps a player capsule along it).
- `Lamps`: three pendant spots, a soft room bounce and the cyan fabricator glow, all on **rendering layer 7** ("Light
  Layer 7"): every interior renderer carries that layer as well as Default, so the lamps never shine through the walls
  onto the street. They are indoor lights (on day and night, not on the Ward lighting clock) and `InteriorLighting`
  switches them off beyond 34 m. `Bay spill` (Default layer) is the lamplight falling out of the bay onto the porch at
  night: practical + night-only on the Ward lighting clock.
- `InteriorLighting` (on the root): the city has no baked probes, so a closed room would take the sky's trilight ambient.
  The component gives the room's renderers a custom ambient probe (sky ambient x *Ambient Scale*, warm tint, plus sky
  light from the bay) and blends the player (and first-person arms) to it while they stand inside. Tune *Ambient
  Scale*, *Ambient Tint* and *Opening Light* in the Inspector. It also stands in for occlusion culling (the city has
  none): the room is drawn only while the camera is inside it or in front of the facade, and from outside each prop is
  drawn only when its bounds can be seen through the bay (*Opening Corners*, a portal test); the lamps switch off with
  the room. Interior props use their LOD1 beyond about 6 m and cast no sun shadows. In development builds
  `ATHEN_INTERIOR_OFF=lamps|room|probe|sh|portal|all` switches parts off for a cost A/B within one build.
- `Interior reflection`: a box-projected probe over the room (importance 2), baked by `bake` after the room's lighting
  is applied (`Art/SalvageShop/SalvageInteriorReflection.exr`). A baked probe renders only **Reflection Probe Static**
  objects: `models` flags the `_Interior` renderers and `install` the props, bench and decals (not Brann, the lamps or
  the cameras). `bake` then clamps the EXR to 6 with ImageMagick (`magick X.exr -fx "min(u,6)" X.exr`), because street
  pixels seen through the bay can bake at the half-float maximum and turn smooth surfaces chrome. Re-bake after
  changing the room; check the result with `magick X.exr -format "%[fx:mean] %[fx:maxima]" info:` (about 0.1 / 6).
- `Decals` (training-range oil), review cameras `cam_ss_bay`, `cam_ss_counter`, `cam_ss_bench`, `cam_ss_racks`,
  `cam_ss_brann`, `cam_ss_inside_out`, and Landmarks `salvage_shop`, `salvage_counter`, `salvage_bench`.

**Quest flow (data).** Ossa's primer completion line (BermsTutorial *Line Complete*) sends the player to Brann. The first
field order (`WardFieldOrders.asset`, *Steady Hands*) has a new optional **Report** block: *Report To* `npc_brann`,
*Report Brief* and *Report Guidance* `dealer`. Once its parts are gathered the order waits at the **Report** stage (Field
Notes and the guidance marker point at Brann) until the player speaks to him; then the bench takes over (Fabricate, Fit,
then the test fire in the Berms). Talking to him early counts too. Report visits are saved (`FieldOrderState.reported`).
FieldOrders guidance targets: `fabricator` = the workbench, `dealer` = Brann.

**Dialogue (data).** `NpcDefinition` now has *Entries* (openings tried in order, each with a condition; none matching
opens at `greeting`), per-choice *Requires* and *Set Flag*, the `fabricator` action (opens the colonist's workbench)
and a *Shop* profile (title, subtitle and which lists the counter shows: supplies, parts, salvage). Conditions are
comma-separated terms, `!` negates: `primer`, `pistol`, `order:ID`, `stage:NAME` (an `OrderStage`), `reported`,
`freeplay`, `flag:ID` (`Scripts/QuestConditions.cs`). The HUD shows up to three choices (`choice0..2`). Story flags are
saved with the city visit (`CityVisitState.flags`). Brann's counter shows parts and salvage, not supplies; Mira's is
unchanged. Validation: `SalvageShopPass` `verify` checks every NpcDefinition's conditions and links.

**Steps.** `SalvageShopPass.RunBatch --steps materials,models,data,install,verify -nographics`; graphics steps `bake` and
`capture:HOUR:cam+cam` (at most six cameras; batch Unity needs `DISPLAY=:0 WAYLAND_DISPLAY=wayland-1` from a tool shell).
`data` rewrites Brann's dialogue and the order texts from the pass: edit the asset in the Inspector afterwards, or the
pass and re-run it. Rollback: `evidence/salvage-shop/20261001/rollback/` (pre-pass scene, Salvage models, record and
prefab); re-enabling the cart's two components restores the old station. Real-input check:
`tools/check_salvage_shop_native.py`. Evidence: `evidence/salvage-shop/20261001/README.md`.

**Probe fix (5 October 2026).** The pass had not flagged anything Reflection Probe Static, so the 1 October bake held the
sky and desert outside the shop (mean 0.34, max 3.7), not the room, and smooth props and Brann picked up a blue sky sheen.
After re-running `models,install,verify` (`-nographics`, verify ok) and `bake`, the probe shows the walls, joists, racks
and bench, with sky only through the bay and the door (mean 0.12, max 6 after the clamp, which cut one channel of one
texel). In editor captures at 13:00 (`cam_ss_counter`, `cam_ss_brann`, `cam_ss_racks`) only probe-sampling surfaces
change (props, counter, racks, bench, joists, Brann): each frame is 1.5–2 levels darker per channel and the cool sheen
is gone; the walls barely change. Evidence: `evidence/salvage-shop/20261005/probe/` (`before/` and `after/` captures and
EXRs, `compare-*.png`, `diffs.png` (difference x6), `probe-before-after.png`, logs, `verify.json`). The re-run `install`
had reset Ossa's *Line Complete* to its 1 October text, dropping the Berms-expanse sentences that `BermsExpanseInstall`
adds; the scene line was restored, and `install` now keeps a line that already sends the player to Brann. Remaining: the
probe's floor face is its brightest (mean 0.25) and shows a sunlit, leaf-dappled patch that the 13:00 captures do not
(`bake` applies the 13:00 ambient, not the 13:00 sun, likewise in Field Supply). Not yet checked in a native build.

## Walk-in Field Supply, Tamsin, packs, magazines, med and nano (5 October 2026)

Carl: "Open another shop - field supply. have a choice of low tech to mid tier packs for storage upgrades. a digital
magazine shelf that are basically recipes for crafting upgrades and packs. also sell med kits and nano recharges."
Design notes and the working log: `art/field_supply_20261005/PROGRESS.md`.

**Data (edit in the Inspector or re-run `python3 art/field_supply_20261005/apply_data.py`, idempotent).**
- *Counter stock.* `NpcDefinition` → *Shop* has **Stock Tags** (when set, the supplies list, buying and selling, holds
  only items with one of the tags), **Exclude Tags** (never traded here) and **Magazines** (adds the MAGAZINES tab).
  Tamsin (`Data/npc_tamsin.asset`): stock tag `field_supply`, magazines on, no parts or salvage lists. Mira: exclude tag
  `field_supply_only`, so the new packs, trauma kits, nano recharges and magazines are Tamsin's; the medkit and Field
  Backpack (`field_supply` only) are sold at both counters. `GameSession.Trade` refuses anything outside the counter's
  stock.
- *Packs* are storage-slot equipment in `Resources/CharacterCatalog.asset` (storageCapacity, packSlots and
  carryCapacity modifiers; **Modification Sockets** of type `pack_pouch` / `pack_frame`). *Pack upgrades* are
  modifications for those socket types (fitted in the loadout's Pack slot like armour components). Carry capacity
  (10 kg + 2 × Strength) is what limits a starting character, which is why the frame packs add carry.
- *Med kits and nano recharges*: `CityCatalog` → **Consumables** (item id, restore health, restore nano, overclock
  seconds and regen bonus) and **Consumable Cooldown**. Hotbar 2 uses the smallest medkit that covers the wound
  (× the Healing efficiency stat), hotbar 9 the lightest nano recharge (`GameSession.UseItem`; refused, nothing used, at
  full health or without a nano weapon). While overclocked the nano bar brightens and the charge refills while firing
  (`PlayerCombat.Recharge`).
- *Magazines* are catalog items tagged `magazine` (buy price = download price, never carried). A recipe joins a
  magazine with an unlock `{type: magazine, id: <item id>}` in `Data/Crafting/WardCrafting.asset`;
  `GameSession.BuyMagazine` charges once and teaches every such recipe (ownership = the recipes are known, so it saves
  with the crafting state). Groups: **Gear** (packs and pack upgrades) and **ArmourMod** (armour upgrades). To add an
  issue: add the item (tags `magazine, field_supply, field_supply_only`, an icon), point recipes' unlocks at it, give
  them a locked hint naming the shelf, and add its cover to the atlas (below) if it should appear on the shelf.

**The building.** `art/field_supply_20261005/field_supply_interior.py`, called by
`art/hall_district_20260930/author_ward_shops.py` `field_supply()` (`prepare` before the porch, `add` last, so the
exterior's random layout is unchanged; the shutter is `open=True`). Room 6.76 × 6.06 m to a loft deck at 4.45 m;
counter, cabinet, pack wall, magazine shelf, pack stand and pendant shades are geometry; the record
(`Art/WardShops/Models/field_supply.json` → `interior`) carries bounds, keeper point, pack hooks, lamps and the walk-in
colliders. The shelf's screens are their own part (`*_InteriorScreens_*`, material `FS_Screens`) mapped exactly onto
`covers/magazine_atlas.png` (four 512 × 768 covers across a 2048² atlas, the FIELD READS band under them); covers are
generated art with mastheads set in Noto Sans by `covers/make_atlas.sh`. Re-run:
`blender.sh art/hall_district_20260930/author_ward_shops.py -- field_supply` (writes only Field Supply; the previous
closed shop is in `art/field_supply_20261005/previous/`), optional `review_interior.py` renders.

**Unity** (`Editor/FieldSupplyShopPass.cs`, `RunBatch --steps …`): `materials`, `models` (prefab patch, interior
renderers on light layer 7 and Reflection Probe Static), `packs` (`Prefabs/FieldSupply/FS_pack_*`, three LODs, origin at
the hang point; source `meshy/field-supply-20261005/props`, prep `art/field_supply_20261005/packs/prepare_packs.py`),
`tamsin` (`WardNpcInstall.Import/BuildPrefabs` with the Field Supply record folder → `Prefabs/WardNpcs/WardNpc_Tamsin`),
`install` (scene root **Field Supply interior**, re-runnable: lamps, glows, night bay spill on the Ward lighting clock,
Tamsin, packs on the hooks, props, InteriorLighting, interior reflection probe, landmarks `field_supply*`, cameras
`cam_fs_*`), `verify` (walk paths, talk ranges, materials, dialogue) and the graphics steps `bake` (bakes and clamps the
interior probe) and `capture:HOUR:cam+cam`. Move props, packs or Tamsin in the Scene view; keep the bay → counter,
shelf and pack-wall paths clear (`verify` sweeps them). Native check: `unity/tools/check_field_supply_native.py`.

Reflection probes: a baked probe renders only **Reflection Probe Static** objects. Without the flag the Field Supply
probe saw through its walls to the street, and a few street pixels at the half-float maximum turned every smooth
surface in the room to chrome; `models`/`install` now flag the room, and `bake` clamps the result. The Salvage room's
probe had the same gap; it was fixed and re-baked the same way on 5 October (see *Probe fix* under Walk-in Salvage).

**Rollback.** Copy `art/field_supply_20261005/previous/` (models and record) back to `Art/WardShops/Models/`, run
`models`, then `uninstall` (removes the root and takes Tamsin out of `GameSession.npcs`). Data: `git` the four assets.

## Controls, hotbar, journal and the container home (5 October 2026)

Programme log: [art/ward_home_20261005/PROGRESS.md](../art/ward_home_20261005/PROGRESS.md). Not yet accepted by Carl.

**Controls.** `Data/Controls.inputactions` (re-runnable patch `art/ward_home_20261005/apply_input.py`): left mouse is
bound to *Fire* (with F), *Slot0* is the 0 key and *FreeCursor* is Left Alt; the old *Orbit* (hold-to-look) action is
gone. `GameInput` owns the cursor: locked and hidden while gameplay input is enabled, free in any modal state or while
Free Cursor is held. Look sensitivity and inverted look are player settings (Settings → Controls, `GameSettings.Controls`,
PlayerPrefs key `…Controls`); `FollowCamera.sensitivity` stays the base rate.

**Hotbar.** `HotbarModel` (slots 1–10, 10 = key 0): 1 draws the primary weapon and 2 the sidearm
(`PlayerCombat.ToggleDraw`); 3–0 hold items. What may sit on 3–0 is every `CityCatalog.consumables` entry; give a new
consumable a short `hotbarLabel` there (else the first word of its name is used). The defaults (3 medkit, 4 nano cell)
are `HotbarModel.Defaults`. The HUD bar is drawn by `HotbarView`; the field pack's HOTBAR strip by `PackPanel`
(drag targets carry `HotbarDrop`). Saved as `hotbar` (save v4).

**Journal.** `QuestJournal` (added to the GameSession object at Awake when the scene has none) builds the missions from
live state: *Arrival in Ward* (GameSession's city visit), *Warden's Primer* (`BermsTutorial`), one per started field
order (title, giver, brief and reward from `WardFieldOrders.asset`; steps from the order's goal and report-to colonist),
*A Roof in Ward* (WardHome flags). Mission texts for the city visit, primer and home are in `QuestJournal.cs`; field
orders need no code. Tracking: automatic (orders → primer once begun → home → city visit) until the player picks one
(Track / T), which then stays tracked until it completes; saved as `journal.tracked` / `journal.chosen`. The compass marker
and the in-world label (`CombatHud`) and Field Notes (`CityHud.UpdateObjective`) follow `QuestJournal.Tracked`.

**The home.** Scene root **Ward home** (installed by `Editor/WardHomePass.cs` from `art/ward_home_20261005`; the
WallHomeA instance it replaces stays in the scene inactive). Tune on the `WardHome` component: `leasePrice` (Linn's line
in `Data/npc_linn.asset`, node `housing`, names "Forty credits" — change both), `lockerSlots`, `lockerFeedsBench` (Brann's
bench draws parts from the locker once the pack runs short; the pack is always used first). The lease is Linn's
dialogue action `lease_home` (choice `housing`, requires `primer, !flag:home_leased`, sets `home_asked`); the flags
`home_leased`, `home_stored`, `home_rested` are ordinary saved story flags. `HomeDoor` opens for the tenant within
`openDistance`; `CameraConfineZone` holds first person inside. The locker's contents are `GameSession.Stash`
(`StashModel`, saved as `stash`). Rest (`RestPanel`) sets the clock to 06:30 or 18:30, restores vitality and charge, saves,
and Continue then wakes the player at `WardHome.wakePoint`.

Data patches: `art/ward_home_20261005/apply_data.py` (idempotent: Ward notes text, consumable hotbar labels, Ossa's two
lines naming 2 instead of 7 with their old voice takes unset, the Long Arm line naming 1, the primer's serialized radio
lines, Linn's housing roll). Previous assets in `art/ward_home_20261005/previous/`.

## Courtyard tree beds (30 September 2026)

**Courtyard tree beds** holds two prefab instances (`Prefabs/CourtyardTrees/TreeBed_Birch3/Birch4b.prefab`) centred on
the birches `birch 3` (moved to −19.60, 25.55) and `birch 4b` (moved to −16.34, −1.85): the hero tree's ring at street
level in Ward stone (seat 0.49 m), leaf litter, roots, a drip line and riser, apron flags, planting, two uplights each on
the **Ward lighting clock**, an annulus collider (wall and coping) and a convex soil collider. To move a bed, move it
*with its tree* (the tree root keeps its prefab link, LODs and trunk capsule). Geometry changes go through
`art/courtyard_trees_20260930/author_tree_beds.py` (Blender) → **Athen Hill → Courtyard trees → Build assets**; the
install is one-time. Materials are the hall's stone/fittings and the hill's litter, root bark and plants (shared).
Review cameras `cam_tree_bed_*`; evidence `evidence/courtyard-trees/20260930`.

### Birch canopy and bed uplights (1 October 2026)

`birch 3` and `birch 4b` stay TreesBundleB prefab instances (prefab links, LODGroups and trunk capsules unchanged). Their
five LOD renderers use baked mesh copies (`Art/BirchCanopy/Meshes/BC_*`: crown occlusion, per-card season, brightness
and dryness in vertex colour, crown-volume leaf normals; positions and triangles identical) and six materials in
`Art/BirchCanopy/Materials` on **Athen Hill/Ward Canopy** (`Shaders/WardCanopy`, a fork of the Ward Tree shader): the
green leaf map blended per card to the turned-leaf map, *Albedo saturation*, *Crown occlusion on ambient/direct*, leaf
transmission with *Sun transmission through the crown*, wind *bend start/end heights*, *Crown sway* and *Leaf flutter*.
Never static-batch the birch LOD renderers (wind).

- Change the look on the materials, or in `art/birch_canopy_20261001/canopy-tune.json` followed by
  `BirchCanopyPass.RunBatch --steps apply,verify -nographics`. Changing the bake (occlusion, season distribution,
  normals) needs `--steps build,apply,verify`.
- **Bed uplights** (`TreeBed_Birch3/4b.prefab`, the same light objects on the **Ward lighting clock**): an avenue-side
  trunk wash and an opposite crown beam per bed, with the lens `BC_UplightLens` (not the shared `VH_LampLens`). Values
  live in `canopy-tune.json`; `apply` recomputes the aim from the recorded positions. **Athen Hill → Courtyard trees →
  Build assets** or **Retune uplights** puts the old 70 / 14 m lights and `VH_LampLens` back, so re-run
  `BirchCanopyPass --steps apply` after either.
- From wider views the bed uplights can be culled by the visible-light cap (see "Night lighting and ambient life");
  judge a fixture from a camera near it.
- Review cameras `cam_bc_*` (**Birch canopy review cameras**). `--steps rollback` restores the vendor meshes and
  materials, bed lights and lens slots; the pre-install scene is `evidence/birch-canopy/20261001/rollback/`. Evidence:
  `evidence/birch-canopy/20261001/README.md`.

## Street dressing (30 September 2026)

**Ward street dressing** holds 145 prefab instances of the street kit (`Prefabs/StreetDressing/SD_<id>.prefab`: Poly
Haven scans, four Meshy pieces, Blender-made sacks, tarp, scrap skip and litter) in 30 vignette groups
(*Relay Works frontage: parts stock*, *East yard: generator and fuel*, *Windblown litter* …), each group's origin at its
centre so a vignette moves as one. Each group also carries its **Ground grime / Ground scuffs** URP decal projectors
(the weathering atlas; fade factor, size and UV bias are Inspector edits). The dressing is **not** a render-chunk source:
select, move, duplicate or delete instances directly; no chunk rebuild is needed.

- Props have LODGroups (switch heights tuned on the native A/B), box colliders where you could walk into them (litter
  and hand-sized pieces have none) and, on stools and benches, **NPC sit point** markers (+Z facing) for the crowd pass.
- Keep the avenue lanes, doors and bays (front, rear, side), stair approaches, walker/mechanic/droid routes and NPC
  stand points clear; `art/street_dressing_20260930/layout.py` checks all of these for the source layout.
- Materials: `Art/StreetDressing/Materials` (URP Lit, instancing on; `SD_Potted_*` are the hill plant materials with the
  wind bend starting higher). Change a prop's look on its material; change its geometry through the scripts in
  `art/street_dressing_20260930` and **Athen Hill → Street dressing → Build assets** (re-imports and rebuilds the prefabs;
  instances in the scene update).
- The old salvage scatter, the cube *Street cargo crate / Street bollard / Plaza bench* and four retrofit collider
  proxies that rendered as grey slabs (`Ward district retrofit/Shop retrofits/COL_*_bin`, renderer off, collider kept)
  were retired by the one-time **Install**. Review cameras `cam_sd_*` (**Street dressing review cameras**); evidence and
  A/B frame times in `evidence/street-dressing/20260930`.

## Shade sails (1 October 2026)

**Ward shade sails** (scene root) holds four prefab instances (`Prefabs/ShadeSails/SS_Courtyard/Market/Apron/Lattice.prefab`):
tensioned canvas sails over the mission-terminal court, the market rest spot behind Air + Water, the caravan goods on the
West Gate apron and the approach to the Lattice step. Each prefab has three LODGroups: **Sail** (canvas, rolled hem,
corner plates, turnbuckles or lashings), **Rig** (raked steel poles on stone footings or sandbagged base plates, guys to
sandbagged anchors, and wire-rope strops on the two retrofit service poles by the market) and **Festoons** (cable,
lampholders, bulbs). It also has **Festoon lights** (unshadowed points on the **Ward lighting clock**, practical +
night-only; the bulb material `SS_FestoonBulb` is on the clock's emissive list) and **Colliders** (pole capsules,
footing, ballast and guy-anchor boxes, and one camera-only mesh collider per canvas, at least 3.67 m up, so the follow
camera stays under the sail). Nothing was retired and no render-chunk source changed.

- **Shadows:** the canvas renderers never cast. A ShadowsOnly copy of the coarse canvas 4 cm below each sail (one per
  LOD) casts the sail's shadow, so the cloth never shadows itself and its underside keeps the sun transmitted through it.
  Keep that arrangement if you replace a canvas. Poles and stone footings cast at LOD0 only.
- **Materials:** the canvases `Art/ShadeSails/Materials/SS_Sail_<Site>` use **Athen Hill/Ward Ground Cover** with its
  wind at 0: *Leaf light transmission* (0.18–0.32) is how much sun glows through the cloth, *ambient transmission* the
  shade side, and alpha clip opens the worn-through holes. Pole paints `SS_PoleGrey/Red/Olive` are tinted copies of
  `VH_Steel`.
- **Rebuild:** geometry, layout and textures are generated in `art/shade_sails_20261001` (`sails.py` for layout and
  validation, `author_sails.py` in Blender, `make_textures.py`), then **Athen Hill → Shade sails → Build assets** (batch
  `ShadeSailsPass.RunBatch --steps build,verify`). This re-saves the prefabs in place, and the installed instances keep
  their clock bindings. Only if the number of sails or lights changes, use `--steps build,reinstall,verify`, which
  re-creates the instances, re-binds the lights and keeps the first rollback copy. For material values only, use
  `--steps materials,verify`.
- **Moving a sail** means moving its poles: change `sails.py` and re-run the chain; don't move an instance by hand. The
  validator checks routes, doors, stairs, NPC points, sightlines to the Lattice ring and the terminals, and head
  clearance (lowest canvas 3.67 m, lowest festoon cable 2.92 m).
- The pass's `toggle:off|on` step saves the scene; for A/B builds use scene copies instead.
- Review cameras `cam_ss_*` (**Shade sail review cameras**). Evidence, the rollback scene and the light-circuit change:
  `evidence/shade-sails/20261001/README.md`.

## Wall-foot sand and grounding (1 October 2026)

**Ward wall-foot drifts** holds 334 prefab instances of an eight-piece sand kit (`Prefabs/WallFootDrifts/WFD_Run_L/M/S`,
`Run_Low`, `Corner_L/S`, `Post`, `Sheet`; LOD0–2, culled past about 60 m, no shadows or colliders) and 320 URP decal
projectors, grouped per building (`Relay Works` … `Thread + Hide`, `Basic General`, `Vanguard Hall`, `Hill plinth and
stairs`, `Posts`, `Shop alleys`), each group with a `Decals` child. Banks sit on the measured wall-foot lines, heavier on
faces into the west-south-west wind and in inside corners; step middles, doors, bays, props, routes and NPC points stay
clear. The drifts are not a render-chunk source: move, duplicate or delete instances directly, with uniform scale only,
and keep each bank's sand on its own level (not hanging off a porch edge). Characters walk through the banks by design.

- **Look:** sand material `Art/WallFootDrifts/Materials/WFD_Sand` (URP Lit; tint `_BaseColor`, 1.5 m tile). Decal
  materials `WFD_DecalFootBand` (ground film along the banks), `WFD_DecalWallSkirt` (contact grime and dust coat on
  walls), `WFD_DecalPost` and `WFD_DecalSheet`; per projector edit Fade Factor, Size and position (draw distance 40 m).
  They use `Art/WallFootDrifts/Shaders/WFD_Decal.shadergraph`, a copy of the Ward weathering decal graph with **angle
  fade on**; the shared graph has it off, which paints ground decals onto risers and props.
- **Geometry or layout:** `art/wall_foot_drifts_20261001` (`author_drift_kit.py`, `faces.py`, `probe_faces.py`,
  `layout.py`, `make_textures.py`), then **Athen Hill → Wall-foot drifts → Build assets** (prefabs and materials update in
  place). Re-placing everything needs `reinstall` (authoring only). `layout.py --check --audit <audit>` re-validates the
  installed placements against a fresh scene audit. The pass's `toggle:on|off` step saves the scene; for A/B builds use
  scene snapshots instead.
- **Rollback:** deactivate the root (or delete it and its review-camera root); the pre-install scene is
  `evidence/wall-foot-drifts/20261001/rollback/before-wall-foot-drifts.unity`. Nothing was retired.
- Review cameras `cam_wfd_*` (**Wall-foot drift review cameras**). Night and native views had not been reviewed by the
  pass; evidence and known limits (little sand on porch decks, post collars that can read as discs):
  `evidence/wall-foot-drifts/20261001/README.md`.

## Perimeter walls (1 October 2026)

**Ward perimeter walls** (scene root, one child per wall) holds 87 instances of a 32-module kit on the Ward masonry
(`Prefabs/PerimeterWalls/PW_<kind>_<variant>_<length>.prefab`): the north and south curtain walls, the +X rampart either
side of the District gate arches (and the slot between them), the strip wall beyond it and the −X Outer Berms walls.
Each prefab is a LODGroup (LOD0 bevelled and chipped ashlar within about 16 m, LOD1 to about 45 m, flat-block LOD2
beyond) plus one ShadowsOnly massing mesh used at every LOD, inset 9 cm behind the lit faces so the stone never
self-shadows and shadows never pop between LODs. Fittings, field repairs and rubble cones cast their own shadows. The
walls are not render-chunk sources.

- Move, swap or delete module instances in the Scene view, with uniform transforms only (modules run along local +X,
  city face +Z, origin on the wall centreline at paving level). To swap a bay, drag another `PW_*` prefab of the same
  length into its place.
- Collision is unchanged: the saved boxes `AuthoredWorld/COL_BLD_boundary_wall*`, `COL_BLD_west_wall*`,
  `COL_BLD_berms_gate_wall_*` and `COL_BLD_boundary_side` still enclose the city, so the visual collapses and the siege
  breach stay blocked. Nine low convex colliders sit on the rubble cones.
- Story beats: shell craters, soot, a broken merlon and stitched cracks on the District gate flanks; the south wall
  collapse at x 7–14; the north wall collapse at x −42…−49 behind the Quantum Tube; and on the Berms wall by the West
  Gate portal, shell damage, a collapse and the old siege breach closed with HESCO, sandbags and a welded sheet screen.
- Geometry changes go through `art/perimeter_walls_20261001` (`pw_layout.py` → `layout.json`;
  `author_perimeter_walls.py` → `Art/PerimeterWalls/Models`, about a minute for all kinds; `pw_validate.py` checks every
  module footprint against a scene audit), then **Athen Hill → Perimeter walls → Build assets** (batch
  `PerimeterWallsPass.RunBatch --steps build,verify`). **Install (one time)** refuses to run twice; `reinstall` replaces
  the root during authoring.
- Retired (inactive, kept for rollback): the old `AuthoredWorld/BLD_boundary_*`, `BLD_west_wall*`, `BLD_wall_buttress*`,
  `BLD_wall_inset*`, `BLD_wall_signal*` and `BLD_berms_gate_wall_*` visuals and the `Wall shadow proxy` objects, listed in
  `evidence/perimeter-walls/20261001/install.json`. The scene before the install is in
  `evidence/perimeter-walls/20261001/rollback/`.
- Gotcha: a shadow-only proxy that coincides with the lit stone faces puts the whole wall in its own shadow (URP biases
  do not cover it); keep proxies inset behind the faces.
- Review cameras `cam_pw_*` (22, **Perimeter wall review cameras**); evidence and remaining defects:
  `evidence/perimeter-walls/20261001/README.md`.

## Hydroponics greenhouses (1 October 2026)

**Ward hydroponics** fills the two retrofit quonsets (`Ward district retrofit/Hydroponics bays`) and the ground round
them:

- **Interior**: 14 prefab instances at their authored pivots: `Prefabs/Hydroponics/Interior/HY_Fitout_A/B` and twelve
  `HY_Crops_<bay>_<side>_<third>` crop sections, each a three-level LODGroup (full plants within about 9 m, reduced heads
  to about 25 m, one cross card per plant beyond). The racks, NFT channels, feed lines, LED bars, vine gutters, fans and
  floor are in the fit-out; lettuces, chard, herbs, seedlings, microgreens, cordon tomatoes and runner beans are in the
  sections. The crop-bar LEDs (`HY_LED`) are on the **Ward lighting clock**; the propagation-tier LEDs (`HY_LEDProp`)
  stay on. Crop sections cast shadows only within their LOD0 range, through a shadow-only copy of the LOD1 heads.
- **Yard**: 58 prefab instances in 12 vignette groups (*harvest by the A door*, *potting bench*, *nursery under shade*,
  *growers' rest bench*, *cart loaded for the market*, *nutrient totes*, *dosing* …), each group's origin at its centre,
  with ground grime and scuff decal projectors. `HY_crate_*`, `HY_basket_*` and `HY_pot_*` nest the street kit's scanned
  crate, basket or pot (`Prefabs/StreetDressing`) with a produce fill. Stools and the bench carry **NPC sit point**
  markers. Nothing in the yard is a render-chunk source: move, duplicate or delete instances directly.
- **Grow glow lights**: four night-only point lights inside the bays on the light clock (practical and night-only).
- **Retrofit planters and tank fittings**: a filtered copy of the retrofit's `Hydroponics bays Detail` mesh
  (`Art/Hydroponics/Retrofit/Hydroponics_bays_Detail_kept.asset`) without its 93k triangles of desert succulents.

The one-time **Install** retired `Hydroponics bays Detail` and `Hydroponics bays Glow` (inactive, kept for rollback). The
`Hydroponics bays Structure` renderer's polycarbonate slot is a prefab-instance override to `HY_Polycarbonate` (dust and
condensation film, double-sided, **no shadow pass** so sun reaches the crops); revert that override to restore the
retrofit skin. The quonsets keep their solid colliders; they are not enterable.

Change geometry through `art/hydroponics_20261001` (Blender `author_hydroponics.py --only interior|props`; textures
`prepare_textures.py`; layout `layout.py`, which checks colliders, door thresholds and walking lines), then **Athen Hill →
Hydroponics → Build assets** (re-imports, rebuilds materials and prefabs; scene instances update). After an install,
`--steps build,reinstall,verify` is for authoring only. Materials are in `Art/Hydroponics/Materials`; crops use **Athen
Hill/Ward Ground Cover** with no wind and leaf transmission. For a timing A/B, `HydroponicsPass abbuild:on|off` builds
both arms from one snapshot without changing the saved scene. Review cameras `cam_hy_*` (**Hydroponics review
cameras**); the pass's own A/B (+0.73 ms day and +0.98 ms night at the yard's wide view, +0.14 ms at `cam_hill`), the
rollback scene copy and remaining defects are in `evidence/hydroponics/20261001/README.md`.

## Night lighting and ambient life (1 October 2026)

**Ward night life** (scene root, not a render-chunk source) lights the pockets that fell to moonlight at night and adds
small working effects:

- **Street lamps** and **Wall lamps**: prefab instances of `Prefabs/NightLife/NL_StreetLampPost` and `NL_StreetLampWall`,
  merged-part versions of the authored Ward utility post and wall fixture (`Art/Quality/Lamps`; the five avenue lamps
  still use the 103-part originals as chunk sources). Three LODs (post 35.7k / 19.6k / 4.1k triangles, switching at
  about 33 m and 66 m); the masses cast sun shadows through a ShadowsOnly LOD2 copy; the post has a mast capsule and a
  footing box collider. Each instance carries a scene-added warm spot (*Lamp warm street light*: straight down, 150°,
  intensity 6, range 15 m; *Lamp warm wall light*: tilted 25° out from the wall, 130°, intensity 4, range 10 m),
  unshadowed and listed on the **Ward lighting clock** as practical and night-only. Move a lamp by moving its instance;
  tune its light directly. Pockets: the courtyard behind the mission terminals, Vanguard Hall's east corner, the Lattice
  court, the hill-foot benches, both sides of the District gate apron, the south-wall collapse, the south lane (two wall
  brackets), the north collapse behind the Quantum Tube and the east rampart foot by the nanofab yard.
- **Mission terminal glow**: one cool point fill (0.75, 3 m, night-only on the clock) in front of each Meshy mission
  terminal screen. The three terminals use `Art/NightLife/Terminal/MissionTerminal_Lit.mat` (the Meshy material plus an
  emission map of the MISSIONS display, the badge and the status button derived from the albedo; constant emission, like
  the hill kiosks). The original `MissionTerminal.mat` is unchanged; put it back on the three renderers to revert.
- **Ambient life**: *Barrel fire* (flames and embers on the HDR additive `Art/NightLife/FX/NL_BarrelFlame`, smoke and a
  flickering fire light in the market rest-spot barrel), *Repairs flue smoke*, *Salvage stovepipe smoke*, *Air + Water
  relief steam* (intermittent puffs) and *Generator exhaust haze*. These are ordinary ParticleSystems (cookfire
  materials, `Art/NightLife/FX/NL_Steam`, `NL_ExhaustHaze`) driven by **AmbientLife** (`Scripts/AmbientLife.cs`):
  Reduced Motion stops and clears them, *Day/Night Tint* scales the particle colour with the clock, and *Puff Seconds*
  and *Min/Max Gap* make intermittent puffs. The fire light flickers at night and is off by day; it is deliberately not
  on the light clock, which would overwrite the flicker.

Layout and validation: `art/night_life_20261001/night_layout.py` (routes, doors, stairs, NPC points, props, colliders) →
`night-layout.json`. `NightLifePass.RunBatch` (batch only, `-nographics`) steps: `relayout` (adds, moves or removes
fixtures to match the layout, keeping the light objects and their clock bindings), `retune` (light values),
`rebuildfx` (recreates *Ambient life* and the review cameras), `fxmats` (particle materials only), `lodcuts` (lamp LOD
heights in place). **Do not re-run `build` after the install**: it re-saves the lamp prefabs under the installed
instances. The install is one-time. Compile-check C# changes outside Unity first with
`art/night_life_20261001/check_compile.py`. Review cameras `cam_nl_*` (**Night life review cameras**); evidence and
remaining defects: `evidence/night-life/20261001/README.md`.

**Visible-light cap (OpenGL Core).** The Linux player runs OpenGL Core, where URP draws at most 32 lights per camera:
the sun, the fill and the 30 local lights nearest the camera. When the birch canopy pass measured it, the saved scene had
140 enabled local lights and the lighting clock kept them at full strength within 90 m, so in the courtyard 68–85
lights were visible and lamps beyond about 26–36 m from the camera were not drawn (for example the Vanguard Hall portal
lamps and the market lanterns from the birch views). The shade sails, installed later, add 7 festoon lights to the
clock (practical lights 136 → 143, night-only 82 → 89), all competing for the same 32. Judge a fixture from a camera near it; a lamp missing in a wide view may be culled, not broken. Measured
by the birch canopy pass's `capture` probe (`lightcull-*.json`; `evidence/birch-canopy/20261001/README.md`). The fix
is district-wide: Vulkan for the Linux player (a graphics-API change) or a light-budget pass. Carl left the choice to the
agent on 19 Nov 2026: a light-budget pass on OpenGL, not Vulkan (reasons in AGENTS.md, Rendering baseline). Not yet done.

## Night facade tune (1 October 2026)

Material and light values only. All of them live in `art/night_facade_20261001/facade-tune.json` and are applied by
**NightFacadePass** (`Editor/NightFacadePass.cs`, batch steps `apply`, `verify`, `rollback`, `fixdefects`); the original
values are in `originals.json`, recorded before the first change.

- **Wall lamps** (the caged `PH_WallLamp` heads on the nine Ward shops and Vanguard Hall, 34 in all): each
  `<lamp> light` under the prefab's **Practical lights** is a **spot** placed 0.15 m further from the wall and 0.1 m
  below its original point, aimed down and 10° out, 140° / 95°, intensity ×1.3, with the cookie
  `Art/NightFacade/Textures/NF_WallLampCookie`, unshadowed, on the Ward lighting clock (practical + night-only). The
  bulbs use `NF_WallLampBulb` and the globes `NF_WallLampGlass` (both on the clock's emissive list). The edits are in the
  prefab assets (`Prefabs/WardShops/*.prefab`, `Prefabs/VanguardHall/VanguardHall.prefab`), so the scene instances
  carry no overrides. `VH_LampLens` (hill uplights; the tree beds now use `BC_UplightLens`) is unchanged. To retune, edit the `lamps` block and run
  `apply`: positions are always recomputed from the recorded originals.
- **West Gate arch bulkheads** (`Prefabs/WestGateArches/WGA_GateA/B`): lens slots on `NF_BulkheadLens` (on the clock's
  emissive list); the *Bulkhead light* sits 0.3 m further from the leaves and leans 8° toward them, 140° / 90°, intensity
  4.2, range 8.5 m, so the leaves and arch A's wicket are lit (block `bulkheads`).
- **Shop windows**: `WS_Glass` (Relay Works, Air + Water, Tool Exchange), `Art/NightFacade/Materials/NF_Glass_HallEast`
  (Finery, Field Supply) and `NF_Glass_North` (Salvage, Repairs, Thread + Hide) set the room-lamp intensity
  (`_EmissionColor`), lit fraction, blinds and the warm, neutral and cool lamp colours per street. **Athen Hill/Ward
  Window Interior** has a third lamp colour: *Neutral lamp tint* and *Neutral lamp fraction* (0 = the previous
  two-colour look). `VH_Glass` (the hall) is tuned the same way.
- **Ward masonry** `VH_Ashlar` and `VH_AshlarRough`: *Normal Map → Scale* 0.65 (was 1.0), so the worn-rock normal stops
  reading as pillows under grazing lamp light. It is the shared stone of every building on the masonry kit.
- **Re-run `apply`** after a shop *Build assets* (it re-creates point lights and `VH_LampLens` bulbs), a shop *Refresh
  models and materials* (it puts `WS_Glass` back on every shop), a Vanguard Hall prefab rebuild or a West Gate arch
  prefab rebuild. `rollback` restores every recorded light, bulb, glass slot and material value, the decals and the
  retrofit mesh; the window shader before the third colour is
  `art/night_facade_20261001/rollback/WardWindowInterior.shader.orig`.
- **Defects** (`fixdefects`): two orphaned 8 Sep wall-foot decals (*Field Supply and Finery weathering/…/Foundation
  grime 9, 10*) left at the old Finery facade line over the porch are inactive. The floating 13:00 shadow at the hill
  benches was the hoist of the old Tool Exchange jib crane, now stripped from *Ward district retrofit/Shop
  retrofits/Shop retrofits Structure* into `Art/NightFacade/Retrofit/Shop_retrofits_Structure_north_avenue_nf.asset`
  (original asset kept). The visible Finery porch streak is the moonlight shadow of *Avenue utility lamp 02*'s mast (the
  night key light; only the warm lamps fill it), not a decal; softening it needs a district-wide night key-light change,
  left to Carl.
- Review cameras `cam_nf_*` (**Night facade review cameras**). Evidence and remaining defects:
  `evidence/night-facade/20261001/README.md`.

## Ward buildings (3 October 2026)

`Assets/AthenHill/Editor/WardBuildingsPass.cs` replaces the 26 Sep district-retrofit buildings that still read as
boxes (`art/ward_buildings_20261003/AUDIT.md`). Each building is authored in Blender on the Ward masonry kit by
`art/ward_buildings_20261003/author_buildings.py -- <key>` (→ `Art/WardBuildings/Models/<Model>_LOD0-2.glb` and
`<key>.json` with colliders, lamp/prop mounts and extra lights) and placed from `art/ward_buildings_20261003/layout.json`
(instances, retired paths, review cameras, the pass's WB_* material settings). Batch steps:
`RunBatch --steps build:<key>,install:<key>,verify[:<key>],capture:<key>[:cam+cam]` (`install` is one time per key;
`reinstall:<key>` during authoring). Rebuilding a prefab updates the installed instances through the prefab link.
Keys and scene roots: `nanofab` (Ward building: Nanofab 2), `watchtower` (… watchtowers, 4 instances), `hall`
(… Processing 11 ruin), `aquifer` (… Aquifer 3), `tubenode` / `tubeseg` / `tubespan` (Quantum Tube nodes and the goods
conduit along the north wall: pylon bays east of the gate, wall-hung spans over the west homes), `homea` / `homeb` /
`homec` (converted container homes on the wall feet; B is stacked with a stair). The old retrofit groups
(`Ward district retrofit/Nanofab workshop`, `Watchtower 1…4`, `Processing hall ruin`, `Aquifer pump station`,
`Quantum Tube conduit`, `Perimeter dwellings`) stay in the scene inactive (activation overrides on the retrofit prefab
instance) for rollback. Wall lamps are the shop family (PH_WallLamp, NF bulb, cookie spot) on the Ward lighting clock;
interior/status glows under "Unclocked lights" are always on. Not render-chunk sources (the chunk fingerprint is
unchanged). Verify also lists marker conflicts (routes, NPCs, landmarks, spawn) and AABB collider overlaps.

Round two (`art/ward_buildings_20261003/README_round2.md`): the four watchtowers are now four models (`Watchtower`,
`Watchtower2/3/4`; an instance in `layout.json` may name its own `model`; build-only keys `watchtower2…4`) with two
cabin types (armoured cabin / open crenellated top) and per-tower damage and repairs; Processing 11 carries a salvage
works (scaffold, tarp, floodlight on the clock, reclaimed stone, cordon and permit board, shear legs, skip, sorted steel,
mason's bench); `gatebastion` (root **Ward building: West Gate bastions**, prefabs `GateBastion` / `GateBastionN`)
replaces `Ward district retrofit/Gate defences` (inactive) with two gabion gun positions beside the spawn. New batch steps:
`cameras:<key>` (re-place review cameras without reinstalling) and `viewbudget[:prefix]` (lights reaching each review
camera and this pass's triangles at the selected LOD → `evidence/ward-buildings/20261003/round2/view-budget.json`). The
masonry kit has opt-in cylindrical UVs (`Part.new_block(cyl=(point, axis))`); painted tanks and cylinders use the
sheet-steel `WB_CylBone`, `WB_CylRed`, `WB_TankBone`, `WB_TankTeal` (VH_Paint's texture streaks on curved faces).
`round2_layout.py` re-applies the layout edits.

## Ward life: gate gabions, water ration court, Node 07 dock (3 October 2026)

Sources and rationale: [art/ward_life_20261003/README.md](../art/ward_life_20261003/README.md). Scene roots **Ward life:
West Gate bastions**, **Ward life: Lattice court water ration**, **Ward life: Node 07 goods dock**, cameras under **Ward
life review cameras** (`cam_wl_*`). Not render-chunk sources: move, add or delete instances in the Scene view.

- Models are prefabs in `Prefabs/WardLife/` (LODGroup, box colliders, fittings). Re-author in Blender
  (`author_life.py -- bastion|waterpoint|dock`), then `WardLifePass.RunBatch --steps build` updates the prefabs in place.
- Placements, decals and cameras come from `layout.py` → `layout.json`; `--steps reinstall` rebuilds the three roots from
  it (hand edits in the scene are lost), `install` refuses when they exist.
- Gabion look: `Art/WardLife/Materials/WL_GabionFill` (Masonry Lit; `_BaseColor` brightens the bake, `_Parallax`),
  `WL_GabionFillWired` (LOD1), `WL_GabionWire` / `WL_GabionWireFresh` (URP Lit, alpha clip 0.5, cull off). Textures from
  `bake_gabion.py`; decal atlas and damp patch from `bake_marks.py`.
- Rollback: `--steps rollback` (deactivates the Ward life roots, re-activates `Ward building: West Gate bastions`), or
  restore `unity/evidence/ward-life/20261003/rollback/before-ward-life.unity`.

## MPFB2 player and the tutorial armour set (2–3 October 2026)

The player colonist is an MPFB2 body built in Blender (`art/tutorial_set_20261002/blender/`, MPFB 2.0.17 as a Blender 5.2
user extension, run headless with `blender_mpfb.sh`). Rebuild chain: `mpfb_build.py -- <tag> <beard>` (phenotype, skin,
eyes, brows, hair, beard, game_engine rig renamed to the game's bone names + fingers, 1.80 m) → `jumpsuit_fit.py -- <body>
<suit> <collarZ>` (the colonist's flight suit refitted, cut, shrink-fitted, skinned before the hidden body is removed) →
`finish_body.py -- <suit> [drop=18]` (limb rest directions matched to the Meshy rig so every clip transfers 1:1, collarbones
dropped 18° first, torso left on MPFB's straight rest; matching the torso too hunched the back, 3 Oct 2026; relaxed finger curl baked into
the rest, glTF materials, one `char1` mesh, idle/walk/run retargeted) → `rebuild_armour.sh` (every piece re-fitted on the
body named by `fitlib.BODY_TAG` and exported skinned at 40 % detail). Copy `out/colonist_mpfb.glb` over
`Art/Imported/Meshy/colonist.glb` (same GUID) and `out/TS_*.glb` into `Art/Armour/TutorialSet/`, then run
`MainCharacterInstall.InstallBatch` (it measures the palm for the weapon grips, and `RifleArmourInstall.Vest` calls
`TutorialSetInstall.Attach`). For armour alone, `TutorialSetInstall.InstallBatch` is enough; `TutorialSetInstall.CaptureBatch`
renders suit / armour / pistol / rifle review shots into `art/tutorial_set_20261002/unity/captures/`. Pieces bind to the
player's own bones by name and are rejected if their bind poses differ from the body's (re-export on the current body).
Item data is re-applied idempotently by `art/tutorial_set_20261002/apply_data.py`. The primer's kit grant
(`BermsTutorial.kitItems`) is empty since 3 Oct 2026: the helmet, arm guards, gloves and leg armour are built through the
Warden Kit orders (see *Scavenger's Arc*). Provenance: `meshy/tutorial-set-20261002/README.md`; the previous Meshy colonist is in its `previous/`.

**Face, hair and first-person hands (3 Oct 2026, `art/player_face_20261003/README.md`).** `finish_body.py` now puts the
Meshy-retextured skin (`art/player_face_20261003/tex/skin_*.png`, painted face/hair/beard) on the MPFB skin mesh and builds
alpha-clipped hair/beard shells from `tex/hair_mask.png` (`art/player_face_20261003/blender/shells.py`) instead of the
MakeHuman cards; `-- m0.25 face=old` rebuilds the old look. Re-run `art/player_face_20261003/blender/make_tex.py` only to
change the texture grade, hair mask or eye tint. Install as before (copy the GLBs, `MainCharacterInstall.InstallBatch`) or
`AthenHill.Editor.PlayerFace20261003.RunBatch --steps install,verify` (adds the `cam_player_face_20261003_*` cameras);
`TutorialSetInstall.Attach` ends with `PlayerFace20261003.FirstPersonHands`: the pistol view model on the player's arms,
weapon-driven (`ViewModelArmsRig` on the view model: arms at a camera-space anchor, `Right arm IK` + the arms' `SupportHandIK`
onto `Shooting grip`/`Support grip` under the pistol; tune `ShoulderAnchor`, `PistolAimDistance`, elbow `poleHint`), finger
grips solved against the weapons into `PlayerHandGrip.pistolRight/Left`, `rifleRight/Left` (empty = the procedural curl),
gloves/arm guards mirrored by `ViewModelArmourMirror`. `--steps hands` re-solves the hands alone; `--steps capture --shots
face|fp|tp` renders review frames to `art/player_face_20261003/unity/captures/`. Rollback: `--steps rollback` (previous GLBs,
authored FP hands v2, procedural curl).
Cost bisection in a dev build: `unity/tools/lookbook.py ... --set "<name prefix>=0"` (NativeQa `setActive`).

### Player shoulder and clothing polish (5 October 2026)

`art/character_polish_20261005/README.md` records the player gait/collar/material pass. `colonist.glb` retains its GUID,
rest rig and bind matrices; its baked walk/run now keep the relaxed shoulder attachment and corrected ground level.
The suit has a lower collar, matte fabric response and a small fitted utility belt (decorative). Existing prefab/scene
references inherit the asset update. Use `CharacterPolish20261005.RunBatch -nographics` for the integration audit;
`--capture -force-glcore` renders the six pose views. The authoring and rollback files are in the dated art directory.
A full `MainCharacterInstall` rebuild is unnecessary for this pass and can overwrite later player setup.

## Showcase programme: combat feel, weather, barks, conversation camera, map, HUD, night (19 November 2026)

Programme record: `art/showcase_20261119/README.md`; native test record: `unity/evidence/showcase/20261119/qa/README.md`.
Each package README lists its files, Inspector values, install steps, native test plan and rollback. All scene and
prefab wiring came from one Editor installer per package (`Assets/AthenHill/Editor/<Name>.RunBatch --steps ...`, each
with a `verify` step). The installers are idempotent, but re-running one resets the values it owns, so tune in the
Inspector afterwards, not before.

| What | Where to edit | Record and installer |
| --- | --- | --- |
| Hit markers, camera shake, low-vitality edge, weak points | `CombatHud` (marker and tick settings), `CameraImpulse` (main camera), `DroidWeakPoint` on each droid prefab, `CombatFx.maxFxLights`; pure rules in `Scripts/Combat/CombatFeel.cs` | `art/showcase_20261119/combat_feel`, `CombatFeelPass20261119` |
| Rifle and droid sounds | `PlayerCombat.weaponSounds`, the `*Variants` arrays on `FeralDroid`; clips in `Audio/ElevenLabs/Combat/` | `combat_audio`, `CombatAudioPass20261119`, `unity/tools/generate_combat_audio_20261119.py` |
| Wind and dust fronts | scene root **Ward weather** › Weather Director (schedule, front look, timings) | `weather`, `WeatherInstall20261119` |
| Barks and captions | one `BarkSet` per speaker in `Data/Barks/`, `BarkDirector` on the GameSession object; text source `art/showcase_20261119/npc_life/barks.json` | `npc_life`, `NpcLifeInstall20261119` (keeps Inspector-edited text unless `--force`) |
| Conversation camera, photo mode | `ConversationCamera` and `PhotoMode` beside `FollowCamera`; the installer step `shot` rewrites the default shot | `showcase_camera`, `ShowcaseCameraInstall20261119` |
| Lower-third dialogue, Adaptive HUD | `CityHud.adaptive` (quiet 6 s, fades), `UI/CityHUD.uxml/.uss`; rules in `unity/DESIGN.md` | `interface` (no installer) |
| World map | places and discovery in `Scripts/Map/`, style in `Resources/WorldMap/WorldMap.uss`; `Resources/WorldMap/WorldMapSurvey.asset` holds the survey picture and anchors, rewritten by the installer's `anchors` and `survey` steps (survey needs graphics; without the asset the map is a schematic) | `world_map`, `WorldMapInstall20261119` |
| Night readability | night frames of `WardDustbowl`, `NightActorLighting` on the lighting clock; values in `night-tune.json` | `art/night_readability_20261119`, `NightReadabilityPass20261119` (`--steps rollback` restores `originals.json`) |

Scripts compile-check without Unity: `python3 unity/tools/compile_check.py` (about 5 s; needs one earlier Unity run).
Native checks: `unity/tools/check_showcase_<package>.py`, run through
`~/.local/state/ward-programme/showcase-20261119/native_check.sh` (private display :5, Unity lock, memory cap).

## Gate names: the +X spawn arches are the East Gate (19 November 2026)

"West Gate" is the -X portal by the market into the Outer Berms (Ossa's post). The two Meshy District gate arches at
the +X spawn are the **East Gate** in everything the player reads: four iron plates reading "— EAST GATE —" cover
the "— WEST GATE —" plaques baked into the Meshy atlas (both faces of both arches; scene root **Gate name plaques**,
mesh/material/textures in `Art/GateNames/`), and the menu tooltips, pause button, controls lists, catalog notes,
Continue summary and the map label (`city:barred_gates`, id kept) say East Gate. Internal names (scene objects,
the `west_gate` landmark, `cam_wga_*`, `WestGateArchesPass`, `Art/WestGate*`) still say West Gate.

| What | Where to edit | Record and installer |
| --- | --- | --- |
| Plaque lettering, plate colour and wear | `art/gate_names_20261119/make_plaques.py` (`GATE_NAME`), then re-run the installer | `art/gate_names_20261119/README.md`, `GateNamesPass20261119` (`--steps install,verify`; `rollback` removes the plates and restores the notes line) |
| Plate placement (2.5 cm proud of the arch faces) | `Plaques` table in `GateNamesPass20261119.cs` (measured by `measure_plaques.py` from the render chunks); do not move them in the Inspector, the installer resets them | same |
| Player-facing text | `UI/StartupMenu.uxml`, `UI/CityHUD.uxml`, `SettingsPanel.cs`, `WardSaveGame.cs`, `WorldMapData.cs`, catalog notes (`NewNote` in the pass) | the README's string table lists every string |

Review cameras: `cam_gn_spawn`, `cam_gn_spawn_b`, `cam_gn_avenue`, `cam_gn_rampart_n`, `cam_gn_rampart_s`, `cam_gn_under_b`.

## Showcase phase 2: light budget, colonist, Berms ground, residents, rifle hands, character arms (19-20 November 2026)

Programme record: `art/showcase_phase2_20261120/README.md`. Each item README lists its files, values, commands, what
was verified and its open defects. All scene wiring comes from one Editor installer per item
(`Assets/AthenHill/Editor/<Name>.RunBatch --steps ...`, each with `verify` and `rollback`). Re-running `install`
resets what the pass owns, so tune its source file (json, script fields or Python) and re-run, not the Inspector.

| What | Where to edit | Record and installer |
| --- | --- | --- |
| Lamps real or pooled at night, Mira's lamps | `art/light_budget_20261120/lb-tune.json` (cap, hysteresis, fade, pool gain/albedo/cap, priorities, merges, Mira); runtime `Scripts/Lighting/LightBudget.cs`, logic `LightBudgetMath.cs`, pool `Shaders/LampPool.shader` | `art/light_budget_20261120/README.md`, `LightBudgetPass20261120` |
| Colonist suit texture, vest, plate carrier, helmet | `art/colonist_back_20261120/make_suit.py` (tables at the top), `edit_suit_mesh.py`, `hair_tex.py`, `blender/fit_piece.py`, `fit_all.sh` (`FACES`); rebuild with `build.sh` | `art/colonist_back_20261120/README.md`, `ColonistBackPass20261120` |
| Outer Berms ground regions, relief, outcrops, kit placement, footsteps | `art/berms_variety_20261120/layout.py`, `masks.py`, `meshes.py`, `material.json` (`_VarStrength` 0 = the V2 look) | `art/berms_variety_20261120/README.md`, `BermsVarietyPass20261120` |
| Residents' routes, work stops, barks | `art/ward_residents_20261120/routes.json`, `barks.json`; `AmbientWalker.stops` in the Inspector; `Data/Barks/barks_resident_*.asset` | `art/ward_residents_20261120/README.md`, `WardResidentsInstall20261120` |
| First-person rifle grips, hip and ADS framing | `public static` fields at the top of `RifleHandsPass20261120.cs` | `art/rifle_hands_20261120/README.md`, `RifleHandsPass20261120` |
| Arm envelope per actor and state, player pistol carry and aim | `art/character_arms_20261120/characters.json` (`profiles.meshy`, `profiles.player`, `characters[]`, `playerWeapon`, `playerGrip`) | `art/character_arms_20261120/README.md`, `CharacterArmsPass20261120` |

Commands go through the phase 2 wrappers (memory caps, one Unity job at a time), for example, with
`P2=~/.local/state/ward-programme/showcase-phase2-20261120`:
`$P2/seq.sh install NAME AthenHill.Editor.<Pass>.RunBatch install,verify`.
Scripts compile-check without Unity: `python3 unity/tools/compile_check.py`.

### Light budget

URP on the Linux OpenGL player draws 32 lights per camera (sun, sky fill and 30 local lights). **Ward light budget**
(`LightBudget`, execution order 2000, after `CityLightCircuit`) keeps the local lights enabled in the rendering camera's
view at or under `hardCap` 28, minus `fadeMargin` 2 for cross-fades. The best-ranked lamps are real; the rest keep
their bulbs and show a pool (`Athen Hill/Lamp Pool`) that cross-fades with the real light over `fadeSeconds` 0.6 s,
with hysteresis ×1.35, a 1 s hold after a promotion and `offscreenKeep` 12. Pools: `poolGain` 0.65,
`cookiePoolScale` 0.4, `shadowedPoolScale` 0.6, `poolRangeScale` 0.85, at most `maxPools` 44 a frame, none under
`minPoolPixels` 6, none beyond 120 m or by day. Ranking priorities: East Gate arch bulkheads 1.5, avenue utility lamps
and hill tree uplights 1.3, the rest 1.

- The budget's `lamps` list holds every clock lamp, static light and salvage marker. Interior lamps, fires, arc
  flashes and combat FX are only counted. After adding lamps to the light clock or the scene, re-run
  `install,verify`, or the new lamp is outside the budget.
- Mira: the `mira` step tilts Basic General's two front pier lamps back onto her (variant B in the README; the
  counter lamps keep their night-facade aim). It is a prefab-instance override in the scene. **Do not re-run
  `NightFacadePass`**: it would undo this re-aim. To dim her, add an `intensityScale`
  (× the recorded original intensity) to the two pier lamp entries under `mira` in `lb-tune.json` and re-run
  `install,mira,verify`.
- Off for a test: `ATHEN_LIGHT_BUDGET=0` (development players), or untick the **Ward light budget** object; in any
  build `LightBudget.Active.enabled = false` hands every lamp back as its owner last set it. Runtime tuning without a
  rebuild: `ATHEN_LB_TUNE=file` (examples in `art/light_budget_20261120/tunes/`).
- Rollback: `--steps rollback` re-enables the 8 merged retrofit lights, restores the keepers and Mira's lamps from
  `originals.json` and removes the two roots (not yet run). Native check: `unity/tools/check_showcase_light_budget.py`.

### Colonist seen from behind

The suit's base colour and normal are synthesised in its own UVs by `make_suit.py` from Cycles bakes and written into
`colonist.glb` by `patch_glb.py`, which swaps embedded images only. `edit_suit_mesh.py` moves vertex positions only
(collar and sleeve rims onto smooth rings, the collar band smoothed; `CB_SMOOTH=0` turns that smoothing off). The
rig, bind matrices, clips and the 3 and 5 October face and polish work stay as they were. The vest, plate carrier and
helmet are re-fitted by `blender/fit_piece.py` and `decimate.py`.

- Rebuild everything in `out/` with `art/colonist_back_20261120/build.sh`, then `install,verify`. `install` copies
  only files whose hashes differ and needs no `MainCharacterInstall`.
- **Do not re-export the armour with `art/tutorial_set_20261002/blender/rebuild_armour.sh`**: it brings back the
  holes, torn borders and arm-driven side flaps. Do not re-run `MainCharacterInstall` or `TutorialSetInstall`.
- Rollback: `--steps rollback` copies the shipped files back from `rollback/` (hashes in `sha256.json`).
- Review cameras: `cam_cb_conv`, `cam_cb_follow`, `cam_cb_back`, `cam_cb_quarter`, `cam_cb_helmet`, `cam_cb_vest`
  (root **Colonist back review cameras**). `cam_cb_conv` reproduces `ConversationFraming.Solve` with the default
  shot; the colonist sits nearer the centre than the 0.27 the shot asks for, which is a camera tuning question.

### Outer Berms ground variety

The 54 expansion tiles use `Art/BermsVariety/Ground/BermsVarietyGround.mat` (*Athen Hill/Berms Ground V3*: V2 plus a
region mask over x −572…−60, z −256…256). Scene root **Outer Berms/Berms variety** holds Earthworks, Dunes, Craters
(generated meshes on the ground material, walkable MeshColliders), Outcrops
(`Art/BermsVariety/Rock/BermsVarietyRock.mat` on a recoloured Poly Haven Cliff Side scan, with a cap and apron on the ground material), Wreckage, Clusters and the
review cameras. `FootstepAudio`'s *Berms variety map* gives sand, gravel or stone on the tiles and relief.

- To change the layout or regions, run the Python chain in order through
  `~/.local/state/ward-programme/heavy.sh uv run --with numpy --with scipy --with pillow --with matplotlib python`:
  `layout.py` → `masks.py` → `meshes.py` (`recolour_rock.py` for the rock map), then `material,install,verify`.
- `install` deletes and rebuilds the root, and `material` overwrites Inspector edits to the V3 material. Do not edit
  the GLB or the root's children by hand. `layout.py`'s clearance table and `verify`'s marker and droid's-eye checks
  keep objects off spawns, loot, landmarks, sites and trails; check `layout-check.json` after a change.
- A/B and rollback: `--steps toggle:off` (root inactive, tiles back on V2, footstep map off), `toggle:on`.
  `uninstall` deletes the root after a rollback. `cost:cam+cam` estimates draws and triangles per view.
- Craters are painted bowls with a raised rim: the walkable ground mesh is locked. After a change to the bowl, re-render
  the world map's survey picture (`WorldMapInstall20261119 --steps survey`, needs graphics).

### Wash scrapyard crane

The scrapyard's floating bridge crane and hall cables are replaced by **Wash scrapyard/Props/Collapsed crane**
(`art/wash_crane_20261122`, `Editor/WashCranePass20261122.cs`). The two old instances are kept inactive. Re-run
`art/wash_crane_20261122/install.sh install` after any `BermsExpansePass` install, which rebuilds the site with them;
`install.sh rollback` restores them.

### Berms cables

The hall cable prop at Southern cache, Fallen Tube pylon, Relay knoll and Post relay is replaced by **Grounded cables**
in each site's Props (`art/berms_cables_20261122`, `Editor/BermsCablesPass20261122.cs`). Re-run that folder's
`install.sh install` after a Berms expansion or next-level install; `install.sh rollback` restores the old props.

### Outer Berms burn zones

Scene root **Outer Berms/Burn zones** (two pockets: the Cinderline and the Bloomworks), review cameras under **Outer
Berms/Burn zones review cameras** (`cam_bz_*`), QA landmarks `bz_*`, plus `Expedition` on the session object and
`BurnInspect` + `BurnHud` on the HUD object. Record: `art/burn_zones_20261122/`.

- `layout.py` is the source of every position, hazard number, salvage node, spawn and rule. After a change run
  `layout.py`, `doc_tables.py` and `apply_data.py`, rebuild any ground-sampled art, then
  `unity/run.sh steps TAG assets,install,verify`. `install` replaces the root, so Inspector edits under it are lost.
- To move a pocket, first run `unity/run.sh steps TAG survey` and `site_search.py`: `layout.py` checks placements
  against that survey of the current scene. An earlier pass's own survey does not show what that pass installed.
- Stakes rules (what a death takes, treatments, field recovery, load) are in `Scripts/BurnZones/BurnRules.cs`, and
  their values are serialized on `Expedition`. Player regeneration is limited through `Health.RegenCeiling`.
- The ground comes from two masks on `BermsVarietyGround.mat` (`_BurnMaskA/B`, `_BurnStrength`).
- A/B and rollback: `--steps toggle:off` (roots, rules, HUD and ground masks off) and `toggle:on`.
- Checks: `unity/tools/check_burn_zones.py` through `unity/native.sh`, `unity/lookbook.sh` and `unity/regress.sh` in
  the art folder.

### Ward residents

Nadje, Pell and Oren are `AmbientWalker` roots under **Ward residents**, with prefabs built by the installer from the
Meshy files in `meshy/ward-residents-20261120/` (`residents_meshy.py`, `prepare_unity.sh`).

- Routes and stops: edit `art/ward_residents_20261120/routes.json`, run `check_routes.py`, then
  `simulate,install,verify` (`install` rebuilds the waypoints under **Ward residents/Routes**). In the Inspector an
  `AmbientWalker`'s Stops list sets each pause (waypoint index, seconds, facing yaw, Talk Clip = the second work
  motion); Ease Distance (0.9 m) and Slow Factor (0.45) shape the approach. Walkers with no stops run the old code path.
  Route speeds are the planted-foot speeds of the walk clips (0.80–0.95 m/s); a faster route makes the feet slide.
- Barks: `barks.json` is the source; takes are generated by `generate_voices.py` and bound to
  `Data/Barks/barks_resident_*.asset` by the `barks` step. `NpcLifeInstall20261119 --steps scene` rebuilds
  `BarkDirector.speakers` from its own list and drops the residents: run this pass's `install` after it.
- Off: deactivate the **Ward residents** root, or `--steps rollback` (root and cameras off, barkers out of the
  director).
- Review cameras: `cam_res_<name>_face`, `_body`, `_beside` follow their resident (`ResidentReviewCamera`), so
  re-issue the view before each capture; the other `cam_res_*` frame a fixed work stop. QA landmarks `res_nadje`,
  `res_pell`, `res_oren`. Native frames: `unity/tools/capture_residents_native.py`.
- Skin: Meshy baked a woven crosshatch into the skin. `art/ward_residents_20261120/tex/deweave.py` (run by
  `apply_deweave.py`) notches it out of the skin texels only and flattens the normal map there; the unfiltered GLBs
  are kept as `meshy/ward-residents-20261120/<key>/rigged_fixed_weave.glb`. Re-run it after any re-import from Meshy,
  then `import,prefab,install,verify`.

### First-person rifle hands

The field rifle's view model is weapon-driven like the pistol's: it sits on `RH weapon mount`, the arms are placed at
the camera-space hip and aim anchors of `ViewModelArmsRig` (`followWeapon` 0.6, `drawFollow` 1.0), and `RH right arm IK`
and the arms' `SupportHandIK` (`twistShare` 0.6) hold `RH shooting grip` and `RH support grip`. Fingers are solved
against the rifle into the arms' `PlayerHandGrip.rifleRight/rifleLeft`.

- Tune with the `public static` fields of `RifleHandsPass20261120` (grip location, palm, hand searches, arms
  configuration, `HipFromAim`/`HipWeapon`/`HipConverge`/`HipCant`, `FollowWeapon`, `TwistShare`, `AimButtBehindEye`)
  and re-run `install,verify`. `install` undoes its previous install from `previous.json` first, so Inspector edits to
  the anchors, poles, `aimOffset`/`aimEuler` or `hipOffset`/`hipEuler` are reset. `HipFromAim = false` keeps the new
  hands with the old hip framing.
- **Before re-running `MainCharacterInstall` or `TutorialSetInstall`** (they call `PlayerFace20261003.FirstPersonHands`,
  whose `Unmount` only knows its own `Weapon mount`), run this pass's `rollback`, then `install` afterwards.
- `--steps rollback` restores the clip-driven rifle and the old pistol mirror. `--steps dump` plus
  `art/rifle_hands_20261120/render_dump.py` (Blender) or `render_soft.py` (CPU) gives review frames without
  graphics-mode Unity. Native frames: `unity/tools/capture_rifle_hands_native.py` (`ATHEN_EXE`, `ATHEN_OUT`).
  `check_rifle_quest.py` asserts each hand within 2 cm of its grip.
- `verify` compares 44 reference values recorded at install (pistol view model, rifle hip, muzzle, held mounts, body
  grips, `PlayerWeaponPose`). When a later pass changes one on purpose, run `--steps rebaseline --keys <key>` (it
  rewrites `reference.json` only and logs old and new values in `rebaseline.txt`); the arms pass's pistol carry
  needed `--keys body.pose`.

### Character arms and pistol hold

Every actor with an `ActorAnimation` carries an `Arm Pose Corrector` (`Scripts/ArmPose/`, LateUpdate order −20, after
the clips sample and before `PlayerWeaponPose`, `PlayerHandGrip` and the look-at). `ArmPoseFingerPass` (added at
runtime, order 20) curls the fingers and, for the player with the pistol raised, places both hands for the
two-handed aim. Five state profiles (idle, walk, run, talk, air) blend by the actor's current clip. The clips
themselves are unchanged.

- Values live in `art/character_arms_20261120/characters.json`: `profiles.meshy` (every NPC, walker, resident and the
  mechanic), `profiles.player`, `characters[]` (regex on the actor key → profile and overrides), `playerWeapon`
  (`PlayerWeaponPose`: `carryPitch` 40, `carryWristShare` 0.8, `carryWristMax` 30) and `playerGrip`. `install` writes
  them into the components and overwrites Inspector edits, so tune the json, or tune in the Inspector and copy back.
- **Adding a character:** put it in the scene with an `ActorAnimation` (legacy Animation or Humanoid Animator) and
  re-run `install,verify`. Bones are found by name (`LeftShoulder/LeftArm/LeftForeArm/LeftHand`,
  `clavicle_l/upperarm_l/lowerarm_l/hand_l`, `mixamorig:` names) or through the Humanoid avatar; it gets
  `profiles.meshy` unless a `characters[]` entry says otherwise. Check it with `survey` and `dump` (read-only).
- Off for one actor: its corrector's `weight` 0. `--steps rollback` removes every corrector and the review cameras
  and restores the `PlayerWeaponPose`/`PlayerHandGrip` values from `player_weapon_original.json` (`verify` then reports
  FAIL, as expected).
- Review without the GPU: `splat_sheets.py` (point splats of the `dump` OBJs). Review cameras `cam_arms_<label>` and
  `cam_arms_talk_<label>`; the riding rigs `Arms review rig [...]` are inactive and switched on by NativeQa `setActive`
  in development builds. Native frames: `unity/tools/capture_character_arms_native.py`.

## Playtest fixes: loadout body maps, eye slot, hotbar reorder, Linn's voice, market barrels (20 November 2026)

Carl's six notes on the phase 2 build (`art/showcase_phase2_20261120/PLAYTEST-NOTES.md`), fixed in
`Builds/batch-p2-notes`. Programme record: `art/showcase_phase2_20261120/README.md`, section "Playtest fixes,
20 November morning". One Editor installer per fix, each with `install`, `verify` and `rollback`, run through the
phase 2 wrappers (`$P2/seq.sh install NAME AthenHill.Editor.<Pass>.RunBatch install,verify`).

| What | Where to edit | Record and installer |
| --- | --- | --- |
| Body-map dots, leaders and boxes (implants, armour) | anchor tables and layout constants in `Scripts/AnatomyLayout.cs`; styles `.anatomy-*` in `UI/CityHUD.uss` | `art/loadout_fix_20261120/README.md`, `LoadoutFixPass20261120` |
| Implant and armour slots (incl. EYE), what fits each | `Resources/CharacterCatalog.asset` (`slots`; each `equipment` entry's `slots`) | same |
| Hotbar strip drag, reorder and clear | `PackPanel.cs` (`BuildHotbarStrip`, `MoveHotbar`, `ClearHotbar`, `HotbarHelp`); drags in `CharacterLoadoutPanel.cs` (`BindHotbarCell`, `DropAt`, `CancelDrag`) | same (code only) |
| Linn's voice | `art/linn_voice_20261120/voice.json` (voice, settings, per-voice spellings), `linn_voice.py` | `art/linn_voice_20261120/README.md`, `LinnVoicePass20261120` |
| Broken barrel colliders at the market | `GateBarrelsPass20261120.cs` (box values); measure with its `heightmaps` step | `art/gate_barrels_20261120/README.md`, `GateBarrelsPass20261120` |

### Body maps, the eye slot and the hotbar

Each body-map slot's dot is an anchor on the figure image `Resources/UI/ImplantBody.png` (1024 × 1536), held in the
two anchor tables (implants, armour) at the top of `Scripts/AnatomyLayout.cs` as pixel x, y plus the side its box goes
on. `AnatomyLayout.Arrange` sizes the figure to the page, puts each dot at image rectangle + anchor × image size,
stacks each column's boxes as near their dots' heights as they fit, and draws the leaders on one overlay element
(`anatomy-leaders`); `CharacterLoadoutPanel.ArrangeAnatomy` re-runs it on every size change.

- **Adding a slot:** add it to `slots` in `Resources/CharacterCatalog.asset` (id, label, section IMPLANTS or ARMOUR),
  then give it an anchor and a side in `AnatomyLayout.cs`, measured on the image. Without an anchor it is spread down
  the spine and `LoadoutFixPass20261120 verify` reports it. Make it fit items through their `equipment` entries'
  `slots` lists. The EYE slot (`implant_eye`) was added by the pass's `install` step; `rollback` removes it (the
  previous list is in `previous/character-slots.json`). Equipment is saved per slot id, so a new slot needs no save
  migration.
- **Changing the figure image:** re-measure every anchor on the new image (`implantAnchors`, `armourAnchors`) and the
  body-part regions `PartRegions` in `Tests/Editor/LoadoutFixTests.cs` (the test checks that each anchor lies
  inside its body part's region). Keep
  `BoxWidth`/`BoxHeight` equal to the `.anatomy-slot` USS rule.
- **Hotbar:** the strip shares the pack's drag, so there is at most one drag label. Dragging a cell 3–0 onto another
  moves or swaps them (`PackPanel.MoveHotbar` → `HotbarModel.Swap`); a focused cell and a number key sends it there;
  right-click, Delete or dragging off the strip clears it; 1 and 2 follow the equipped weapons and refuse drops.
  The order is saved in the save's `hotbar` field (v4).
- The Item Lab export `Data/Crafting/Export/ward-crafting.v1.json` lacks the eye slot until it is regenerated
  (`CraftingDataExporter.Export`).

### Linn's voice

All 13 of Linn's lines are in Seer Morganna (`7NsaqHdLuKNFvEfjpUno`), Carl's pick. The WAVs keep their paths, `.meta`
files and GUIDs; `LinnVoicePass20261120` binds the two housing takes in `Data/npc_linn.asset` and its `verify`
compares each imported length with the mastered WAV.

- **Switching voice:** `python3 art/linn_voice_20261120/linn_voice.py --generate --voice <id>` writes all 13 mastered
  takes (cached voices cost nothing: Empress `MHPwHxLx0nmGIb5Jnbly`, Maria Moody `wGcFBfKz5yUQqhqr0mVy`), then run
  `LinnVoicePass20261120 install,verify` so the clips re-import. Set `default_voice` in `voice.json` to make it stick.
  `linn_voice.py` with no arguments is a dry run; `--stt` transcribes the takes.
- **Why the other generators skip her:** `unity/tools/generate_npc_voices.py` and
  `art/showcase_20261119/npc_life/generate_voices.py` still list Linn in Amelia; each has a one-line guard so a re-run
  of either cannot overwrite her lines. Change her voice only through `linn_voice.py`.
- Spoken spellings (generator only, captions unchanged) are per voice in `voice.json`: "nano-fab", and "Kah-rah-veen"
  for Seer Morganna. `probe_pron.py 'phrase'` tests a spelling for a few credits.
- Rollback to Amelia: `art/linn_voice_20261120/rollback.sh` (the Editor pass, then the audio from `previous/`; not
  exercised).

### Market barrel colliders

The Poly Haven `wooden_barrels_01` set (two whole barrels and a broken one in pieces) is merged into two market
`Goods` meshes: the Karaveen caravan overflow by the truck and the side of the Rations stall. Only the whole barrels
collide: `Caravan stock/COL_barrels` (west barrel) plus `Gate barrels colliders/COL_caravan_barrel_east`, and
`Stall Rations/COL_goods.010` (both small barrels). Staves, lids and barrel halves (at most 0.39 m) have no collider.

- The boxes were measured from the mesh in the saved scene, not from `build_market.py`: the `heightmaps` step writes a
  0.1 m grid of the highest LOD0 vertex and the highest collider top for each place (`heightmaps.json`). The build
  script's coordinates do not match the imported mesh, which is how the 3 October box ended up over the staves. If a
  barrel set moves, move its colliders with it and re-measure.
- `verify` walks the five lines both ways with a CharacterController copied from the player (step offset 0.3 m);
  debris under that height needs no collider, and a 0.3–0.4 m box would stop or pop the player.
- Rollback: `--steps rollback` restores both boxes and transforms from `art/gate_barrels_20261120/record.json` and
  removes the added collider, the cameras and the landmarks (tested). Review cameras `cam_gb_*`; QA landmarks
  `gb_<line>_a/_b`; native check `unity/tools/check_gate_barrels.py`.

## Hero base: the player body (20 November 2026)

The player is a new body: a Rodin 2.5 mesh from a concept sheet, on its own Meshy rig, with a repainted face and the
tutorial armour set re-fitted to it. Record: `art/hero_base_20261120/README.md` (what it is, how it was made, checks,
open defects). It replaces the MPFB2 body described under "MPFB2 player and the tutorial armour set"; the sections on
that body, "Colonist seen from behind" and the player parts of the phase 2 sections describe systems that still run
(installers, grips, view models, arm corrector), but their body-specific recipes (MPFB blends, `fitlib.load_final`,
`art/colonist_back_20261120/build.sh`) no longer produce the installed files.

| What | Where to edit | Rebuild |
| --- | --- | --- |
| Look, build, clothing of the body | `art/hero_base_20261120/concept/p_hero_sheet_v1.txt`, then a new Rodin run (settings in the README) and a new Meshy rig (`rig/hero_rig.py`) | everything below, and the armour re-fit |
| Face, skin and hair colour | repainted views in `face/tight/out_*_v1.png`; projection and tone match in `face/face_project.py` | `face_project.py`, `finish_textures.py`, `build_hero.py` |
| Normal strength on face and skin, skin roughness, the painted-out hem tag | constants in `build/finish_textures.py` | `finish_textures.py`, `build_hero.py` |
| Triangle count, wrist joints, finger roll, hand weights, idle/walk/run in the file | `build/build_hero.py` (`tris=`, `fix_wrist`, the clip section) | `build_hero.py`, `check_hero.py` |
| Armour fit | `art/hero_base_20261120/armour/` (its README lists each piece's script and constants) | the piece's fit script; it must export from the current `build/hero.blend` |
| A new library clip for the player | add the Meshy action id to `CLIPS` in `rig/hero_rig.py` and run it (3 credits), `build/slim_clip.py` it to `Art/CharacterMotion/Source/Player/Player_<name>.glb`, add `<name>` to the clip list that uses it (`CharacterFeelPass.PlayerClips` or `RifleArmourInstall.Clips`) | `install.sh main arms rh rh-base` |
| Finger thickness the grip solvers assume | `PlayerFace20261003.cs` (`SolveFingers`, the hand capsules), `RifleHandsPass20261120.FingerRadius`/`ThumbRadius`; applied by `art/hero_base_20261120/unity/apply.py` | `install.sh rh-rollback main arms rh rh-base` |
| Height in the game | `MainCharacterInstall.Height` (1.8) plus the controller capsule, `FollowCamera` heights and `ConversationCamera.playerHeadHeight` | `install.sh rh-rollback main arms rh rh-base` |

```
B=~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh; H=$PWD/art/hero_base_20261120
$B $H/build/finish_textures.py && $B $H/build/build_hero.py -- tris=80000 && $B $H/build/check_hero.py -- $H/build/out/colonist.glb $H/build/renders
art/hero_base_20261120/unity/install.sh all      # code rh-rollback files main check arms rh rh-base verify
art/hero_base_20261120/unity/install.sh tests
```

Rules that are easy to break:

- **The file contract.** `colonist.glb` must keep: root node `Armature`, mesh `char1`, the 24 game bones plus the 30
  finger bones named `{index,middle,ring,pinky,thumb}_{01,02,03}_{l,r}` (54 joints), fingers that close with a positive
  rotation about local X, one material named `PlayerSkin`, legacy clips `idle`, `walk`, `run`, 40k-90k triangles.
  `build_hero.py` produces this and `check_hero.py` renders a fist to prove the finger roll; `HeroBasePass20261120
  verify` audits the installed result.
- **Armour shares the body's bind poses.** `TutorialSetInstall.Attach` refuses a piece whose bind pose differs from the
  body's by more than 0.01. Export every piece together with the armature from the same `build/hero.blend` that
  produced the installed `colonist.glb`. If `build_hero.py` changes a bone (it did once: the left wrist), re-export
  all seven pieces.
- **Order of the installers.** `RifleHandsPass20261120 rollback` before `MainCharacterInstall`; `CharacterArmsPass20261120
  install` and `RifleHandsPass20261120 install` after it (the corrector and the rifle arms live on objects the main
  install rebuilds). `install.sh` does this. `RifleHandsPass20261120 verify` needs `rebaseline` after any change to the
  body (`install.sh rh-base`).
- **Do not run** `ColonistBackPass20261120 install` or `rollback`, `PlayerFace20261003 --steps rollback`, or
  `art/tutorial_set_20261002/blender/rebuild_*.sh` expecting them to update the player: the first three refuse while
  the hero base is installed (they copy the previous body's files), the scripts build the previous body.
- **The base is dressed.** Shirt, trousers and boots are part of the body mesh and its one texture set. A different
  outfit is a retexture of `build/tex/hero_base.png` or a new generation, not a new mesh layer.
- **Previous body.** `art/hero_base_20261120/unity/install.sh rollback` restores the 21 replaced files from
  `rollback/assets/` and re-runs the installers; then `unity/apply.py --revert`.

## NPC rebuild, starting loadout and Linn's dialogue (22 November 2026)

| Change | Edit | Then |
| --- | --- | --- |
| Starting equipment | `Resources/CharacterCatalog.asset` > `initialEquipment` (no `armour_*` entries) | Edit Mode tests; `art/npc_rebuild_20261122/data/no_starting_armour.py` re-applies it |
| Linn's words | `art/npc_rebuild_20261122/dialogue/linn.py` (at most three choices a node) | `linn.py`, `art/linn_voice_20261120/linn_voice.py --generate`, `linn.py --bind` |
| A colonist's or walker's body | `art/npc_rebuild_20261122` pipeline (README) | `unity/guard.sh unity/install.sh build\|walkers`, then `arms` (saves the scene), then `verify` |
| A broad colonist's arm stance | `art/character_arms_20261120/characters.json` > `characters` (Brann, Torr) | `install.sh arms` |

The October importers of those characters (`WardNpcInstall`, `WardWalkerInstall`, `ImportSalvageDealer`,
`NextLevelEnemiesInstall` brann, `FieldSupplyShopPass` tamsin) would copy the old models back: do not run their import
or prefab steps.
