# Sandbag rework and SimReady props (22 Nov 2026)

Carl: use the SimReady assets as clutter/props after a Blender pass ("very clean"), and "the concrete barrier can
replace [the sandbags], the sandbags we have either need a rework or removing they look awful".

**State: installed and natively tested (22 Nov 14:13 build); results and limits in `../simready_props_20261122/README.md`.
The sections below are the audit that led to it. Not yet accepted by Carl.**

## SimReady assets
- No `art/simready_assets*` was found on 22 Nov (searched art, all branches' `art/`, home, /backup/ssd, /backup/media;
  /backup/hdd search timed out). `docs/simready_assets_plan.md` is a catalogue, the packs are not downloaded.
- Source: Hugging Face `NdotLight/SimReady_Assets`, revision d9da01d3922796c7fe0fad6ccbfa1a272b4c7405, dataset
  licence CC-BY-4.0 (attribution needed; each package's own licence file still to be read). Whole set 1,254.6 MB.
- Proposed pilot, 76.3 MB, needs Carl's approval: concrete_barrier 12.78, h_frame_scaffolding 29.70,
  signal_tower 15.61, anvil 10.55, pallet_stand 7.64.
- Already covered in Ward, so skipped: drums, jerrycans, hand truck, racks, pallets, ladders.

## Candidates (`weather_barriers.py`)
The two CC0 Poly Haven barriers already shipped (`PH_JerseyBarrierA/B`), with sun stain, run-off, recess grime,
chipped edges and sand. Same LODs and UVs, 2048 baked colour and ORM.
- `build/SR_BarrierA.glb` 1.55 x 0.64 x 0.83 m, 9000/2700/720 triangles
- `build/SR_BarrierB.glb` 1.57 x 0.44 x 1.11 m, 7999/2399/638 triangles
- `review/compare.png`, `review/proposed_close.png` (Cycles; white card 0.73 linear, so a little under; judge colour natively)

Run: `~/.local/state/ward-programme/steady-hands-20261120/blender.sh $PWD/weather_barriers.py -- bake review`

## Audit (saved, uncommitted scene; `audit.json`)
| Where | Active | Proposed |
| --- | ---: | --- |
| High straight walls | 9 | Barrier B |
| Quarter curves | 5 | Two B at an angle |
| Low walls | 11 | A sunk 0.33 m, keeps the 0.5 m height |
| Loose piles | 8 | Remove; a tipped, half-buried A where the spot would read empty |
| Roof rows (outpost) | 3 | Remove; no concrete on a light roof |
| Nested in Aquifer 3 and the four watchtowers | 8 | A at ground level; remove the roof rows |
| Baked: gate bastions 2, walls 6, open tower tops 2 | 10 | Re-export without bags |
| Baked: range pieces | 19 | Re-export; barrier at barricade feet, no bag elsewhere |
| Baked: roof kit 16, shade sails 2 | 18 | Re-export with small concrete ballast blocks |

36 loose modules, 8 nested, 47 instances with baked bags. Grain/produce sacks (SD_sack_*) are not sandbags: kept.
audit.json's "baked" kind also lists those sacks, Processing 11 and the home (hessian rope/cloth), and classes the
open tower tops as "nested".

## Collision traps
- The sandbag prefabs have no colliders; the barrier prefabs each carry a box. Strip or set it per placement.
- The 9 high walls have 1.76 x 0.95 x 0.63 boxes. B is 1.57 long and 1.11 high: refit the box to what is visible.
- Existing bug: 4 of the 5 curves have one solid 1.83 x 1.80 box over the whole hollow arc, so the player cannot
  stand inside the cover. The swap should give one box per barrier.
- The other 23 loose modules have no box on the instance. Keep the low remains walkable; check the sentry nest
  for a separate collider.
- Gunner separation is already marginal at the relay knoll: re-run it after any collider change.

## Install, once approved
Own Editor pass with install/verify/rollback, after the running sessions finish with AthenHill.unity; then one
native batch: lookbook, expansion, gunner separation, range tutorial, next-level enemies, city loop, A/B.

## Update, 22 Nov 12:50
- Carl chose the weathered barriers, then supplied the SimReady branch. Its `concrete_barrier` is 3.00 x 1.37 x 0.79 m
  (564 triangles): too long for the 2 m slots and 0.42 m taller than today's cover boxes. Keep SR_BarrierA/B for the
  sandbag slots, use the SimReady one for the chicane and range lane. Swap not installed yet.
- Bags are separate submeshes in all 20 baked prefabs: no re-export. Use mesh copies with that submesh emptied, as
  scene overrides (reversible).
- `probe_bags.py` (review/probe_sheet.png): do not just delete at
  - both bastion gun platforms (the deck stands on bags: concrete plinth),
  - the north bastion's missing top basket (barrier A on the gabion, top 1.83 m, matches COL_BackRow),
  - the blast wall (hollow under the cap: sand fill),
  - the revetment (check the earth reaches the wall top).
- Colliders that include bags: bastion BackRow/Return, COL_Sandbags in the towers, COL_GuardSandbags in Aquifer 3.

## Installed
- All 44 modules off, plus the three "Sand sack" weights on the range. Bags emptied on mesh copies in the baked pieces.
- Plinths under both guns, a barrier in the north bastion gap, sand fill in the blast wall, concrete ballast and kerbs.
- Colliders refitted; each curve is now two barrier boxes. Grain sacks, rope and cloth are untouched.
