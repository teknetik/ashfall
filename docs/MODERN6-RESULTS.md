# Ashfall `modern6` Results — Wave 2 UE 5.9 Features & Final Promotion Candidate

Date: 2026-12-06  
Packaged Build: `~/.local/state/ward-programme/unreal-slice/builds/modern6` (`8.3G`, `ue_package.sh modern6` `rc=0`)  
Wave 1 Baseline: [`docs/MODERN5-RESULTS.md`](./MODERN5-RESULTS.md)

## 1. Wave 2 Deliverables Implemented
1. **Audio-Envelope RigLogic Lip-Sync & Expanded Motion Matching (`lipsync-mm`):**
   - Extended `UAshfallMetaHumanFaceAnimInstance` (`AshfallMetaHumanFaceAnimInstance.{h,cpp}`) with `FAshfallAudioLipSyncMath` + `SetSpeechAudioEnvelope` / `ResetSpeechAudioEnvelope` / `StepLipSync`, wired into `AAshfallPerson` (`BeginPlay`, `StopVoice`, `StopBark`) via `UAudioComponent::OnAudioSingleEnvelopeValueNative` (plus cadence fallback during non-voiced talk).
   - Expanded `PSD_AshfallMetaHumanLocomotion` (`metahuman-motion-matching`) to **`30` locomotion clips** (`idle: 3`, `start: 5`, `stop: 4`, `pivot: 5`, `strafe: 7`, `steady: 6`) and re-wired `ABP_AshfallPersonMetaHuman` & `ABP_AshfallPlayerMetaHuman` (`0` errors).
2. **UMG Retainer Box Diegetic Glass UI (`ui-wbp`):**
   - Created `/Game/Ashfall/UI/Materials/M_UI_DiegeticGlass` (`MD_UI`, `BLEND_TRANSLUCENT`, `0` compile errors under `--rhi`), `/Game/Ashfall/UI/Materials/MI_UI_DiegeticGlass`, and Widget Blueprints `WBP_AshfallHudChrome` & `WBP_AshfallModalBackdrop`.
   - Added `UAshfallDiegeticPanel` (`AshfallDiegeticPanel.{h,cpp}`) with `SetDiegeticIntensity`, `SetGlitchPulse`, and zero-overhead pass-through fallback, preserving all HUD/modal widget IDs and rects (`check_interface` `60/60`, `check_anchor` `72/72`).
