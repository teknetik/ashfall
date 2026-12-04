# Unity R17 versus Unreal slice: measurement port8-bench

Generated 2026-12-04T01:26:28Z by `unreal/Ashfall/Tools/qa/measure_slice.py`. Raw per-frame data: `runs/*/profile-*.json`; per-run summaries: `measure.json`.

## Setup

- Unity: `/home/teknetik/code/ao2/unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64` (13952199985 bytes on disk), OpenGL Core, High preset as shipped: URP TAA (video antiAliasing 32, GameSettings High; NOT MSAA 4x: that value is only in the Sep 2026 settings file lookbook overrides), render scale 100 %, vsync off, frame limit off. Private texture-streaming budget `ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072` (the recent Unity evidence convention).
- Unreal: `/home/teknetik/.local/state/ward-programme/unreal-slice/builds/port8/Linux/Ashfall.sh` (7361207611 bytes on disk), packaged Development, Vulkan SM6.
- Both 1920x1080 windowed on the private display :5 (no compositor in the path), muted. Each run: launch, warm-up lap, then per condition and hour: route (profiled) and 10 s at cam_gate, cam_avenue, cam_hill after 3 s settling. Clock set and paused.
- Route (identical key timings; camera yaw per leg set through the mailbox): yaw -90, w 11.00 s; yaw 0, w 1.20 s; yaw -90, w 1.60 s; yaw 0, w 4.60 s; yaw 90, w 2.30 s; yaw 180, w 0.95 s
- Order: unity, unreal, unity, unreal, unity, unreal (alternating).

- Unity like-for-like switched off (QA setActive, prefix: objects changed in run 1):

    - `Outer Berms`: Berms beyond the city edge (4,423 renderers omitted by the exporter; also its review cameras) (2 objects)
    - `Freight investigation`: Berms scavenger camp chapter (no exported renderers) (1 objects)
    - `Warden range proof post`: Berms range post (1 objects)
    - `Ward mining droid`: Berms droid (0 objects)
    - `Mining droid route`: its route (0 objects)
    - `Pip at`: Pip robot (1 objects)
    - `Ward residents`: 50 ordinary residents (Ward residents (20261129)) and Nadje/Pell/Oren (Ward residents), with review cameras (3 objects)
    - `Courtyard residents`: four Rodin courtyard residents in the residential block (1 objects)
    - `npc_linn`: Linn (1 objects)
    - `npc_torr`: Torr (1 objects)
    - `npc_vex`: Vex (1 objects)
    - `npc_walker_0`: walkers Daro, Sel, Anso and their routes (6 objects)
    - `npc_tamsin`: Tamsin (1 objects)
    - `npc_brann`: Brann (1 objects)
    - `npc_yard_mechanic`: yard mechanic (1 objects)
    - `Yard mechanic route`: its route (1 objects)
    - `Karaveen working freight crew`: two Karaveen dock workers (1 objects)
    - `Ward weather`: wind and dust-front particles (1 objects)
    - `Windborne dust`: dust particles (1 objects)

  Kept on in Unity although they differ: the parked vehicles (the Unreal slice draws the Yard Mule and Road Hauler as static meshes), Basin expanse and the city-side Outer Berms/Berms-journey pieces the Unreal slice imported are NOT kept: Outer Berms is switched off whole, so ~63 city-side Berms renderers Unreal draws are missing in Unity; City Atmosphere (sky), Ward night life (smoke and fire), the light budget and lamp pools, Character preview, First-person view models (inactive unless first person).

