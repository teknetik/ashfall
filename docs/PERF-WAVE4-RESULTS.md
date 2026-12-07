# Wave 4 Point 4 — Light & Small-Prop Culling + Performance Results

**Date:** 4 December 2026  
**Scope:** Non-destructive draw-distance culling for local lights and `< 120 cm` small clutter/prop meshes & ISMs on `L_Ward.umap` (`perf_cull.py`), circuit-level draw-distance math & daytime tightening (`AshfallLightCircuit.{h,cpp}`), automation tests (`AshfallPerfCullTests.cpp`), native 1080p / default-scaling FPS + VRAM benchmarking, and World Partition / HLOD next-step trade-offs.

---

## 1. Pre-Culling `L_Ward.umap` Audit (`port8` Baseline vs Editor Audit)

- **Packaged `port8` runtime baseline (`port/evidence/port8-measure-world/`):**
  - `3,271` actors, `8,975` visible mesh instances (`5,679` visible primitive components), `869` visible decals, `370` lights (`339` on at night `20:30` = `338` local + `1` Moon; `8` shadow-casting).
  - `port8` `native100` (1920x1080):
    - `13.0/cam_gate`: `46.46 FPS` (`p50 21.297 ms`, `GPU p50 20.914 ms`)
    - `13.0/cam_avenue`: `39.25 FPS` (`p50 25.313 ms`, `GPU p50 24.952 ms`)
    - `13.0/cam_hill`: `37.63 FPS` (`p50 26.309 ms`, `GPU p50 26.008 ms`)
    - `20.5/cam_gate`: `41.04 FPS` (`p50 24.117 ms`, `GPU p50 23.732 ms`)
    - `20.5/cam_avenue`: `33.13 FPS` (`p50 29.674 ms`, `GPU p50 29.305 ms`)
    - `20.5/cam_hill`: `31.68 FPS` (`p50 31.153 ms`, `GPU p50 30.626 ms`)
  - `port8-bench` `20.5/cam_hill` median across 3 runs: `31.76 FPS` (`30.98 ms` p50, `30.60 ms` GPU, `4,309` draws, `150,943` tris, `5,968` rendered instances of `8,975` visible); `13.0/cam_hill`: `37.24 FPS` (`26.57 ms` p50, `26.22 ms` GPU, `2,739` draws, `50,795` tris, `5,569` rendered instances).
  - `port8` VRAM: `~4,940 MiB` (`measure-world`) / `5,128–5,132 MiB` process peak (`port8-bench`).

- **Level Audit (`ue_pass.sh perf-cull audit3` / `wave4-perf`):**
  - `3,233` level actors, `359` placed local lights (`186` `PointLightComponent`, `173` `SpotLightComponent`; `MaxDrawDistance = 0` unlimited on all placed lights).
  - Distance distribution from `cam_hill` (`[2300, 2700, 1400] cm`): `175` of `357` deduplicated lights were `>= 8,500 cm` away, `71` at `5,500–8,500 cm`, `81` at `2,400–5,500 cm`, and only `30` within `2,400 cm`.
  - `11` local lights had `CastShadows = True` (`5` Avenue utility lamps, `2` West Gate floods, `2` parked Road Hauler low beams `>109 m` from `cam_hill`, `1` Character Preview key light, `1` Steady Hands bench lamp).
  - `1,255` visible `StaticMeshComponent`s and `5,191` visible `InstancedStaticMeshComponent`s (`8,543` ISM instances, averaging `~1.65` instances per ISM component).
  - Size distribution across `9,798` visible mesh instances: `4,236` `< 55 cm`, `2,512` `55–120 cm` (`6,748` total `< 120 cm`, of which `4,475` were non-Nanite), `1,545` `120–300 cm`, `1,505` `>= 300 cm`. All had `DesiredMaxDrawDistance = 0` and `InstanceEndCullDistance = 0`.

---

## 2. Implemented Changes

