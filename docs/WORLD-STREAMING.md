# Ashfall World Streaming, Device Profiles & Partition Readiness

Covers GPU device profile configuration (`DefaultDeviceProfiles.ini`), non-destructive Outer Berms distance/shadow culling (`world_streaming.py`), and World Partition + HLOD readiness auditing on `L_Ward.umap`.

---

## 1. GPU Device Profiles (`DefaultDeviceProfiles.ini`)

File: [`unreal/Ashfall/Config/DefaultDeviceProfiles.ini`](../unreal/Ashfall/Config/DefaultDeviceProfiles.ini)

### 1.1 Dawn 12 GB RTX 3060 Envelope (`<= 6,144 MiB`)

- `modern5` baseline (`native/modern5-measure-world`, [`docs/MODERN5-RESULTS.md`](./MODERN5-RESULTS.md)) measured **~5,534 MiB** game VRAM peak (`8,998 MiB` total system VRAM over `3,464 MiB` desktop baseline) on Dawn's 12 GB RTX 3060.
- [`unreal/Ashfall/Config/DefaultEngine.ini`](../unreal/Ashfall/Config/DefaultEngine.ini) `[ConsoleVariables]` retains the hard 12 GB VRAM guardrails (`r.Streaming.PoolSize=1200`, `r.Streaming.LimitPoolSizeToVRAM=1`, `r.Nanite.Streaming.StreamingPoolSize=256`, `r.LumenScene.SurfaceCache.AtlasSize=4096`, `r.Shadow.Virtual.MaxPhysicalPages=2048`, `r.VT.PoolSizeScale=0.5`, `r.Nanite.Tessellation.MaxPixelsPerEdge=4`).
- `DefaultDeviceProfiles.ini` configures:
  - **`[Linux DeviceProfile]`** (default runtime profile selected by UE 5.9 `FLinuxDeviceProfileSelectorModule`): mirrors the 12 GB safe envelope (`r.Streaming.PoolSize=1200`, `r.Nanite.Streaming.StreamingPoolSize=256`, `r.LumenScene.SurfaceCache.AtlasSize=4096`, `r.Shadow.Virtual.MaxPhysicalPages=2048`, `r.VT.PoolSizeScale=0.5`, `r.SkeletalMeshLODBias=1`, `r.ViewDistanceScale=0.85`, `r.Lumen.HardwareRayTracing=0`, `r.MegaLights.Allowed=0`, `r.MaxAnisotropy=8`).
  - **`[Linux_12GB DeviceProfile]`** (`BaseProfileName=Linux`): explicit 12 GB RTX 3060 profile selectable via `-dp=Linux_12GB`.
  - **`[Linux_HighVRAM DeviceProfile]`** (`BaseProfileName=Linux`): opt-in preset for 16 GB+ / 24–32 GB GPUs (RTX 4080 / 4090 / 5090), matching the `@Cine` scalability tiers in [`unreal/Ashfall/Config/DefaultScalability.ini`](../unreal/Ashfall/Config/DefaultScalability.ini) (`r.Streaming.PoolSize=4000`, `r.Nanite.Streaming.StreamingPoolSize=512`, `r.LumenScene.SurfaceCache.AtlasSize=8192`, `r.Shadow.Virtual.MaxPhysicalPages=4096`, `r.VT.PoolSizeScale=1.0`, `r.Nanite.Tessellation.MaxPixelsPerEdge=2`, `r.SkeletalMeshLODBias=0`, `r.ViewDistanceScale=1.0`, `r.Lumen.HardwareRayTracing=1`, `r.MegaLights.Allowed=1`, `r.MaxAnisotropy=16`).

### 1.2 Opting Into `@Cine` / `Linux_HighVRAM` on 16 GB+ Cards

In UE 5.9 (`Engine/Source/Runtime/Core/Public/HAL/IConsoleManager.h`), CVar priority order is:

```text
ECVF_SetByScalability (0x02000000)
  < ECVF_SetByDeviceProfile (0x07000000)
  < ECVF_SetByConsoleVariablesIni (0x0A000000)   <-- DefaultEngine.ini [ConsoleVariables]
  < ECVF_SetByCommandline (0x0D000000)
```

