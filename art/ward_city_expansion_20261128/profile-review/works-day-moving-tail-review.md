Works' finalized daylight diagnostic moving profile retains two isolated frames over 100 ms, maximum 609.025240 ms. Its 1,281/1,281 functional assertions, native rc0 and health rc0 pass, with report finish 17:02:05 on 28 November 2026. These functional/health results do not establish steady pacing.

[Immutable snapshot007](./formal-profile-review-snapshot-007.json) records 31 complete valid samples, 39 incomplete samples and all 14 eligible inherited a/b comparisons. Source and original queue hashes still match. [Exact Works JSON](./works-day-moving-tail-review.json) preserves both complete raw hitch rows, cumulative intervals, clusters, source/workload/condition identities and resource observations. Original snapshots and failed attempts remain unchanged.

| Frames | Summed seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| ---: | ---: | ---: | --- | ---: | --- |
| 30,346 | 320.906365 | 94.563410 | 7.495309 / 23.197690 / 25.610104 | 609.025240 | 42 / 20 / 2 |

All raw frame durations are finite/positive and record Play; none were excluded or pooled. Mean FPS is frame count divided by summed elapsed seconds, and percentiles use the existing nearest-index method.

| Index (zero-based) | Cumulative interval (s) | dt ms | Speed | Allocated bytes | mainMs | cpuMs | Tris / setPass |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 10793 | 100.069074–100.189491 | 120.416880 | 3.501864 | 922,607 | 120.404432 | 75.313641 | 5,032,578 / 141 |
| 25474 | 263.469299–264.078324 | 609.025240 | 3.502017 | 10,799 | 609.023266 | 8.046543 | 2,886,258 / 212 |

Both >100 ms clusters consist of one frame. Both record layoutPasses 0, GPU 0 and render −1; GPU/render timing is unavailable rather than zero execution cost. Allocation bytes do not measure GC pauses or collection counts. mainMs and cpuMs use different feeds without a saved common frame identity. Nonzero recorded speed establishes neither the hitch cause nor continuous motion throughout the stalled interval. There is no common host/frame timestamp or per-frame XZ; no exact world location or recurring elapsed-time trigger is inferred.

The 659 approximately 1 Hz whole-case pressure observations, from 16:51:06–17:02:05 UTC, retain peak **9,931,063,296 bytes** and observed high/max/OOM/kill counters **0**. These observations include warmup and do not synchronize pressure to individual hitches. Large Works13 tails occur without observed high events in this case, but this does not identify a cause or erase the separately retained Works-edge 1,070 high events and Freight-day/night 2,054/5,131 high events. No blanket pressure-free or steady-pacing conclusion follows.

The exact workload uses 61 authored Works endpoints expanded into 213 warm and 213 sampled checkpoints at ≤2 m spacing. Each sampled checkpoint retains real keyboard walking, key release/.22 s settling, bounded fine corrections, snapshots, expected grade/grounding and camera checks, and three assertion/report writes inside the window. Grade is evaluated at measured XZ rather than asserting Y0. No captures/video/periodic texture scans run inside the sample under the reviewed source and owner policy. This remains a dense diagnostic workload, different from the seven sparse inherited running legs and proposed 44-endpoint sparse Freight walk. Their means/tails are not equivalent-workload comparisons.

The current queue and planned inherited c pair remain unchanged. The isolated sparse Freight candidate is a separately declared follow-up awaiting the owner's launch decision after queue/c and other-zone review; it cannot replace these dense results. No runtime optimization, cap/quality change, new engine job or expansion of the deliverable was performed. Cause and overall candidate performance/installed qualification remain pending.
