# Ashfall Terrain Diversity (`terrain-dress`) Results

Updated 7 December 2026. Implements static, deterministic terrain surface relief, grading, rock/landform composition, and desert flora across Ward perimeter yards (Mechanic / East Gate Garage / Works / Freight / Growers / Courts) and the Outer Berms in `unreal/Ashfall/Content/Ashfall/Maps/L_Ward.umap`.

## Architecture & Pipeline

1. **Procedural PBR Texture Generation (`unreal/Ashfall/Tools/generate_terrain_textures.py`):**
   - Pure `numpy` + `zlib` PNG generator producing **18** source textures (`T_TD_*.png`, 6 sets) under `unreal/Ashfall/SourceArt/Environment/TerrainDress/Textures/`:
     - `T_TD_SandstoneRock` (2K albedo, normal, packed ORM)
     - `T_TD_CompactedEarth` (2K albedo, normal, packed ORM)
     - `T_TD_GardenSoil` (1K albedo, normal, packed ORM)
     - `T_TD_WeatheredCurb` (1K albedo, normal, packed ORM)
     - `T_TD_GradedPath` (1K albedo, normal, packed ORM)
     - `T_TD_DesertFoliage` (2K 4-quadrant RGBA botanical atlas, normal, packed ORM)

2. **Static Procedural Meshes (`unreal/Ashfall/Tools/build_terrain_assets.py`):**
   - Headless Blender (`5.2.2 LTS`) script exporting **26** GLB assets (`SM_TD_*.glb`) with `COLOR_0` (`BYTE_COLOR` on `CORNER`, `export_vertex_color="ACTIVE"`) under `unreal/Ashfall/SourceArt/Environment/TerrainDress/`:
     - **Ward Edges (10):** `SM_TD_EarthMound_Wide`, `SM_TD_EarthMound_Long`, `SM_TD_CrackedApronSlab`, `SM_TD_YardDrainTrench`, `SM_TD_CurbStone_Seg`, `SM_TD_GradedPath_Strip`, `SM_TD_FlagstoneCluster`, `SM_TD_GardenTerraceBed`, `SM_TD_IrrigationRunnel`, `SM_TD_RubbleGravelPile`.
     - **Outer Berms Landforms & Rocks (9):** `SM_TD_BermsHill_Broad`, `SM_TD_BermsRidge_Strata`, `SM_TD_BermsMesa_Cap`, `SM_TD_Boulder_Large_A`, `SM_TD_Boulder_Large_B`, `SM_TD_Rock_Med_A`, `SM_TD_Rock_Med_B`, `SM_TD_ScreeCluster`, `SM_TD_WashCobbles`.
     - **Foliage Clusters (7):** `SM_TD_BunchGrass_A`, `SM_TD_BunchGrass_B`, `SM_TD_DesertScrub_A`, `SM_TD_DesertScrub_B`, `SM_TD_AgaveCluster`, `SM_TD_DryThornBush`, `SM_TD_GardenHerbCluster`.

3. **UE 5.9 Editor Integration (`unreal/Ashfall/Content/Python/ashfall/terrain_dress.py` & `run_pass.py`):**
   - Registered as `"terrain-dress"` after `"env-fidelity"` in `run_pass.py`.
   - Builds RVT-aware master material `/Game/Ashfall/Materials/M_WardTerrainDress` with `RVT_WardGround` buried-skirt blending (`VertexColor.r`), `PerInstanceRandom` albedo/roughness variation, and Nanite displacement (`1.6–2.5 cm`), plus 5 opaque `MI_TD_*` instances and 3 foliage instances (`MI_TD_Foliage_*` on `M_WardFoliage` driven by `MPC_Ward.Wind`).
   - Imports/updates all 26 `StaticMesh` assets under `/Game/Ashfall/Ported/TerrainDress/`.
   - Plans deterministic Ward-edge zones (`Karaveen`, `Works`, `Freight`, `Growers`, `Courts`) and 5 Outer Berms biomes (`rocky_ridge`, `dune_swell`, `arroyo_wash`, `roadside_verge`, `burn_fringe`), enforcing vehicle route (`growers_route.json`), East Gate garage bay/driveway, gate portal, building/wall, and NPC walk-node keep-outs.
   - Rebuilds clean `RecastNavMesh` (`BUILDPATHS`) after removing prior `Ashfall.TerrainDress` actors so repeated runs probe pristine ground heights/normals without stale holes beneath prior solids.
   - Enforces a 5-point macro flatness check (`±115 cm` across `850–1050 cm` radius) for large landforms and groups placed instances into `48 m` VSM-safe static `InstancedStaticMeshComponent` cell actors (`Ashfall_TD_<District>_<cx>_<cy>`).

