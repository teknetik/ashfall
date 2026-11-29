# Area 3 — cistern lane native evidence

Qualified and installed **cistern-r4**, 28 November 2026, at
`unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64`.
Existing dirty `codex/ward-residential-greybox` checkout, HEAD
`29539c3edde2531f903a53822dea12da501db4ff`. [Source/recovery](../../../../art/ward_area3_20261128/README.md).
Carl's in-game feedback remains pending.

## Scope and identity

26 × 41 m east extension connected through both Area 2 street ends. Staggered
housing, supported balcony/eight static textiles, communal cistern and open wash
shelter. 64 reused props, 68 sand pieces, 50 plant clumps and 52 decals including
five prints of all four original imagegen papers. Five night lamps include two
facing inward over the basins. No new residents, dialogue, runtime logic or paid
generation. Upper homes stay closed; water/work fixtures here are dressing.

All **345** qualified files were promoted by same-filesystem directory renames,
preserving inodes/sizes/mtimes. [Exact package/scene identity](build/installed-build.json).
Runtime DLL remains byte-identical to repaircourt-r3:
`b4849d7ca715cb03828b906fd203440b026aa5fdedb5f0f86b20f172432b6920`.
Previous installed repaircourt-r3 is recoverable at
`~/.local/state/ward-programme/area3-20261128/installed-before-cistern-20261128`.
The immutable baseline and pre-task scene remain in that programme directory.
Never overwrite a newer scene with a whole historical backup.

## Final verification

| Check | Result |
| --- | --- |
| Runtime / Editor / test source compile | 269 / 232 / 102 sources pass |
| Saved/reopened clearance, prefab links, materials/UVs, counts, paper sizes and fresh chunks | 842 samples pass |
| Both architecture LODs, finite/nondegenerate geometry and UV/material topology | 42 meshes pass |
| New-area real-input connections/loops, door and shelter access, jump, inventory blocking, first-person and night return | 101/101 |
| Installed-path repeat | 101/101 |
| Existing Area 2 traversal | 119/119 |
| Original households/residents, room, scales, animation/play and foot contact | 92/92 |
| Original residential connections | 29/29 |
| City dialogue/trade/Anchor/travel and range progression | 10/10 |
| New-area warmed day/night route assertions | 159/159 each |
| Isolated city + original-residential repeats | 88/88 on each build |
| Native real-input walkthrough | 81/81; 1920×1080, 20 fps capture, 109.05 s |
| Native art review | All 20 day/night detail/player/first-person images and 12 original-city before/after pairs inspected; eight distributed walkthrough frames reviewed |

No runtime exceptions in the final case Player.logs. No fresh full Edit Mode suite
was run for this asset/scene-only pass; historical suite counts remain dated evidence.
The [art review](../../../../art/ward_area3_20261128/REVIEW.md) accepts this bounded
addition against the current Ward standard, with the limits below; no GTA6-parity claim.

## Performance

RTX 3060 12GB / i9-10850K, NVIDIA 615.78.08; **1920×1080 High**, render scale
1.0, OpenGL Core, uncapped. Reported timing cases use private **3,072 MB** texture
residency with periodic probe scans stopped. Shipping defaults remain unchanged.
The checkpoint harness's incidental profile is not used for these performance claims.
Video capture is separate from timing.

| Walk | FPS | seconds | p50 ms | p95 ms | p99 ms | max ms | frames >33 ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| New area day | 66.7 | 77.2 | 12.98 | 29.06 | 33.7 | 68.18 | 56 |
| New area night | 65.8 | 75.1 | 11.54 | 29.24 | 32.55 | 45.04 | 36 |

Isolated matched city walking is **51.0 → 49.4 FPS**, p50 18.85 → 19.86 ms;
original residential **55.8 → 54.0 FPS**, p50 17.46 → 18.12 ms. Neither isolated
repeat has a frame over 100 ms on either build. All raw distributions are retained.

