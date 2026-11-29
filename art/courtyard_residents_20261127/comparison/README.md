# Courtyard rig comparison — 27 November 2026

Carl chose **Rodin through fal** after seeing the adult/child comparison. Use it
for this resident batch and default new generation/rigging work to that route.
Carl wants the wider replacement of Meshy assets **in another round**. No existing
character, prop, gameplay identifier, scene instance or installed player was
replaced by this comparison.

## Controlled inputs

The mender (1.78 m) and younger child (1.23 m) each use one identical Rodin 2.5
source mesh sent to both riggers. Four original models and their 4K source maps
remain under `../rodin/`; each comparison folder's `source.json` records its
SHA-256. Both detailed comparison meshes remain 150,000 triangles. Source faces
and clothing were not repainted between providers. The child's large eyes and
stylized face are already in the source, not produced by the riggers.

Rodin uses `hyper3d/rigging` on fal, `bone_template=human`, `skinning_method=core`,
GLB export, in-place stock animations. Meshy uses the existing project API runner,
requested real height and fingers. The Meshy MCP connector could not read its
key; no global config was changed. Free catalog/task/balance reads preceded any
creation. Every task ID is saved; uncertain creates are never retried blindly.

## Evidence and limits

- `review/matched_standing.png`, `matched_elbows.png`, `matched_crouch.png`,
  `matched_wave.png`: identical requested limb directions, shared lighting,
  individually measured uniform height and floor alignment. No skin-weight
  repairs were made to these raw-provider comparisons.
- `review/motion/`: original walking clips, synchronized elapsed time, converted
  to in-place presentation. One fixed vertical correction is measured per
  character over a full cycle; there is no per-frame vertical correction.
- `review/*_delivery-audit.json`: all four normalized comparisons pass the mesh
  delivery gate. All have four zero-area source faces as warnings.
- None of the four rigs has unweighted vertices. Rodin has 52 bones each and up
  to seven/eight influences per vertex. Meshy produced 72 bones for the adult,
  66 for the child and a four-influence limit.
- `check_four_influences.py` separately measures the deformation difference
  after normalizing Rodin's four largest weights, then saves distinct detailed
  derived exports. Originals are untouched. Results are in
  `review/four-influence-check.json`.
- `review-before-scale-fix/` is superseded: the first harness accidentally counted
  Blender's hidden bone-display Icosphere in the height measurement. It is kept
  for traceability and is not valid comparison evidence. The corrected harness
  measures only actual skinned mesh renderers.

The matched poses show broadly comparable deformation; Rodin is suitable for
continuing the production pass, subject to the runtime export and native review.
The different original stock walking performances are not an identical-motion
skinning benchmark. Do not attribute every older narrow waist to Meshy from
these two tests. These are Blender reviews of detailed candidates, **not native
Unity acceptance**, foot-sliding clearance or a performance result.

## Costs

At the end of the comparison stage, $6.20 was conservatively booked against
Carl's $15 fal cap: four 2K sheets ($0.60), four High Pack Rodin bodies ($4.80), and two Rodin
rigs ($0.80). Catalog reads are free. This includes the two other source bodies
for the original four-resident scope. Subsequent production finishing and its
updated budget are recorded in the parent README.

The public rigging page displayed $0.20/request, but the authenticated pricing
API returned $0.40/unit. The ledger reserves $0.40 per rig. Actual fal invoice
cost is **unknown**: the existing inference key received HTTP 403 from the
read-only billing-events API. No wider billing permission was requested or key
changed.

Meshy reported **22 credits**: two rigs at five each; idle/wave on the adult and
idle/hop on the child at six each. Walking/running were included with the rigs.
These Meshy clips remain comparison sources; the user selected Rodin for the
actual resident batch.

## Primary references

- [fal Hyper3D rigging schema](https://fal.ai/models/hyper3d/rigging/api)
- [Hyper3D native rigging](https://docs.hyper3d.ai/en/api-specification/rigging)
- [Meshy rigging](https://docs.meshy.ai/en/api/rigging)
- [Meshy animation catalog](https://docs.meshy.ai/en/api/animation-library)

Blender work runs serially under the shared Unity lock, in a capped systemd
scope, using CPU Cycles. Source and render scripts, provider responses, catalogs,
options and task IDs are retained here. No production-ready claim is made for
either raw asset.
