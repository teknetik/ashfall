# Unreal integration: build and test notes

Area: first compile and first automated test run of `unreal/Ashfall`. Written 1 December 2026. Engine UE 5.9.0
preview 2 (`5.9.0-60738873`), bundled clang toolchain, everything through the wrappers in
`~/.local/state/ward-programme/unreal-slice/`.

## Result

| Job | Result |
| --- | --- |
| `ue_build.sh` (AshfallEditor Linux Development) | builds, 0 compiler warnings, 0 UHT warnings (UHT runs with `-WarningsAsErrors`) |
| `ue_build.sh Ashfall Development` (game target) | builds first time, 0 warnings, output `Binaries/Linux/Ashfall` |
| `ue_test.sh` (`Automation RunTests Ashfall`, `-nullrhi`) | 36 discovered, 36 passed, 0 failed (`runs/test-Ashfall-20261201T162715`) |

The first full compile had exactly one error. Every compile risk the authors flagged compiled as written:
`BindAction` with the extra `int32` payload, `FJsonSerializer` with the pretty-print writer, the `BlueprintType`
UINTERFACE with pure C++ members, the `Slot`/`Padding`/`Content` shadowing, the `FJsonObject` setters, and the
tickable world subsystem spawning its day-cycle actor in `OnWorldBeginPlay`. `EngineAssociation: "5.9"` caused
no problem in the headless runs, and the editor reported nothing about it. The interactive editor has not been
opened, so whether it prompts there was not checked.

## Changes

| File | Change | Reason |
| --- | --- | --- |
| `Source/Ashfall/Player/AshfallCharacter.cpp` (`BeginPlay`) | `for (TActorIterator<APlayerStart> ...) { ...; break; }` became `if (TActorIterator<APlayerStart> It(GetWorld()); It) { ... }` | clang `-Werror,-Wunreachable-code-loop-increment`. Behaviour unchanged: the first player start is used |
| `Source/Ashfall/Tests/AshfallShopModelTests.cpp` (`Ashfall.Shop.InvalidDefinitionsAreRefused`) | `Duplicate.Add(Duplicate[0])` now copies the element to a local first | Test bug: `TArray::Add` asserts on an element of the same array, which crashed the whole test run (SIGSEGV, rc 139). The duplicate-id assertion is unchanged |
| `Config/DefaultEditorSettings.ini` (new) | `bSendUnattendedBugReports=False`, `bSendUsageData=False` | Engine default sends unattended crash reports. The SIGSEGV above sent one to Epic's data router (HTTP 204), including `editor.log` with local paths. The call stack is still written to the run log |
| `Ashfall.uproject` | `SupportedTargetPlatforms` added to the Interchange (`Win64, Linux, Mac, Android`) and InterchangeEditor (`Win64, Linux, Mac`) references | Each start logged `LogGameProjectGeneration: Project Ashfall requires update`, and an interactive editor would ask to rewrite the descriptor. The values copy the plugin descriptors |

Wrapper fix: `ue_test.sh` now runs `check_disk` (exit 96) like the other wrappers; it had no disk check. Nothing
else in the wrappers needed changing. Locks, scopes, waits, the peak sampler and `jobs.log` all worked, and the
importer agent's `ue_pass` jobs ran between ours under the same lock.

## Jobs (from `jobs.log`)

| Run | rc | Wall | anon peak |
| --- | --- | --- | --- |
| build AshfallEditor (first, full) | 6 | 62 s | 2,755 MB |
| build AshfallEditor (fix) | 0 | 6 s | 270 MB |
| build Ashfall (game, full) | 0 | 55 s | 2,186 MB |
| test (crash) | 139 | 45 s | 2,271 MB |
| build AshfallEditor | 0 | 8 s | 433 MB |
| test | 0 | 19 s | 1,978 MB |
| build AshfallEditor (uproject) | 0 | 3 s | 243 MB |
| test | 0 | 21 s | 2,110 MB |
| build Ashfall (uproject) | 0 | 2 s | 222 MB |

No swap was used. The system VRAM figure (about 5.4–5.7 GB) is the desktop's; these jobs use no GPU.

## Disk after these runs

`Binaries/` 644 MB, `Intermediate/` 904 MB (this includes a 120 MiB cached asset registry), `Saved/` 1.1 MB.
There is no project `DerivedDataCache/`. The wrapper DDC (`unreal-slice/ddc`) is 258 MB, shared with the
importer passes. `Saved/Crashes/crashinfo-Ashfall-pid-602500-*` is the crash described above.

## Remaining startup-log warnings (none from this project)