- Unreal as packaged (render-settings.json before any change): resolved screen percentage 100, r.AntiAliasingMethod=4, r.DefaultFeature.MotionBlur=1, r.DynamicGlobalIlluminationMethod=1, r.DynamicRes.OperationMode=0, r.Lumen.HardwareRayTracing=0, r.Lumen.TraceMeshSDFs=1, r.LumenScene.SurfaceCache.AtlasSize=4096, r.MotionBlurQuality=4, r.Nanite=1, r.Nanite.ProjectEnabled=1, r.Nanite.Streaming.StreamingPoolSize=256, r.ReflectionMethod=1, r.ScreenPercentage=100, r.ScreenPercentage.Auto.PixelCountMultiplier=1, r.ScreenPercentage.Default=100, r.ScreenPercentage.Default.Desktop.Mode=1, r.ScreenPercentage.MaxResolution=0, r.ScreenPercentage.MinResolution=0, r.Shadow.Virtual.Enable=1, r.Shadow.Virtual.MaxPhysicalPages=2048, r.Streaming.PoolSize=1200, r.TSR.History.ScreenPercentage=200, r.VSync=0, sg.AntiAliasingQuality=3, sg.EffectsQuality=3, sg.FoliageQuality=3, sg.GlobalIlluminationQuality=3, sg.PostProcessQuality=3, sg.ReflectionQuality=3, sg.ResolutionQuality=100, sg.ShadingQuality=3, sg.ShadowQuality=3, sg.TextureQuality=3, sg.ViewDistanceQuality=3, t.MaxFPS=60.

## Frame time (median of runs, range in brackets; ms unless stated)

### unity / shipped (3 runs)

| segment | p50 | p95 | p99 | max | >50 ms | >100 ms | mean fps | GPU p50 | draws | tris |
|---|---|---|---|---|---|---|---|---|---|---|
| 13.0/route | 17.18 (17.07-17.39) | 26.53 (26.34-27.04) | 30.78 (29.90-32.52) | 43.72 (42.34-45.31) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 61.36 (60.40-62.18) | unavailable | unavailable | 14011230.00 (13972859.00-14019464.00) |
| 13.0/cam_gate | 13.52 (13.46-13.74) | 23.04 (22.31-52.31) | 27.11 (26.64-125.95) | 33.57 (30.58-160.17) | 0.00 (0.00-31.00) | 0.00 (0.00-12.00) | 72.35 (53.26-72.43) | unavailable | unavailable | 13013002.00 (13012994.00-13014032.00) |
| 13.0/cam_avenue | 19.89 (19.63-19.95) | 25.86 (25.81-26.07) | 30.16 (29.00-30.34) | 33.78 (30.85-38.23) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 50.37 (50.06-50.71) | unavailable | unavailable | 18763630.00 (18691761.00-18765196.00) |
| 13.0/cam_hill | 18.96 (18.95-19.35) | 23.65 (23.65-24.21) | 28.47 (28.01-32.43) | 33.55 (33.07-34.27) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 52.21 (51.69-52.22) | unavailable | unavailable | 19057456.00 (19050480.00-19058530.00) |
| 20.5/route | 21.57 (21.47-21.61) | 27.68 (27.65-28.06) | 32.02 (31.86-32.09) | 58.58 (49.30-61.03) | 1.00 (0.00-1.00) | 0.00 (0.00-0.00) | 46.12 (46.03-46.36) | unavailable | unavailable | 23199584.00 (23063132.00-23217811.00) |
| 20.5/cam_gate | 15.11 (14.99-15.21) | 22.88 (22.71-22.90) | 27.14 (26.41-28.09) | 31.77 (31.00-33.04) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 65.88 (65.66-65.98) | unavailable | unavailable | 12567450.00 (12560462.00-12567912.00) |
| 20.5/cam_avenue | 19.87 (19.86-19.88) | 25.38 (25.23-25.64) | 29.24 (29.15-29.40) | 31.41 (30.10-36.89) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 50.25 (50.18-50.37) | unavailable | unavailable | 19602307.00 (19602298.00-19602824.00) |
| 20.5/cam_hill | 20.71 (20.68-20.91) | 25.38 (25.18-25.46) | 29.59 (29.21-30.38) | 38.00 (36.38-39.66) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 48.20 (48.00-48.30) | unavailable | unavailable | 21045627.00 (21045615.00-21046089.00) |

### unity / likeforlike (3 runs)

