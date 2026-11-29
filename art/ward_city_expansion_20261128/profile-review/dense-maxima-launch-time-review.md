The largest frame in each of the six dense moving profiles has an approximate launch-relative end proxy between **602.171960 and 603.643198 seconds**, a 1.471239 s spread. This supports a timing pattern worth retaining. It does **not** establish an exact 600 s engine event, common timer or cause. Unknown post-stop work is included in the proxy.

[Exact JSON](./dense-maxima-launch-time-review.json) retains the six largest complete raw rows, every other >100 ms row and its separate timing proxy, source/input hashes and uncertainty. Existing profile evidence remains unchanged; this review created no test, runtime source, instrumentation or native/GPU job.

For each case, the calculation is:

`proxy end = (report.finished − launch.utc) − sum(all raw dt) + cumulative raw dt through the largest row`

The launch stamp is the saved `run/launch.json` UTC observation. Report timestamps have second precision and are interpreted as UTC on 28 November 2026 (Europe/London is UTC+0 on that date); each saved report start equals its launch-stamp second. The report finish occurs after profile stop, frame-file reads/writes, summaries, assertion/report writes, log review and player stop. Those operations are unaligned with the raw frame stream, and their duration was not saved separately.

| Case | Saved launch UTC | Report start | Report finish | Launch → finish s |
| --- | --- | --- | --- | ---: |
| Freight day | 16:29:07Z | 16:29:07 | 16:39:58 | 651 |
| Freight night | 16:39:59Z | 16:39:59 | 16:51:05 | 666 |
| Works day | 16:51:06Z | 16:51:06 | 17:02:05 | 659 |
| Works night | 17:02:06Z | 17:02:06 | 17:13:13 | 667 |
| Growers day | 17:13:14Z | 17:13:14 | 17:30:52 | 1058 |
| Growers night | 17:30:53Z | 17:30:53 | 17:48:46 | 1073 |

All times above are on 28 November 2026. These are saved timestamp differences, not exact process lifetimes: [launch source](/home/teknetik/code/ao2/unity/evidence/gameplay-v2/20260930-reqa2/qa.py:56) writes `launch.utc` after starting the setsid/systemd launcher and observing its PID file; it is not an exact Unity boot timestamp.

| Case | Largest raw index | Frame ms | Raw sample s | Cumulative raw end s | Approx. launch end proxy s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Freight day | 28353 | 533.749300 | 319.775127 | 271.669133 | 602.894006 |
| Freight night | 22657 | 521.093130 | 328.713510 | 266.356708 | 603.643198 |
| Works day | 25474 | 609.025240 | 320.906365 | 264.078324 | 602.171960 |
| Works night | 24221 | 594.209135 | 325.298032 | 261.471751 | 603.173719 |
| Growers day | 6635 | 455.164760 | 529.490757 | 74.888400 | 603.397642 |
| Growers night | 2537 | 473.424673 | 524.965080 | 54.797662 | 602.832582 |

Using the final saved report puts Freight day at 602.894006 s under this formula, rather than the earlier preliminary ~599 s estimate. Unknown post-stop/native serialization/ack settling/read/write/log/quit overhead shifts these proxies away from the actual event time. Whole-second clock quantization, possible host-clock changes and first/last raw intervals straddling command boundaries add uncertainty. There is no per-frame host UTC or shared engine/host timestamp. The range is therefore neither an exact event-time range nor a certified uncertainty bound.

The other **44** dense >100 ms rows remain separate. Their approximate end-proxy ranges are Freight day 615.585799–617.838212 s; Works day 438.283127 s; Works night 437.053478–439.187077 s; Growers day 669.618389–911.275550 s; Growers night 750.718354–752.122667 s. Freight night has no additional >100 ms row. Selecting each maximum must not erase these other bursts or force them into a common explanation. State, speed, allocation volume, main/cpu counters and pressure remain observations rather than causal evidence.

The small source check found:

- The native wrapper/instrumented runner use the existing 1800 s case timeout. Pressure/watchdog polling uses short periodic intervals and threshold-triggered responses; no obvious 600 s one-shot appeared in those inspected paths.
- [TextureStreamingProbe](/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Scripts/TextureStreamingProbe.cs:73) has 1 s/8 s diagnostic intervals, and the existing startup disables it before sampling. [NativeQa](/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Scripts/NativeQa.cs:158) uses .1 s snapshots/.5 s dev-state writes; no explicit 600 s trigger was found in that scoped review.
- Two literal 600 defaults exist: [SalvageCache lifetime](/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Scripts/Loot/SalvageCache.cs:42) expires each cache relative to its own Awake/Time.time; [CraftingSession](/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Scripts/Crafting/CraftingSession.cs:180) assigns that lifetime when spawning a drop. These are per-cache game-time lifetimes, not a demonstrated global launch timer. Serialized script references were found only in the cache prefab, not directly in a saved scene; dynamic instances are not ruled out. No saved active-cache/expiry evidence ties these defaults to a frame.
- [Dense profile stop/read/write](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/native-draft/check_ward_districts.py:313) and [outer report finish](/home/teknetik/code/ao2/unity/tools/showcase_qa.py:104) explain why the finish-based proxy includes an unmeasured tail. No obvious source finding establishes the cause or justifies a runtime/configuration change. This bounded check does not exclude engine/package/driver/system behavior.

The unchanged inherited c pair still addresses its separate matched-city question. The sparse 44-endpoint Freight day/night proposal may describe a less frequent diagnostic workload, but **a clean case ending before comparable launch age cannot distinguish checkpoint density from duration/uptime**. Its actual lifetime is not yet measured. Any later density-versus-uptime conclusion would need duration-matched evidence and a separate owner decision; no new duration test or source was prepared here. Existing c/sparse plans, caps, quality, runtime and frozen sources remain unchanged.