- `LogEditorServer: Can't find file .../Maps/L_Ward.umap`: expected; there is no map yet.
- `LogModelContextProtocol`: the EULA notice the plugin prints on every start.
- `LogUdpMessaging` multicast socket on 6666: no multicast in the sandboxed session. Harmless for headless runs.
- `LogUnixPlatformFile ~/.steampath`, `LogTextureGraph serialize Var v-1`: engine/plugin noise.
- `LogAshfallGame: Verbose: Unknown dialogue condition: weather:storm / PRIMER`: deliberate input in the quest tests.

## Not exercised

The tests need no world, so they never instantiate the game-world subsystems (`UAshfallTimeSubsystem`,
`UAshfallUiSubsystem`), the game mode, character, controller, QA bridge or widgets. Everything there compiles
but nothing in it has run. The first `-game` or PIE run on `L_Ward` is their first test.

## Game run (1 December 2026, evening): first real game world

Owner: gameplay integration. Everything ran through the wrappers on the private display `:5`. Evidence:
`unreal/evidence/slice/20261201/game-run/<tag>/` (check.out, report.json, captures, game.log).

### How to run

| What | Command |
| --- | --- |
| Uncooked game, smoke (just starts it with the QA mailbox) | `~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG launch` |
| Uncooked game + slice loop check | `~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_slice_loop.py` |
| Package | `~/.local/state/ward-programme/unreal-slice/ue_package.sh slice1` |
| Packaged game + slice loop check | `~/.local/state/ward-programme/unreal-slice/ue_native_check.sh NAME unreal/Ashfall/Tools/qa/check_slice_loop.py slice1` |

`Tools/qa/run_uncooked.sh` is the uncooked launcher (editor binary, `-game`, L_Ward, shared DDC, capped shader
workers, SDL3 dummy audio so voices play silently; `ATHEN_AUDIO=1` to hear them). `ue_game.sh` mirrors
`ue_native_check.sh` (same exports, native scope so the watchdog's native VRAM line applies, caps 12G/14G + 2G swap,
waits for 11 GiB free).

### Check script

