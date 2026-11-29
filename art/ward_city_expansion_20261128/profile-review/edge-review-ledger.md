# Independent R3b shoulder-return review

Snapshot: 2026-11-28T16:12:19.015380+00:00

| Case | State | Checks | Approach/home legs | Shoulder legs | rc | Discrepancies |
| --- | --- | ---: | --- | --- | --- | --- |
| districts-r3b-freight-edges | reviewed | 703 | 162/216 | 69/98 | 1 | $.passed=false; $.checks[698].passed=false; $.checks[701].passed=false; inner rc/top-level report failure; nonpassing check row; core checkpoint coverage mismatch; shoulder checkpoint coverage mismatch; freight_edge_2030_out_18: XZ exceeds unchanged .25m; missing natural/real-return capture: freight_edge_2030-natural-ground; missing natural/real-return capture: freight_edge_2030-gate-return |
| districts-r3b-freight-edges-r2 | reviewed | 956 | 216/216 | 98/98 | 0 | none found |
| districts-r3b-works-edges | reviewed | 1316 | 340/340 | 94/94 | 0 | none found |
| districts-r3b-growers-edges | reviewed | 1964 | 552/552 | 98/98 | 0 | none found |

Full endpoint/natural positions, hashes, launch/clock and observed pressure evidence are in [the JSON ledger](./edge-review-ledger.json).

- CPU saved-evidence audit only; no native/engine/GPU job.
- Both hours and all source-derived approach/ramp/natural/return legs required.
- Natural hump heights are bounded, never forced onto a linear Y profile.
- Owner package identity/freeze is separate; no performance/core/installed acceptance.
- Final clock is not a continuous trace; pressure is observed 1Hz with final-subsecond limit.

Pending cases are not passes. Initial failures remain retained. All Kanban explicitly board="Ashfall".