Two alternating camera pairs, nine seconds warm-up / fifteen seconds sampled per view:

| Camera | Hour | Before → after mean FPS | Added mean p50 ms |
| --- | --- | --- | --- |
| cam_hill | 13.0 | 40.95 → 39.40 | +0.910 |
| cam_avenue | 13.0 | 37.70 → 36.85 | +0.585 |
| cam_gate | 13.0 | 50.70 → 54.85 | +0.950 |
| cam_hill | 20.5 | 41.20 → 40.40 | +0.525 |
| cam_avenue | 20.5 | 35.90 → 35.35 | +0.425 |
| cam_gate | 20.5 | 49.95 → 49.15 | +1.085 |

Added camera median cost is **0.425–1.085 ms**. Source architecture is
**352,162 / 69,440 near/far triangles**, excluding reused props/lamps and characters.
Native submitted triangles include shadow/depth/colour passes. GPU frame time,
batches and draw counters are unavailable where marked; they are not zero cost.
Main/CPU time and SetPass measurements remain in raw records.

Native job samples record up to **11615 MiB driver-wide VRAM**,
including the shared desktop. `telemetry.csv` covers early source work only;
it is not full native coverage. The later instrumented player scopes peak at
**10,295,013,376 bytes**, with zero observed swap/high/max/OOM events.
Their 10 GiB high / 12 GiB max / 1 GiB swap guards and scope coverage are recorded
in `player-telemetry.csv` and [QA infrastructure](qa-infrastructure.md). Outer
legacy job memory samples describe the harness, not player RSS.

## Hitch investigation and limits

The initial combined camera/capture/walk sequence contains candidate clusters:
city **276.19 ms maximum**, residential **200.92 ms**, with 22 / 24 frames above
100 ms. Initial city FPS was 49.7 → 47.7; residential 54.5 → 49.5. These are
retained, not replaced by clean repeats. [Full hitch record](HITCH-REVIEW.md).
Isolated warmed repeats did not reproduce the clusters. Their cause remains
**unproven**; omitting the capture/camera prelude does not prove capture caused them.
This is a limitation of the broader combined sequence, not whole-city certification.

The earlier accumulation-r3 hill recheck (40.1 → 30.3 FPS against household-r3)
remains unresolved. These comparisons start from repaircourt-r3 and do not erase
that older cost. Whole-city/default-budget High is **not certified**. Working
priority remains steady 30, aiming higher, with detail, responsiveness and pacing.
Outer lanes/shared wall and the far side of the cistern remain dimmer; wide masonry
edges can shimmer. Brief transitions are not exhaustively certified by the sampled
20 fps walkthrough. Upper homes are closed, textiles static, new fixture props
have no gameplay verbs, world-map artwork and global asset replacement are unchanged.

## Preservation, recovery and retained attempts

No old scene documents are deleted. Only seven existing records change: root list,
landmark children, light circuit/budget lists, one basin mesh reference, Area 2
boundary mesh overrides and its old east collider. Original source assets/GUIDs
remain intact. Protected starting files are unchanged apart from the explicitly
recorded current-delivery guide update; the final preservation audit lists counts.
Original mesh/collider references are in `originals.json`. Rollback only Area 3
before older layers; never restore a whole old scene over unrelated work.

Clearance rejected a watering can in a door approach; garments were moved over the
troughs, a paper off a window and a duplicate shared-wall face removed. r3 native
night shelter lighting was rejected and corrected in r4. Display/socket and inherited
lock/cgroup issues are retained in the [infrastructure record](qa-infrastructure.md).
Failed/interrupted attempts are preserved separately from qualification cases.

Hindsight recall and retain both failed for insufficient credit; source records
are authoritative. No refill/deletion was attempted. No commit, push, Day/VPS work
or deployment. New asset/API spend **$0**, no Meshy credits. Kanban was unavailable;
future operations must explicitly use `board="Ashfall"`.
