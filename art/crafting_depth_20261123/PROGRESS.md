# Crafting depth: progress

Append only. Plan: PLAN.md. Worktree `~/code/ao2-crafting`, branch `crafting-depth` (from playtest-fixes-b 7356b8836).
Nothing committed or pushed yet.

- 23 Nov: a survival session (food and water, `art/survival_20261123`) was editing `~/code/ao2` at the same time
  (CityCatalog, GameSession, CityHUD, save). This work moved to its own worktree so neither touches the other's files;
  the shared checkout was put back on playtest-fixes-b exactly as that session left it. Expect a merge of
  `GameSession.cs`, `CityHud.cs` and `CityCatalog.asset` later: re-run `data/apply_data.py` and
  `wiki/build_wiki.py` after merging instead of hand-merging the catalog.

## Phase 0: made goods are worth ten times their salvage (done, not played)
- `data/apply_data.py` (idempotent): 17 made items get tags `made`, `made:<kind>`, sellPrice = 10 x salvage value
  (counted down through refined inputs), tradeable. Table in `data/values.json`. Brann buys made:weapon, component,
  armour; Tamsin made:pack. Code: `ShopProfile.buysMade`, `MerchantStock.CanSell` (made goods only to their trader; Mira
  no longer takes them).
- KNOWN LOOPHOLE until saturation lands: Refined Alloy Plate costs 18 cr in parts at Mira's counter and sells for 50 to
  Brann; Bored Barrel 26 -> 70, Capacitor Cell 32 -> 80, Precision Barrel 20 -> 50. Next: per-trader saturation
  (PLAN section 4) and quality pricing (Rough x0.6, Fine x1.4), both need the sale history in the save.

## Phase 1: the Field Slate (done, not played)
- Runtime `Scripts/Slate/`: `SlateHtml` (HTML subset parser), `SlateArchive` (manifest, gates, search),
  `SlateAssistant` (offline Archivist; optional online via ATHEN_SLATE_API_KEY in the Editor or a development build,
  model claude-opus-5-5 at low effort, override ATHEN_SLATE_MODEL, only open pages are sent), `SlatePanel` (browser:
  address bar, back/forward/home, search, links as buttons, Ask panel). `CityState.Slate` (appended), L toggles it.
  Styles `Resources/Slate/Slate.uss`.
- Archive: `wiki/build_wiki.py` writes 128 pages (41 schematics, 73 parts, 9 places, 4 guides, index) and
  `Resources/Slate/index.json` from the catalog, crafting data, orders, `data/sources.json` (where each loot table drops)
  and `data/values.json`. Guides in `wiki/guides/`. Schematic pages are sealed until the recipe is known.
- Checks: compile_check runtime/editor/tests OK; `Tests/Editor/SlateTests.cs` written but NOT run (no Unity on this
  worktree: it has no Library). The same logic was run in a .NET harness (`~/.local/state/crafting-depth/harness`)
  against the generated archive: 128 pages, 1,432 links all resolve, search and offline answers read sensibly, sealed
  pages never go into an online request, refusal handled, made-goods sale rule holds.
