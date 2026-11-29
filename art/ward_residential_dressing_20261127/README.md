# Residential household pass — 27 November 2026

Carl accepted this household/resident layer on 27 November 2026: “nice, good job”.
He then requested a separate accumulated-wear pass across the block and its approaches.

Carl accepted the finished first residential block and requested potted plants,
window textiles, courtyard clutter, occasional balconies and residents including
children playing. This pass dresses that same block south of the hall. The
terrace, four-metre streets, both connections and walk-in room keep their tested
dimensions. This is one block of the longer compact-city expansion.

## Authored and saved

- Two 2.5 m-wide steel-supported balconies at the first-floor level, with 1.07 m
  railings and closed, full-height door panels replacing those two windows.
  Upper residential floors remain closed massing. Deck/rail collision proxies
  are saved, independently of the visible models.
- Nine static cloth pieces: six sill/rail drapes and three pegged garments on
  short, wall-supported lines. No runtime cloth simulation.
- Twenty-five existing Ward household props: planted clay pots, grass pots,
  planted boxes, benches, stools, baskets, buckets, a tub and watering cans.
  Twenty are around the court edges, three sit on sills and two on balconies.
  Shared StreetDressing prefabs retain their materials, LODs and plant wind
  behaviour. Existing CC0/source credits remain in
  `art/street_dressing_20260930/README.md` and the project's license record.
- Four new ambient residents use the selected Rodin/fal route; their complete
  production and comparison record is in `art/courtyard_residents_20261127`.
  Existing characters, dialogue and quests are not rebuilt.

`layout.json` records the household prop transforms and support heights.
`author_domestic.py` authors the balconies/textiles. The residential architecture
author's explicit `--domestic` mode writes a separate source revision with the
two balcony doors, a 25 mm roof-edge rebate and courses cut at exact window
and door heights. This closes strips left by whole-course opening removal;
the exact window and door openings remain. Matching stone returns close the
two rear-to-side-wing corner joints. Native close-ups found
these gaps in the first candidate; they were fixed before promotion. Its default mode and the original
source GLBs remain available.

## Assets and authoring tools

Unity root: **Residential household dressing (20261127)** under the existing
residential root. Editable prefab:
`Assets/AthenHill/Art/ResidentialDressing20261127/ResidentialHouseholdDressing.prefab`.
All visible materials are existing VH_/WS_ assets. This layer creates no lights.

`WardResidentialDressing20261127.RunBatch` supports `install`, `architecture`,
`verify` and `rollback`. It saves recovery copies of the old derived architectural
meshes before modifying their contents, preserving their GUIDs and all existing
prefab references. The original residential GLBs are not overwritten. Recovery
mapping: `unity/evidence/residential_dressing/20261127/geometry-recovery.json`.
The renderer material arrays are refreshed from the source submesh order in
both the saved scene and the editable finish prefab. Their prior material paths
are in `material-recovery.json`; rollback restores those as well as the meshes.
Verification checks submesh/material counts and the two closed teal balcony doors.

Rollback residents first with `CourtyardResidents20261127 --steps rollback`,
then household dressing, then the residential base if required. The base refresh
refuses to overwrite the balcony-door revision while dressing is installed.
Rollback paths are authored but have not been exercised on this scene.

## Blender QA

The combined architecture and domestic assembly has separate LOD0/LOD1 delivery
audits under `review/`, both passing with zero errors. Balcony/textile geometry:
21,680 / 8,008 triangles. The source/close-up renders were inspected before
installation. Construction-joint/non-manifold warnings and the large-assembly
connectivity-check limit are retained in the JSON reports; supports, drape mounts
and human scale were reviewed in the images.

`stable_audit.py` fixes a numerical issue locally without changing the shared
skill: single-precision world-coordinate signed volumes classified correctly
wound small pegs/brackets 60–80 metres from the origin as inside-out. The same
signed-volume formula is evaluated around each part's centroid in double
precision. Every existing gate remains active; actual negative volumes remain
errors. `check_hardware.py` and its measured output explain the original false
warnings. An actual coplanar roof-edge face was fixed with the perimeter rebate.

## Verification status

Reopened scene verification passes: 868 original block route/ground samples,
147 dressing clearance samples, four residents with matching clip paths and
intended idle heights, valid materials and intact two-level LODs. Native player
courtyard check passes 83/83, both connections 29/29 and city/range 10/10.
Three matched camera pairs and before/after walks are recorded in
`unity/evidence/residential_dressing/20261127`. The inhabited block's warmed
walk averages 81.3 FPS against 87.9 for the unpopulated block, under a private
3,072 MB streaming budget. The matched city walk is 58.5 -> 59.3 FPS, with
existing long-frame spikes and sub-60 wide views.

The qualified household-r3 files are installed at `Builds/batch-final-20261127`.
After Dawn's reboot, the installed-path smoke passes **29/29** with the original
private 3,072 MB test budget: first/third-person room entry, jumping, camera
clearance, modal input blocking and normal-HUD courtyard/overview captures.
The reboot cleared the observed common OpenGL startup failure. Its exact cause
is unproven; earlier GPU-allocation and native-crash records remain in
`installed-startup-notes.md`. Shipping graphics defaults are unchanged.

Operational logs/builds are serial and capped under
`~/.local/state/ward-programme/residential-dressing-20261127`; the pre-pass player
is retained there as `baseline` and `installed-before-households-20261127`.
Promotion preserved the fully qualified packaged files; the installed-launch
check now passes after reboot as described above.