## Final Pass Telemetry (`terrain6` -> `terrain6-nav` -> `terrain6-prune`)

- **`ue_pass.sh terrain-dress terrain6 --rhi` (`rc=0`, `0 errors`):**
  - Candidates: `1,265`; Placed: **`1,011`** across **`83`** cell actors and **`483`** ISM components.
  - Rejected: `no_hit=127`, `out_of_z_band=94`, `too_steep=22`, `unflat_macro=10`, `blocked_actor=1`.
  - **By District:** `OuterBerms=902`, `Karaveen=33`, `Growers=31`, `Freight=22`, `Works=22`, `Courts=1`.
  - **By Cull Tier:** `foliage_tiny=492`, `berms_med_rock=197`, `berms_hero=137`, `foliage_shrub=121`, `ward_ground=53`, `ward_detail=11`.
  - **By Biome:** `rocky_ridge=421`, `dune_swell=155`, `burn_fringe=136`, `arroyo_wash=104`, `roadside_verge=86`, `mechanic_swell=35`, `mechanic_weed=27`, `garden_crop=17`, `mechanic_curated=8`, `mechanic_bank=6`, `garden_path=4`, `garden_terrace=4`, `garden_swell=3`, `garden_runnel=2`, `garden_bank=1`, `garden_edge_herb=1`, `mechanic_track=1`.
  - **By Hero/Landform Mesh:** `SM_TD_BermsHill_Broad=10`, `SM_TD_BermsRidge_Strata=5`, `SM_TD_BermsMesa_Cap=4`, `SM_TD_Boulder_Large_A=61`, `SM_TD_Boulder_Large_B=57`.
- **`ue_pass.sh nav terrain6-nav` (`rc=0`, `0 errors`):** `paths_ok=6`, `projected_ok=16`.
- **`ASHFALL_PRUNE_APPLY=1 ue_pass.sh chaos-and-prune terrain6-prune` (`rc=0`, `0 errors`):** `meshesCleared=45`, `animationsCleared=180`, `nonPersonRefs=0`, `levelSaved=True`.
- **Packaged Player (`ue_package.sh ashfall`):** `rc=0`, `8.4G` at `~/.local/state/ward-programme/unreal-slice/builds/ashfall` (in-place overwrite, zero rollback copies).

## Packaged Native QA Results (`builds/ashfall` on `:5`)

| Suite | Run Tag | Result | Notes / VRAM |
| --- | --- | --- | --- |
| `check_terrain_dress.py` | `terrain-visuals3` | **`14/14` PASS (`rc=0`)** | 9 day/golden-hour captures + 3 grounded real-input walks (`Mechanic 8.66m`, `Growers 10.43m`, `Berms 12.03m`) + `0` log errors; `totalPeak=9179 MiB`, **`vramDelta=5773 MiB`** |
| `check_east_gate_garage.py` | `terrain-garage2` | **`19/19` PASS (`rc=0`)** | Bay 1 Mule rebuild, `25.8 m` test drive, Kess dialogue, Pip hardpoint mount/unmount, lighting; `totalPeak=8872 MiB`, **`vramDelta=5475 MiB`** *(earlier `terrain-garage` run had `18/19` when a wandering NPC triggered Mule proximity braking at `18.0 m`)* |
| `check_vehicles.py` | `terrain-vehicles` | **`44/44` PASS (`rc=0`)** | Includes full `147.2 m` Growers freight haul (`minWheels=4`, `minClearance=0.466 m`, `overlaps=[]`, `minY=0.089 m`) |
| `check_people.py` | `terrain-people` | **`37/37` PASS (`rc=0`)** | All `61` modular NPCs grounded, walking, dialogues verified; `0` log errors |
| `check_berms_world.py` | `terrain-berms` | **`13/13` PASS (`rc=0`)** | All slates, cairns, locked caches, freight points, burn zone ticks verified |
| `measure_world.py` | `terrain-measure` | **`rc=0` PASS** | Desktop baseline `3,399 MiB`, system peak `9,287 MiB`, **game ~`5,888 MiB`** (within `<= 6,144 MiB` RTX 3060 cap); process RAM `4.95–5.00 GB` (`peakUsedPhysicalMB=6183.78 MiB`) |

