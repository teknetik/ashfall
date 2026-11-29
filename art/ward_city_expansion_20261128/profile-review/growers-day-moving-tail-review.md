Growers' finalized daylight diagnostic profile retains 15 frames over 100 ms, maximum 455.164760 ms, including nine consecutive long frames totaling 1.184415 s. The report finished at 17:30:52 on 28 November 2026 with 2,025/2,025 functional assertions, native rc0 and health rc0, and no nested failures. These functional/health checks do not establish steady pacing.

[Immutable snapshot009](./formal-profile-review-snapshot-009.json) records 33 complete valid samples, 37 incomplete samples and all 14 eligible inherited a/b comparisons. Original source/queue hashes match. [Exact Growers JSON](./growers-day-moving-tail-review.json) retains every complete raw hitch row, consecutive group, cumulative interval, condition/definition/source identity and resource observation. Earlier snapshots and failures remain unchanged.

| Frames | Summed seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| ---: | ---: | ---: | --- | ---: | --- |
| 46,985 | 529.490757 | 88.736204 | 9.644459 / 22.754492 / 25.767567 | 455.164760 | 66 / 50 / 15 |

All raw dt rows are finite/positive and record Play; none were excluded or pooled. Mean FPS is count divided by summed elapsed seconds, with the existing nearest-index percentile method.

| Index (zero-based) | Cumulative interval (s) | dt ms | Speed | Allocated bytes | mainMs | cpuMs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 6635 | 74.433235–74.888400 | 455.164760 | 3.502014 | 10,721 | 455.159033 | 16.063444 |
| 12343 | 141.007110–141.109146 | 102.036327 | 0.000000 | 516,121 | 102.027768 | 37.086016 |
| 12344 | 141.109146–141.219288 | 110.141434 | 0.000000 | 488,321 | 110.136732 | 96.843035 |
| 12345 | 141.219288–141.371743 | 152.455434 | 3.501989 | 899,247 | 152.442715 | 52.393546 |
| 12346 | 141.371743–141.501558 | 129.815027 | 3.501989 | 515,392 | 129.811234 | 102.035050 |
| 12347 | 141.501558–141.610938 | 109.380327 | 3.501989 | 518,667 | 109.375074 | 110.145878 |
| 12348 | 141.610938–141.724304 | 113.365851 | 0.000000 | 552,696 | 113.360045 | 152.447638 |
| 12349 | 141.724304–141.905851 | 181.546748 | 0.000000 | 918,009 | 181.532319 | 129.817426 |
| 12350 | 141.905851–142.071817 | 165.965855 | 0.000000 | 519,338 | 165.960551 | 109.382905 |
| 12351 | 142.071817–142.191525 | 119.708100 | 3.502037 | 515,842 | 119.695781 | 113.373938 |
| 12362 | 142.866386–142.973266 | 106.880665 | 3.501989 | 514,651 | 106.876253 | 30.101858 |
| 12365 | 143.102692–143.215606 | 112.914000 | 0.000000 | 490,766 | 112.908785 | 106.885678 |
| 12368 | 143.330416–143.442066 | 111.650310 | 3.501989 | 900,492 | 111.645818 | 112.917059 |
| 35596 | 381.356455–381.463329 | 106.874034 | 0.000000 | 488,615 | 106.869812 | 24.893736 |
| 35618 | 382.656201–382.766308 | 110.106111 | 3.502000 | 866,623 | 110.099999 | 32.764731 |

The 15 hitches form seven consecutive-index groups: singleton6635, nine rows12343–12351, and singletons12362,12365,12368,35596,35618. The nine-frame group spans141.007110–142.191525s and its longest frame is181.546748ms. The 455.164760ms maximum is a separate frame at74.433235–74.888400s. Other nearby sub-100ms frames remain in the raw stream. Eight hitch rows record nonzero speed; the remainder record zero. Neither state nor speed establishes a hitch cause.

Whole-case pressure evidence contains **1,056 approximately1Hz observations**, peak **10,564,624,384 bytes**, and observed high/max/OOM/kill counters **0**, spanning17:13:14–17:30:51UTC and including warmup. Those observations are not synchronized with individual hitch rows, and the final subsecond remains outside the sample log. No pressure/GC/streaming/control/CPU/GPU cause is inferred. Prior Works-edge1,070/Freight-day2,054/Freight-night5,131 high events and earlier failures/crash/hitches remain retained.

The longest current dense diagnostic definition uses62 authored Growers endpoints expanded into **337 warm plus337 sampled checkpoints** at≤2m spacing. The route retains the old-core approach, north passage/shared apron, nursery/field/channel/packing loops and real return to the inherited East Gate. Each sampled point uses unchanged real-keyboard D.walk_point, key release/.22s settling, optional bounded fine corrections, snapshots, expected-floor/grounding/camera checks and three assertion/report writes inside the timed window. No sample captures/video/periodic texture scans occur under the reviewed source and owner policy. Do not pool or directly compare these timings as an equivalent workload with Freight210, Works213, inherited7 running legs or proposed sparse44 Freight endpoints.

No common host/frame timestamp or per-frameXZ establishes an exact location, recurring site or common elapsed-time trigger. Allocation volume is not a GC pause or collection count. mainMs/cpuMs use distinct feeds without a saved common frame identity; GPU0/render−1 timings are unavailable. Native success and a high route mean do not erase the retained tails or certify broad/default-budget/installed performance.

Remaining profiles, separately planned inherited c, any owner-selected sparse follow-up and installed qualification remain separate stages. This review changed no runtime, source, caps, quality or active queue and launched no native/engine/GPU job.