### Python Level Culling Pass (`unreal/Ashfall/Content/Python/ashfall/perf_cull.py`)
Registered as step `"perf-cull"` in `run_pass.py`, executed via `ue_pass.sh perf-cull wave4-perf` (`rc=0`, `0` errors):
- **Local lights (`359` total):**
  - **Interior (`28` lights):** `MaxDrawDistance = 2400 cm`, `MaxDistanceFadeRange = 600 cm`, `AttenuationRadius` capped `<= 900 cm`, `CastShadows = False`.
  - **Minor street / courtyard / vehicle / Berms (`259` lights):** `MaxDrawDistance = 5500 cm`, `MaxDistanceFadeRange = 1200 cm`, `AttenuationRadius` capped `<= 1200 cm`, `CastShadows = False`.
  - **Major avenue / landmark / flood (`72` lights):** `MaxDrawDistance = 8500 cm`, `MaxDistanceFadeRange = 1500 cm`, `AttenuationRadius` capped `<= 1500 cm`; kept `CastShadows = True` on the `7` hero avenue/West Gate flood lights.
  - Across passes: `53` oversized attenuation radii tuned (`2600–3400 cm -> 1500 cm`, `1400–2000 cm -> 1200 cm`, `1100 cm -> 900 cm`) and `4` minor/preview shadow casters disabled.
- **Small static clutter / debris / prop ISMs (`< 120 cm`):**
  - Tiny clutter (`< 55 cm`): `DesiredMaxDrawDistance = 6000 cm`, ISM `SetCullDistances(5100, 6000)`, plus `CastShadow = False` on `< 40 cm` tiny clutter (`238` components).
  - Small props (`55–120 cm`): `DesiredMaxDrawDistance = 8500 cm`, ISM `SetCullDistances(7225, 8500)`.
  - Total culled: **`4,989` small-prop instances** across **`2,521` ISM components** (`2,563` @ `6000 cm`, `2,426` @ `8500 cm`); **`351`** protected small components (landmarks, signs, lamp fixtures, vehicles, doors, benches, salvage nodes, colliders) preserved unculled.

### C++ Circuit Culling & Tests (`World/AshfallLightCircuit.{h,cpp}`, `Tests/AshfallPerfCullTests.cpp`)
Integrated cleanly via `ue_integrate.sh perf_world_w4`:
- Added pure math helpers on `FAshfallLightCircuitMath`: `EffectiveMaxDrawDistance`, `EffectiveDrawDistanceForStrength`, `DistanceFadeFactor`, `ShouldRenderLightAtDistance`, `ClampAttenuationRadius`.
- Updated `UAshfallLightCircuitComponent`:
  - Preserves authored per-light `MaxDrawDistance` / `MaxDistanceFadeRange` (applying `8500 cm` / `1500 cm` fallback only when `0`).
  - Smoothly tightens practical circuit `MaxDrawDistance` during bright daytime (`Strength = 0.04` -> `40%`, min `1800 cm`) and restores full authored draw distance by dusk/night (`Strength >= 0.5`).
  - Restores authored `MaxDrawDistance` / `MaxDistanceFadeRange` in `RestoreLights()`.
- Added `Tests/AshfallPerfCullTests.cpp` (`Ashfall.Perf.LightDrawDistanceAndFadeMath`, `Ashfall.Perf.LightCircuitPreservesAndScalesDrawDistances`).

---

## 3. Before / After Benchmark Results

Measured on `:5` at `1920x1080` (`wave4-perf-city`, uncooked `-game` build after Wave 4 `sky-lumen`, `hero-look`, `rig`, `niagara`, and `perf-cull` passes):

- **VRAM (`wave4-perf-city`):** desktop baseline `3,402 MiB`, system peak `8,240 MiB`, game about **`4,838 MiB`** (`~4.72 GiB`, well under the `6 GiB` RTX 3060 cap; down from `~4,940–5,132 MiB` in `port8`).
- **Resolved Screen Percentage:** `native100 = 100%`, `default = 72.89%`.

### Native 100% (`1920x1080`) Comparison (`port8` Packaged vs `wave4-perf-city` Uncooked)

| Hour / Camera | `port8` FPS (GPU ms) | `wave4-perf-city` FPS (GPU ms) | Draws (`port8` -> `wave4`) | Tris (`port8` -> `wave4`) | Rendered Instances (`port8` -> `wave4`) |
| --- | --- | --- | --- | --- | --- |
| `13.0 / cam_gate` | `46.46` (`20.91`) | **`45.41`** (`21.37`) | `2,265 -> 2,151` | `17,218 -> 14,151` | `5,502 -> 1,923` (`-65%`) |
| `13.0 / cam_avenue` | `39.25` (`24.95`) | **`35.60`** (`27.55`) | `2,551 -> 2,300` | `48,473 -> 21,256` | `5,483 -> 2,465` (`-55%`) |
| `13.0 / cam_hill` | `37.63` (`26.01`) | **`35.83`** (`27.51`) | `2,739 -> 2,364` | `50,795 -> 27,044` | `5,569 -> 2,276` (`-59%`) |
| `20.5 / cam_gate` | `41.04` (`23.73`) | **`42.04`** (`23.22`) | `1,927 -> 1,704` | `52,261 -> 30,519` | `4,693 -> 1,223` (`-74%`) |
| `20.5 / cam_avenue` | `33.13` (`29.31`) | **`34.31`** (`28.67`) | `4,178 -> 3,184` (`-24%`) | `138,149 -> 77,564` (`-44%`) | `5,986 -> 2,623` (`-56%`) |
| `20.5 / cam_hill` | `31.68` (`30.63`) | **`32.79`** (`30.00`) | `4,309 -> 3,462` (`-20%`) | `150,943 -> 78,080` (`-48%`) | `5,968 -> 2,583` (`-57%`) |

