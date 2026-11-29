# First inherited A/B pair — snapshot003

**Seven matching definitions/conditions qualify for descriptive comparison. No optimization, regression or overall performance verdict is established by this single pair.** Fourteen samples are complete;56 remain incomplete. Pair-b remains pending. Earlier immutable snapshots and all prior failures remain preserved.

Mean FPS is frame count/summed elapsed seconds. The raw JSON retains unrounded deltas; tables round only for display. All14 arrays contain valid timing rows. No >100ms frame occurs in this first pair; the baseline54.97ms walk frame remains retained.

## Baseline a

| Sample | Frames | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| --- | ---: | ---: | --- | ---: | --- |
| cam_hill-1300 | 361 | 50.535 | 19.540 / 22.156 / 24.759 | 30.028 | 0 / 0 / 0 |
| cam_avenue-1300 | 335 | 46.747 | 21.252 / 23.874 / 26.701 | 41.029 | 1 / 0 / 0 |
| cam_gate-1300 | 494 | 69.144 | 14.340 / 19.509 / 23.038 | 26.744 | 0 / 0 / 0 |
| cam_hill-2030 | 359 | 50.226 | 19.766 / 23.117 / 25.975 | 32.483 | 0 / 0 / 0 |
| cam_avenue-2030 | 343 | 47.981 | 20.793 / 23.777 / 26.689 | 27.822 | 0 / 0 / 0 |
| cam_gate-2030 | 468 | 65.405 | 15.204 / 19.936 / 23.706 | 27.668 | 0 / 0 / 0 |
| matched-city-walk | 3380 | 65.921 | 14.223 / 25.481 / 29.411 | 54.966 | 17 / 1 / 0 |

## Candidate a

| Sample | Frames | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| --- | ---: | ---: | --- | ---: | --- |
| cam_hill-1300 | 367 | 51.254 | 19.439 / 21.286 / 25.431 | 30.532 | 0 / 0 / 0 |
| cam_avenue-1300 | 340 | 47.606 | 20.984 / 24.704 / 27.335 | 35.268 | 1 / 0 / 0 |
| cam_gate-1300 | 481 | 67.262 | 14.840 / 20.418 / 24.028 | 25.097 | 0 / 0 / 0 |
| cam_hill-2030 | 359 | 50.300 | 19.902 / 21.850 / 24.794 | 28.168 | 0 / 0 / 0 |
| cam_avenue-2030 | 353 | 49.320 | 20.343 / 22.870 / 26.369 | 28.536 | 0 / 0 / 0 |
| cam_gate-2030 | 457 | 63.920 | 15.619 / 19.390 / 21.737 | 29.914 | 0 / 0 / 0 |
| matched-city-walk | 3196 | 63.334 | 15.120 / 24.991 / 27.396 | 43.099 | 4 / 0 / 0 |

## Candidate minus baseline

| Sample | Mean FPS delta | Mean frame ms delta | p50 ms delta | p95 ms delta | p99 ms delta | Max ms delta |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cam_hill-1300 | +0.719134 | -0.277644 | -0.101779 | -0.869969 | +0.672150 | +0.504875 |
| cam_avenue-1300 | +0.858750 | -0.385876 | -0.268305 | +0.830980 | +0.634248 | -5.761168 |
| cam_gate-1300 | -1.881405 | +0.404538 | +0.500156 | +0.909112 | +0.990257 | -1.647116 |
| cam_hill-2030 | +0.074407 | -0.029452 | +0.135305 | -1.267282 | -1.181185 | -4.314621 |
| cam_avenue-2030 | +1.339081 | -0.565857 | -0.449519 | -0.906931 | -0.320055 | +0.714164 |
| cam_gate-2030 | -1.484554 | +0.355099 | +0.414789 | -0.545861 | -1.969049 | +2.246181 |
| matched-city-walk | -2.587258 | +0.619694 | +0.896854 | -0.489490 | -2.015434 | -11.866771 |

## Scope and resource observations

All seven pairs have identical normalized condition IDs and camera/route/hour/source definitions. Both case reports are51/51/native0/health0, exact baseline/candidate launch paths match approved metadata, private3072MB streaming configuration/probe-stop/static caps/source freeze agree. This establishes recorded comparability, not identical instantaneous host/cache/workload state.

Camera p50 deltas span −.449519 to+.500156ms. Existing-city walk changes65.921→63.334FPS, p50+.896854ms, p95−.489490ms, p99−2.015434ms, maximum54.966→43.099ms. Mixed percentile changes and one A/B attempt cannot establish an optimization or stable regression. Pair-b must remain separate, not averaged away.

Observed baseline/candidate cgroup peaks are7,319,351,296 /10,598,006,784bytes over186/184 samples; both record zero observed high/max/OOM/kill events. These sampled peak outcomes remain separate from the equal cap configuration and retain final-subsecond/measurement limits. They are not GPU timings, texture-only allocations or a guarantee of lifetime final peaks. The separate Works edge1,070 high events remain retained.

GPU timing is unavailable/nonpositive for all14 arrays. No GPU time, cloud cost, default-budget High or installed-player qualification is inferred. The summarizer exit2 in this incremental review reflects the still-incomplete pair-b requests, not failure of pair-a. All Kanban explicitly board="Ashfall".

Unrounded data: [pair-a JSON](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/profile-review/formal-profile-pair-a-review.json). Full snapshot: [review003](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/profile-review/formal-profile-review-snapshot-003.json).
