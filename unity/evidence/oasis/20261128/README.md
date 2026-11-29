# Oasis pass evidence — 28 November 2026

**Delivered oasis-r5** at `unity/AthenHill/Builds/batch-final-20261127`, retaining all four prior areas. Final native pipeline `complete rc=0`; saved scene reopened and all seven legacy verifiers passed; normal installed-path smoke passed **44/44**. Carl’s in-game verdict remains pending.

The baseline is the installed seedcourt-r2 Linux player. `~/.local/state/ward-programme/oasis-20261128` contains immutable baseline package metadata, all native logs, the scene recovery copy, wrapper scripts and build records. Both apps were used sequentially: Blender 5.2.2 LTS MCP for inspection; Unity 6000.6.0f1 MCP for scene authoring. The live Editor needed a private quarter-resolution texture preview and still exceeded its 18G+3G cap after saving. Two earlier live starts hit the memory cap and GLX BadAlloc respectively. The candidate scene was subsequently reopened for a non-rendering verification.

## Saved-scene checks

New shared-edge crossing clearance: 120 capsule samples, zero blocked samples. Household dressing: 147 samples; weathering: 1,170; repair court: 1,218; cistern lane: 842; seed court: 871. All pass. Four courtyard residents retain valid rigs and routes.

All seven legacy verifiers pass on R5, including the phase 1 boundary-size and 868 route checks. The first candidate failed the historical boundary-size assertion; retaining the short outer-wall end piers resolved that geometry defect without weakening the assertion. The failed R1 result remains in `r1-existing-verification.json`. Old pass verifiers write dated report destinations, so prior accepted reports were recovered from their original programme logs, with sources recorded in `legacy-evidence-preservation.json`. The wrapper preserves those earlier report files on further invocations; current candidate results are in `existing-verification.json`.

## Baseline measurements

Early runs used 1920×1080 OpenGL, High and the **default shipping texture budget**. The supplied `ATHEN_QA_STREAMING_MB` variable is not recognised by the runtime and did not apply the intended private budget. Shipping settings are unchanged. These measurements are retained as default-budget evidence, and are not compared to later private-budget runs. Baseline matched walking route: 63.0 FPS over 43.4 seconds, p50/p95/p99/max 16.07/21.85/26.61/46.16 ms. Wider daylight baseline cam_hill: 36.0 FPS, p50 22.95 ms, max 122.88 ms; cam_avenue: 45.3 FPS, p50 21.97 ms, max 45.22 ms. GPU timings unavailable. This repeats existing broad-view/pacing limits; no whole-city qualification is inferred.

No fresh full Edit Mode suite has been run. Source compile checks and these placement verifiers are distinct from test execution. No new paid generation, commits, pushes or Day deployment.

## Configuration correction and retained failure

The correct private QA override is `ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072`. The resident test harness disables diagnostic scans after the override is applied. All final baseline/candidate comparisons are being repeated with this exact pair; the earlier wrong variable is not described as an applied budget.

At 10:09:12 the watchdog killed `candidate-r3-detail` on a kernel GPU allocation failure, reporting approximately 11,816 MiB driver VRAM. The default-budget capture had produced frames but did **not** finish its log/runtime checks. This is an actual retained failure, not a successful run, and does not qualify default-budget High. No source/runtime graphics default is reduced to make the test pass.


## Full-texture memory constraints

Two private-budget R5 household starts were also killed by the GPU guard at approximately 11,706 / 11,659 MiB driver VRAM. A separate half-texture diagnostic fixture failed to enter Play; it is not qualification evidence. After Carl freed desktop GPU headroom, the unchanged full-texture R5 household run completed **92/92** (`candidate-r5-households-final`), and detail/matched views, **44/44** crossings and **10/10** city/range checks completed. Earlier failures remain under `retained-failures/` and the programme logs. The shared desktop/driver contribution is not isolated from the content cost. Keep the watchdog enabled, serialize all heavy jobs, and leave enough desktop VRAM headroom. The 3,072 MB target controls streamed textures; it is not a total VRAM cap and does not include non-streamed textures or other applications.


## Matched final measurements

1920×1080 High, OpenGL, full texture resolution, private **3,072 MB streaming target** confirmed by probe records. Diagnostic scans were disabled after startup for the matched profiles; video recording was separate. GPU frame timings are unavailable. Baselines were refreshed after desktop GPU headroom changed.

| Route/view | Baseline FPS | Oasis R5 FPS | Baseline → candidate p50 / p95 / p99 / max (ms) |
| --- | ---: | ---: | --- |
| Day route | 64.9 | 64.0 | 15.57/21.5/25.62/38.38 → 15.75/21.82/25.71/38.45 |
| Night route | 70.3 | 70.0 | 12.95/26.13/27.72/35.75 → 13.06/26.56/28.44/43.65 |
| cam_hill day | 52.3 | 50.1 | 19.07/21.22/23.66/27.14 → 19.45/29.9/35.77/37.38 |
| cam_avenue day | 49.0 | 49.0 | 20.43/23.17/26.32/33.18 → 20.43/23.92/26.98/37.55 |

These route/camera samples contain zero >100 ms frames. They qualify this bounded pass under the stated private target; they do not certify whole-city/default-budget High. Earlier Area 3/4 hitch clusters and the slower daylight-hill history remain in their own delivery records. No fresh full Edit Mode execution was run. Runtime/Editor/test source compilation passes 269/234/102.


## Installed package and continuation

The final source scene and 51 accompanying owned source/art inputs remained byte-identical to the build's frozen manifest after reopening. `delivery-identity.json` records the scene/runtime and installed content-manifest SHA256; `installed-content-sha256.json` hashes all 345 delivered files. `promotion.json` identifies the preserved seedcourt-r2 baseline and qualified oasis-r5 recovery packages outside Builds. The normal path contains oasis-r5; `Builds/LinuxDevelopment` was moved outside Builds after promotion. No commit/push/Day deployment. The Karaveen lead inherits the current saved scene after explicit release in `art/ward_city_expansion_20261128/wall-session-status.md`.
