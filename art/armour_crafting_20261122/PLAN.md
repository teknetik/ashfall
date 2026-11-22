# Armour crafting: "Nothing Off the Shelf"

22 November 2026. **Accepted by Carl at 14:30 (section 10); the state of each phase is in `PROGRESS.md`.** Read from the working tree at `d4922855`
plus that day's uncommitted work. It builds on `art/crafting_studio_20261121/PLAN.md` and replaces the design in
`art/armour_mission_20261003/README.md` once accepted.

Carl: "Start work on the armour crafting. We will need to open one of the shops for it. New noc or reuse one. Lines.
Quest. Items. Armour is like 20 credits in the store which is far too cheap. Getting it should be an achievement plan
for now"

## 1. The plan in short

- **Shop:** open **Repairs** on the north avenue as a walk-in armoury.
- **NPC:** reuse **Torr**, the fixer, as the armourer.
- **Rule:** no shop sells armour, at any price. You make it, then you prove it.
- **Quest:** your first vest is a 12 to 15 minute bench job. Then you hang it on the Warden range and shoot it. The dent
  stays on the vest for good.
- **Progression:** every later piece is a 4 to 8 minute job, gated by where its parts are found. The plate carrier
  becomes a wreck you rebuild. The full set earns a Warden mark.

## 2. What is wrong today

| # | Finding | Evidence | Fixed in |
|---|---|---|---|
| 1 | Boots cost 20 and the vest 30. A new player has 40 after the range primer (25 + 15). | `CityCatalog`, `BermsTutorial.rewardCredits` | Phase 0 |
| 2 | Both can be crafted, but selling the parts pays for the finished item: 34 against a price of 20 for boots, 28 against 30 for the vest. Crafting them is pointless. | recipe inputs x `sellPrice` | 0 |
| 3 | Armour upgrades are sold too. An Ablative Chest Plate is +8 armour for 14 credits. A bought vest with two has 28 armour, more than the Warden Plate Carrier's 24. | `armour_mod` items, two plate sockets | 0 |
| 4 | **The player can become immune.** Absorption is flat with no floor. The full set takes 0 from drone bolts, and 0 from gunners with two plates and six liners. | `PlayerCombat.ComputePhysicalDamage` | 0 |
| 5 | **The first kit order is out of order.** Since 22 Nov the Helm needs a visor and a shell casing. The visor comes only from lancers (40 a hit on a bare player with 100 health), sentinels (level 3) or a locked cipher crate. It is still the order straight after Steady Hands. | `art/berms_progression_20261122`, order index 1 | 0, then 3 |
| 6 | The best chest piece is free: the caravan strongbox always drops a finished carrier, so its recipe never matters. | `loot_caravan_strongbox` | 4 |
| 7 | Vest and boots have no quest. The four kit orders are timer crafts of 15 to 25 seconds at Brann's. | `WardFieldOrders`, `craftSeconds` | 3, 4 |
| 8 | Making armour well means nothing: quality exists only for weapon mods, and the `armourcraft` skill is used by no recipe. | `CraftingModel.Assembly`, `WardCrafting` | 2, 3 |

## 3. Shop

| Candidate | For | Against | Verdict |
|---|---|---|---|
| **Repairs** (18.1, 9) | 3.4 m roller-shutter bay (the way Salvage was opened), forge flue, gas rack and cart already outside, beside Mira and opposite the market | needs an interior | **Use it** |
| Thread + Hide (18.1, 18) | right for straps and liners | narrow glazed door and a display alcove where the room would go; says tailor, not plate | Later, for soft goods |
| Salvage | already walk-in | Brann's bench is the weapon bench; a second job there hides the new content | No |
| Field Supply | Tamsin already sells the armour magazine | packs and medicine; no forge | No |

**Repairs interior** (same masonry kit, portal test and interior light layer as Salvage):

- Shutter up. The armour bench faces the bay, so the forge glow reads from the avenue.
- Forge and quench tank under the existing flue, a plate roller, a strap table with clamp frame.
- A fitting stand that shows **the pieces you have made**, with empty pegs for the ones you have not. This is the
  progress screen, in the world.
