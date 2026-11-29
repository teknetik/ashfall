# Area 4 — retained night/frame clusters

The initial isolated new-area night traversal passed movement and averaged 60.50
FPS, but its raw distribution contains **22 frames over 100 ms**, peaking at
**228.396 ms**. Installation was held while this was investigated. Neither the
average nor the later clean repeats erase that original result.

| Sample | FPS | p50 ms | p95 ms | p99 ms | Max ms | >100 ms frames |
| --- | --- | --- | --- | --- | --- | --- |
| Area 4 day route | 66.83 | 12.938 | 30.134 | 33.058 | 42.457 | 0 |
| Area 4 initial night route | 60.50 | 12.470 | 30.562 | 38.411 | 228.396 | 22 |
| Fresh same night-route repeat | 65.18 | 12.120 | 29.730 | 33.391 | 41.595 | 0 |
| Five bidirectional north-street cycles | 60.59 | 11.450 | 33.103 | 36.065 | 59.471 | 0 |
| cistern-r4 baseline, second day gate sample | see raw distribution | see raw | see raw | see raw | 234.784 | 1 |
| cistern-r4 baseline, second night gate sample | see raw distribution | see raw | see raw | see raw | 257.595 | 24 |

The first night cluster occurs roughly 3.3–6.8 seconds into the sampled traversal,
in its early north-street segment. A fresh player repeated the same full warm-up,
hour, route, camera mode, resolution, High/OpenGL settings and private 3072MB
budget, without reproducing it. A further fresh-player check warmed the north
street and profiled five complete bidirectional cycles, again with no >100ms
frames. Both controls retain all frames. No video/camera capture runs during the
frame samples. Percentiles in the summary use the lower-index empirical sample.

The unchanged cistern-r4 baseline also has a 24-frame >100ms night-gate cluster
in the second static camera round, plus a separate 234.784ms day-gate frame.
Candidate common-camera samples have no >100ms frames in either round. This
shows that this class of stall is not exclusive to the new Area 4 route; it does
**not** establish that capture, QA, streaming, the desktop or any particular
subsystem caused it. No speculative geometry/detail reduction was made.

The initial night player's scope peaked at **8,810,598,400 bytes**, below its
10GiB high mark, with zero observed high/max/OOM events and zero swap peak.
Driver-wide VRAM was approximately 11,407MiB around the cluster, with host
available memory around 14GiB. These counters do not identify a cause. GPU frame
time is unavailable. The counter stream shows high main-thread times and larger
managed allocations during the cluster, but no matching gross triangle/SetPass
increase; these observations alone cannot identify causality.

Separately, candidate-city-2 reached **10,743,992,320 bytes** and recorded **3,468
high-water events** during its camera run, without max/OOM/kill events or >100ms
camera frames. This pressure is retained and is not labelled zero. The rejected
r1 connections case reached its 1GiB swap allowance. Qualified-case swap peak is
7,380,992 bytes in the r2 connections startup. `playerResourcesByCase` separates
these cases in `performance-summary.json`; no harness peak is called player RSS.

Area 3's earlier combined-sequence candidate clusters (276.19/200.92ms, 22/24
frames over 100ms) also remain retained in its own record. Its clean isolated
repeats did not explain them. The earlier daylight hill regression and shipping
texture-budget qualification remain unresolved.

Agent verdict: the connected, finished addition is acceptable with these explicit
qualification limits, supported by all functional regressions, low matched added
median cost, the clean day route, fresh night repeat and focused controls. The
initial night cluster remains unexplained. Do not claim unconditional steady-30
night pacing, whole-city/default-budget High qualification, or user acceptance.
Carl's ordinary in-game verdict is pending.