- Not done: the Slate is open from the start (Brann's hand-over line is not written); L is not yet in the controls
  list; place pages are not gated by discovery (WorldMap site ids are derived from scene names); the online
  assistant has not made a real call (no key set); nobody has seen the window.

## Next
- Phase 2 (bench runtime: per-job kits on one station, schematic sheets on the backboard) and phase 3 (short jobs in
  greybox, starting with Alloy Plate, Wound Coil, Charge Cell Core, Bored Barrel, Capacitor Cell) need Unity. This
  worktree has no Library: either do them in `~/code/ao2` once the survival session is finished, or give the worktree
  its own Library (a full import). For a compile check here: `ln -s ~/code/ao2/unity/AthenHill/Library
  unity/AthenHill/Library`, run `python3 unity/tools/compile_check.py`, then remove the link (never open Unity on it).

## Phases 2-3 (first part): many jobs at Brann's bench, five short jobs on stand-ins (24 Nov, done, not played)
- **Mechanism** (reuses Torr's: one bench object per job, parts shown only while open). New `AssemblySession.covers`: a job
  bench laid over Brann's Steady Hands bench hides that bench's own parts while the job is open and shows them again after;
  `UpdateTable(want)` is the per-frame visibility rule (shared table, covered, parts-only-when-open), unchanged for a bench
  with none of these. Each job bench carries its own copy of the Steady Hands fixtures and tools (real art), its kit, and
  for the two pistol jobs the real pistol. The toolkit lies open on a job bench (no untie). Kit builder: stand-ins may be
  laid out in a real parent's own frame (`grey.in_parent_frame`: the muzzle nut on the pistol frame, the cell's end cap).
- **Choosing the job**: unchanged Fabricator window. A recipe with an `assembly` shows only Build by hand (no timed craft)
  while its bench is in the scene; keyboard focus goes to Build by hand as for the grip.
- **Data**: `jobs/make_jobs.py` (steps, layout, five stand-in families, caption lines, `--check`), `jobs/apply_assembly.py`
  (sets `assembly` on the five recipes; inputs and prices untouched). Editor pass `BrannJobsPass20261124` (greybox, recipes,
  audio, prefabs, selftest, install, verify, rollback); scene root **Brann bench jobs** (5 benches at the Steady Hands
  bench's pose, lit by the Salvage shop's InteriorLighting). Brann's lines are captions only (no voice takes).
- Jobs (main path, recoveries extra): Alloy Plate 4 stages/13 actions (flatten x3, flats into the press mould, pour, press,
  vent, open, quench; void -> repress); Wound Coil 4/8 (core, bobbin, spool, crank; snap -> splice; tin x2; probe; off);
  Charge Cell Core 5/14 (shell, 2 caps, coil, 4 joints, pour, lamp, cure, lamp away, probe; cold joint -> reflow); Bored
  Alloy Barrel 4/24 (blank in vise, snug, drill, crown, out; 2 scraps in mould, press, open, shroud on; pistol in vise,
  nut off, nut to dish, old barrel out, new barrel in, nut start/turn/torque; open vise, test card, holster; bind x2 -> clear);
  Salvaged Capacitor Cell 7/23 (pistol on mat, latch, cell out; 2 screws, cap off; desolder, bin; 2 caps in, 2 joints; cut,
  anvil, bend, shield on; cap on, 2 screws; probe, cell in, latch, holster; cold joint -> reflow).
- **Checks run**: Validate empty for all five; selftest 26/26 (each job Fine by mouse and by keyboard, Standard at 0.70,
  Rough at 0.15 after the first stage by hand, one recovery each, the cover check); vest selftest 11/11, Steady Hands
  selftest 17/17; install + verify clean; Edit Mode 824/825 (the known `APartHeldInPlace...` failure), incl. 7 new
  `BrannJobsTests`. Tests that crafted these recipes on the timer now say they use the timer route (`HandsOnAvailable`).
- **Not done / unverified**: nobody has played them, no native check, no frames looked at (stand-in placement on the real
  bench is unseen); Brann's tutor (BenchTutor) also binds to a short job's first build at his station (generic verb hints);
  the pistol jobs show the pistol with its old grip as found; Carl's 24 Nov playtest moves the Bored Alloy Barrel to a new
  fabrication bench (next entry).

## The fabrication bench and the Bored Alloy Barrel on it (24 Nov, Carl's playtest; done, not played)
- Carl: "Bore it true. a new bench that currently starts blank so we can add tools and machines as we need it ... you
  fabricate the alloy, then use the drill press to bore it, maybe a lathe to round it? not super complex ... but immersive."
- **Where**: the Salvage room (Tool Exchange is not walk-in). `BrannJobsPass20261124 survey` (evidence `jobs/fab-survey.json`)
  found the west wall racked from the bay to the tool cart; the only clear run of wall is the rear wall between the
  compressor and the wheel/tyre. The bench stands there, back to the wall, facing the room (shop-local x 1.2, z -6.09), in
  front of the **closed** rear door (the door is modelled shut; say if that is wrong). Install checks the table and the
  standing space in front of it against colliders, drawn props, NPCs, walker routes and the space in front of Brann's bench
  (`fab-spots.json` keeps the refused west-wall spots and why); verify re-checks it.
- **What**: scene root **Fabrication bench**: a plain table (timber top, steel frame, BoxCollider), station
  `station_fabrication_bench` (E · Fabrication bench: the Fabricator window, or the job directly when the order is due),
  landmark `bench_fabrication`, lit as the Salvage interior; Field Notes say "at the fabrication bench in Salvage" (guidance
  key stays `fabricator`, same room). The table starts blank: the barrel job brings its machines as stand-ins, shown for
  good once there: bar mould, drill press, bench lathe, tool tray (pliers, file), scrap bin. A later job adds its own the
  same way (a job bench laid over it, `covers`, as at Brann's).
- **Job** (`assembly_barrel_bored_alloy`, now on this bench; the Brann version is gone): 4 stages, 22 actions. Fabricate the
  bar (plate and two scraps into the mould; close, fuse in the band, open); bore it on the drill press (bar into the vise,
  wind it shut, feed the bit steadily, wind it open; binding twice -> file the swarf, bore again); turn it on the lathe (bar
  into the chuck, tighten, three passes with the tool post, crown the muzzle, loosen); fit it (nut off, onto the tray, old
  barrel worked loose into the bin, new barrel in, nut start, turn, torque). No test card on this bench.
- **Checks**: selftest 26/26 (the barrel: Fine mouse 22 actions, Fine keyboard, Standard, Rough, bind -> clear); install +
  verify clean; Edit Mode 825/826 (known failure only) incl. a new bot test of the barrel on this bench. Tests that crafted
  the barrel at Brann's station now use the recipe's own station; SalvageShopTests expects the third station.
- Other four jobs stay on Brann's bench: Alloy Plate is a press job he already has the press for, so the bar is fused on
  the new bench from the finished plate rather than moving the plate job.

## The Field Helmet at Torr's bench (24 Nov, lower priority after the five; done, not played)
- `assembly_field_helmet`, a combine-parts job like the vest, on its own bench object laid over Torr's vest bench
  (`covers`; scene root **Torr bench jobs**, at the vest bench's pose, `station_armour_bench`, parts only while open). The
  vest and its plate repair keep their shared table; with the helmet open both are off the table.
  `recipe_field_helmet` moves to Torr's station with its job (inputs unchanged); Field Notes use the armour bench's guidance.
- 5 stages, 19 actions: dome the crown (plate into the forge with the pliers, bellows to cherry [cold -> reheat], onto the
  stake, dome it with four mallet strikes, quench, out onto the mat); bend the brow band in the vise (clamp, snug, bend,
  open); rivet it (band on, two rivets set and struck); line and strap it (liner, two chin straps); hang it on the form.
  Stand-ins on Torr's real fixtures (forge, stake, quench, stand, tin); Torr's lines are captions only.
- Checks: selftest 31/31 over all six jobs (helmet: Fine mouse 19 actions, Fine keyboard, Standard, Rough at 0.05 after
  the dome by hand, cold -> reheat); vest selftest 11/11; Steady Hands selftest 17/17; `ArmourBenchInstall20261123 verify`
  passes (its session count now leaves out this programme's job roots: Editor/ArmourBenchInstall20261123.cs); Edit Mode
  826/827 (known failure only), incl. a bot test of the helmet covering the vest bench.
- Not done: nobody has played it; Torr's dialogue lines for the helmet order were not rewritten (the Warden Kit order still
  sends the player the way it did; the bench opens from Torr's fabricator choice when the order is current); the worn
  helmet does not change look by quality; stand-in positions on the real stake and stand are unseen.