### Visual Inspection Summary (`terrain-visuals3`)

- **Ward Mechanic / East Gate Garage (`01-mechanic-yard-day`, `02-mechanic-yard-golden`):** Open yard, wash gantry, Bay 1 apron, cracked slabs, and NPC routes are unobstructed and cleanly lit in both daytime and golden hour.
- **Works Edge (`03-works-edge`):** Graded dirt tracks, earth swells, and desert scrub sit flush on the compacted unpaved yard edge.
- **Growers Garden (`04-growers-garden-day`, `05-growers-garden-golden`):** Raised garden terrace beds (`SM_TD_GardenTerraceBed`), herbs, flagstones, and north-margin earth banks sit cleanly on unpaved dirt margins without protruding slit shadows on the central stone plaza.
- **Outer Berms (`06-berms-long-gate` .. `09-berms-ridge-foliage`):** Broad dune hills, stratified ridges/mesas, faceted terracotta boulders, scree/cobble skirts, and desert foliage integrate cleanly into the Berms floor without floating skirts or road/trail obstructions.

### `measure_world.py` Frame-Time Summary (`terrain-measure`, `screenPercentage`: `native100=100`, `default=72.89%`)

| Condition | Hour | Camera | Mean FPS | p50 ms | p95 ms | GPU p50 ms |
| --- | --- | --- | --- | --- | --- | --- |
| `native100` | `13.0` | `cam_gate` | 20.09 | 48.786 | 55.276 | 30.232 |
| `native100` | `13.0` | `cam_avenue` | 28.10 | 34.719 | 42.517 | 34.174 |
| `native100` | `13.0` | `cam_hill` | 26.25 | 37.426 | 42.958 | 36.346 |
| `native100` | `13.0` | `cam_bv_long_gate` | 35.27 | 28.117 | 33.114 | 27.768 |
| `native100` | `13.0` | `cam_bv_scrapper_waystation` | 36.31 | 27.484 | 32.054 | 27.012 |
| `native100` | `13.0` | `cam_nextlevel_reaper_den` | 38.32 | 25.838 | 30.876 | 25.598 |
| `native100` | `20.5` | `cam_gate` | 29.52 | 32.877 | 38.807 | 31.625 |
| `native100` | `20.5` | `cam_avenue` | 25.70 | 37.849 | 43.937 | 37.617 |
| `native100` | `20.5` | `cam_hill` | 23.15 | 42.822 | 47.981 | 39.968 |
| `native100` | `20.5` | `cam_bv_long_gate` | 33.94 | 29.530 | 34.366 | 28.799 |
| `native100` | `20.5` | `cam_bv_scrapper_waystation` | 35.13 | 28.107 | 33.752 | 27.766 |
| `native100` | `20.5` | `cam_nextlevel_reaper_den` | 38.00 | 26.059 | 30.732 | 25.723 |
| `default` | `13.0` | `cam_gate` | 19.92 | 49.230 | 55.564 | 25.637 |
| `default` | `13.0` | `cam_avenue` | 29.10 | 33.701 | 39.254 | 27.195 |
| `default` | `13.0` | `cam_hill` | 26.42 | 37.069 | 42.187 | 29.238 |
| `default` | `13.0` | `cam_bv_long_gate` | 46.98 | 21.096 | 26.186 | 20.631 |
| `default` | `13.0` | `cam_bv_scrapper_waystation` | 47.68 | 20.676 | 26.065 | 20.292 |
| `default` | `13.0` | `cam_nextlevel_reaper_den` | 50.22 | 19.444 | 24.656 | 19.063 |
| `default` | `20.5` | `cam_gate` | 30.96 | 31.536 | 36.981 | 25.165 |
| `default` | `20.5` | `cam_avenue` | 25.80 | 38.272 | 43.837 | 30.649 |
| `default` | `20.5` | `cam_hill` | 23.25 | 42.461 | 48.084 | 32.073 |
| `default` | `20.5` | `cam_bv_long_gate` | 45.17 | 21.873 | 27.057 | 21.486 |
| `default` | `20.5` | `cam_bv_scrapper_waystation` | 45.62 | 21.588 | 26.782 | 21.317 |
| `default` | `20.5` | `cam_nextlevel_reaper_den` | 49.14 | 20.010 | 25.027 | 19.682 |

## Solid Convex Collision Fix & Developer Console (`terrain8`)

