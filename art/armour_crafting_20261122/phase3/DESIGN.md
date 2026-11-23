# Phase 3: "Nothing Off the Shelf", the Field Vest by hand (design)

22 November 2026. **Spec only: nothing is built, run or recorded.** Grounded in the checkout at `b76b08e7` with phase 0,
phase 1 and phase 2 (uncommitted, `phase2/DESIGN.md`) applied. `file:line` points at that tree; *inferred* marks what was
read from data or names but not traced in code.

## 0. Decisions made here (Carl delegated them)

| Question | Decision | Why |
|---|---|---|
| Job length | 9 stages, about 100 actions, **12-15 min** for someone who has done Steady Hands | Steady Hands is 213 actions over 8 stages (`art/steady_hands_bench_20261120/data/steps.json`) and plays in 15-20 min; the plan's Flagship band is 12-15 |
| Tutorial | None. Torr's lines are the only guidance, with `line` used only where the input is new (the roller) | Studio plan decision 1: Steady Hands teaches every verb |
| Where the job runs | A second bench object under the Repairs room root, `ArmourBench`, its own `AssemblyBench` with `stationId = station_armour_bench` | phase 2 risk note: one recipe per bench, `AssemblyHost` finds a bench by recipe (*phase2/DESIGN.md*) |
| How it opens | Torr's dialogue action `fabricator` with `NpcAgent.workbench` = the armour bench marker (`GameSession.cs:174`), not an E prompt | Phase 1 risk 2: Torr's talk range covers the bench front |
| Proof target | The vest on a post at the range, hit by the player's own shots | PLAN.md 5.1 stage 6 |
| Rough vest | Cracks one plate at the proof; a 1-2 min Service job (one alloy plate) replaces it; it then passes as Rough | PLAN.md 5.1 |
| Art route | Blender, separable parts, from the fixed `TS_FieldVest.glb` outline; no Meshy auto-split | Studio plan decision 3 |

## 1. Art

### 1.1 Families

Two new families under `art/armour_crafting_20261122/phase3/`, following CONTRACT.md section A exactly
(`art/steady_hands_bench_20261120/CONTRACT.md`): Blender 5.2, `build.py`/`check.py`, `export/<family>.glb`,
`parts.json`, `stats.json`, `check.json`, copied to `Assets/AthenHill/Art/Bench/<Family>/` when `check.json` passes.

- `vest`: the Field Vest as bench parts, exported **assembled** (CONTRACT.md "A family GLB is exported assembled"), seated
  pose = rest pose, lying on its back on the bench.
- `armourfix`: Torr's bench fixtures and tools.

Things that are cut are modelled as the finished pieces lying together as the uncut whole, each its own node, with the
cut line as a path (CONTRACT.md, Materials and textures).

### 1.2 Outline source and the normals trap

- Outline: `Assets/AthenHill/Art/Armour/TutorialSet/TS_FieldVest.glb`, sha256 `0d4802fd...` (13,995 tris, 54 joints,
  `art/field_vest_fix_20261122/README.md` "Files"). Take the **worn** shape in the fitted pose as the reference for
  plate curvature and strap lengths only. The bench parts are rebuilt as separate solids, not cut from this mesh.
- **Trap:** `fit_torso.py` inverse-skins a fitted piece into the rest pose and folds triangles (vest 512); normals computed
  on the folded rest mesh give dark dents (README "Causes"). Rule: bench parts are rigid and never skinned, so they are
  not affected; but **the worn vest that results from this job is still `TS_FieldVest.glb`**, and any later re-fit of it
  must compute normals in the fitted pose (`art/field_vest_fix_20261122/fix_normals.py`) and never `fit_all.sh vest`
  alone (README "Rebuild").
- The worn vest does not change shape in phase 3. Quality and the proof dent are shown on it by material (1.5).

### 1.3 `vest` parts (target LOD0 under 20k tris; seen at 0.3-0.6 m)

