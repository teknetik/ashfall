# Unreal assembly benches and fabrication: notes, deviations and open issues

Area (benches agent, from 2 Dec 2026): `Source/Ashfall/Assembly/`, `Source/Ashfall/Tests/AshfallAssembly*Tests.cpp`,
`Content/Python/ashfall/bench_*.py`, `port/export/benches/`, `Content/Ashfall/Data/Json/benches/`, `Tools/qa/check_benches.py`,
this file. Staging: `~/.local/state/ward-programme/unreal-slice/benches/staging/` (mirrors Source; `last-green/` = last
compiling set).

## State / next steps

(kept current after every milestone)

**4 Dec 2026 (Wave 7 armour `StationId`, bench audio mix, and `port8` certification).**
- Fixed `Repairs armoury interior/Armour bench (vest)` and `(plate repair)` `StationId` resolution in `Assembly/AshfallBenchState.cpp`: overrides exported `"station_field_fabricator"` -> `"station_armour_bench"` when `Out.InstancePath` contains `"Armour bench"` or `Out.RecipeAssetPath` contains `"field_vest"`. Added regression unit test `FAshfallBenchArmourStationId` (`Ashfall.Assembly.Job.ArmourBenchResolvesToArmourStation`) in `Tests/AshfallAssemblyJobTests.cpp`.
- Upgraded `Assembly/AshfallAssemblyBench.cpp` `PlayEvent` to load `AssemblyAudioTable.json` + `ArmourBenchAudioTable.json` (+ `Layout->AudioTableAssetPath`) per-event `{ Clips, Volume, PitchMin, PitchMax, LastIndex }` with non-repeating random clip selection and randomized pitch.
- Fixed `Tools/qa/check_bench_full_jobs.py` (removed duplicate upfront `grant_grip()` and `force=True` on Torr's Vest bench); integrated `ue_integrate.sh benches` green, `ue_test.sh Ashfall.Assembly+...` **59/59 PASS**, and packaged **`port8`** checks passed **3/3** on `port8-bench_full_jobs` (`s0..s7` 186 steps Fine/0.92 + non-detached Torr `v0..v8` 113 steps Fine/0.92 with `vestBefore=0, vestAfter=1`) and **58/58 PASS** on `port8-benches` (`rc=0`, 0 cooked log errors).

**3 Dec 2026 (Wave 6 full-job QA script & `port6` run).**
- Added `Tools/qa/check_bench_full_jobs.py` exercising both Brann's Stabilised Pistol Grip (`Steady Hands bench`, `s0..s7`) and Torr's Field Vest (`Repairs armoury interior/Armour bench (vest)`, `v0..v8`) dynamically through every open stage.
- Verified on packaged `port6-bench_full_jobs` (**2/3** checks): game startup PASS; Brann Grip `s0..s7` (186 steps, `Fine`, score `0.92`, `0` faults) PASS; Torr Vest `v0..v8` (113 steps, `Fine`, score `0.92`, `0` faults) completed all 9 stages, while `vestAfter` remained `0` because `dev.assembly.open(..., force=True)` uses a detached QA sitting that skips inventory output grant (follow-up: run Vest non-detached with `force=False` to verify pack item grant too). `port5-benches` (`check_benches.py`) passed **58/58**; unchanged in `port6`.

**3 Dec 2026 (Wave 4B Round 2 feel + E Fabricator fallback verified).**
- Integrated via `ue_integrate.sh benches` (exit 0, both targets green):
  - Critically-damped carry spring + Q/wheel rotation + R flip on carried parts,
  - Camera look/orbit/zoom/shimmy/reset (`G`/`Home`) + vise swivel (`V`) + `QaSnapshot` camera fields,
  - `E` Fabricator-window fallback in `AAshfallAssemblyBench::Interact` when no hands-on bench job is due.
- Verified: `wave4bc-tests` (`Ashfall.Assembly+Ashfall.Combat+Ashfall.Ui`) **144/144 PASS** (`rc=0`); `benches21` (`check_benches.py` including `Z` zoom and `G` reset) **58/58 PASS** (`rc=0`, **0 `LoadErrors`**).

**3 Dec 2026 (Wave 4A mesh/cook fix).**
- Fixed `Content/Python/ashfall/bench_place.py:74` to call `ue.save(sm)` on all 50 extra imported bench meshes and ran `ue_pass.sh benches b3` (`rc=0`, 0 errors), saving all 50 `.uasset` files in `/Game/Ashfall/Ported/Benches/Meshes/` and eliminating the 100 `LoadErrors` seen in runtime `game.log`s (confirmed **0 `LoadErrors`** in `wave4a-atmo`, `wave4a-iface2`, and `wave4a-combat3`).
- Added `/Game/Ashfall/Ported/Benches` to `DirectoriesToAlwaysCook` in `Config/DefaultGame.ini` for `port4` packaging.

**3 Dec 2026, 00:19.**
- **In the tree (green, both targets):** Round 2 mechanism curves, vise swivel, and Brann tutor code integrated via
  `ue_integrate.sh benches` (fixed `FString(KV.Key)` in `AshfallAssemblyBench.cpp` and `-Wshadow` in
  `AshfallBenchState.cpp`). Tests `ue_test.sh Ashfall.Assembly benches2` **28/28 PASS**.
- **Data & meshes imported (`ue_pass.sh benches b2`, 0 errors):** 9 benches, 1013 parts, 1061 meshes (`meshMissing: 0`,
  `extraImported: 50`), `bench.path:<path>` tagged, `bench_tutor_lines.json` copied.
- **Last GPU check (`benches20`, `unreal/evidence/slice/20261201/game-run/benches20/`):** **56/56 PASS**! Brann's
  "Use the bench." opens the bench (`people` priority fix) and the fabrication bench lighting passes (`l2e` fix).
  Inspected `bench_shot_vise.png`: vise jaw clamps the pistol frame and Brann's tutor caption displays.

Round two remaining items:
1. Hands, view and keyboard: carry spring, pull-in and Q/E rotation (`SeatVerb.Tick`, AssemblyVerbs.cs 245-400),
   look/orbit/zoom/side-step camera controls (`AssemblyCameraRig.cs`), card aim pose and holes, arrow-key focus ring.
2. Sound mix (clip choice, pitch, volume).
3. A full-job play through to the end and the vest job, plus the end-of-job checks.

Next steps:
1. Implement carry spring/pull-in/rotation and camera look/orbit/zoom/side-step in `benches/staging/` ->
   `ue_integrate.sh benches` -> `ue_test.sh Ashfall.Assembly`.
2. Add full-job / vest-job end-to-end checks in `check_benches.py` and re-run `ue_game.sh`.

Done (in Source, tested where stated):
- Job rules: step graph, verbs' preconditions, faults/recoveries, grading, blob save/resume, waits + top-up,
  first-build help, leave step, abandon, hand-over through `FAshfallCraftingModel` (tests 28/28).
- Bench in the world: importer step `benches` (real art, 1013 movable part components), poses solved in Unity bench
  space from the exported part/marker matrices (real art's own axes, no stand-ins), camera on the cam_bench_* shots with
  Unity's ShotFor fallback to work/wide, the 18 Bench actions + K pin, picking on screen, carry and seat, the six verbs,
  bit swap (R) and tool modes, blocked/mode faults, wipe masks, audio events and voice lines (first clip of each event).
- Entry points: Brann's/Torr's `fabricator` dialogue action -> bench (hook), E at a bench, `OpenForRecipe` for the
  fabricator's Build by hand (used by the stations agent), `dev.assembly.*` with Unity's names + `firstBuild`.
- check_benches.py: real mouse/keys for pickup, seat, tool, fault, circles, Escape/resume, shots, short job, timed craft.

Open (with size): carry spring/pull-in and Q/E rotation of a carried part (~150 lines); vise swivel and look/orbit/zoom
camera controls (V, right mouse, Z/C, A/E: actions are bound, nothing reads them yet, ~250); aim pose for the test
card and card holes (~150); focus ring over every usable object (keyboard play beyond Tab over open work, ~100);
param animation for clip-driven mechanisms (vise jaw, latches: clips not exported, needs the world exporter);
Brann's tutor captions beyond the audio-table lines (Tutor/ ~400); 89 part meshes not exported; bench lighting.

## Hooks needed from other areas (exact call sites)

- (Done differently, 10:20: routed through the session subsystem's QA entry points, no Qa/ edit.) Was: **Qa/AshfallQaBridge.cpp (core)**, next to the people subsystem's two calls (lines ~495 and ~1141):
  `if (UAshfallBenchSubsystem* B = World ? World->GetSubsystem<UAshfallBenchSubsystem>() : nullptr) { if (B->HandleQaCommand(Action, Command, OutError)) { return OutError.IsEmpty(); } }`
  and `if (const UAshfallBenchSubsystem* B = World ? World->GetSubsystem<UAshfallBenchSubsystem>() : nullptr) { B->AppendQaSnapshot(Root); }`
  (+ `#include "Assembly/AshfallBenchSubsystem.h"`). Snapshot key `assembly`; screen points are top-left pixels.
- **place_scene.py (world)**: the `benches` step removes the place step's ISM containers of the five bench roots and
  re-places their renderers itself (parts movable, the rest static "Bench dressing"). Run `benches` after `place`.
  Cleaner later: `place` skips those roots.
- **Interface (UI)**: the fabricator screen's "Build by hand" calls `UAshfallBenchSubsystem::OpenForRecipe(recipeId)`;
  its timed crafts need `FAshfallCraftTimer::Update` wired (session core note) - check_benches' last check waits for it.

## For the interface agent (queries and events)

`UAshfallBenchSubsystem::OpenBench()` -> `AAshfallAssemblyBench*` (null = none open). On it: `ActionLine()`, `CueText()`,
`Gauge()`, `HeldPart()`, `HeldTool()`, `ShotNow()`, `GetSession()`; on the session: `Job()` (StageIndex, Stage()->Label,
Recipe().Stages, State(step), OpenActions(), Score(), Quality(), Faults()), `NextAction()`, `HintLevel()`, `LastNotice()`,
`WaitingNotice()`, `LastResult()`, `FirstBuild()`, `LastHelpCaption()`; events `OnLine` (caption: speaker/text/clip),
`OnNotice`, `OnActionDone`, `OnFaulted`, `OnStage`, `OnHint(level, action)`, `OnPhase`. The bench draws no HUD of its own;
the pin toggle is `FAshfallCraftingModel::SetPinnedRecipe`. Modal: `EAshfallModal::Assembly` while open.

## Frames to compare with Unity (when the hold allows)

check_benches captures `bench_enter` and one `bench_shot_<name>` per cam_bench_* shot of the Steady Hands bench (Unity
review cameras `Steady Hands bench review cameras/cam_bench_*`, 18), at 13:00. Unity side: the same names through
`dev.assembly.shot` on R17. Look for: part placement on the REAL art axis (+Y), pistol in the entry pad, tools in the roll.

## Translation counts (Unity test file -> Ashfall.Assembly.*)

| Unity file | translated | not translated (why) |
| --- | --- | --- |
| AssemblyJobTests.cs (11) | 11 | - |
| (verbs, new) AshfallAssemblyVerbTests | 6 | screen-space rules; the C# turn-circle and resistance tests translated |
| SteadyHandsFirstBuildTests.cs (7) | 3 (Legacy..., BrannsWork..., Later builds + first build in a session) | TheWholeFirstBuildPlaysThroughOnTheRealBench, ShortFittingResumesAtTheServo... (opening job layout + bot), TheCraftingSystemSaysWhichBuildItIs (needs a crafting model rig), BrannsFirstBuildAndServoDialogueAreVoiced (clip assets) |
| AssemblyBenchTests.cs (20 + 1) | 8 logic halves (built from data, stepping back, abandon, leave finishes, hints x2, wipes, mistakes) | the bot/mouse/keyboard plays, carry spring, turn circles, sight checks, HUD layout, audio stroke (need verbs/actor/UI) |
| Others (BenchTutor, BenchPlaytest, BenchVisibility, ArmourVestOrder, ArmourBench*) | 0 | not started |

## Data

Source of truth now (world agent's export, copied by the importer's data step to `Content/Ashfall/Data/Json/assembly/`):
`port/data/assembly/<recipe>.json` (wrapped: `{schema, source, data, sourceHash, openingJob}`; the loader reads `data`),
`AssemblySettings.json`, the audio tables, `text/SteadyHandsFieldFit.json` (opening job: `OpeningJob = "text/SteadyHandsFieldFit"`).
My reader's own recipe copies are no longer written (`--recipes` to compare).

Still missing from the export (read by `bench_unity_export.py` from the prefabs; please add to the exporter):
- Per bench prefab instance: AssemblyBench (stationId, roles, surface, reach, lamps, wipeIds), AssemblySession fields, every
  AssemblyPart / AssemblyMarker / AssemblyParam **including inactive objects**, with local matrices, path points and the
  bench root's world matrix; the cam_bench_* cameras per bench (only active ones are in scene.json).
- Meshes of inactive bench renderers: 36 of 214 Steady Hands renderer meshes, 2-7 per other bench, are not in `port/export/meshes`.
- AssemblyParam animation clips (vise jaw and others with `clip`): not exported, so those mechanisms cannot move yet.

## Deviations

1. Tests use the installed Steady Hands bench layout (real art ids), not `SteadyHandsBenchStandIns.prefab`.
2. System.Random becomes FRandomStream with the same seeds (different orders, same asserted properties).
3. Wipe `Set(share)` uses a stable sort of the same ranks (C# Array.Sort is unstable); only coverage counts are specified.
4. The session's AssemblyCraftLink is folded into `FAshfallAssemblySession` (crafting model pointer; null = detached).
