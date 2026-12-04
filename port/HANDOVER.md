# Ashfall on Unreal: handover, 4 December 2026 (`port8`)

Wave 7 fixed the Vest/Plate-Repair bench `StationId` mapping (`station_armour_bench`) and upgraded bench audio playback (`AssemblyAudioTable.json` + `ArmourBenchAudioTable.json`, non-repeating clip + randomized pitch), fixed non-detached `check_bench_full_jobs.py` (**3/3 PASS** on `port8`), wired `AshfallFootstepComponent` aiming attenuation (`GetAimBlend() > 0.2f`) and `AshfallPerson` dust-front weather pacing (`Visibility()`/`WindStrength()`), boosted `cirrusA` cloud brightness (`0.027 -> 0.052` in `atm3`), ran the `l2i` interior/face lighting pass, packaged **`port8`**, ran all **19** packaged QA scripts plus the cooked log audit, and captured fresh Unity R17 vs Unreal `port8` (`port8-bench`, 3 alternating runs) and whole-world (`port8-measure-world`) benchmarks.

Nothing was committed or pushed, no branches were switched, and all prior builds (`port3` through `port7`) were preserved untouched beside `port8`.

## 0. `port8` delivery (4 Dec 2026)

- **Playable Linux build**: `/home/teknetik/.local/state/ward-programme/unreal-slice/builds/port8/Linux/Ashfall.sh` (**6.9G** / `7361207611` bytes on disk).
- **Unit & editor passes before packaging `port8`**:
  - `ue_integrate.sh benches`, `ue_integrate.sh atmosphere`, and `ue_integrate.sh people` integrated green (`rc=0` on both build targets).
  - `ue_test.sh Ashfall.Assembly+Ashfall.Audio+Ashfall.Weather+Ashfall.Effects`: **59/59 PASS** (`rc=0`, `failed=0`, `notRun=0`), including `Ashfall.Assembly.Job.ArmourBenchResolvesToArmourStation` (`FAshfallBenchArmourStationId`).
  - `ue_pass.sh atmosphere atm3` (`cirrusA` `0.027 -> 0.052` in `Content/Python/ashfall/atmosphere.py`): `rc=0 ok 0 errors`.
  - `ue_pass.sh interiors l2i` (`Content/Python/ashfall/look_interiors.py`: Basic General `Counter lamp` `0.68` & `Pier lamp` `0.78`, `field_supply` `6.0` @ `650.0`, `field_supply_counter` `(20.8, 2.25, -7.2)` `260.0` `1.6`, `armoury` `4.9` @ `650.0`, `NIGHT_ACTOR` `AmbientGain: 1.15` / `FillIntensity: 0.145`; `Tools/qa/look_interiors_targets.json` `cam_npcs_mira_face-1300` `[29.2, 48.6]` and `cam_npcs_mira_face-2030` `[55.9, 93.1]`): `rc=0 ok 0 errors`.
- **Full 19-check packaged QA suite on `port8`** (`~/.local/state/ward-programme/unreal-slice/coordinator/port8-checks.out`):
  - **18 / 19 suites passed with zero failures**; only `port8-look_interiors` exited `rc=1` at **118 / 123** (`cam_npcs_mira_face-1300` face `49.3` vs `[29.2, 48.6]`, `cam_fs_tamsin-1300` all `28.2` vs `[15.3, 25.5]` [`unity=28.1`] & room `52.4` vs `[25.6, 42.8]`, `cam_npcs_torr_face-1300` face `96.7` vs `[57.5, 95.9]`, `cam_npcs_mira_face-2030` face `101.8` vs `[55.9, 93.1]`; all `tamsin-1300` face `69.8`, `tamsin-2030`, `vex_face-2030`, `linn_face-2030`, `brann`, and bench checks passed).
  - **Cooked log audit** across all `native/port8-*/*.log`: `COOKED LOG: missing-usage=0 startup-crash=0 load-errors=0`.

| Check | Result | Exit | Notes |
|---|---|---|---|
| `port8-start1` / `port8-start2` / `port8-start3` | **1 / 1** each (**3 / 3**) | `0` | Clean startup/mode cycles |
| `port8-look_interiors` | **118 / 123** (`FAILED`) | `1` | 5 over-bright/narrow-band interior/face checks listed above |
| `port8-bench_full_jobs` | **3 / 3 PASS** | `0` | Grip (`s0..s7`) + non-detached Torr Vest (`v0..v8`) `vestAfter=1` |
| `port8-anchor` | **67 / 67 PASS** | `0` | First-person Anchor device, 3D hologram & Span/Overhead collapse |
| `port8-combat` | **29 / 29 PASS** | `0` | Combat, `Q`/`X` contextual verbs, weapon/aim states |
| `port8-warden_rescue` | **11 / 11 PASS** | `0` | Multi-wave `WardenRescue` encounter through completion |
| `port8-berms_world` | **13 / 13 PASS** | `0` | Outer Berms world/geometry/progression checks |
| `port8-benches` | **58 / 58 PASS** | `0` | All fabrication & armour benches + audio tables |
| `port8-slice_loop` | **53 / 53 PASS** | `0` | End-to-end playable slice loop |
| `port8-world` | **35 / 35 PASS** | `0` | World layout, colliders, gates, zones |
| `port8-people` | **37 / 37 PASS** | `0` | All 54 people + weather pacing hook + dialogue/barks |
| `port8-interface` | **60 / 60 PASS** | `0` | HUD, menus, prompts, settings |
| `port8-stations` | **53 / 53 PASS** | `0` | Craft/trade/supply stations |
| `port8-vehicles` | **44 / 44 passed** | `0` | Yard Mule & Road Hauler handling/driving |
| `port8-pip` | **16 / 16 passed** | `0` | Pip rescue, repair & companion flow |
| `port8-interact` | **58 / 58 PASS** | `0` | Pickups, physical carry, prompts |
| `port8-atmosphere` | **20 / 20 PASS** | `0` | Weather, footprints, fire/smoke, cirrus `atm3` |

