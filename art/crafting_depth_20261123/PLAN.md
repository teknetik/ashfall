# Crafting depth: every upgrade made by hand, the Field Slate wiki, parts that belong to places

Written 23 November 2026 from Carl's brief (below). Builds on the Steady Hands bench system
(`art/steady_hands_bench_20261120`), the armour benches (`art/armour_crafting_20261122/phase3`) and the opening-hour
pacing (`docs/plans/opening-hour-pacing.md`). Read [AGENTS.md](../../AGENTS.md) first.

Status words: **decided** (Carl), **default** (the lead's choice, cheap to change, Carl can overrule), **open**.

## 0. Carl's brief (23 Nov 2026)

> Make all upgrades like the pistol stabiliser. Not as long, even if it's just a couple of parts. You can't just
> select 2-3 parts from the inventory and say "make this", they have to be physically created. Even if they are not
> immediately useful to the player they 10x the value of the individual parts and are the core of how players make
> money. Using the existing parts and loot in game make some. We need an in-game HTML browser that has a wiki with the
> recipes. It even has AI help. This will be prelude to the Lattice wrist device. Crafting should be a complex mechanic
> of the game. Certain parts can be repeatably found in specific areas. We are close to expanding the game to a new
> area outside the Outer Berms.

## 1. What changes for the player

1. **No menu crafting for anything that is an upgrade or a part.** Every weapon mod, armour mod, pack mod and refined
   component is a bench job: the inputs go onto the bench and the player cuts, winds, solders, presses, seats and
   fastens them into the thing. Short jobs are 1 to 3 minutes, Mark I mods 3 to 6, Mark II mods 6 to 10. The Steady
   Hands grip stays the long showpiece. **decided** (brief)
2. **Making things is how you earn.** A hand-made part sells for about ten times what its salvage is worth, more for
   Fine work. Salvage sold raw stays cheap. **decided** (brief); numbers **default** (section 4)
3. **Places have parts.** Each site in the Berms (and each future area) has a short list of signature parts that keep
   coming back there and are rare or absent elsewhere. Players learn where to farm what. **decided** (brief); lists
   **default** (section 5)
4. **The Field Slate.** A handheld slate with a browser: Ward Archive pages for every schematic you hold (parts, where
   they are found, the bench, the steps, what it sells for), items, places and lore, plus an assistant you can ask in
   plain words. It is the first piece of the Lattice: when the wrist device arrives, the same pages and assistant move
   into it. **decided** (brief); form **default** (section 6)

## 2. Which recipes become bench jobs

The bench system needs, per job: a step table (`steps.json`, same schema as Steady Hands and the vest), the part
families on the bench (greybox from `parts.json` first, Blender art later through the same seam), and a layout.

| Group | Recipes | Bench | Job length | Status |
|---|---|---|---|---|
| Refined components | Alloy Plate, Wound Coil, Charge Cell Core | Brann | 1-3 min, 8-14 actions | default |
| Pistol Mark I | Bored Alloy Barrel, Salvaged Capacitor Cell (Stabilised Grip exists) | Brann | 3-6 min, 18-25 actions | default |
| Pistol Mark II | Gyro-Braced Grip, Lattice-Focused Barrel, Overclocked Cell | Brann | 6-10 min, 25-40 actions | default |
| Rifle | Precision Barrel, plus the new Sentinel Sight and Strut Stock | Brann | 4-8 min | default |
| Armour mods | Impact Liner, Thermal Liner, Extra Plate, plus new Ceramic Strike Face and Visor Insert | Torr's repair bench | 2-5 min | default |
| Pack mods | Side Pouches, Hip Belt, Nanoweave Pouch, Servo Lifter, plus new Harness Load Spine | Tamsin's soft-goods bench (Carl's 21 Nov idea), Torr's until it exists | 2-5 min | default |
| Breaking down Burn Zone salvage | the six `recipe_process_*` | Brann | 30-60 s, 3-6 actions | default |
| Consumables | bandage, medkit, trauma kit, rifle ammo | stay on the timer | n/a | **open**: restocking twenty rounds by hand every trip is a chore; Carl to decide |

Pieces already bought ready-made (`armour_leg_motor`, implants, packs from Field Supply) stay in the shops.

