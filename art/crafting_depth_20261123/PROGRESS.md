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
