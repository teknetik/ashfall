# Area 4 — Seed court: final native evidence

Installed **seedcourt-r2** at `unity/AthenHill/Builds/batch-final-20261127`, retaining all three earlier areas. Carl’s ordinary in-game verdict is pending.

## Identity and conditions

HEAD `29539c3edde2531f903a53822dea12da501db4ff`, existing dirty `codex/ward-residential-greybox` checkout. Scene SHA-256 `efdeedf63fe8831cbb18f38fce191a8f0a9412b2f79ac44b314a28e3b2eb754a`. All 345 qualified package files retain their recorded inodes, sizes and mtimes through installation. Runtime DLL is unchanged from cistern-r4. No commit, push, Day/VPS work or deployment.

RTX 3060 12 GB / i9-10850K, NVIDIA 615.78.08, 1920×1080 High, render scale 1.0, OpenGL Core, uncapped, private **3,072 MB** mip budget. Periodic diagnostics stop before timing. Profiled paths use real keyboard traversal with running; the separate video uses walking. Video is separate from frame sampling. Shipping defaults are unchanged; GPU timing is unavailable.

## Verification

Source compilation: **269 runtime / 233 Editor / 102 test sources**. No fresh full Edit Mode execution. Finished saved/reopened clearance: **871** samples, zero ground discontinuity. Both-LOD geometry audit passes; source near/far geometry is **407,526 / 82,268 triangles**, excluding reused props/actors and shadow/depth/colour submissions.

| Final native case | Passed checks |
| --- | --- |
| Area 4 traversal and verbs | 98/98 |
| Area 3 traversal | 101/101 |
| Area 2 traversal | 119/119 |
| Original households/residents | 92/92 |
| Original connections | 29/29 |
| City/range | 10/10 |
| Area 4 day warmed walk | 147/147 |
| Area 4 initial night warmed walk | 147/147 |
| Area 4 night repeat | 147/147 |
| Focused night street turns | 48/48 |
| Separate walkthrough | 75/75 |
| Installed-path smoke | 98/98 |

Twenty native day/night images and a separate real-input walkthrough support [art review](../../../../art/ward_area4_20261128/REVIEW.md). The table/post intersection and dark central bench in r1 were rejected and corrected in r2. Earlier failed/aborted cases remain retained with their reports/logs; see [QA infrastructure](qa-infrastructure.md).

## New-area walking

| Route | Seconds | FPS | p50 / p95 / p99 / max ms | >50 / >100 / >200 ms |
| --- | --- | --- | --- | --- |
| Day | 73.16 | 66.83 | 12.94 / 30.13 / 33.06 / 42.46 | 0 / 0 / 0 |
| Night initial | 71.20 | 60.50 | 12.47 / 30.56 / 38.41 / 228.40 | 31 / 22 / 1 |
| Night repeat | 72.39 | 65.18 | 12.12 / 29.73 / 33.39 / 41.59 | 0 / 0 / 0 |
| Focused night turns | 69.22 | 60.59 | 11.45 / 33.10 / 36.06 / 59.47 | 2 / 0 / 0 |

## Matched added cost

Two alternating common-camera pairs compare cistern-r4 and seedcourt-r2. Raw frames, per-pair distributions and hardware readings remain under `native/`; averages below use both rounds, without discarding hitches.

| Camera / hour | Mean added p50 ms | Baseline / candidate max ms | Baseline / candidate >100 ms |
| --- | --- | --- | --- |
| cam_hill / 13.0 | 0.60 | 39.57 / 52.26 | 0 / 0 |
| cam_hill / 20.5 | 0.86 | 42.16 / 39.88 | 0 / 0 |
| cam_avenue / 13.0 | 0.09 | 46.81 / 41.66 | 0 / 0 |
| cam_avenue / 20.5 | 0.04 | 58.19 / 45.66 | 0 / 0 |
| cam_gate / 13.0 | 0.81 | 234.78 / 37.78 | 1 / 0 |
| cam_gate / 20.5 | 0.92 | 257.60 / 38.80 | 24 / 0 |

| Isolated route | Baseline → candidate FPS | Added p50 ms | Baseline / candidate max ms | Baseline / candidate >100 ms |
| --- | --- | --- | --- | --- |
| Existing city | 49.80 → 48.47 | 0.37 | 45.06 / 57.21 | 0 / 0 |
| Original residential | 54.12 → 53.33 | 0.78 | 41.99 / 43.25 | 0 / 0 |

## Resources, preservation and limits

Instrumented qualified-case actual player scopes peak at **10743992320 bytes** (10.01 GiB), swap peak 7380992 bytes; observed high/max/OOM/kill counts 3468/0/0/0. These scopes retain 10 GiB high / 12 GiB maximum / 1 GiB swap and OOMPolicy=kill. The outer harness sampler is not player RSS. Instrumentation starts after the first baseline camera run; its wrapper telemetry is retained separately. The retained rejected r1 connections case separately reached its 1 GiB swap allowance. candidate-city-2 recorded 3,468 high-water events, with zero max/OOM/kill events; these are retained rather than reported as zero pressure. The initial night cluster case itself had zero high/max/swap/OOM events. Recorded driver-wide VRAM peak: **11731 MiB**, including the shared desktop.

Preservation audit passes 543 starting dirty/existing asset files with no removed old scene documents. Existing scene changes are limited to the planned basin/boundary mesh references, one collider, four landmarks and lamp registrations. Original references and scoped rollback remain in `originals.json`; [source/recovery](../../../../art/ward_area4_20261128/README.md).

The initial Area 4 night traversal contains **22 frames over 100 ms**, peaking at **228.40 ms** in its early north-street segment. The fresh repeated route and focused turn check are recorded separately above; they do not erase the original cluster or establish its cause. See [night hitch review](HITCH-REVIEW.md). This is a retained qualification limit, not an unqualified steady-30/night certificate.

Area 3’s initial combined-sequence candidate hitch clusters remain unexplained: city/residential max **276.19 / 200.92 ms**, **22 / 24** frames over 100 ms. Clean isolated repeats did not erase them or prove capture caused them. Area 4 uses isolated walks and does not recertify that combined sequence. See [retained Area 3 hitch review](../../../../unity/evidence/area3/20261128/HITCH-REVIEW.md). The older daylight hill regression **40.1 → 30.3 FPS** also remains unresolved. Whole-city/default-budget High is not certified.

Upper homes are closed, textiles static, fixtures are dressing, and map artwork is unchanged. Outer lanes/shared wall/beds are dimmer at night; fine masonry edges can shimmer. No new residents, dialogue or cloud generation; recorded cloud spend **$0**. Agent review accepts the bounded addition with recorded limits. Carl’s in-game verdict remains pending.
