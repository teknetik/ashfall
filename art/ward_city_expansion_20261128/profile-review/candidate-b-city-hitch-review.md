The candidate-b city walk retains six frames over 100 ms, with a maximum of 134.056 ms. Their approximate location is the late westbound avenue approach from the East Gate (X≈43, Z0) toward X13, followed by the turn south toward X12.8, Z−20. This is timing-based localization, not an exact position or a causal diagnosis.

Case: `districts-r3b-inherited-profile-b`. All 3,206 raw frames remain in the input. The case passed its 51 functional assertions and native/health checks; those checks do not establish performance acceptance. The [JSON record](./candidate-b-city-hitch-review.json) includes input SHA256 identities, every original hitch row and seven saved leg windows.

| Raw index (zero-based) | Cumulative interval (s) | dt (ms) | State / speed | Allocated bytes | mainMs | cpuMs | Approximate leg |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 361 | 7.636939–7.756652 | 119.712500 | Play / 0 | 94,152 | 119.706272 | 21.542415 | Late sample 0 |
| 362 | 7.756652–7.890708 | 134.055763 | Play / 0 | 491,176 | 134.051660 | 27.858400 | Late sample 0 |
| 365 | 8.077216–8.184320 | 107.104219 | Play / 0 | 574,565 | 107.095067 | 134.057994 | Late sample 0 |
| 366 | 8.184320–8.288668 | 104.347728 | Play / 0 | 543,084 | 104.356293 | 90.448953 | Late sample 0 |
| 369 | 8.417430–8.536065 | 118.634813 | Play / 0 | 486,468 | 118.630323 | 104.366609 | Sample 0/1 boundary or early 1 |
| 370 | 8.536065–8.647941 | 111.876659 | Play / 0 | 949,152 | 111.866671 | 83.122057 | Early sample 1 |

The first four classifications agree under three illustrative alignments: zero offset, the command helper's nominal 120 ms post-ack settle, and placing the entire 175.413 ms net timing residual at the start. Row 369 changes classification across these models. These models are sensitivity checks, not certified uncertainty bounds.

The host records sample 0 as 8.31 s, ending at (12.749094, 0.030000, 0.000000), and sample 1 as 5.46 s, ending at (12.800904, 0.030000, −20.080078). The seven rounded leg timers total 50.950 s; raw frame intervals total 51.125413 s. The 175.413 ms difference is not a measured common-clock offset. Leg timers exclude subsequent assertion/report writes; acknowledgment polling, startup settling, rounding and frame/command phases are unsynchronized. No per-frame XZ coordinates or common host/frame timestamp were saved. The stable QA name `west_gate` refers here to the player-facing East Gate.

`allocatedBytes` records allocation volume, not a collection count or GC pause. `mainMs` and `cpuMs` use different recorder/timing feeds, with no saved common frame identity proving same-row alignment. GPU 0 and render −1 are unavailable measurements. Recorded speed 0 does not prove the player was stationary throughout each long frame. The neighboring sub-100 ms slow frames remain in the raw record. No collision, streaming, GC, CPU or GPU cause is established. Candidate-b had no observed memory.high/max/OOM/kill events; that does not explain the hitches or erase the separately observed Works-edge memory.high events.

After the active 13-case queue finishes and releases ownership, the bounded first follow-up is one serial unchanged-script pair: `oasis-r5-inherited-profile-c`, then `districts-r3b-inherited-profile-c`. Use the same frozen `unity/tools/check_residential_greybox.py`, `RESIDENTIAL_PHASE=profile`, `RESIDENTIAL_PROFILE_WALK=1`, texture probe/private 3072 MB budget, package identities, private display, caps, pressure sampler, health-v2 guard and 1800 s case limit. Preserve separate owner metadata and immutable outputs. No focused route or new runtime instrumentation is needed for this first recurrence check. Do not repeat until a clean result: a later clean c pair would leave all six candidate-b hitches and both earlier pairs intact.

This review performed saved-file CPU analysis only. It launched no native/engine/GPU work and changed no frozen source or active queue.
