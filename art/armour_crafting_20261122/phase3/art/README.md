# Armour phase 3: bench art for the vest job (23 Nov 2026)

Real Blender art for the two greybox families of the vest bench jobs (`assembly_field_vest`, `assembly_field_vest_service`):
`vest` (41 parts) and `armourfix` (Torr's 9 fixtures). **Built, baked, validated and reviewed from renders. Not installed
into Unity, not seen in the game.**

## The approach: a drop-in for tested greybox

The greybox families were played natively (192/192 and 60/60 on `batch-sh-armour24`). So the art keeps everything the bench
reads, which is taken from `../data/<family>.parts.json`:

- the node names, parents and poses;
- every helper empty at its exact Unity pose (`__clear`, `__grab`, `__mark_*` with the same pick size, `__path_*_NN`, `__zone_*`);
- the parts.json fields (kind, material, mass, item, held_by, seat numbers);
- the params, verbatim with their `grey` motion. The art has no rig: the plate "curve" is still the greybox's 4-degree tilt.

**Only the meshes are new.** Each part is modelled in its own frame, centred where its greybox box was, so every place in
`data/layout.json` still lands it where the stand-in landed.

Axes: the glTF export (`export_yup`) followed by the glTFast import gives Unity (x, y, z) = Blender (-X, Z, -Y), so
Blender = (-x, -z, y). This is `common.ub()`. Empties get their Unity rotation and scale by the change of basis.

## Files

| Path | What |
|---|---|
| `common.py` | greybox reader, Unity-to-Blender helpers, `place()` (pose, kit registration, helpers), `write_parts()` |
| `vest/build.py`, `armourfix/build.py` | the families (shared kit: `art/steady_hands_bench_20261120/kit`, Blender 5.2.2) |
| `<family>/export/` | `<family>.glb`, `parts.json` (greybox semantics plus art numbers), `parts.kit.json` (the kit's own), `stats.json`, `validate.json`, `<family>.blend`, `tex/` |
| `validate.py` | GLB and parts.json against the greybox, read the way glTFast imports (system Python) |
| `render.py`, `contact.sh` | review renders (`--glb` = the baked GLB) and the contact sheet |
| `install.sh` | copies GLB and parts.json to `Assets/AthenHill/Art/Bench/{Vest,Armourfix}/`; `--check`, `--rollback` |
| `logs/` | build, bake and render logs |

Run them from the repository root, through the Blender slot (`SH=~/.local/state/ward-programme/steady-hands-20261120`):

```
$SH/blender.sh art/armour_crafting_20261122/phase3/art/vest/build.py -- --nobake        # geometry, seconds
$SH/blender.sh art/armour_crafting_20261122/phase3/art/vest/build.py -- --size 4096 --spp 16   # bake, about 18 min
$SH/blender.sh art/armour_crafting_20261122/phase3/art/armourfix/build.py -- --size 4096 --spp 16
python3 art/armour_crafting_20261122/phase3/art/validate.py
$SH/blender.sh art/armour_crafting_20261122/phase3/art/render.py -- --family vest --glb && art/armour_crafting_20261122/phase3/art/contact.sh vest glb_
```

## Result

| | vest | armourfix |
|---|---|---|
| Triangles (LOD0) | 19,504 (budget 20,000) | 14,456 (budget 45,000) |
| Texture set | one 4096 set (colour, normal, ORM), embedded | one 4096 set, embedded |
| Texel density | 28 px/cm, uniform | 33 px/cm, uniform (15 at 2048) |
| GLB | 38.8 MB | 48.8 MB (the other bench GLBs are 11 to 144 MB) |
| validate.py | PASS: 311 node and helper poses, 0 failures | PASS: 18 poses, 0 failures |

Contact sheets: `vest/review/glb_contact.png` and `armourfix/review/glb_contact.png` (baked GLB). The `src_*` pictures are
the procedural source.

### Look

- **Salvaged chest plates (stock a, b, c):** torch-cut edges, a chipped corner, three old bolt holes, and olive paint worn to
  rusty steel. The worn Field Vest's plates read rusty too.
- **Stock a and b:** each holds its plate as the uncut whole. The plate node fills the hole until it is lifted out
  (CONTRACT "things that are cut").
- **Stock c:** the dead one, with a crack in from the edge and a dent.
- **Plates:** 160 x 200 mm, the cut line. Holes are not modelled, because they are drilled in the job.
- **Other loose parts:**
  - canvas backings with bound edges;
  - a pressed alloy liner with two ribs;
  - the paper pattern, with a hanging hole and a lifted corner;
  - a harness yoke with pads and D-rings;
  - webbing with folded ends and tips;
  - cam buckles;
  - dome rivets.
- **Finished vest:** laid open on its back. The halves are padded with bound edges. Shoulder straps and buckles join them,
  with a drag handle between them and waist buckles at the outer ends. It has the back plate with 8 rivets and webbing.
  The front plate is the separate `cracked_plate`, with a crack, a dent and 4 peened rusty rivets.
- **Patch plate:** new alloy with 4 holes.
- **New rivets:** bright steel.
- **Armourfix fixtures:**
  - **Forge:** an iron firepot with a firebrick lining, a coal bed, a tuyere to the bellows, feet, and one front handle.
  - **Bellows:** wooden boards, pleated leather, a brass nozzle and a hose.
  - **Slip roller:** green cast frames bolted to a base, three bright rolls, gears, gap screws, and a crank with a wooden knob.
  - **Quench:** a galvanised tub with ribs, a rolled rim, water and bails.
  - **Stake:** a mushroom stake in a wooden block.
  - **Fitting form:** a canvas dress form on a pole and a wooden base.
  - **Rivet tin:** 16 counterbored pockets.

### Part mapping (greybox id -> art node; every node name is unchanged)

| id | node | label | tris |
|---|---|---|---|
| `vest.stock_a` | `vest_stock_a` | Salvaged chest plate | 1384 |
| `vest.stock_b` | `vest_stock_b` | Salvaged chest plate | 1404 |
| `vest.stock_c` | `vest_stock_c` | Salvaged chest plate | 1394 |
| `vest.plate_front` | `vest_plate_front` | Plate, front | 220 |
| `vest.backing_front` | `vest_backing_front` | Canvas backing, front | 668 |
| `vest.webbing_l` | `vest_webbing_l` | Strap webbing | 132 |
| `vest.buckle_l` | `vest_buckle_l` | Buckle | 616 |
| `vest.plate_back` | `vest_plate_back` | Plate, back | 220 |
| `vest.backing_back` | `vest_backing_back` | Canvas backing, back | 668 |
| `vest.webbing_r` | `vest_webbing_r` | Strap webbing | 132 |
| `vest.buckle_r` | `vest_buckle_r` | Buckle | 616 |
| `vest.liner_plate` | `vest_liner_plate` | Pressed alloy liner | 388 |
| `vest.pattern` | `vest_pattern` | Pattern | 160 |
| `vest.harness` | `vest_harness` | Canvas harness | 1020 |
| `vest.rivet_01` | `vest_rivet_01` | Rivet | 192 |
| `vest.rivet_02` | `vest_rivet_02` | Rivet | 192 |
| `vest.rivet_03` | `vest_rivet_03` | Rivet | 192 |
| `vest.rivet_04` | `vest_rivet_04` | Rivet | 192 |
| `vest.rivet_05` | `vest_rivet_05` | Rivet | 192 |
| `vest.rivet_06` | `vest_rivet_06` | Rivet | 192 |
| `vest.rivet_07` | `vest_rivet_07` | Rivet | 192 |
| `vest.rivet_08` | `vest_rivet_08` | Rivet | 192 |
| `vest.rivet_09` | `vest_rivet_09` | Rivet | 192 |
| `vest.rivet_10` | `vest_rivet_10` | Rivet | 192 |
| `vest.rivet_11` | `vest_rivet_11` | Rivet | 192 |
| `vest.rivet_12` | `vest_rivet_12` | Rivet | 192 |
| `vest.rivet_13` | `vest_rivet_13` | Rivet | 192 |
| `vest.rivet_14` | `vest_rivet_14` | Rivet | 192 |
| `vest.rivet_15` | `vest_rivet_15` | Rivet | 192 |
| `vest.rivet_16` | `vest_rivet_16` | Rivet | 192 |
| `vest.whole` | `vest_whole` | Field Vest | 4628 |
| `vest.cracked_plate` | `vest_cracked_plate` | Cracked front plate | 494 |
| `vest.old_rivet_1` | `vest_old_rivet_1` | Rivet | 168 |
| `vest.old_rivet_2` | `vest_old_rivet_2` | Rivet | 168 |
| `vest.old_rivet_3` | `vest_old_rivet_3` | Rivet | 168 |
| `vest.old_rivet_4` | `vest_old_rivet_4` | Rivet | 168 |
| `vest.patch_plate` | `vest_patch_plate` | Refined alloy plate | 848 |
| `vest.new_rivet_1` | `vest_new_rivet_1` | Rivet | 192 |
| `vest.new_rivet_2` | `vest_new_rivet_2` | Rivet | 192 |
| `vest.new_rivet_3` | `vest_new_rivet_3` | Rivet | 192 |
| `vest.new_rivet_4` | `vest_new_rivet_4` | Rivet | 192 |
| `armourfix.forge` | `armourfix_forge` | Forge | 1448 |
| `armourfix.coals` | `armourfix_coals` | Coals | 1976 |
| `armourfix.bellows` | `armourfix_bellows` | Bellows | 824 |
| `armourfix.roller` | `armourfix_roller` | Plate roller | 2148 |
| `armourfix.roller_crank` | `armourfix_roller_crank` | Roller crank | 268 |
| `armourfix.quench` | `armourfix_quench` | Quench tank | 2116 |
| `armourfix.stake` | `armourfix_stake` | Riveting stake | 416 |
| `armourfix.stand` | `armourfix_stand` | Fitting form | 1024 |
| `armourfix.tin` | `armourfix_tin` | Rivet tin | 4236 |
## Departures from the greybox (deliberate)

- **Rivet shapes.** The greybox rivet was a 4 mm cylinder standing on its origin, 2 mm proud of the plate. The art keeps
  the origin.
  - The head's underside is at the origin (`rivet_01`..`16`), or 2 mm below it (`old_rivet_*`, `new_rivet_*`), so the
    heads sit on the plate instead of floating.
  - The shanks go 6 to 8 mm down through what they hold.
  - In the tin, the shanks drop into through-holes, and the new rivets' heads drop into the 2 mm counterbores.
- **Bounds beyond the greybox box** (`validate.json`), all extra hardware:
  - forge: +28 mm on +x (the tuyere reaching the bellows) and +9 mm front (the handle);
  - roller: +21 mm up (gap screws);
  - crank: +30 mm (the knob);
  - quench: +17 mm (bails);
  - coals: 18 mm deep in the pan;
  - bellows: 15 mm (nozzle and hose);
  - vest whole: +11 mm up (the drag handle).
  - The places on these fixtures (forge seat, roller seat, quench dip, stand) were checked by eye against the new shapes:
    the plate rests just above the coals and passes between the roller frames.
- **Coal emission.** The coals had none at first; since the fix they carry an ember map that is drawn cold (fix/README.md).

## Open problems (for integration and Carl's playtest)

**1 and 2 are fixed in `fix/` (prepared 23 Nov, not yet run in Unity): see `fix/README.md`.** The coals are emissive again
(an ember map, drawn cold, lit by the heat param through `_BenchEmission`), and the crack is a child mesh `vest_cracked_plate_crack`
shown on the repair's bench only. The text below is the record from before the fix.

1. **The heat glow.** The greybox coals glow through `AssemblyParam` setting `_EmissionColor` in a property block. On the
   **Bench Surface** shader, which the Steady Hands `materials` step gives real families, `_EmissionColor` is the hover
   **rim tint**, and the surface's own emission is `_BenchEmission` (`Shaders/BenchSurface.shader:8-39`).
   - With real art, the heat will show as a rim tint unless the param drives `_BenchEmission` for this part, or the coals
     keep a plain URP Lit material.
   - Baking emission into the coals would have made them glow when cold, so the art has none.
2. **The crack shows in the vest job too.** `vest.cracked_plate` is the front plate of `vest.whole` in both jobs. The
   greybox did the same, but now the finished vest in `assembly_field_vest` (v7 and v8) shows a crack and a dent before any
   proof shot.
   - Fix options: a second, sound front-plate node used by the vest job, or a material swap.
3. **The plates do not bend.** The `curve_*` params are still the greybox 4-degree tilt. A real bend needs a rig or
   blend shape (a separate task).
4. **The laid-open vest is a flat 340 x 220 mm board.** The greybox box sets that shape, and the plates must sit on top so
   the cracked one can come off.
   - On the fitting form (seat `rot -90`), it hangs flat in front of a narrow torso with the plates facing the form. The
     greybox did the same.
   - Judge it in the playtest.
5. **The vest's texel density is 28 px/cm**, under the contract's 60 for hero parts. 4096 is the contract's maximum;
   weighting the UVs towards the plates would be the next step.
6. **Not installed.** Before the swap:
   - run `install.sh`;
   - add Bench Surface materials for Vest and Armourfix (the Steady Hands `materials` step lists its own families);
   - set `VestBenchPass20261122` `spec.sources` for vest and armourfix to the GLB paths (owned by the main thread);
   - rebuild the prefabs, run selftest and Edit Mode, then re-run the two vest natives.
7. **Not checked.**
   - The kit's own `check.py` was not run. Its overlap sweep would flag the loose parts, which all sit at the family
     origin as the greybox has them.
   - No Unity import was done, so the glTFast axis mapping is checked by `validate.py`'s model of the importer, not by
     Unity.
