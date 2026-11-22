# Field Vest shading fix and plate carrier strap re-fit (22 Nov 2026)

**State: both pieces installed 22 Nov 17:17 through the hero base `files` route, HeroBasePass20261120 verify PASS, seen in
the game on `batch-sh-armoury22` (built 17:46). Committed 22 Nov at Carl's request, not pushed. Look not judged by Carl.**

Before/after in the game: `unity/evidence/field_vest_fix/20261122/before_after_conversation.jpg` (top row carrier, bottom
row vest; before, after; Linn, Vex, Tamsin).

## Scope

- The brief named the Field Vest. The evidence frames show the **Warden plate carrier**: that run's `snapshot.json` has
  `wornArmour warden_plate_carrier`, because `showcase_qa.kit_save` equips it. The scene bindings were right.
- 15:49: the session that set the task added the carrier's normals.
- 16:33: that session relayed Carl's answer to "Re-fit the plate carrier's torn straps as well?": "Yes, re-fit straps".
  The vest stays normals-only.

## Causes

| Fault | Cause | Evidence | Fix |
| --- | --- | --- | --- |
| Dark torn dent (carrier), dark dents by the back plate (vest) | Vertex normals. `fit_torso.py` inverse-skins the fitted piece, which turns triangles over in the stored rest pose (vest 512, carrier 25, the other five pieces 0); normals were computed on that folded mesh. Not texture, not the normal map, not the worn geometry. | `diag/back.jpg`, `fold_probe.py` | `fix_normals.py`: normals in the fitted pose, carried back through each vertex's skin matrix |
| Shredded straps at both armpits, liner showing below the band (carrier) | The fit: `conform` and `push_out_smooth` move single vertices, through the layers above them. The source is whole. | `carrier/diag/steps_-50.jpg` | `carrier/refit.py`: one smooth warp along rays from the torso's axis, so layers cannot cross |
| Shard above the band, jagged belt and tape, broken buckle (carrier) | Decimation to 8,990 triangles | `carrier/diag/stages_0.jpg`, `density_0.jpg` | 18,000 triangles; 14,000 starts to chip the belt |

## Files

| Piece | sha before -> after | Triangles | Split vertices |
| --- | --- | --- | --- |
| `TS_FieldVest.glb` | `4e274ce9` -> `0d4802fd` | 13,995, unchanged | 23,175 -> 24,446 |
| `TS_WardenCarrier.glb` | `7ad0c6b8` -> `35937023` | 8,990 -> **18,000** | 15,189 -> 26,138 |

Both keep the GUID, mesh and node names, the body's 54 joints in order, bind poses (difference 0.0), material and texture
bytes (`identity.json`). The vest's positions, UVs and weights are identical per triangle corner.

## Carrier in the poses (offline, `carrier/check_poses.json`, `carrier/diag/pose_*.jpg`)

`through` = torso skin points poking out through the cloth. `inside` = share of the piece's vertices inside the body, arms
included (the README measure; shares, because the meshes differ in density).

| Pose | through, before -> after | inside %, before -> after | worst mm, before -> after |
| --- | --- | --- | --- |
| neutral | 3 -> 0 | 6.2 -> 7.3 | 40 -> 45 |
| idle:0 | 159 -> 0 | 7.1 -> 7.5 | 40 -> 51 |
| idle:50 | 158 -> 0 | 7.2 -> 7.6 | 40 -> 51 |
| walk:25 | 283 -> 41 | 11.8 -> 8.9 | 38 -> 47 |
| walk:75 | 138 -> 35 | 14.9 -> 10.3 | 47 -> 57 |
| run:25 | 320 -> 87 | 13.6 -> 10.7 | 46 -> 55 |
| run:75 | 161 -> 52 | 14.4 -> 11.8 | 60 -> 64 |
| rifle | 3 -> 0 | 3.8 -> 6.3 | 54 -> 50 |
| clip:rifle_573:50 | 111 -> 12 | 7.7 -> 8.4 | 29 -> 43 |
| clip:aim_95:50 | 128 -> 46 | 6.6 -> 6.9 | 33 -> 54 |
| clip:carry_334:50 | 67 -> 49 | 19.2 -> 13.8 | 55 -> 65 |
| clip:draw_222:50 | 74 -> 22 | 8.3 -> 9.1 | 55 -> 65 |

