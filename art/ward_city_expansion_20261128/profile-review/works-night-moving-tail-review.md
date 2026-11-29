Works' finalized night diagnostic profile retains ten frames over 100 ms, maximum 594.209135 ms. The report finished at 17:13:13 on 28 November 2026 with 1,281/1,281 functional assertions, native rc0 and health rc0. There are no nested report failures. These checks do not establish steady pacing or clear prior limits.

[Immutable snapshot008](./formal-profile-review-snapshot-008.json) records 32 complete valid samples, 38 incomplete samples and all 14 eligible inherited a/b comparisons. Original queue/source hashes match. [Exact night JSON](./works-night-moving-tail-review.json) preserves all ten complete raw hitch rows, cumulative intervals, consecutive groups, condition/definition/source identities and pressure observations. Earlier snapshots and the [Works daylight review](./works-day-moving-tail-review.md) remain unchanged.

| Frames | Summed seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| ---: | ---: | ---: | --- | ---: | --- |
| 27,824 | 325.298032 | 85.533871 | 9.081285 / 23.995629 / 27.363677 | 594.209135 | 63 / 30 / 10 |

All raw frame durations are finite/positive and record Play. None were excluded or pooled. Mean FPS is frame count divided by summed elapsed seconds; percentiles use the existing nearest-index method.

| Index (zero-based) | Cumulative interval (s) | dt ms | Allocated bytes | mainMs | cpuMs |
| --- | --- | ---: | ---: | ---: | ---: |
| 10155 | 95.241340–95.351509 | 110.169552 | 539,978 | 110.163587 | 66.585083 |
| 10160 | 95.603949–95.706592 | 102.642991 | 868,176 | 102.635653 | 26.477437 |
| 10169 | 96.185721–96.293755 | 108.034216 | 417,603 | 108.028834 | 95.772183 |
| 10170 | 96.293755–96.468829 | 175.073788 | 484,443 | 175.065595 | 46.256497 |
| 10171 | 96.468829–96.570559 | 101.730607 | 541,602 | 101.724884 | 87.669390 |
| 10174 | 96.722518–96.856399 | 133.880675 | 920,863 | 133.874339 | 101.731010 |
| 10175 | 96.856399–96.962341 | 105.941780 | 516,047 | 105.932935 | 87.138767 |
| 10180 | 97.259801–97.374504 | 114.703655 | 864,374 | 114.698976 | 72.965283 |
| 10181 | 97.374504–97.485109 | 110.604294 | 541,115 | 110.595403 | 79.475839 |
| 24221 | 260.877542–261.471751 | 594.209135 | 11,015 | 594.206044 | 24.054051 |

The ten rows form six consecutive-index groups: 10155, 10160, 10169–10171, 10174–10175, 10180–10181 and 24221. The longest strictly consecutive >100 ms run is three frames. The nine early hitches span a broader 95.241340–97.485109 s interval that includes retained sub-100 ms frames; this is not a nine-frame consecutive >100 ms run. All ten hitch rows record speed 0. This does not establish a control, streaming, GC or other cause. The JSON also retains layout/triangle/setPass and other counters without assigning cause.

The 666 approximately 1 Hz whole-case pressure observations, from 17:02:07–17:13:13 UTC, retain peak **10,119,507,968 bytes** and observed high/max/OOM/kill counters **0**. Observations include warmup and are not synchronized with individual raw frames. Works day/night large tails occur without observed high events in those cases; this neither identifies a cause nor removes Works-edge 1,070 high events, Freight-day 2,054 high events or Freight-night 5,131 high events. Final-observation and missing-common-clock limits remain.

The unchanged workload uses 61 authored endpoints expanded to 213 warm and 213 sampled real-keyboard checkpoints at ≤2 m spacing. Key release/.22 s settling, optional bounded fine corrections, snapshots, actual-grade/grounding/camera checks and three assertion/report writes per point remain inside the sampled window. Grade is evaluated at actual measured XZ rather than fixed Y0. No captures/video/periodic texture scans occur inside the window under the reviewed source and owner policy. This workload differs from inherited seven-leg running profiles and the separate proposed sparse 44-endpoint Freight walk; cross-workload means/tails are not equivalent comparisons.

No shared host/frame timestamp or per-frame XZ establishes an exact hitch location, recurring site or common elapsed-time trigger across Works day/night or other zones. Allocation bytes do not measure GC pauses or collection counts. mainMs/cpuMs use separate feeds without a saved common frame identity; GPU 0/render −1 are unavailable measurements. No runtime optimization, source/cap/quality change or new native/engine/GPU job was performed. Remaining profiles, the separately planned inherited c pair, any owner-selected sparse follow-up and installed qualification remain separate pending stages.
