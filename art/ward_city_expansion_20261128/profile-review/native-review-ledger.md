# Independent R3b native connection review

Snapshot: 2026-11-28T15:15:38.403471+00:00

Completed reports only; pending cases are not passes. Build scene identity matches owner record: True.

| Case | State | Checks | Source checkpoint coverage | rc | Discrepancies |
| --- | --- | ---: | --- | --- | --- |
| districts-r3b-karaveen-connections | reviewed | 221 | 72/72 | 0 | none found |
| districts-r3b-freight-connections-13 | reviewed | 1029 | 340/340 | 0 | none found |
| districts-r3b-freight-connections-20p5 | reviewed | 1029 | 340/340 | 0 | none found |
| districts-r3b-works-connections-13 | reviewed | 1145 | 379/379 | 0 | none found |
| districts-r3b-works-connections-20p5 | reviewed | 1145 | 379/379 | 0 | none found |
| districts-r3b-growers-connections-13 | reviewed | 1715 | 569/569 | 0 | none found |
| districts-r3b-growers-connections-20p5 | reviewed | 1715 | 569/569 | 0 | none found |

Per-case hashes, launch/API/clock evidence, input/height/ground/camera checks and observed pressure counters are in [the ledger JSON](./native-review-ledger.json).

Karaveen legacy reports do not embed a source hash; district reports do. A final saved clock is not a continuous hour trace. All screenshot/connection staging and path conditions remain scoped to the recorded runs.

Pressure counters are observed one-second samples of the exact launch PID cgroup, including their final-subsecond observation limit. They do not establish GPU timings or frame performance. Full regression, edge returns, profiles and installed checks remain separate.

The R3b art service outer rc2 remains separate from inner fixed-view rc0/completed images. No initial failure or hitch is erased by a later pass. All Kanban explicitly board="Ashfall".
