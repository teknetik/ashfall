# Saved district profile review helper

The planned formal queue now has a separate [stdlib manifest generator and owner-metadata workflow](./PROFILE-GENERATOR.md). Its preview contains70 incomplete samples, not native performance results.

`summarize_profiles.py` is standalone standard-library Python. It reads saved raw frame arrays and explicit metadata, then writes **new** JSON and Markdown reports. It imports no Unity/native QA harness, launches no process, issues no bridge/GPU command, and modifies no input. Do not import a native harness just to summarize its files.

Run only after the scene/build owner supplies the exact data/identity manifest:

```bash
python3 art/ward_city_expansion_20261128/profile-review/summarize_profiles.py /absolute/path/profile-manifest.json --out /absolute/path/new-profile-review.json
```

Both output paths must be new; the helper refuses replacing existing files or referenced input/evidence. Relative input paths resolve against the manifest's directory, not the working directory. Exit 0 means analysis completed with no invalid timing/comparison; **it is not a performance acceptance**. Exit 2 can still produce the full report when raw samples or requested comparisons are invalid, retaining reasons. Invalid manifest/output errors stop before report writing.

## Manifest contract

Use `schemaVersion: 1`, `conditions`, `sampleDefinitions`, `samples`, and optional `comparisons`.

Each condition ID names a nonempty object recording the **actual** settings, not a label such as “High” alone: resolution/render scale, graphics API/preset/MSAA/shadow settings, VSync/frame limit, texture limit/streaming overrides and budget, probe-scan state, display/host/GPU/driver, private memory caps and instrumentation, capture/video/diagnostics activity and any concurrency. Cite saved settings/launch/streaming/cgroup/hardware records in `evidenceFiles`. Distinguish source full-resolution textures from residency at a particular streaming budget. A snapshot of desired/loaded mip state at startup cannot establish full residency during the whole sample.

Each sample-definition ID records camera or exact route/source hash, zone, hour, first/third-person/follow conditions, warm-up, settle time and sample duration. Fixed 7-second new-zone views and moving route profiles are separate definitions. New-zone candidate-only and inherited city A/B must never share a cost claim.

Each sample requires:

- `id`: unique attempt identity; initial/repeat are separate rows, never replacements.
- `buildId` and exact 64-hex `sceneSha256`: explicit owner-supplied package/source identities. Executable path or mtime alone is insufficient. Add optional runtime/package hash fields and their evidence as available; all extra row fields survive in output.
- `conditionId`, `sampleDefinitionId`: keys of documented objects above.
- `scope`: `new-zone-candidate` or `inherited-matched`.
- `status`: `complete`, `failed`, or `incomplete`. Failed/incomplete requires `failureReason` even if frames survive.
- `frameFile`: raw JSON array of records with positive `dt` in **seconds**. Required for complete samples, optional for failed/incomplete. Summary-only files are rejected. Optional `evidenceFiles` are hashed and missing files are explicitly marked.

An explicit comparison `{ "id": "pair-1", "baseline": "attempt-old", "candidate": "attempt-new" }` is allowed only for two different, complete, valid `inherited-matched` attempts with identical condition and sample-definition IDs. Owner declarations establish the grouping; this tool cannot prove settings stayed equal throughout a run. Give differing conditions distinct IDs. It refuses mismatch/candidate-only/failed pairs and retains the refusal. No implicit all-camera aggregate or averaging of repeats is performed. Per-pair candidate-minus-baseline deltas are descriptive and cannot prove a GPU cause.

Example structure (placeholders require actual owner evidence before use):

```json
{
  "schemaVersion": 1,
  "conditions": {
    "actual-condition-1": {"settingsFile": "run/settings.json", "graphicsApi": "OpenGL", "ownerNote": "Fill all actual sampling conditions listed above"}
  },
  "sampleDefinitions": {
    "inherited-hill-1300": {"camera": "cam_hill", "hour": 13, "settleSeconds": 9, "sampleSeconds": 15},
    "new-works-walk-2030": {"zone": "works", "hour": 20.5, "routeSourceSha256": "REPLACE", "warmup": "one full route"}
  },
  "samples": [
    {"id": "old-initial", "buildId": "REPLACE-baseline", "sceneSha256": "REPLACE-64-HEX", "conditionId": "actual-condition-1", "sampleDefinitionId": "inherited-hill-1300", "scope": "inherited-matched", "status": "complete", "frameFile": "old/cam_hill-1300-frames.json", "evidenceFiles": ["old/report.json", "old/run/settings.json"]},
    {"id": "new-initial", "buildId": "REPLACE-candidate", "sceneSha256": "REPLACE-64-HEX", "conditionId": "actual-condition-1", "sampleDefinitionId": "inherited-hill-1300", "scope": "inherited-matched", "status": "complete", "frameFile": "new/cam_hill-1300-frames.json"},
    {"id": "works-night-failed", "buildId": "REPLACE-candidate", "sceneSha256": "REPLACE-64-HEX", "conditionId": "actual-condition-1", "sampleDefinitionId": "new-works-walk-2030", "scope": "new-zone-candidate", "status": "failed", "failureReason": "REPLACE actual failure, retain even if repeat passes", "frameFile": null, "evidenceFiles": ["failed/report.json"]}
  ],
  "comparisons": [{"id": "hill-initial-pair", "baseline": "old-initial", "candidate": "new-initial"}]
}
```

## Statistics and limits

