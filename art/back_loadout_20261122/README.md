# Back loadout, phase 1 code (22 Nov 2026)

Carl: packs visible on the character, a basic pack plus three tiers that get bigger and more military, MOLLE webbing,
gear visible on the pack; "You can only hot bar an item you have the equipment for. Holster for the pistol for
example. Small med kits on a belt. Larger better ones on backpack slots." Ladder route chosen. The belt carries
kit only (holster, ammo and med pouches). Nano programs (processing power, RAM, CPU and nano-cost upgrades) go in a
separate Lattice wrist device (see lore.md, "The Lattice"), not the belt (Carl, 22 Nov 2026).

Worktree `~/code/ao2-packs`, branch `ward/back-loadout-20261122`. Code and data only: no Unity, GPU or Meshy work
was done (a playtest session had the machine).

## Rules

- **Carry mounts.** Equipment and fitted components carry `carryMounts` (CharacterCatalog). `carryItems` says which
  mount types hold each weapon or consumable. Each mount holds one thing. `CarryMounts.Evaluate` matches sidearm, primary,
  then hotbar 3 to 0 against the worn mounts (maximum matching in priority order, so pouches are re-seated when that
  lets more fit and an earlier slot never loses its pouch to a later one).
- **Hotbar.** Assigning refuses an item with no free mount, and says what it needs. If a pouch is taken off, its item
  stays on the bar but is dimmed (`slot-unmounted`) and will not use: "has nowhere to ride".
- **Draw.** Hotbar 1 and 2 need a sling or scabbard, and a holster. Holstering is always allowed.
- **Starter kit.** The webbing belt (holster loop and two pouch loops) with a med pouch and a cell pouch, so the default
  medkit on 3 and nano cell on 4 still work. The holster comes with the pistol (`GivePistol`). A rifle sling comes with
  the first rifle equipped. Each is granted once, recorded with the `carry:*` session flags.
- **Old saves are not migrated** (Carl, 22 Nov 2026: "Don't worry about old saves"). A save from before this pass
  loads with no belt, so its pistol, rifle and hotbar items stay packed away until the player fits the gear.

| Item | Mounts |
|---|---|
| Belt holster (belt) | holster |
| Belt med pouch / cell pouch (belt) | med_small / nano_small |
| IFAK pouch (MOLLE) | med_large |
| Double mag pouch (MOLLE) | nano_large x2 |
| Utility pouch (MOLLE) | med_small + nano_small, +2 pack slots |
| Rifle scabbard (assault ruck) | long_gun |
| Rifle sling (sling slot) | long_gun |

Medkit and bandage fit med_small or med_large; the trauma kit fits med_large only. The nano cell fits nano_small or
nano_large; the surge pack fits nano_large only.

## Pack ladder

