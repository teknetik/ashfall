Freight's completed daylight diagnostic moving profile retains 12 frames over 100 ms, including a 533.749 ms frame and ten consecutive long frames totaling 1.366490 s. Its high mean FPS does not establish steady pacing. Native/health rc0 and 1,263/1,263 functional assertions establish the recorded functional scope, with these performance and resource limits retained.

Case `districts-r3b-freight-moving-profile-13`; candidate `districts-r3b`; scene `bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95`. [Complete JSON](./freight-day-moving-tail-review.json) preserves every hitch's entire raw row, cumulative interval, cluster, input identities and resource observations. [Immutable review005](./formal-profile-review-snapshot-005.json) contains exact condition/definition IDs and saved launch/settings/streaming/health/source evidence. It records 29 complete valid samples and 41 incomplete samples; all 14 inherited a/b comparisons remain eligible.

| Frames | Summed seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| ---: | ---: | ---: | --- | ---: | --- |
| 30,864 | 319.775127 | 96.517826 | 7.212132 / 21.794735 / 25.495969 | 533.749300 | 62 / 29 / 12 |

All raw timing rows are valid and all record Play. Percentiles use the existing nearest-index method; mean FPS is frame count divided by summed elapsed seconds. No frames or slow intervals were discarded.

| Index (zero-based) | Cumulative interval (s) | dt ms | Speed | Allocated bytes | mainMs | cpuMs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 28353 | 271.135384–271.669133 | 533.749300 | 0 | 10,429 | 533.747624 | 16.576981 |
| 29221 | 284.252928–284.360926 | 107.998669 | 3.502013 | 484,517 | 107.992800 | 15.945677 |
| 29222 | 284.360926–284.508009 | 147.082835 | 0 | 921,627 | 147.080407 | 24.852614 |
| 29223 | 284.508009–284.624082 | 116.073035 | 0 | 516,505 | 116.066802 | 47.231353 |
| 29224 | 284.624082–284.764491 | 140.409186 | 0 | 541,419 | 140.405318 | 107.998368 |
| 29225 | 284.764491–284.871195 | 106.703669 | 3.502001 | 551,079 | 106.692420 | 147.084084 |
| 29226 | 284.871195–285.065868 | 194.672942 | 0 | 865,011 | 194.669024 | 116.072309 |
| 29227 | 285.065868–285.236253 | 170.384884 | 0 | 556,418 | 170.378103 | 140.415164 |
| 29228 | 285.236253–285.357963 | 121.710600 | 0 | 517,233 | 121.702033 | 106.697174 |
| 29229 | 285.357963–285.486118 | 128.155008 | 0 | 541,767 | 128.140242 | 194.678468 |
| 29230 | 285.486118–285.619418 | 133.299649 | 3.502001 | 869,729 | 133.292979 | 170.387061 |
| 29245 | 286.492015–286.613339 | 121.324547 | 0 | 921,082 | 121.316709 | 29.071480 |

Consecutive >100 ms runs comprise the singleton 28353, ten rows 29221–29230 (maximum 194.672942 ms), and singleton 29245. Three hitch rows record nonzero speed. Speed 0 elsewhere does not establish whether control, streaming, GC or another activity caused a hitch. Allocation volume is not GC pause time or collection count; differing main/cpu timing feeds lack a saved common frame identity. GPU and render timing are unavailable/nonpositive throughout. There is no saved common host/frame timestamp or per-frame player XZ; these offsets are cumulative frame durations, not exact world positions.

This workload includes 210 real-keyboard warm checkpoints and 210 sampled checkpoints at spacing ≤2 m. The timed window surrounds the full sampled route, including key release, .22 s settling at each point, optional bounded fine corrections/additional .22 s settling, snapshots/floor checks and three assertion/report writes per point. No captures, video or periodic texture scans occur inside the window under the reviewed source and owner policy. This is a dense diagnostic-control workload. The inherited city profile samples seven sparse running legs, so their means/tails cannot be directly compared as equivalent traversal workloads.

The 650 approximately 1 Hz whole-case player-pressure observations retain **2,054 memory.high events**, peak **10,745,761,792 bytes**, and observed max/OOM/kill counters 0. Observations span 16:29:07–16:39:57 UTC, including warmup. They do not establish a synchronized hitch-pressure relationship or a cause. These events are additional to the independently retained Works-edge 1,070 high events. Startup texture usage/residency is separate from the configured private 3072 MB streaming budget and does not prove full-route residency.

Keep the active formal queue unchanged, then run the separately planned unchanged inherited c pair if the owner proceeds. If substantial tails recur in other dense moving-zone profiles, one bounded sparse real-keyboard follow-up of the worst route could help assess continuous pacing after queue/c. It should retain game/caps/quality, avoid captures/scans during sampling, cross the same physical passages without teleports, and use a separately declared workload. It must not replace or pool these retained diagnostic tails. This is a recommendation only; no new source, runtime instrumentation, tests or native work were created or executed.