The nearest sorted-index percentile rule matches the existing `qa.summarize_profile`: `floor(q*(n-1)+0.5)`. This helper delays rounding until Markdown presentation. Mean FPS is frame count divided by summed elapsed seconds, **not** mean instantaneous FPS. JSON retains exact unrounded values, input/valid counts, every invalid-row index, p50/p95/p99/max/mean frame time, and strict `>33.333`, `>50`, `>100` ms counts. The older harness's `over33` uses `>33.3`, so do not compare those two counters as identical. All recorded frame states remain included; there is no silent filtering to moving/Play frames.

Every >100 ms frame is retained with its original index and cumulative valid elapsed time, plus longest consecutive >100 ms cluster. When any `dt` is invalid, the valid-only numbers are provisional and the attempt is ineligible for matched comparison. Empty/summary-only samples cannot qualify. Report JSON also contains observed positive CPU/main/render/GPU/counter samples and missing/nonpositive counts. A zero, negative or missing GPU measurement is unavailable; the helper never derives GPU time from frame dt or FPS. Mixed available/missing measurements are identified explicitly.

Candidate-only new-zone profiles describe that view/route under its recorded conditions. Matched inherited camera/walk pairs describe incremental observed differences only for those explicit samples. Keep initial hitches/failures and each repeat visible. No claim of whole-city/default-budget High qualification, no inference about OOM/watchdog/GPU causes, and no automatic steady-30/60 acceptance is made. The scene/build owner must link raw frame, build freeze, cgroup, diagnostics and installed verification evidence separately. All Kanban operations explicitly use `board="Ashfall"`.

CPU verification:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s art/ward_city_expansion_20261128/profile-review -p 'test_*.py' -v
```

Tests exercise elapsed-time FPS, exact thresholds/clusters, invalid rows/empty files, unavailable versus positive GPU data, mismatch refusal, candidate-only exclusion and failed-initial retention. They create temporary fixture files only within this isolated folder and clean them afterward. They do not run a game or import a QA harness.

## Saved connection review ledger

`review_saved_connections.py` is a separate CPU reader for the seven expected R3b connection cases. It refreshes only `native-review-ledger.json` and `.md` in this isolated folder. It reads completed reports only after both `finished` and a saved case `.rc` exist; running/missing cases stay pending. It imports only the reviewed pure-math coordinate contract, never the native harness. It checks nested failure records, source-derived checkpoint coverage/targets, actual-position floor projection, grounding/camera overlaps, input checks, embedded source hashes, final paused clock, launch QA directory/PID/API/resolution and exact-player observed cgroup counters. Owner build freeze identity remains a separate evidence record; a reusable executable path/mtime cannot prove package bytes. The final saved clock supports final-hour identity without claiming a continuous clock trace.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 art/ward_city_expansion_20261128/profile-review/review_saved_connections.py
```

Initial audit: Karaveen72/72 recorded leg keys and Freight daylight340/340 match source-derived coverage, with no nested failures. Karaveen221/221 and Freight daylight1029/1029 are **check counts**, not distinct route-point counts. Pending night/Works/Growers rows must not be promoted to passes until their completed evidence is reviewed. Earlier ledger snapshots are summaries; original reports and failures remain untouched.

Connection review is now complete: all seven cases have7999/7999 check rows and2648/2648 expected recorded legs. The full ledger includes source-derived Growers anchors, bidirectional Courts seam and first-person capture mode evidence. See [the bookkeeping correction](./native-review-corrections.md) for the temporary pressure-path lookup bug and corrected direct raw-file verification; traversal findings were unaffected.

## Saved shoulder-return review

`review_saved_edges.py` writes only `edge-review-ledger.json` and `.md` here. It reads completed Freight/Works/Growers edge cases, each requiring **both13:00 and20:30**, unchanged native/coordinate source hashes and exact saved shoulder dataset SHA/rows. It requires all normal approach/home checkpoints and all .5m terrace/outbound/natural-probe/return checkpoints. Natural-ground and gate-return capture manifests must exist at both hours.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 art/ward_city_expansion_20261128/profile-review/review_saved_edges.py
```

Normal approach/home uses actual-position projected Y and original .30m XZ/.16m floor thresholds. The shoulder uses the unchanged .25m XZ threshold, groundedness, saved min-endpoint−.35/max-endpoint+1.5 height bounds, .18m exact endpoints and .6m beyond-mesh natural probes. It **does not force linear Y between endpoints**: a supported natural hump is valid. Endpoint/natural actual positions and their assertions are retained in JSON. Missing/unfinished cases remain pending, and neither connection nor edge success qualifies FPS, inherited systems, installed paths or whole-city defaults.

`test_saved_edges.py` adds seven CPU checks for supported non-linear humps, falls/grounding, exact endpoint and XZ tolerances, camera overlaps, recorded-assertion tampering, nonfinite data and complete day/night natural/gate path structure. The discovery command above runs both test modules. Original native contracts/runners remain untouched.

The first Freight edge case is retained as failed701/703/rc1, with unexecuted night natural/back/home keys shown as missing. The owner subsequently changed QA fine input pulses, leaving scene/geometry/routes/assertions unchanged. Completed connection evidence is pinned to e51c... source; original failed Freight edges also uses e51c..., while the planned `districts-r3b-freight-edges-r2` retry and subsequent Works/Growers edge cases are pinned to independently CPU-reviewed03bb... source. See `native-draft/README.md` for the complete hash/model limits. A retry never replaces the failed row. These explicit case IDs must be reconciled with the owner's actual run names before claiming new completed coverage.
