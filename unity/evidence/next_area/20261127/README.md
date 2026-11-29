# Area 2 — east repair court native evidence

Qualified 28 November 2026 on the dirty `codex/ward-residential-greybox` checkout,
HEAD `29539c3edde2531f903a53822dea12da501db4ff`. Installed **repaircourt-r3**:
`unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64`.

## Scope and identity

A connected 44 × 41 m terrace east of the accepted south block: two housing rows,
a walk-in repair bay, a public working square, a supported balcony/five textiles,
82 reused props, 93 sand placements, 63 plant clumps and 64 decals (six prints of
all four existing imagegen papers). No new paid generation, residents, dialogue or
runtime logic. Runtime DLL remains byte-identical to accumulation-r3:
`b4849d7ca715cb03828b906fd203440b026aa5fdedb5f0f86b20f172432b6920`.

All 345 qualified package files were promoted by same-filesystem directory renames,
preserving inodes/sizes/mtimes. Exact SHA-256s and scene identity are in
`build/installed-build.json`. The previous installed accumulation-r3 is recoverable
at `~/.local/state/ward-programme/next-area-20261127/installed-before-repaircourt-20261128`.
The initial scene and immutable baseline copy remain in that programme directory.
Never restore a whole historical scene over later unrelated work.

## Final checks

| Check | Result |
| --- | --- |
| Runtime / Editor / test source compile | 269 / 231 / 102 sources pass |
| Saved/reopened scene clearance, prefab links, UV/materials, chunks | 1,218 samples pass |
| New-area connections, complete outer/inner loop, door approaches, jump, inventory blocking, first-person bay and night return | 119/119 |
| Installed-path repeat of that full traversal | 119/119 |
| Existing households, room, four residents' animation/routes/play and foot contact | 92/92 |
| Original residential connections | 29/29 |
| Existing city dialogue/trade/travel/modal input and range tutorial | 10/10 |
| New-area warmed walking profile | 195/195 check assertions |
| Original residential moving routes | 45/45 on each build |
| Six final architectural/detail cameras plus three close cameras, day/night and player/interior views | 22 original images inspected |
| Original city comparison | All six original camera pairs reviewed by day/night |
| Separate real-input native walkthrough | 99/99; 1920 × 1080, 20 fps capture, 163.05 s |

No fresh full Edit Mode suite was run for this scene/asset-only pass. Earlier
1,051/1,046 test counts remain dated evidence for their own builds. Native cases
completed without runtime exceptions in Player.log. Full reports, raw frames,
logs, private fixture state and images are under `native/`; Editor/source records
are under `editor/`, with preserved earlier failures and interrupted attempts.

## Performance and limits

RTX 3060 12GB, i9-10850K, driver 615.78.08; 1920 × 1080 High, render scale 1.0,
OpenGL Core, uncapped. Matched private **3,072 MB streaming budget**, with periodic
texture diagnostic scans stopped before samples. Shipping defaults are unchanged.
GPU timing, batches and draw counters are unavailable where reported as such;
submitted triangle counts include shadow/depth/colour passes and are not visible
source geometry counts. Source architecture LOD0 / LOD1 is 548,294 / 93,526
triangles, excluding reused props/characters.

| Walk | Baseline → candidate FPS | p50 ms | p95 ms | p99 ms | max ms |
| --- | --- | --- | --- | --- | --- |
| Existing city | 50.2 → 49.5 | 19.48 → 19.62 | 31.73 → 32.59 | 36.38 → 36.14 | 74.29 → 63.03 |
| Original residential | 58.2 → 55.4 | 16.17 → 17.80 | 27.92 → 27.75 | 34.86 → 34.38 | 66.15 → 45.17 |
| New area (112.4 s; 6,739 frames) | 59.9 | 14.93 | 27.70 | 33.48 | 73.22 |

Two alternating candidate/baseline camera pairs, each with nine seconds of warm-up
and 15 seconds sampled per view:

| Camera | Hour | Before → after FPS (mean of runs) | Added p50 ms |
| --- | --- | --- | --- |
| cam_hill | 13:00 | 41.85 → 40.5 | +0.805 |
| cam_avenue | 13:00 | 39.1 → 36.75 | +1.48 |
| cam_gate | 13:00 | 62.35 → 58.05 | +1.14 |
| cam_hill | 20:30 | 43.3 → 41.05 | +1.22 |
| cam_avenue | 20:30 | 33.75 → 35.95 | +0.82 |
| cam_gate | 20:30 | 56.4 → 51.85 | +1.64 |

Actual added camera p50 cost is 0.805–1.640 ms. Some long frames remain, including
70/6,739 frames over 33 ms on the new route. The working direction is steady 30,
aiming higher; these tests support this bounded addition and representative
traversal, not every city view or the unrestricted default texture budget.
The earlier accumulation-r3 hill recheck (40.1 → 30.3 FPS against household-r3)
remains unresolved historical cost; current comparisons start from accumulation-r3
and do not explain it away. Outer night lanes/shared wall remain dimmer than the
hero court and bay. Wide masonry edges can shimmer. Upper homes are closed and
there are no new residents or workshop interactions. World-map artwork is unchanged.

Raw distributions, counter availability, hardware snapshots and telemetry are
retained in `performance-summary.json`, `native/` and `telemetry.csv`. QA video is
separate from timing samples. The desktop is shared; comparisons are scoped to
the recorded residency budget and conditions. Agent art review is in
`art/ward_next_area_20261127/REVIEW.md`; user in-game feedback remains pending.

## Preservation, recovery and iterations

`preservation-audit.json` accounts for all protected starting files and old scene
documents. Only seven existing serialized records change: scene root list,
landmark children, circuit/budget light lists, one edge collider, one basin mesh
reference and the two shared-boundary LOD overrides. No original scene documents
are removed. Original references/state are in `originals.json`. Current recovery
and authoring are described in `art/ward_next_area_20261127/README.md`.

Earlier survey JSON serialization, first-row street overlap, duplicate placement
names and an abandoned baseline with an unsupported budget variable are retained
as failed/interrupted evidence and excluded from final qualification. A legacy
cloth import re-exported two existing GLBs; both recovered to their initial hashes,
and the pre-task Blender source was restored. The reusable textile function is
now extracted without executing that legacy author. Stable cluster/item identifiers
prevent stock additions from duplicating litter. One packaging attempt was stopped
to reconcile that owned litter before the final r3 build. Batch Editor loading also
printed UDS eviction/free-block errors; jobs completed and saved/reopened checks
passed. Their cause is unproven; no such runtime exception is claimed in the player.

No commit, push, Day/VPS work or deployment. No new fal/Meshy/asset spend.