- A wall of holed plates, each chalked with what went through it. No names, no new history.
- The sign stays REPAIRS, with a hand-painted PLATE board under it. Map id and scene ids stay.

## 4. NPC: reuse Torr

- Torr is already "Local fixer" in a tool vest, was rebuilt on 22 Nov, has a voice (Chris), and has only two dialogue
  nodes and no job in the game.
- A new NPC needs a sheet, model, rig, face and voice. The last pass left about $0.55 of its fal budget and 422 Meshy
  credits, so a new one means new spend.
- Mira, Brann and Tamsin have counters. Ossa gives the orders and should stay the judge, not the maker.

Moving Torr from the terminal court (9, -12) has a cost: the greeting and slab lines are rewritten, and the city-loop,
voice and north-avenue QA scripts that walk to Torr need the new position. `npc_torr`, the prefab and its GUIDs stay.

Character: dry, exact, unimpressed by money. Torr has repaired too much armour that came back without its owner.
Brann says what salvage can become; Torr says whether it will keep you alive.

## 5. Quest

### 5.1 First piece: "Nothing Off the Shelf" (after Steady Hands)

| Stage | Player does | Teaches | Done when |
|---|---|---|---|
| 1. Sent | Ossa radios; walk to Repairs | where armour comes from | talked to Torr |
| 2. Shown | Torr hands over a holed plate to inspect | why backing and rivets matter | inspected |
| 3. Scavenge | 3 salvaged plates, 2 harnesses, webbing, rivets from Band 1 | Band 1 routes, unarmoured | all parts carried |
| 4. Press | press 2 alloy plates | refining | 2 plates |
| 5. Build | 12 to 15 minute hands-on job (5.2) | shaping, riveting, stitching | vest made, quality recorded |
| 6. Prove | hang it on the post at Ossa's range; three shots from the firing line | trust in what you built | it holds |
| 7. Marked | Ossa punches the proof mark; put it on | the mark | worn |

A Rough vest fails the proof: one plate cracks. Replacing it is a 1 to 2 minute Service job for one alloy plate, then
it passes as Rough. Nobody loses the vest or repeats the long job.

### 5.2 The vest bench job

It uses the seven existing verbs and needs no new one.

| Step | Action | Verbs | A fault costs |
|---|---|---|---|
| Sort | tap each plate; reject the one that rings dead | Point, Flick | hidden crack, found at proof |
| Cut | scribe from the pattern, cut, file the edge | Path, Wipe | edge chafes: lower quality |
| Shape | heat to colour, roll to the curve, quench | Window, Turn | too cold cracks, too hot softens |
| Drill | punch and drill the holes | Point, Window | wandered hole |
| Back | seat the backing so no steel shows behind | Seat, Wipe | lower quality |
| Rivet | set in a cross pattern, flush | Seat, Window | proud rivet, can be redone |
| Stitch | harness and webbing through the slots | Path | loose strap |
| Fit | on the stand: straps snug, shake test | Turn, Flick | redo the strap |

### 5.3 Order chain

| # | Order | Parts from | Job | New or changed |
|---|---|---|---|---|
| 0 | Steady Hands | depot | flagship | unchanged |
| 1 | **Nothing Off the Shelf** (vest) | Band 1 | flagship, 12-15 min | new |
| 2 | **On Your Feet** (boots) | Band 1 heaps and wrecks | standard | new |
| 3 | Warden Kit: Bracers | Band 1 | standard | moves to Torr |
| 4 | Warden Kit: Gloves | Band 1 | standard | moves to Torr |
| 5 | Warden Kit: Leg Plates | Bands 1-2 | standard | moves to Torr |
| 6 | Long Arm | relay knoll | as now | start line changes |
| 7 | Warden Kit: Helm | lancers, sentinels | standard, visor seating | **moved after the rifle** |
| 8 | Plate Carrier | caravan, then Band 2 | flagship-lite, 8-10 min | recover, then rebuild |
| 9 | **Warden Marked** | all six slots crafted and proved | ceremony at Ossa's post | new |
| 10+ | Keep the Charge, Bore It True, Foreman, Mark II | as now | as now | unchanged |

Target for the whole set: 3 to 4 hours of play across several runs. That is a target to tune, not a measurement.

## 6. Items

