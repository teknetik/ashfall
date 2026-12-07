# Ashfall `modern5` Results — Wave 1 UE 5.9 Features & Perimeter Fortification

Date: 2026-12-06  
Packaged Build: `~/.local/state/ward-programme/unreal-slice/builds/modern5` (`8.2G`, `ue_package.sh modern5` `rc=0`)  
Baseline Comparison: [`docs/MODERN4-RESULTS.md`](./MODERN4-RESULTS.md)

## 1. Deliverables Implemented
1. **Debug Coordinate & Object Inspector Overlay (`inspector`):**
   - Added `UAshfallDebugInspectorWidget` (`AshfallDebugInspectorWidget.{h,cpp}`) and `IInputProcessor` bindings in `AshfallUiSubsystem.{h,cpp}`: `F8` toggles overlay in Play & Photo Mode, `Shift+F8` dumps a structured JSON snapshot to `Saved/Inspector/inspect-*.json`, and `DEVELOPER` (`F9`) exposes toggle/distance/snapshot controls at the top of `AshfallSystemWidget`.
   - Displays FPS/frame/GPU ms, district/clock/weather, camera UE pos/rot + FOV, player UE cm + Unity m coords, and center-screen `ECC_Visibility` target inspection (actor, component, mesh, ISM index, materials, transform/bounds, hit pos/dist/PhysMat, tags).
2. **Perimeter Wall Survey & Gap Closure (`wall-survey`):**
   - Authored [`docs/WALL-SURVEY.md`](./WALL-SURVEY.md) and `Content/Python/ashfall/wall_fortify.py`.
   - Scanned `10,887` candidate segments across `L_Ward.umap` (`138` outer perimeter, `1,003` internal expansion untouched, `1,298` outer berms basin ignored, `133` intentional gate/checkpoint/`NavLink`/road openings preserved).
   - Closed `19` unintended outer perimeter gaps with `71` modular masonry `Ashfall.PerimeterPatch` bays (`Works`: `23`, `Freight`: `18`, `Growers`: `18`, `Karaveen`: `12`) matching Ward masonry mesh/materials and rebuilt Recast NavMesh (`modern5-nav`, `0` errors).
3. **Environment Fidelity: Nanite Displacement & RVT Seam Blending (`env-fidelity`):**
   - Configured `RVT_WardGround` (`42.79 MiB` estimated pool, `201` writer primitives) and Nanite tessellation/displacement (`DefaultEngine.ini`: `r.VirtualTextures=True`, `r.Nanite.AllowTessellation=1`, `r.VT.PoolSizeScale=0.5`, `r.Nanite.Tessellation.MaxPixelsPerEdge=4`).
   - Wired RVT output + Nanite displacement on `M_WardTerrain` (`3.50 cm`) and `M_WardBermsGround` (`3.50 cm`), plus RVT sampler `0..45 cm` ground-seam blending + Nanite displacement on `M_WardPaving` (`2.80 cm`) and `M_WardMasonry` (`2.50 cm`).
4. **Living City: Smart Objects & Wind-Reactive Cloth (`living-city`):**
   - Enabled `SmartObjects` plugin (`Ashfall.uproject`), built `UAshfallSmartSlotBridge` + `AAshfallSmartSlotActor` integrated with `AAshfallPerson` idle pauses, and placed `28` Smart Object slots (`12` `MarketBrowse`, `12` `RailingLean`, `3` `AwningShelter`, `1` `CookfireWarm` across `Core`, `Karaveen`, `Works`).
   - Compiled `M_WardClothWind` and `M_WardClothWind_Masked` (`0` errors under `--rhi`) driven by `MPC_Ward.Wind` and converted `98` awning/banner/cloth component slots (`31` `Cloth/*_ClothWind` instances).
5. **Chaos Collapse Debris, Droid Physical Hits & Legacy Shell Audit (`chaos-prune`):**
   - Added `FAshfallChaosCollapseHelper` wired into `AAshfallBurnSubsystem::Collapse()` and `UAshfallPhysicalHitComponent` wired into `AAshfallDroid::Shove()` and `OnDamaged()`.
   - Ran AssetRegistry audit (`pass-modern5-chaos`, `legacy-character-prune-audit.json`): `35` ported character folders checked (`0` safe-to-never-cook yet; `31` fallback-only, `4` still directly referenced; `DefaultGame.ini` left untouched).