| Tier | Pack | Storage / slots / carry | Sockets | Source |
|---|---|---|---|---|
| 0 | Field Backpack | 25 / 16 / 0 | pouch | starting |
| 1 | Karaveen Frame Pack | 38 / 22 / 6 | pouch, frame, 2 lash points (MOLLE) | Field Supply, freight magazine |
| 2 | Warden Patrol Pack | 46 / 26 / 10 | pouch, frame, MOLLE x4 | Field Supply 120 cr, or the bench (was the porter's carrier recipe) |
| 3 | Warden Assault Ruck | 56 / 30 / 14, Engineering 35 | 2 pouches, frame, MOLLE x6, scabbard | the bench only (was the courier rig recipe) |

The canvas rucksack, porter's carrier and courier rig are sell-only. Saves keep them and Tamsin buys them back. The
recipe ids are unchanged, so learned schematics carry over. The canvas rucksack recipe is still taught by Packcraft
Quarterly: open.

## Files

`Scripts/CarryMounts.cs` (rules, `CarryKit` grants and migration), `CharacterCatalog.cs` / `CharacterModel.cs`
(mount fields, `initialModifications`, `TryGrantModification`), `GameSession.cs` (`Carry`, hotbar gating),
`Combat/PlayerCombat.cs` (draw gating, holster and sling grants), `HotbarView.cs` / `PackPanel.cs` / `UI/CityHUD.uss`
(dimmed unmounted slots), `Save/WardSaveGame.cs` (migration), `AnatomyLayout.cs` (belt and sling anchors),
`PlayerGearVisuals.cs` (pack, belt, sling and modules at socket-named attach points; not wired into the scene yet).
Data: `apply_data.py` (idempotent; re-run after other passes rewrite the catalogs). Tests: `CarryMountsTests.cs`,
`FieldSupplyTests.cs` (updated to the ladder), `LoadoutFixTests.cs` (anchor regions).

## Verified / not verified

- Compiled (runtime, Editor, Edit Mode tests) with `unity/tools/compile_check.py` using the main checkout's Library.
- Edit Mode tests run on 23 Nov 2026 in the worktree, on a reflink copy of the main Library and through the shared
  Unity lock: 692 of 693 pass (`unity/evidence/back_loadout/20261122/editmode-3.*`). The one failure,
  `AssemblyBenchTests.APartHeldInPlaceWillNotComeAndShowsWhatHoldsIt`, also fails in the main checkout's own runs
  (`unity/evidence/steady_hands/20261120/editmode-armour-p3s3.summary`) and is not from this pass. Fixes made after
  runs 1 and 2: the retired packs use `buyPrice: 0`, not `sellOnly`, because `sellOnly` means salvage to Mira and
  Brann; the assault ruck is uncommon, because rare items must be untradeable; the rifle test now trains Rifle 20.
- Not run: any build or native check.
- Native checks that will need their setup updated: `check_home_journal_native.py` and
  `check_field_supply_native.py` put a trauma kit on hotbar 0, which now needs an IFAK pouch on a MOLLE pack;
  `capture_loadout_native.py` counts armour-page boxes (two more: belt and sling).
- Icons reuse existing art (hip belt, pistol, medkit and others). New icons are needed.

## Next

1. Run the Edit Mode tests, then update the three native checks.
2. Models (after the playtest; Rodin on fal for 3D generation, Carl 22 Nov): 4 packs, regenerated in a single style family; the belt with its
   holster; the sling; about 7 MOLLE modules. Fit them to the hero base over the vest; the vest's straps are the hard
   part. Add socket-named attach points and wire up `PlayerGearVisuals`.
3. The Lattice wrist device (see lore.md, "The Lattice"): nano programs (processing power, RAM, CPU, nano-cost upgrades). It is a separate feature from the belt.

## Art made 22 Nov 2026 (cloud only, no local GPU)

- **Concept sheets**: 12 three-view sheets from gpt-image-2 in `concept/<item>_sheet.png`, each split into
  `concept/<item>/panel_{front,side,back}.png`, made by `gen.py concept|panels`. Prompts are in
  `concept/prompts.json`. Review sheets: `concept/ladder_review.jpg` (the four packs), `concept/small_a.jpg` and
  `concept/small_b.jpg`.
- **Meshes**: 12 Rodin v2.5 meshes on fal (`fal-ai/hyper3d/rodin/v2.5`, Gen-2.5-High, 150K triangles, PBR, seed
  2611, no HighPack) in `rodin/<item>/model.glb`. They cover the four packs, the belt, the holster, the med and cell
  pouches, and the IFAK, mag and utility MOLLE pouches and scabbard. The rifle sling has no mesh: it runs along the
  body, so it gets authored in Blender. Spend booked at list prices was $4.80 against a $6 cap (`fal_ledger.json`).
  Rodin's own previews render the packs as chrome, but the maps are correct. For the patrol pack, metallic averages
  0.00 and roughness 0.88, with 2K textures.
- **Icons**: 11 icons from gpt-image-2 with each item's front panel as the reference (`icons/make_icons.py`). This
  model has no transparent output, so each icon is made on flat white and the backdrop is flood-filled out. The
  belt, which encloses backdrop inside its loop, has near-white cleared everywhere. The icons are fitted to 192 px in
  `UI/Art/<icon>.png` with fresh `.meta` files. Their USS classes are in `UI/CityHUD.uss` and the catalog icons are
  set by `apply_data.py`.
- **QA**: `check_home_journal_native.py` now expects the trauma kit to be refused without an IFAK, then fits the
  patrol pack and an IFAK through the new dev commands `dev.carry.equip` and `dev.carry.fit`.
  `check_field_supply_native.py` buys and sells the frame pack instead of the rucksack and checks the ladder stock.
  `capture_loadout_native.py` checks the belt and sling boxes.

## Waiting for the GPU (Unity and the native queue were busy all evening)

1. Run the Edit Mode tests (`CarryMountsTests`, `FieldSupplyTests`, `LoadoutFixTests`). The Unity import also checks
   that the catalog YAML loads.
2. Blender: decimate each mesh (LOD0 about 15-25k for packs and about 2-4k for pouches, plus LOD1), set real-world
   scale and pivot, and fit the packs to the hero base over the field vest. Skin the packs to Spine/Spine1/Spine2 and
   the belt to Hips. Add empties named after the socket ids (`molle_1`.., `pouch`, `scabbard`, `holster`), and model
   the rifle sling.
3. Unity: install the pieces and modules under the colonist, then wire up `PlayerGearVisuals`.
4. Native batch: run the three updated checks, the city loop and the range tutorial, look at the review cameras, and
   run the frame-time A/B.

## Unity install and native batch (23 Nov 2026)

Worktree `~/code/ao2-packs`, nothing committed. Wrappers (shared Unity lock, Blender slot, memory caps, QA display :5) in
`~/.local/state/ward-programme/back-loadout-20261122/`: `pass.sh STEPS`, `editmode.sh N`, `build_to.sh bl-N`
(memory gate 14 GB, MemoryMax 20G), `native_check.sh NAME SCRIPT BUILD`. Evidence: `unity/evidence/back_loadout/20261123/`
(`results.json` sums it up).

### What is installed

- `Editor/BackLoadoutPass20261122.cs`, `-executeMethod AthenHill.Editor.BackLoadoutPass20261122.RunBatch --steps
  import,install,cameras,verify` (also `rollback`). `import` copies `out/*.glb` to `Art/BackLoadout/{Packs,Modules}` (same
  paths, so GUIDs survive re-copies; only changed files are copied), makes one material per item in
  `Art/BackLoadout/Materials/BL_<item>.mat` (a copy of the LOD0 file's glTFast material, shared by both fits and both LODs, so
  one 2048 texture set per item reaches the build) and the seven module prefabs `Prefabs/BackLoadout/BLM_<item>.prefab`
  (LODGroup, LOD0 4,000 / LOD1 1,400 triangles, switch at 4.5 % screen height). `install` keeps the scene once in
  `unity/rollback/scene-before-install.unity`, then builds under the colonist, beside the body renderer, one `Gear <pack>
  (bare)` (PlayerGearVisuals `model`) and one `Gear <pack> (over armour)` (`armouredModel`, shown while `armour_chest`
  holds anything) per pack, and `Gear webbing_belt`; each is a LODGroup (LOD0 to 10 % screen height, then LOD1, never culled)
  of two SkinnedMeshRenderers rebound by name to the player's 54 bones (bind poses identical, max difference 0.00000),
  shadows on, the body's rendering layers, skinned only while drawn (fixed bounds = body bounds + 0.8 m). The socket
  empties are recreated under the player's bone of the same name in `Gear sockets <item>[ (bare)]` holders and named
  `<socket> (<item>[, bare])` (unique names: `PlayerLocomotionTests` indexes the colonist's transforms by name and failed on
  plain `pouch`). `PlayerGearVisuals` on the Player (combat wired): 5 pieces, 7 modules. `cameras`: fixed `cam_bl_back`,
  `_quarter`, `_side`, `_left`, `_pack`, `_belt` round the saved spawn (root `Back loadout review cameras`).
- `verify` (-nographics, `verify.json`): every asset equals `out/`, 9 fits x 2 LODs bound to the body's bones, the shared
  material, every catalog socket of every item has an attach point under a bone and within 1 cm of the piece's skinned
  surface in idle (max 9.3 mm, ruck `frame`), prefabs complete, cameras present: PASS. Scene diff by fileID against the
  pre-install copy (`unity/scene_diff.py`): 210 added documents, all the pass's; 3 changed (Player's component list, the
  colonist prefab instance's added-children list, the scene roots list); nothing removed: PASS.
- Runtime fixes in `Scripts/PlayerGearVisuals.cs`: `Piece.points` / `armouredPoints` (a skinned piece's attach points
  live under the bones, not under the model); every module is hidden first in `Apply` and re-shown only on the worn fit
  (before, pouches of an unequipped pack or of the other fit stayed visible); modules copy the host piece's shadow mode
  each frame it changes (FollowCamera hides the colonist in first person by switching the renderers it found at start to
  shadows only; modules made later were not in that list); `IsPoint` matches `<socket> (...)` names; `Worn()` reports
  `item@socket`. `NativeQa.cs`: snapshot `combat.wornGear` and `combat.gearEquipped` (storage, belt, chest, fitted
  components by socket). `DevBridgeCommands.cs`: `dev.carry.remove {slot, socketIndex}` (pouches stack to 1, so swapping
  a pack that returns two of a kind is refused with `stack_full`; QA strips the pack first).
- Re-installed at 05:25 after the Blender fix round (all four packs, both fits, both LODs rewritten; the scabbard file was
  already the 78 cm version at the first import at 04:06). Same paths and GUIDs.

### Results (build `Builds/batch-bl-2`, clean development build of the worktree, 4 min)

| Check | Result |
|---|---|
| Edit Mode (after both installs) | 692/693; only `AssemblyBenchTests.APartHeldInPlaceWillNotComeAndShowsWhatHoldsIt` (pre-existing) |
| `capture_back_loadout_native.py` (new) | 29/29: Worn() matches the equipment in all 13 states, first person reached |
| `check_home_journal_native.py` | 37/37 |
| `check_field_supply_native.py` | 25/25 |
| `capture_loadout_native.py` | 72/72 |
| city loop (`unity/run_cityloop.py`, a copy of the 30 Sep runner using this checkout's tools) | PASS |
| range tutorial (`check_checkpoint.py`) | 10/10 |

On `batch-bl-1` (first install, before the fixture fixes) the three updated checks failed 30/37, 22/25 and 66/72: their
fixture saves are pre-pass saves with no belt, so the pistol had no holster and the medkit / nano cell / trauma kit had
nowhere to ride (as the rules intend for old saves). Fixed in the fixtures, not the game: `check_home_journal_native.py`
and `check_field_supply_native.py` give the save the starter belt with holster, med and cell pouch;
`capture_loadout_native.py` gives `kit_save` the belt and the patrol pack with an IFAK on `molle_1`.

### Frame time (`unity/tools/check_back_loadout_ab.py`, `ab/ab-table.json`)

No existing build has this scene without the pass (the main checkout's builds carry other uncommitted work), so the cost
was measured on/off in one build: 'off' = nothing in storage and belt, 'on' = the heaviest case, assault ruck with six
MOLLE pouches and the scabbard plus the belt with three modules (2 skinned pieces, 10 modules), both over the Warden kit.
Three alternating runs per arm, 8 s each, 1920x1080 High, QA display. p50 / p95 in ms, mean of the three runs:

| View | off p50 / p95 | on p50 / p95 | delta p50 / p95 |
|---|---|---|---|
| cam_hill 13:00 | 15.18 / 16.12 | 15.36 / 16.45 | +0.18 / +0.33 |
| cam_avenue 13:00 | 15.33 / 16.32 | 15.32 / 16.48 | -0.01 / +0.16 |
| cam_gate 13:00 | 10.91 / 11.69 | 11.90 / 27.13 | +0.99 / +15.44 (one run's spike; p50 runs 11.83/12.10/11.78) |
| cam_bl_back 13:00 (colonist in frame) | 7.47 / 9.86 | 8.42 / 10.25 | +0.95 / +0.39 |
| cam_hill 20:30 | 15.62 / 16.49 | 16.03 / 17.01 | +0.41 / +0.52 |
| cam_avenue 20:30 | 15.82 / 16.80 | 15.83 / 17.05 | +0.01 / +0.25 |
| cam_gate 20:30 | 10.92 / 11.90 | 12.15 / 13.04 | +1.23 / +1.14 |
| cam_bl_back 20:30 | 16.66 / 17.61 | 18.40 / 19.46 | +1.74 / +1.85 |

Run-to-run p50 spread within an arm was 0.05-0.35 ms, so where the colonist is on screen (gate, bl_back) the worst-case
loadout costs about 1-1.7 ms; views without him are within noise to +0.4 ms. Not split by cause (skinning of the two
24k/7k pieces vs ten 4k-triangle modules with their own 2048 texture sets vs shadows). The starting kit (field backpack,
belt, three modules) was not measured on its own.

### Looked at (native, `capture_back_loadout/run/*.png`, sheets in `capture_back_loadout/sheets/`)

Every still of the final run (firing line, facing east, 13:00 and 20:30; riding review rigs at 3.4 m and 40 degrees, the
body about 70 % of the frame by the rig geometry, not measured on the image), the walk and run sheets on the spawn avenue
(in partial shade) and the first-person frame. Earlier runs (`-firingline`, `-road`) were discarded for camera placement:
the yaw command turns only the camera, so the rigs landed behind boards or barrels.

- All four packs sit on the back at a believable scale, over the shirt (bare fits) and over the vest and carrier (armoured
  fits); straps run over the shoulders without visible gaps or cuts at this distance; the procedural straps read as plain
  webbing. Packs and modules hold their place in walk and run; no pack-into-body or module-into-pack showed in these frames.
- Fix-round art: the ruck's lid pouch sits on the lid; the slim scabbard hangs down the ruck's left side to about mid-thigh,
  angled out from the leg in the three-quarter view; the frame and patrol packs' procedural straps look like the others.
- Belt: reads as a belt at the trouser line; holster on the right hip and pouches on the left.
- Night (20:30): packs readable, no shading oddities.
- First person looking down: no body, pack or pouch in view (the modules follow the shadow-only switch); the shadow on the
  ground carries the pack and pouches.

### Open defects

- Holster: the hanging right hand rests over and in front of the holster in every standing frame; a ragged, spiky dark
  silhouette sticks out at the holster's top edge (frayed geometry or flaps from the Rodin source), clear in the
  three-quarter close-ups. The pistol is never shown in the holster (no holstered-pistol model).
- Packs over armour stand a few centimetres off the vest/carrier in side views (by design of the armoured fit); the
  bare fits worn over nothing look tighter.
- Assault ruck: the scabbard flares away from the thigh in three-quarter views; the ruck's body intersection numbers
  in the Blender check (rifle-hold and aim clips) were not looked at with a weapon raised: no capture had a weapon drawn.
- Metallic: maps kept as Rodin made them (ruck 26 % of texels above 0.5, frame pack 15 %, utility pouch 10 %, holster 8 %,
  belt 7 %, others 0-2 %); no chrome look was seen in these frames, but no close-up in hard light was taken.
- Not checked: LOD1 in view (every capture is at LOD0 distance), the inventory's character preview with the gear, aim and
  fire poses with packs, Carl's eye. Frame cost +1-1.7 ms with the colonist in frame (worst case).
- Rollback (`--steps rollback`) not exercised.