| segment | p50 | p95 | p99 | max | >50 ms | >100 ms | mean fps | GPU p50 | draws | tris |
|---|---|---|---|---|---|---|---|---|---|---|
| 13.0/route | 11.13 (11.11-11.16) | 18.56 (18.52-19.25) | 22.21 (21.26-45.68) | 36.00 (32.55-109.23) | 0.00 (0.00-19.00) | 0.00 (0.00-3.00) | 88.08 (83.17-89.32) | unavailable | unavailable | 14562025.00 (13608972.00-14612065.00) |
| 13.0/cam_gate | 8.53 (8.50-8.60) | 16.48 (16.36-16.56) | 19.41 (18.84-19.59) | 23.16 (22.87-27.23) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 109.09 (109.01-109.36) | unavailable | unavailable | 11346861.00 (11346861.00-11346861.00) |
| 13.0/cam_avenue | 14.50 (14.43-14.53) | 18.27 (18.09-18.47) | 20.88 (20.82-21.44) | 23.75 (23.10-26.12) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 68.90 (68.62-69.20) | unavailable | unavailable | 16954832.00 (16909965.00-16954868.00) |
| 13.0/cam_hill | 15.80 (15.79-15.83) | 18.24 (17.86-18.65) | 21.24 (21.13-21.37) | 26.92 (25.12-28.28) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 63.47 (63.47-63.74) | unavailable | unavailable | 17823204.00 (17823186.00-17823638.00) |
| 20.5/route | 15.47 (15.43-15.49) | 19.89 (19.29-20.29) | 23.03 (22.91-24.05) | 44.39 (38.71-48.70) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 65.45 (65.29-65.67) | unavailable | unavailable | 20058728.00 (20015754.00-20118334.00) |
| 20.5/cam_gate | 9.15 (9.06-9.18) | 16.76 (16.75-17.09) | 19.45 (19.23-20.29) | 22.68 (22.37-23.13) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 104.27 (104.13-104.34) | unavailable | unavailable | 10655337.00 (10655337.00-10655795.00) |
| 20.5/cam_avenue | 15.35 (15.34-15.38) | 19.05 (18.56-19.60) | 22.71 (21.98-22.92) | 25.25 (25.11-27.95) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 65.15 (65.11-65.19) | unavailable | unavailable | 18055741.00 (18055724.00-18056209.00) |
| 20.5/cam_hill | 16.46 (16.43-16.60) | 19.02 (18.87-19.33) | 22.48 (22.19-22.55) | 26.91 (26.26-31.14) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 60.80 (60.17-60.90) | unavailable | unavailable | 19630098.00 (19630096.00-19630564.00) |

### unreal / native (3 runs)

