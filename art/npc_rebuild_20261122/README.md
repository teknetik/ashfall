# NPC rebuild, no starting armour, Linn's lore dialogue (22 Nov 2026)

Carl, 22 Nov 2026: "the main player should not start with any armour, it should be crafted or bought. also take a look
at the other NPC, start with linn on the hill. very low QL, recreate her the same way you did for the main character.
we have $13 in fal credit, use as much of it as needed to regenerate other NPC. start with linn, brann, ossa. then the
rest. Also work on the dialog for linn, its very borning. it should introduce so lore."

Not yet accepted by Carl.

## What changed

| | |
| --- | --- |
| No starting armour | `data/no_starting_armour.py`: `CharacterCatalog.initialEquipment` keeps only the backpack. Mira sells Field Vest (30) and Field Boots (20); the rest is crafted through the Warden Kit orders. Existing saves keep what they own. `art/tutorial_set_20261002/apply_data.py` no longer re-adds boots. |
| Linn's dialogue | `dialogue/linn.py` is the source: 11 nodes (Tir and the company, the Fall, the silence, the Great Rebuild and Tubes, Karaveen, Wardens, Outer Berms, housing roll). A returning greeting follows the `linn_met` flag. All voiced in Seer Morganna, bound with `linn.py --bind`. Why Tir was cut off stays unknown. |
| Eight colonists | Linn, Brann, Ossa, Mira, Torr, Vex, Rell, Tamsin: new Rodin 2.5 HighPack bodies on Meshy rigs with finger bones, repainted faces, 36k / 7-13k triangle LODs, 4096 colour, 2048 normal, 1024 ORM. |
| Three walkers | Daro, Sel, Anso: the same route on their 3 Oct concept sheets with standard Rodin (2K source maps). Anso now walks on Walking 2 (566). |
| Not rebuilt | The yard mechanic and the three residents of 20 Nov (Nadje, Pell, Oren): outside the $13. |

## Pipeline

1. `concept/prompts.py`, `fal_run.py sheet NAME --ref ...`: three-view sheet (Nano Banana Pro).
2. `concept/panels.py NAME`: cut in the gaps between figures. Look at the preview before paying for 3D.
3. `fal_run.py model NAME [--std]`: Rodin 2.5. Ledger with a hard $13 cap; never re-submits.
4. `meshy_run.py rig NAME`: rig with fingers plus each colonist's own clips.
5. `make.sh views NAME`, `face/prompt.py`, `meshy_run.py face NAME`: three head views repainted. Side views get NO
   identity reference (it turns the head to the camera); every view must pass `face/align.py` (two retries).
6. `make.sh project|build|review NAME`, or `batch.sh NAMES`.
7. `unity/guard.sh unity/install.sh build|walkers|arms|verify`. `arms` saves the scene; the others do not.

Match a running Editor by `/proc/PID/exe`; `pgrep -x Unity` misses it (`unity/guard.sh`).

## Cost

- fal, listed prices: $12.45 (`fal_ledger.json`; the account balance cannot be read with the project key).
- Meshy: 484 credits (`meshy_ledger.json`; rigs, clips, face repaints). 422 left.
- ElevenLabs: about 1,160 characters-credits; 2,497 left.

## Do not re-run over this

`WardNpcInstall` import/prefab, `WardWalkerInstall` import/prefab, `FieldSupplyShopPass` tamsin, `ImportSalvageDealer`
and `NextLevelEnemiesInstall` brann all copy the October characters back. `NextLevelEnemiesInstall` verify still expects
Brann's old 11,358-triangle model.

## Rollback

`unity/install.sh rollback`, then `unity/install.sh arms` (previous files in `rollback/assets`; never run). Data:
`rollback/data/`. Linn's earlier takes are cached under `art/linn_voice_20261120/takes/`.

## Checks

On the final `Builds/batch-sh-npc22` (22 Nov 13:01), evidence `unity/evidence/npc_rebuild/20261122/final`:

- Pass verify ok (11 of 11); arms verify PASS; Edit Mode 674/675 (the known `APartHeldInPlaceWillNotCome...` bench test).
- Native: armour and Linn check 10/10, conversation camera 99/99, city loop, range primer (see below), Linn
  voice 25/25, NPC life 27/27, home and journal, walkers 7/7.
- Correction, 22 Nov afternoon: this record said the primer was "fought without armour". `check_checkpoint.py` ran
  without armour but only shoots the three plates and stops at First Contact (0 kills; lowest recorded health 89.2).
  No fight without armour has been tested on this build.
- Frame time against `batch-sh-playtest22b` (three alternating runs): 0.6 to 2.8 ms faster p50 at hill, avenue and gate
  at 13:00 and 20:30. The builds differ by other sessions' work too, so this pass's own cost is not isolated; no slowdown was
  seen, and it is not a gain from this pass. Hill and avenue sit at 58-60 fps.
- Not run on this build: rifle quest, Berms expansion, next-level enemies, gunner separation, Field Supply, the bench job.

## Open

- Nobody has listened to the new takes. Transcripts match except "Tir" (heard "Tia") and "Karaveen".
- Design changes this pass chose, none requested or yet accepted by Carl: Brann's supplied model replaced by an older,
  heavier smith (grey beard, leather bib); Linn's long coat and plait became a waistcoat and bun; Tamsin's braid a
  knot and a plainer open vest; Rell lost the head band and scarf.
- Mira's long apron came across from the old sheet. Ossa's plate is cleaner and shinier than the October kit.
- The Warden plate carrier shows a dark dent in the back and torn strap ends in the conversation frames (`kit_save`
  wears it; this record first named the Field Vest in error). The dent and a similar shading fault on the vest are
  with `art/field_vest_fix_20261122` (normals). The carrier's straps need a re-fit:
  Carl approved it on 22 Nov ("Yes, re-fit straps"); installed 17:17 and seen in game on `batch-sh-armoury22` (record there); not yet judged by Carl.
- Commit 48c4d1c8 ("@push@", 22 Nov 11:06, on origin) holds a mid-session state of this pass: before Brann's and Rell's
  shoulder-weight fix and Brann's and Torr's arm stance. The fixes are uncommitted.
- Without armour the early melee droids hit about 30 % harder. Separately, a concurrent session's Berms progression
  work raised the gunner's bolt from 8 to 17; together a gunner does four times the damage and reads Danger at level 1.
- The build also holds three other sessions' uncommitted work (bench playtest, bench visibility, Berms progression).
