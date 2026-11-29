The released oasis-r5 baseline has one **465.026528 ms** frame in its completed late-uptime city-walk sample. This is evidence that a large late stall is not observed exclusively in the new-district candidate. It does not establish the same mechanism, a periodic timer or a cause, and it does not clear prior candidate/baseline hitches.

Baseline finished 19:01:59 on 28 November 2026 with 51/51 assertions, native rc0 and health rc0, no nested failures. [Observed manifest001](./inherited-late-observed-manifest-001.json) records **seven complete baseline samples and seven incomplete candidate samples**. [Observed review001](./inherited-late-observed-review-001.json) preserves all distributions and deliberately refuses seven pending pair requests; exit2 is missing candidate comparison evidence, not a native failure. [Full eligibility/clock audit](./inherited-late-observed-audit-001.json) and [baseline JSON](./baseline-late-uptime-review.json) retain raw hitch/counter and source/condition details.

| Baseline late sample | Frames | Seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| cam_hill-1300 | 387 | 7.147342 | 54.146000 | 18.442737 / 20.662585 / 24.147386 | 25.092340 | 0 / 0 / 0 |
| cam_avenue-1300 | 353 | 7.140715 | 49.434828 | 20.278664 / 22.096705 / 26.041163 | 32.299950 | 0 / 0 / 0 |
| cam_gate-1300 | 497 | 7.145454 | 69.554710 | 14.233362 / 19.303273 / 24.581846 | 29.875992 | 0 / 0 / 0 |
| cam_hill-2030 | 364 | 7.146183 | 50.936283 | 19.658107 / 21.191610 / 23.572499 | 28.692326 | 0 / 0 / 0 |
| cam_avenue-2030 | 349 | 7.158412 | 48.753830 | 20.588710 / 23.247590 / 26.299773 | 28.843410 | 0 / 0 / 0 |
| cam_gate-2030 | 486 | 7.148544 | 67.985876 | 14.666234 / 19.688470 / 21.386798 | 23.604180 | 0 / 0 / 0 |
| matched-city-walk | 3357 | 49.546805 | 67.754116 | 14.047782 / 24.479408 / 26.427424 | 465.026528 | 1 / 1 / 1 |

All raw timing rows are finite/positive and retained. All seven GPU/render streams are unavailable/nonpositive. The six camera windows have zero >33.333 ms frames. The city walk has exactly one >33.333/>50/>100 ms frame, zero-based index 1484: Play, speed 6.00003338, allocatedBytes 13226, mainMs 465.017760, cpuMs 13.380715, GPU0/render−1/layout0. Its cumulative raw interval is 25.799185–26.264212 s. Allocation bytes are not GC pause/collection count, and different main/cpu feeds have no saved common frame identity.

Actual idle duration is **440.000092398 s**, 18:51:49.347713–18:59:09.347802 UTC; both fresh S.dev clocks record 13/paused=true. UTC-duration minus monotonic-duration is −.000003398 s in those two observations. All 14 normal profile commands succeeded in order; host records match the embedded report; hooks restored, keys release attempted, profile not active, and no cleanup commands/errors. All 15 frozen live+archive source/driver hashes and actual launch/settings/OpenGL/probe-stop/PID/caps evidence pass the observed-reader gates.

Saved launch stamp is 18:51:33Z. City profileStart host envelope is 19:01:09.129744–19:01:09.280289UTC (launch+576.129744–576.280289 s); profileStop is 19:01:58.668658–19:01:58.849223UTC (launch+625.668658–625.849223 s). Thus savedlaunch+600 lies between returned-start and stopdispatch. Start-envelope plus raw hitch end gives **602.393956–602.544501 s** after the saved launch stamp. This is an anchored proxy: command polling/post-ack settling and first/last frame intervals prevent exact engine-age/event-boundary claims; the launch stamp is a helper observation rather than exact engine boot time.

Whole-case pressure evidence contains 625 approximately 1 Hz observations, peak **9,177,055,232 bytes**, observed high/max/OOM/kill 0, 18:51:34–19:01:59 UTC. It includes idle, camera captures outside samples, warmup and timed windows. Final-observation and no-exact-frame-synchronization limits remain. No pressure, control, streaming, GC, CPU/GPU or asset cause is inferred.

The extra 440 s idle/host-envelope protocol is a new definition; it is not a short-c/originalmain70 alias and cannot be pooled with earlier attempts. Original six-camera/seven-leg warm/sample running logic and source hashes remain unchanged. Candidate completion and actual matched conditions still need review before any latepair delta or final84(main70+late14) publication/promotion. Sparse2 remains separate. This saved-file CPU review launched no native/engine/GPU job and changed no frozen source or caps.
