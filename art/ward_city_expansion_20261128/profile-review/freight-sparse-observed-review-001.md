# Saved native frame review

Per-attempt elapsed frame timing. No automatic performance acceptance.

| Attempt / build / condition | Scope / declared status | Frames | Mean FPS | p50 / p95 / p99 / max ms | >33.333 / >50 / >100 ms |
| --- | --- | ---: | ---: | --- | --- |
| districts-r3b-freight-sparse-profile-13::sparse-moving / districts-r3b / observed-sparse-conditions-098245b310bd2136ae1c4a88374162e61b06154af9457c22bd9774a139e254dd | new-zone-candidate / complete | 18845 | 96.828 | 7.240 / 21.581 / 24.621 / 46.867 | 9 / 0 / 0 |
| districts-r3b-freight-sparse-profile-20p5::sparse-moving / districts-r3b / observed-sparse-conditions-098245b310bd2136ae1c4a88374162e61b06154af9457c22bd9774a139e254dd | new-zone-candidate / complete | 15316 | 79.584 | 11.040 / 23.169 / 26.847 / 161.274 | 39 / 29 / 16 |

## Exact sample identities

- districts-r3b-freight-sparse-profile-13::sparse-moving: scene `bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95`, definition `observed-sparse-definition-8a523797022e46fc34a4144040e1d682f2246350b59f23d7e7625cea7ca5fcbd`, raw SHA `f0b8532289f2f53509f6a095654cd4d99dfdad894b832da0aeea37a644a7e938`.
- districts-r3b-freight-sparse-profile-20p5::sparse-moving: scene `bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95`, definition `observed-sparse-definition-09c9a03c43df4bd79e8155731175b929325570d1ef740fa134b64b1e6057203b`, raw SHA `d6e99583d641e72a115a6701f3f01cd3317e5a22495746957493847a120a3ee3`.

## Explicit inherited pairs

No inherited A/B pair was supplied.

## Limits

- Candidate-only new-zone profiles do not measure incremental city cost.
- Matched deltas are per explicit pair; runs are never pooled or averaged away.
- Condition/sample identity is an explicit owner declaration, not automatic equivalence proof.
- Frame dt is elapsed frame time; no GPU time is inferred from FPS/CPU/frame dt.
- Positive counters are observed samples only; zero/negative/missing GPU data is unavailable.
- Invalid frame rows remain flagged; provisional valid-row statistics cannot qualify a sample.
- No performance acceptance threshold is imposed by this report.

Full conditions, definitions, evidence hashes, invalid-row indices and every >100 ms frame are retained in the companion JSON.
