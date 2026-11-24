# Freight investigation qualification on Dawn

The reference player was `batch-playtest-b2`. The first freight player was `batch-freight-investigation`. Both were built from the native Unity project. The freight branch starts from `7356b8836` and adds the two chapters, recipe pin, gate readout, journal and bench repairs described in the [chapter record](../../../../art/freight_investigation_20261123/README.md).

## Editor and native checks

- The first [full Edit Mode run](editmode/editmode-1.summary) passed 795 of 802. It reproduced the previously documented held-grip-scale failure. Five failures led to spacing, interface or expectation fixes. One test setup received an asynchronous Unity MCP connection error.
- After the fixes, the [focused run](editmode/editmode-review2.summary) passed all 39 cases, including all six newly failing cases. They cover actual bench visibility across the recipe, salvage spacing, the charge-cell fixture, UI text and focus, old saves, freight recovery, reward accounting and Continue.
- The [scene installer](passes/freight-review2.log) checked the independent cart, interactive distance from every salvage node, references, freight dialogue, route and loading job.
- The [city loop](native/cityloop-legacy/city-loop.json) passed on the first player. The [recipe-pin run](native/recipe-pin-cut1/report.json) used real controls at Brann’s, a loot cache and a merchant, then restarted and unpinned the recipe. The [initial story run](native/freight-story-pin/report.json) records the clear and dust gate, cairn, worker and manifest paths, and both second-chapter outcomes. Several first-attempt phases failed. The report preserves those failures.
- The [review build result](build/build-freight-review2.result) identifies `batch-freight-review2`. On this player, the [story run](native/freight-story-retry/report.json) recorded both first deliveries via regular interaction, a single seal leaving inventory on each route, the hostile patrol at the repaired winch and one 12-credit payment. An early pistol attempt died before damaging the Foreman. The [home and journal run](native/home-journal-legacy/report.json) passed 38/38, including Continue from the bunk.
- The [bench recovery run](native/bench-pinched-fixed/report.json) passed 15/15 on the first freight player. A real bad tuck was followed by leaving, reopening, exposing the pinched lead, physically repairing it, refitting the plate and finishing the grip. [Before](native/bench-pinched-baseline/run/02-resumed.png) and [after](native/bench-pinched-fixed/run/02-resumed.png) show the change at the same stage.
- Both [waystation branches on the final player](native/freight-waystation-review2/report.json) passed all 19 checks from post-Foreman saves, including the deferred recipient, seal consumption, journal completion and evidence question.
- Human playtesting is deferred. The native checks use isolated saves, authored landmarks and input automation. They cannot measure blind discovery time or whether a player understood the outcome.

## Performance method

Each sample is a native Linux OpenGLCore player at 1920×1080, High, 100% render scale, TAA and uncapped presentation on the i9-10850K and 12 GB RTX 3060. Each run includes a five-second walk along the avenue from the East Gate and two five-second fixed views at 13:00 and 20:30. These short samples cover the changed area. The raw timings include frame counts, percentile timings and unavailable counters.

| View and time | Reference 1 FPS | First freight FPS | Reference 2 FPS | Review 2 FPS | Review 2 p50 / p95 / p99 (ms) |
| --- | ---: | ---: | ---: | ---: | --- |
| Avenue walk, 13:00 | 43.7 | 45.5 | 47.0 | 47.5 | 18.9 / 34.4 / 51.3 |
| Avenue walk, 20:30 | 39.1 | 38.3 | 39.8 | 43.0 | 22.4 / 27.9 / 31.9 |
| Ration taps, 13:00 | 74.5 | 94.3 | 96.4 | 104.7 | 9.1 / 13.5 / 16.8 |
| Ration taps, 20:30 | 94.4 | 96.6 | 102.1 | 96.9 | 9.7 / 14.8 / 18.7 |
| Node 07, 13:00 | 118.1 | 176.5 | 174.5 | 202.5 | 4.4 / 9.1 / 12.9 |
| Node 07, 20:30 | 110.2 | 124.1 | 119.9 | 107.2 | 8.6 / 15.4 / 20.9 |

The revised avenue walk averaged 47.5 FPS at 13:00 and 43.0 FPS at 20:30. The previous build also missed 60 FPS in both runs. The dock results varied across runs. These samples do not qualify the whole district at 60 FPS. Full distributions, the GPU and driver identity and test conditions are in [reference 1](native/perf-before1/timings.json), [first freight](native/perf-after1/timings.json), [reference 2](native/perf-before2/timings.json) and [review 2](native/perf-after2/timings.json).

The [rifle quest](native/rifle-legacy/report.json) passed 42/42 on review 2. The rifle camera check ran at the range. Its first attempt at the depot lost the equipped rifle to an enemy during the screenshots. The [burn-zone suite](native/burn-zones-legacy/report.json) passed 67/67 on review 2. [Continue and cached worker report](native/freight-resume-wreck/report.json) passed 9/9 on the same build.

## Depot Foreman

The [early walking run](native/freight-early-lateral/report.json) passed 9/9. From the West Gate the character walked out, set down the pack, cleared the depot patrols and defeated the Foreman with the Stabilised Grip pistol and no armour. The fight took 27.45 seconds from first boss damage, with 90 shots across the entire approach and zero downs. Real cache input yielded the core and Warden Relay Key, the 40-credit order reward and the next freight report. Keep the Charge stayed active. Fixture and travel details matter: the run began at the post-camp story state, used first-person QA camera positioning and shortened the return trip after combat. The [walking combat trace](native/freight-early-lateral/early-tactical/early-tactical-fight.json) records hits, enemy states and positions.

A [geared walking run](native/foreman-geared-walk/normal-walk/early-tactical-fight.json) took 29.68 seconds from first boss damage and 137 shots across the whole approach, with zero downs. Its subsequent straight-line return to the pack stalled against the checkpoint scenery. The earlier attempts that entered the depot among patrolling droids also failed. Single successful fight times describe those runs only.

The [final geared collection run](native/foreman-geared-collection/report.json) passed 9/9. After walking the approach with a field rifle and armour, it killed the Foreman with zero downs, retrieved the core and key, received the 40-credit reward and advanced the regular order. Post-fight travel was shortened and the test collected from the actual wreck through the loot window. A previous retry opened a nearby wreck and missed the core. The final harness checks the mission items in the open cache and can select them individually.

## Project records

The shared-memory service rejected the project recall and retention requests for insufficient credits. No Ashfall Kanban tool was available in this session. The chapter and verification records are stored in this checkout.