| segment | p50 | p95 | p99 | max | >50 ms | >100 ms | mean fps | GPU p50 | draws | tris |
|---|---|---|---|---|---|---|---|---|---|---|
| 13.0/route | 23.40 (23.16-23.42) | 28.68 (28.53-29.13) | 31.37 (30.59-36.84) | 37.13 (35.31-47.94) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 43.13 (42.49-43.48) | 23.09 (22.99-23.25) | 3055.00 (3054.00-3062.00) | 43304.00 (43294.00-43351.00) |
| 13.0/cam_gate | 21.41 (21.29-21.51) | 25.52 (25.50-26.05) | 27.16 (27.04-27.19) | 29.00 (28.38-29.83) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 46.15 (45.92-46.43) | 20.98 (20.93-21.10) | 2265.00 (2263.00-2265.00) | 17218.00 (17102.00-17274.00) |
| 13.0/cam_avenue | 25.85 (25.80-25.87) | 30.38 (30.06-30.75) | 33.87 (32.80-33.98) | 34.98 (34.69-35.55) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 38.38 (38.32-38.41) | 25.48 (25.46-25.54) | 2551.00 (2549.00-2552.00) | 48473.00 (48473.00-48473.00) |
| 13.0/cam_hill | 26.57 (26.45-27.06) | 31.14 (30.89-31.50) | 34.79 (33.80-35.55) | 35.88 (35.66-36.64) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 37.24 (36.93-37.32) | 26.22 (26.15-26.47) | 2739.00 (2738.00-2740.00) | 50795.00 (50795.00-50795.00) |
| 20.5/route | 27.36 (27.33-27.96) | 33.94 (33.49-34.50) | 37.37 (35.72-39.25) | 44.27 (40.75-47.64) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 36.31 (35.56-36.38) | 27.37 (27.09-27.85) | 4239.00 (4229.00-4243.00) | 97415.00 (97405.00-97971.00) |
| 20.5/cam_gate | 24.22 (24.19-25.19) | 29.90 (29.42-30.03) | 31.93 (31.87-32.77) | 34.96 (34.08-35.36) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 40.47 (38.96-40.50) | 23.99 (23.96-24.97) | 1927.00 (1926.00-1928.00) | 52261.00 (52112.00-52288.00) |
| 20.5/cam_avenue | 29.79 (29.77-38.40) | 36.03 (35.77-44.44) | 39.27 (39.25-49.71) | 42.75 (41.83-50.21) | 0.00 (0.00-1.00) | 0.00 (0.00-0.00) | 32.99 (25.79-33.08) | 29.48 (29.45-37.89) | 4178.00 (4174.00-4179.00) | 138149.00 (138125.00-138149.00) |
| 20.5/cam_hill | 30.98 (30.93-36.52) | 37.34 (37.20-42.35) | 40.55 (40.33-45.70) | 44.21 (41.51-46.25) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 31.76 (27.30-31.79) | 30.60 (30.53-35.82) | 4309.00 (4308.00-4310.00) | 150943.00 (150943.00-150943.00) |

### unreal / default (3 runs)

| segment | p50 | p95 | p99 | max | >50 ms | >100 ms | mean fps | GPU p50 | draws | tris |
|---|---|---|---|---|---|---|---|---|---|---|
| 13.0/route | 16.67 (16.67-17.10) | 22.38 (21.98-24.69) | 24.62 (24.39-38.38) | 28.99 (28.87-64.75) | 0.00 (0.00-3.00) | 0.00 (0.00-0.00) | 55.69 (53.18-55.87) | 17.62 (17.50-17.64) | 3067.00 (3058.00-3074.00) | 43513.00 (43267.00-43700.00) |
| 13.0/cam_gate | 16.67 (16.67-16.67) | 16.67 (16.67-16.67) | 16.67 (16.67-16.67) | 16.67 (16.67-18.62) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 60.00 (59.99-60.00) | 15.55 (15.42-15.62) | 2247.00 (2246.00-2248.00) | 17046.00 (16968.00-17076.00) |
| 13.0/cam_avenue | 19.61 (19.43-19.68) | 24.49 (24.01-24.70) | 27.94 (27.80-28.02) | 29.04 (28.80-29.69) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 50.01 (49.73-50.12) | 19.39 (19.26-19.39) | 2509.00 (2508.00-2515.00) | 47971.00 (47947.00-47981.00) |
| 13.0/cam_hill | 19.50 (19.49-19.58) | 24.42 (23.88-24.71) | 25.88 (25.84-26.18) | 29.45 (28.67-29.95) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 50.04 (49.84-50.13) | 19.34 (19.30-19.38) | 2690.00 (2690.00-2691.00) | 50207.00 (50195.00-50207.00) |
| 20.5/route | 20.57 (20.47-20.91) | 26.32 (26.28-26.74) | 30.30 (30.04-30.57) | 34.27 (32.78-37.85) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 48.18 (47.38-48.21) | 20.38 (20.37-20.92) | 4207.00 (4196.00-4210.00) | 95603.00 (95215.00-97117.00) |
| 20.5/cam_gate | 17.69 (17.65-18.59) | 22.46 (22.43-23.45) | 25.90 (24.80-27.28) | 29.54 (26.99-30.07) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 54.18 (52.08-54.33) | 17.64 (17.60-18.33) | 1912.00 (1909.00-1916.00) | 52064.00 (51986.00-52088.00) |
| 20.5/cam_avenue | 24.24 (24.23-29.55) | 30.13 (29.92-34.85) | 32.48 (31.91-38.61) | 36.91 (34.02-42.18) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 40.49 (33.39-40.52) | 23.98 (23.94-29.16) | 4133.00 (4130.00-4136.00) | 137657.00 (137645.00-137669.00) |
| 20.5/cam_hill | 23.73 (23.64-26.57) | 29.91 (29.24-31.46) | 32.70 (32.05-35.75) | 36.78 (34.14-37.94) | 0.00 (0.00-0.00) | 0.00 (0.00-0.00) | 41.31 (37.13-41.57) | 23.44 (23.31-26.20) | 4266.00 (4264.00-4266.00) | 150373.00 (150373.00-150385.00) |

