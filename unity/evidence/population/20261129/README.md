# Ward population qualification — 29 November 2026

**100 NPCs work functionally, but 50 is the safer tested target.** At 100, core-walk hitches recur in daylight and at night. The normal installed game remains **ground-r5**; these routines are a source/QA prototype awaiting a proper combined asset build.

## Source-texture daylight results

RTX 3060 12 GB, i9-10850K, 32 GB RAM; Unity 6000.6.0f1/OpenGLCore. Native 1920×1080, render scale 1, High preset, 4096 shadow maps/150 m shadow distance, mipmap limit 0, uncapped/VSync off. A private 3,072 MB texture-streaming target is requested. That target does not prove full-resolution residency on every frame. Original character meshes/rigs/clips and normal animation playback are used; every routine simulates each frame at all distances. Existing visibility culling is retained.

| Total Ward people | Core walk FPS | Yard walk FPS | Core median added vs adjacent 21-person baselines | Frames >50 / >100 ms, all nine samples | Worst frame |
|---|---:|---:|---:|---:|---:|
| 25 | 61.4 | 87.2 | +0.80 ms | 0 / 0 | 39.39 ms |
| 50 | 56.8 | 79.5 | +3.81 ms | 0 / 0 | 39.11 ms |
| 100, initial | 47.7 | 68.3 | unavailable: final baseline walks interrupted | 21 / 8 | 168.21 ms |
| 100, fresh paired repeat | 47.8 | 63.2 | +4.79 ms | 24 / 16 | 263.39 ms |

Each population has seven fixed views (six seconds each after a three-second settle), an ordinary W-key core walk and a W-key yard walk: about 97–98 seconds of measured frames per population. Captures/encoding, population/mesh scans and memory snapshots are outside those windows. A separate 1 Hz process/cgroup sampler runs throughout. Main-thread counter is available but includes waits; render-thread counter is unavailable. GPU execution time is not certified.

The initial daylight sequence was 21/25/21/50/21/100/21. All 25- and 50-person samples have both neighbouring baselines. At 12:03:49 the private display connection failed, followed by a native SIGSEGV; final baseline walks were interrupted after 61/63 samples. No coredump or new watchdog kill was found for that incident. A separate Mule inspection subsequently created a display that inherited shared lock descriptors; its owner closed only its verified app/display and released the locks. Cause of the original interruption remains unproved. See `profile-day-interruption.json`.

The fresh source-texture 21/100/21 sequence completed 27/27 samples and 7/7 native checks. All nine 100-person samples have both neighbours. Its core baseline medians differ by only 0.21 ms; added median cost is 4.79 ms. Across the nine samples, added median cost ranges from −0.05 to +6.73 ms. The 100-person core hitch repeated and worsened; do not discard the initial 168 ms result or report only average FPS. There were no cgroup high/max/OOM/kill events in either day run. The fresh run's recorded cgroup peak is 9,459,695,616 bytes, with zero swap use observed by its 1 Hz sampler.

These are total people: 21 unique existing residents/gate posts plus 4, 29 or 79 added residents. Hero and enemies are excluded. Existing named/story NPCs keep their jobs and interactions; this is not 100 newly mobile people plus the original roster. At 100, added residents are distributed across nine zones: nine each in Works, Growers, Freight, Seed court, Repair court, Cistern court and South court, eight each in Karaveen and Core. Seventeen existing adult character templates are reused. Clone appearances repeat and copies have no duplicate quest/barker logic.

## Behaviour verification

The corrected six-minute, 100-person source-texture native soak passed 8/8 checks. All 79 added people completed multiple journeys (range 2–9). The two children completed 10 and 11 journeys, travelled 82 and 110 m, and performed two intermittent single play actions each. Both loaders placed their designated crate once, left it at its destination, returned empty, and then used other yard destinations while awaiting physical resupply of the designated crate. This is not a complete job queue, economy or persistent daily schedule. Adults visit destinations, pause, watch and sometimes converse with a nearby partner; they do not yet physically perform every named destination's work.

Focused EditMode tests: **15/15**. Reopened scene verification: **3,653 nodes, two children, two workers, zero failures**. Adult graph: 3,535 nodes/19,677 links; child graph: 118 nodes/666 links. Route samples use real floor/capsule checks. New geometry or parked vehicles require a fresh export/clearance check.

An earlier trial counted 98 real people as 100 because two Warden animation wrappers were counted twice. It is explicitly invalidated; only the corrected unique-root census is used. Old failures and first test XMLs remain retained alongside the final results.

## Night source-texture limit

The source-texture/private 3,072 MB night run stopped at 25/63 samples. At 12:13:20 the watchdog detected confirmed kernel NVKMS allocation failures at 11,592 MiB system VRAM and stopped the native scopes; population was back at 21. The prior 25-person core walk averaged 31.53 FPS with a 1,619.77 ms maximum, while the following baseline degraded severely. Do not derive population-only cost or certify night capacity from this failed run. No night 50/100 source-texture result exists. See `night-source-texture-stop.json`.

Startup counters already show about 3,455 MB of non-streaming texture allocation, so lowering the streaming target alone cannot reclaim that floor. A separately identified half-texture night run retains the original meshes/rigs, full animation playback, every-frame routines and 1080p rendering. Its results must remain separate from source-texture daylight data. Shipping defaults are unchanged. Carl's normal player ran from 12:14:09 until before 12:18:16, after the failure; all heavy QA was deferred while it was open.

The separate half-texture night sequence completed **63/63 samples and 15/15 native checks**, with both neighbouring 21-person baselines for every population. Mipmap limit 1 and render scale 1 were asserted from applied settings; the original rigs, meshes, clips and behaviour update rate were retained.

