# Formal profile manifest preparation — 28 November 2026

`generate_profile_manifest.py` reads only saved files and owner metadata. It uses standard-library Python, imports no native harness, executes no queue/shell command and writes only the explicitly requested **new** manifest. It is deliberately specific to the reviewed `run-r3b-profiles-health-v2.sh`, not a general shell parser. Changed/extra queue calls require review; legacy city/range incidental profiles are never discovered or included.

The reviewed13-case queue produces70 samples: four inherited baseline/candidate attempts each with six fixed cameras and one existing-city walk (28); eight new-zone/Karaveen moving samples; and34 new-zone fixed camera samples. There are14 explicit per-attempt inherited A/B pairs. No separately matched old-residential walk is scheduled. Candidate-only samples never become inherited incremental-cost comparisons.

## Owner metadata and freeze

Start from [owner-metadata.template.json](./owner-metadata.template.json). It contains the user/owner-supplied build IDs and exact baseline/candidate scene SHAs, but executable paths, approved hashes and sampling conditions remain **null**. The template does not claim a freeze or identity approval. [profile-preparation-source-snapshot.json](./profile-preparation-source-snapshot.json) is a read-only observation of current source/queue hashes during preparation, explicitly **not** the owner's profile-launch freeze.

The owner supplies:

- Verified baseline/candidate executable paths, build IDs/scenes and any actual package hashes/identity evidence references. Missing binary hashes remain absent; the generator invents none. Build/scene declarations and launch path matching are not independent proofs of packaged scene bytes.
- The actual frozen queue SHA and approved source hashes, using the template's canonical repository-relative keys and absolute external-wrapper keys. The generator verifies those files still match. The common native harness, profiler scripts, coordinate contract, caps/sampler and health wrappers are included. Legacy profiler scripts do not embed their source SHA in the report; the owner freeze/runner evidence remains necessary.
- Actual collection policy: display fixture, sampler cadence and concurrent engine-job count, with captures/video/streaming scans during samples explicitly false. These are owner declarations; the saved startup probe-stop file/check is also independently required. A single final settings file cannot prove every setting remained constant throughout a run.

The baseline scene is `abf3a2ff24ca3a7db678227252e6d78b67f21bcd7a46846b4450129605d19cf7`; candidate is `bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95`. This tool refuses other scene roles for this programme rather than guessing a new baseline.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 art/ward_city_expansion_20261128/profile-review/generate_profile_manifest.py \
  --owner-metadata /absolute/path/owner-approved-profile-metadata.json \
  --native-root /home/teknetik/.local/state/ward-programme/karaveen-20261128/native \
  --queue /home/teknetik/.local/state/ward-programme/karaveen-20261128/run-r3b-profiles-health-v2.sh \
  --out /absolute/path/new-formal-profile-manifest.json

PYTHONDONTWRITEBYTECODE=1 python3 art/ward_city_expansion_20261128/profile-review/summarize_profiles.py \
  /absolute/path/new-formal-profile-manifest.json --out /absolute/path/new-formal-profile-review.json
```

Generator exit0 means a manifest was written, **not** that samples qualify or performance passes. Future/running cases remain incomplete. `planned-profile-manifest.json` was generated with the unfilled template: all70 samples incomplete, no frames invented and no metadata-eligible pair. It is a preparation preview, not formal results. Running the summarizer before evidence is ready will explicitly refuse incomplete pairs and can exit2 while preserving the report.

## Saved evidence and comparability

Completion requires a finished passed report with no nested failures; native rc0; separate health rc0/passed signature record matching actual Player.log; the owner-approved executable matching saved launch; required frozen source/queue hashes; recorded profile camera/hour inventories or moving summary/final paused hour; and the expected raw frame filename. New district/fixed-camera embedded source/phase/zone hashes must also agree. Raw timing arrays are subsequently validated by `summarize_profiles`; a metadata-eligible pair is not automatically a valid timing comparison.

Conditions are derived from **actual** saved modern launch/settings/environment/streaming/probe-stop data and observed PID-matched player-cgroup caps. No saved data or a malformed file is not a default value: missing/invalid evidence blocks completion. Empty pressure output cannot establish PID, caps, events or a peak. Current render settings, API/driver/host fields, streaming configuration, source freeze and declared collection policy determine condition IDs. Different actual conditions produce different IDs, and inherited pairs are refused by both the generator decision record and the summarizer. Camera/route/hour/source definitions must match too.

Dynamic workload results (renderer/actor counts, residency/memory use, pressure event counts and frame statistics) are **not** used to force a condition mismatch: those may be the very candidate costs being measured. Their observations and raw evidence refs are retained separately. In particular, observed memory.high/max/OOM/kill events are retained as outcomes, not silently normalized away or treated as a proven hitch cause. Startup texture usage/reduction is not proof of whole-sample full residency. There are no generated GPU times or FPS inferred from memory counters.

Each initial/failed/incomplete attempt retains its own rows and any saved raw frames. Nothing is pooled or overwritten. For an explicitly named same-source retry, owner metadata may add:

```json
{
  "additionalAttempts": [{"caseId": "oasis-r5-inherited-profile-a-r2", "plannedCaseId": "oasis-r5-inherited-profile-a"}],
  "additionalPairs": [{"id": "inherited-a-explicit-retry", "baselineCase": "oasis-r5-inherited-profile-a-r2", "candidateCase": "districts-r3b-inherited-profile-a"}]
}
```

Additional case names must be explicit single native-directory names. Existing failed rows remain. Changed-source retries require their own correct owner metadata/freeze and retained manifests; do not retroactively apply a new freeze to old attempts or merge differently instrumented results without review. All comparison requests/refusals remain explicit, and source/condition mismatch never becomes a silently substituted pair.

Eight generator policy tests use synthetic files only: future70/ineligible14; complete equivalent metadata despite differing workload; actual condition mismatch refusal; failed raw-frame retention; missing scan/freeze/corrupt JSON refusal; changed queue refusal; explicit retry retaining original; and embedded source mismatch rejection. Together with existing statistics/edge policy tests,25 CPU tests pass. No native, GPU, Unity, Blender or external spend occurred during preparation. All Kanban explicitly `board="Ashfall"`.
