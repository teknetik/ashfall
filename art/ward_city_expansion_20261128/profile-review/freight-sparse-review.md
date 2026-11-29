Both separate sparse Freight cases are complete: day/night 269/269 functional assertions, native rc0 and health rc0, with no nested or eligibility problems. Day has zero >50/>100ms frames; **night retains 16 >100ms frames, maximum 161.274120 ms**. Lower checkpoint density did not eliminate all hitches. Neither hour clears the earlier dense/late pacing limits.

[Observed sparse manifest001](./freight-sparse-observed-manifest-001.json), [raw statistics001](./freight-sparse-observed-review-001.json), [coverage/condition audit001](./freight-sparse-observed-audit-001.json) and [combined JSON](./freight-sparse-review.json) preserve exact source/conditions/launch/health/caps/route/clock/raw identities. This is **two candidate-only samples, zero comparisons**, separate from immutable final84 and all dense/late definitions. All 17 current+archived source/driver hashes match.

| Hour | Frames | Seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| 13:00 | 18845 | 194.622772 | 96.828340 | 7.239597 / 21.581037 / 24.621202 | 46.866916 | 9 / 0 / 0 |
| 20:30 | 15316 | 192.451441 | 79.583712 | 11.040052 / 23.169402 / 26.846768 | 161.274120 | 39 / 29 / 16 |

All raw dt rows are finite/positive and retained; mean FPS is count/summed dt and percentiles use the existing nearest-index method. Day's nine >33.333ms rows and all 39 night rows retain full raw counters and cumulative intervals; night's 16 >100ms rows form:

| Consecutive raw indices | Frames | Sample-relative interval s | Summed hitch ms | Largest ms |
| --- | ---: | --- | ---: | ---: |
| 2416 | 1 | 26.587990–26.692261 | 104.271121 | 104.271121 |
| 2419–2427 | 9 | 26.823313–28.051402 | 1228.089660 | 161.274120 |
| 2432–2434 | 3 | 28.317118–28.631202 | 314.084299 | 112.941891 |
| 2437 | 1 | 28.757543–28.869082 | 111.538470 | 111.538470 |
| 2440–2441 | 2 | 28.980012–29.195464 | 215.451315 | 114.746220 |

Nine consecutive >100ms rows 2419–2427 are the longest run; the broader 26.587990–29.195464s interval includes intervening sub-100ms frames, which remain in the record. All frames record Play; state/speed/allocations/main/cpu counters do not establish a cause. GPU/render timings are unavailable/nonpositive; no GPU time is inferred.

Both cases verify every exact authored route target in 44 warm and 44 sampled legs, total 88 each, completed-sample flag true, correct source3ef…/C/D/helper hashes, no densification, one staging, runFalse/.25-final.30/floor.16, all original position/grounding/camera assertions, and fresh final paused clocks13/20.5. Actual candidate LinuxDevelopment launch/private output, OpenGL/settings,3072MB private budget/probe-stop, PID/private caps and native-health/log hashes pass. No host profile-command envelopes were collected or required for sparse2.

| Hour | Saved launch→finish proxy s | Whole-case pressure observations | Peak bytes | high / max / OOM / kill |
| --- | ---: | ---: | ---: | --- |
| 13:00 | 407 | 407 | 8,918,626,304 | 0 / 0 / 0 / 0 |
| 20:30 | 401 | 400 | 10,053,435,392 | 0 / 0 / 0 / 0 |

Day finished 19:20:27 and night 19:27:09 on 28 November 2026. Saved launch-to-report-finish durations 407/401 s are shorter than the ~600 s age associated with the large 450+ ms frame pattern; report/clock/launch-boundary limits still apply. Thus clean day/no450+ms results cannot distinguish diagnostic density from duration/uptime, and night shows a different retained burst despite the shorter case. No exact world-site, common timer, GC/streaming/control/CPU/GPU or memory-pressure cause is inferred. Whole-case~1Hz observations include warmup and final-observation limits, not per-frame synchronization.

These are descriptive positive/limited outcomes for a changed candidate-only workload, not direct matched before/after cost comparisons or proof of an optimization. Original dense/late/city/historical hitches, memory.high events, crash/failure records and unresolved paving remain retained. Final84 manifest/statistics hashes remain unchanged; sparse2 is not added or substituted. No native/engine/GPU job, frozen source/runtime/caps/quality change, payload hash or promotion was performed by this reviewer. Installed execution and qualified promotion remain lead-owned; actual installed evidence still needs its separate review.
