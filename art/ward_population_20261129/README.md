# Ward population trial — 29 November 2026

**100 NPCs work functionally, but 50 is the safer tested target.** The 100-person core walk repeatedly hitches. The normal installed game remains **ground-r5**: the new routines are in source and a QA candidate, awaiting a proper combined player build.

## Measured walking performance

| Total NPCs | Day core / yard FPS | Night core / yard FPS* |
|---|---:|---:|
| 25 | 61 / 87 | 46 / 71 |
| 50 | 57 / 80 | 43 / 61 |
| 100 | 48 / 63–68 | 37 / 43 |

RTX 3060 12 GB, 1080p, normal original animation playback and every-frame routine simulation. Day uses source textures/mipmap limit 0; *night uses private mipmap limit 1 after the source-texture night run hit GPU allocation failures, even after returning to 21 people. Both use a private 3,072 MB streaming target. Shipping defaults are unchanged. These are bounded walk samples, not whole-city steady-FPS certification.

The 25/50-person cases had no frames over 50 ms in their nine day or reduced-texture night samples. At 100, the core walk has repeated hitch clusters: eight frames over 100 ms/max 168 ms initially, sixteen/max 263 ms in a fresh daylight repeat, and thirteen/max 160 ms in reduced-texture night testing. Texture headroom alone does not explain the persistent hitch; GPU execution timing is unavailable. Do not replace these results with only the average FPS.

Full protocols, baselines, failures, timings, memory and review limits: [qualification report](../../unity/evidence/population/20261129/README.md).

## What changed in the prototype

The fixture uses 17 existing adult character templates. Totals include the original 21 people and add 4, 29 or 79, excluding hero/enemies and deduplicating legacy Warden animation wrappers. At 100, added residents are spread across nine areas: Core, South court, Cistern court, Repair court, Seed court, Karaveen, Freight, Works and Growers. Existing named/story residents retain their interactions; copied residents have no duplicate quest/barker logic.

Residents choose destinations, avoid recent choices, vary pauses, sometimes visit another district, and converse with a nearby partner. Forty-four added residents were observed conversing during the six-minute soak. Routine simulation runs each frame while in Play, including off camera; existing renderer/animation visibility culling remains active. There is no low-rate distant brain or simplified replacement animation for the test.

The children use different court destinations and pauses, with occasional single play actions. In the six-minute soak they completed 10/11 journeys, travelled 82/110 m and performed two play actions each. They still stay around their home court. A clear, separate 80-second first-person recording confirms movement and pauses; the added diagnostic child camera itself is badly occluded and remains explicitly labelled as such.

Each loader delivers once, leaves its designated crate at the destination, returns empty, then walks/rests/converses around the yard. Physical resupply of the designated crate can restart a job. Worker traces confirm movement after returning, rather than a permanent idle. This is a finite per-session job prototype, not a completed resupply economy or persistent job queue.

Existing walk/idle/talk/play clips and character appearances are reused. This does not yet provide unique identities, a full daily-life schedule, detailed object-use animation at every destination, or final crowd collision/footplant polish. No paid generation or new animation assets were used.

## Validation and delivery state

- Focused EditMode tests: **15/15**. Saved/reopened scene: **3,653 graph nodes, two children, two workers, zero failures**.
- Corrected native 100-person six-minute soak: **8/8**, all 79 added residents completed multiple journeys.
- Fresh paired daylight 21/100/21: **27 samples, 7/7 checks**. Night half-texture 21/25/21/50/21/100/21: **63 samples, 15/15 checks**.
- City/range dialogue, trading, travel, controls and tutorial regression with 100 present: **10/10**. Day/night capture checks **2/2**; clear child recording **3/3**.
- All original geometry/render/collider scene records remain identical to released ground-r5; only routine bindings, two child starting positions and disabled review cameras change. The normal player's runtime DLL is still byte-identical to ground-r5.

Three full builds stopped on watchdog memory/pressure limits. Unity also rejected a forced scripts-only build's cache verification. For testing, a private ground-r5 copy uses independently compiled player scripts, matching symbols, one Unity-generated startup entry and external verified route data. An independent audit found no serialized-field/base-type differences across 755 existing runtime types. All 346 inherited package files were checked; only DLL/PDB/startup manifest differ. **This audited QA overlay must not be promoted as a successfully built player.** The regular installed player is untouched.

## Source and recovery

Runtime files are `ResidentRoutine.cs`, `PopulationTrial.cs` and `KaraveenVehicles/CargoWorkerLoop.cs`; authoring is `Editor/WardPopulation20261129.cs`. The saved scene retains the ground-r5 repair. Route inputs in this directory are `lanes.json` and `children-lanes.json`; exported Resources networks contain 3,535 adult nodes/19,677 links and 118 child nodes/666 links. Reexport/reverify them after future geometry or parked-vehicle changes.

The explicit population fixture requires a Development player, `ATHEN_POPULATION_TRIAL=1` and `--athen-qa`; extra people are not placed in ordinary saves. The source child/loader components work independently of that fixture after a proper full asset build. Compatibility-only new Cargo fields are currently NonSerialized; do not restore an old whole runtime/scene to integrate the next vehicle.

Frozen source hashes, snapshots, run summaries, original child placements, scene comparison, build failures and exact candidate identity are under `unity/evidence/population/20261129`. Raw frames, logs and video remain under `/home/teknetik/.local/state/ward-programme/population-20261129/native/`. Original Cargo/source-scene recovery is in that programme's `source-before/`; use bounded recovery, never a whole-scene restore over later work.

No commit, push or Day deployment occurred. GPU jobs used both shared locks, capped scopes, the watchdog and explicit bounded reservations; heavy work is now released. See `coordination.json` and the separate source handoff.
