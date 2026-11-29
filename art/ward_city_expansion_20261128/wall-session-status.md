# Oasis / wall session ownership — 28 November 2026

**Status: COMPLETE / RELEASED.** Final native pipeline, reopened scene verification, local promotion and installed-path smoke are complete. This chat has released scene/build/GPU ownership to Area 5 lead `01a221da-f0a2-75c3-b0bf-cdd36ff46e61`. No Editor, Blender or native player remains. The small MCP HTTP server may remain healthy. Continue the current saved scene; all shared locks/caps/watchdog remain mandatory.

## Current change

Existing dirty `codex/ward-residential-greybox` checkout, HEAD `29539c3ed`, `/home/teknetik/code/ao2`. Preserve all pre-existing dirty/untracked work. No branch switch/reset, whole-scene restore, commit, push or Day deployment.

Carl requested the phase 1 hole behind Vanguard Hall closed, phase 1/2 divider removed, and a less clinical oasis with more plants and food shops. All four existing areas are retained. The independent root is **Ward oasis food and gardens (20261128)**: three environmental food stalls, 108 props (78 planted containers), 98 climber placements, two living birches, five herb stands and nine repair panels. No vendors, recipes or new trading logic; runtime DLL unchanged. Both skins of the shared wall are removed via six owned mesh derivatives, with outer-wall end piers preserved. Seventeen obsolete wall-foot objects are disabled. Added lights/sign emission use the existing circuit/budget.

## Owned files / scene overrides

- `unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity`
- `unity/AthenHill/Assets/AthenHill/Art/Oasis20261128/` and its meta
- `unity/AthenHill/Assets/AthenHill/Editor/WardOasis20261128.cs` and meta
- `art/ward_oasis_20261128/`
- `unity/evidence/oasis/20261128/`
- `unity/tools/check_ward_oasis.py`, `unity/tools/check_oasis_households_lowmem.py`
- Final narrow current-build documentation update in `AGENTS.md`.

Scene overrides also replace phase 1 site / phase 2 boundary mesh references, deactivate three shared-boundary collider objects and obsolete dressing, and append three light/sign references to `CityLightCircuit` / `LightBudget`. Original asset meshes are intact; recovery is in `unity/evidence/oasis/20261128/recovery.json`. Do not run old housing installers.

## Source / build identity

Current saved source and installed build: **oasis-r5**. Normal player: `unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64`. All four existing areas plus the finished oasis/wall changes are present. `Builds/LinuxDevelopment` was moved outside Builds as `~/.local/state/ward-programme/oasis-20261128/qualified-oasis-r5`; previous seedcourt-r2 is `installed-before-oasis-r5` in the same programme. Do not restore seedcourt-r2's source scene.

Runtime DLL SHA256 (baseline and candidate): `b4849d7ca715cb03828b906fd203440b026aa5fdedb5f0f86b20f172432b6920`.

Authoritative process/run state is `~/.local/state/ward-programme/oasis-20261128/`: `qualification.status`, `qualification-r5-final.out`, `final-source-hashes.json`, `candidate-package.json`, and `qualify-final.sh`.

## Completed qualification

All seven saved-scene verifiers pass on final reopening; own seam clearance 120. Compile 269 runtime / 234 Editor / 102 test sources; no fresh full Edit Mode execution. Full-texture households **92/92**, detail/matched day-night views pass, new crossings **44/44**, city/range **10/10**, separate walkthrough **36/36**, normal installed-path smoke **44/44**. Final pipeline `complete rc=0`, reopened pass `rc=0`.

Matched day walk 64.9→64.0 FPS, night 70.3→70.0; hill 52.3→50.1, avenue 49.0→49.0. Candidate day/night worst frames 38.45 / 43.65 ms; no >100 ms frames in final matched samples. Median differences +0.18 / +0.11 ms for routes, +0.38 / 0.00 ms for hill/avenue. GPU timings unavailable. Inherited broad-view/default-budget and older hitch limits remain. Art review accepts the bounded pass with regular larger facades and dark night corners still needing future art work; Carl's in-game verdict is pending. No new paid generation, vendors, residents, dialogue or runtime logic.

