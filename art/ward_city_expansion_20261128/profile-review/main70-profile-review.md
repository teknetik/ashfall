The main formal queue is complete: all 13 cases have completed reports, native rc0 and health rc0, with 70 valid sample distributions and 14 eligible inherited a/b comparisons. **Substantial retained moving-route hitches and resource limits prevent a blanket steady-pacing or whole-city/default-budget acceptance claim.** This is the completed main70 record; c/final84, sparse follow-up, promotion and installed qualification remain separate.

[Immutable manifest013](./formal-profile-manifest-snapshot-013.json), [raw statistics013](./formal-profile-review-snapshot-013.json) and [main70 JSON](./main70-profile-review.json) preserve exact build/scene/package/launch declarations, actual condition/source IDs, all per-sample counts/tails, original raw-file hashes and comparisons. Both original candidate/baseline scene identities remain unchanged. All 18 current frozen source/wrapper hashes match their owner freeze; the original queue hash matches. No engine/native/GPU job or heavy package payload hashing occurred during this saved-file review.

The evidence inventory comprises 28 inherited samples, eight candidate-only moving samples and 34 candidate-only fixed views, totaling 266,528 raw frames. Every raw dt is finite/positive; none were excluded. The 56 rows over 100 ms across distinct samples are an inventory, not pooled percentiles or an averaged performance result. Mean FPS is count/summed dt; nearest-index percentiles match the existing summarizer. GPU/render timings are unavailable/nonpositive in all 70 samples; no GPU time is inferred.

Candidate-only moving distributions remain separate:

| Sample | Frames | Seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| freight-moving-profile-13 | 30864 | 319.775127 | 96.517826 | 7.212132 / 21.794735 / 25.495969 | 533.749300 | 62 / 29 / 12 |
| freight-moving-profile-20p5 | 26860 | 328.713510 | 81.712492 | 11.025050 / 22.579458 / 25.274115 | 521.093130 | 6 / 1 / 1 |
| works-moving-profile-13 | 30346 | 320.906365 | 94.563410 | 7.495309 / 23.197690 / 25.610104 | 609.025240 | 42 / 20 / 2 |
| works-moving-profile-20p5 | 27824 | 325.298032 | 85.533871 | 9.081285 / 23.995629 / 27.363677 | 594.209135 | 63 / 30 / 10 |
| growers-moving-profile-13 | 46985 | 529.490757 | 88.736204 | 9.644459 / 22.754492 / 25.767567 | 455.164760 | 66 / 50 / 15 |
| growers-moving-profile-20p5 | 34683 | 524.965080 | 66.067252 | 14.205378 / 23.886727 / 27.697803 | 473.424673 | 71 / 24 / 10 |
| karaveen-moving-profile-13 | 10917 | 116.709754 | 93.539740 | 7.509212 / 22.260515 / 25.650993 | 39.950940 | 7 / 0 / 0 |
| karaveen-moving-profile-20p5 | 8781 | 114.750397 | 76.522611 | 11.088952 / 24.308978 / 29.162861 | 46.106618 | 22 / 0 / 0 |

Freight/Works/Growers use dense walking workloads with 210/213/337 checkpoints per warm and sampled route, retaining .22 s settling, optional bounded fine corrections, snapshots and three assertion/report writes per point. Karaveen uses 36 sparse legacy R.walk running legs per pass. The proposed sparse Freight workload uses 44 authored walking endpoints and has not run. These are distinct definitions, not interchangeable continuous-pacing measurements. All dense-case original >100 ms rows/clusters/counters remain in the linked individual reviews and raw013; no control, streaming, GC, CPU/GPU, pressure or shared-timer cause is established.

Inherited comparisons below are candidate minus baseline milliseconds. Both requested repetitions retain their own actual matched condition/definition IDs; no pooling or automatic optimization inference:

| Pair / sample | Δp50 | Δp95 | Δp99 | Δmax | >100 baseline → candidate |
| --- | ---: | ---: | ---: | ---: | --- |
| inherited-a::cam_hill-1300 | -0.101779 | -0.869969 | +0.672150 | +0.504875 | 0 → 0 |
| inherited-a::cam_avenue-1300 | -0.268305 | +0.830980 | +0.634248 | -5.761168 | 0 → 0 |
| inherited-a::cam_gate-1300 | +0.500156 | +0.909112 | +0.990257 | -1.647116 | 0 → 0 |
| inherited-a::cam_hill-2030 | +0.135305 | -1.267282 | -1.181185 | -4.314621 | 0 → 0 |
| inherited-a::cam_avenue-2030 | -0.449519 | -0.906931 | -0.320055 | +0.714164 | 0 → 0 |
| inherited-a::cam_gate-2030 | +0.414789 | -0.545861 | -1.969049 | +2.246181 | 0 → 0 |
| inherited-a::matched-city-walk | +0.896854 | -0.489490 | -2.015434 | -11.866771 | 0 → 0 |
| inherited-b::cam_hill-1300 | +0.915730 | +1.173734 | -0.014782 | -4.714400 | 0 → 0 |
| inherited-b::cam_avenue-1300 | +0.281781 | +1.056724 | -0.533922 | +1.797413 | 0 → 0 |
| inherited-b::cam_gate-1300 | +0.961791 | +1.275680 | +0.811996 | -0.082845 | 0 → 0 |
| inherited-b::cam_hill-2030 | +0.516547 | +0.190236 | -0.971967 | -8.908667 | 0 → 0 |
| inherited-b::cam_avenue-2030 | +0.723576 | +0.546953 | +4.940122 | +10.116514 | 0 → 0 |
| inherited-b::cam_gate-2030 | +0.949731 | +0.236934 | +0.011410 | +2.335149 | 0 → 0 |
| inherited-b::matched-city-walk | +0.290511 | +0.196075 | +3.184642 | +91.368973 | 0 → 6 |