- **Unity R17 vs Unreal `port8` benchmark (`port8-bench`, 3 alternating runs, 1920x1080 windowed on `:5`, zero errors)** (`unreal/evidence/slice/20261201/measure/port8-bench/results.md`):
  - **Resources (VRAM / RSS / launch-to-Play, runs 1–6)**:
    - Unity R17 (runs 1, 3, 5; `ATHEN_TEXSTREAM_BUDGET=3072`): VRAM process peak **8277 / 8278 / 8278 MiB** (system delta **8329 / 8329 / 8347 MiB**), RSS peak **7615 / 7625 / 7460 MiB**, launch to Play **16.2 / 15.5 / 15.7 s**.
    - Unreal `port8` (runs 2, 4, 6; packaged Development Vulkan SM6): VRAM process peak **5128 / 5128 / 5132 MiB** (system delta **5229 / 5189 / 5213 MiB** — **~3.15 GB lower VRAM peak than Unity R17**), RSS peak **4971 / 4983 / 4959 MiB**, launch to Play **13.9 / 13.8 / 14.0 s** (**~2 s faster to Play**).
  - **Frame-time / FPS medians (3 runs; Unity `shipped` vs Unreal `native` @ 100% vs Unreal `default` resolved sp, plus Unity `likeforlike`)**:

| Segment | Unity `shipped` FPS (p50 ms) | Unity `likeforlike` FPS (p50 ms) | Unreal `native` 100% FPS (p50 ms) | Unreal `default` FPS (p50 ms) |
|---|---|---|---|---|
| `13.0/route` | **61.36** (`17.18`) | **88.08** (`11.13`) | **43.13** (`23.40`) | **55.69** (`16.67`) |
| `13.0/cam_gate` | **72.35** (`13.52`) | **109.09** (`8.53`) | **46.15** (`21.41`) | **60.00** (`16.67`) |
| `13.0/cam_avenue` | **50.37** (`19.89`) | **68.90** (`14.50`) | **38.38** (`25.85`) | **50.01** (`19.61`) |
| `13.0/cam_hill` | **52.21** (`18.96`) | **63.47** (`15.80`) | **37.24** (`26.57`) | **50.04** (`19.50`) |
| `20.5/route` | **46.12** (`21.57`) | **65.45** (`15.47`) | **36.31** (`27.36`) | **48.18** (`20.57`) |
| `20.5/cam_gate` | **65.88** (`15.11`) | **104.27** (`9.15`) | **40.47** (`24.22`) | **54.18** (`17.69`) |
| `20.5/cam_avenue` | **50.25** (`19.87`) | **65.15** (`15.35`) | **32.99** (`29.79`) | **40.49** (`24.24`) |
| `20.5/cam_hill` | **48.20** (`20.71`) | **60.80** (`16.46`) | **31.76** (`30.98`) | **41.31** (`23.73`) |

  - Note on `measure_slice.py` scope: `Outer Berms` (`4,423` renderers) is switched off whole in Unity `likeforlike`, so `~63` city-side Berms renderers Unreal draws are absent there; Unreal `default` ran with `t.MaxFPS=60` in `render-settings.json` (giving the `60.00` FPS cap on `13.0/cam_gate`). All 6 runs reported **0** errors; Unity `shipped` `13.0/cam_gate` had a run range up to `31` frames `>50 ms` / `12` frames `>100 ms` (`max 160.17 ms`) and `likeforlike` `13.0/route` up to `19` `>50 ms` / `3` `>100 ms` (`max 109.23 ms`), whereas Unreal `native` had **0** `>100 ms` across all segments and at most **1** frame `>50 ms` (`20.5/cam_avenue` range max `50.21 ms`).
- **Whole-world `port8` cost (`port8-measure-world`)** (`~/.local/state/ward-programme/unreal-slice/native/port8-measure-world/results.md`, `scene-stats.json`):
  - **VRAM**: desktop baseline `2714 MiB`, system peak `7654 MiB`, game about `4940 MiB`; resolved screen percentage `native100=100`, `default=72.89`; process RAM **3.93–3.99 GB**; scene totals `3271` actors, `8975` visible mesh instances, `55` visible skinned meshes, `869` visible decals, `370` lights (`339` on, `8` shadow-casting).
  - **`native100` (100% res)**: 13:00 **37.63–48.70 FPS** (`cam_hill` `26.309 ms` – `cam_nextlevel_reaper_den` `20.274 ms`, `0` frames `>50 ms`); 20:30 **31.68–44.58 FPS** (`cam_hill` `31.153 ms` – `cam_nextlevel_reaper_den` `22.092 ms`, `0` frames `>50 ms`).
  - **`default` (~72.9% res)**: 13:00 **50.17–60.00 FPS** (`cam_avenue`/`cam_hill`/`cam_gate`/`cam_bv_scrapper_waystation`/`cam_nextlevel_reaper_den` all `0` `>50 ms`; `cam_bv_long_gate` `51.45 FPS` with `6` frames `>50 ms` / `max 64.163 ms`); 20:30 **41.01–59.55 FPS** (`0` frames `>50 ms` across all 6 cameras).

## 0a. `port6` delivery (3 Dec 2026)

- **Playable packaged build:** `~/.local/state/ward-programme/unreal-slice/builds/port6/Linux/Ashfall.sh` (**6.9 GB**; previous `port3` **6.5 GB**, `port4` **6.9 GB**, and `port5` **6.9 GB** preserved in `builds/`).
- **What changed after `port5` (Wave 6, all C++ integrated green via `ue_integrate.sh`):**
  - **First-person Anchor wrist rig, tilted 3D projection & hologram figure (`UI/Anchor/AshfallAnchorWristRig.{h,cpp}`, `AshfallAnchorWidget.{h,cpp}`, `AshfallAnchorCharacterApps.cpp`, `Config/DefaultGame.ini`, `Content/Python/ashfall/ui_assets.py`):** imported `AnchorDevice.glb` -> `/Game/Ashfall/Ported/Anchor/SM_AnchorDevice.uasset` (`ue_pass.sh ui anchor2`, `0` errors) and added `+DirectoriesToAlwaysCook=(Path="/Game/Ashfall/Ported/Anchor")`; attached raised left forearm sleeve, contoured glove, `SM_AnchorDevice`, emissive emitter strip, and cyan point light to `AAshfallCharacter::GetFollowCamera()`; cantilevered `Panel` via `FWidgetTransform` tilt (`-1.6°`, shear `-2.2, 1.4`), anchored `PaintBeam` to live `ProjectEmitterToViewport`, added panel scanlines, and upgraded `UAshfallAnchorBodyApp::Paint` with a hologram pedestal ring, emitter cone rays, layered silhouette, scanline ribs, and worn gear highlights. Verified `Ashfall.Ui` **35/35 PASS** (including `FirstPersonWristRigAndImportedMesh`).
  - **Unstable `Span`/`Overhead` collapse meshes & multi-wave `WardenRescue` QA (`Combat/AshfallBurnSubsystem.{h,cpp}`, `Interact/AshfallInteractSubsystem.cpp`, `Tools/qa/check_warden_rescue.py`):** parsed `weakKg`, `dwell`, `floorY` for all 5 `Span`/`Overhead` hazards (`b_span`, `b_rib`, `b_lip`, `c_span`, `c_roof`), spawned `AAshfallBurnUnstableHazard` with `StandingMesh`/`FallenMesh` + authored `Weak` / `COL_Span` / `COL_Slab` tag matching (disabling `COL_Span`/`COL_Slab` collision and swapping to fallen rubble on collapse), added `"unstable"` snapshot block + `dev.burn.set_condition` (`hazardId`, `condition`), and added `dev.interact.setFlag`. Verified `Ashfall.Combat` **84/84 PASS**.
  - **Combat `Q`/`X` verbs & full bench job QA (`Tools/qa/check_combat.py`, `Tools/qa/check_bench_full_jobs.py`):** added real-input `Q` (`empPulses`) and `X` (`overcharges`) assertions in `check_combat.py`; added `check_bench_full_jobs.py` exercising Brann's Grip (`s0..s7`) and Torr's Vest (`v0..v8`) end-to-end.
  - **Look2 face luminance pass (`Content/Python/ashfall/look_interiors.py`):** ran `ue_pass.sh interiors l2g` (`0` errors; tuned `field_supply` 7.2 cd, `armoury` 6.0 cd, `NIGHT_ACTOR` `FillIntensity=0.10` / `AmbientGain=1.0`, and scaled Basic General counter spots in `apply_indoor_lamps`).

