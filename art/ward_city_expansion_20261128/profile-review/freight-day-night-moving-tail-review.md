Freight's night diagnostic profile retains one 521.093 ms frame. Together with the daylight run's 533.749 ms maximum and ten-frame cluster, this leaves substantial pacing limits in both hours. Both cases pass 1,263 functional assertions, native rc0 and health rc0; those results do not clear the timing or pressure limits.

[Immutable snapshot006](./formal-profile-review-snapshot-006.json) records 30 complete valid samples and 40 incomplete samples. All 14 inherited a/b comparisons remain eligible. [Full day/night JSON](./freight-day-night-moving-tail-review.json) retains every >100 ms raw row, consecutive cluster, cumulative interval, exact condition/definition identity, source/evidence hash, pressure observation and all 210 saved leg windows per hour. Earlier snapshots and the [daylight review](./freight-day-moving-tail-review.md) remain unchanged.

| Candidate diagnostic sample | Frames | Seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 ms |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| Freight 13:00 | 30,864 | 319.775127 | 96.517826 | 7.212132 / 21.794735 / 25.495969 | 533.749300 | 62 / 29 / 12 |
| Freight 20:30 | 26,860 | 328.713510 | 81.712492 | 11.025050 / 22.579458 / 25.274115 | 521.093130 | 6 / 1 / 1 |

The night hitch is zero-based index 22657, cumulative interval 265.835615–266.356708 seconds: Play, speed 3.50189352, allocatedBytes 10,599, mainMs 521.090773, cpuMs 11.564199, layoutPasses 0, triangles 8,069,531, setPass 309. GPU 0/render −1 are unavailable timing measurements. This single row is the entire night >100 ms cluster; all 26,860 raw timing rows are valid and record Play. Day's twelve hitches comprise singleton 28353, ten consecutive rows 29221–29230 and singleton 29245. No rows were excluded or pooled.

Night's 665 approximately 1 Hz whole-case pressure observations retain **5,131 memory.high events**, peak **10,752,843,776 bytes**, and observed max/OOM/kill 0, spanning 16:40:00–16:51:05 UTC. Day retains 2,054 high events/peak 10,745,761,792 bytes across 650 observations. These are separate case outcomes, including warmup; no shared host/frame timestamps establish exact pressure/hitch alignment. The independently recorded Works-edge 1,070 high events also remain. No pressure, allocation, control, streaming, GC, CPU or GPU cause is established.

The exact workload is one 210-checkpoint real-keyboard warm route followed by one 210-checkpoint sampled route. Each ≤2 m checkpoint includes key release/.22 s settling, optional bounded fine corrections and settling, snapshots/floor checks and three assertion/report writes. These operations stay inside the sampled window under the unchanged source. Captures, video and periodic texture scans are excluded. The inherited city workload uses seven sparse running legs, so cross-workload means/tails are not equivalent comparisons. Day and night also have different hour definitions; their statistics remain separate candidate-only observations.

Saved leg timing supports only a broad corridor comparison. Four illustrative alignments—zero offset, nominal .12 s startup settle, all net residual at start, and proportional duration fitting—give:

| Hitch group | Approximate authored checkpoint targets under sensitivity models |
| --- | --- |
| Day 533.749 ms row | Southbound X80, sample 180–182, target Z20–16 |
| Day ten-row cluster | X80 sample 188–190, target Z4–0, then sample191 turning west toward X78/Z0 |
| Day final singleton | Sample189–191, target X80/Z2 through X78/Z0 |
| Night 521.093 ms row | Southbound X80 sample173–176, target Z34–28 |

The models do **not** establish the same world location or a common elapsed-time trigger. Raw durations exceed the sum of rounded host leg timers by 4.094127 s day and 3.932510 s night. That net difference includes unsynchronized command/frame phases and unlogged between-leg assertion/report writes, and exceeds several checkpoint durations. It is neither a measured offset nor a certified uncertainty bound. No per-frame XZ position was saved; targets above are route references, not reconstructed hitch positions. Allocation bytes are not GC pauses or collection counts, and main/cpu timings lack a saved common frame identity. Speed 0 cannot establish a cause; the night hitch and three daylight hitch rows record nonzero speed.

Continue the unchanged formal queue, then the separately planned unchanged inherited c pair. A separately defined sparse real-keyboard Freight day/night follow-up is a reasonable bounded proposal to assess a less instrumented workload after queue/c and other-zone evidence. It must preserve game/package/caps/quality and physical passages, use distinct source/condition/output identities, retain all dense diagnostic results and await the scene owner's launch decision. This review launches no native/engine/GPU work and changes no active or frozen source.