## 2. Automated Passes & Unit Tests
| Check / Pass | Result | Notes |
| --- | --- | --- |
| `ue_pass.sh wall-fortify modern5-walls` | `rc=0` (`0` errors) | `71` `WallPatch_*` bays spawned & saved |
| `ue_pass.sh nav modern5-nav` | `rc=0` (`0` errors) | Recast NavMesh rebuilt cleanly |
| `ue_pass.sh env-fidelity modern5-env-rhi --rhi` | `rc=0` (`0` errors) | All 4 masters compiled & saved |
| `ue_pass.sh living-city modern5-living` | `rc=0` (`0` errors) | `28` slots, `98` cloth slots, masters RHI-verified |
| `ue_pass.sh chaos-and-prune modern5-chaos` | `rc=0` (`0` errors) | Runtime Chaos collapse chunks active |
| `python3 -m unittest discover -s unreal/Ashfall/Tools/tests` | `105` run (`OK`, `1` pre-existing skip) | Covered wall, env, living-city, chaos, MM |
| `ue_test.sh ... modern5-tests` + `modern5-tests2` | `176/176` PASS (`0` fail) | Includes `DebugInspector`, `LivingCity`, `Chaos` (`10/10`) |

## 3. Packaged QA & Whole-World Benchmark (`builds/modern5`)
| QA Check | Result | Output Folder |
| --- | --- | --- |
| `check_startup.py` (`modern5-start1`) | `1/1 PASS` (`rc=0`) | `native/modern5-start1` |
| `check_people.py` (`modern5-people`) | `37/37 PASS` (`0` log errors) | `native/modern5-people` |
| `check_slice_loop.py` (`modern5-slice_loop`) | `53/53 PASS` (`0` tick cycle warnings) | `native/modern5-slice_loop` |
| `check_vehicles.py` (`modern5-vehicles`) | `44/44 PASS` | `native/modern5-vehicles` |
| `check_interact.py` (`modern5-interact`) | `58/58 PASS` | `native/modern5-interact` |
| `check_combat.py` (`modern5-combat`) | `29/29 PASS` | `native/modern5-combat` |
| `check_interface.py` (`modern5-interface`) | `60/60 PASS` | `native/modern5-interface` |
| `check_anchor.py` (`modern5-anchor`) | `72/72 PASS` | `native/modern5-anchor` |
| `check_berms_world.py` (`modern5-berms`) | `13/13 PASS` | `native/modern5-berms` |
| `check_debug_inspector.py` (`modern5-inspector`) | `3/3 PASS` (`F8` + `Shift+F8` JSON) | `native/modern5-inspector` |
| `measure_world.py` (`modern5-measure-world`) | `rc=0` | `native/modern5-measure-world` |

- **VRAM & Memory (`modern5-measure-world`):**
  - Desktop baseline `3,464 MiB`, system peak `8,998 MiB`, **game VRAM peak `~5,534 MiB`** (`<= 6,144 MiB` target, improved over `modern4` `~5,742 MiB`).
  - Process RAM RSS: `4.43–4.46 GB`.
- **FPS (`default` `72.89%` scaling vs `native100`):**
  - `cam_gate` (13:00): **`40.64 FPS`** (`default`) / `33.87 FPS` (`native100`)
  - `cam_avenue` (13:00): **`36.66 FPS`** (`default`) / `29.52 FPS` (`native100`)
  - `cam_hill` (13:00): **`34.78 FPS`** (`default`) / `27.57 FPS` (`native100`)
  - `cam_bv_long_gate` (13:00): **`44.78 FPS`** (`default`) / `34.31 FPS` (`native100`)
  - `cam_bv_scrapper_waystation` (13:00): **`47.48 FPS`** (`default`) / `36.20 FPS` (`native100`)
  - `cam_nextlevel_reaper_den` (13:00): **`50.52 FPS`** (`default`) / `37.45 FPS` (`native100`)