### 6.1 Armour

Stats stay as they are. Every piece is made at `station_armour_bench` and cannot be bought or sold.

| Item | Armour | Recipe (changes in bold) | Buy now | Buy after |
|---|---|---|---|---|
| `field_vest` | 12, +8 % resist | salvaged_chest_plate 3, chest_rig_harness 2, alloy_plate 2, **strap_webbing 4, rivet_stock 4** | 30 | none |
| `field_boots` | 3 | tread_strut 2, reinforced_sole 2, alloy_plate 1, strap_webbing 2, **rivet_stock 2** | 20 | none |
| `field_armguards` | 4 | alloy_plate 2, strap_webbing 2, rivet_stock 2, **padded_liner 1** | none | none |
| `field_gloves` | 2 | strap_webbing 2, padded_liner 1, rivet_stock 1, copper_filament 2 | none | none |
| `field_leggings` | 6 | alloy_plate 3, padded_liner 2, strap_webbing 3, rivet_stock 3 | none | none |
| `field_helmet` | 4 | alloy_plate 2, padded_liner 1, strap_webbing 2, rivet_stock 2, armoured_shell_casing 1, optic_visor_lens 1 | none | none |
| `warden_plate_carrier` | 24, +12 % resist | **warden_carrier_wrecked 1**, ceramic_ballistic_plate 3, nanoweave_backing 2, rig_harness_frame 1, alloy_plate 2 | free drop | none |

### 6.2 New items

| New id | Name | Kind | Description the player reads |
|---|---|---|---|
| `warden_carrier_wrecked` | Wrecked Warden Carrier | unique, from the strongbox | A Warden carrier with both plates shattered and the yoke torn through. The proof mark is still legible. |
| `torr_holed_plate` | Holed Plate | quest, weightless | Torr's lesson. A neat hole in the front, a fist-sized one in the back. |
| `warden_proof_mark` | Warden Proof Mark | key, full set | A punched steel tag. The Wardens give it for kit you built and stood behind. |

No new materials: the nine armour parts added on 22 Nov and the three from October are enough.

### 6.3 Upgrades

| Item | Now | After |
|---|---|---|
| `armour_extra_plate` | 14 | craft only, schematic after the vest is proved |
| `armour_impact_liner` | 18 | craft only, schematic after the boots |
| `armour_thermal_liner` | 16 | craft only, schematic after the boots |
| `armour_leg_motor` | 20 | Torr only, after Leg Plates, 120 |
| `armour_ankle_stabiliser` | 15 | Torr only, after the boots, 90 |
| `armour_grip_damper` | 19 | Torr only, after the gloves, 90 |

The last three have no recipe, so they stay purchases. All order rewards plus the primer come to 240 credits in the
whole game today, so 90 to 120 is a real choice that needs salvage runs behind it. `mag_ward_armourer` stays at 22 but
teaches its recipes only once those orders are done.

### 6.4 Why not just raise the price?

Any price becomes a scrap-selling grind that skips the bench, the quest and the Berms. If Carl still wants a store
route, sell only a **replacement of a piece already proved**, at 10x today's price (boots 200, vest 300).

### 6.5 Quality and the damage floor

- Rough, Standard and Fine give -10 %, 0 and +10 % on that piece's armour. Fine also shows a cleaner finish.
- Recrafting replaces the piece only if it is better. `armourcraft` gains from each job and widens the timing windows.
- **Floor:** a hit always does at least 25 % of its damage, the rule droid armour already uses (`armourMinFraction`).

Bolt damage taken at 100 health and starting Endurance 10 (+2 % resist), today and with the floor:

| Loadout | Drone 8 | Gunner 17 | Sentinel 24 | Lancer 30 |
|---|---|---|---|---|
| Bare | 10.6 | 22.5 | 31.8 | 39.7 |
| Vest | 4.8 | 12.9 | 19.2 | 24.6 |
| Full set with carrier, today | 0.0 | 6.0 | 12.0 | 17.2 |
| Full set with carrier, floor | 2.0 | 6.0 | 12.0 | 17.2 |
| Plus two plates and six liners, today | 0.0 | 0.0 | 3.1 | 6.8 |
| Plus two plates and six liners, floor | 2.0 | 4.2 | 6.0 | 7.5 |