### Default Scaling (`72.89%` TSR -> `1080p`) Comparison

| Hour / Camera | `port8` Default FPS (GPU ms) | `wave4-perf-city` Default FPS (GPU ms) |
| --- | --- | --- |
| `13.0 / cam_gate` | `60.00` (`15.58`) | **`59.32`** (`16.27`) |
| `13.0 / cam_avenue` | `50.53` (`19.21`) | **`49.28`** (`19.67`) |
| `13.0 / cam_hill` | `50.17` (`19.28`) | **`48.08`** (`20.18`) |
| `20.5 / cam_gate` | `54.38` (`17.55`) | **`54.71`** (`17.66`) |
| `20.5 / cam_avenue` | `41.01` (`23.59`) | **`44.26`** (`21.98`, `+3.25 FPS`) |
| `20.5 / cam_hill` | `41.24` (`23.51`) | **`43.50`** (`22.25`, `+2.26 FPS`) |

### Root-Cause Analysis: Why Native 1080p `cam_hill` Remains `< 45 FPS`
1. **Fullscreen-pixel-bound ceiling at `13.0/cam_hill`:** Even at midday (`13.0`, `1` shadow-casting directional light, `2,364` draws, `27k` tris), `13.0/cam_hill` runs at `35.83 FPS` (`27.51 ms` GPU) at `100%` native 1080p, whereas dropping pixel count by `47%` (`default` `72.89%` TSR) drops GPU time by `7.33 ms` (`27.51 -> 20.18 ms`, `48.08 FPS`) with virtually identical draw calls (`2,364` vs `2,327`) and triangles (`27,044` vs `26,518`).
2. **Night overhead nearly halved:** Culling cut `20.5/cam_hill` rendered instances by `57%` (`5,968 -> 2,583`), triangles by `48%` (`150.9k -> 78.1k`), draws by `20%` (`4,309 -> 3,462`), and compressed the day-to-night GPU penalty from **`+4.38 ms`** (`port8`) to **`+2.49 ms`** (`wave4-perf-city`), lifting `default` night `cam_avenue`/`cam_hill` by `+3.25` / `+2.26 FPS`.
3. **Wave 3/4 new GPU features + uncooked `-game`:** Wave 3/4 replaced the zero-cost `SM_SkyDome` with `VolumetricCloud` raymarching + `SkyLight bRealTimeCapture` + `Niagara` + `ControlRig` + SSS skin shaders, adding `~1.5–2.6 ms` to daytime `13.0/cam_hill` / `cam_avenue` (`37.63 -> 35.83 FPS` uncooked). Reaching `45+ FPS` (`<= 22.2 ms`) at native `100%` 1080p on RTX 3060 requires either TSR default scaling (`72.89%`, already `43.5–59.3 FPS`), packaged shipping/development build validation, or reducing fullscreen pass costs (Lumen GI/Reflections quality, VolumetricCloud sample count, VolumetricFog grid, or `5` omni PointLight VSM shadow casters on Avenue utility lamps).

---

## 4. Verification Summary