Because `DefaultEngine.ini` `[ConsoleVariables]` keeps Dawn's 12 GB caps at `ECVF_SetByConsoleVariablesIni`, automated QA and default launches on 12 GB cards cannot accidentally exceed `~6 GiB`. To opt into `Linux_HighVRAM` + `@Cine` on a 16 GB+ / 24–32 GB GPU:

1. Pass `-dp=Linux_HighVRAM` together with command-line CVar overrides (which run at `ECVF_SetByCommandline`, overriding `[ConsoleVariables]`), e.g.:
   ```bash
   ./Ashfall.sh -dp=Linux_HighVRAM -ExecCmds="sg.TextureQuality 4,sg.ShadowQuality 4,sg.ViewDistanceQuality 4,sg.GlobalIlluminationQuality 4" -r.Streaming.PoolSize=4000 -r.Nanite.Streaming.StreamingPoolSize=512 -r.LumenScene.SurfaceCache.AtlasSize=8192 -r.Shadow.Virtual.MaxPhysicalPages=4096
   ```
2. Or, in a dedicated high-VRAM shipping/workstation `Engine.ini` override, remove the dev-only `[ConsoleVariables]` pool caps so `Linux_HighVRAM` and `@Cine` (`sg.*=4`) take effect automatically via `ECVF_SetByDeviceProfile` / `ECVF_SetByScalability`.

---

## 2. Outer Berms Distance & Shadow Culling (`world_streaming.py`)

Module: [`unreal/Ashfall/Content/Python/ashfall/world_streaming.py`](../unreal/Ashfall/Content/Python/ashfall/world_streaming.py)

Designed to complement [`perf_cull.py`](../unreal/Ashfall/Content/Python/ashfall/perf_cull.py), [`world_optimize.py`](../unreal/Ashfall/Content/Python/ashfall/world_optimize.py), and [`wall_fortify.py`](../unreal/Ashfall/Content/Python/ashfall/wall_fortify.py) without undoing tighter existing limits:

### 2.1 Outer Berms Small Scatter Props (`bounds <= 250 cm`)

- **Scope:** Only plain `Actor` / `StaticMeshActor` components whose world centroid lies in `OuterBerms` and strictly **outside** `INNER_WARD_ENVELOPE_CM` (`X in [-14500, +6050] cm`, `Y in [-8700, +7300] cm`) and outside the `30 m` West Gate / East Gate safety zones.
- **Per-category culling tiers** (sets `DesiredMaxDrawDistance` / `LDMaxDrawDistance`, `CachedMaxDrawDistance`, and per-instance ISM `set_cull_distances(0.85 * dist, dist)`):
  - `outer_berms_tiny_scatter` (`<= 55 cm`): `5,500 cm` (`55 m`), `CastShadow = False`, `AffectDistanceFieldLighting = False`
  - `outer_berms_small_scatter` (`55..120 cm`): `8,000 cm` (`80 m`), `AffectDistanceFieldLighting = False`
  - `outer_berms_medium_scatter` (`120..250 cm`): `12,000 cm` (`120 m`)
- **Non-destructive guard:** If a component already has a tighter non-zero cull distance (e.g., from `perf_cull.py`), the tighter value is preserved (`min(existing, target)`). Unsplit `> 128 m` multi-zone ISM containers are skipped from component-level culling.

### 2.2 Far Secondary Decorative Point/Spot Lights (`> 120 m` from District Hubs)

- **Scope:** Only `PointLightComponent` / `SpotLightComponent` on plain `PointLight` / `SpotLight` / `Actor` outside `INNER_WARD_ENVELOPE_CM` and `> 12,000 cm` (`120 m`) from canonical Ward & Gate hubs (`Core`, `WestGate`, `EastGate`, `Growers`, `Karaveen`, `Freight`, `Works`, `Courts`).
- **Settings:** `MaxDrawDistance = 4,500 cm` (`45 m`), `MaxDistanceFadeRange = 1,000 cm` (`10 m`), `CastShadows = False` (while preserving any tighter existing distance such as `2,400 cm` interior lights from `perf_cull.py`).

### 2.3 Hard Protection List (Never Culled)