## 7. Lines

First draft, ready to read aloud. Torr unless the speaker column says otherwise.

| Node | Speaker | Line |
|---|---|---|
| `armour_sent` | Ossa | That grip will do. Your chest won't. Go and see Torr at Repairs. Don't take credits. Torr won't want them. |
| `mira_no_armour` | Mira | Armour? Not from me. I sell things you can bring back if they don't work. |
| `brann_redirect` | Brann | I do guns. Plate is Torr's trade. I just sell Torr the rust. |
| `torr_first` | Torr | If you're here to buy armour, the door's behind you. If you're here to make it, shut up and pick up that plate. |
| `torr_why` | Torr | Turn it over. Small hole in, big hole out. Whoever wore that paid good credits for it. |
| `torr_why_not_sell` | Torr | I sold a vest once. It came back for repair. The buyer didn't. |
| `torr_brief` | Torr | Three plates off the machines. Two harnesses out of the wrecks. Webbing, rivets. And don't get shot fetching them. You've nothing on. |
| `torr_missing` | Torr | That's not a vest yet. That's shopping. |
| `torr_ready` | Torr | That'll do. Press two alloy plates, then wash your hands. Grease won't hold a stitch. |
| `bench_sort` | Torr | Tap each one. A good plate rings. A cracked one tells you too. |
| `bench_cut` | Torr | Follow the scribe. The file is for edges, not for apologies. |
| `bench_heat` | Torr | Wait for cherry. Not orange. Cherry. |
| `bench_roll` | Torr | Curve it to a body. Flat plate throws the shot into your chin. |
| `bench_drill` | Torr | Punch first, or the bit walks. |
| `bench_back` | Torr | No steel showing behind. The backing catches what the plate lets go. |
| `bench_rivet` | Torr | Across, then across. Go round in a circle and it puckers. |
| `bench_stitch` | Torr | Pull it till it creaks. Then once more. |
| `bench_fault` | Torr | I saw that. So will the bullet. Again. |
| `bench_fine` | Torr | Huh. I'd have worn that. |
| `bench_rough` | Torr | It's a vest. I'll say no more than that until it's been shot. |
| `proof_send` | Torr | Now hang it on Ossa's post and shoot it. If you won't, you've no business wearing it. |
| `proof_start` | Ossa | Your work, your gun. Three rounds, from the line. |
| `proof_pass` | Ossa | Three dents, no daylight. Hold still while I punch the mark. Leave the dents in. |
| `proof_fail` | Ossa | Daylight. Better here than out there. Take it back to Torr. |
| `proof_repair` | Torr | One plate, not the whole vest. Sit down. Everybody's first one cracks. |
| `torr_proved` | Torr | There's a peg on that stand with your vest's shape on it. There are five more. |
| `boots_brief` | Torr | Feet next. Struts from the heaps, soles from the wrecks. You can't run from a Reaper on a turned ankle. |
| `arms_brief` | Torr | Bracers. You'll put an arm up whether it's armoured or not. May as well be. |
| `hands_brief` | Torr | Gloves. Small job, fiddly job. Copper through the palm, or they slip. |
| `legs_brief` | Torr | Legs are the heavy one. You'll hate carrying it until the first time something swings low. |
| `helm_brief` | Torr | Helm last, now you've a rifle. The glass only comes off things that shoot back from a long way off. |
| `carrier_found` | Ossa | That carrier's finished. The mark isn't. Take it to Torr. |
| `carrier_brief` | Torr | Warden work. Ceramic, weave, a new yoke. I won't touch it. You will, and I'll watch. |
| `set_done` | Torr | Stand's empty. First time I've liked it that way. Go and show Ossa. |
| `warden_marked` | Ossa | Every piece built, every piece proved. That mark isn't sold in Ward, and now you know why. |
| `torr_return` | Torr | Still breathing. Good. What's bent? |

Choices for the first visit: "I want to buy armour." (`torr_why_not_sell`), "Show me." (`torr_why`), "Not now." (close).

PlayerCombat's radio warning, "Craft a Field Vest at Brann's bench", changes to Torr's bench in Phase 3.