| id | kind | parent / held_by | marks, paths, zones, params | item |
|---|---|---|---|---|
| `vest.pattern` | part, paper | `fixtures.mat` (Torr's cutting mat) | path `outline` (the plate shape, 24 pts) | |
| `vest.stock_a`, `vest.stock_b`, `vest.stock_c` | part, steel, medium | loose | zone `ring` (the tap test area); mark `tap` | `salvaged_chest_plate` |
| `vest.blank_front`, `vest.blank_back` | part, steel | inside `vest.stock_a` / `_b` as the uncut whole | path `cut` (along the pattern line); zone `burr` (edge wipe) | |
| `vest.offcut_*` | part, steel | the stock sheet | | |
| `vest.plate_front`, `vest.plate_back` | part, steel | the blanks, once cut; `armourfix.roller` while shaped | params `curve` (0 flat to 1 curved, AnyMachine rig, continuous); marks `hole_01`..`hole_08` (rivet holes), `punch_01`..`_08` | |
| `vest.backing_front`, `vest.backing_back` | part, canvas | the plates | seat `clear`; zone `smooth` (pressing the backing flat) | `chest_rig_harness` (one per side) |
| `vest.rivet_01`..`_16` | fastener, steel, tiny | `vest.plate_*` + `vest.backing_*` | fastener `{ "bit": "set", "holds": [plate, backing] }`; mark `head` | `rivet_stock` x4 per the recipe |
| `vest.harness` | part, canvas | `vest.plate_front` | paths `strap_l`, `strap_r` (through the slots, 20 pts each) | `chest_rig_harness` |
| `vest.webbing_l`, `vest.webbing_r` | part, canvas | `vest.plate_back` + `vest.harness` | path `stitch` (16 pts); param `tension` (0-1) | `strap_webbing` x4 |
| `vest.buckle_l`, `vest.buckle_r` | part, steel | the webbing | seat `clear`, symmetry 1 | |
| `vest.whole` | part (the finished vest, one node over the others) | `armourfix.stand` | marks `strap_l_snug`, `strap_r_snug` | `field_vest` |

The two alloy plates of the recipe (`recipe_field_vest` inputs, `WardCrafting.asset`) are the plates' `stock_c` (the
pressed alloy of `alloy_plate`): kept as the inner backing of the front plate, one part `vest.liner_plate`, seated with
four of the rivets. *Inferred*: the recipe's harness count (2) maps to the harness plus one backing; the data patch
(section 4) lists the exact item per part through `parts.json` `item`.

### 1.4 `armourfix` fixtures and tools (target 45k tris total)

| id | kind | use | maps to `StationRoles` (`Scripts/Assembly/AssemblyBench.cs`, phase 2) |
|---|---|---|---|
| `armourfix.clamp` (frame, two jaws) | fixture + param `jaw` | holds a plate or the vest | `holder` |
| `armourfix.clamp_swivel`, `armourfix.clamp_base` | fixture | turns the work to face the eye | `holderSwivel`, `holderBase` |
| `armourfix.roller` | fixture + param `crank` (continuous) | shapes the plate | new: a Turn action with `drive: vest.plate_*.curve` |
| `armourfix.forge` | fixture + param `heat` (0-1) | heat to colour | Window hold on `heat` |
| `armourfix.quench` | fixture | quench | Seat target `armourfix.quench/dip` |
| `armourfix.stake` | fixture | backs the rivet head | Window strike target |
| `armourfix.toolboard` | fixture (tool store) | scribe, snips, file, punch, drill, rivet set, awl, hammer, tongs | `toolStore`, `toolPrefix = "armourfix."` |
| `armourfix.mat` | fixture | cutting mat, parts mat | `workSurface` |
| `armourfix.stand` | fixture | the fitting form (the one in the room, rebuilt as bench art) | test board: `testBoard = "armourfix.stand/"` |
| `armourfix.scribe`, `.snips`, `.file`, `.punch`, `.drill`, `.rivetset`, `.awl`, `.hammer`, `.tongs` | tool | each with `__tip`, `tool.tags` (`tool:scribe` ...) | `axisTool = "armourfix.awl"` (*any tool with a long axis works*) |
| `armourfix.schematic_*` | params | the stage card on the board | `schematic = "armourfix.schematic"` |

