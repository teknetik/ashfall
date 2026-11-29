# Repeated inherited A/B evidence — snapshot004

**All28 inherited samples are complete/valid and all14 explicit condition/definition pairs match. The candidate city walk has lower mean FPS in both attempts; candidate-b also has six >100ms frames, maximum134.056ms. Retain that hitch cluster and the mixed individual percentile changes.** No cause, optimization or whole-city/default-budget/installed verdict is established. Forty-two new-zone/Karaveen/fixed-view samples remain pending.

## Individual comparisons

Deltas are candidate minus baseline, milliseconds except FPS. Values are displayed to six decimals; JSON retains unrounded results. No per-view/run averaging is performed.

| Attempt/sample | Mean FPS baseline→candidate | p50 delta | p95 delta | p99 delta | Maximum delta | >100ms baseline/candidate |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| inherited-a::cam_hill-1300 | 50.535→51.254 | -0.101779 | -0.869969 | +0.672150 | +0.504875 | 0/0 |
| inherited-a::cam_avenue-1300 | 46.747→47.606 | -0.268305 | +0.830980 | +0.634248 | -5.761168 | 0/0 |
| inherited-a::cam_gate-1300 | 69.144→67.262 | +0.500156 | +0.909112 | +0.990257 | -1.647116 | 0/0 |
| inherited-a::cam_hill-2030 | 50.226→50.300 | +0.135305 | -1.267282 | -1.181185 | -4.314621 | 0/0 |
| inherited-a::cam_avenue-2030 | 47.981→49.320 | -0.449519 | -0.906931 | -0.320055 | +0.714164 | 0/0 |
| inherited-a::cam_gate-2030 | 65.405→63.920 | +0.414789 | -0.545861 | -1.969049 | +2.246181 | 0/0 |
| inherited-a::matched-city-walk | 65.921→63.334 | +0.896854 | -0.489490 | -2.015434 | -11.866771 | 0/0 |
| inherited-b::cam_hill-1300 | 50.812→48.392 | +0.915730 | +1.173734 | -0.014782 | -4.714400 | 0/0 |
| inherited-b::cam_avenue-1300 | 47.745→46.857 | +0.281781 | +1.056724 | -0.533922 | +1.797413 | 0/0 |
| inherited-b::cam_gate-1300 | 68.767→64.615 | +0.961791 | +1.275680 | +0.811996 | -0.082845 | 0/0 |
| inherited-b::cam_hill-2030 | 50.844→49.497 | +0.516547 | +0.190236 | -0.971967 | -8.908667 | 0/0 |
| inherited-b::cam_avenue-2030 | 49.037→47.177 | +0.723576 | +0.546953 | +4.940122 | +10.116514 | 0/0 |
| inherited-b::cam_gate-2030 | 66.064→62.353 | +0.949731 | +0.236934 | +0.011410 | +2.335149 | 0/0 |
| inherited-b::matched-city-walk | 66.212→62.709 | +0.290511 | +0.196075 | +3.184642 | +91.368973 | 0/6 |

Gate p50 costs repeat at both times: day+.500156/+.961791ms and night+.414789/+.949731ms across a/b. Hill/avenue views vary in sign or tail behavior; night avenue-b p99 is+4.940122ms. These are bounded observed costs/variation, not evidence that all camera changes are noise or that the addition is an optimization.

## Existing-city walks

| Case | Frames | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| --- | ---: | ---: | --- | ---: | --- |
| oasis-r5-inherited-profile-a | 3380 | 65.921 | 14.223 / 25.481 / 29.411 | 54.966 | 17 / 1 / 0 |
| districts-r3b-inherited-profile-a | 3196 | 63.334 | 15.120 / 24.991 / 27.396 | 43.099 | 4 / 0 / 0 |
| oasis-r5-inherited-profile-b | 3329 | 66.212 | 14.473 / 25.053 / 27.762 | 42.687 | 3 / 0 / 0 |
| districts-r3b-inherited-profile-b | 3206 | 62.709 | 14.764 / 25.249 / 30.947 | 134.056 | 29 / 21 / 6 |

Candidate-b >100ms original frame indices361,362,365,366,369,370 occur around7.757–8.648s of summed sample dt; maximum consecutive run is2. Each records statePlay/speed0. These fields are retained without filtering out the frames or inventing a site/cause. Durations119.712500,134.055763,107.104219,104.347728,118.634813,111.876659ms. Candidate-a has no >100ms frames; its better tails do not erase candidate-b. Baseline-a54.965716ms >50 frame and every lower-threshold count remain visible. All24 fixed-camera samples in the two attempts have zero >100ms frames.

## Resource/identity scope

| Case | 1Hz observations | Observed cgroup peak bytes | Observed high/max/OOM/kill |
| --- | ---: | ---: | --- |
| oasis-r5-inherited-profile-a | 186 | 7319351296 | 0 / 0 / 0 / 0 |
| districts-r3b-inherited-profile-a | 184 | 10598006784 | 0 / 0 / 0 / 0 |
| oasis-r5-inherited-profile-b | 185 | 9169424384 | 0 / 0 / 0 / 0 |
| districts-r3b-inherited-profile-b | 185 | 8466776064 | 0 / 0 / 0 / 0 |

All four native cases51/51/native0/health0 match frozen package/QA metadata, saved actual configuration and per-sample definitions. Memory peak outcomes vary across attempts despite equal caps; they remain outcomes, not condition-ID controls or a proven hitch cause. One-second observation/final-subsecond limits remain. GPU timings are unavailable/nonpositive in all28 samples. Works edge1070 high events and the original failed attempts/native crash remain in separate evidence.

Snapshot004 summarizer exits0 because its requested inherited comparisons have valid data; that is not completion of all70 planned samples or an automatic performance acceptance. New-zone candidate-only profiles and34 new fixed views still require separate analysis.

Full frame counts/distributions/unrounded deltas/hitch indices: [JSON](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/profile-review/formal-profile-inherited-pairs-ab-review.json); [snapshot004](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/profile-review/formal-profile-review-snapshot-004.json). All Kanban explicitly board="Ashfall".
