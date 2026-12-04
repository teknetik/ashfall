# Look pass notes (Unreal slice, 1 December 2026)

Area: materials and lighting of the slice route (`unreal/Ashfall/Content/Python/ashfall/look*.py`, the masters built by
`build_materials.py`, the `look` and `capture` steps). Evidence: `unreal/evidence/slice/20261201/look/`.

## What exists now

| Defect (first import) | Cause found | Fix |
| --- | --- | --- |
| White sheets at wall feet, steps, gate apron | 811 decals use `WardDecal`/`WFD_Decal` shader graphs whose map is in `Base_Map`; the exporter's `pbr` block only reads URP names, so every decal had no texture and drew opaque white | `M_WardDecal` rebuilt; `look.raw_texture_keys` imports `Base_Map`, `scene.material_parameters` binds it; Unity UV orientation, atlas cell (`uvScale/uvBias` -> 43 variant instances under `Ported/Materials/Decals`), angle fade (surface normal from depth derivatives vs the projection axis) and `fadeFactor` (`DecalColor` = axis xyz + fade) |
| Snow-white mountains | `SandstoneBasinV3` (`Ward Desert Terrain V2`) has no pbr textures; the standard graph drew white | `M_WardTerrain`: re-authored layer masks (slope/noise rock, hollows sand, scree), triplanar two-scale sandstone, close-range cracks detail and normal, folded strata with seams and ledges, desert-varnish streaks, macro variation, sky-access AO from vertex G, relief from height derivatives. Not ported: the Berms ground texture arrays (scree/sand use their tuned mean colours), ripples, micro grit, the in-shader haze |
| Masonry grey-green / black in shade | mostly lighting (preview sun from behind, see below); the masters also ignored the masonry wear | `M_WardMasonry`: broad dust stains, base dirt, per-block tint/occlusion from vertex colour, runoff/deposit streaks (`_StreakMap`, UV1.x), rust (UV2.x), worn and gritty arrises (UV1.y), top dust. `M_WardWeathered`: stains and base dirt. Not ported: pitting, shrapnel scars, cracks |
| Paving | `Ward Paving Lit` is world-mapped; the standard graph used mesh UVs x 30/22.5 | `M_WardPaving`: 4 m flags world-mapped with shuffled/shifted courses, per-flag tone, sanded joints and far-joint lift, macro tone, dust in the joints, wear stains, 1 m grain normal, world-space normal |
| Flat dark canopies | foliage on the standard masked graph, one-sided lighting | `M_WardFoliage`: masked two-sided, Two Sided Foliage shading, subsurface = albedo x `_WardTranslucency` x 2, desaturation, small wind sway from `MPC_Ward.Wind` (world position offset). Bark and trunks (opaque in Unity) moved back to the opaque standard master |
| Windows | `Ward Window Interior` (interior mapping) on the standard graph | `M_WardWindow`: dark glass, room cells hashed from world position on `_RoomSize/_RoomOffset/_RoomSeed`, lit fraction and warm/neutral/cool lamp choice, lowered blinds, dim interiors by day and lit rooms at night (`MPC_Ward.LampStrength`). No parallax interior |

Unknowns settled:
- Normal map green: flipping on import is right (theory: glTF/Unity V runs opposite to Unreal's, so the bitangent flips;
  Epic's own glTF translator also sets `bFlipGreenChannel`). Custom-node code that samples normal maps by world
  coordinates negates green again to get Unity's convention.
- UV V: `UVTransform = (su, sv, ou, 1 - sv - ov)` is right (East Gate lettering and posters read correctly).
- Decal projection: Unreal decals sample `DecalUVs = (local Z, local Y)`; with the importer's facing offset local Y is
  Unity +X (width) and local Z Unity +Y (height), so Unity UV = (DecalUVs.y, DecalUVs.x), sampled at V' = 1 - V. The
  box is symmetric, so the projection sign does not matter for coverage. `DecalFlipU` (0) is left as a switch.

## Lighting

The darkness of the first-import captures was mostly the editor preview sun (pitch -50, yaw 35) lighting the far
side of the buildings; with the game's day cycle at 13:00 the sun comes from the Unity key (38/140 -> 13:00 slerp,
Unreal rotator about (-35.8, -125.3)) and the masonry reads as sunlit sandstone.