The real room's bench (phase 1, `repairs/repairs_interior.py`) stays the scenery. `ArmourBench` sits on it, aligned to
the record's `bench` box (`repairs.json` interior), and the bench object's cameras use the room's light layer 7.

### 1.5 What the player sees afterwards

- Rough, Standard and Fine look different on the worn vest by **material variant**, not mesh: Rough has proud rivets and
  a raw edge, Fine a filed edge and flush rivets. Three material assets on `TS_FieldVest.glb`'s one slot, chosen by
  `CharacterModel.EquippedQuality("armour_chest")` (phase 2). *New code*: `PlayerArmourVisuals` gains an optional
  material per quality (it toggles models today, `Scripts/PlayerArmourVisuals.cs:33-41`).
- **The proof dent**: a decal (URP `DecalProjector`) child of the vest model, three small impact marks on the front
  plate, shown once the order flag `vest_proved` is set. *New*.

## 2. The job (`assembly_field_vest`)

Shape: as `steps.json` (`id`, `craftRecipeId: recipe_field_vest`, `modItemId: field_vest`, `weaponId: ""`, `quality`,
`byproducts`, `stages[].steps[].actions[]`), verbs only from `AssemblyVerbKind { Seat, Turn, Path, Window, Wipe, Point,
Flick }` (`Scripts/Assembly/AssemblyRecipe.cs:8`). `weaponId` empty is what phase 2 makes legal
(`CraftingModel.MakesWeaponMod`). Quality rules as Steady Hands: rough 0.55, fine 0.85, faultPenalty 0.02, maxPenalty
0.5. Byproducts: the offcuts as `scrap_alloy` x1.

| Stage | Steps (actions) | Verbs | Faults (penalty), recovery | Torr's line at the start |
|---|---|---|---|---|
| **v0 Lay out** | stock, pattern, harness, rivets onto the mat (6) | Seat | none | `bench_sort` |
| **v1 Sort** | tap each of the three plates (3), set the dead one aside (1) | Window strike, Seat | `keep_dead` (0.05): skipping it puts a hidden crack into the proof (sets flag `vest_crack`) | (same) |
| **v2 Cut** | lay the pattern (1), scribe (2 paths), snips along the line (2 paths), file both edges (2 wipes) | Seat, Path, Wipe | `wander` off the line (0.02 each), `burr` left (0.01) | `bench_cut` |
| **v3 Shape** | into the forge (1), hold to cherry (2 Window hold), tongs to the roller (1), crank to the curve (2 Turn stop), quench (2 Seat) | Seat, Window hold, Turn stop | `cold` (heat under the band: 0.04, the plate cracks, recovery `v3.reheat`), `burnt` (over: 0.03, softer plate) | `bench_heat`, `bench_roll` |
| **v4 Drill** | clamp a plate (1+Turn), punch 8 marks (Point), drill 8 (Window hold) per plate: 2 x 16 = 34 | Seat, Turn, Point, Window | `walk` (drill before punch: 0.02), `wander` hole | `bench_drill` |
| **v5 Back** | backing onto each plate (2 Seat), smooth flat (2 Wipe) | Seat, Wipe | `steel_shows` (unsmoothed corner: 0.02) | `bench_back` |
| **v6 Rivet** | 16 rivets: set (Seat), strike on the stake (Window strike); free order but cross pattern `after` | Seat, Window strike | `proud` (0.01, redo in place), `pucker` (round the circle instead of across: 0.03) | `bench_rivet` |
| **v7 Stitch** | harness through the slots (2 Path), webbing stitched (2 Path), buckles (2 Seat) | Path, Seat | `loose` (path too fast: 0.02) | `bench_stitch` |
| **v8 Fit** | vest onto the stand (1), straps snug (2 Turn stop on `tension`), shake test (Flick) | Seat, Turn, Flick | `slack` (0.02, redo) | `torr_ready` then on Fine `bench_fine`, Rough `bench_rough` |