### Packaged QA results on `port6` (`~/.local/state/ward-programme/unreal-slice/coordinator/port6-checks.out`)

Batch A + Wave 6 focal checks were run directly on `port6` (`port5` baseline holds prior full-suite certification for unchanged areas):

| Check | Result | Notes / Evidence |
| --- | --- | --- |
| `port6-start1/2/3` (`check_startup.py`) | **3 / 3 PASS** | Clean startup across 3 launches (`rc=0`) |
| `port6-anchor` (`check_anchor.py`) | **67 / 67 PASS** | Cooked `SM_AnchorDevice`, `wristVisible`, `panelTiltDeg: -1.6`, `hologramFigure`; visually verified in `native/port6-anchor/a01-inventory.png` |
| `port6-combat` (`check_combat.py`) | **29 / 29 PASS** | Full combat loop + `C` Dodge, `V` Shove, `Q` EMP, `X` Overcharge |
| `port6-warden_rescue` (`check_warden_rescue.py`) | **11 / 11 PASS** | Distress post `E`, Wave 1 (4 droids), 3 surviving Wardens, Fallen Rifle + Wave 2 (5 droids), `c_span` failing collapse + `disabledColliders: 1` |
| `port6-berms_world` (`check_berms_world.py`) | **13 / 13 PASS** | Slates, caches, cairns, notices, Freight points, Bloomworks Nanite dose, salvage |
| `port6-bench_full_jobs` (`check_bench_full_jobs.py`) | **2 / 3** | Game start PASS; Brann Grip `s0..s7` (186 steps, Fine `0.92`) PASS; Torr Vest `v0..v8` (113 steps, Fine `0.92`) completed all 9 stages, `vestAfter=0` because `dev.assembly.open(..., force=True)` runs a detached QA sitting that skips inventory item grant |
| `port6-look_interiors` (`check_look_interiors.py`) | **118 / 123** | 118 interior/room/bench/street PASS; 5 cooked NPC face checks outside bands (`mira_face-1300` 49.2, `tamsin-1300` 41.0, `torr_face-1300` 97.8, `mira_face-2030` 109.7, `linn_face-2030` 27.1; `Counter lamp` lights sit on `renderingLayerMask=1`, not indoor layer `128`, so `apply_indoor_lamps` skipped them) |
| **Cooked log audit (`port6-*/*.log`)** | **CLEAN** | `missing-usage=0`, `startup-crash=0`, `load-errors=0` |

- **Follow-ups if picking up from `port6`:**
  - Remove `force=True` (or check a non-detached station sitting) in `check_bench_full_jobs.py` so Torr's Vest completion awards `field_vest` into the pack (`3/3 PASS`).
  - Match `renderingLayerMask=1` for Basic General `Counter lamp` lights in `look_interiors.py` and raise `field_supply` / `NIGHT_ACTOR.FillIntensity` slightly (between `0.10` and `0.16`) so `linn_face-2030` and `tamsin-1300` stay in band while `mira_face` drops.
  - Optionally run Batch B regression checks (`benches`, `slice_loop`, `world`, `people`, `interface`, `stations`, `vehicles`, `pip`, `interact`, `atmosphere`) on `port6` (all unchanged since `port5` where every one passed 100%).

---

## Earlier `port5` delivery (3 Dec 2026)