- West Gate, East Gate, Long Gate, and `30 m` gate approach zones
- `Ashfall.PerimeterPatch` masonry bays and Ward/Berms structural walls
- Waypoints, `AAshfallFieldDataSlate` (`interact.slate`), `AAshfallSurveyCairn` (`interact.cairn`), `AAshfallLockedSalvageCache`, `AAshfallFreightPoint`, `AAshfallWorldNotice`, `AAshfallWardenRescuePoint`, `AAshfallLatticeTerminal`, `AAshfallLatticeJack`, `AAshfallWardenWaystation`
- NPCs & residents (`AAshfallNpc`, `AAshfallPerson`, `ashfall.people`, `npc.*`)
- Droids & encounters (`AAshfallDroid`, `AAshfallDroidEncounter`, `ashfall.combat`)
- Vehicles & Pip (`AAshfallVehicle`, `AAshfallPip`, `ashfall.vehicles`)
- Landmarks, beacons, derricks, relays, benches, doors, colliders, and quest actors

---

## 3. Non-Destructive World Partition & HLOD Readiness Audit

`world_streaming.py` emits `world-streaming-report.json` in both audit-only (`ASHFALL_WORLD_STREAMING_AUDIT_ONLY=1`) and apply modes without converting `L_Ward.umap`:

- **`world`**: `is_world_partition_enabled`, `wp_grid_cell_cm` (`12800 cm` / `128 m`), `hlod_grid_cell_cm` (`12800 cm` / `128 m`), `total_actors`.
- **`district_histogram` & `grid_bucket_histogram`**: Per-district counts and `128 m × 128 m` spatial cell densities (computing world-space instance centroids for `(0, 0, 0)`-anchored ISM containers).
- **`movable_lights`**: `total_lights`, `movable_light_count`, `shadow_casting_movable_lights`, `unculled_local_lights`, `far_gt_120m_lights`, and district breakdown.
- **`candidate_hlod_clusters`**: Grouped `128 m` static block clusters per district with recommended HLOD layer (`HLOD_Merged`, `HLOD_Simplified`, or `HLOD_Instanced` for dense `OuterBerms` ISM repetition).
- **`wp_readiness_findings`**: Lists `always_loaded_candidates` (sky, fog, directional light, nav bounds, day-cycle/directors), `zero_origin_wide_span_actors` (`> 128 m` containers anchored at `(0, 0, 0)` that should be split per `128 m` cell before `WorldPartitionConvertCommandlet`), `protected_gameplay_actor_count`, and concrete conversion recommendations.

---

## 4. Verification

```bash
python3 -m py_compile unreal/Ashfall/Content/Python/ashfall/world_streaming.py unreal/Ashfall/Tools/tests/test_world_streaming.py
python3 -m unittest -v unreal/Ashfall/Tools/tests/test_world_streaming.py
```

Editor pass usage:

```bash
ASHFALL_WORLD_STREAMING_AUDIT_ONLY=1 ue_pass.sh world-streaming modern6-stream-audit
ue_pass.sh world-streaming modern6-stream
```

---

## 5. Live `L_Ward.umap` Results (`modern6-stream`)

Run artifact: `runs/pass-modern6-stream-20261206T003933/result.json` (`rc=0`, `0` errors).

- **Outer Berms Scatter Culling Applied:**
  - `1,736` small scatter instances distance-culled conservatively (`550` medium, `437` small, `749` tiny across `420 + 279 + 430` components; `0` wide multi-zone ISMs touched, `0` tighter existing cull settings overwritten).
  - `709` small scatter components had distance-field lighting disabled (`<= 120 cm`); `53` tiny props (`<= 55 cm`) had shadow casting disabled.
- **HLOD & World Partition Readiness Audit:**
  - Identified `13` candidate `128 m` HLOD district clusters (e.g. `HLOD_Core_-1_-1`: `158` components / `190` instances, `HLOD_Core_-1_0`: `44` components).
  - Profiled world actor/light histogram (`611` `StaticMeshActor`, `145` `PointLight`, `170` `SpotLight`, `177` `AshfallLandmark`, `43` `AshfallPerson`, `28` `AshfallSmartSlotActor`, `11` `AshfallNpc`, `55` `NavLinkProxy`) with `0` protected gates/waypoints/NPCs/droids/vehicles touched.