Total about 100 actions. Target 12-15 min; the bot (`AssemblyBot`) must finish it at Rough, Standard and Fine before the
player ever gets it (studio plan section 4, step 4).

**How it reads to a Steady Hands player.** Every action is a verb already learnt: the tap is the screw tap, the forge
and drill are the hold windows of the press and drill, the roller is the vise screw, the strike is the rivet strike,
the stitch is the lead route, the shake is the shake test. The only new input is the roller crank, which reads as the
vise handle; its action carries a `line` ("Crank the roller: the plate curves as it passes"). Torr's lines name *what*
to do in his voice; the action line on screen appears only for that one action.

Recovery steps (`AssemblyStepDef.recovery`, `replaces`, `Scripts/Assembly/AssemblyRecipe.cs:64-72`): `v3.reheat` (back into the forge),
`v4.redrill` (a wandered hole is plugged with a rivet and drilled beside it), `v6.reset` (a proud rivet is drilled out).

## 3. The proof

| Piece | Reuse | New |
|---|---|---|
| Firing line, shot counting, verdict | `FieldOrderProgress.NoteShot` (`Scripts/Orders/FieldOrderProgress.cs:50-95`, main body from `:73`), `AtFiringLine` (`:55`), `RangeArrival` (`Scripts/Orders/FieldOrders.cs:99`, Ossa's line on arrival), the order's `testFireAt`, `testFireRadius`, `testFireShots`, `testFire*Line` and voices (`Scripts/Orders/FieldOrderSet.cs:41-56`) | `NoteShot` and `RangeTest` only accept `FitMod` orders (`:53`, `:77`). Add a `FieldOrderGoal.ProveItem` (appended) whose test fire needs the item **on the post**, not fitted, and counts **hits on the post**, not group angle |
| The post | `RangeTarget` (`Scripts/Combat/RangeTarget.cs:7-19`: a `Health` with `Damaged` and knockdown) | `ProofPost`: a `Health` that never dies, at a spot beside Ossa's plates; shows the made vest (the `TS_FieldVest.glb` mesh as a static model with its quality material); counts `Damaged` events from the player's weapon |
| Pass | | 3 hits. Standard or Fine: pass, flag `vest_proved`, dent decal on. Rough, or `vest_crack` set: a plate cracks on hit 2 (VFX + Ossa's `proof_fail`), order moves to a Service step |
| Service repair | the bench (phase 2) | `assembly_field_vest_service`: strip one plate (rivets out: Turn/Window), seat a new plate from one `alloy_plate`, rivet (Window strike), back to the post. 1-2 min, the existing verbs only |
| Mark | | Ossa's `proof_pass`, flag `vest_proved`, item quality unchanged (a repaired Rough stays Rough) |

The vest must be carried to the post: the order's stage text says "Hang your vest on the post at the Warden range", and
E on the post moves it from the pack (it is not worn during the proof). The post gives it back on pass.

## 4. Data

### 4.1 Order

`order_nothing_off_the_shelf`, goal `ProveItem`, target `field_vest`, inserted **at index 1**, straight after
`order_steady_hands` (today index 1 is `order_kit_helmet`, `WardFieldOrders.asset`). Speaker Warden Ossa. Report to
`npc_torr`, report guidance `armoury`. `testFireAt` the post, `testFireShots` 3. Reward 15 credits (the order replaces
none). Start line: `armour_sent`.

The plan's later reorder (boots, then the kit, the Helm after Long Arm) is **phase 4**, but its save migration is built
now, because inserting at index 1 already moves every later order:

- `FieldOrderState` gains `string[] completed` (additive). `Capture` writes the ids of all orders before the index;
  `Restore` with `completed` present sets the index to the **first order not in `completed`**; without it (an old
  save), an id that resolves wins as today (`FieldOrderProgress.cs:187-200`), and every order before that id's position
  in the **new** list is recorded as completed **except the orders introduced after the save was made**
  (`FieldOrderSet.introduced`: `order_nothing_off_the_shelf`, 22 Nov 2026). (Review fix, 22 Nov: positions by old index
  were wrong, because the insert shifts them. A save on `order_keep_charge`, old index 7, would have marked the new
  vest order done and left `order_plate_carrier` undone, sending the player back to it.) An introduced order before the
  saved one starts as the current order, unless its item is already owned (a bought vest), when it completes at once
  with no reward. Saves with no id fall back to the old index on the old list, which is recorded in the patch. So a save on `order_kit_helmet` resumes on the vest order first, then the Helm, and no order is
  ever skipped or paid twice.
- `Completed(orderId)` (`:38`, today `Index > i`) reads the `completed` set.
- Saves past the vest order with a vest already worn (the 30-credit bought ones): the order completes at once on load
  when the player owns `field_vest`; they get the proof as optional (Ossa's line), and no reward twice.

### 4.2 Recipe, guidance, items

- `recipe_field_vest`: `stationId` `station_armour_bench`, `assembly: assembly_field_vest` (`CraftRecipe.assembly`,
  `Scripts/Crafting/CraftingCatalog.cs:42`), unlocked by `orderStart: order_nothing_off_the_shelf` instead of
  `acquireItem` (phase 0 tests pin the acquire unlocks: `RecipeChainTests.cs:113`, update with the reason).
- Inputs: phase 0's list in PLAN.md 6.1 (adds `strap_webbing` 4, `rivet_stock` 4).
- `FieldOrderSet.stationGuidance`: `{ station_armour_bench: "armoury_bench" }` and a `guidanceTargets` entry
  `armoury_bench` with label `TORR · REPAIRS` at the bench (`FieldOrders.cs` targets).
- Item `torr_holed_plate`: weightless quest item, `excludeFromTrade`, given at `torr_why`, removed at the proof.
- Torr's `workbench` = the armour bench marker, made live (phase 1 left it inert).

### 4.3 Lines to nodes and triggers

| Line (PLAN.md 7) | Where |
|---|---|
| `armour_sent` | Order start line (radio) |
| `mira_no_armour` | Mira dialogue node, choice "Do you sell armour?" (`requires` the vest order current) |
| `brann_redirect` | Brann dialogue node, same condition |
| `torr_first`, `torr_why`, `torr_why_not_sell`, `torr_brief` | Torr nodes: greeting while the order is current and not reported; choices "I want to buy armour." / "Show me." / "Not now." |
| `torr_missing`, `torr_ready` | Torr greeting during Gather / with everything carried |
| `bench_*` (sort, cut, heat, roll, drill, back, rivet, stitch, fault, fine, rough) | bench voice lines (`audio/lines.json` shape, CONTRACT.md C), played on Torr's voice source with a caption |
| `proof_send` | Torr, job finished |
| `proof_start`, `proof_pass`, `proof_fail` | the order's `testFireLine`, pass and fail lines (Ossa) |
| `proof_repair` | Torr, Service job start |
| `torr_proved` | Torr greeting after `vest_proved` |
| the rest (`boots_brief` ... `torr_return`) | phase 4 |

Torr's two old terminal-court nodes stay reachable through one choice; his three terminal barks are replaced by the
phase-1 INSTALL.md proposals once voiced.

## 5. Voice

- Torr: ElevenLabs voice **Chris** (`iP95p4xoKVk53GoZ742B`); Ossa: **Victoria** (`N8SmJJ4vvs5Mz9VaT6u5`); Mira and Brann
  their existing voices (`unity/tools/devui/npc_roster.json`; Brann is Callum per CONTRACT.md C).
- **Record first, the vest chapter: 26 lines**, from `armour_sent` through `torr_proved` in PLAN.md section 7 order
  (`armour_sent`, `mira_no_armour`, `brann_redirect`, `torr_first`, `torr_why`, `torr_why_not_sell`, `torr_brief`,
  `torr_missing`, `torr_ready`, the eleven `bench_*`, `proof_send`, `proof_start`, `proof_pass`, `proof_fail`,
  `proof_repair`, `torr_proved`). About 1,550 characters; the account had 2,497 on 22 Nov.
- One take each. **No retakes until the month-end credit reset** (TODO.md "Voice retakes"); list any line that needs one
  there by node id. Transcribe every take and compare with the text before binding (the NPC rebuild found "Tir" heard as
  "Tia").
- Generated with the existing tooling of the Linn pass (`art/linn_voice_20261120/linn_voice.py`, *inferred* reusable
  with another voice id), bound by the data script.

## 6. Order of work and checks

Each step ends green before the next. Unity steps go through the shared lock and guard; builds only when Carl's game is
closed (as `repairs/phase1.sh`).

1. **Data and code, no art**: `phase3/apply.py` (order, `ProveItem` goal, `completed` migration, recipe move,
   stationGuidance, items, dialogue nodes with text only), `ProofPost`, quality materials hook. Edit Mode tests:
   migration from saves on `order_steady_hands`, `order_kit_helmet`, `order_long_arm` and `#freeplay`; the vest order
   stages; proof pass/fail; worn quality material.
2. **Greybox job**: a `VestBenchStandIns.prefab` built by the Editor pass from boxes and cylinders with the ids and marks
   above (as `SteadyHandsBenchStandIns.prefab`), `assembly_field_vest.asset` generated from `phase3/data/steps.json`.
   `AssemblyBot` plays it at three qualities in Edit Mode; the sight check runs on it.
3. **Install the armour bench** in the Repairs room (scene write, under the lock): bench object, cameras, Torr's
   workbench live. Native: Torr's dialogue opens the bench; the whole job by mouse on stand-ins (`check_steady_hands_bench.py`
   generalised by recipe id, *inferred* small change); Steady Hands whole job unchanged (288/288).
4. **Art**: `vest` and `armourfix` families (Blender, CPU Cycles review renders, one Blender job at a time), review gate
   as CONTRACT.md. Then reinstall and the same native checks on real art.
5. **Proof at the range**: post installed beside Ossa's plates; native check: hang the vest, three shots, pass at
   Standard, fail and Service at Rough (forced through `dev.assembly` finish-with-quality).
6. **Voice**: 26 lines, transcript check, bind.
7. **Full regression**: Edit Mode, city loop, range primer, rifle quest, armoury, economy, A/B at hill/avenue/gate and
   inside the room against the phase 1 build.
8. **Stop: Carl plays from a new game to the proof mark.** Nothing in phase 4 starts before his verdict.

## 7. Risks and open questions

- **Hidden weapon assumptions** in `AssemblySession` and the HUD (the test-card steps, the vise clamp) only show with
  a real item job; step 2's bot run is where they surface (phase 2 "Not verified").
- **One bench object per recipe** means the Service repair is a third bench recipe on the same `ArmourBench`. If
  `AssemblyHost` cannot hold two recipes on one bench object (`AssemblyBench.recipe` is single, `Scripts/Assembly/AssemblyBench.cs:26`), the Service job needs
  its own bench object over the same fixtures. Decide in step 2 by reading `AssemblyHost.cs`.
- **Art time** is the largest cost: two families with a review gate, on one GPU shared with other sessions.
- **The post at the range** must not break the range primer (`check_checkpoint.py`, 10 checks) or Ossa's plates.
- **Voice budget**: 1,550 of 2,497 characters, one take each; a bad take waits for the reset.
- **Existing saves** with bought vests are honoured, as 4.1.
- For Carl, only one: none of the above needs a decision now. He judges the result at step 8.