Final identity: scene SHA256 `abf3a2ff24ca3a7db678227252e6d78b67f21bcd7a46846b4450129605d19cf7`; installed 345-file content-manifest SHA256 `92f03458fb6e5d6648d1a2dc9953813bb8e7b4708aa8d349e38fc615913cb17a`. Exact individual hashes are in `unity/evidence/oasis/20261128/installed-content-sha256.json`, source hashes in `final-source-hashes.json`, identity/recovery in `delivery-identity.json` and `promotion.json`. Frozen source hashes remained unchanged after reopening and promotion.

There are retained failures: r1 art defects, r4 91/92 due to stepping on a new sack (fixed by storing all nine floor provisions under rear shelves), and several GPU-guard kills. Early `ATHEN_QA_STREAMING_MB` was an unrecognised variable and did not apply a budget. Final tests use **`ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072`**, with diagnostic scans disabled after startup; actual probe JSON confirms the budget. Shipping graphics settings remain unchanged. Full-texture tests needed desktop GPU headroom; Carl agreed to free some, and the fresh full-texture household test passed afterwards. Do not erase the earlier guard failures or claim default-budget High is fully certified.

## Handoff contract

Area 5 may now acquire the shared locks and begin from the current saved oasis-r5 scene and normal installed build, retaining all four areas and the finished wall/greening work. This session will not start another district. Preserve unrelated dirty/untracked source, including the Area 5/Freight/Works staged authoring files. No branch switch/reset, old whole-scene restore or source installer reruns.

All Kanban operations must explicitly use `board="Ashfall"`. No Kanban tool is exposed here. Project Hindsight recall failed for insufficient credit; local records are authoritative.


## Serial tooling for the next lead

Reuse/copy `~/.local/state/ward-programme/oasis-20261128/{env.sh,pass.sh,build-final.sh,native.sh,ensure-display.sh}` and the shared `ward-programme/lib.sh`; change programme paths and build entry point deliberately. `pass.sh` compiles first, takes `unity.lock`, uses 13G+4G nographics scope, preserves settings and copies the current scene for recovery. `build-final.sh` is specific to this pass: do not rerun its `BuildCandidate` when Area 5 exists, because it contains oasis tidy placement operations. Use your own build entry or latest generic build wrapper. Native wrapper uses shared locks, private :5, 12G+1G job scope and the existing bounded player scope. Inspect `native.sh` before adapting; keep the user-player wait and watchdog.

Full-resolution native QA: `ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072`; matched profile harnesses deactivate diagnostic scanning after the target is applied. The checkpoint/city harness retains scans, so its route timing is not used for matched performance. Never use `ATHEN_QA_STREAMING_MB`: it is unrecognised. Keep shipping QualitySettings/runtime DLL unchanged. Texture target is not total VRAM; desktop headroom was necessary (final successful total-driver peaks approximately 10.8–11.1 GB).

For actual live MCP apps, take BOTH shared `unity.lock` and `blender-1.lock`, wait for Carl's external player, then use shared `run_capped`. Blender used `/usr/bin/blender art/ward_oasis_20261128/oasis-food-stall.blend --python ~/.local/state/ward-programme/oasis-20261128/open_blender.py` in a **6G+1G** scope, enabling installed `blender_mcp`; inspect and quit before Unity. Unity used `$U -projectPath /home/teknetik/code/ao2/unity/AthenHill -job-worker-count 2 -logFile <programme-log>` in an **18G+3G** `unity` scope. Full-resolution GUI failed; a temporary quarter-resolution Editor-only preview allowed MCP authoring, but it still hit the cap after saving. There is no reliable memory-safe full-resolution live Editor launch established. Prefer nographics bounded authoring for routine work. The temporary preview/bootstrap files were removed and QualitySettings restored; do not assume they remain. Existing `ConnectLocalMcp.cs` connects to the server. Check `http://127.0.0.1:18081/health`, reuse healthy server, inspect instances/custom-tools and perform a read-only scene query before mutations. No Editor/Blender/player should remain at release; the small MCP server may remain healthy.
