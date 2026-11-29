# Area 3 — cistern lane, 28 November 2026

A connected 26 × 41 m extension east of the repair court, continuing both streets
into staggered homes, communal water storage and an open laundry/wash shelter.
Installed local player: **cistern-r4** at `unity/AthenHill/Builds/batch-final-20261127`.
[Final native evidence](../../unity/evidence/area3/20261128/README.md) records qualification,
identity and limits. Carl's in-game feedback is pending.

## Site and layout

No newer source plan assigned Area 3. The saved-scene survey compared east,
south and northeast of Area 2. East connects both street ends and has no gameplay
structures beyond the temporary boundary. The survey grid within the selected
parcel is −1.051…+0.318 m; farther east reaches 5.585 m. South reaches 38.087 m;
northeast overlaps the older perimeter-wall district. Raw samples, collider and
renderer bounds and the selected plan are under `survey/`.

| Element | Unity coordinates, metres |
| --- | --- |
| Terrace | X 60…86 / Z −86…−45, top Y 0 |
| Connections | Two 4.2 m openings through Area 2's east boundary at Z −51 / −83 |
| North homes | X 64…81 / Z −61…−54, two storeys, 6.4 m |
| South homes | X 64…73 / Z −80…−71, three storeys, 9.6 m |
| Wash shelter | Posts X 77 / 81, Z −77 / −70; open sides, roof at 3.1 m |
| Cistern | Centre X 68 / Z −67.8, raised stone base and hoop-repaired metal tank |
| Routes | Linking lane X 62.3, eastern lane X 83.5, inner lane X 75.3, crossing Z −65 |

The narrower, asymmetric lane differs from the earlier courtyard blocks. The
cistern, queue bench and sorting table occupy open space away from walls, while
the post-supported wash shelter has two hollow stone troughs, taps, pipework,
work surfaces and a drying line above the troughs. The entrance stays clear.

## Source and finish

`author_cistern_lane.py` and `utility_geometry.py` author Ward masonry, recessed
windows/closed doors, copings, service pipes, a supported balcony and eight static
textiles. `cistern-lane.blend` is the source; `review_cistern_lane.py` audits both
LODs and makes CPU material previews. The guarded housing helper and AST-extracted
textile function avoid the old domestic author's import/export side effect.
`refresh_utility.py` / `refresh_boundary.py` record the scoped source corrections.

Two building LOD pairs, a utility pair and a boundary pair are separate editable
prefabs in `Assets/AthenHill/Art/CisternLane20261128`. Shared Ward PBR materials
retain metre UVs and streamed derivative-mesh metrics. Source near/far geometry
is **352,162 / 69,440 triangles**, excluding reused props, characters and native
shadow/depth/colour submissions. Original imported models and material GUIDs remain.

`layout_cistern_lane.py` → `layout.json` records **64 props, 68 sand placements,
50 plant clumps and 52 decals**. Five prints reuse all four original imagegen
papers with their original aspect ratios and torn alpha. Joint weeds, selected
wall growth, caught litter, sand tongues, household stores and work items use
existing assets. Stable placement names avoid ordinal-count duplication.

Five night practical lamps include two inward-facing lamps on opposite wash
shelter posts. The r3 native shelter was too dark and rejected; r4 makes the basin
rims, surfaces and approach readable without changing exposure or ambient light.
Outer lanes/shared wall and the far side of the cistern remain dimmer.

Reused catalogue and licences:
[weathering](../ward_residential_weathering_20261127/README.md),
[street kit](../street_dressing_20260930/README.md),
[SimReady picks](../simready_props_20261122/PICKS.md).
[Production ledger](production-ledger.json): **$0**, no new fal/Meshy generation,
credits or paid assets. No new residents or dialogue. Water/work props here are
dressing; existing crafting remains at Brann/Torr. Upper homes remain closed;
world-map artwork and older asset replacement are outside this pass.

## Scene ownership and recovery

Editor helper `WardAreaThree20261128` owns **Ward cistern lane (20261128)**,
its derivative assets, four `cistern_*` development landmarks and `cam_cl_*`
review cameras. `install` refuses duplicates; `finish`, `dressing` and `refresh`
operate only on owned content. Normal saved-scene/prefab editing remains authoritative.

The pass clips one basin mesh and four Area 2 boundary mesh references at the
street openings, and disables only Area 2's old east-edge collider. It retains
both already-finished shared-wall faces; new geometry closes the cut reveals
without a duplicate coplanar face. Original references are in
`unity/evidence/area3/20261128/originals.json`. Light circuit/budget lists include
the new lamps. The original city, both prior areas and their actor routes remain.

`rollback` restores those recorded references/collider, removes only Area 3 and
its landmarks/lights and retains derivative assets/GUIDs for recovery. Roll back
Area 3 before older areas. Never restore a whole historical scene over newer work.

Programme state: `~/.local/state/ward-programme/area3-20261128/`, including the
pre-task scene, hashes of all starting dirty files, immutable repaircourt-r3
baseline and previous installed player (`installed-before-cistern-20261128`). Capped `pass.sh`, `build.sh`, `blender.sh` and `native.sh` share locks and
retain the watchdog. No parallel Unity/Blender/player jobs. Blender's live bridge
was unavailable and no Unity MCP tool was exposed; local capped authoring/batch
Editor operations were used. QA display descriptor inheritance was fixed only in
this programme's wrapper; failed/interrupted attempts remain in the evidence.

## Review and qualification limits

[Art review](REVIEW.md) covers 20 day/night native images, close-ups and first-person
views. Reopened clearance passes 842 samples, including the shelter's textile
entrance. Source compile: 269 runtime / 232 Editor / 102 tests; no fresh full Edit
Mode suite is claimed. Native traversal and installed smoke each pass 101/101; Area 2 119/119, households
92/92, original connections 29/29 and city/range 10/10. Day/night routes average
66.7 / 65.8 FPS, camera cost 0.425–1.085 ms p50, under the private budget. Initial
combined-sequence old-route hitch clusters remain retained and unexplained; isolated
repeats did not reproduce them. See the complete evidence record before making wider claims.

Steady 30 FPS is the working floor, aiming higher. QA uses 1920×1080 High,
render scale 1.0, OpenGL, uncapped and a private 3,072 MB texture budget, with
periodic probe scans stopped before timing. Shipping defaults remain unchanged.
The inherited slower daylight hill and whole-city/default-budget qualification
limits remain unresolved. Do not turn bounded new-area results into a wider claim.

No commits, pushes, Day/VPS work or deployment. No Kanban tool is exposed; future
Kanban operations must explicitly use `board="Ashfall"`.