`Tools/qa/check_slice_loop.py` prints numbered PASS/FAIL lines and writes `report.json`. Every verb is real X input
into `:5` (XTEST keys, buttons, wheel; mouse look by relative XTEST motion because a uinput device on the private
display would move the desktop owner's pointer through the compositor). The mailbox only observes and positions.

### Results

| Run | Build | Result | Wall | RAM (scope anon peak) | VRAM (system peak / game share) |
| --- | --- | --- | --- | --- | --- |
| `game-run/first` | uncooked, `launch` | started, rendered, quit by mailbox | 58 s | 5.0 GB | 8.7 GB / ~3.9 GB |
| `game-run/loop1` | uncooked | 50/50 (before the NPC and button fixes) | 119 s | 5.0 GB | 9.2 GB / ~4.5 GB |
| `game-run/loop2` | uncooked | 52/52 | 119 s | 5.1 GB | 8.9 GB / ~4.2 GB |
| `game-run/packaged-pkg1` (`native/pkg1`) | packaged Development `slice1` | 52/52 | 122 s | 2.7 GB | 9.0 GB / ~4.3 GB |

Game share = peak `nvidia-smi` minus the desktop baseline sampled just before launch (4.7 GB). Start to first good
snapshot: 19 s (both). No first-run shader compile was needed: the importer's RHI capture passes had already filled the
shared DDC, so the first launch went straight to loading (about 55 s including the editor start). 20 s walk profile:
uncooked p50 14.3 ms / p99 19.6 ms / max 22.6 ms, 0 frames over 50 ms; packaged p50 15.0 / p99 19.6 / max 27 ms; GPU
time is reported (RHIGetGPUFrameCycles works on Vulkan here).

Packaging: four attempts. The first full cook (93 s, 7.1 GB anon) failed on ToolsetRegistry (below); the successful run
was 118 s (incremental cook + build + stage + pak, 5.6 GB anon, no swap). `builds/slice1` is 4.1 GB.

### VRAM budget (Config/DefaultEngine.ini [ConsoleVariables], verified in environment.json `cvars`)

`r.Streaming.PoolSize=1200` (+ `LimitPoolSizeToVRAM=1`), `r.Nanite.Streaming.StreamingPoolSize=256`,
`r.LumenScene.SurfaceCache.AtlasSize=2048`, `r.Shadow.Virtual.MaxPhysicalPages=2048` (Epic scalability had raised it to
4096). The game then uses ~4.2-4.5 GB of the 12 GB card; the watchdog's native line was never approached.

### Bugs fixed

| Where | Cause | Fix |
| --- | --- | --- |
| `Player/AshfallCharacter.cpp`, `AshfallPlayerController.cpp` | `GetCharacterMovement()->AddTickPrerequisiteActor(this)` is a cycle (the actor already ticks after its movement component): 1,406 `LogTick` warnings per minute and move input a frame late | input, run speed and turn are applied from the controller's `PlayerTick` (`ApplyMovementInput`), which ticks before the pawn's movement; the Tick path is a fallback only |
| `Game/AshfallNpc.*` | the 11 colonists without an imported character are invisible but interactable ("Talk to Vex" at the spawn, prompt for nobody) | an NPC with no skeletal mesh hides itself, takes no collision and gives no prompt (`bInteractableWithoutMesh` to override) |
| `Game/AshfallNpc.*` | no body collision: the player walked into Mira and stood inside her (Unity relied on counters) | `Body` capsule (r 30, hh 88 cm) blocking pawns only, not the camera; the player now stops 0.65 m from her |
| `UI/AshfallWidgetBase.cpp` | `UButton` centres its content, so trade rows floated name and price in the middle | button content fills horizontally |
| `Ashfall.uproject` | ToolsetRegistry restricted to Editor, but PCG depends on it and its editor cook splitter generates manifest packages whose class is in the runtime module: cook exit 25 | ToolsetRegistry enabled for all targets (two small runtime modules; its Python/editor deps stay editor-only). `DirectoriesToNeverCook=/ToolsetRegistry` does not work (AssetReferenceRestrictions ensure) and `-DisablePlugins` is overridden by the dependency |
| `Config/DefaultGame.ini` | voices (by JSON path), MPC_Ward and the cloud material (soft paths) had no cook reference | `DirectoriesToAlwaysCook` for `/Game/Ashfall/Ported/Audio`, `/Game/Ashfall/Materials`, `/Engine/EngineSky/VolumetricClouds` |
| wrappers `ue_native_check.sh`, `ue_game.sh` | `qa_display.sh up` ran with the lock fds 7/8 open; the Xwayland it starts inherited them and held both heavy-job locks forever (deadlocked my job and the look agent's) | display started with `7>&- 8>&-`. The look agent's own `look/tools/unity_reference.sh` has the same line and still needs it |

Added for QA (no Unity equivalent, positioning/observing only): `teleport {position, yaw}`; `uiSnapshot` now lists the
named widgets (`hud-prompt`, `dialogue-line`, `dialogue-choice-N`, `merchant-item-<id>`, `merchant-sell-<id>`,
`merchant-close`, `pause-resume`, ...) with viewport-pixel bounds; snapshot gains `player.height/verticalSpeed/
movementMode/animation/animationRate/meshVisible`, `interaction.speaking`, `qa.shaderJobs`; `environment.json` gains
`cvars` and `texturePoolMB`.

### Open

- Conversation framing: the follow camera stays behind the player, whose body covers Mira during the dialogue (Unity's
  over-the-shoulder conversation camera was not ported).
- Dev builds print an on-screen `[VSM] Non-Nanite Marking Job Queue overflow` message at the Basic General views
  (1,105 non-Nanite meshes); visible in captures. Look/lighting area.
- Translucent materials on Nanite meshes (7 warnings, e.g. `MI_e6d28f85...`): importer should disallow Nanite there.
- East Gate arch A is open (as in Unity R17); the player walks out to x 52 and beyond the slice. Not judged.
- Player material reads grey/clay and Mira pale in captures; look pass.
- Mouse look is checked with relative XTEST on `:5`, not a uinput device; sensitivity is 0.13 deg per count as Unity.

## Unity versus Unreal measurement harness (1 December 2026, late evening)

`Tools/qa/measure_slice.py` behind `~/.local/state/ward-programme/unreal-slice/measure_slice.sh OUTNAME BUILD [PAIRS]`
(one GPU job under the shared locks, native caps 10G/12G + 1G). Output under
`unreal/evidence/slice/20261201/measure/OUTNAME/` (measure.json, results.md, `runs/NN-engine/profile-*.json` raw frames
and captures). Unity side: the installed R17 player via `unity/tools/lookbook.py` launch/start_play (High preset as
saved by the game: URP TAA, render 100 %; vsync and frame limit off) with `ATHEN_TEXSTREAM_PROBE=1
ATHEN_TEXSTREAM_BUDGET=3072`. `Tools/qa/unity_scene_roots.py` lists the Unity scene's roots (read-only) and fed the
like-for-like `setActive` list.

New QA commands for it (slice2 onwards): `cvar {name, value}`, `renderSettings` (cvars, sg.*, resolved screen
percentage), `sceneStats` (actors, visible/rendered instances, skinned, lights on, local, shadow-casting, draws).

Found by the dry run: the packaged game's default screen percentage is **auto, 72.9 % at 1080p** (TSR upscale;
`r.ScreenPercentage 0`, `r.ScreenPercentage.Default.Desktop.Mode=1`). The earlier game-run numbers above were at that
setting, not native. The measurement reports both 100 % and the default.

Unity at budget 3072 holds ~7.0 GB of VRAM; with the desktop's ~4.7 GB the card peaks at ~11.7-11.9 GB, just under the
watchdog's native line (11,950 MiB). Unreal holds ~4.5 GB.