Body poking through falls in every pose. The deepest overlap grows in most poses (up to 66 mm, from 60) and the inside
share grows slightly in idle and the weapon holds: whole pouches and straps now sit where the upper arm rests.

## Seen in the game (`unity/evidence/field_vest_fix/20261122`)

- `before/` on `batch-sh-clutter22b` (15/15), `after/` on `batch-sh-armoury22` (39/39), same saves, only that piece worn.
- Conversation and follow cameras: Linn, Vex, Tamsin and Mira at 13:00, Brann at 20:30 (Mira's shot does not show the back).
- After only: idle, walk, run, rifle and pistol carry and aim from riding cameras (`sheet_poses_*.jpg`,
  `crops/poses_*.jpg`). At the firing line the three-quarter camera was blocked by the bay partition, so the weapon holds
  were seen from behind and in front only.
- The normal map on the folded-rest triangles (Unity builds tangents there) shows no artefact in these frames.

## Open

- Carrier: the front armhole rim is wider over the pectorals than before; shirt still shows in small patches under the
  arms in walk, run and weapon poses; soft sheen and a faint crease on the upper back; flat texture as before.
- Vest (normals only, by scope): small chips at the lower right plate corner, frayed hem, faceted shoulder pad.
- Not looked at: the inventory preview, the other armour pieces worn together with these two.
- Frame cost of the extra 9,010 skinned triangles (only while the carrier is worn) was not isolated (see the A/B below).
- `armour/blender/check_armour.py` fails the carrier on "triangles <= shipped" by design.

## Rebuild, install, rollback

- Vest: `fix_normals.py rollback/TS_FieldVest.glb out/TS_FieldVest.glb`.
- Carrier: `carrier/build.sh fit`, `carrier/build.sh make t18 18000`, copy `carrier/work/TS_WardenCarrier_t18.glb` to `out/`.
- `check_identity.py`, then `install.sh install` (refuses while Carl plays or if `files` would overwrite anything else;
  never saves the scene).
- `install.sh rollback` puts the shipped 20 Nov files back (`rollback/`, not tracked by git; the same files are at git
  HEAD `d3bcd3ba` under `Art/Armour/TutorialSet`). Not run.
- Never `fit_all.sh vest|carrier` on its own (note in `art/hero_base_20261120/armour/README.md`).
- The `diag/` images at the top level show the normals-only step; the re-fit's are under `carrier/diag/`.

## Local-only files

Images, the `out/` and `rollback/` GLBs and the run logs are git-ignored by the repository's rules. The commit holds the
installed GLBs, the scripts, the records and, per native run, `report.json` and `snapshot.json` (the worn-item proof).

## Clean-up (22 Nov evening, at Carl's request)

- Native frames are JPGs (quality 90) under their old names; `report.json` still lists them as `.png`. Run logs, configs
  and QA saves were removed (`capture_torso_native.py` writes the saves again).
- `batch-sh-clutter22b`, the build of the before captures, was deleted with the other superseded builds: the before
  frames cannot be taken again without building from `d3bcd3ba`.

## Regression checks on the same build (run by the armour crafting session)

Edit Mode 686/687 with both pieces installed (the known bench failure), city loop PASS, range tutorial rc 0, conversation
camera 99/99 (its save wears the carrier). NPC life 27/27. Their frame-time A/B against `batch-sh-armour22` (three runs each, a save that wears the carrier) moved p50 by
-0.22 to +0.27 ms at hill, avenue and gate. That build pair also differs by the Repairs armoury, so it bounds the carrier's
cost together with that pass and does not isolate it.
