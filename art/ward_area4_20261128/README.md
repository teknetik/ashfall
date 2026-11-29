# Area 4 — Seed court, 28 November 2026

A 24 × 41 m eastern extension of cistern lane: two housing masses, an open-entry
potting shelter, raised propagation beds and off-wall packing/seating space.
This continues the existing dirty `codex/ward-residential-greybox` checkout.
Installed as **seedcourt-r2** in the normal `unity/AthenHill/Builds/batch-final-20261127`
player, retaining all three prior areas. [Final native evidence and limits](../../unity/evidence/area4/20261128/README.md)
records qualification and the exact package identity. Carl’s in-game verdict is pending.

## Survey and layout

No newer district plan assigned Area 4. The **current cistern-r4 scene** survey
compared east, south, northeast and west. West overlaps Outer Berms ground and
boundary colliders; south rises to 38.087 m; northeast contains the older Ward
perimeter walls. East has no gameplay structures beyond Area 3's temporary
boundary, but rises to 7.375 m across the wider tested parcel. The bounded selected
terrace is X 86…110 / Z −86…−45, top Y 0. Two 4.2 m openings continue the streets
at Z −51 / −83. The stepped eastern retaining wall and taller south wall respond
to the rising terrain; this is not an assumption of unlimited flat land east.
[Raw survey](survey/adjacency-survey.json), [plan](survey/seed-court-plan.json).

| Element | Unity coordinates, metres |
| --- | --- |
| North homes | X 91…99 / Z −61…−54; 6.4 m |
| East homes | X 101…107 / Z −80…−62; 9.6 m; west-facing entrances |
| Potting shelter | X 90…97 / Z −79…−73; 3.2 m roof; 3.2 m north opening |
| Propagation beds | X 91…92.7 and 94…95.7 / Z −68.6…−65.5 |
| Routes | West X 88.5, working lane X 99.5, east X 108.5; court crossing Z −63.4 |

The beds, packing table and neighbour bench occupy open court space. Shelf stock,
clay pots, watering tools, barrow and saved cases give the shelter a shared use.
Upper homes are closed; planting/work fixtures are dressing. No new gameplay,
residents, dialogue or map artwork is included.

## Source, materials and provenance

`author_seed_court.py` adapts the tested Ward masonry facade author to these
footprints, west-facing east-home doors and one supported north-home balcony.
`utility_geometry.py` authors the real shelter opening/interior, supported roof,
two framed daylight openings, counter/shelves, hollow beds, cloth drying line and
stepped retaining walls. Two house LOD pairs, a utility pair and a boundary pair
remain separate editable prefabs in `Art/SeedCourt20261128`.

Source: `seed-court.blend`; `review_seed_court.py` audits both LODs and makes CPU
material previews. `refresh_utility.py` records the pre-install daylight/soil
correction. The guarded housing helper and AST-extracted textile function avoid
the legacy domestic author's import/export side effect. Original imported models,
material GUIDs and source texture resolution stay intact. Derived mesh copies
recalculate UV streaming metrics and use existing Ward PBR materials, including
`HY_Soil` for the beds.

`layout_seed_court.py` → `layout.json` records 64 props, 62 sand pieces, 62 plant
clumps and 74 decals, including five prints of all four existing imagegen papers.
The prints retain original alpha/aspect ratios. Stable placement IDs avoid
ordinal duplication. Existing catalogue/licences:
[weathering](../ward_residential_weathering_20261127/README.md),
[street kit](../street_dressing_20260930/README.md),
[SimReady picks](../simready_props_20261122/PICKS.md),
[Ward masonry](../ward_masonry_kit/ward_masonry.py).
[Production ledger](production-ledger.json): **$0**, no fal/Meshy/new image generation.

## Scene ownership and recovery

Editor helper `WardAreaFour20261128` owns **Ward seed court (20261128)**,
`seed_*` landmarks, `cam_sc_*` cameras, new assets and seven practical lamps.
`install` refuses duplicate installation; normal saved scene/prefab edits remain
authoritative. `finish`, `dressing`, `refresh` and `verify` are scoped to owned
content. Lamps are registered with existing light circuit/budget lists.

It clips one basin mesh and the four Area 3 boundary instance mesh references
at both street openings, disabling only Area 3's east-edge collider. Original
references are recorded in `unity/evidence/area4/20261128/originals.json`.
The original shared wall faces are retained; cut end reveals close the openings
without adding a duplicate coplanar wall face. Existing dressing stays in place.

`rollback` restores recorded mesh/collider references, removes only Area 4 and
its landmarks and prunes its lamps from circuit/budget lists. Derivative assets
and GUIDs remain recoverable. Roll back Area 4 before Area 3 or earlier areas.
Never restore a historical whole scene over later unrelated work.

Programme: `~/.local/state/ward-programme/area4-20261128/`, containing the pre-task
scene, starting dirty/protected asset hashes and immutable cistern-r4 baseline.
Capped wrappers retain shared locks, watchdog, private display/input/saves,
descriptor closure and actual player memory/swap/OOM guards. Unity MCP is not
exposed; Blender's live bridge was unavailable, so capped local authoring and
batch Editor operations are used. No Day/VPS work, commits, pushes or deployment.

## Verification

The connected greybox passes 873 route-clearance samples with zero ground error.
The corrected finished scene passes 871 samples, including after reopening.
The first native r1 traversal passes 98/98, but art review rejects the packing
table/drying-post overlap and dark central night bench. r2 moves the table/seat
and adds a central task lamp; the r1 build/captures remain retained separately.
Source compilation passes 269 runtime / 233 Editor / 102 test sources. These are
compile counts, not Edit Mode test execution. Final native evidence and limits
are recorded in `unity/evidence/area4/20261128/README.md`.

Carry-forward limits remain: Area 3's initial combined-sequence candidate hitch
clusters reached 276.19 / 200.92 ms; clean isolated repeats did not explain them.
The earlier daylight hill regression and whole-city/default-budget High
qualification remain unresolved. Shipping settings are unchanged; private 3,072 MB
QA residency is not a shipping setting. Carl's in-game verdict remains pending.

Final installed-path smoke passes **98/98**, preserving all 345 qualified package
file inodes/sizes/mtimes. Day traversal is **66.83 FPS**. Initial night is **60.50
FPS**, including **22 >100ms frames to 228.396ms**; fresh repeat is **65.18 FPS**
(max 41.595ms), focused turns **60.59 FPS** (max 59.471ms), both with no >100ms
frames. Cause remains unproven; neither repeat erases the first result. The
unchanged baseline separately has a 24-frame night-gate cluster to 257.595ms.
[Hitch review](../../unity/evidence/area4/20261128/HITCH-REVIEW.md) retains all cases.
Two camera pairs add 0.035–0.916ms p50; isolated city/residential walks are
49.8→48.5 / 54.1→53.3 FPS. All use the private 3072MB QA budget. No unconditional
night/whole-city/default-budget High qualification is inferred.

The 105.6-second real-input walkthrough passes 75/75; eight distributed frames and
all six original-city matched day/night cameras were reviewed. [Art review](REVIEW.md).
The initial HANDOVER.md names the pre-construction cistern-r4 baseline; use these
final records for continuation. Previous installed cistern-r4 is recoverable at
`~/.local/state/ward-programme/area4-20261128/installed-before-seedcourt-20261128`.
Any future Kanban operations must explicitly use `board="Ashfall"`; no Kanban tool
was exposed during this task.