## 8. Engine work this depends on

| Gap | Where | Work |
|---|---|---|
| The bench plays one recipe at one station | `AssemblySession.cs:82`, `AssemblyBench` | studio phases 1-2: station roles, job spawned at session start |
| Weapon id hard-coded, finish fits to a weapon | `AssemblyCraftLink.cs:41,92` | output target: weapon slot or plain item |
| No quality on equipment | `CharacterModel` | quality per piece, saved, applied to its armour |
| One guidance target for every craft | `FieldOrderProgress.GuidanceKey` returns "fabricator" | target from the recipe's station |
| Proof shots exist only for weapon mods | `NoteShot` requires `FitMod` | proof goal on `CraftItem`, post and dent decal |
| No condition on shop stock | `MerchantStock.CanBuy` | unlock by completed order |
| **Reordering breaks saves** | `Restore` finds the saved order id; `Completed` is `Index > i` | save completed ids. Without this, a save on Helm jumps past five orders when Helm moves to 7 |
| Existing owners | saves | keep the gear, count it as unproved Standard, allow a proof without a rebuild |
| Pinned tests | `WardenKitTests`, `FieldOrderTests`, `RecipeChainTests`, `SalvageShopTests`, `BermsProgressionDataTests` | update with each phase, never loosen |

## 9. Phases

| Phase | Work | Size | Accepted when |
|---|---|---|---|
| **0. Stop the bleeding** | vest, boots and the three craftable upgrades off Mira's shelf, the other three at 120/90/90; damage floor; Helm back to its October recipe until it moves | half a session, no art | no shop lists armour; nothing hits for 0; a new game can still craft vest and boots at Brann's |
| **1. Open Repairs** | interior, shutter, colliders, lights, move Torr, greybox bench | 1-2 sessions | walk in, talk, city loop passes, within 1 ms at the avenue camera |
| **2. Studio base** | studio phases 1-2 plus item output and equipment quality | 1-2 sessions | Steady Hands bot replay unchanged; a greybox second job runs at Repairs |
| **3. Vest, end to end** | separable vest in Blender (also cures the torn back), job, proof, lines, save migration | 2-3 sessions | Carl plays new game to proof mark and likes it. **Stop here for his verdict** |
| **4. The set** | generator and armour template, five pieces, carrier rebuild, Warden Marked | 3-4 sessions | bot finishes each job at three qualities; Carl plays the set |

Phase 0 stands alone. The motor, stabiliser and damper have no recipe, so they stay with Mira at the new prices
until Torr's counter opens.
Phase 2 edits `Scripts/Assembly/**`, which the studio plan parked until Steady Hands is accepted.

Before any install: the checkout has other sessions' uncommitted work in the same data assets and scene, so use
re-runnable data patches, take the Unity lock and do not build while Carl plays.

Spend: no new character. Blender for the armour and room. Voice is the only certain paid item (ElevenLabs had 2,497
credits left on 22 Nov). The 36 lines are 2,482 characters, so at one credit a character they fit once with no retakes.
Carl, 22 Nov: no top-up; credits reset at the end of the month. Record the vest chapter first; retakes and anything
that does not fit go on the list in `TODO.md`.

## 10. Decisions

Carl, 22 November: "Work it how you see fit. We have unlimited budget and creative ability. Nothing is impossible if
it makes the game good/better". The recommendations below are taken. Phase 2 no longer waits for Steady Hands to be
accepted; its bot replay is the guard. The Phase 3 playtest stop stays.

1. **Repairs and Torr?** Recommended: yes.
2. **No armour for sale at all?** Recommended: yes. Fallback is 6.4.
3. **Unpark the studio base (Phase 2)?** Recommended: yes once Steady Hands is accepted. Phases 0 and 1 need not wait.

## 11. Not checked

- Nothing was run in Unity or played. Findings come from saved data, code and scene text.
- Drop rates were read, not simulated with the new recipes. The session and play-time figures are estimates.
- Shared memory (Hindsight) was out of credit, so earlier decisions stored only there were not seen.
- Only the source renders of Repairs and Thread + Hide were looked at, not the game.
- Carl's current save is at Steady Hands with 40 credits and no armour worn, so the order change does not strand it.