## What is drawn

- Unreal native 13.0/cam_gate: 5502 rendered instances of 8975 visible, 50 skinned, 178 lights on (177 local, 1 casting shadows), 3271 actors, 2256 draws.
- Unreal native 13.0/cam_avenue: 5483 rendered instances of 8975 visible, 20 skinned, 178 lights on (177 local, 1 casting shadows), 3271 actors, 2607 draws.
- Unreal native 13.0/cam_hill: 5569 rendered instances of 8975 visible, 31 skinned, 178 lights on (177 local, 1 casting shadows), 3271 actors, 2718 draws.
- Unreal native 20.5/cam_gate: 4693 rendered instances of 8975 visible, 21 skinned, 339 lights on (338 local, 8 casting shadows), 3271 actors, 1938 draws.
- Unreal native 20.5/cam_avenue: 5986 rendered instances of 8975 visible, 24 skinned, 339 lights on (338 local, 8 casting shadows), 3271 actors, 4173 draws.
- Unreal native 20.5/cam_hill: 5968 rendered instances of 8975 visible, 23 skinned, 339 lights on (338 local, 8 casting shadows), 3271 actors, 4295 draws.
- Unity per-frame draws/batches/SetPass/triangles are in the tables (Unity profiler counters). Unity has no QA command for renderer or light counts; its scene (city side, exported) has 6,644 active static renderers, 108 skinned, 234 lights (10 shadow-casting), and the light budget keeps at most 28 local lights per view. Unity actorSnapshot is in measure.json.

## Resources per run

| run | engine | launch to first snapshot s | launch to Play s | VRAM process peak MiB | VRAM system delta MiB | RSS peak MiB | source |
|---|---|---|---|---|---|---|---|
| 1 | unity | 16.2 | 16.2 | 8277 | 8329 | 7615 | nvidia-smi per-process table (graphics process) |
| 2 | unreal | 12.8 | 13.9 | 5128 | 5229 | 4971 | nvidia-smi per-process table (graphics process) |
| 3 | unity | 15.5 | 15.5 | 8278 | 8329 | 7625 | nvidia-smi per-process table (graphics process) |
| 4 | unreal | 12.8 | 13.8 | 5128 | 5189 | 4983 | nvidia-smi per-process table (graphics process) |
| 5 | unity | 15.7 | 15.7 | 8278 | 8347 | 7460 | nvidia-smi per-process table (graphics process) |
| 6 | unreal | 12.9 | 14.0 | 5132 | 5213 | 4959 | nvidia-smi per-process table (graphics process) |

## Sanity

