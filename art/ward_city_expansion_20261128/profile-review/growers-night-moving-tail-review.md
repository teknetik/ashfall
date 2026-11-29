Growers' finalized night diagnostic profile retains ten frames over 100 ms, maximum 473.424673 ms, plus 2,407 observed memory.high events. The report finished at 17:48:46 on 28 November 2026 with 2,025/2,025 functional assertions, native rc0 and health rc0, with no nested failures. These successes do not clear pacing or resource limits.

[Immutable snapshot010](./formal-profile-review-snapshot-010.json) records 34 complete valid samples, 36 incomplete samples and all 14 eligible inherited a/b comparisons. Original source/queue hashes match. [Exact Growers-night JSON](./growers-night-moving-tail-review.json) preserves all raw hitch counters, cumulative intervals, consecutive groups, source/condition/definition identities and whole-case pressure observations. Earlier snapshots and the [daylight review](./growers-day-moving-tail-review.md) remain unchanged.

| Frames | Summed seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| ---: | ---: | ---: | --- | ---: | --- |
| 34,683 | 524.965080 | 66.067252 | 14.2053785 /23.8867272 /27.6978035 | 473.424673 | 71 /24 /10 |

All raw durations are finite/positive and record Play; no frames were excluded or pooled. Mean FPS is count divided by summed elapsed seconds; percentiles use the existing nearest-index method.

| Index (zero-based) | Cumulative interval (s) | dt ms | Speed | Allocated bytes | mainMs | cpuMs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2537 | 54.324237–54.797662 | 473.424673 | 0.000000 | 13,409 | 473.419912 | 22.346009 |
| 12641 | 202.559953–202.683434 | 123.480439 | 3.501989 | 491,286 | 123.471885 | 74.464811 |
| 12642 | 202.683434–202.785795 | 102.360941 | 0.000000 | 568,911 | 102.351988 | 92.494977 |
| 12643 | 202.785795–202.902168 | 116.373762 | 0.000000 | 870,414 | 116.371776 | 47.118319 |
| 12644 | 202.902168–203.016650 | 114.481390 | 3.502037 | 486,004 | 114.467027 | 123.479626 |
| 12647 | 203.143867–203.249422 | 105.554946 | 0.000000 | 486,906 | 105.551828 | 114.474346 |
| 12648 | 203.249422–203.391307 | 141.884580 | 0.000000 | 549,869 | 141.877352 | 95.101834 |
| 12649 | 203.391307–203.523724 | 132.417649 | 3.501989 | 925,945 | 132.406338 | 32.112758 |
| 12656 | 203.868034–203.973293 | 105.259120 | 0.000000 | 487,179 | 105.251151 | 37.675959 |
| 12657 | 203.973293–204.087747 | 114.453770 | 0.000000 | 868,777 | 114.443954 | 74.554900 |

The ten >100 ms rows form four consecutive-index groups: singleton 2537, rows 12641–12644, rows 12647–12649 and rows 12656–12657. The longest run is four frames totaling 0.456697 s. Nine later hitches span 202.559953–204.087747 s with intervening sub-100 ms frames retained; they are not a nine-frame strictly consecutive run. The separate maximum spans 54.324237–54.797662 s. Three hitch rows record nonzero speed, and others zero; neither speed/state nor allocation volume establishes cause.

Whole-case pressure evidence contains **1,072 approximately 1 Hz observations**, peak **10,743,418,880 bytes**, **2,407 memory.high events**, and observed max/OOM/kill counters 0, spanning 17:30:53–17:48:46 UTC and including warmup. These pressure observations have no shared timestamp with raw frame rows, so no exact hitch-pressure relationship or cause is established. Zero max/OOM/kill does not erase high events. Prior Works-edge 1,070/Freight-day 2,054/Freight-night 5,131 high events, earlier failures/crash/hitches and final-observation limits remain retained.

The unchanged longest dense diagnostic definition uses 62 authored endpoints expanded to 337 warm plus 337 sampled real-keyboard checkpoints at ≤2 m spacing. The route retains the old-core approach, north passage/shared apron, nursery/field/channel/packing loops and actual gate return. Each sampled point includes key release/.22 s settling, optional bounded fine corrections, snapshots, expected-floor/grounding/camera checks and three assertion/report writes inside the timed window. No sample captures/video/periodic texture scans occur under the reviewed source and owner policy. Do not pool or directly compare this as an equivalent workload with Freight 210, Works 213, inherited 7 running legs or proposed sparse 44 Freight endpoints; day/night also retain separate hour definitions.

No common host/frame timestamp or per-frameXZ establishes an exact site, recurring location or elapsed-time trigger. Allocation bytes are not GC pause/collection counts; mainMs/cpuMs use different feeds without a saved common frame identity. GPU0/render−1 are unavailable timings, not zero execution cost. No runtime/source/cap/quality changes or engine/native/GPU jobs were performed. Karaveen/fixed profiles, separately planned inherited c, any owner-selected sparse follow-up and installed qualification remain pending stages; overall steady pacing remains unqualified.