Lighting is tuned in the game world (`ue_game.sh` + `look/tools/game_lookbook.py`: view, timeSet, timePause, capture
through the QA mailbox). The editor `capture` step can also light the world per hour (it mirrors ApplyFrame and the
light circuit in Python, `look.day_cycle_lighting`), used before the game world existed.

Units decision (`look.DAY_CYCLE_TUNING`, applied to the level's AAshfallDayCycle by the `look` step and by `place`):
URP diffuse is albedo x intensity x NdotL, Unreal's is albedo / pi x lux x NdotL, so with exposure calibrated to 1
(`AEM_Manual`, physical camera off, the look volume) the sun and moon are pi lux per Unity unit and Unity's
postExposure stays the exposure bias the day cycle already drives. No C++ change was needed.

| Setting | Value | Why |
| --- | --- | --- |
| SunLuxPerUnityUnit / MoonLuxPerUnityUnit | pi / pi | unit match above (C++ first guesses 6 / 0.6 with auto exposure) |
| SkyLightPeakIntensity | 1.8 | shade and the Basic General booth were near black at 1 |
| SkyLuminanceScale | 1.6 | sky read dull grey-teal against Unity's deep blue |
| Look volume | AEM_Manual, no physical camera, bloom 0.35, saturation 0.86 | Unity is less saturated than Unreal's filmic curve |
| SkyAtmosphere | Mie scale 0.008, warm Mie (1, .8, .6), anisotropy .75 | dusty warm horizon and haze on the far ridges |
| Moon | not an atmosphere light | a moonlit Earth sky turned 20:30 bright blue; Unity's night sky is near black |

## Iteration log

1. look1/look2 (headless): masters and 647 instances rebuilt, 27 raw-slot textures imported, 811 decals re-materialled
   (806 with atlas or angle-fade variants, 43 variant instances).
2. lookcap1 (editor capture): frames came out before shaders compiled; `capture` now waits with
   `AutomationLibrary.finish_loading_before_screenshot` after the first renders of each view.
3. lookcap2 (materials + capture with RHI): custom-node compile errors (vector parameters enter custom nodes as
   float3 unless the RGBA pin is linked; vector ternaries need `select`; vertex colour has no RGBA pin, read
   `Parameters.VertexColor`). Fixed. The run was then killed by the watchdog at 16 GB: saving 647 instances under a
   real RHI renders thumbnails and compiles every permutation. Rule: run `materials` headless, capture separately.
4. look-g1 (game world, 13:00 and 20:30, five cameras): white sheets gone, mountains read as layered sandstone,
   masonry and paving warm and close to Unity in sun. Remaining: Unreal more saturated and orange; sky grey-teal and
   too dull; shade under the booth and inside it near black (Unity lights it with interior lamps and a bright
   ambient); birches green where Unity's are autumn yellow; Mira and the player untextured (character materials were
   never saved, see below); 20:30 sky bright blue from the moon; far ridges less hazy than Unity.
5. look3: canopy season/jitter/dryness/crown-AO from vertex colour and `_WardSeasonMap`; characters re-imported with
   their glTF materials saved; Nanite rules (below); tuning row above.

6. look4/look-g3: fog cut off at 2 km (sky dome no longer fogged), Mie back to 0.005, moon an atmosphere light again
   with cloud scattering x0.25 and 2.4 lux per Unity unit, sky light 2.4, lamps x0.7 (`units.SCENE_LIGHT_SCALE`,
   re-placed). Night sky is now navy with a moon instead of bright blue (g2) or black (g3 attempt).

## Scores (look-g3 against Unity R17, AGENTS.md section 7, 0-5; strict)

Sheets: `unreal/evidence/slice/20261201/look/sheets-g3/<camera>-<HHMM>.jpg` (Unity left with its HUD, Unreal right).

