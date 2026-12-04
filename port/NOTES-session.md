# Unreal session core: notes, deviations and open issues

Area: the engine-free game logic under `unreal/Ashfall/Source/Ashfall/Game/` (except `AshfallNpc.*`), `Source/Ashfall/Save/`,
`Source/Ashfall/Tests/` (except the people agent's own test files). Started 1 December 2026.

## State / next steps

(kept current after every milestone)

**2 Dec 2026, 00:45.** Editor target builds with 0 warnings; `ue_test.sh Ashfall` **270/270**
(`runs/test-all-20261202T004308`): Character 22, CharacterModification 18, CarryMounts 8, Hotbar 3, ItemLocks 1, Lattice 7,
Crafting 103, Loot 12, Orders 37, Journal 3, Survival 4, Radio 2, Stash 1, Save 9, Session 4, plus the slice's 36.
The hub, save and subsystem rewiring are in and tested. **Next step for whoever continues:** the "Not done" list below,
starting with wiring `FAshfallCraftTimer::Update` to a Fabricator modal and the primer/combat hooks when those areas land.

Done:
- Character (worker): `AshfallCharacterCatalog`, `AshfallCharacterModel`, `AshfallCarryMounts`, `AshfallHotbarModel`,
  `AshfallItemLocks`, `AshfallLatticeModel`; 59 tests green.
- Crafting (worker): `AshfallCraftingCatalog`, `AshfallWeaponLoadout`, `AshfallIngredientAllocator`, `AshfallCraftingText`,
  `AshfallCraftTimer`, `AshfallCraftingModel` (+`AshfallCraftingAssembly.cpp`, `AshfallCraftingPin.cpp`), `AshfallLootBook`;
  112 tests green.
- Lead: `AshfallStashModel`, `AshfallSurvivalModel`, `AshfallRadioQueue` (+ `RadioTag`/`IsOrderTagStale`),
  `FAshfallCityCatalog` consumables/survival/destinations (`AshfallGameTypes.h`, loader), `Save/AshfallSaveFile`,
  `AshfallSessionCore` (the hub), `UAshfallSessionSubsystem` now owns one core. Tests: `Tests/AshfallSessionCoreTests.cpp`
  (7), `Tests/AshfallSessionHubTests.cpp` (14).
- Orders (worker, cut off by the 00:35 reboot before reporting; its files on disk compile and pass):
  `AshfallFieldOrderSet`, `AshfallFieldOrderProgress`, `AshfallFieldOrders` (engine-free driver with an `FHooks` struct for
  radio, notices, flags, loot, encounters, plates), `AshfallQuestJournal`; tests `Tests/AshfallOrdersTests.cpp` (37),
  `Tests/AshfallJournalTests.cpp` (3), `Tests/AshfallOrdersTestSupport.h`. Its list of untranslated Unity tests was not
  delivered; scene/prefab-bound order tests (range plates, encounters) are the likely gaps.

Not done (session layer), with rough size:
- World parts of GameSession: interaction (the character already finds IAshfallInteractable), the Lattice Jack grid and
  Field Lattice Terminals travel, wake points after rest/terminals (world positions), reset-to-gate (~400 lines with the
  world/people agents).
- Primer (BermsTutorial), PlayerCombat (health, nano, hasPistol, draw), expedition/burn zones, world map, vehicles, Pip:
  the hub has hooks (`FAshfallSessionHooks`, order `FHooks`) and passes their save sections through untouched.
- Assembly bench step graph (`AssemblyJob`, steps.json): data missing (see below); the model's ticket/staging is ported.
- Magazine shelf purchase (`GameSession.BuyMagazine`), Field Slate, Archivist: ~150 lines once the interface has a shelf.
- Main menu: none yet. The subsystem continues an existing save at start, else starts a new game
  (`--athen-new-game` forces a new one and keeps the old save as `.previous.json`).

## Porting conventions (all session-core files)

- One system per file pair `Game/Ashfall<System>.h/.cpp`; classes `FAshfall<CSharpName>` as plain C++ (no UObject in the
  logic). Data mirrored from ScriptableObjects may be plain structs or USTRUCTs; JSON field names are the C# field names.
- C# method names are kept (`Stat`, `Knows`, `TryApply`); C# get-only properties become const methods of the same name
  unless the existing ShopModel already chose `GetX()` (credits, purchases, sales). Out parameters are `OutX` references.
- **Item ids are `FName`** everywhere (as `FAshfallShopModel`); every other id (recipes, stats, slots, orders, flags, tags,
  terminal ids) is an `FString` compared case-sensitively, as C# strings. (The character model's own maps are
  case-insensitive; no shipped ids differ only by case.)
