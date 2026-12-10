# Ashfall — Unreal Engine 5.9 Production Guide

Updated 4 December 2026. This replaces the historical Unity R17 / browser MVP production notes after consolidating the repository on Unreal Engine 5.9 (`port8` -> `ashfall` snapshot).

## Canonical Project, Build & History

- **Unreal Project:** `unreal/Ashfall/Ashfall.uproject` (Unreal Engine `5.9`, Vulkan `SF_VULKAN_SM6`, Lumen GI & reflections, Virtual Shadow Maps, Nanite, TSR).
- **Canonical Packaged Linux Player:** `~/.local/state/ward-programme/unreal-slice/builds/ashfall/Linux/Ashfall.sh` (`6.9G` on disk, consolidated from `port8` on 4 Dec 2026; compatibility symlink retained at `~/.local/state/ward-programme/unreal-slice/builds/port8`).
- **Git Archive & Snapshot Tags:**
  - Historical final Unity R17 tree: `archive/unity-r17-final` (`702a11163`).
  - Consolidated Unreal 5.9 baseline: `snapshot-unreal-port8-20261204`.
  - Git LFS tracks `unreal/Ashfall/Content/**/*.uasset` and `unreal/Ashfall/Content/**/*.umap`.
- **Key Docs & Evidence:**
  - Native Unreal modernization roadmap: [docs/TODO-04-12-26.md](docs/TODO-04-12-26.md)
  - Port handover (`port8`): [port/HANDOVER.md](port/HANDOVER.md) and `port/NOTES-*.md`
  - Preserved `port8` checks & benchmarks: [port/evidence/port8-checks.out](port/evidence/port8-checks.out), [port/evidence/port8-bench/results.md](port/evidence/port8-bench/results.md), [port/evidence/port8-measure-world/results.md](port/evidence/port8-measure-world/results.md), [port/evidence/port8-look_interiors/check.out](port/evidence/port8-look_interiors/check.out)

## Hardware & Performance Envelope

- Target GPU budget: **12 GB RTX 3060** sharing memory with the desktop; keep game VRAM <= ~6 GiB.
- `unreal/Ashfall/Config/DefaultEngine.ini` enforces pool caps across all scalability levels (`r.Streaming.PoolSize=1200`, `r.Streaming.LimitPoolSizeToVRAM=1`, `r.Nanite.Streaming.StreamingPoolSize=256`, `r.LumenScene.SurfaceCache.AtlasSize=4096`, `r.Shadow.Virtual.MaxPhysicalPages=2048`).
- `port8` baseline: VRAM process peak `5,128–5,132 MiB`, RSS peak `4,959–4,983 MiB`, `native100` `31.68–48.70 FPS`, `default` scaling (`72.89%`) `41.01–60.00 FPS`.

## Build, Integration & QA Wrappers

Operational scripts live under `~/.local/state/ward-programme/unreal-slice/` (with shared DDC at `~/.local/state/ward-programme/unreal-slice/ddc/`):

- **Compile & Integrate C++:** `ue_build.sh` or area staging via `ue_integrate.sh <area>` (never leave un-integrated files inside `Source/` outside `green/Source` if using `ue_integrate.sh`).
- **C++ Automation Tests:** `ue_test.sh <Filter>` (e.g. `ue_test.sh Ashfall.Assembly+Ashfall.Audio+Ashfall.Weather+Ashfall.Effects`).
- **Editor Content/Lighting Passes:** `ue_pass.sh <step> <tag>`.
- **Package Linux Build:** `ue_package.sh <name>` — overwrites `builds/<name>` in place once UAT succeeds (do NOT keep `.replaced-*` rollback copies; roll back via git + rebuild instead).
- **Native QA Runs (Private Display `:5`):** `ue_native_check.sh <name> <script.py|launch> <build>` and `ue_game.sh <tag> <script.py|launch>`, backed by [unreal/Ashfall/Tools/qa/qa_display.sh](unreal/Ashfall/Tools/qa/qa_display.sh) (`down && rm -f /tmp/.X11-unix/X5 && up` before heavy GPU runs; check `nvidia-smi -q | grep -A3 "BAR1 Memory Usage"`).
- **One heavy GPU/Unreal job at a time** on `:5`. Keep prior git commits intact unless explicitly asked to replace; packaged builds overwrite in place (no rollback build copies).

## Voice Generation (ElevenLabs)

- **Required model:** Always generate and regenerate narrative/character/cinematic dialogue audio with ElevenLabs `eleven_v3` (`model_id = "eleven_v3"` in `unreal/Ashfall/Tools/generate_narrative_voices_elevenlabs.py`). Do NOT regress to `eleven_flash_v2_5` or other flat monotone models.
- **Voice settings:** `eleven_v3` accepts `stability` values of `0.0` (Creative), `0.5` (Natural), or `1.0` (Robust) only — default to `0.5`.
- **Expressive audio tags:** Inject inline `[expressive]` performance tags (e.g. `[calm]`, `[weary]`, `[tense]`, `[urgent]`) only into the ElevenLabs TTS request payload inside `generate_narrative_voices_elevenlabs.py`; keep subtitle JSON (`npc_*.json`, `barks_*.json`, `ward_field_orders.json`, `Pip/lines.json`) and C++ cutscene captions free of brackets.

## Concept Art & 3D Generation (fal.ai)

- **Required concept-art / reference / portrait model:** Always use Google Nano Banana 3 (`google/nano-banana-3` at `https://fal.run/google/nano-banana-3`, JSON fields: `prompt`, `aspect_ratio` e.g. `"1:1"`, `resolution` e.g. `"1K"`, `output_format="png"`, `num_images=1`, `seed`, optional `background="auto"|"opaque"|"transparent"`). Do NOT regress to `fal-ai/flux/dev`.
- **Required 3D asset generator for NPCs/props:** `fal-ai/hyper3d/rodin/v2.5` (`tier="Gen-2.5-High"`, `quality_mesh_option="50K Triangle"`, `material="PBR"`, `geometry_file_format="glb"`).