| View | Comp/silhouette | Scale | Material detail | Lighting/depth | Density/story | Character | UI | Main remaining defects |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cam_gate 13:00 | 4 | 4 | 4 | 3 | 3 | - | 2 | shade sail near white (Unity tan-grey); sky paler, no cirrus; far ridges slightly too crisp |
| cam_avenue 13:00 | 4 | 4 | 3 | 3 | 2 | - | 2 | sky grey-blue and cumulus vs Unity deep blue cirrus; no walkers/residents; shade a touch dark |
| cam_hill 13:00 | 4 | 4 | 3 | 3 | 2 | - | 2 | mountains more saturated and less hazy than Unity; birch season reads but lighter |
| cam_lb_mira 13:00 | 3 | 4 | 3 | 2 | 3 | 2 | 2 | booth interior far too dark (Unity's interior ambient/lamps not reproduced); skin flat (glTF default material) |
| cam_gn_spawn 13:00 | 4 | 4 | 4 | 3 | - | - | 2 | sky colour dull; lettering and masonry match |
| cam_avenue 20:30 | 3 | 4 | 3 | 3 | 2 | - | 2 | no stars; foreground warmer/orange than Unity's moonlit grey; lamp pools close |
| cam_night_avenue_west 20:30 | 3 | 4 | 3 | 2 | 2 | - | 2 | ground orange where Unity is moonlit blue-grey; Lumen atlas message on screen |
| cam_audit_basic_general_front 20:30 | 4 | 4 | 3 | 3 | 3 | 3 | 2 | BASIC GENERAL sign unlit (Unity's glows yellow); booth light good |

UI scores 2: the Unreal HUD is the slice's minimal one, not the Ashfall interface. No view meets the reference target;
none should be called parity.

## Not done / limits

- Art that needs real re-authoring, not settings: Unity's sky shaders (cirrus streaks, stars, moon disk) are replaced by
  SkyAtmosphere + volumetric clouds; window interiors are hashed emissive rooms without parallax; masonry pits,
  shrapnel scars and cracks; the Berms ground arrays (scree/sand detail) on the basin; terrain in-shader haze (Unreal
  fog does the haze); shade-sail canvas transmission; lit signs (Basic General sign stays dark at night - its
  emissive path was not traced); character skin shading (glTF default, no subsurface).
- Settings still off: booth/porch interiors at noon (Unity's InteriorLighting ambient and rendering-layer lamps have
  no Unreal equivalent here; Lumen under a roof is darker), night foreground warmth (Unity's light budget dims far
  lamps; the moon reads weaker), overall saturation and haze on the far ridges.
- Lighting was tuned in the game world (uncooked `-game`, real AAshfallDayCycle, `timeSet`/`timePause`), at 13:00
  and 20:30 only; no other hours, no motion/temporal review, no frame-time measurement of the new masters.
- Decal angle fade, wind sway and canopy vertex data compile and render but were not inspected close up.
 (game-run findings)

- **Lock leak** in `look/tools/unity_reference.sh` (qa_display.sh started with fds 7/8 open): fixed with `7>&- 8>&-`
  as in `ue_game.sh`. At 19:52 no process held `unity.lock` or `blender-1.lock` outside a running job.
- **VSM "Non-Nanite Marking Job Queue overflow"**: the queue is a fixed groupshared array in
  `VirtualShadowMapBuildPerPageDrawCommands.usf` (no cvar). Cause: large low-poly opaque meshes below the 2,000-triangle
  Nanite threshold (25 basin tiles, court and terrace floors) drawn as non-Nanite instances across big shadow areas.
  `scene.nanite_decision` now gives Nanite to opaque meshes of 15 m or more whatever their triangle count, and
  `look_apply.apply_nanite` switched 58 existing slice meshes on. The message did not appear in the game captures after
  that (look-g2, look-g3). `r.Shadow.Virtual.AllowScreenOverflowMessages=0` would only hide it; not requested.
- **Translucent materials on Nanite meshes**: any `blend` material now keeps a mesh non-Nanite; 14 slice meshes switched
  off (the brief's count of 7 was materials; they sit on 14 meshes).
- **Grey player, pale Mira**: `import_characters` left the glTF materials and textures Interchange made in `_import`
  unsaved, so the skeletal meshes fell back to the default material after reload. It now saves everything left in the
  staging folder (4 assets per character); Mira renders with her texture in look-g2/g3. Skin shading is the glTF
  default lit material (no subsurface); Mira still reads a little flat and darker than Unity's, partly the darker booth.

## Requests (Config, owned by the core area)

- `r.LumenScene.SurfaceCache.AtlasSize` 2048 -> 4096: development builds print "Lumen surface cache atlas
  oversubscribed by 10%" over the hill-tree and night-avenue views (look-g2 `cam_hero`, `cam_night_avenue_west`). Costs
  about 4x the atlas memory (estimate, not measured; the game used 4.2-4.5 GB). If VRAM does not allow it,
  `r.Lumen.SurfaceCache...` overflow messages could be hidden for captures instead.

## Not done / limits
