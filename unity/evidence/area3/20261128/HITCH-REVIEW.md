# Walking hitch investigation — cistern-r4

The first combined camera/capture/walk sequence showed a candidate cluster of long
frames on both old routes. It was retained and investigated before installation.
The isolated repeated walks use the same routes, camera mode, time, High/OpenGL
settings and 3,072 MB budget, with a full warm-up. They omit the earlier camera/
capture prelude. That difference tests whether the stall persists in warmed
walking; it does **not** establish that capture caused it.

| Run | FPS | p50 ms | p95 ms | p99 ms | max ms | Frames >100 ms |
| --- | --- | --- | --- | --- | --- | --- |
| Initial city baseline | 49.7 | 18.89 | 34.25 | 40.44 | 61.52 | 0 |
| Initial city candidate | 47.7 | 18.5 | 34.04 | 62.72 | 276.19 | 22 |
| Initial residential baseline | 54.5 | 17.71 | 29.43 | 38.09 | 255.82 | 1 |
| Initial residential candidate | 49.5 | 18.62 | 29.66 | 105.54 | 200.92 | 24 |
| Isolated city baseline | 51.0 | 18.85 | 31.9 | 35.25 | 43.73 | 0 |
| Isolated city candidate | 49.4 | 19.86 | 32.28 | 35.78 | 43.18 | 0 |
| Isolated residential baseline | 55.8 | 17.46 | 27.82 | 32.85 | 42.32 | 0 |
| Isolated residential candidate | 54.0 | 18.12 | 28.57 | 34.34 | 46.14 | 0 |

The isolated city and residential repeats have no frames over 100 ms on either
build. Added median time in those repeats is 1.01 ms / 0.66 ms respectively.
Two alternating day/night camera pairs independently add 0.425–1.085 ms p50.
These measurements show real added rendering cost; they do not make the first
stalls disappear. Their cause remains unproven, and the combined sequence remains
a qualification limit. No speculative geometry/detail reduction was made to hide it.

Instrumented player scopes showed zero swap and no high/max/OOM events. The
initial second candidate player's complete unit journal recorded an 8.5 GiB peak,
below its 10 GiB high-water mark. Memory pressure is not demonstrated as the cause.
See `player-telemetry.csv` and the QA infrastructure record for exact scope guards
and the earlier legacy-launcher limitation. Driver-wide GPU/host telemetry is also
retained; GPU frame time is unavailable.

Raw distributions and per-leg movement/camera checks remain under `native/` in the
named cases. The original and isolated results must both be reported. This bounded
addition does not certify the whole city/default texture budget, or resolve the
older daylight-hill cost. Carl's ordinary in-game review remains pending.