| run | engine | condition | hour | route length m | end | end to Mira m | max y | states | modal | camera yaws |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | unity | shipped | 13.0 | 73.71 | [7.84, 0.53, 16.52] | 0.74 | 1.53 | Play | False | [0, 90, 180, 270] |
| 1 | unity | shipped | 20.5 | 73.58 | [8.12, 0.53, 16.52] | 0.73 | 1.53 | Play | False | [0, 90, 180, 270] |
| 1 | unity | likeforlike | 13.0 | 73.64 | [7.98, 0.53, 16.32] | 0.52 | 1.53 | Play | False | [0, 90, 180, 270] |
| 1 | unity | likeforlike | 20.5 | 73.71 | [7.98, 0.53, 16.66] | 0.86 | 1.53 | Play | False | [0, 90, 180, 270] |
| 2 | unreal | native | 13.0 | 73.59 | [8.0, 0.52, 16.48] | 0.68 | 1.52 | Play | False | [0, 90, 180, 270] |
| 2 | unreal | native | 20.5 | 73.59 | [8.05, 0.52, 16.55] | 0.75 | 1.52 | Play | False | [0, 90, 180, 270] |
| 2 | unreal | default | 13.0 | 73.63 | [7.94, 0.52, 16.45] | 0.65 | 1.52 | Play | False | [0, 90, 180, 270] |
| 2 | unreal | default | 20.5 | 73.66 | [8.0, 0.52, 16.48] | 0.68 | 1.52 | Play | False | [0, 90, 180, 270] |
| 3 | unity | shipped | 13.0 | 73.64 | [7.98, 0.53, 16.46] | 0.66 | 1.53 | Play | False | [0, 90, 180, 270] |
| 3 | unity | shipped | 20.5 | 73.51 | [7.98, 0.53, 16.46] | 0.66 | 1.53 | Play | False | [0, 90, 180, 270] |
| 3 | unity | likeforlike | 13.0 | 73.58 | [7.91, 0.53, 16.46] | 0.66 | 1.53 | Play | False | [0, 90, 180, 270] |
| 3 | unity | likeforlike | 20.5 | 73.58 | [7.98, 0.53, 16.39] | 0.59 | 1.53 | Play | False | [0, 90, 180, 270] |
| 4 | unreal | native | 13.0 | 73.61 | [7.97, 0.52, 16.49] | 0.69 | 1.52 | Play | False | [0, 90, 180, 270] |
| 4 | unreal | native | 20.5 | 73.47 | [7.95, 0.52, 16.45] | 0.66 | 1.52 | Play | False | [0, 90, 180, 270] |
| 4 | unreal | default | 13.0 | 73.71 | [7.91, 0.52, 16.45] | 0.65 | 1.52 | Play | False | [0, 90, 180, 270] |
| 4 | unreal | default | 20.5 | 73.63 | [8.05, 0.52, 16.46] | 0.66 | 1.52 | Play | False | [0, 90, 180, 270] |
| 5 | unity | shipped | 13.0 | 73.71 | [7.91, 0.53, 16.46] | 0.66 | 1.53 | Play | False | [0, 90, 180, 270] |
| 5 | unity | shipped | 20.5 | 73.64 | [7.84, 0.53, 16.46] | 0.67 | 1.53 | Play | False | [0, 90, 180, 270] |
| 5 | unity | likeforlike | 13.0 | 73.64 | [8.05, 0.53, 16.52] | 0.73 | 1.53 | Play | False | [0, 90, 180, 270] |
| 5 | unity | likeforlike | 20.5 | 73.64 | [7.98, 0.53, 16.46] | 0.66 | 1.53 | Play | False | [0, 90, 180, 270] |
| 6 | unreal | native | 13.0 | 73.6 | [7.89, 0.52, 16.47] | 0.68 | 1.52 | Play | False | [0, 90, 180, 270] |
| 6 | unreal | native | 20.5 | 73.69 | [7.87, 0.52, 16.47] | 0.68 | 1.52 | Play | False | [0, 90, 180, 270] |
| 6 | unreal | default | 13.0 | 73.47 | [8.02, 0.52, 16.45] | 0.65 | 1.52 | Play | False | [0, 90, 180, 270] |
| 6 | unreal | default | 20.5 | 73.61 | [7.94, 0.52, 16.45] | 0.66 | 1.52 | Play | False | [0, 90, 180, 270] |

## Errors


## Commands

```
~/.local/state/ward-programme/unreal-slice/measure_slice.sh port8-bench port8 3
```