Candidate city means are lower in both a/b pairs; gate p50 costs repeat, while other camera/tail changes vary. Candidate-b city retains six >100 ms frames/max 134.055763 ms; candidate-a zero >100 does not erase them. The saved leg localization is approximate with unaligned host/frame timing, not an exact world-site or causal diagnosis. All 24 inherited fixed-camera samples have zero >100 ms frames.

The [34-view fixed-camera review](./fixed-camera-profile-review.md) records zero >50/>100 ms frames; largest frame 37.865464 ms at Freight dispatch day. Slowest mean is Growers overview night 48.137972 FPS, p50/p95/p99 20.532561/25.557100/29.568260 ms, followed by Freight overview night/day 49.040120/49.569095 FPS. All per-view frame counts, actual durations and tails remain distinct; these candidate-only views have no before counterpart. Six real zone/hour approach prefixes (454 saved checkpoint legs) precede views. Each fixed sample settles 3 s and requests a 7 s recording sleep without sample captures/video/scans/route assertions; actual summed frame durations remain recorded separately.

Whole-case resource observations below include warmup/approaches and all timed samples. They are approximately 1 Hz, with final-observation limits; static caps and dynamic outcomes are separate. No exact frame/pressure synchronization or hitch cause is inferred.

| Case | Pressure observations | Observed peak bytes | high | max / OOM / kill |
| --- | ---: | ---: | ---: | --- |
| oasis-r5-inherited-profile-a | 186 | 7,319,351,296 | 0 | 0 / 0 / 0 |
| districts-r3b-inherited-profile-a | 184 | 10,598,006,784 | 0 | 0 / 0 / 0 |
| oasis-r5-inherited-profile-b | 185 | 9,169,424,384 | 0 | 0 / 0 / 0 |
| districts-r3b-inherited-profile-b | 185 | 8,466,776,064 | 0 | 0 / 0 / 0 |
| districts-r3b-freight-moving-profile-13 | 650 | 10,745,761,792 | 2,054 | 0 / 0 / 0 |
| districts-r3b-freight-moving-profile-20p5 | 665 | 10,752,843,776 | 5,131 | 0 / 0 / 0 |
| districts-r3b-works-moving-profile-13 | 659 | 9,931,063,296 | 0 | 0 / 0 / 0 |
| districts-r3b-works-moving-profile-20p5 | 666 | 10,119,507,968 | 0 | 0 / 0 / 0 |
| districts-r3b-growers-moving-profile-13 | 1056 | 10,564,624,384 | 0 | 0 / 0 / 0 |
| districts-r3b-growers-moving-profile-20p5 | 1072 | 10,743,418,880 | 2,407 | 0 / 0 / 0 |
| districts-r3b-karaveen-moving-profile-13 | 253 | 9,791,438,848 | 0 | 0 / 0 / 0 |
| districts-r3b-karaveen-moving-profile-20p5 | 251 | 8,231,403,520 | 0 | 0 / 0 / 0 |
| districts-r3b-fixed-camera-profiles | 1069 | 9,115,176,960 | 0 | 0 / 0 / 0 |

Freight day/night high counters 2,054/5,131 and Growers night 2,407 remain prominent resource limits. Works-edge 1,070 high events belong to the separate earlier physical stage. Max/OOM/kill zero does not erase high events. Positive Karaveen/fixed-view and zero-high Works/Growers-day outcomes do not establish a shared cause or clear earlier failures.

The private 3072 MB streaming budget/source-resolution textures and unchanged runtime/shipping defaults do not certify default-budget High or whole-city steady pacing. Initial failed household/edge attempts, the Oasis private-display/native crash with unknown root cause, outer art-driver failure, legacy health-format caveat, historical hitch clusters, unresolved stitched paving and Carl's pending in-game verdict remain in their own records. No fresh full Edit Mode suite is claimed.

Main queue finished 18:15:04 on 28 November 2026. The owner's saved handoff at 18:15:31 records no engine/player processes, free lock probes and the bounded vehicle GPU window. This reviewer used lightweight CPU saved-file analysis only; vehicle content is outside the frozen candidate. After explicit vehicle RELEASED/Blender closed, inherited c must complete before a new final84 immutable manifest/stat review while the approved LinuxDevelopment executable path still exists, before promotion. Sparse two-case definitions remain separate. Later portable evidence may relocate only frame/evidence links to byte-identical exports linked to original-manifest/export-index hashes, preserving historical actual launch/settings/clock fields. Installed r5 remains the normal player until the lead deliberately completes qualification/promotion; no promotion occurred here.
