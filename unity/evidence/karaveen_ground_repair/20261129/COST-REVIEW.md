# Rendering cost review

Private 1920x1080, 100% render scale, TAA, textureLimit1, 1024MB streaming target, source maps unchanged; diagnostics off after apply; no shipping High/whole-city steady-30 qualification.

| Run | FPS | p50 ms | p95 ms | p99 ms | Max ms | >50 ms | >100 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cost-A1-baseline-r5 | 86.0 | 8.87 | 22.97 | 29.49 | 58.98 | 3 | 0 |
| cost-B1-candidate-r2 | 79.7 | 8.7 | 25.44 | 41.46 | 181.93 | 34 | 22 |
| cost-A2-baseline | 89.7 | 8.92 | 22.74 | 25.68 | 34.81 | 0 | 0 |
| cost-B2-candidate | 90.7 | 8.56 | 23.3 | 35.85 | 92.38 | 17 | 0 |

Paired median changes are -0.17 / -0.36 ms; paired mean changes are 0.91 / -0.13 ms.

Both candidates have higher p99 than their paired baselines; B1 >100ms cluster remains unexplained. B2 does not erase B1. GPU execution timing unavailable.

The median changes are within the recorded desktop drift, while tail pacing is worse in these two candidate samples. This bounded repair is not a new frame-pacing or default-budget High certificate. Raw frame records, actual settings, valid matched PNGs and the original warm-route video remain in the named private programme cases. Screenshot capture, texture enumeration and video encoding were stopped before timed movement. No unavailable GPU counter is treated as zero cost. Triangles are submitted across passes, not a visible-geometry count.