Following a trapped-capsule report on `ISM_SM_TD_BermsHill_Broad_col_berms_hero` (`Ashfall.log` showed downward underside triangle normals `Z=-0.99` pinning the player/NPCs inside open-bottom shells configured with `CTF_USE_COMPLEX_AS_SIMPLE`):

1. **Watertight Manifold Meshes & Deeper Skirts (`unreal/Ashfall/Tools/build_terrain_assets.py`):**
   - Closed the bottom underside cap in `make_height_grid_mound()` and `build_cracked_apron_slab()` before recalculating face normals so all 26 exported GLBs are watertight solids.
   - Deepened Berms landform/boulder skirts (`SM_TD_BermsHill_Broad` `-1.80 m`, `SM_TD_BermsRidge_Strata` `-1.60 m`, `SM_TD_BermsMesa_Cap` `-1.60 / -1.40 m`, `SM_TD_Boulder_Large_{A,B}` `-0.90 / -0.70 m`).
2. **Solid Convex Hull Collision & Ward Walk Margins (`unreal/Ashfall/Content/Python/ashfall/terrain_dress.py`):**
   - Replaced `CTF_USE_COMPLEX_AS_SIMPLE` on all 11 `STRUCTURAL_COLLISION_MESHES` with `set_convex_decomposition_collisions(...)` verified via `get_convex_collision_count(...)` + `CTF_USE_DEFAULT` (`convex_hulls`: `SM_TD_BermsHill_Broad=1`, `SM_TD_BermsMesa_Cap=3`, `SM_TD_BermsRidge_Strata=2`, `SM_TD_Boulder_Large_A=3`, `SM_TD_Boulder_Large_B=4`, `SM_TD_GardenTerraceBed=6`, others `1`).
   - Widened Ward wall-bank keep-out clearance (`footprint_radius_cm=340.0`, `allow_near_walk=False`) and Ward swell walk clearance (`footprint_radius_cm=190.0`, `allow_near_walk=False`).
   - Latest `terrain8` -> `terrain8-nav` -> `terrain8-prune` pass (`0` errors): `998/1,282` placed across `83` cell actors and `480` ISM components (`OuterBerms=903`, `Growers=28`, `Karaveen=25`, `Works=25`, `Freight=16`, `Courts=1`; `berms_hero=137`); `terrain8-nav` (`paths_ok=6`, `projected_ok=16`); `terrain8-prune` (`nonPersonRefs=0`, `levelSaved=True`). Repackaged `builds/ashfall` (`rc=0`, `8.4G`).
3. **Developer Console Commands (`F10`):**
   - Registered `god` / `ashfall.god`, `ghost` / `ashfall.ghost`, `walk` / `ashfall.walk`, and `unstuck` / `ashfall.unstuck` in `FAshfallDevConsoleCommands` + `AAshfallCharacter`, with invulnerability guards across `AAshfallCharacter::TakeDamage`, `UAshfallPlayerCombat` (`TakeHit`, `TakeRangedBallisticHit`, `TakeEnvironmentalHit`, starvation/dehydration `Heal`), and `UAshfallBurnSubsystem::Tick`.
   - Ghost mode switches `CharacterMovementComponent` to `MOVE_Flying` with actor collision disabled (`WASD` 3D flight, `Space` up, `Ctrl`/`C` down, `Shift` speed boost); `walk` restores collision and falling/walking; `unstuck` searches NavMesh/static ground rings for the nearest clear non-overlapping spot.
4. **Verification Receipts:**
   - **C++ Automation (`ue_test.sh Ashfall.DevConsole+Ashfall.Player`):** `rc=0 PASS`, `passed=4, succeededWithWarnings=6, failed=0, total=10` (including `Ashfall.DevConsole.GodGhostWalkAndUnstuck`).
   - **Packaged QA (`builds/ashfall` on `:5`):**
     - `check_terrain_dress.py` (`terrain-fix-visuals`): **`16/16` PASS** (`rc=0`, `vramDelta=5995 MiB`), including `12.04 m` unobstructed walk across the Berms hill clip location and zero `AshfallCharacter` stuck events in `game.log`.
     - `check_people.py` (`terrain-fix-people`): **`37/37` PASS** (`rc=0`), zero `SM_TD_*` or movement stuck lines in `game.log`.
     - `check_berms_world.py` (`terrain-fix-berms`): **`13/13` PASS** (`rc=0`).

