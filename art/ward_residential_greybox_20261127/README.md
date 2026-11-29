# Ward residential greybox — 27 November 2026

**Follow-on:** the installed path now contains household-r3. This record describes
its earlier, unpopulated art-v5 baseline; household/resident evidence is in
[the 27 Nov household review](/home/teknetik/code/ao2/unity/evidence/residential_dressing/20261127/README.md).

Carl approved a compact city of a few thousand residents, the district adjacency proposal, and a playable first residential block south of Vanguard Hall. Existing objects may be moved or deleted to improve the upgrade. This is a playable scale and traversal study with a Blender masonry/material finish, and no new quests or residents.

## Installed layout

- Terrace: X −30…16, Z −86…−45, top Y 0, joined to the existing city floor at Z −45. Study footprint including streets: 46 × 38 m; the terrace extends another 3 m north to meet the old city floor (46 × 41 m overall).
- Housing envelope: X −24…6, Z −80…−54 (30 × 26 m). West and east wings are 9.6 m high; rear wing is 6.4 m high. The courtyard is 14 × 18 m, open toward the front street.
- Streets: 4 m wide. Front street Z −51, rear lane Z −83, western side lane X −27, eastern side lane X 10.5.
- West approach: X −22 between the hall and Aquifer 3. A 4 m opening spans X −24…−20.
- East approach: X 10.5, aligned with the lane beside the water court. The repaired collapsed bay has a 4 m opening spanning X 8.5…12.5.
- Both openings have 3.6 m headroom. New 3 m perimeter walls bound the terrace; later district connections need deliberate authoring.
- One room in the northeast end of the east wing is walkable: 1.2 m wide door, 2.2 m opening height, about 2.875 m internal clear height. Other wings are solid massing with finished exterior doors, recessed windows and storey bands.

The existing hall, aquifer, water court, homes and lamps remain useful anchors. Their preservation is not an instruction restricting later layout changes.

## Authoring and recovery

Editor pass: `Assets/AthenHill/Editor/WardResidentialGreybox20261127.cs`, `RunBatch --steps install,verify` (one-time install), `finish,verify` (one-time Blender finish), `refresh,verify` (explicit geometry-only update), `verify`, or `rollback`.

The scene addition is **Ward residential greybox (20261127)**. Housing is an ordinary editable prefab at `Assets/AthenHill/Art/ResidentialGreybox20261127/ResidentialBlockGreybox.prefab`. `ResidentialFinish.prefab` supplies the textured Blender visuals with two LODs. Materials, terrain mesh variants, scene transforms and collision proxies remain editable. Nothing is generated at runtime.

The pass retires south-wall bays 05, 06 and 10. The west opening crosses a source bay boundary, so two adjoining western bays are replaced together. The old full-width south-wall collider is disabled and replaced by three retained segments and the portal masses.

Two local **Basin expanse** terrain chunks use new mesh variants with the terrace rectangle clipped out. Their source GLB is unchanged. Clipping interpolates the original normals, colours and UVs along cut edges. It does not regenerate the mountain ring or affect the Outer Berms ground.

Original object states and terrain references are recorded in `unity/evidence/residential_greybox/20261127/originals.json`. The scoped rollback restores those references, wall bays and collider, and removes only this addition and its four landmarks. A complete pre-install scene snapshot is retained under the same evidence directory's `rollback/` folder. Rollback has not been executed against the installed candidate.

Programme wrappers, shared Unity lock and memory caps: `~/.local/state/ward-programme/residential-greybox-20261127/`. All work is on Dawn. No deployment or push is part of this task.

## Finding it in the player

Walk to the southern side of Vanguard Hall. The western passage is between the hall and aquifer works; the eastern passage is beside the water court, through the rebuilt collapsed wall section. The room opens onto the courtyard from the east wing.

Development landmarks: `residential_west`, `residential_east`, `residential_court`, `residential_room`. Six disabled `cam_residential_*` review cameras cover both entrances, courtyard, room, rear street and overview.

## Verification

Records live under `unity/evidence/residential_greybox/20261127/` and the programme's private run directories. The evidence README records all final results and the limited performance qualification. Reopened-scene validation passed 868 capsule/ground samples with maximum paving-height deviation 0.025 m (the room threshold), including both passages, the entire street loop, courtyard and room entry.

The full Edit Mode run passed 1,051/1,051 before the Blender finish; subsequent asset checks, native traversal, screenshots and performance are recorded in the linked evidence README. Existing tests are used for the city loop and range tutorial. Native fixtures have private saves, config and HOME; Carl's saves are not modified.

The world-map survey picture and schematic remain the existing city map. This study does not implement 18–24 functional homes, a city population simulation, furnished interiors, upper-floor access or completed district-scale terrain and defences. See ART-NOTES.md for the Blender finish and its provenance.

Kanban: no tool is available in this session. Future cards and handoffs must use `board="Ashfall"` explicitly.