- `python3 -m unittest discover -s unreal/Ashfall/Tools/tests`: **66 ran, OK** (`1 skipped`).
- `ue_pass.sh perf-cull wave4-perf`: **`rc=0`, `0` errors** (`359` local lights configured, `4,989` small-prop instances culled, `238` `< 40 cm` tiny clutter shadows disabled).
- `ue_pass.sh perf-cull audit-final` (`ASHFALL_PERF_AUDIT_ONLY=1` after `wave4-sky-fix`): **`rc=0`, `0` errors** (`359` local lights and `7` shadow casters @ `8500 cm` preserved intact).
- `ue_test.sh Ashfall.LightCircuit+Ashfall.Perf wave4-perf-tests`: **`rc=0 PASS`** (`6/6` passed: `4` `Ashfall.LightCircuit.*` + `2` `Ashfall.Perf.*`).
- `ue_game.sh wave4-perf-world unreal/Ashfall/Tools/qa/check_world.py`: **`25/25` PASS** on West Gate walkout/run + all 21 Berms/burn-zone/nextlevel `goto` landmark ground checks (`game VRAM ~5,226 MiB` <= `6 GiB`); stopped at line 267 (`collider_cover` hole survey) because `port/export/scene.json` was omitted in the 4 Dec consolidated snapshot (`FileNotFoundError`).
- `ue_game.sh wave4-perf-berms unreal/Ashfall/Tools/qa/check_berms_world.py`: **`rc=0`, `13/13 PASS`**.
- `ue_game.sh wave4-perf-city` (`scratch/measure_hill.py`): **`rc=0`**, measured `cam_gate`, `cam_avenue`, and `cam_hill` at `13.0` & `20.5` (`native100` + `default`), `game VRAM ~4,838 MiB` (`<= 6 GiB`).

---

## 5. Next-Step Architecture: World Partition & HLOD Trade-Offs (Deferred Beyond Wave 4)

Converting monolithic `L_Ward.umap` (`3,233` actors, `5,191` ISM components, `8,543` ISM instances, `359` lights) to **World Partition + HLODs** was intentionally **not** run in Wave 4 because an in-place conversion alters actor/streaming GUIDs and breaks deterministic re-imports (`place_scene.py`, `nav_setup.py`, `look_interiors.py`, `sky_lumen.py`) until those pipelines become World Partition-aware.

| Option | Benefits | Trade-Offs & Risks | Recommended Next Step |
| --- | --- | --- | --- |
| **World Partition (`128 m` cells, `One File Per Actor`)** | Streams out Outer Berms (`~3,200` instances, `108` lights) while inside the Ward; cuts `cam_hill` background draws and memory footprint; enables multi-author level edits via OFPA. | Breaks `ue.remove_imported_actors()` / full-level iteration in `place_scene.py`, `nav_setup.py`, `sky_lumen.py`, `audio_volumes.py`, and `qa_bridge` `sceneStats` (unloaded actors invisible to `TActorIterator`). Requires NavMesh Invokers or `RuntimeGeneration=Dynamic` if Berms nav cells stream out. | Migrate `place_scene.py` to tag Data Layers (`DL_Ward_Core`, `DL_OuterBerms`, `DL_Berms_West`, `DL_Berms_East`) and keep `DataLayer` / `WorldPartition` streaming radii `>= 250 m` around `cam_hill` & West Gate. |
| **HLODs (`Instancing` / `SimplifiedMesh` / `MergedMesh` layers)** | Replaces far district building clusters (`Freight`, `Works`, `Karaveen`, `Berms`) seen from `cam_hill` with single merged/simplified draw calls (`2,364` draws -> `< 800` draws). | Build time (`BuildHLODs` commandlet) + extra cooked disk/VRAM for HLOD textures/meshes (`~150–400 MiB` VRAM risk against the `6 GiB` RTX 3060 cap); Nanite meshes already LOD cleanly in screen space, so merging *non-Nanite* ISM cells (`4,475` instances `< 120 cm` + `1,545` `120–300 cm`) yields the main win. | Start with `HLODLayer_Instancing` for Outer Berms non-Nanite props and `HLODLayer_Merged` (`MaxTextureSize=512`) only for far non-Nanite district blocks, gating VRAM `<= 5.5 GiB`. |
| **Static/Stationary Mesh Merging + ISM Cell Consolidation** | `L_Ward` currently has `5,191` ISM components for `8,543` instances (`1.65` inst/ISM) due to `ISM_CELL_SIZE_M = 64.0` + per-material keys. Increasing `ISM_CELL_SIZE_M` (`128–256 m`) or batching `StaticMeshComponent`s cuts CPU/RHI draw submission overhead with zero World Partition risk. | Slightly coarser frustum culling per ISM cell (mitigated by `InstanceStart/EndCullDistance`). | Low-risk pre-WP win: combine with `CastShadows = False` on minor avenue PointLights (`00, 01, 02, 04`) and `FadeScreenSize` tuning on distant `< 100 cm` decals. |