| Total Ward people | Core walk FPS | Yard walk FPS | Core median added | Frames >50 / >100 ms, all nine samples | Worst frame |
|---|---:|---:|---:|---:|---:|
| 25 | 46.0 | 71.1 | +0.29 ms | 0 / 0 | 49.59 ms |
| 50 | 43.3 | 60.7 | +2.17 ms | 0 / 0 | 40.05 ms |
| 100 | 36.7 | 43.4 | +4.30 ms | 20 / 13 | 160.12 ms |

At 100 the yard median increases by 8.06 ms; its neighbouring baseline medians differ by 1.52 ms. Night memory sampling has 1,019 valid observations, a recorded cgroup peak of 10,204,098,560 bytes, about 124 KiB maximum observed swap, and zero high/max/OOM/kill events. These results do not replace the failed source-texture night run. A lower texture limit does not remove the 100-person core hitch, and absent GPU timing prevents assigning a single root cause.

## Build identity and delivery limits

Three full builds were safely stopped by the watchdog: low available RAM (156 MB), then PSI full pressure of 33% and 35%. A forced scripts-only build was rejected by Unity's cache/layout verification. These are failures, not successful player builds. Later independent Unity player-script compilation produced the runtime used here; install/verify/compile completed their logs/artifacts, but that wrapper returned 143 during cleanup, so no clean wrapper completion is claimed.

The QA candidate is a private copy of verified ground-r5. Only runtime DLL, matching PDB and one exact Unity-generated startup entry differ among its 346 inherited package files. External route JSONs and a candidate identity file are added. All inherited files/modes were checked with streamed hashes; no geometry/material/shader/texture content is changed. An independent Mono.Cecil audit found zero ordered serialized-field/base-type differences across 755 existing runtime types and no new assembly references. Compiler-generated closures are excluded, as documented in the audit. This audit is narrower than a successful Unity asset build. **Promotion is forbidden for this QA overlay.**

Candidate runtime SHA256: `837ac370a5be328412cbdc00715c56f1b919957502bc733b7658dffa082bf748`.
Ground-r5 runtime SHA256: `907b5e748829ad1e8661776188a8504886091feb5cff4cc27b256ede6ff69656`.
See `trial-identity.json`, `trial-content-verification.json`, `runtime-layout-audit-r2.json`, and `player-script-compilation-r2.json`.

The dirty source scene keeps the ground-r5 repairs and has only bounded child/loader routine bindings/placements plus disabled review cameras. No reset, branch switch, whole-scene restoration, commit, push or Day deploy occurred. No paid assets/animations were generated. Kanban tools were unavailable in this session; no card was created.

Raw runs, frames, hitches, process-memory records, logs, video and screenshots are retained in `/home/teknetik/.local/state/ward-programme/population-20261129/native/`. This repository keeps identities, source verification, tests, interruption/safety records and final summary copies. Prototype source/recovery overview: `art/ward_population_20261129/README.md`.

## Gameplay, visual review and source preservation

**10/10 city/range checks passed with 100 NPCs present**, using the explicit private mipmap limit 1. The added 79 routines were still active at completion. Assertions retain real keyboard movement, named Warden dialogue, briefing, wheel zoom, locker/pistol tutorial, target shooting, holstering, city dialogue, atomic trading, modal input and Lattice travel. The scoped adapter changes startup/private texture preferences and establishes the crowd; it retains the inherited gameplay assertions. No fresh complete vehicle-delivery suite or full EditMode suite is claimed.

Day/night media passed 2/2 checks, with 18 camera captures. A separate 80-second first-person court motion recording passed 3/3 checks. The children visibly walk to different points and pause. The six-minute trace also contains 44 distinct added residents observed in conversations. After delivery, 5-second worker samples show at least about 70/98 m of off-duty displacement and 12/15 distinct rounded positions; this is sampled chord distance, not an exact continuous path length. See `activity-observation.json` and `worker-off-duty-observation.json`.

**Visual limitation:** `cam_routine_children` is occluded by the Vex stall shutter. Its benchmark frames remain retained and labelled; it is not a child-rendering qualification. The clear court recording uses the existing landmark in first person, after all timed tests. Replace the bad diagnostic angle in a later proper source/build revision. Night faces/yards remain dim, appearances repeat, and locomotion still uses existing clips. These routines do not supply persistent daily schedules, object-use animations for every destination, full physical crowd response or 100 simultaneous cargo-IK jobs. This is a spread population, not a test of 100 people visible together.

Review sheets: `review/day-views.png`, `review/night-views.png`, `review/children-motion-review.png`, `review/workers-motion-review.png`. Video locations are in `run-summaries/*/RAW-LOCATION.txt`; the clear child clip is `children-visual-r3/children-court-motion.mp4` in the private native folder.

The exact source-scene comparison starts from the released ground-r5 SHA `ea629ca3e2dc1aeb3c131151cfd9bd2cd6f11698c566e2023a6011d4f5c21264`. Only nine existing YAML records differ: four added routine-component references, two child positions, two disabled old-walker flags, and the review-camera scene-root reference. No existing record is removed; all existing geometry, renderer, collider and material records are identical. Twelve new records add four routines and the disabled camera group. Current scene SHA is `f117260aabd59beaefb4d30c7c0f2a46eebeac678ec4996fbf4a0fc4a81ee639`. See `scene-record-comparison.json` and `source-freeze.json`.

All NPC heavy work stopped by 12:54:42; fresh closure at 12:55:38 verified no heavy apps/scopes, both locks free, watchdog active, GPU 2,724 MiB used/9,206 MiB free and MemAvailable 21,892,772 KiB. A separate bounded Hauler asset slot follows; source handoff is recorded independently.

No whole-city steady 30/60 FPS, default-budget High, every-frame full-resolution residency or GTA6-level immersion qualification is claimed.