Rules every job keeps (from the Steady Hands programme): no auto-assemble; leaving keeps the job; quality Rough /
Standard / Fine from precision and faults; Brann (or Torr, Tamsin) may do the repetitive steps of a first build only;
the schematic pinned on the backboard and the parts mat guide the work, no checklist panel.

### Job sketches (actions use the existing verbs, fixtures and tools)

| Job | Stages and actions |
|---|---|
| Alloy Plate | flatten each scrap piece in the vise (Window strikes x3), lay them in the press mould (Seat x3), pour nanites to the line (Window), press to the band (Window hold), vent and quench (Seat) |
| Wound Coil | bobbin onto the crank (Seat), wind the filament (Turn; too fast snaps it), tin both tails (Window), probe it (Point) |
| Charge Cell Core | two capacitors into the shell (Seat x2), coil onto the post (Seat), four joints (Window x4), pot it with nanites (Window), cure (wait), probe (Point) |
| Bored Alloy Barrel | muzzle nut off (Turn), old barrel out (Seat), plate in the vise, drill the bore (Turn with pressure; pushing binds), crown the muzzle (Window file strokes), press the scrap into a shroud (Window), shroud on (Seat), barrel in, nut to torque (Turn, Window), test card (Point x3) |
| Salvaged Capacitor Cell | cell out (latch), two can screws (Turn), old capacitor desoldered (Window), new capacitors in (Seat x2), four joints, alloy shield cut and bent (Path, Window), can closed, probe, cell in |
| Gyro-Braced Grip | open the actuator (four screws, pry), lift the gyro out (Seat), cut and drill two plates (Path, Turn), gyro into the core, wire to the cell bus (strip, tin, solder, sleeve), plates on, torque, damper test (Flick), fit and test card |
| Sentinel Sight | strip the Sentinel's optic housing (Turn x3), clean the lens (Wipe), seat it with the cracked lens as the rear element (Seat), shim to true on the tester (Window), alloy mount cut and drilled, sight on the rail, zero it on the card |
| Ceramic Strike Face | trim the tile to the template (Path snips), back it with nanoweave (Seat, Path seam), rivet the corners (Window strikes x4), fit to the vest pocket (Seat) |

Full step tables are written per job in `jobs/<recipe>/steps.json` as each one is built.

## 3. Bench system changes

- **Many jobs on one bench.** Today one `AssemblyBench` object holds one recipe and Torr has two physical benches.
  Brann's bench will host about fifteen jobs, so each job becomes a kit prefab (its families laid out by its layout)
  that is spawned onto the station's fixed bench when the job opens and removed when it closes. Fixtures and tools
  stay in the scene. **default**
- **Choosing the job at the bench.** The schematics you hold hang on the bench's backboard as sheets; you take one
  down to start that job (the Slate can also send a schematic to the bench). No list window. **default**
- **Job file per recipe**, generated into `Data/Assembly/assembly_<recipe>.asset` by one install step for all jobs,
  validated by `AssemblyRecipeData.Validate` and played through by `AssemblyBot` in Edit Mode (Fine, Standard, Rough).

## 4. Money: what made things are worth

- **Value of a made part = 10 x the salvage value of everything that went into it**, counted down to raw salvage (a
  barrel made from an Alloy Plate counts the plate's scrap and nanites, not the plate's own made value), so chaining
  refined parts does not multiply value again and again. **default**
- **Quality**: Rough x0.6, Standard x1.0, Fine x1.4 of that value. **default**
- **Buyers**: Brann buys weapon mods and refined components, Torr armour mods, Tamsin pack mods. Mira buys none.
  **default**
- **Saturation**: each sale of the same item to the same trader takes 8 % off his next offer for it, recovering 8 %
  per in-game day, so one recipe cannot be farmed for ever. **default**
- Raw salvage prices do not change. Crafted mods today sell for 0 (`sellPrice: 0`); this fixes that.

## 5. Parts that belong to places

Each site gets **signature salvage**: a few nodes or droids whose drops are mostly that site's list, that come back
after a rest (about one in-game day for heaps, as encounters already respawn), and appear elsewhere rarely or never.
**default** lists, from the loot tables as they are:

| Place | Signature parts | Source |
|---|---|---|
| Gate road and range | scrap alloy, copper filament, micro capacitors | scrap drones, heaps |
| Machine depot | damaged servos, intact actuators, rivet stock | worker droids, Foreman |
| Relay knoll | rifle receivers, ceramic plates, harness frames | gunners, lancers |
| Post relay | sentinel optics, capacitor filament, visor lenses | Post Sentinel |
| Reaper den | reaper blades, tread struts, hardened slug cores | Scrap Reaper |
| Caravan route, scavenger camps | strap webbing, propellant, med dressings | strongboxes, camps |
| Cinderline (tier 2) | servo clusters, slag billets, cable bundles | burn-zone heaps |
| Bloomworks (tier 4) | nanite crust, fab cores, lattice shards, nanoweave | burn-zone heaps |
| New area beyond the Berms | its own list (three to five new parts) and the recipes that need them | when the area is designed |

Every new recipe in section 2 names at least one signature part, so each recipe points the player at a place. The
Slate shows the "Found at" list for every part, from these tables (generated, never typed by hand).

## 6. The Field Slate

- **What it is in the world**: a Warden-issue slate with a pre-Fall reference archive and a small offline assistant
  ("the Archivist"). Brann hands it over at the first bench visit and loads his schematics into it. The Lattice wrist
  device will later take over the same pages and assistant. Lore rules apply: the archive does not know why Tir is
  cut off. **default**
- **Key**: L opens and closes it (free today; J journal, M map, Tab pack). **default**
- **Browser**: address bar (`archive://ward/recipes/bored-alloy-barrel`), back, forward, home, search, links. Pages are
  real HTML files generated from the game data into `Resources/Slate/pages/` and drawn in UI Toolkit from a small HTML
  subset (headings, paragraphs, lists, tables, links, images, bold and italic). The same files open in a desktop
  browser, so they can also go on the promo site later.
- **What it shows**: only schematics the player holds, items they have seen, places they have found. Locked recipes
  show "No schematic on file" with a hint of who sells or where it drops.
- **Assistant**: "Ask the Archivist" answers from the pages. Offline it finds the matching pages and answers from them
  ("A Bored Alloy Barrel needs one Alloy Plate and two Scrap Alloy; plates come from Brann's press...").
  Online help is optional and off by default: with an API key set on the machine it sends the question and the
  matching pages (never the save file) to a Claude model and shows the answer, held to what the pages say. The key is
  never stored in the game or the repository. **default**

## 7. Phases

| Phase | Work | Exit evidence |
|---|---|---|
| 0 | Economy and data: made-part values, quality factors, buyers, saturation; signature tables; new items and recipes as data (not craftable until their job exists) | data patch re-runnable, Edit Mode tests on value maths and loot |
| 1 | The Field Slate: browser, page generator, offline assistant, optional online assistant, L key, hand-over line | Edit Mode tests on the HTML subset and search; native check of the browser later by Carl |
| 2 | Bench: per-job kits on one station, schematic sheets on the backboard, job files for every recipe | the grip and vest jobs still pass their bots; a short job plays at Brann's bench |
| 3 | Short jobs in greybox, in this order: Alloy Plate, Wound Coil, Charge Cell Core, Bored Barrel, Capacitor Cell, processing jobs, armour mods, pack mods, Mark II, rifle and new mods | each job's bot passes Fine, Standard and Rough |
| 4 | Art: real Blender families for each job's parts, replacing greybox through the seam | review renders, in-game bench frames |
| 5 | Signature salvage placed at the sites; respawn; Found-at in the Slate | loot tests; a site keeps giving its parts |
| 6 | New area beyond the Berms: its parts and recipes go through the same tables | separate design |

Per AGENTS.md (23 Nov): passes end at compile check, Edit Mode and verify; Carl runs native checks from a later build.
No ElevenLabs: new lines are caption-only.

## 8. Open questions for Carl

1. Consumables (meds, ammo): keep on the timer, or bench jobs too?
2. Pack mods: build Tamsin's soft-goods bench now, or put them on Torr's bench first?
3. Online assistant: which key should a player's game use (yours from 1Password for development builds only, or
   none and offline only)?