- C# events become `TMulticastDelegate<...>` members named as in C# (`Changed`).
- `Mathf.RoundToInt` / `Math.Round` round half to even: use `FMath::RoundHalfToEven`.
- The engine's `TestEqual` on `FString` ignores case: string assertions use `TestEqualSensitive`.
- Tests: names `Ashfall.<System>.<UnityTestName>`, flags `AshfallTests::Flags`; real-content tests read the runtime data via
  `AshfallTests::PortData(file)` (Content/Ashfall/Data/Json). Save tests write under `Saved/AshfallTests/<guid>`, never /tmp.

## Architecture

`FAshfallSessionCore` (plain C++, `Game/AshfallSessionCore.h`) owns the pack (`FAshfallShopModel`), character, crafting,
craft timer, loot, lattice, hotbar, item locks, locker, survival, field orders, journal and radio queue, plus the
city-visit checklist, story flags, notices/log and the save. `UAshfallSessionSubsystem` owns one core and keeps the
conversation and counter flow (unchanged public API), routes trades through the core (`AfterTrade`: flask/scrap
checklist, provisions onto the hotbar, locked items never sold), ticks it with an `FTSTicker` (survival drain only while no
window is open, radio clock, orders, journal every 0.25 s, autosave once per tick when dirty), saves on quit.
`GetCore()` exposes every model to the UI.

## Save (`Save/AshfallSaveFile.*`)

- WardSaveData v4 field names. Scalars typed (`version, savedUtc, build, credits, purchases, sales, items, bermsStep,
  hasPistol, stash, benchJob, unlockedTerminals, lastTerminalId, lockedItems`); every other section kept as raw JSON and
  converted by its model's `FromJson` (`crafting, loot, orders, city, character, hotbar, lattice, journal, survival`).
  Sections this build does not own (`map, expedition, yardMule, vehicles, pip`, anything unknown) are **passed through**
  to the next save unchanged.
- Atomic write (`<path>.tmp`, then rename), `.previous.json` on New Game, unreadable/newer saves moved aside as
  `.unreadable-<utc>.json` (never deleted), version > 4 or character version > 2 refused, autosave at most once per tick when
  dirty and only after the game started, save on quit. Folder: `--athen-save-dir`, else (non-shipping) `<qa dir>/save` under
  `--athen-qa`, else `Saved/SaveGames`; file `ward-save.json`.
- New format; Unity saves are not migrated. `build` is `"unreal"`.
- Deliberate: player position is not saved (as Unity). Without the world parts, Continue says "You wake in your container
  home." when leased and rested, but does not move the player (the world agent must apply wake points).

## Deviations and ambiguities

1. `UseItem` heals and recharges only through `FAshfallSessionHooks` (`Health`, `Heal`, `HasNanoWeapon`, `Recharge`); without
   combat a medkit says "You are not hurt." exactly as Unity does with no `PlayerCombat`.
2. `HasPistol` comes from the `HasNanoWeapon` hook when set, else from the primer step (Draw or later), which is what Unity's
   save restore enforces.
3. Lattice programs on the hotbar answer "Program unavailable." (combat runs them in Unity; not ported).
4. Survival health drain uses the `Heal` hook with a negative amount and Unity's floor rule (never below
   `max × healthFloor`, at least 1 point).
5. `dev.save` (alias of `dev.ui.save` with an optional `reason`), `dev.save.continue` and `dev.save.newGame` are new QA
   commands (no Unity equivalent: Unity QA restarted the player). `dev.credits.set` stays from the slice.
6. `EAshfallModal` gained `Inventory, Journal, Map, Stash, Rest, Fabricator, Assembly, Loot, MainMenu` (appended, existing
   values unchanged). Survival drains only in `None` (Unity: `CityState.Play`).
7. The C# CityState `Grid` (Lattice Jack) and `Settings`, `Credits`, `Slate`, `Lattice` are not modals yet.

## Data missing from port/data (for the world agent's exporter)

- `lattice_catalog.json` from `Resources/LatticeCatalog.asset`: `{"modules":[{id, label, description, chipItemId, kind
  ("Module"|"Program"), capability ("None"|"Minimap"|"ThreatAnalysis"|"LegacySignal"), capacityCost, tier, priority,
  starter, requiredModule, requiredDiscovery}]}`. The core loads it from the data folder when present (a hand-cut copy is
  `Tests/Fixtures/lattice_catalog.json`).
- `art/steady_hands_bench_20261120/data/steps.json` and `Data/Assembly/*.asset` (AssemblyRecipe): the bench step graph.