- **Playable packaged build:** `~/.local/state/ward-programme/unreal-slice/builds/port5/Linux/Ashfall.sh` (**6.9 GB**; previous `port3` **6.5 GB** and `port4` **6.9 GB** preserved in `builds/`).
- **What changed after `port4` (Waves 5A–5C, all integrated green via `ue_integrate.sh`):**
  - **Wave 5A — First-Person Weapon View Models (`Combat/AshfallFirstPersonViewModel.{h,cpp}`):** attaches cooked `SM_ScrapPistol` and `SM_FieldRifle` to `FollowCamera` in first person while armed (`FpScale=0.65`, hip/aim/holster blend, look sway, lateral strafe roll, walk bob, handling sway/recoil overshoot, and Combat Verb kick poses, respecting `bReducedMotion`); wired active FP muzzle into `UAshfallPlayerCombat::MuzzleUnreal` and `fpViewVisible`/`fpDrawBlend`/`fpAimBlend`/`fpWeapon` into the combat QA snapshot.
  - **Wave 5B — Remaining Outer Berms Interactables (`port/tools/interact/export_berms_world.py`, `Interact/AshfallBermsWorldData.{h,cpp}`, `Interact/AshfallBermsActors.{h,cpp}`, `AshfallInteractSubsystem`):** exported `berms_world.json` (`0` problems) and spawned all remaining Berms world points: `FieldDataSlate` (6, with full 8-entry catalog and `cipher:*` unlock flags), `SurveyCairn` (3, marking undiscovered `WorldMap` sites within `surveyRadius`), `LockedSalvageCache` (3: `Padlock` shoot-to-break via `USphereComponent` + `UAshfallHealthComponent`, `JunctionBox` item consumption, `CipherCrate` flag unlock), `FreightPoint` (10: 9 active + 1 inactive), `CheckpointNotice` + Burn-Zone `Warden post` notices (3), and `WardenRescue` (`distressPost`, 3 `wardens`, `fallenRifle`). Automation tests `Ashfall.Interact+Ashfall.Photo` **10/10 PASS**.
  - **Wave 5B & 5C — Live Burn Zones + HUD Telemetry (`Combat/AshfallBurnSubsystem.{h,cpp}`, `Combat/AshfallPlayerCombat.{h,cpp}`, `UI/AshfallHudWidget.cpp`):** loaded both `burnZones` (`bloomworks`, `cinderline`), 18 `BurnHazard` volumes (`Heat`, `Fire`, `Jet`, `Gas`, `Nanite`), and 22 `AAshfallBurnSalvage` inspect+pry actors; ticked exposure/heat/nanite dose/environmental damage (`TakeEnvironmentalHit` bypassing physical armour), `Health.RegenCeiling`, West Gate arrival purge/treatment restock, and added the live `BURNING` / `NANITE BAND N` / `BURN HEAT` HUD card with Heat & Dose bars. Automation tests `Ashfall.Combat` **84/84 PASS**, `Ashfall.Ui` **34/34 PASS**.
  - **Wave 5C — West Gate Respawn Ground-Snap (`Combat/AshfallPlayerCombat.cpp`):** added an `ECC_WorldStatic` ground-snap trace in `UAshfallPlayerCombat::OnDied()` so `PostRespawn` (`[-68.6, -1.60126, -1.2]`) lifts above terrain (`-0.96 m` vs embedding under `-6.62 m`), bringing `port5-combat` Check 19 to exact `[-68.6, -0.959, -1.2]`.

### Full packaged QA results on `port5` (`~/.local/state/ward-programme/unreal-slice/coordinator/port5-checks.out`)

| Check | Result | Notes / Evidence |
| --- | --- | --- |
| `port5-start1/2/3` (`check_startup.py`) | **3 / 3 PASS** | `start1..3` initial + `start1` post-rebuild `rc=0` |
| `port5-slice_loop` (`check_slice_loop.py`) | **53 / 53 PASS** | Core gameplay loop |
| `port5-world` (`check_world.py`) | **35 / 35 PASS** | 9,594 placed instances, 0 missing usage flags |
| `port5-people` (`check_people.py`) | **37 / 37 PASS** | 0 Error/Fatal/ensure lines |
| `port5-interface` (`check_interface.py`) | **60 / 60 PASS** | Kit, HUD, settings, INI, menus |
| `port5-stations` (`check_stations.py`) | **53 / 53 PASS** | Counter, loot, locker, bunk, Lattice, fabricator, HUD |
| `port5-anchor` (`check_anchor.py`) | **66 / 66 PASS** | All 9 apps |
| `port5-combat` (`check_combat.py`) | **27 / 27 PASS** | Rebuilt post ground-snap: FP view model, C Dodge, V Shove, West Gate respawn `[-68.6, -0.959, -1.2]` verified |
| `port5-benches` (`check_benches.py`) | **58 / 58 PASS** | Carry, tools, camera `Z`/`G`, shots, short job |
| `port5-vehicles` (`check_vehicles.py`) | **44 / 44 PASS** | Full cargo delivery route |
| `port5-pip` (`check_pip.py`) | **16 / 16 PASS** | Pip companion |
| `port5-interact` (`check_interact.py`) | **58 / 58 PASS** | Lattice travel, home, photo 1x/2x, pack set-down |
| `port5-atmosphere` (`check_atmosphere.py`) | **20 / 20 PASS** | Footsteps, music, weather, reduced motion, fires |
| `port5-berms_world` (`check_berms_world.py`) | **13 / 13 PASS** | Rebuilt check: `FieldDataSlate` (`cipher:417`), `CipherCrate`, `Padlock` shoot+loot, `SurveyCairn`, `CheckpointNotice`, `FreightPoint`, `Bloomworks` Nanite dose + HUD card, `BurnSalvage`, Ward purge |
| `port5-look_interiors` (`check_look_interiors.py`) | **119 / 123** | Unchanged from `port4`: 119 interior/room/bench/street PASS; 4 cooked NPC face portrait luminance shifts |
| **Cooked log audit (`port5-*/*.log`)** | **CLEAN** | `missing-usage=0`, `startup-crash=0`, `load-errors=0` |

- **Remaining items post-`port5` (not started):**
  - Anchor first-person wrist arm mesh & tilted 3D projection panel + hologram figure (`Anchor` currently renders as the screen-space panel).
  - Unstable `Span` / `Overhead` collapse geometry meshes & full multi-wave `WardenRescue` live combat playthrough QA (actors & rules wired; full end-to-end scripted playthrough still to add).
  - Minor look/QA polish: cooked NPC face portrait luminance tuning (`119/123`), full-job/vest-job bench QA script, and dedicated `Q`/`X` verb QA checks in `check_combat.py`.

---

## Earlier `port4` overnight delivery (3 Dec 2026)

