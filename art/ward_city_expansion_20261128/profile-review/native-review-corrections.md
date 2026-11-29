# Independent review bookkeeping correction — 28 November 2026

After adding named route/interior evidence, two local loops in `review_saved_connections.py` reused the case parameter `name`. The trailing pressure lookup then incorrectly requested `packing`, `stores` or `gate_a_home` pressure files instead of the actual case. It marked pressure unavailable in some intermediate ledger snapshots. Native reports, raw files, traversal/grade checks and the owner's summary were unaffected.

The loops now use `stop_name`. The helper was rerun against all seven completed cases, directly verifying raw samples 256 / 539 / 532 / 578 / 572 / 894 / 876 with matching launch PIDs and zero observed high/max/OOM/kill events. The refreshed ledger retains the actual raw-file hashes and observed counters. The initial explanation that the final file appeared late was incorrect and was corrected promptly to the lead. The first claimed876 sample count came from the owner summary; the corrected refresh independently read the raw876 rows. No missing pressure data is being hidden or inferred.

One-second observations still do not cover an unobserved final subsecond interval. Source SHA and a separate connection-review audit record identify the corrected reader. No engine, running source, runner, scene or Assets file was changed.