3. **GPU Device Profiles & Outer Berms Streaming / HLOD Readiness (`world-streaming`):**
   - Added [`unreal/Ashfall/Config/DefaultDeviceProfiles.ini`](../unreal/Ashfall/Config/DefaultDeviceProfiles.ini) (`[Linux DeviceProfile]`, `[Linux_12GB DeviceProfile]` keeping Dawn's 12 GB RTX 3060 `<= 6,144 MiB` budget, plus `[Linux_HighVRAM DeviceProfile]` unblocking 16 GB+ `@Cine` pools).
   - Executed `world-streaming` (`modern6-stream`, `0` errors): distance-culled **`1,736`** small Outer Berms scatter instances (`709` DF disabled, `53` small prop shadows off), leaving all gates, NPCs, droids, vehicles, landmarks, and `Ashfall.PerimeterPatch` bays intact; audited `13` HLOD candidate clusters in [`docs/WORLD-STREAMING.md`](./WORLD-STREAMING.md).
4. **Skippable `LevelSequence` Story Beats (`sequencer-beats`):**
   - Created `LS_WardenIntro` (`6.0 s`), `LS_SpanCollapse` (`4.0 s`), and `LS_WardenRescue` (`5.5 s`) under `/Game/Ashfall/Cinematics/` (`spawnable_editor`, camera cut + transform tracks, `0` errors).
   - Built `UAshfallSequenceDirector` (`AshfallSequenceDirector.{h,cpp}`) wired to `AAshfallBurnUnstableHazard::Collapse()` (`EAshfallStoryBeat::SpanCollapse`) and `UAshfallCinematicSubsystem::SkipSequence()`, automatically bypassed whenever `-athen-qa` or `GIsAutomationTesting` is active.
5. **Incremental `AshfallUnitySpace` Shim Cleanup (`unity-shim-cleanup`):**
   - Removed per-tick `FAshfallUnitySpace` round-trip conversions in `AAshfallDroidBolt::Tick` / `HitPlayer` / `Burst` (`AshfallDroidBolt.cpp`) in favor of native UE centimeter vector math, while keeping JSON/data serialization contracts intact.

## 2. Automated Passes & Tests
| Suite / Pass | Result | Details |
| --- | --- | --- |
| `ue_pass.sh metahuman-motion-matching modern6-mm` | `rc=0` (`0` errors) | `30` assets in `PSD_AshfallMetaHumanLocomotion`, both ABPs wired |
| `ue_pass.sh ui-diegetic modern6-ui --rhi` | `rc=0` (`0` errors) | `M_UI_DiegeticGlass`, `MI_UI_DiegeticGlass`, 2 `WBP_*` assets |
| `ue_pass.sh sequencer-setup modern6-seq` | `rc=0` (`0` errors) | `3/3` `LS_*` LevelSequences created & saved |
| `ue_pass.sh world-streaming modern6-stream` | `rc=0` (`0` errors) | `1,736` Outer Berms scatter instances culled, `13` HLOD clusters |
| `python3 -m unittest discover -s unreal/Ashfall/Tools/tests` | `130` run (`OK`, `1` pre-existing skip) | All Python unit tests pass |
| `ue_test.sh ... modern6-tests` | `222/222` PASS (`0` fail) | Full `DebugInspector`, `LivingCity`, `Chaos`, `MotionMatching`, `Face`, `Sequence`, `Diegetic`, `Audio`, `Combat`, `Ui`, `Perf`, etc. |

## 3. Packaged QA & Benchmark (`builds/modern6` — `15/15` Pass)
| Check | Result | Output |
| --- | --- | --- |
| `check_startup.py` (`modern6-start1`) | `1/1 PASS` | `native/modern6-start1` |
| `check_startup.py ATHEN_BERMS=1` (`modern6-start2`) | `2/2 PASS` (`assetsWarm: true`) | `native/modern6-start2` |
| `check_people.py` (`modern6-people`) | `37/37 PASS` (`0` log errors) | `native/modern6-people` |
| `check_slice_loop.py` (`modern6-slice_loop`) | `53/53 PASS` (`0` tick warnings) | `native/modern6-slice_loop` |
| `check_vehicles.py` (`modern6-vehicles`) | `44/44 passed` | `native/modern6-vehicles` |
| `check_interact.py` (`modern6-interact`) | `58/58 PASS` | `native/modern6-interact` |
| `check_combat.py` (`modern6-combat`) | `29/29 PASS` | `native/modern6-combat` |
| `check_interface.py` (`modern6-interface`) | `60/60 PASS` | `native/modern6-interface` |
| `check_anchor.py` (`modern6-anchor`) | `72/72 PASS` | `native/modern6-anchor` |
| `check_atmosphere.py` (`modern6-atmosphere`) | `20/20 PASS` | `native/modern6-atmosphere` |
| `check_berms_world.py` (`modern6-berms`) | `13/13 PASS` | `native/modern6-berms` |
| `check_warden_rescue.py` (`modern6-warden_rescue`) | `11/11 PASS` | `native/modern6-warden_rescue` |
| `check_pip.py` (`modern6-pip`) | `16/16 passed` | `native/modern6-pip` |
| `check_debug_inspector.py` (`modern6-inspector`) | `3/3 PASS` (`F8` + `Shift+F8` JSON) | `native/modern6-inspector` |
| `measure_world.py` (`modern6-measure-world`) | `rc=0` | `native/modern6-measure-world` |

- **VRAM & Memory (`modern6-measure-world`):**
  - Desktop baseline `3,331 MiB`, system peak `9,104 MiB`, **game VRAM peak `~5,773 MiB`** (`<= 6,144 MiB` target on RTX 3060).
  - Process RAM RSS: `4.44–4.47 GB`.
- **FPS (`default` `72.89%` scaling vs `native100` at 13:00):**
  - `cam_gate`: **`42.10 FPS`** (`default`) / `35.32 FPS` (`native100`) *(vs `modern5`: 40.64 / 33.87)*
  - `cam_avenue`: **`38.06 FPS`** (`default`) / `30.85 FPS` (`native100`) *(vs `modern5`: 36.66 / 29.52)*
  - `cam_hill`: **`36.81 FPS`** (`default`) / `28.97 FPS` (`native100`) *(vs `modern5`: 34.78 / 27.57)*
  - `cam_bv_long_gate`: **`46.90 FPS`** (`default`) / `35.31 FPS` (`native100`) *(vs `modern5`: 44.78 / 34.31)*
  - `cam_bv_scrapper_waystation`: **`49.53 FPS`** (`default`) / `36.91 FPS` (`native100`) *(vs `modern5`: 47.48 / 36.20)*
  - `cam_nextlevel_reaper_den`: **`53.05 FPS`** (`default`) / `38.38 FPS` (`native100`) *(vs `modern5`: 50.52 / 37.45)*