- **Playable packaged build:** `~/.local/state/ward-programme/unreal-slice/builds/port4/Linux/Ashfall.sh` (**6.9 GB**; previous `port3` **6.5 GB** preserved in `builds/`).
- **What changed overnight (Waves 1–4C, all integrated green via `ue_integrate.sh`):**
  - **People (`37/37`):** fixed nearest-interactable priority so Torr and Linn win over nearby benches (`People` & `Interact`).
  - **Anchor (`66/66`):** fixed Map `Ctrl+Left/Right` navigation (`NativeOnPreviewKeyDown`), Field Slate `Escape`, and post-Anchor pointer focus on Settings; confirmed fresh Unity R17 Anchor cap heights (`7/9/10/12 px`) and reverted the temporary `x1.12` font scale back to exact `10–24 px` integer tokens.
  - **Interact (`58/58`) + bake (`i1`):** fixed `AshfallGridWidget` Enter preview key, `AshfallInteractActors` transposed `COL_DoorLeaf` matrix, `AshfallPhotoCamera` 2x `3840x2160` screenshot capture, and `FAshfallInteractHooks::PackSpeedScale` in combat; ran `ue_pass.sh interact i1` (`0` errors, baking all 6 interact point actors into `L_Ward`).
  - **Vehicles (`44/44`) & Pip (`16/16`):** stabilized Multi-trace clearance, Moving/Loading post, player-oriented `GripsOf`, `CancelMotion` movement/re-seating restore, seated `Driver` pose pinning, and `AAshfallPerson` trace ignoring so passing residents do not block crate unloading; cooked Pip meshes (`port4` includes `/Game/Ashfall/Ported/Pip` in `DefaultGame.ini`).
  - **Look2 (`123/123` uncooked):** added `FAshfallBenchLookMath::DayFillScale` (`1.0` day -> `0.10` night) modulating `look2.fill` interior lights, tuned `FILL_LIGHTS` + `ue_pass.sh interiors l2f` (`0` errors), locked targets in `look_interiors_targets.json`.
  - **Benches (`58/58`):** fixed `bench_place.py` (`ue.save(sm)`) + `ue_pass.sh benches b3` (`0` errors, saving all 50 extra `.uasset` meshes and eliminating all 100 runtime `LoadErrors`); implemented Round 2 carry spring + Q/wheel rotation + R flip, camera look/orbit/zoom/shimmy/reset (`G`/`Home`), vise swivel (`V`), and `E` fabricator-window fallback when no hands-on job is due.
  - **Atmosphere (`20/20`) & Settings:** wired `FAshfallAtmosphereQa` in `AshfallQaBridge.cpp`, live `music-volume`, `ambience-volume`, `current-track`, `next-track`, `hit-markers`, and `camera-shake` in `UI/AshfallSettings.cpp`, and live weather status (`Model.Weather`) on the HUD.
  - **Combat (`25/25`):** added HUD hit/critical/kill markers, targeted droid health bar (`FERAL SCRAP DRONE 75 / 75`), `+N XP` toast; added over-the-shoulder aim camera (`AimShoulder = 55`, `AimBoom = 210`, `AimVerticalFieldOfView = 48`), smooth armed body facing, Reduced-Motion-safe sprint/dodge FOV, and Combat Verbs (`C` Dodge with i-frames, `V` Shove, `Q` EMP Disruptor, `X` Nano Overcharge + `OpticCombatLink` eye-implant synergy).
  - **Packaged cook & QA (`60/60` Interface):** added `/Game/Ashfall/UI`, `/Game/Ashfall/Ported/Combat`, `/Game/Ashfall/Ported/Benches`, `/Game/Ashfall/Ported/Pip` to `DirectoriesToAlwaysCook` in `Config/DefaultGame.ini`; updated `check_interface.py` for DropdownField popups and Linux packaged `Saved/Config/Linux/GameUserSettings.ini` discovery.

### Full packaged QA results on `port4` (`~/.local/state/ward-programme/unreal-slice/coordinator/port4-checks.out`)

| Check | Result | Notes / Evidence |
| --- | --- | --- |
| `port4-start1/2/3` (`check_startup.py`) | **3 / 3 PASS** | `crash=0` across all 3 launches |
| `port4-slice_loop` (`check_slice_loop.py`) | **53 / 53 PASS** | Clean core loop |
| `port4-world` (`check_world.py`) | **35 / 35 PASS** | 9,594 placed instances |
| `port4-people` (`check_people.py`) | **37 / 37 PASS** | Fixed Torr & Linn (was 27/37 on `port2`/`port3`) |
| `port4-interface` (`check_interface.py`) | **60 / 60 PASS** | Rerun after fixing Linux packaged INI search path |
| `port4-stations` (`check_stations.py`) | **53 / 53 PASS** | Counter, loot, locker, bunk, Lattice, fabricator, HUD |
| `port4-anchor` (`check_anchor.py`) | **66 / 66 PASS** | All 9 apps, R17 type size match (up from 60/66 on `port3`) |
| `port4-combat` (`check_combat.py`) | **25 / 25 PASS** | Plates, droids, XP, cache, waystation, Dodge `C`, gunners |
| `port4-benches` (`check_benches.py`) | **58 / 58 PASS** | Carry, tools, camera `Z`/`G`, shots, short job |
| `port4-vehicles` (`check_vehicles.py`) | **44 / 44 PASS** | Full 147.2 m Growers cargo delivery route |
| `port4-pip` (`check_pip.py`) | **16 / 16 PASS** | Pip visible with cooked meshes |
| `port4-interact` (`check_interact.py`) | **58 / 58 PASS** | Lattice travel, lease/home, photo 1x/2x, pack set-down |
| `port4-atmosphere` (`check_atmosphere.py`) | **20 / 20 PASS** | Footsteps, music, weather, reduced motion, fires |
| `port4-look_interiors` (`check_look_interiors.py`) | **119 / 123** | All 119 interior/room/bench/street checks PASS; 4 NPC face portraits read brighter/different in cooked build (verified well-lit in `native/port4-look_interiors/cam_npcs_mira_face-{1300,2030}.png`, bands left untouched) |
| **Cooked log audit (`port4-*/*.log`)** | **CLEAN** | `missing-usage=0`, `startup-crash=0`, `load-errors=0` |

### Unity R17 vs Unreal `port4` benchmark (`unreal/evidence/slice/20261201/measure/port4-bench/results.md`)

3 alternating pairs (`unity, unreal` x 3; `0` errors across all 6 runs), 1920x1080 windowed on `:5`, `t.MaxFPS=60` in Unreal (`default` resolved to **72.89%** = `1399x787` TSR upscaled to 1080p):

| Segment | Unity R17 Shipped FPS (p50 ms) | Unity R17 Like-for-Like FPS (p50 ms) | Unreal `port4` Native 100% FPS (p50 ms) | Unreal `port4` Default 73% FPS (p50 ms) |
| --- | --- | --- | --- | --- |
| `13.0/route` | **63.13** (`16.71`) | **87.85** (`10.93`, max `116.42`, 4 >100 ms) | **43.69** (`23.02`, 0 >50 ms) | **56.25** (`16.67`, 0 >50 ms) |
| `13.0/cam_gate` | **73.47** (`13.37`) | **110.31** (`8.60`) | **46.97** (`21.18`, 0 >50 ms) | **59.99** (`16.67` / GPU `15.37`, `t.MaxFPS=60`) |
| `13.0/cam_avenue` | **51.44** (`19.50`) | **69.62** (`14.38`) | **38.91** (`25.47`, 0 >50 ms) | **50.38** (`19.43`, 0 >50 ms) |
| `13.0/cam_hill` | **52.11** (`19.23`) | **64.57** (`15.55`) | **37.50** (`26.45`, 0 >50 ms) | **50.57** (`19.36`, 0 >50 ms) |
| `20.5/route` | **47.22** (`21.00`, max `58.95`, 1 >50 ms) | **66.60** (`15.18`) | **36.63** (`27.28`, 0 >50 ms) | **48.69** (`20.26`, 0 >50 ms) |
| `20.5/cam_gate` | **67.48** (`14.76`) | **105.16** (`9.18`) | **41.12** (`23.95`, 0 >50 ms) | **54.93** (`17.47`, 0 >50 ms) |
| `20.5/cam_avenue` | **51.05** (`19.64`) | **66.04** (`15.20`) | **33.35** (`29.60`, 0 >50 ms) | **41.06** (`23.86`, 0 >50 ms) |
| `20.5/cam_hill` | **49.18** (`20.46`) | **61.19** (`16.39`) | **32.15** (`30.61`, 0 >50 ms) | **41.65** (`23.57`, 0 >50 ms) |