## Per-screen queries and events (for the interface agent)

All through `UAshfallSessionSubsystem::Get(this)`; `S` = subsystem, `C = S->GetCore()`. Every screen can bind
`S->OnChanged` (anything shown changed), `S->OnNotice(text, speaker)`, `S->OnModalChanged(prev, cur)`.

- **HUD**: `C.GetNotice()`, `C.RadioLine().Text()/Speaker()/Showing()`, `C.Survival()->Food()/Water()/FoodLevel()/
  WaterLevel()` (+ `FAshfallSurvivalModel::Word`), hotbar cells as below, `C.Orders()->Progress().Current()` and
  `C.Journal()->Tracked()` for the objective line, `C.CityObjective()`.
- **Inventory / pack**: `C.Shop().Carried()`, `Spec(id)`, `Quantity(id)`, `PackWeightKg()`; `C.Character()->CarryWeight()/
  CarryCapacity()/PackSlotsUsed()/PackSlotCapacity()/Overburdened()`; `C.Locks().IsLocked(id)`, `S->ToggleLock(id)`; hotbar
  strip `C.Quickbar()->Item(slot)/Program(slot)/SlotOf(id)/CanHold(id)`, `S->AssignHotbar(slot, id)`, reorder via
  `C.Quickbar()` move/swap (see `AshfallHotbarModel.h`), `C.Carry().HotbarReady(slot)`; consumables `C.Catalog().Consumable(id)`,
  `S->UseItem(id)`. Window: `S->TogglePersonalWindow(EAshfallModal::Inventory)`. Events: `C.Quickbar()->Changed`,
  `C.Locks().Changed`, `S->OnChanged`.
- **Equipment / implants**: `C.Character()->Data().Slots`, `Equipped(slot)`, `EquippedQuality(slot)`, `CanEquip/TryEquip`,
  `ModificationSockets(slot)`, `InstalledModification(slot, i)`, `CanInstallModification/TryInstallModification/
  TryRemoveModification`, `Meets(...)`, `IsOperating(slot, why)`; carry mounts `C.Carry().Mounts/WeaponReady(slot)`,
  `FAshfallCarryMounts::Needs(data, id)`. Event: `C.Character()->Changed`.
- **Stats**: `Level()`, `Experience()`, `AttributePoints()`, `SkillPoints()`, `BaseAttribute/TrainedSkill/Stat(id)`,
  `Breakdown(id)`, catalog `Attributes/Skills/DerivedStats`; spending points through the character model's train/raise calls.
- **Craft (fabricator)**: `C.Crafting()->KnownRecipes()`, `Recipe(id)`, `CanCraft(id, station, why)`, part progress and
  the pin (`SetPinnedRecipe`, `PinnedRecipe()`, `PartsFor`), `C.CraftTimer()->Craft(...)` / `CancelCraft()` with its
  `CraftFinished` and `Notice` events (the timer needs the subsystem to call `Update(now, atBench, repairState)` once the
  Fabricator modal is used; not wired yet), weapon slots `Loadout().Fitted(slot)`, `TryFit/TryRemove`, condition.
- **Journal**: `C.Journal()->Missions()`, `Tracked()`, `TrackedId()`, `Track(id)`; event `C.Journal()->Changed` (and
  `S->OnChanged` after each rebuild that changed something). Notes tab: `C.GetLog()` / `GetLogRevision()`.
- **Map markers**: tracked mission guidance from `C.Orders()` (guidance key per stage) and `C.Journal()->Tracked()`;
  `C.IsLeased()` for the Home place; `C.UnlockedTerminals`. The world map model itself is not ported (its save section is
  passed through).
- **Stash (locker)**: `S->OpenStash()` (refuses with a notice until leased), `C.Stash().Stored()/SlotsUsed()/
  GetSlotCapacity()/TakeableCount(pack, id)`, `S->MoveStash(id, n, bStore)`; close with `S->CloseModal()`. Event:
  `C.Stash().Changed`.
- **Rest (bunk)**: `S->OpenRest()`, `S->Rest(hour)` (hour < 0 = just get up; 6.5 and 18.5 as Unity's buttons); the
  hours slept use `UAshfallTimeSubsystem` (hooked in the subsystem's Initialize).
- **Merchant**: unchanged (`GetActiveShopProfile`, `FAshfallMerchantStock::Items(S->GetShop(), profile, bSelling)`,
  `TradeItem`, `SellAllSalvage`, `OnTradeFinished`), plus `C.Locks().IsLocked(id)` to mark locked rows (refused on sale).
- **Dialogue**: unchanged delegates; `lease_home` now pays through the core and stays on the node when refused.
