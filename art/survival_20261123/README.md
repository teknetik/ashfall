# Survival: food and water (23 Nov 2026)

Carl: "Implement food and water for the survival element of the game. There is an NPC at the market, they sell food and
water. That's the current source until we fully implement."

The NPC is **Nadje**, the Karaveen produce and pottery trader at the caravan market by the West Gate (the market side).
This is a first slice: two meters, a handful of provisions and one trader. Cooking, farming, water collection, spoilage
and Ward rations are later work.

## What it does

- **Two meters, FOOD and WATER (0–100)**, on a thin row under NANO in the vitals panel (amber and blue; orange and an
  amber label when low, red when empty). A new game starts at 85 / 85.
- **Drain by play time**, not the day clock (the clock is often paused): water empties in 60 minutes of ordinary play,
  food in 90. Sprinting drains water ×1.6 and food ×1.25; outside the walls (the Berms' heat) water drains ×1.5.
  Nothing drains in menus, dialogue, shops, the bench job, photo mode or pause.
- **Sleep costs**: each hour slept at the home bunk takes 1.5 food and 2 water (a night to 06:30 costs about 15–25).
- **Effects** (gentle on purpose, nothing kills you yet):
  - at or below 25 (Hungry / Thirsty): health regenerates at half speed;
  - at 0 (Starving / Parched): no regeneration, health wears down (0.25/s starving, 0.5/s parched) to a floor of 15 %
    of maximum, and an empty water meter stops sprinting.
  - One notice each time a meter gets worse, naming where to buy food and water.
- **Going down** (Warden patrol drags you back): both meters are raised to at least 30.
- **Provisions are consumables** (`CityCatalog.consumables` gained `restoreFood` / `restoreWater`), used from the hotbar
  like medkits. Using one at a full meter is refused and spends nothing.
- **No carry mount needed** (agent's decision, Carl can overrule): the back-loadout rule says a hotbar item needs a
  pouch, and the mount labels `water` (canteen pouch) and `food` (ration pouch) exist, but no equipment provides them.
  Requiring them would make eating impossible, so food and water are exempt until a canteen/ration pouch exists
  (`CarryMountsTests` skips them; `SurvivalTests` asserts they stay mount-free).
- **Buying food or water that is on no hotbar slot puts it on the first free slot (3–0)**, and the purchase notice says
  which, so a new player can eat at once.

| Item | Food | Water | Price (buy / sell) | kg | Stack |
| --- | --- | --- | --- | --- | --- |
| Water Flask (existing; Mira and Nadje) | | 35 | 4 / 2 | 0.65 | — |
| Karaveen Water Jug | | 70 | 7 / 3 | 1.6 | 5 |
| Date-Well Dates | 15 | 3 | 2 / 1 | 0.2 | 20 |
| Karaveen Flatbread | 30 | | 4 / 1 | 0.3 | 10 |
| Caravan Trail Ration | 55 | | 8 / 3 | 0.5 | 10 |

- **Nadje's counter**: "Caravan market · Nadje · Food and water", supplies only (tag `provisions`), no parts or
  salvage. A new choice, "What have you got to eat and drink?", on her greeting, routes and letter-wait nodes (text
  only, no new voice lines). Mira keeps the Water Flask (the city visit asks for one) and excludes `provisions_only`;
  Tamsin sells none of it.
- **Save**: an additive `survival` field (still save version 4). Older saves load at 85 / 85.
- **Developer bridge**: `dev.survival.set` with `food` and/or `water` (0–100).

## Files

- `Scripts/Survival/SurvivalModel.cs` (rules, meters, effects; plain C#) and `PlayerSurvival.cs` (added to the
  GameSession object at start, like the journal and the map: **no scene change**).
- `GameSession` (UseItem, Rest, Trade → hotbar), `Health` (`RegenScale`, `Drain(amount, floor)`), `PlayerMotor`
  (`SprintBlocked`, `Sprinting`), `CombatHud` (the meters), `WardSaveData` / `WardSaveGame`, `DevBridgeCommands`.
- `UI/CityHUD.uxml` (`survival-row`), `UI/CityHUD.uss` (meter styles, four icon classes; `#identity` 236 → 257 px,
  small window 266 → 292 px).
- Data: `apply_data.py` (idempotent) patches `CityCatalog.asset` (items, consumable rows, the `survival` rules block),
  `npc_nadje.asset` and `npc_mira.asset`. Tuning lives in **CityCatalog → Survival** in the Inspector.
- Icons: `icons/make_icons.py` (gpt-image-2, the back-loadout icon style and pipeline; prompts and usage in
  `icons/prompts.json`) → `UI/Art/water-jug.png`, `dates.png`, `flatbread.png`, `trail-ration.png`.
- Tests: `Tests/Editor/SurvivalTests.cs` (new); `FieldSupplyTests.ConsumableDataMatchesTheCatalog` and
  `CarryMountsTests.EveryHotbarItemAndWeaponHasAMountThatSomethingProvides` updated for the drinkable flask and the
  mount exemption.

## Verification (23 Nov 2026, worktree `~/code/ao2-survival`)

- `compile_check.py`: runtime, Editor and tests OK.
- Edit Mode 797/798 (`unity/evidence/survival/20261123/editmode/editmode-2.*`); the one failure is the known
  `AssemblyBenchTests.APartHeldInPlaceWillNotComeAndShowsWhatHoldsIt`. Run 1 caught a real bug: JsonUtility fills a
  missing `survival` field with an empty record, so old saves would have loaded at 0/0; `SurvivalState.saved` fixes it.
- No player build and no native check (Carl runs native checks himself). The HUD row and icons have not been seen in
  the game.

## Switching it off

Untick **CityCatalog → Survival → Enabled**: no drain, no effects, the meters hide; the provisions stay on sale and
can still be used (they just fill nothing, so they are refused).

## Not done / open

- Nobody has played it. The rates are a first guess for Carl to judge in play.
- Nadje's counter is reached through her conversation; she walks a route, so she has to be found first.
- No world-map or compass marker for her stall; the hunger and thirst notices name the caravan market by the West Gate.
- Ward's own water (the ration taps behind Vanguard Hall, AQUIFER 3) is set dressing only: no free water yet.