- **VRAM & Memory across the 3 runs:**
  - **Unity R17:** VRAM process peak **8,278–8,289 MiB** (system delta 8,347–8,416 MiB), RSS **7,712–7,844 MiB**.
  - **Unreal `port4`:** VRAM process peak **5,119–5,127 MiB** (system delta 5,189–5,232 MiB), RSS **5,050–5,173 MiB** (~3.16 GiB lower peak VRAM and ~2.6 GiB lower RSS, with 0 >50 ms frames across all Unreal runs).

- **Remaining items post-`port4` (for next session if scoped):**
  - First-person view models (held weapon arm rig, Anchor wrist arm & tilted projection, hologram figure).
  - Burn-zone runtime hazard volumes + `BurnSalvage` (22) & remaining 65 world interactables (`FreightPoint`, `FieldDataSlate`, `SurveyCairn`, `LockedSalvageCache`, `WardenRescue`).
  - Minor look/audio polish: atmosphere cirrus brightness / lamp-cookie tuning, cooked NPC face portrait luminance tuning (`port4-look_interiors` 4/123 face bands), full-job/vest-job bench playthrough QA script, and dedicated `Q`/`V`/`X` verb QA checks.

---

# Earlier handover snapshot: 2 December 2026 (evening)

Carl paused the port on 2 Dec at about 21:00 because the weekly usage limit was close. This file is for whoever
picks it up next (a fresh session with no memory of this one). Read it, then `port/README.md` (the contract), then
the State block at the top of the area notes you are about to work on.

Nothing is committed. Everything is new or changed files in the `main` checkout at `/home/teknetik/code/ao2`
(`port/`, `unreal/`, `AGENTS.md`, `.gitignore`, one Pip bridge fix). Unity is frozen at R17 and untouched except
Editor-only export code. No commit, branch switch, push or deletion of builds without Carl's word.

## 1. Where the port stands

Unreal project `unreal/Ashfall` (UE 5.9.0 preview 2 at `~/Downloads/Linux_Unreal_Engine_5.9.0_preview-2`).
Latest packaged build: `~/.local/state/ward-programme/unreal-slice/builds/port2` (2 Dec 20:05, 6.1 GB). It holds the
tree as it was at 20:05, so it lacks what was integrated afterwards (see `unreal-slice/integrate.log`): the four new
Anchor apps, the cirrus fix, the last vehicle and bench fixes and the interact area. Package again before judging those. Carl played only the 1 Dec slice build; he has not
played `port1` or `port2`.

