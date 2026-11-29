The late-uptime pair is complete: both cases pass 51/51 functional checks, native rc0 and health rc0, with 14 valid distributions and seven actual matched condition/definition comparisons. **Both released oasis-r5 and districts-r3b retain one large late city-walk frame (465.026528/450.860471 ms).** This rules out describing the observation as exclusive to the new-district candidate, without proving a common mechanism, periodic timer or cause.

[Observed manifest002](./inherited-late-observed-manifest-002.json), [raw statistics002](./inherited-late-observed-review-002.json), [host/eligibility audit002](./inherited-late-observed-audit-002.json) and [pair JSON](./late-uptime-pair-review.json) preserve all actual source/launch/condition/caps/health/raw identities. Fifteen current and archived source/driver hashes match; no completed sample has an eligibility problem. The new 440 s idle/envelope definition remains separate from original main70 and superseded-unrun short-c.

| Case / city walk | Frames | Seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| baseline | 3357 | 49.546805 | 67.754116 | 14.047782 / 24.479408 / 26.427424 | 465.026528 | 1 / 1 / 1 |
| candidate | 3195 | 50.145348 | 63.714784 | 15.065887 / 24.717184 / 26.848795 | 450.860471 | 1 / 1 / 1 |

Candidate-minus-baseline city mean −4.039332 FPS, p50+1.018105/p95+.237776/p99+.421371/max−14.166057ms. The lower candidate maximum does not establish optimization; candidate mean and central frame time remain worse in this pair. Per-pair deltas remain descriptive:

| Late sample | Δp50 ms | Δp95 ms | Δp99 ms | Δmax ms |
| --- | ---: | ---: | ---: | ---: |
| cam_hill-1300 | +0.623334 | +3.456697 | +8.210162 | +25.486765 |
| cam_avenue-1300 | +0.429682 | +1.147165 | +0.462295 | +3.528503 |
| cam_gate-1300 | +1.033680 | +0.457618 | -2.030754 | -5.562345 |
| cam_hill-2030 | +0.468651 | +0.699680 | +1.993090 | +0.114726 |
| cam_avenue-2030 | +0.160496 | +1.167694 | +0.633292 | +2.707497 |
| cam_gate-2030 | +0.997649 | -0.119755 | +2.651135 | +2.381052 |
| matched-city-walk | +1.018105 | +0.237776 | +0.421371 | -14.166057 |

The candidate daylight hill has two >33.333ms rows, one >50ms row/max50.579105ms and p99 32.357547ms (baseline24.147386ms), retained rather than dismissed as noise. Candidate daylight avenue adds one 35.828453 ms frame. All 12 late camera windows have zero >100 ms; only the two citywalk frames exceed 100 ms. All rawdt rows are valid and retained; all14GPU/render timing streams are unavailable/nonpositive.

| Case | Actual idle s | City start envelope after saved launch s | City stop envelope s | Start-anchored largest-frame end proxy s |
| --- | ---: | --- | --- | --- |
| baseline | 440.000092398 | 576.129744–576.280289 | 625.668658–625.849223 | 602.393956–602.544501 |
| candidate | 440.000100987 | 575.717478–575.867874 | 625.851425–626.062648 | 601.933170–602.083566 |

Both realidle observations have fresh S.dev clocks 13/paused=true before/after; both records have 14 successful alternating normal commands, restored hooks, key release attempted, no potentially active profile and no cleanup commands/errors. Savedlaunch+600 lies between returned-start and stopdispatch in both city windows. Command dispatch/ack/post-ack settling, first/last frame boundaries and the second-resolution helper launch stamp prevent exact engine-age/event-time claims.

Baseline raw index1484:465.026528ms, Play/speed6.00003338/allocated13226/main465.017760/cpu13.380715; candidate1433:450.860471ms, Play/speed5.99999666/allocated492404/main450.858114/cpu14.386958. Allocation volume is not GC pause/collection counts; main/cpu are different feeds without a saved common frame identity. No pressure/streaming/control/GC/CPU/GPU cause follows.

Whole-case pressure: 625 observations each; baseline peak 9,177,055,232 bytes, candidate 10,266,894,336 bytes; both observed high/max/OOM/kill 0. Idle/warmup/outside-window camera captures and final-observation limits remain included. Earlier candidate-b six-frame cluster, six dense-route tails, Freight/Growers-night high events, Works-edge high events and original failures/crash/art caveats remain unchanged. No general/default-budget/installed or Carl acceptance is inferred.

Final84 combines immutable main70 and these distinct late14; no pooling or short-c alias. Sparse2 is separate and not included. This review used saved-file CPU analysis only, with no native/GPU jobs, frozen source edits, heavy packagepayload hashing, promotion or runtime/cap/quality changes.