| Area | State | Last real-input check | Notes file |
| --- | --- | --- | --- |
| World (city, Outer Berms, everything beyond) | done, one level `L_Ward`, 9,594 placed instances | `check_world.py` 35/35 on port1 | `NOTES-world.md` |
| People (54, animation, routes, barks, conversation camera) | done | `check_people.py` 36/37 (the one failure was an interface log line, since fixed) | `NOTES-people.md` |
| Session core (inventory, equipment, hotbar, orders, errands, survival, crafting model, save) | done | 270/270 automation tests | `NOTES-session.md` |
| Interface foundation (kit, HUD, dialogue, counter, menu, pause, settings, credits, cues) | done | `check_interface.py` 60/60 | `NOTES-interface.md` |
| Station screens (counter gaps, loot, locker, bunk, Lattice grid, fabricator, bench HUD, knock-down, photo overlay) | done | `check_stations.py` 53/53, `check_slice_loop.py` 53/53 | `NOTES-stations.md` |
| Anchor wrist workspace + HUD completion | all nine apps in the tree (Inventory, Equipment, Implants, Stats, Journal, Craft, Map, Diagnostics, Assistant) with the device HUD blocks, Drop, the Lattice and Slate modals and map discovery; `Ashfall.Ui` 33/33 | `check_anchor.py` 58/66 on `anchor5`; fixes for the eight failures are integrated but not rerun (it was 51/51 on the first five apps) | `NOTES-anchor.md` |
| Combat (rules, player combat, droids, bolts, encounters, loot, range, waystation) | first round done | `check_combat.py` 24/24 | `NOTES-combat.md` |
| Assembly benches (Brann, Torr, fabrication) | round one done and in the tree (`Ashfall.Assembly` 28/28). Round two is only started: mechanism code, vise swivel and tutor are in staging and have NEVER been built; 50 missing part meshes, 29 mechanism clip curves and Brann's 88 tutor lines are exported but not imported (the `benches` step must be re-run); hands and camera feel, sound mix and a job played to its end are not done | `check_benches.py` 55/56 on `benches19` (the failure is lighting) | `NOTES-benches.md` |
| Vehicles (Yard Mule, Road Hauler), cargo missions, Pip | all in the tree, nothing left in staging; tests 70/70 | `check_vehicles.py` 30/44 on `veh9` (best 31/44); fixes for the crate approach and the wheel rays are in the tree but not rerun. `check_pip.py` 16/16 on `pip1`, but Pip was invisible in its frames because his meshes had never been saved; the vehicles pass has saved them since, not rerun | `NOTES-vehicles.md` |
| Audio mix, footsteps, weather, ambient effects, sky | 21 files in the tree, tests 30/30; the white shape in the Berms sky is fixed (it was the cirrus layer of the sky dome) | `check_atmosphere.py` 17/20; the fix for the three failures is integrated but not rerun | `NOTES-atmosphere.md` |
| Second look pass (interiors, skin, night faces, Basic General sign) | started 20:20 | none yet | `NOTES-look2.md` |
| World interactions (Lattice Jack and travel, home, photo camera, pack set-down, order and errand interactions) | first pass in the tree, tests 9/9. 68 of Unity's 133 interactable instances now exist in Unreal across all areas | `check_interact.py` 21 of 45 on `interact1`: the Jack, the grid and photo-mode flying work; Enter does not travel to the relay, the door collider is not found, and E beside Linn does not start her conversation, so the lease and every home step after it fail | `NOTES-interact.md` |
| Not started | first-person view models (and with them the Anchor's wrist and tilted panel), aim camera, hit/kill markers and droid health bars on the HUD, burn zones, dodge/shove/EMP/overcharge, final Unity-versus-Unreal measurement | | |

Cost, whole world in one level on the RTX 3060 (port1, single run each): city 32.6-49.9 fps at 100 % screen
percentage (worst: hill at 20:30), 42-68 fps at the 73 % upscaled default; Berms 39-49 / 55-68 fps; about 5.2 GB VRAM.
The 54 people cost 0.4-0.7 ms. Nothing added since then (combat, vehicles, effects, HUD) has been measured.

Rodin replacements: on for the Berms relay, one scrap heap, roadside scrap and the yard mechanic; installed but off
(switchable in `replacements.json`) for mission terminals, ring gate, East Gate arches, hill billboard, second scrap
heap, depot litter, Nadje, Pell and Oren (their Rodin clip set has no talk or work motion).

**Real-input checks on the packaged `port2`** (2 Dec 21:03-21:28, `unreal-slice/coordinator/port2-checks.out`,
evidence under `unreal-slice/native/port2-<check>/`): slice loop 53/53, world 35/35, stations 53/53; people 27/37
(it was 36/37 on port1: not analysed, look at this first), interface 52/60 (60/60 uncooked), anchor 48/58, combat
17/19 (24/24 uncooked), benches 52/54, vehicles 30/44. No startup crash and no missing-material warning in any cooked
log, across 7 startup launches and these 9 runs. The failures have not been analysed: some will be packaged-only
defects, some checks that assume an uncooked run.

**`port3` (2 Dec 22:17, 6.5 GB) is the newest package and the one to play**: the tree as it stood when work stopped
(all nine Anchor apps, the cirrus fix, Pip's meshes, the last vehicle fixes, the interact area). On it: 3 startups
clean, slice loop 53/53, world 35/35, people 27/37, anchor 60/66 (`unreal-slice/coordinator/port3-checks.out`,
evidence `unreal-slice/native/port3-*`). The other checks were not run on it.
- People 27/37 on both packages, and it is a real defect: **the player cannot talk to Torr or Linn.** At Torr the
  prompt reads "Use the bench" (his helmet bench, `Bench Torr bench jobs/FieldHelmetBench`, wins the nearest-target
  choice over him); at Linn no "Talk to Linn" prompt appears at all (the interact check saw the same). Fix the
  nearest-interactable rule against Unity's `GameSession.Nearest` (and whatever sits at Linn's spot) before anything
  else in the home or armour chains can be played.
- Anchor 60/66: Ctrl+Right sticks on the Map app, Esc does not close the Field Slate, and a pointer click on
  Settings after using the Anchor does nothing.

## 2. Open defects that a player would see (most important first)

1. **Interiors are far too dark.** Mira's booth under the conversation camera reads about 6 of 255 against about 65
   in the matching Unity frame; Brann's bench 12-17, lit only by the cyan bench screen; the fabrication bench corner 7.
   **Cause found:** Unity's ambient light ignores walls and roofs, so a covered room gets the whole sky; Lumen blocks
   it. Exposure is not the cause. At 13:00: booth 15 against Unity's 42, Brann's shop 10 against 40, the home 6
   against 37. Lumen skylight leaking alone reached only 50-77 % of Unity indoors, so rooms need their own ambient or
   fill lights. Kept: the Basic General sign and nine other lamp materials now glow at night (sign 36.3 against
   Unity's 36.8). Rolled back cleanly (pass `l2-rollback`, 0 errors): the leak volumes, lamp scale and character
   material changes. Staged, not integrated: the bench lamp component.
   The look agent had tried three settings of an interior light-leak and room-tint scheme with lamp and night-actor
   terms (its first iteration matched Unity's street night faces: Vex 42 against 48.6, Linn 48 against 48.7), had a
   bench lamp component staged but not built, and was rolling its unfinished level changes back when work stopped
   (pass `l2-rollback`). Read `NOTES-look2.md` first; frames are in `unreal/evidence/port/20261202/look2/`.
2. **Lettering size: probably not a defect.** The station, Anchor and bench sheets were compared with Unity frames
   from 22-25 Nov, taken before Unity's interface type was reduced; R17 uses the reduced tokens (body 12 px) and the
   anchor agent measured cap heights within 1 px of R17-era frames. Confirm with one fresh R17 capture, and undo the
   x1.12 type scale it had added to the Anchor panel if that holds (`NOTES-anchor.md`).
3. **The white jagged shape in the Berms sky is fixed** (cirrus coverage in `M_AshfallSkyLayers` saturated into a
   solid sheet; before and after frames in `unreal/evidence/port/20261202/atmosphere/cirrus-fix/`). `port2` was
   packaged before the fix and still shows it. Cirrus is now very faint: judge it against Unity.
4. **The Anchor panel is flat on screen.** Unity shows a first-person arm, the wrist device and a tilted projection;
   that needs the first-person view-model wave. Also missing: hologram figure.
5. **Combat feedback**: no hit, critical or kill markers, no droid health bars, no kill burst, no holster on the belt,
   no over-the-shoulder aim camera. Combat reads input by polling keys as a stopgap.
6. **Benches**: mechanisms do not move, the carried part has no spring or rotation, 50 part meshes are exported but
   not yet imported, no job has been played to its end.
   **Home**: Linn's conversation does not open from the interact check, so the lease, door, locker and bunk are
   untested in play.
7. From the first look pass, still open: no stars or cirrus, flat skin shading, Basic General sign unlit at night.

## 3. The startup crash (uncooked runs only, as far as tested)

About 1 uncooked launch in 6 dies at about frame 3 with SIGSEGV in
`FReadOnlyMeshDrawSingleShaderBindings::SetShaderBindings` (under `Nanite::RecordShadingParameters` or
`FMeshDrawCommand::SubmitDrawBegin`, on a render task thread). First seen once on 2 Dec 00:16; frequent after the
vehicles and combat placement passes at 10:28. Tested and ruled out as fixes: `r.Nanite.ParallelBasePassBuild=0`
(crash moves to the ordinary mesh path), `r.MeshDrawCommands.AllowOnDemandShaderCreation=0` (1 crash in 8),
`gc.CollectGarbageEveryFrame=1` (1 in 5, so not an object lifetime bug), combat assets not loaded (2 in 5). The game
code has no runtime material edits and no background-thread work. **The packaged build `port2` started cleanly 7
times out of 7.** Working rule: an uncooked run that dies there is retried once; check scripts stop within 20 s of the
game dying. If it ever shows in a packaged build it becomes urgent. Series tool:
`unreal-slice/coordinator/startup_series.sh PREFIX COUNT [ATHEN_EXTRA_ARGS=-dpcvars=...]`.

## 4. How the work is run (all of this is in `port/README.md` section 7)

- Wrappers in `~/.local/state/ward-programme/unreal-slice/` (README there): `ue_build.sh`, `ue_test.sh`,
  `ue_pass.sh STEPS TAG` (headless importer steps), `ue_game.sh TAG SCRIPT` (uncooked game on display :5),
  `ue_package.sh NAME`, `ue_native_check.sh NAME SCRIPT BUILD` (packaged). One heavy job at a time on the shared lock;
  a check is capped at 900 s. Check scripts live in `unreal/Ashfall/Tools/qa/check_*.py` and use real keyboard and mouse.
- **C++ reaches `unreal/Ashfall/Source` only through `ue_integrate.sh <area>`.** Each area stages files under
  `unreal-slice/<area>/staging/` (a mirror of `Source/Ashfall`); the script copies them in under the lock, builds the
  editor and game targets, and keeps the change or restores the last green snapshot (`unreal-slice/green/Source`).
  History: `unreal-slice/integrate.log`. Areas: interface, anchor, stations, combat, benches, vehicles, atmosphere,
  people, interact, look. The tree was green and equal to the snapshot at 21:00 on 2 Dec.
- After any `place` step the level needs these steps re-run in order: `people`, `replacements`, `vehicles`,
  `combat`, `benches`, the atmosphere step and the interact step (each notes file says its own).
- Agents were Opus subagents with disjoint file ownership; seven or eight at once use a whole 5-hour allowance in
  about 90 minutes and are cut off without warning, which is why every area keeps a State block and stages its work.
  Four or five at once, each finishing a piece before the next starts, wasted less.
- Desktop crashes on 1-2 Dec were the graphics card's 256 MiB BAR1 window running out; a Chrome tab on the desktop is
  the main user of it, Unreal maps 12 MiB (`NOTES-bar1.md`). The wrappers hold back and kill GPU jobs only.

## 5. Waiting on Carl

1. **Old packages to delete** (a deletion by the agent was refused by the permission check, so it needs his yes),
   all under `~/.local/state/ward-programme/unreal-slice/builds/`: `port1.replaced-20261202T052154`,
   `port1.replaced-20261202T061515`, `port1.replaced-20261202T101716` (about 18 GB), `slice3` (4.1 GB), `port1` (6 GB) and `port2`
   (6.1 GB) now that `port3` exists. `ue_package.sh` leaves a 6 GB `.replaced-*` copy every time it
   replaces a build, so package under a new name or get a standing yes.
2. **The Chrome tab** that fills the graphics card's mapping window (options in `NOTES-bar1.md`).
3. **Play `port3`**: `builds/port3/Linux/Ashfall.sh` (`port2` is superseded).
4. The 1Password hook cannot validate the project's `.env` files (reported on every command all session).

## 6. Picking it up next week, in order

1. Machine: `nvidia-smi -q | grep -A3 "BAR1 Memory Usage"` (idle is about 62 MiB); restart the watchdog if needed
   (AGENTS.md section 8); `diff -rq unreal/Ashfall/Source ~/.local/state/ward-programme/unreal-slice/green/Source`
   must print nothing; `ue_build.sh` then `ue_build.sh Ashfall Development` must be green.
2. Read `~/.local/state/ward-programme/unreal-slice/coordinator/port2-checks.out`: the real-input checks on the
   packaged `port2` were started at 21:05 on 2 Dec as a detached job (slice loop, world, people, interface, anchor,
   stations, combat, benches, vehicles, and a scan of the cooked logs). Per-check evidence is under
   `unreal-slice/native/port2-<check>/`. If the file is missing or incomplete, run
   `unreal-slice/coordinator/packaged_checks.sh port2`.
3. Fix the visible defects in section 2 in that order: interiors lighting (look), lettering scale (anchor), the sky
   effect (atmosphere). Each has a notes file with the next three steps.
4. Finish the areas in flight: anchor (four apps and the Field Slate), vehicles and Pip (checks to green, frames),
   benches round two, atmosphere (mix, footsteps, weather, effects, sky), interact (Lattice Jack, home, photo mode,
   pack set-down, order interactions).
5. Then the waves not started: first-person view models with the Anchor wrist and aim camera; HUD combat feedback;
   dodge, shove, EMP, overcharge; burn zones; wire the hooks each notes file lists under "Hooks wanted".
6. Package, run every check on the package, measure cost again (three alternating runs against Unity R17 at
   `cam_hill`, `cam_avenue`, `cam_gate`, 13:00 and 20:30, at 100 % and at the upscaled default), write the
   Unity-versus-Unreal memo, and hand Carl a build to play.

## 7. Evidence worth opening first

- `unreal/evidence/port/20261202/interface/sheets/` (hud-day, trade), `.../anchor/sheets/` (inventory,
  equipment-armour), `.../stations/sheets/` (16 sheets), `.../benches/bench-compare-unity-left-unreal-right.jpg`,
  `.../combat/compare-1-bolts-gunners-pistol.jpg`, `.../replacements/sheets2/`, `.../people/replacements/`.
- `unreal-slice/native/port1-measure3/results.md` (cost table), `unreal/evidence/port/20261202/bar1/` (crash cause).

If this same session is continued, the subagents can be resumed by message with their ids: world
`af2b876f3657c28f8`, people `a8c3628e42a404190`, interface `acf1dc5e33ecd2842`, stations `aca64c00ee78d9db2`, anchor
`a003d66331039e824`, combat runtime `adca9a565d27667f0`, benches `a9f7badc41df8c38d`, vehicles `a777697448ad4ae06`,
atmosphere `a81bcad9c871d83f4`, look `a3dab9d8960347939`, interact `a4dc21e48d78cca70`. Their contexts are large; a
fresh agent briefed from the notes file is usually cheaper.
