# character-data: data dictionary for items, weapons, armour, implants and the character

Mapped 24 Nov 2026 on worktree `ashfall-interface` (branch `claude/ashfall-interface`, head `bca667dff`). Read-only; nothing was run in Unity.

**Path shorthand.** `A/` = `unity/AthenHill/Assets/AthenHill/`. Every `file:line` below is in that tree unless it starts with another folder.

**Files read in full:** `A/Scripts/CharacterModel.cs`, `CharacterCatalog.cs`, `CityCatalog.cs`, `ShopModel.cs`, `Crafting/CraftingCatalog.cs`, `Crafting/CraftingModel.cs`, `Crafting/WeaponLoadout.cs`, `A/Resources/CharacterCatalog.asset`, the three tests. `A/Data/CityCatalog.asset` (136 items) and `A/Data/Crafting/WardCrafting.asset` (42 recipes, 20 loot tables) were parsed by script; their head, tail, weapons, modifiers, stations, labels and condition blocks were read directly. Followed out of scope only as far as needed: `ItemFacts.cs`, `ItemDetailsView.cs`, `InventoryView.cs`, `CarryMounts.cs`, `Survival/SurvivalModel.cs`, `Combat/WeaponBallistics.cs`, `Combat/BermsBallistics.cs`, `PlayerArmourVisuals.cs`, `PlayerGearVisuals.cs`, parts of `PackPanel.cs`, `PlayerCombat.cs`, `CharacterLoadoutPanel.cs`, `GameSession.cs`.

## 0. Where this brief was wrong or loose

| Brief said | What is there |
|---|---|
| "the crafting catalog asset under A/Data/Crafting" | It is `A/Data/Crafting/WardCrafting.asset` (type `CraftingCatalog`). `WardFieldOrders.asset` beside it is the order set, not a catalog. |
| "previewPrefab" on items | Items have no preview field. `previewPrefab` is on `CraftWeapon` only (`Scripts/Crafting/CraftingCatalog.cs:72`) and is **null for both weapons** in the asset (`Data/Crafting/WardCrafting.asset:20`, `:99`). The 3D weapon view works through two hard-coded fallbacks (`Scripts/PackPanel.cs:322-323`). |
| "magazine or charge" | There is no magazine and no reload anywhere. See 2.4. |
| "augmentation sockets" as data | Implant sockets are not authored: every implant slot always has exactly three, built in code (`Scripts/CharacterModel.cs:88-98`). |
| Concept images (credits 12,480, XP 1,240/2,000, KAR-7C, MAG 30, HR/O2/TEMP/RAD, stamina bar, ENERGY) | Mostly not in the data. Section 10 lists each concept element against what exists. |

## 1. Items

### 1.1 Where an item lives

One item id can have records in up to four catalogs. A screen that shows "an item" has to join them by id.

| Record | Class (file:line) | Asset | What it adds |
|---|---|---|---|
| Item | `ItemSpec` (`Scripts/CityCatalog.cs:7-22`) | `Data/CityCatalog.asset:16-2338`, 136 entries | Name, text, prices, tags, stack cap, rarity, icon, weight. **Every item has one.** |
| Consumable | `ConsumableSpec` (`Scripts/CityCatalog.cs:24-41`) | `Data/CityCatalog.asset:2339-2419`, 10 entries | What using it does. |
| Equipment | `CharacterEquipment` (`Scripts/CharacterCatalog.cs:59-82`) | `Resources/CharacterCatalog.asset:746-1530`, 28 entries | Slots it fits, sockets, modifiers, requirements, tier, carry mounts. |
| Component | `CharacterModification` (`Scripts/CharacterCatalog.cs:47-58`) | `Resources/CharacterCatalog.asset:1531-1830`, 27 entries | Armour/pack/belt components and implant augmentations. |
| Weapon | `CraftWeapon` (`Scripts/Crafting/CraftingCatalog.cs:68-80`) | `Data/Crafting/WardCrafting.asset:15-172`, 2 entries | Weapon stats, bounds, mod slots, wear. Linked by `itemId`. |
| Weapon mod | `CraftModifier` (`Scripts/Crafting/CraftingCatalog.cs:58-67`) | `Data/Crafting/WardCrafting.asset:173-333`, 7 entries | Slot, weapons it fits, stat effects. Linked by `itemId`. |
| Lattice chip | `LatticeModule.chipItemId` (`Scripts/LatticeCatalog.cs:12`) | `Resources/LatticeCatalog.asset` | 4 chip items teach a module or program (not in my scope; the item ids are in the table). |

The runtime pack is `ShopModel` (`Scripts/ShopModel.cs:6`), built from the catalog items in `GameSession.Start` (`Scripts/GameSession.cs:120`). It **clones** each `ItemSpec` (`Scripts/ShopModel.cs:17`); the clone copies every field except `identifyBy`. Read item facts with `session.Shop.Spec(id)` (`Scripts/ShopModel.cs:26`) or from `session.catalog.items`; both are in use (`Scripts/PackPanel.cs:367` uses the catalog array, `Scripts/ItemFacts.cs:32` the pack).

### 1.2 `ItemSpec` fields (every field)

| Field | Type | Meaning | Use in the asset |
|---|---|---|---|
| `id` | string | Stable id; save key | 136 unique |
| `name` | string | Display name | all set |
| `description` | string (TextArea) | Flavour and use text | all set (none empty) |
| `buyPrice` | int ≥ 0 | Counter list price. Which counter stocks an item is decided by tags and the shop profile, not by this field; `Trade` itself does not refuse a price of 0 (`Scripts/ShopModel.cs:124-137`) | 0 on 87 of 136 (salvage, made goods, rewards) |
| `sellPrice` | int ≥ 0 | What a counter pays | |
| `startingQuantity` | int ≥ 0 | In the pack on a new game | 3 items: `scrap_coil` 1, `targeting_implant_mk1` 1, `field_toolkit` 1 |
| `tags` | string[] | Free tags; categories, crafting inputs, shop stock, tools | every item has at least one |
| `maxStack` | int ≥ 0 | Stack cap; **0 = no cap** | 0 on 3 items (`water_flask`, `medkit`, `scrap_coil`); 1 on 59 |
| `excludeFromTrade` | bool | Cannot be bought or sold | 40 items |
| `rarity` | `ItemRarity` | Common 0 / Uncommon 1 / Rare 2 (`Scripts/CityCatalog.cs:6`) | 59 / 60 / 17 |
| `sellOnly` | bool | Counters buy it, never stock it | 11 items |
| `identifyBy` | string | NpcDefinition id of who identifies the salvage | **empty on all 136**; a test pins the servo's as empty (`Tests/Editor/OpeningPacingTests.cs:119`) |
| `icon` | string | A **USS class name** (e.g. `pistol-icon`), not an asset reference | all set; 67 distinct values |
| `partsPrice` | int ≥ 0 | "Buy parts" price; 0 = not stocked | 6 items: damaged servo 10, scrap alloy 4, nanite residue 3, copper filament 4, micro capacitor 12, cracked optic lens 14 |
| `weightKg` | float ≥ 0 | Mass of one unit | 0 on 5 items (the four magazines, `torr_holed_plate`) |

`HasTag(tag)` is the only helper (`Scripts/CityCatalog.cs:21`). The constructor rejects negative numbers and `startingQuantity > maxStack` (`Scripts/ShopModel.cs:18`).

There is **no** per-item field for: category, sub-type, quality, condition, durability, level requirement, slot size, 3D model, sort order, or "new" flag. One item id is one stack is one pack slot; the pack never holds two cells of the same id.

### 1.3 Categories and tags

There is no category enum. Three things act as categories today:

1. **Pack filter chips** (`Scripts/InventoryView.cs:17-24`): `all`, `supplies` (tag `consumable`), `salvage` (tag `salvage`), `refined` (tag `refined`), `mods` (tag `weapon_mod`, plus `augmentation` and `armour_mod` by a special case at `:14`). An item appears under every chip whose tag it carries; many items (armour, packs, implants, ammo, quest items, Berms parts) are under `all` only.
2. **Equipment sections** on `CharacterSlot.section` (`Resources/CharacterCatalog.asset:670-745`): `PRIMARY`, `SECONDARY`, `ARMOUR`, `IMPLANTS`, `STORAGE`.
3. **Recipe groups** `RecipeGroup` (`Scripts/Crafting/CraftingCatalog.cs:23`): Component, MarkI, MarkII, Weapon, WeaponMod, Armour, Gear, ArmourMod, with display names in `groupLabels` (`Data/Crafting/WardCrafting.asset:2914-2930`).

All tags in use, with item counts (parsed from the asset):

| Family | Tags (count) |
|---|---|
| Kind | `consumable` 10, `salvage` 14, `material` 18, `component` 10, `refined` 3, `weapon` 2, `weapon_mod` 7, `armour` 7, `armour_mod` 6, `implant` 10, `implant_mod` 4, `augmentation` 6, `storage`/`backpack`/`storage:backpack` 7 each, `pack_mod` 8, `carry` 9, `ammo` 3, `magazine` 4, `quest` 8, `tool` 1, `key` 1, `unique` 4 |
| Sub-kind | `weapon:primary` 1, `weapon:secondary` 1, `weapon_mod:grip` 2, `weapon_mod:barrel` 3, `weapon_mod:cell` 2, `armour:chest` 2, `armour:feet` 1 (the other four armour pieces have only `armour`), `implant:head` 3, `implant:eye` 2, `implant:arms` 1, `implant:wrist` 1, `ammo:rifle` 3, `mark:1` 3, `mark:2` 3, `rifle` 1 |
| Crafting input | `material:metal` 1, `material:conductive` 2, `material:armour` 12, `material:medical` 3, `material:ammo` 3, `component:servo` 1, `component:capacitor` 1, `component:optic` 2, `component:actuator` 1, `component:blade` 1, `component:optic_targeting` 1, `component:control` 1, `component:receiver` 1, `refined:alloy`/`:coil`/`:cell` 1 each, `nanite` 1, `nanite:tier1` 1, `salvage:droid` 2, `salvage:drone` 1, `lattice` 1, `nano` 2, `nano_tech` 3, `medical` 1 |
| Tier | `tier:1` 15, `tier:2` 16, `tier:3` 7 (salvage and Berms parts only; not the same thing as `ImplantTier`) |
| Made goods | `made` 17, `made:weapon` 7, `made:component` 3, `made:armour` 3, `made:pack` 4 |
| Shop stock | `field_supply` 36, `field_supply_only` 29, `provisions` 5, `provisions_only` 4 |
| Origin / process | `berms_part` 24, `burn_zone` 6, `contaminated` 1, `process:strip` 2, `process:smelt`/`:purge`/`:press`/`:open` 1 each, `nextlevel` 2, `berms` 1, `fabrication` 1 |
| Tool | `tool:screwdriver` 1 (the Field Toolkit) |

Player-facing names exist for only 11 tags, in `tagLabels` (`Data/Crafting/WardCrafting.asset:2891-2913`, read with `CraftingCatalog.TagName`, `Scripts/Crafting/CraftingCatalog.cs:145`): five ingredient tags and six tool tags. Every other tag has no label; do not print raw tags.

A category list such as the concept's (Primary, Secondary, Armour, Implants, Consumables, Materials, Mission, Misc) can be built truthfully from tags: `weapon:primary`, `weapon:secondary`, `armour`, `implant`, `consumable`, `material`, `quest`. It is new presentation logic, not existing data.

### 1.4 Rarity, condition, quality: what exists

| Property | Exists? | Where | Scope |
|---|---|---|---|
| **Rarity** | Yes, on every item | `ItemSpec.rarity`, 3 tiers (`Scripts/CityCatalog.cs:6`) | Per item id. Also gameplay: Rare parts are never sold as parts (`Scripts/ShopModel.cs:37`). Current colours: common `#e7ebdf`, uncommon `#9ad8ab`, rare `#e7a94a` (`UI/CityHUD.uss:603-605`; tile bars `:234-235`). |
| **Condition** | Weapons only | `WeaponLoadout.Durability`, `MaxDurability`, `Repairs` (`Scripts/Crafting/WeaponLoadout.cs:74-82`) | **Per weapon definition**, not per item instance. There are two weapons, so two condition records. Armour, packs, implants and items have none. |
| **Quality** | Rough / Standard / Fine (`Scripts/Crafting/AssemblyHost.cs:8`) | Fitted weapon mod: `WeaponLoadout.Quality(slot)` (`Scripts/Crafting/WeaponLoadout.cs:117`). Worn equipment: `CharacterModel.EquippedQuality(slot)` (`Scripts/CharacterModel.cs:41`). Carried: `CraftingModel.CarriedQuality(itemId,q)` (`Scripts/Crafting/CraftingModel.Assembly.cs:267-273`) | Only for things made by hand at a bench. Carried quality is a **count per item id** (so many Rough, so many Fine, the rest Standard), not a property of a cell. Timed crafts and bought goods are Standard. |
| Item level / tier | Partly | `CharacterEquipment.tier` is `ImplantTier` (Improvised, Civilian, Industrial, Corporate, Military, Experimental; `Scripts/CharacterCatalog.cs:6`) | Authored on all equipment, **shown only for implants** (`Scripts/ItemFacts.cs:74`). Packs carry tiers 1, 2 and 4 that no screen shows. |

Effects of quality: a mod's effect uses `CraftEffect.byQuality[q]` when it has three values, else `value × qualityScale` (default 0.75 / 1 / 1.25) (`Scripts/Crafting/WeaponLoadout.cs:165-176`); only `mod_grip_stabilised` has `byQuality` (`Data/Crafting/WardCrafting.asset:206-237`). Worn armour scales its `armour` modifier by `1 + armourQualityStep × (q − Standard)` (`Scripts/CharacterModel.cs:439-442`); `armourQualityStep` is not serialized in the asset, so it is the class default 0.1 (`Scripts/CharacterCatalog.cs:108`).

### 1.5 Weight, stack, value

- **Weight.** `ItemSpec.weightKg` is the one that counts: `CharacterModel.Weight(id)` reads `pack.Spec(id)?.weightKg` and falls back to the character catalog only when the pack has no such item (`Scripts/CharacterModel.cs:152`). `CharacterEquipment.weight` repeats the same numbers and is never reached for a real item.
- **Stack.** `maxStack` 0 = unlimited. `ShopModel.Room(id)` (`Scripts/ShopModel.cs:28-32`). A full stack refuses with reason code `stack_full` (`:88`).
- **Value.** Three prices: `buyPrice`, `sellPrice`, `partsPrice`. Who trades it is derived from tags and flags in `PackPanel.PriceLine` (`Scripts/PackPanel.cs:651-658`). Made goods sell at about ten times their salvage (data patch, not a field). There is no "value" total or value-per-kg anywhere; a screen can compute `sellPrice × quantity` truthfully.
- **Existing facts table.** `ItemFacts.For(id)` (`Scripts/ItemFacts.cs:51-128`) already returns rows in sections SLOT, STATS, CARRIES, REQUIRES, ITEM with a `bad` flag for unmet requirements, and is shared by the pack, locker, loot window and counters. One wart: a weapon mod's STATS rows print `percent` effects without a percent sign (`:78` tests for ops `mul`/`multiply`, which no data uses; real ops are `add` and `percent`), so the Bored Alloy Barrel reads "Damage +20" where the data means +20 %. The fabricator and the pack's fitted-mod line avoid this by comparing whole stat sets before and after (`WeaponLoadout.Preview`, then `CraftingText.StatChanges` at `Scripts/PackPanel.cs:643`) and formatting with the authored label, format and unit (`CraftingText.FormatStat` / `FormatDelta` / `Improves`, `Scripts/Crafting/CraftingText.cs:205-216`).

### 1.6 How the icon is referenced

`ItemSpec.icon` is the name of a USS class. The panel adds that class to a `VisualElement`; the class sets `background-image`. Fallback when empty is `pack-icon` (`Scripts/PackPanel.cs:842-848`, `Scripts/ItemDetailsView.cs:98-104`, `Scripts/CharacterLoadoutPanel.cs:530`).

- 61 classes are one line each in `UI/CityHUD.uss` (`:88-113`, `:568-597`, `:838-848`), each `url("Art/<name>.png")`.
- 6 classes (`equipment-helmet-icon`, `-vest-`, `-gloves-`, `-legs-`, `-boots-`, `-neural-`) are cells of the atlas `UI/EquipmentIcons.png`, cut by `background-size: 300% 200%` and `background-position` (`UI/EquipmentIcons.uss:3-19`). They need a square element; the file then re-states the size for every context it is used in (`:21-54`).
- `CityHud` keeps a set of every icon class so it can clear the old one before adding the new (`Scripts/CityHud.cs:24`, `:107`), and hands the set to each panel.

Consequence: **there is no item-to-texture lookup in C#.** Anything that is not a UI Toolkit element with these stylesheets loaded (a world-space mesh, a shader, a RenderTexture composite) cannot show an item icon without a new map from class name to texture. The class-to-file map is regular (`x-icon` → `Art/x.png`) except the six atlas cells.

Icons are shared heavily: 67 classes for 136 items. `equipment-neural-icon` serves 10 items (every Lattice core, three implants, four implant mods); `alloy-plate-icon` 8; `alloy-icon` 7; `servo-icon` 6; `sentinel-optic-icon` 6 (an implant and four chips among them); `control-core-icon` 5; `nanites-icon` 5. Two different items with one picture is normal, not a duplicate stack.

### 1.7 3D models and prefabs for items

No catalog field points at a model. What exists was found by code reference, by scene objects named after item ids, and by asset files whose name contains an item id.

| Code in table | Meaning | Source |
|---|---|---|
| H | A held/preview weapon or device model | Pistol: scene object `PlayerCombat.heldPistol` (`Scenes/AthenHill.unity:60435`), used as preview source at `Scripts/PackPanel.cs:323`. Rifle: `Resources/WeaponPreviews/FieldRifle.glb` (`Scripts/PackPanel.cs:322`). Wrist processor: `Resources/Lattice/WristProcessor.glb` (`Scripts/Combat/LatticeWristVisuals.cs:13`). |
| V | A mesh child on the pistol, named after the mod id, switched by `WeaponModVisuals` | All six pistol mods (`Scenes/AthenHill.unity`, component at about `:430020`). The rifle barrel mod has none. |
| W-armour | Skinned piece on the colonist, shown while equipped | `PlayerArmourVisuals.pieces` (`Scenes/AthenHill.unity:60921-60956`), 7 pieces. Rough/Fine materials are unset for all (`:60925` etc.). |
| W-gear | Skinned pack or belt on the colonist | `PlayerGearVisuals.pieces` (`Scenes/AthenHill.unity:61095-61169`): 4 packs and the belt. Sources `Art/BackLoadout/Packs/BL_<id>.glb`. |
| M | Module prefab `Prefabs/BackLoadout/BLM_<id>.prefab` | `PlayerGearVisuals.modules` (`Scenes/AthenHill.unity:61176-61190`), 7 modules |
| P | World piece prefab `Prefabs/BurnZones/Pieces/<id>.prefab` (+ `.glb` in `Art/BurnZones/Pieces`) | 11 salvage ids |
| - | Nothing found | No model for any consumable, implant, augmentation, chip, magazine, ammo, quest item, most materials, `rifle_sling`, `canvas_rucksack`, `porter_carrier`, `courier_cargo_rig`. |

The existing 3D inspection is `CharacterPreview` (`Scripts/CharacterPreview.cs:83` `SetWeapon`, `:123` `ShowCharacter`, `:42` `Texture`, `:209` `Drag`): it renders the colonist or a display-only weapon copy into a RenderTexture that the pack shows as a background image (`Scripts/PackPanel.cs:310-337`). Bench-job art for the eight hand-made items is under `Data/Assembly` (not mapped here).

### 1.8 All items

Columns: `line` = line of the `- id:` in `Data/CityCatalog.asset`. `R` = rarity (C/U/R). `icon class` is shown without the `-icon` suffix. Tags omit the trade and origin tags (`field_supply`, `field_supply_only`, `provisions_only`, `made`, `berms_part`, `material`, `backpack`, `storage:backpack`); the full list is in the asset. `stack` ∞ = no cap. Prices are buy / sell / parts. `3D` uses the codes in 1.7.

| line | id | name | R | icon class | tags (trade tags omitted) | stack | kg | buy/sell/parts | flags | 3D |
|---|---|---|---|---|---|---|---|---|---|---|
| 17 | `water_flask` | Water Flask | C | flask | consumable provisions | ∞ | 0.65 | 4/2/0 |  | - |
| 33 | `medkit` | Medkit | C | medkit | consumable | ∞ | 0.9 | 9/4/0 |  | - |
| 49 | `scrap_coil` | Scrap Coil | C | scrap | salvage material:conductive | ∞ | 0.8 | 2/1/0 | start1 | - |
| 65 | `droid_servo_damaged` | Damaged Servo | U | servo | salvage salvage:droid component component:servo tier:1 | 10 | 1.4 | 0/3/10 | sellOnly | P |
| 84 | `scavenger_pistol_broken` | Scavenger's Broken Pistol | U | pistol | quest | 1 | 0.9 | 0/0/0 | noTrade | - |
| 99 | `field_supply_crate` | Field Supply Crate | C | medkit | quest | 1 | 3 | 0/0/0 | noTrade | - |
| 114 | `ration_water_can` | Ration Water Cans | C | flask | quest | 2 | 2.5 | 0/0/0 | noTrade | - |
| 129 | `dock_manifest` | Node 07 Manifest Slate | C | magazine-freight | quest | 1 | 0.3 | 0/0/0 | noTrade | - |
| 144 | `karaveen_letter` | Karaveen Letter | U | magazine-armourer | quest | 1 | 0.05 | 0/0/0 | noTrade | - |
| 159 | `scavenger_notes` | Scavenger's Notebook | U | magazine-packcraft | quest | 1 | 0.2 | 0/0/0 | noTrade | - |
| 174 | `freight_pump_seals` | Freight Pump Seals | U | magazine-packcraft | quest | 1 | 0.3 | 0/0/0 | noTrade | - |
| 189 | `scrap_alloy` | Scrap Alloy | C | alloy | salvage material:metal tier:1 | 30 | 0.7 | 0/1/4 | sellOnly | P |
| 207 | `nanite_residue` | Nanite Residue | C | nanites | salvage nanite nanite:tier1 | 60 | 0.08 | 0/1/3 | sellOnly | P |
| 224 | `copper_filament` | Copper Filament | C | copper | salvage material:conductive tier:1 | 30 | 0.12 | 0/1/4 | sellOnly | P |
| 242 | `micro_capacitor` | Micro Capacitor | U | capacitor | salvage component component:capacitor tier:1 | 10 | 0.35 | 0/3/12 | sellOnly | P |
| 260 | `strap_webbing` | Strap Webbing | C | webbing | salvage material:armour tier:1 | 30 | 0.15 | 0/2/0 | sellOnly | - |
| 278 | `padded_liner` | Padded Liner | C | liner | salvage material:armour tier:1 | 20 | 0.3 | 0/3/0 | sellOnly | - |
| 296 | `rivet_stock` | Rivet Stock | C | rivets | salvage material:armour tier:1 | 30 | 0.2 | 0/2/0 | sellOnly | - |
| 314 | `grip_stabilised_pistol` | Stabilised Pistol Grip | U | grip-mk1 | weapon_mod weapon_mod:grip mark:1 made:weapon | 3 | 0.45 | 0/120/0 |  | V |
| 333 | `optic_lens_cracked` | Cracked Optic Lens | U | optic | salvage salvage:drone component component:optic tier:1 | 10 | 0.25 | 0/4/14 | sellOnly | - |
| 352 | `actuator_intact` | Intact Actuator | R | actuator | salvage salvage:droid component component:actuator tier:2 | 10 | 2.2 | 0/0/0 | noTrade | - |
| 371 | `lattice_shard` | Quantum Lattice Shard | R | shard | salvage lattice tier:2 | 10 | 0.18 | 0/0/0 | noTrade | - |
| 388 | `reaper_blade` | Reaper Blade | R | reaper-blade | component component:blade tier:3 nextlevel | 5 | 1.8 | 0/18/0 | noTrade sellOnly | - |
| 406 | `sentinel_optic` | Sentinel Optic | R | sentinel-optic | component component:optic_targeting tier:3 nextlevel | 5 | 0.6 | 0/20/0 | noTrade sellOnly | - |
| 424 | `foreman_control_core` | Foreman Control Core | R | control-core | salvage component component:control tier:2 unique | 1 | 0.75 | 0/0/0 | noTrade | - |
| 443 | `rifle_receiver` | Warden Rifle Receiver | R | receiver | salvage component component:receiver tier:2 unique | 1 | 1.6 | 0/0/0 | noTrade | - |
| 462 | `alloy_plate` | Refined Alloy Plate | C | alloy-plate | refined refined:alloy made:component | 20 | 1.3 | 0/50/0 |  | - |
| 480 | `wound_coil` | Wound Copper Coil | C | wound-coil | refined refined:coil made:component | 20 | 0.4 | 0/30/0 |  | - |
| 498 | `charge_cell_core` | Charge Cell Core | U | charge-core | refined refined:cell made:component | 10 | 0.55 | 0/120/0 |  | - |
| 516 | `barrel_bored_alloy` | Bored Alloy Barrel | U | barrel-mk1 | weapon_mod weapon_mod:barrel mark:1 made:weapon | 3 | 1.1 | 0/70/0 |  | V |
| 535 | `cell_salvaged_capacitor` | Salvaged Capacitor Cell | U | cell-mk1 | weapon_mod weapon_mod:cell mark:1 made:weapon | 3 | 0.8 | 0/80/0 |  | V |
| 554 | `grip_gyro_braced` | Gyro-Braced Grip | R | grip-mk2 | weapon_mod weapon_mod:grip mark:2 made:weapon | 3 | 0.6 | 0/250/0 |  | V |
| 573 | `barrel_lattice_focused` | Lattice-Focused Barrel | R | barrel-mk2 | weapon_mod weapon_mod:barrel mark:2 made:weapon | 3 | 1.35 | 0/350/0 |  | V |
| 592 | `cell_overclocked` | Overclocked Charge Cell | R | cell-mk2 | weapon_mod weapon_mod:cell mark:2 made:weapon | 3 | 1 | 0/390/0 |  | V |
| 611 | `scrap_pistol` | Scrap Pistol | C | pistol | weapon weapon:secondary | 1 | 2.4 | 0/0/0 | noTrade | H (scene heldPistol) |
| 627 | `field_rifle` | Field Rifle | U | rifle | weapon weapon:primary | 1 | 4.8 | 0/0/0 | noTrade | H (FieldRifle.glb) |
| 643 | `field_vest` | Field Vest | C | equipment-vest | armour armour:chest | 1 | 3.2 | 0/10/0 | noTrade | W-armour |
| 659 | `warden_plate_carrier` | Warden Plate Carrier | U | carrier | armour armour:chest | 1 | 5.5 | 0/0/0 | noTrade | W-armour |
| 675 | `field_boots` | Field Boots | C | equipment-boots | armour armour:feet | 1 | 1.5 | 0/7/0 | noTrade | W-armour |
| 691 | `targeting_implant_mk1` | Neural Targeting Implant Mk I | U | equipment-neural | implant implant:head | 1 | 0.15 | 40/13/0 | start1 | - |
| 707 | `optic_suite_mk1` | Warden Optic Suite Mk I | U | sentinel-optic | implant implant:eye | 1 | 0.12 | 65/22/0 |  | - |
| 724 | `targeting_implant_mk2` | Neural Targeting Implant Mk II | R | equipment-neural | implant implant:head | 1 | 0.17 | 0/0/0 | noTrade | - |
| 740 | `myofibre_implant` | Reinforced Myofibre Implant | U | equipment-neural | implant implant:arms | 1 | 0.3 | 48/16/0 |  | - |
| 756 | `field_backpack` | Field Backpack | C | pack | storage | 1 | 1.7 | 24/8/0 |  | W-gear |
| 774 | `rifle_precision_barrel` | Precision Rifle Barrel | U | barrel-mk1 | weapon_mod weapon_mod:barrel rifle made:weapon | 3 | 0.7 | 0/50/0 |  | - |
| 793 | `field_toolkit` | Field Toolkit | C | pack | tool fabrication tool:screwdriver | 1 | 1 | 0/0/0 | noTrade start1 | - |
| 810 | `aug_cognition` | Cognition Relay | U | capacitor | augmentation | 4 | 0.08 | 18/6/0 |  | - |
| 825 | `aug_sighting` | Sighting Co-processor | U | optic | augmentation | 4 | 0.1 | 22/8/0 |  | - |
| 840 | `aug_reflex` | Reflex Buffer | U | control-core | augmentation | 4 | 0.12 | 24/8/0 |  | - |
| 855 | `aug_capacitor` | Reserve Nanocell | U | charge-core | augmentation | 4 | 0.18 | 20/7/0 |  | - |
| 870 | `aug_recovery` | Recovery Regulator | U | nanites | augmentation | 4 | 0.1 | 16/5/0 |  | - |
| 885 | `aug_loadbearing` | Load-bearing Coupler | U | servo | augmentation | 4 | 0.2 | 28/10/0 |  | - |
| 900 | `armour_extra_plate` | Ablative Chest Plate | C | alloy-plate | armour_mod made:armour | 4 | 0.75 | 0/140/0 |  | - |
| 917 | `armour_impact_liner` | Impact Liner | C | alloy | armour_mod made:armour | 4 | 0.35 | 0/100/0 |  | - |
| 934 | `armour_thermal_liner` | Thermal Liner | C | pack | armour_mod made:armour | 4 | 0.25 | 0/100/0 |  | - |
| 951 | `armour_leg_motor` | Stride-assist Motor | C | actuator | armour_mod | 4 | 0.9 | 120/7/0 |  | - |
| 966 | `armour_ankle_stabiliser` | Ankle Stabiliser | C | servo | armour_mod | 4 | 0.4 | 90/5/0 |  | - |
| 981 | `armour_grip_damper` | Grip Damper | C | grip-mk1 | armour_mod | 4 | 0.15 | 90/6/0 |  | - |
| 996 | `field_helmet` | Field Helmet | C | equipment-helmet | armour | 1 | 1.2 | 0/11/0 | noTrade | W-armour |
| 1011 | `field_armguards` | Field Arm Guards | C | equipment-gloves | armour | 1 | 1.4 | 0/9/0 | noTrade | W-armour |
| 1026 | `field_gloves` | Field Gloves | C | equipment-gloves | armour | 1 | 0.5 | 0/6/0 | noTrade | W-armour |
| 1041 | `field_leggings` | Field Leg Armour | C | equipment-legs | armour | 1 | 2.6 | 0/13/0 | noTrade | W-armour |
| 1056 | `cardiac_implant` | Cardiac Regulator | U | capacitor | implant | 1 | 0.22 | 42/14/0 |  | - |
| 1071 | `stride_implant` | Stride Interface | U | servo | implant | 1 | 0.28 | 44/15/0 |  | - |
| 1086 | `dermal_implant` | Dermal Support Mesh | U | alloy | implant | 1 | 0.25 | 36/12/0 |  | - |
| 1101 | `canvas_rucksack` | Stitched Canvas Rucksack | C | rucksack | storage | 1 | 1.9 | 0/12/0 |  | - |
| 1120 | `frame_pack` | Karaveen Frame Pack | C | frame-pack | storage | 1 | 2.6 | 64/21/0 |  | W-gear |
| 1139 | `porter_carrier` | Porter's Load Carrier | U | load-carrier | storage | 1 | 3.1 | 0/36/0 |  | - |
| 1158 | `courier_cargo_rig` | Courier Cargo Rig | U | cargo-rig | storage | 1 | 3.4 | 0/53/0 |  | - |
| 1177 | `pack_side_pouches` | Side Pouch Pair | C | side-pouches | pack_mod made:pack | 4 | 0.35 | 0/60/0 |  | - |
| 1196 | `pack_hip_belt` | Padded Hip Belt | C | hip-belt | pack_mod made:pack | 4 | 0.4 | 0/90/0 |  | - |
| 1215 | `pack_nanoweave_pouch` | Nanoweave Expansion Pouch | U | nanoweave-pouch | pack_mod made:pack | 4 | 0.3 | 0/120/0 |  | - |
| 1234 | `pack_servo_lifter` | Servo Load Lifter | U | servo-lifter | pack_mod made:pack | 4 | 0.9 | 0/170/0 |  | - |
| 1253 | `trauma_kit` | Trauma Kit | U | trauma-kit | consumable | 10 | 1.2 | 20/7/0 |  | - |
| 1270 | `nano_cell` | Nano Recharge Cell | C | nano-cell | consumable nano | 20 | 0.25 | 6/2/0 |  | - |
| 1288 | `nano_surge_pack` | Nano Surge Pack | U | nano-surge | consumable nano | 10 | 0.45 | 14/5/0 |  | - |
| 1306 | `mag_packcraft_12` | Packcraft Quarterly · Issue 12 | C | magazine-packcraft | magazine | 1 | 0 | 18/0/0 |  | - |
| 1323 | `mag_karaveen_freight_3` | Karaveen Freight Notes · Vol. 3 | C | magazine-freight | magazine | 1 | 0 | 26/0/0 |  | - |
| 1340 | `mag_nanoweave_monthly` | Nanoweave Monthly · Load Tech | U | magazine-nanoweave | magazine | 1 | 0 | 40/0/0 |  | - |
| 1357 | `mag_ward_armourer` | Ward Armourer's Digest · Liners & Plates | C | magazine-armourer | magazine | 1 | 0 | 22/0/0 |  | - |
| 1374 | `salvaged_chest_plate` | Salvaged Ballistic Plate | U | alloy-plate | material:armour tier:1 | 10 | 1.1 | 0/6/0 |  | - |
| 1392 | `chest_rig_harness` | Reinforced Canvas Harness | U | webbing | material:armour tier:1 | 10 | 0.6 | 0/5/0 |  | - |
| 1410 | `ceramic_ballistic_plate` | Ballistic Ceramic Plate | U | alloy-plate | material:armour tier:2 | 10 | 1.2 | 0/10/0 |  | - |
| 1428 | `nanoweave_backing` | Nanoweave Backing | U | liner | material:armour tier:2 | 10 | 0.45 | 0/9/0 |  | - |
| 1446 | `rig_harness_frame` | Tensioned Plate Clasp | R | rivets | component material:armour tier:2 | 5 | 0.85 | 0/14/0 | noTrade | - |
| 1464 | `tread_strut` | Shock-Absorbing Tread Strut | U | servo | material:armour tier:2 | 10 | 0.7 | 0/8/0 |  | - |
| 1482 | `reinforced_sole` | Reinforced Sole Plate | U | alloy-plate | material:armour tier:2 | 10 | 0.65 | 0/7/0 |  | - |
| 1500 | `armoured_shell_casing` | Armoured Shell Casing | U | alloy-plate | material:armour tier:2 | 10 | 0.95 | 0/10/0 |  | - |
| 1518 | `optic_visor_lens` | Optic Visor Lens | U | optic | component component:optic material:armour tier:2 | 10 | 0.3 | 0/11/0 |  | - |
| 1537 | `berms_relay_key` | Warden Relay Key | R | control-core | key unique berms | 1 | 0.1 | 0/0/0 | noTrade | - |
| 1554 | `med_dressing` | Field Dressing | C | liner | material:medical tier:1 | 30 | 0.1 | 0/2/0 |  | - |
| 1572 | `med_biogel` | Biogel Ampoule | U | flask | material:medical tier:2 | 20 | 0.18 | 0/5/0 |  | - |
| 1590 | `med_nanosuture` | Nano-Suture Cartridge | R | nanites | material:medical tier:3 | 10 | 0.22 | 0/10/0 | noTrade | - |
| 1608 | `field_bandage` | Field Bandage | C | medkit | consumable medical | 20 | 0.2 | 4/2/0 |  | - |
| 1624 | `propellant_tin` | Propellant Tin | C | rivets | material:ammo tier:1 | 30 | 0.25 | 0/2/0 |  | - |
| 1642 | `hardened_slug_core` | Hardened Slug Core | U | alloy | material:ammo tier:2 | 30 | 0.3 | 0/4/0 |  | - |
| 1660 | `capacitor_filament` | Capacitor Filament | U | copper | material:ammo tier:2 | 30 | 0.15 | 0/5/0 |  | - |
| 1678 | `ammo_rifle_standard` | Standard Ballistic Slugs | C | alloy | ammo ammo:rifle | 120 | 0.02 | 0/1/0 |  | - |
| 1694 | `ammo_rifle_ap` | Armour-Piercing Rounds | U | alloy-plate | ammo ammo:rifle | 120 | 0.025 | 0/2/0 |  | - |
| 1710 | `ammo_rifle_emp` | Disruptor Shock Rounds | U | capacitor | ammo ammo:rifle | 120 | 0.025 | 0/3/0 |  | - |
| 1726 | `nano_dormant_matrix` | Dormant Nanite Matrix | R | nanites | nano_tech tier:3 | 5 | 0.35 | 0/45/0 | noTrade | - |
| 1743 | `nano_resonator_shard` | Quantum Resonator Shard | R | shard | nano_tech tier:3 | 5 | 0.28 | 0/50/0 | noTrade | - |
| 1760 | `nano_targeting_core` | Sandboxed Targeting Sub-Core | R | control-core | nano_tech tier:3 | 5 | 0.45 | 0/55/0 | noTrade | - |
| 1777 | `webbing_belt` | Webbing Belt | C | webbing-belt | carry | 1 | 0.5 | 12/4/0 |  | W-gear |
| 1793 | `belt_holster` | Belt Holster | C | belt-holster | carry | 1 | 0.25 | 8/3/0 |  | M |
| 1809 | `belt_med_pouch` | Belt Med Pouch | C | belt-med-pouch | carry | 1 | 0.15 | 6/2/0 |  | M |
| 1825 | `belt_cell_pouch` | Belt Cell Pouch | C | belt-cell-pouch | carry | 1 | 0.15 | 6/2/0 |  | M |
| 1841 | `rifle_sling` | Rifle Sling | C | rifle-sling | carry | 1 | 0.3 | 10/3/0 |  | - |
| 1857 | `molle_ifak_pouch` | IFAK Pouch | C | ifak-pouch | carry pack_mod | 1 | 0.3 | 16/5/0 |  | M |
| 1875 | `molle_mag_pouch` | Double Mag Pouch | C | mag-pouch | carry pack_mod | 1 | 0.3 | 14/5/0 |  | M |
| 1893 | `molle_utility_pouch` | Utility Pouch | C | utility-pouch | carry pack_mod | 1 | 0.25 | 12/4/0 |  | M |
| 1911 | `pack_rifle_scabbard` | Rifle Scabbard | U | rifle-scabbard | carry pack_mod | 1 | 0.6 | 0/8/0 |  | M |
| 1929 | `warden_patrol_pack` | Warden Patrol Pack | U | patrol-pack | storage | 1 | 2.9 | 120/40/0 |  | W-gear |
| 1948 | `warden_assault_ruck` | Warden Assault Ruck | U | assault-ruck | storage | 1 | 3.6 | 0/60/0 |  | W-gear |
| 1966 | `raw_servo_cluster` | Heat-seized Servo Cluster | U | servo | process:strip burn_zone tier:1 | 4 | 6 | 0/7/0 | noTrade | P |
| 1984 | `raw_slag_billet` | Slag Alloy Billet | C | alloy | process:smelt burn_zone tier:1 | 4 | 8 | 0/6/0 | noTrade | P |
| 2002 | `raw_cable_bundle` | Fire-stripped Cable | C | scrap | process:strip burn_zone tier:1 | 4 | 4.5 | 0/5/0 | noTrade | P |
| 2020 | `raw_nanite_crust` | Nanite Bloom Crust | U | nanites | process:purge burn_zone contaminated tier:2 | 8 | 1.2 | 0/5/0 | noTrade | P |
| 2039 | `raw_refractory_tile` | Refractory Fab Tile | U | alloy | process:press burn_zone tier:2 | 4 | 3.5 | 0/9/0 | noTrade | P |
| 2057 | `raw_fab_core` | Sealed Fab Core | R | control-core | process:open burn_zone tier:3 | 1 | 9 | 0/30/0 | noTrade | P |
| 2075 | `torr_holed_plate` | Holed Plate | C | alloy-plate | quest unique | 1 | 0 | 0/0/0 | noTrade | - |
| 2091 | `clay_water_jug` | Karaveen Water Jug | C | water-jug | consumable provisions | 5 | 1.6 | 7/3/0 |  | - |
| 2108 | `date_well_dates` | Date-Well Dates | C | dates | consumable provisions | 20 | 0.2 | 2/1/0 |  | - |
| 2125 | `karaveen_flatbread` | Karaveen Flatbread | C | flatbread | consumable provisions | 10 | 0.3 | 4/1/0 |  | - |
| 2142 | `trail_ration` | Caravan Trail Ration | C | trail-ration | consumable provisions | 10 | 0.5 | 8/3/0 |  | - |
| 2159 | `lattice_neural_link` | Karaveen Neural Link | C | equipment-neural | implant implant:head | 1 | 0.05 | 0/0/0 | noTrade | - |
| 2175 | `lattice_ocular_display` | Salvaged Ocular Display | C | equipment-neural | implant implant:eye | 1 | 0.05 | 0/0/0 | noTrade | - |
| 2191 | `lattice_wrist_processor` | Salvaged Lattice Processor | C | equipment-neural | implant implant:wrist | 1 | 0.05 | 0/0/0 | noTrade | H (WristProcessor.glb) |
| 2207 | `lattice_buffer` | Neural Buffer | U | equipment-neural | implant_mod | 1 | 0.05 | 34/11/0 |  | - |
| 2224 | `lattice_accelerator` | Processor Accelerator | U | equipment-neural | implant_mod | 1 | 0.05 | 40/13/0 |  | - |
| 2241 | `lattice_regulator` | Nano Regulator | U | equipment-neural | implant_mod | 1 | 0.05 | 38/12/0 |  | - |
| 2258 | `lattice_amplifier` | Signal Amplifier | U | equipment-neural | implant_mod | 1 | 0.05 | 42/14/0 |  | - |
| 2275 | `cartography_chip_mk1` | Cartography Mk I Chip | U | sentinel-optic |  | 1 | 0.05 | 16/5/0 |  | - |
| 2291 | `tactical_sensor_chip_mk2` | Tactical Sensor Mk II Chip | U | sentinel-optic |  | 1 | 0.05 | 54/18/0 |  | - |
| 2307 | `field_scan_chip` | Field Scan Ping Chip | U | sentinel-optic |  | 1 | 0.05 | 25/8/0 |  | - |
| 2323 | `nano_repair_chip` | Nano Repair Chip | U | sentinel-optic |  | 1 | 0.05 | 32/10/0 |  | - |

Which items also have an equipment, component, weapon or mod record is in sections 2 to 4.

Three items whose data looks stranded (reported, not judged): `porter_carrier` and `courier_cargo_rig` have equipment records and icons but `buyPrice` 0 and no recipe makes them; the recipes still named `recipe_porter_carrier` and `recipe_courier_cargo_rig` now make `warden_patrol_pack` and `warden_assault_ruck` (`Data/Crafting/WardCrafting.asset:952`, `:1060`). `canvas_rucksack` is made by `recipe_canvas_rucksack` (`:826`).

### 1.9 Consumables (`Data/CityCatalog.asset:2339-2419`)

| itemId | health | nano | overclock s / regen | food | water | hotbarLabel |
|---|---|---|---|---|---|---|
| `medkit` | 40 | | | | | Medkit |
| `trauma_kit` | 90 | | | | | Trauma |
| `field_bandage` | 30 | | | | | Bandage |
| `nano_cell` | | 100 | 15 / +0.5 | | | Nano |
| `nano_surge_pack` | | 100 | 40 / +1.0 | | | Surge |
| `water_flask` | | | | | 35 | Flask |
| `clay_water_jug` | | | | | 70 | Jug |
| `date_well_dates` | | | | 15 | 3 | Dates |
| `karaveen_flatbread` | | | | 30 | | Bread |
| `trail_ration` | | | | 55 | | Ration |

Health restored is multiplied by the character's `healingEfficiency` (`Scripts/GameSession.cs:334`, `:354`). One shared cooldown, `consumableCooldown` = 1 s (`Data/CityCatalog.asset:2420`). Use is refused with a message when it would do nothing (`Scripts/GameSession.cs:327`). Whether an item can sit ready on the hotbar depends on carry mounts (section 6.4).

## 2. Weapons

### 2.1 The two weapons

| | Scrap Pistol | Field Rifle |
|---|---|---|
| Weapon id / item id | `weapon_scrap_pistol` / `scrap_pistol` | `weapon_field_rifle` / `field_rifle` |
| Asset | `Data/Crafting/WardCrafting.asset:16-94` | `:95-172` |
| Equipment slot | `secondary` (`Resources/CharacterCatalog.asset:747-749`) | `primary` (`:765-767`) |
| Equip requirement | none | Rifle skill 20 (`:772-774`) |
| Equipment modifier | none | Ranged damage +5 % (`:776-779`) |
| Weight | 2.4 kg | 4.8 kg |
| Mod slots | `grip`, `barrel`, `cell` (`:90-93`) | `barrel`, `cell` (`:169-171`) |
| Recipe | none (`recipeId` empty; a reward) | `recipe_field_rifle` (`:344`) |
| Wear per shot | 0.15 | 0.2 |
| Uses ammo items | no | yes (2.4) |
| Carry mount needed to draw | `holster` | `long_gun` (`Resources/CharacterCatalog.asset:1845-1851`) |

`CraftingModel.Loadout` is the pistol's loadout by default (`Scripts/Crafting/CraftingModel.cs:50`); `GetLoadout(weaponId)` returns either (`:58`); `FindWeapon(itemId)` maps an item to its weapon (`:59`).

### 2.2 `WeaponStats`: 22 fields (`Scripts/Crafting/WeaponLoadout.cs:8-33`)

Field names are the stat ids (`Ids`, `:17`). "Label" is the player-facing row in `statLabels` (`Data/Crafting/WardCrafting.asset:2940-3010`); a blank means no label is authored. "Read by gameplay" was checked by search across `A/Scripts`.

| Stat id | Pistol | Rifle | Label, format, unit, lower-is-better | Read by gameplay |
|---|---|---|---|---|
| `damage` | 34 | 27 | Damage, `0.#` | yes |
| `fireInterval` | 0.28 | 0.18 | Fire interval, `0.00` s, lower better | yes |
| `range` | 30 | 95 | Range, `0` m | yes; full damage to 60 % of it, then down to 35 % (`Scripts/Combat/WeaponBallistics.cs:15-17`) |
| `recoil` | 38 | 44 | Recoil, `0.#`, lower better | yes |
| `nanoMax` | 100 | 100 | Nano capacity, `0` | yes |
| `nanoPerShot` | 9 | 8 | Nano per shot, `0.#`, lower better | yes |
| `nanoRegen` | 30 | 30 | Nano refill, `0.#` /s | yes |
| `aimAssist` | 3.5 | 2 | Aim assist, `0.#` ° | yes |
| `accuracy` | 0 | 20 | Accuracy, `0` | yes (0 to 100) |
| `spread` | 4 | 1.8 | Spread, `0.0` °, lower better | yes |
| `criticalChance` | 0 | 5 | none | yes (percent, 0 to 100) |
| `criticalMultiplier` | 0 | 1.5 | none | yes (`Scripts/Combat/PlayerCombat.cs:702`) |
| `projectileVelocity` | 0 | 800 | none | **no reader** |
| `reloadTime` | 0 | 2.4 | none | **no reader** |
| `heatGeneration` | 0 | 7 | none | **no reader** |
| `cooling` | 0 | 15 | none | **no reader** |
| `durability` | 100 | 100 | none | yes: it is the full condition (2.5) |
| `armourPenetration` | 0 | 8 | none | yes |
| `sway` | 1.2 | 0 | Aim sway, `0.00` °, lower better | yes (visual only) |
| `sideKick` | 0.9 | 0 | Side kick, `0.00` °, lower better | yes |
| `recovery` | 0.34 | 0 | Recovery, `0.00` s, lower better | yes |
| `scatterGrowth` | 0.35 | 0 | Rapid-fire scatter, `0%`, lower better | yes |

Each weapon also has `minStats` and `maxStats`, the clamp bounds (`Data/Crafting/WardCrafting.asset:44-89`). The same bounds are a truthful scale for a bar: damage 1 to 400, range 10 to 200, recoil 0 to 100, accuracy 0 to 100, spread 0 to 180. They are clamp limits, not "best in game", so a bar drawn against them will look almost empty; no other scale is authored.

Rate of fire is not a stat. The existing table derives rounds per minute as `60 / fireInterval` (`Scripts/ItemFacts.cs:83`): pistol 214, rifle 333.

### 2.3 How effective stats are computed

Two stages; the second is what combat uses.

1. **Mods** (`WeaponLoadout.Compute`, `Scripts/Crafting/WeaponLoadout.cs:177-202`): for each stat, `clamp(round3((base + Σadd) × (1 + Σpercent / 100)), min, max)`. Ops are `add` and `percent` only (`:189`). Result is `WeaponLoadout.Stats` (`:49`). `Preview(slot, itemId, quality)` gives the stats with one slot changed, without changing anything (`:150-161`); this is the comparison hook.
2. **Character** (`WeaponLoadout.WithCharacter`, `:50-60`, via `WeaponStatPipeline.ApplyCharacter`, `:249-265`):
   - `damage × rangedDamage` (a multiplier, 1.02 at the start)
   - `recoil × (1 − recoilControl)`
   - `accuracy = clamp(weapon accuracy + character accuracy + weapon skill × 0.25, 0, 100)` (`Scripts/Combat/WeaponBallistics.cs:48-54`); the skill is found from the weapon id (`:78-84`: pistol, rifle)
   - `criticalChance + character criticalChance × 100` (the character stat is a fraction, the weapon stat a percent)
   - then clamped to the weapon's bounds again.
   `PlayerCombat.Stats` holds this result and `StatsChanged` fires when it changes (`Scripts/Combat/PlayerCombat.cs:314-322`).

At shot time further terms apply that are not stats: aiming halves the cone and moving widens it ×1.6 (`Scripts/Combat/WeaponBallistics.cs:19`, `:56-57`), worn condition widens it (2.5), rapid fire adds heat, the ammo kind scales damage and penetration (2.4), Nano Overcharge adds its bonuses. A stats panel shows steps 1 and 2; it should say "fitted" or "with your skills", not promise per-shot numbers.

Start-of-game worked example (pistol, no mods): damage 34 × 1.02 = 34.68; recoil 38 × 0.97 = 36.86; accuracy 0 + 10 + 30 × 0.25 = 17.5; critical chance 0 + 1 = 1 %.

### 2.4 Mod slots, mods, magazine and charge

Slot ids and names (`slotLabels`, `Data/Crafting/WardCrafting.asset:2884-2890`): `grip` "Grip", `barrel` "Barrel", `cell` "Nano cell". There is no muzzle, optic, magazine or module slot.

| Mod item | Slot | Fits | Effects (`Data/Crafting/WardCrafting.asset`) |
|---|---|---|---|
| `grip_stabilised_pistol` | grip | pistol | recoil −7, sway −0.75, sideKick −0.7, recovery −0.16, scatterGrowth −0.23; explicit Rough/Standard/Fine values (`:197-239`) |
| `grip_gyro_braced` | grip | pistol | recoil −15, aimAssist +1, sway −0.98, sideKick −0.84, recovery −0.2, scatterGrowth −0.29 (`:271-296`) |
| `barrel_bored_alloy` | barrel | pistol | spread −10 %, damage +20 %, range +6 (`:240-256`) |
| `barrel_lattice_focused` | barrel | pistol | spread −20 %, damage +45 %, range +12, fireInterval +8 % (`:297-316`) |
| `cell_salvaged_capacitor` | cell | pistol | nanoMax +35, nanoRegen +15 % (`:257-270`) |
| `cell_overclocked` | cell | pistol | nanoMax +60, nanoPerShot −2, nanoRegen +30 % (`:317-333`) |
| `rifle_precision_barrel` | barrel | rifle | accuracy +8, spread −25 %, range +15, criticalChance +3, armourPenetration +8 (`:174-196`) |

The rifle's `cell` slot has no mod that fits it. All seven mods have empty `requirements` and `requiredTools`.

Fit and remove: `CraftingModel.CanFit` / `TryFit` / `TryRemove` (`Scripts/Crafting/CraftingModel.cs:225-268`). Reason codes: `missing_weapon`, `on_bench`, `not_a_mod`, `wrong_slot`, `unmet_requirements`, `missing_tool`, `already_fitted`, `not_carried`, `empty_slot`. Fitting takes one unit out of the pack and returns the previous mod in the same transaction; fitted mods count toward carry weight (`FittedWeightKg`, `:55`).

**Charge, not magazine.** Both weapons spend `nanoPerShot` from one charge, `PlayerCombat.Nano`, capped at `Stats.nanoMax` (`Scripts/Combat/PlayerCombat.cs:72`, `:645`). It refills at `nanoRegen` per second after a pause since the last shot (`:400-401`); a nano cell refills it and overclocks the refill (`:79-88`). Dodge and programs also spend it (`:442`, `:516`). There is no magazine size, no reload, no reserve count.

**Ammo (rifle only).** `ActiveWeaponUsesAmmo` is true for the rifle (`Scripts/Combat/PlayerCombat.cs:172`; rule at `Scripts/Combat/BermsBallistics.cs:98-104`). Each shot also takes one unit of the selected kind from the pack if any is stocked; with none stocked the rifle still fires as Standard and consumes nothing (`Scripts/Combat/BermsBallistics.cs:179-202`; the shot at `Scripts/Combat/PlayerCombat.cs:626-643`). Kinds (`RifleAmmoKind`, `Scripts/Combat/BermsBallistics.cs:8-13`): Standard `ammo_rifle_standard` (×1.0 damage), AP `ammo_rifle_ap` (×1.05, +10 penetration), EMP `ammo_rifle_emp` (×0.9, +2, strips 35 % droid armour for 5 s) (`Scripts/Combat/BermsBallistics.cs:56-64`). Readouts that exist: `ActiveAmmo`, `ActiveAmmoCount` (the pack quantity), `AmmoChanged` (`Scripts/Combat/PlayerCombat.cs:157`, `:171-177`), `BermsBallistics.DisplayName` / `ShortLabel` (`Scripts/Combat/BermsBallistics.cs:113-125`). A truthful rifle counter is "kind + rounds carried", beside the nano charge.

### 2.5 Condition

Rules are one set in `ConditionRules` (`Scripts/Crafting/CraftingCatalog.cs:87-96`; values `Data/Crafting/WardCrafting.asset:2862-2883`).

- Full condition = the weapon's `durability` stat (100). `Durability` falls by `wearPerShot`; `MaxDurability` is the best a field repair can reach; `Repairs` counts field repairs since the last overhaul (`Scripts/Crafting/WeaponLoadout.cs:74-114`).
- Below 50 the shot cone widens, up to ×2 at 0 (`WeaponCondition.SpreadScale`, `:209-214`). Below 30 a trigger pull may misfire, up to 35 % near 0 (`:216-220`). At 0 the weapon is jammed (`:82`).
- Field repair needs a carried `tool:screwdriver` item, takes 4 s, restores 30, 20, 12, 6 in turn and lowers the cap by 8 each time; under a cap of 70, or after four repairs, the weapon is "broken" and needs the bench overhaul (3 Scrap Alloy + 4 tier-one nanites at `station_field_fabricator`) (`Scripts/Crafting/CraftingModel.cs:347-412`).
- Ready-made text: `WeaponCondition.Label` gives "Condition 76 / 92" plus "· jammed", "· misfires", "· worn", "· needs a bench overhaul" (`Scripts/Crafting/WeaponLoadout.cs:235-244`). `ConditionChanged` fires on whole-point changes and on repair, overhaul and restore (`:84`), so a meter can listen without polling.
- Field-repair reason codes: `missing_weapon`, `on_bench`, `no_condition`, `broken`, `in_good_order`, `missing_tool`, `busy` (`Scripts/Crafting/CraftingModel.cs:347-358`).
- Dying outside Ward resets the lost weapon's condition and drops its mods (`LoseWeapon`, `:270-278`).

## 3. Armour

### 3.1 Slots

`CharacterSlot` rows with section `ARMOUR` (`Resources/CharacterCatalog.asset:677-694`): `armour_head` "Head", `armour_arms` "Arms", `armour_hands` "Hands", `armour_chest` "Chest", `armour_legs` "Legs", `armour_feet` "Feet". Six slots. Section `STORAGE` (`:737-745`) adds `storage` "Backpack / device", `belt` "Belt", `sling` "Sling". Weapons are `primary` and `secondary` (`:671-676`). That is 20 slots with the nine implant slots (section 4).

Note the label collision: `armour_head` and `implant_head` are both labelled "Head", likewise Arms, Chest, Legs, Feet. A slot label is unique only within its section.

### 3.2 Pieces (all `CharacterEquipment`; requirements are checked against stats *without* the piece itself)

| Item | Slot | Armour | Other modifiers | Sockets (id: type) | Requires | Comfortable at / penalty | Tier | Asset line |
|---|---|---|---|---|---|---|---|---|
| `field_helmet` | head | +4 | | lining: armour_lining; utility: armour_utility | Armour Handling 15 | | 0 | `:1040` |
| `field_armguards` | arms | +4 | | lining: armour_lining | Armour Handling 18 | | 0 | `:1069` |
| `field_gloves` | hands | +2 | | grip: armour_utility; lining: armour_lining | Armour Handling 15 | | 0 | `:1095` |
| `field_vest` | chest | +12 | physical resistance +0.08 | outer_plate, inner_plate: armour_plate; lining: armour_lining | Armour Handling 20 | Str 8, End 8 / move −8 %, stamina −10 % | 0 | `:788` |
| `warden_plate_carrier` | chest | +24 | physical resistance +0.12 | same three as the vest | Armour Handling 30, Strength 12 | Str 10, End 10 / move −8 %, stamina −10 % | 1 | `:823` |
| `field_leggings` | legs | +6 | | motor: armour_motor; lining: armour_lining | Armour Handling 22, Strength 11 | | 0 | `:1124` |
| `field_boots` | feet | +3 | movement +3 % | motor: armour_motor; lining: armour_lining | Armour Handling 15 | | 0 | `:860` |

A new colonist wears no armour (`initialEquipment` is the pack and the belt only, `Resources/CharacterCatalog.asset:1833-1837`).

### 3.3 Armour components (`CharacterModification`)

| Item | Socket type | Slot limit | Effect | Asset line |
|---|---|---|---|---|
| `armour_extra_plate` | armour_plate | chest | armour +8 | `:1596` |
| `armour_impact_liner` | armour_lining | any | physical resistance +0.04 | `:1607` |
| `armour_thermal_liner` | armour_lining | any | thermal resistance +0.08 | `:1617` |
| `armour_leg_motor` | armour_motor | legs | movement +8 % | `:1627` |
| `armour_ankle_stabiliser` | armour_motor | feet | stamina regeneration +0.2 (no gameplay reader, section 7) | `:1638` |
| `armour_grip_damper` | armour_utility | hands | recoil control +0.025 | `:1649` |

The helmet's `utility` socket has no component that fits it (the only `armour_utility` component is limited to hands).

Socket API: `ModificationSockets(slot)` (id, label, type per socket; `Scripts/CharacterModel.cs:99`), `InstalledModification(slot, index)` (`:100`), `CanInstallModification` / `TryInstallModification` / `TryRemoveModification` (`:107-134`). A component fits when its `socketTypes` contains the socket's type and its `slots` list is empty or contains the slot (`:101-106`). Sockets are addressed by **index**, and saves store the index. Unequipping a piece returns its components to the pack in the same transaction (`:246-257`); if one would overflow a stack the whole unequip is refused (`Tests/Editor/CharacterModificationTests.cs:110-114`).

### 3.4 What armour does

- Incoming physical damage: `max(hit × armourMinFraction, hit × (1 − physicalResistance) − armour × armourAbsorptionPerPoint)` with 0.25 and 0.2 (`Scripts/Combat/PlayerCombat.cs:222-230`; constants `Resources/CharacterCatalog.asset:1875-1876`). So one armour point absorbs 0.2 damage per hit and at least a quarter of every hit gets through.
- With nothing in `armour_chest`, ranged bolts hit ×1.35 before mitigation (`Scripts/Combat/BermsBallistics.cs:23-25`, `:76-82`). `PlayerCombat.IsExposedToRanged` exposes that state (`Scripts/Combat/PlayerCombat.cs:165`).
- Under the comfortable Strength or Endurance a piece applies its movement and stamina penalties (`Scripts/CharacterModel.cs:453-460`). Only the two chest pieces have these.
- Quality: Rough −10 % / Fine +10 % of the piece's `armour` modifier (1.4).

Armour has no condition or durability.

### 3.5 Packs, belt, sling (section STORAGE)

| Item | Slot | Storage kg | Pack slots | Carry bonus kg | Sockets | Requires | Tier |
|---|---|---|---|---|---|---|---|
| `field_backpack` | storage | +25 | +16 | | pouch | | 0 |
| `canvas_rucksack` | storage | +32 | +20 | +2 | pouch | | 1 |
| `frame_pack` | storage | +38 | +22 | +6 | pouch, frame, molle ×2 | | 1 |
| `porter_carrier` | storage | +48 | +26 | +10 | pouch ×2, frame | | 2 |
| `courier_cargo_rig` | storage | +58 | +30 | +14 | pouch ×2, frame | Engineering 35 | 2 |
| `warden_patrol_pack` | storage | +46 | +26 | +10 | pouch, frame, molle ×4 | | 4 |
| `warden_assault_ruck` | storage | +56 | +30 | +14 | pouch ×2, frame, molle ×6, scabbard | Engineering 35 | 4 |
| `webbing_belt` | belt | | | | holster (belt_holster), pouch ×2 (belt_pouch) | | 0 |
| `rifle_sling` | sling | | | | none; built-in mount `long_gun` ×1 | | 0 |

(`Resources/CharacterCatalog.asset:1013-1039`, `:1218-1515`.) Socket types: `pack_pouch`, `pack_frame`, `molle`, `pack_scabbard`, `belt_holster`, `belt_pouch`.

Pack and belt components: `pack_side_pouches` (pack_pouch: slots +4, storage +3), `pack_nanoweave_pouch` (pack_pouch: +6, +6), `pack_hip_belt` (pack_frame: carry +4), `pack_servo_lifter` (pack_frame: carry +9), `molle_ifak_pouch` (molle: mount med_large), `molle_mag_pouch` (molle: mount nano_large ×2), `molle_utility_pouch` (molle: slots +2, mounts med_small and nano_small), `pack_rifle_scabbard` (pack_scabbard: mount long_gun), `belt_holster` (belt_holster: mount holster), `belt_med_pouch` (belt_pouch: med_small), `belt_cell_pouch` (belt_pouch: nano_small) (`Resources/CharacterCatalog.asset:1660-1791`).

## 4. Implants

### 4.1 Slots (`Resources/CharacterCatalog.asset:695-736`)

| Slot id | Label | Core item (always fitted) | Core modifier |
|---|---|---|---|
| `implant_head` | Head | `lattice_neural_link` "Karaveen Neural Link" | Lattice capacity +2 |
| `implant_eye` | Eye | `lattice_ocular_display` "Salvaged Ocular Display" | Lattice capacity +1 |
| `implant_arms` | Arms | | |
| `implant_wrist` | Wrist | `lattice_wrist_processor` "Salvaged Lattice Processor" | Lattice capacity +3 |
| `implant_hand` | Hand | | |
| `implant_chest` | Chest | | |
| `implant_waist` | Waist | | |
| `implant_legs` | Legs | | |
| `implant_feet` | Feet | | |

**Core slots.** A slot with `coreEquipment` is filled with that item on a new game and on every load if empty (`Scripts/CharacterModel.cs:73-80`, `:490`). It can never be emptied: unequip is refused with "The Lattice core must stay fitted. Equip a compatible replacement instead." (`:249`). It can be *replaced* by another implant that fits the slot (the core item then goes to the pack). The `coreModifiers` belong to the slot and apply whatever implant sits in it (`:433`). So the three Lattice cores give 6 NCU of `latticeCapacity` at the start, and that 6 stays when a core is swapped.

The three core items are the Lattice hardware of the lore: head link, ocular display, wrist processor. This is the real data behind "Lattice" and "Anchor"; the wrist processor even has a model (1.7).

### 4.2 Existing implants

| Item | Slot | Tier | Modifiers | Requires | Upgrade | Line |
|---|---|---|---|---|---|---|
| `lattice_neural_link` | head | Improvised | none of its own | | | `:1526` |
| `lattice_ocular_display` | eye | Improvised | none | | | `:1521` |
| `lattice_wrist_processor` | wrist | Improvised | none | | | `:1516` |
| `targeting_implant_mk1` | head | Civilian | perception +2, rifle +8, critical chance +0.01 | Intellect 10 | to mk2 for 15 cr + 2 Scrap Coil | `:892` |
| `targeting_implant_mk2` | head | Industrial, upgrade 1 | perception +3, rifle +16, critical chance +0.02 | Intellect 12, Nanotechnology 20 | | `:923` |
| `optic_suite_mk1` | eye | Civilian | perception +3, accuracy +6, critical chance +0.03; `opticCombatLink` true | Intellect 10 | | `:954` |
| `myofibre_implant` | arms | Civilian | strength +3, melee damage +5 %, carry +5 kg | Endurance 11 | | `:984` |
| `cardiac_implant` | chest | Civilian | stamina +15 | | | `:1155` |
| `stride_implant` | legs | Civilian | movement +3 % | | | `:1176` |
| `dermal_implant` | waist | Civilian | armour +3 | | | `:1197` |

No implant exists for `implant_hand` or `implant_feet`. A new game has `targeting_implant_mk1` in the pack, not fitted (`startingQuantity` 1).

`opticCombatLink` is read in one place: `PlayerCombat.HasEyeImplant` (`Scripts/Combat/PlayerCombat.cs:158`), which changes the Nano Overcharge text and behaviour. It is the only authored "this implant unlocks a HUD/combat capability" flag.

`TryUpgradeImplant(slot)` (`Scripts/CharacterModel.cs:284-301`) swaps to `upgradeToItemId`, charging `upgradeCredits` and `upgradeIngredients` in one transaction. Only one upgrade path is authored.

Implants are locked outside Ward: `SlotLocked` returns a reason for any `implant*` slot while on an expedition (`Scripts/Crafting/CraftingSession.cs:44`); the same hook locks a weapon that is on the bench.

### 4.3 Augmentation sockets

Every implant slot with an implant in it has exactly three sockets, ids `augmentation_1` to `augmentation_3`, labels "Augmentation 1" to "3", type `implant` (`Scripts/CharacterModel.cs:88-98`). An implant's own `modificationSockets` are ignored. A test pins "exactly three, never a fourth" (`Tests/Editor/CharacterModificationTests.cs:42-49`).

| Augmentation | Slot limit | Effect | Gameplay reader? | Line |
|---|---|---|---|---|
| `aug_cognition` "Cognition Relay" | any | intellect +1 | yes (feeds skills) | `:1532` |
| `aug_sighting` "Sighting Co-processor" | head | accuracy +5 | yes | `:1542` |
| `aug_reflex` "Reflex Buffer" | any | agility +1 | yes | `:1553` |
| `aug_capacitor` "Reserve Nanocell" | any | nano +10 | **no** (section 7) | `:1563` |
| `aug_recovery` "Recovery Regulator" | any | stamina regeneration +0.3 | **no** | `:1573` |
| `aug_loadbearing` "Load-bearing Coupler" | arms, legs, feet | carry +4 kg | yes | `:1583` |
| `lattice_amplifier` "Signal Amplifier" | eye, wrist | Lattice signal range +24 m | yes | `:1792` |
| `lattice_regulator` "Nano Regulator" | head, wrist | nano cost reduction +0.15 | yes | `:1802` |
| `lattice_accelerator` "Processor Accelerator" | wrist | Lattice CPU speed +0.25 | yes | `:1812` |
| `lattice_buffer` "Neural Buffer" | head, wrist | Lattice capacity +2 NCU | yes | `:1821` |

Moving an implant between compatible slots carries its augmentations with it by index (`Scripts/CharacterModel.cs:258-283`; `Tests/Editor/CharacterModificationTests.cs:120-124`). Replacing an implant returns its augmentations to the pack (`:115-119`). Death outside Ward keeps implants and their augmentations (`Scripts/CharacterModel.cs:329`).

### 4.4 What a diagnostics screen can truthfully show

- Per slot: fitted implant (name, tier, upgrade level), the three sockets and what is in them, and `IsOperating(slot, out reason)` (`Scripts/CharacterModel.cs:180-185`). No item in the asset has `operatingRequirements`, so today every fitted implant is operating; the check is real code with no data behind it.
- Lattice capacity in NCU (`Stat("latticeCapacity")`, max 96), CPU speed (×, max 4), nano cost reduction (max 0.75), signal range (m, max 120) (`Resources/CharacterCatalog.asset:642-669`). Used capacity and loaded modules come from `LatticeModel` (`Scripts/LatticeModel.cs:33-37`; another map).
- There is **no** data for neural sync %, ocular calibration, implant integrity, faults, or Anchor connectivity. Those would be invented.

## 5. Character

### 5.1 Attributes (`Resources/CharacterCatalog.asset:15-45`)

Six: `strength`, `agility`, `endurance`, `intellect`, `perception`, `resolve`. Each starts at 10, maximum 100, costs 1 attribute point per +1 (`TryRaiseAttribute`, `Scripts/CharacterModel.cs:372-378`). `BaseAttribute(id)` is the trained value; `Attribute(id)` / `Stat(id)` the effective value after equipment (`:142-146`).

### 5.2 Skills (`Resources/CharacterCatalog.asset:46-406`)

28 skills. All have maximum 1200, cost 1 skill point, `trainingStep` 5 (one point spent adds 5). Effective skill = initial + trained + Σ(attribute × factor) + flat modifiers, then × (1 + percent).

| Category (field `category`) | Skills (initial, dependencies) |
|---|---|
| Weapons | `pistol` (20; per 0.5, agi 0.3, int 0.2), `rifle` (0; same), `shotgun` (per 0.5, str 0.3, agi 0.2), `smg` (agi 0.5, per 0.3, str 0.2), `heavyWeapons` (str 0.5, end 0.3, per 0.2), `energyWeapons` (int 0.5, per 0.3, res 0.2) |
| Melee | `blades` (agi 0.5, str 0.5), `blunt` (str 0.7, end 0.3), `unarmed` (str 0.5, agi 0.5) |
| Technology | `engineering` (20; int 0.6, per 0.25, res 0.15), `electronics` (int 0.7, per 0.3), `hacking`, `nanotechnology` (int 0.7, res 0.3), `robotics` (int 0.6, per 0.4), `quantumTechnology` |
| Fabrication | `weaponsmithing`, `armourcraft`, `chemistry`, `fabrication` (int 0.6, agi 0.4) |
| Medicine | `medicine` (int 0.6, per 0.4) |
| Survival | `fieldcraft`, `scavenging`, `tracking`, `awareness` |
| Stealth | `stealth`, `lockpicking` |
| Defence | `dodging`, `armourHandling` (end 0.6, str 0.4) |

Only `pistol` and `engineering` start above 0 (20 each); with the attribute links a new colonist's effective Pistol is 30 and Armour Handling is 10.

Skills that something reads: `pistol`, `rifle` (accuracy), `medicine` (healing efficiency), `armourHandling`, `engineering`, `nanotechnology`, `fabrication` (equipment and recipe requirements), `engineering`, `electronics`, `robotics`, `nanotechnology` (recipes exercise them and grant use progress). That is 9 skills with a reader. The other 19 are trainable numbers with no consumer found (section 7).

**Skill progress from use.** `GrantSkillUse` accumulates thousandths toward the next whole point (`Scripts/CharacterModel.cs:391-408`); `SkillUseProgress(id)` returns 0 to under 1 (`:410`). A skill row can show a real progress sliver.

The `category` strings are authored but **no code reads them**; the current stats page lists all 28 skills flat (`Scripts/CharacterLoadoutPanel.cs:561-563`).

### 5.3 Level and experience

- `experiencePerLevel` = 100, flat for every level (`Resources/CharacterCatalog.asset:1874`). `Experience` is the remainder within the current level, 0 to 99; `Level` starts at 1 and has no cap (`Scripts/CharacterModel.cs:411-418`). A truthful bar is `Experience / 100`.
- Each level gives 2 attribute points and 10 skill points (`:1872-1873`). A new colonist starts with 4 and 20 (`:1870-1871`).
- Experience comes from kills (`Scripts/Combat/PlayerCombat.cs:736-746`: the droid's `DroidThreat.experience`, 0 for an Easy-tier target, scaled up for Danger tier) and from crafts (`CraftRecipe.craftXp`, 3 to 25; `Scripts/Crafting/CraftingModel.cs:182`). `PlayerCombat.ExperienceEarned` is a session total.
- Unspent points: `AttributePoints`, `SkillPoints` (`Scripts/CharacterModel.cs:52-53`).

### 5.4 Derived stats (`Resources/CharacterCatalog.asset:407-669`)

Formula for every stat (`AddStat`, `Scripts/CharacterModel.cs:468-475`):
`final = clamp((base + progression + dependencies + flat) × max(0, 1 + percent), minimum, maximum)`
where progression is `perLevel × (Level − 1)` for derived stats, trained points for attributes and skills; dependencies is Σ(source final × factor); flat and percent are summed over all active modifiers. `Breakdown(id)` returns the five terms and the final value as a copy (`:147-151`); the current stats page shows exactly these columns (`Scripts/CharacterLoadoutPanel.cs:549-557`, `:576-582`).

**Unit convention:** a stat whose `unit` is `%` is stored as a fraction and shown ×100 (`Scripts/CharacterLoadoutPanel.cs:584-589`). `movementSpeed` 1.0 shows as 100 %.

| id | Label | Unit | Base | Per level | Depends on | Range | Value at L1, no gear | Gameplay reader |
|---|---|---|---|---|---|---|---|---|
| `health` | Health | | 50 | +2 | endurance ×5 | 0 to 100000 | 100 | Max health (`Scripts/Combat/PlayerCombat.cs:304`) |
| `stamina` | Stamina | | 50 | +2 | endurance ×5 | | 100 | **none** |
| `nano` | Nano | | 30 | +1 | intellect ×3, resolve ×2 | | 80 | **none** (the nano the player spends is the weapon charge, 2.4) |
| `carryCapacity` | Carry capacity | kg | 10 | | strength ×2 | | 30 | yes |
| `packSlots` | Additional pack slots | slots | 0 | | | | 0 (+16 with the Field Backpack) | yes |
| `storageCapacity` | Storage capacity | kg | 5 | | | | 5 (+25 with the Field Backpack) | yes |
| `movementSpeed` | Movement | % | 0.95 | | agility ×0.005 | 0 to 3 | 1.00 | yes (`:409`) |
| `armour` | Armour | | 0 | | | | 0 | yes |
| `physicalResistance` | Physical resistance | % | 0 | | endurance ×0.002 | 0 to 0.9 | 0.02 | yes |
| `energyResistance` | Energy resistance | % | 0 | | | 0 to 0.9 | 0 | none found |
| `thermalResistance` | Thermal resistance | % | 0 | | endurance ×0.001 | 0 to 0.9 | 0.01 | burn zones (`Scripts/BurnZones/Expedition.cs:101`, `:163`) |
| `radiationResistance` | Radiation resistance | % | 0 | | endurance ×0.001 | 0 to 0.9 | 0.01 | none found |
| `toxinResistance` | Toxin resistance | % | 0 | | endurance ×0.001 | 0 to 0.9 | 0.01 | burn zones (`Scripts/BurnZones/BurnHazard.cs:144`) |
| `nanoResistance` | Nano resistance | % | 0 | | resolve ×0.002 | 0 to 0.9 | 0.02 | burn zones (`Scripts/BurnZones/Expedition.cs:163`) |
| `criticalChance` | Critical chance | % | 0 | | perception ×0.001 | 0 to 0.75 | 0.01 | yes |
| `healingEfficiency` | Healing efficiency | % | 1 | | medicine ×0.001 | | 1.01 | yes |
| `staminaRegeneration` | Stamina regeneration | /s | 1 | | endurance ×0.1 | | 2.0 | **none** |
| `nanoRegeneration` | Nano regeneration | /s | 1 | | resolve ×0.1 | | 2.0 | **none** |
| `meleeDamage` | Melee damage | % | 1 | | strength ×0.01 | | 1.10 | none found |
| `rangedDamage` | Ranged damage | % | 1 | | perception ×0.002 | | 1.02 | yes |
| `accuracy` | Accuracy | | 0 | | perception ×1 | | 10 | yes |
| `recoilControl` | Recoil control | % | 0 | | agility ×0.003 | | 0.03 | yes |
| `nanoStability` | Nano stability | % | 0 | | resolve ×0.002 | | 0.02 | none found |
| `suppressionResistance` | Suppression resistance | % | 0 | | resolve ×0.002 | 0 to 0.9 | 0.02 | none found |
| `latticeCapacity` | Lattice Capacity | NCU | 0 | | | 0 to 96 | 6 (three cores) | yes |
| `latticeCpuSpeed` | Lattice CPU Speed | x | 1 | | | 0 to 4 | 1 | yes (`:513`) |
| `nanoCostReduction` | Nano Cost Reduction | (none) | 0 | | | 0 to 0.75 | 0 | yes (`:512`) |
| `latticeSignalRange` | Lattice Signal Range | m | 0 | | | 0 to 120 | 0 | yes (`Scripts/LatticeModel.cs:33`) |

`nanoCostReduction` is a fraction but has no `%` unit, so the current page prints 0.15 where the meaning is 15 %.

Order matters in the asset: a derived stat can depend only on attributes, skills or an earlier derived row (`Scripts/CharacterCatalog.cs:89`).

### 5.5 What a statistics screen can truthfully show

- Level, experience n / 100, unspent attribute and skill points, and spending them (attributes +1, skills +5).
- Six attributes with base and effective value; 28 skills with trained, effective, and a use-progress fraction; 28 derived stats with a five-term breakdown and named dependencies.
- Live vitals: health current and maximum (`Health.Current`, `Health.max`, `Scripts/Combat/Health.cs:9-18`), nano charge (`PlayerCombat.Nano` / `Stats.nanoMax`; the pack already draws these two as VITALITY and NANO, `Scripts/PackPanel.cs:741-742`, `:820`), food and water (6.3).
- Carry: three limits (6.1).
- Per weapon: 22 stats before and after mods and character, condition, mods, ammo.
- Requirements met or unmet for any item (`Meets`, `Scripts/CharacterModel.cs:170-179`; text "Requires <Label> <n>.").
- Not available: stamina as a live meter, heart rate, oxygen, temperature, radiation, energy, buffs or debuffs (`SetEffects` exists but nothing in the game calls it, section 7), kill counts beyond `PlayerCombat.ShotsFired`, `Hits`, `Downs` (`Scripts/Combat/PlayerCombat.cs:92-94`), play time.

## 6. Carry capacity, credits, survival

### 6.1 Three limits, not one

| Limit | Used | Capacity | Start value |
|---|---|---|---|
| Pack slots | `PackSlotsUsed` = number of item ids with quantity > 0 (`Scripts/CharacterModel.cs:84`) | `PackSlotCapacity` = `basePackSlots` (24) + `packSlots` stat (`:85-86`) | 40 with the Field Backpack |
| Pack storage (kg) | `PackWeight` = Σ pack quantity × weight (`:153`) | `StorageCapacity` = `storageCapacity` stat (`:160`) | 30 kg with the Field Backpack |
| Total carry (kg) | `CarryWeight` = pack + every equipped item + fitted weapon mods + installed components (`:154`) | `CarryCapacity` = `carryCapacity` stat (`:159`) | 30 kg |

`Overburdened` is true when any of the three is exceeded (`:161`). The limits are **enforced at the transaction**: a pickup, purchase, craft or unequip that would newly exceed one is refused with "Not enough pack slot capacity.", "Not enough storage capacity." or "Not enough carrying capacity." (`:350-363`), wired through `ShopModel.CapacityFailure` (`Scripts/GameSession.cs:125`). The rule lets an already-overloaded pack get no worse, it does not block every change. Tests assert on the substrings "slot capacity" and "carrying capacity" (`Tests/Editor/CharacterModificationTests.cs:155`, `:161`; `Tests/Editor/CharacterModelTests.cs:122`).

The concept's "24 / 40 SLOTS" matches the real starting capacity of 40. Its single "34.2 / 60.0 KG" does not match: there are two weight limits and both start at 30. The current pack shows "SLOTS used / max", "WEIGHT carried / carry capacity kg", and a help line with pack weight against storage (`Scripts/PackPanel.cs:297-308`).

One stack is one slot whatever its quantity or weight. Equipped items use no slot.

### 6.2 Credits

`ShopModel.Credits`, an int, never negative (`Scripts/ShopModel.cs:10`, `:70`). New game: 25 (`Data/CityCatalog.asset:15`). Unit text in the game: "cr" in tables, "credits" in sentences. Credits and items change only through `TryApply` (one validated transaction, `:57-62`), `Trade`, `Sell`, `BuyPart`, `Grant`, `Restore`. `Purchases` and `Sales` are counters that are saved but shown nowhere except the dev bridge.

### 6.3 Survival meters (`Scripts/Survival/SurvivalModel.cs`; values `Data/CityCatalog.asset:2421-2438`)

- `Food` and `Water`, 0 to 100 (`SurvivalModel.Max`, `:43`), new game 85 / 85. `Changed` event (`:47`).
- `FoodLevel` / `WaterLevel`: Fine, Low (≤ 25), Empty (0) (`:36`, `:50-52`). Words for the HUD: "Hungry", "Thirsty", "Starving", "Parched" (`:88`).
- Drain: a full meter empties in 90 min (food) or 60 min (water) of play; running ×1.25 / ×1.6; outside the walls water ×1.5; sleeping costs 1.5 / 2 per hour (`:54-63`).
- Effects: low halves health regeneration, empty stops it (`RegenScale`, `:71`); empty loses 0.25 (food) or 0.5 (water) health per second down to 15 % of maximum, never killing (`:73`); empty water blocks sprinting (`:74`); going down raises both to at least 30 (`:76`).
- `Rules.enabled` false hides the meters and stops all of it (`:10-11`).
- Reached through `session.Survival.Model` (`Scripts/Survival/PlayerSurvival.cs:14`).

There is no stamina, oxygen, temperature or radiation meter. Burn zones have their own exposure state (another map).

### 6.4 Hotbar and carry mounts (what "quick-access slot" really means)

Ten slots: 1 = primary weapon, 2 = sidearm, 3 to 0 = items or Lattice programs (`Scripts/HotbarModel.cs:19-32`). Defaults: medkit on 3, nano cell on 4 (`:21`).

An item listed in `carryItems` (`Resources/CharacterCatalog.asset:1845-1869`) can be drawn or used from the hotbar only while a worn mount of an accepted type is free:

| Item | Mount types accepted |
|---|---|
| `scrap_pistol` | holster |
| `field_rifle` | long_gun |
| `medkit`, `field_bandage` | med_small, med_large |
| `trauma_kit` | med_large |
| `nano_cell` | nano_small, nano_large |
| `nano_surge_pack` | nano_large |

Food and water need no mount. Mounts come from worn equipment and installed components (3.5). `CarryMounts.Evaluate` matches demands to mounts in priority order (sidearm, primary, hotbar 3 to 0) (`Scripts/CarryMounts.cs:71-80`, `:93-118`); `CarryReport.WeaponReady(slot)`, `HotbarReady(n)`, `Held`, `Free` are the readouts (`:15-27`); `CarryMounts.CanAssign` gives the refusal sentence (`:82-91`). Mount names: `ItemFacts.MountName` (`Scripts/ItemFacts.cs:33-42`) and `CarryMounts.Name` (`Scripts/CarryMounts.cs:36-42`) hold two slightly different label sets.

The starter belt has a med pouch and a cell pouch fitted (`initialModifications`, `Resources/CharacterCatalog.asset:1838-1844`); the holster arrives with the pistol and the sling with the first rifle (`Scripts/CarryMounts.cs:147-165`).

## 7. Fields that are present but unused or empty

| Field | State | Evidence |
|---|---|---|
| `ItemSpec.identifyBy` | Empty on all 136 items; also dropped by the pack's copy | `Scripts/ShopModel.cs:17`; `Tests/Editor/OpeningPacingTests.cs:119` |
| `CraftWeapon.previewPrefab` | Null on both weapons | `Data/Crafting/WardCrafting.asset:20`, `:99` |
| `WeaponStats.projectileVelocity`, `reloadTime`, `heatGeneration`, `cooling` | Authored on the rifle, read by no code | search of `A/Scripts` |
| `statLabels` | 14 of 22 weapon stats have a label; none for critical chance, critical multiplier, durability, armour penetration, or the four unread stats | `Data/Crafting/WardCrafting.asset:2940-3010` |
| `CraftModifier.requirements`, `requiredTools`, `qualityScale` | Empty or absent on all seven mods | `:173-333` |
| `CharacterEquipment.weight` | Shadowed by `ItemSpec.weightKg` for every real item | `Scripts/CharacterModel.cs:152` |
| `CharacterCatalog.itemWeights`, `defaultItemWeight` | `itemWeights` is `[]`; both are fallbacks that no real item reaches | `Resources/CharacterCatalog.asset:1832`, `:1877` |
| `CharacterEquipment.operatingRequirements`, `CharacterModification.operatingRequirements` and `requirements` | Empty on every entry | whole equipment and modifications blocks |
| `CharacterEquipment.installationFacility` | Empty on every entry. `CharacterModel.InstallationAllowed` is never assigned, so authoring a facility would make that item impossible to fit | `Scripts/CharacterModel.cs:56`, `:204-205` |
| `CharacterEquipment.tier` on non-implants | Authored, never displayed | `Scripts/ItemFacts.cs:74` |
| `CharacterEquipment.upgradeToItemId` and costs | One path only (targeting implant Mk I to Mk II) | `Resources/CharacterCatalog.asset:914-918` |
| `CharacterEquipment.opticCombatLink` | One item, one reader | `:955`; `Scripts/Combat/PlayerCombat.cs:158` |
| `CharacterEquipment.comfortableStrength` etc. | Only the two chest pieces | `:819-822`, `:856-859` |
| `CharacterSkill.category` | Authored on all 28, read by nothing | search for `.category` in `A/Scripts`: none |
| 19 skills | No reader found: shotgun, smg, heavyWeapons, energyWeapons, blades, blunt, unarmed, hacking, quantumTechnology, weaponsmithing, armourcraft, chemistry, fieldcraft, scavenging, tracking, stealth, awareness, lockpicking, dodging (`fabrication` is read by three recipe requirements, `Data/Crafting/WardCrafting.asset:943`, `:982`, `:1093`) | reference counts in `A/Scripts`, `WardCrafting.asset`, `CharacterCatalog.asset` |
| Derived stats `stamina`, `nano`, `staminaRegeneration`, `nanoRegeneration`, `meleeDamage`, `nanoStability`, `suppressionResistance`, `energyResistance`, `radiationResistance` | Calculated and listed, read by no gameplay code | search of `A/Scripts` |
| Items whose only effect is on an unread stat | `aug_capacitor` (nano), `aug_recovery` and `armour_ankle_stabiliser` (stamina regeneration), `cardiac_implant` (stamina); `myofibre_implant`'s melee damage part | sections 3.3, 4.2, 4.3 |
| `CharacterModel.SetEffects` | No caller outside tests: there are no buffs, debuffs or status effects on the character | `Scripts/CharacterModel.cs:419-425` |
| `ShopModel.Purchases`, `Sales` | Saved; shown only by the dev bridge | `Scripts/Save/WardSaveGame.cs:113` |
| Sockets with nothing to put in them | Rifle `cell` slot; helmet `utility` socket | 2.4, 3.3 |
| Implant slots with no implant | `implant_hand`, `implant_feet` | 4.2 |
| Stations named by recipes but missing from `stations` | `station_fabrication_bench`, `station_armour_bench` appear as recipe `stationId` (`Data/Crafting/WardCrafting.asset:573`, `:692`, `:1194`, `:1232`); only `station_field_fabricator` has a `CraftStation` row (`:334-342`) | so no name or tool list exists for the other two in this catalog |
| Mount types `water`, `food` | Labelled in `CarryMounts`, used by no item or mount | `Scripts/CarryMounts.cs:39` |
| `PlayerArmourVisuals.Piece.rough` / `fine` | Unset on all 7 pieces: quality has no visible look | `Scenes/AthenHill.unity:60925-60956` |
| `Art/rifle_slot.png` | Byte-identical to `Art/rifle.png` | `cmp` |
| `Art/frame.png`, `insignia.png`, `diamond*.png`, `button*.png` | No `*-icon` class (they are chrome used by other rules) | |

## 8. The existing 2D item illustrations

**Item pictures: `A/UI/Art/*.png`, 60 item files at 192 × 192 px** (`lattice.png` and `notes.png` are the same size but are not item art), 8-bit RGBA with a transparent background (corner alpha 0). Style: painterly photoreal renders of a single object in three-quarter view, as a prop photographed under soft warm light; worn desert-colony materials (rust-orange and red paint, tan canvas, bronze and blued steel), a little cyan emissive on tech items (the pistol's charge strip). No frame, no drop shadow, no baked background. Measured on seven samples (pistol, medkit, servo, patrol pack, alloy, nano cell, dates): the object's bounding box fills about 80 to 95 % of the canvas on its long side, 23 to 55 % of pixels are opaque, 1.4 to 2.7 % are anti-aliased edge pixels, and the edge pixels are no lighter than the object (no white fringe; `dates.png` is slightly lighter at the edge). They will sit on a dark hologram without a halo, but they are warm, saturated and solid: nothing like the concept's cyan line-art holograms.

**Exception: `Art/rifle.png` is 512 × 512** with the rifle small in the middle (405 × 133 px of it), a flat-lit game-model render rather than a painted prop; one rule enlarges it for the weapon view (`UI/CityHUD.uss:386`).

**Equipment atlas: `A/UI/EquipmentIcons.png`, 1536 × 1024**, six 512 px cells in a 3 × 2 grid: helmet, vest, gloves / leg armour, boots, neural rig. Same prop style at higher resolution. Alpha cuts each object out (about 73 % of the atlas has alpha ≤ 8). The RGB under that transparent area is not empty: a viewer that drops alpha shows a dark amber glow behind every object. A shader that samples RGB without alpha, or premultiplies wrongly, will draw dark boxes.

**Interface glyphs: 11 files at 128 × 128** (`inventory`, `coins`, `journal`, `gear`, `talk`, `insignia`, `diamond`, `diamond-empty`, `frame`, `button`, `button-focus`): flat off-white shapes with a dark outline, the old bronze-era chrome. `preview-grid.png` is a 44 px tile. `lattice.png` and `notes.png` are 192 px.

**Body map: `A/Resources/UI/ImplantBody.png`, 1024 × 1536**, the figure behind the implant page; anchors for each body part are measured on it (`Scripts/AnatomyLayout.cs:8`).

**Import settings** (`UI/Art/pistol.png.meta:9`, `:37`, `:46`, `:55`, `:59`, `:72-90`): default texture type (not Sprite), no mipmaps, bilinear, `alphaIsTransparency` on; the default platform row is uncompressed, the Standalone row has `textureCompression: 1` (whether that override is active was not checked). They are plain `Texture2D`s used as USS backgrounds.

**Sizes they are drawn at today:** pack tile 47 px (`UI/CityHUD.uss:230`), overview 76 (`:243`), loadout cell 66 (`:261`), details 150 to 170 (`:321`, `:365`), equipment slot 36 to 48 (`:169`, `:377`), merchant row 46 (`UI/MerchantPanel.uss:21`), Lattice ledger 20 (`UI/LatticePack.uss:52`). At 192 px source the details view is already near 1:1 at 1080p; anything larger, or a 4K screen, upscales and will look soft. No mipmaps means small sizes can shimmer if the element moves or is drawn in perspective.

## 9. Save shapes that carry this data

All additive inside save version 4 (`Scripts/Save/WardSaveGame.cs:108-127`). Renaming an id, a slot id or a socket order changes what old saves load.

| Data | Shape | Notes |
|---|---|---|
| Pack | `credits`, `purchases`, `sales`, `items: ItemStack[] {itemId, quantity}` | Unknown ids are dropped, quantities clamped to `maxStack` on load (`Scripts/ShopModel.cs:151-161`) |
| Character | `CharacterState` v2: `level`, `experience`, `attributePoints`, `skillPoints`, `attributes[]`, `skills[]`, `useProgress[]` (thousandths), `equipped: SlotEntry[] {slot, itemId, quality}`, `modifications[] {slot, socketIndex, itemId}` | `Scripts/CharacterModel.cs:12-22`, `:476-499`. `quality` is the string "Rough" or "Fine", absent for Standard. `Restore` returns skipped ids. |
| Weapons | `CraftingState.weapons[] {weaponId, fitted: SlotEntry[], conditionVersion, durability, maxDurability, repairs}`, plus legacy `fitted` for the pistol | `Scripts/Crafting/CraftingModel.cs:413-420`, `:479-498`. `conditionVersion` 0 loads at full condition. |
| Carried quality | `CraftingState.carriedQuality[] {itemId, rough, fine}` | `Scripts/Crafting/CraftingModel.Assembly.cs:327`, `:374` |
| Survival | `SurvivalState {food, water, saved}` | `Scripts/Survival/SurvivalModel.cs:39` |

## 10. The concept images against the data

| Concept element | Real data |
|---|---|
| BACKPACK 24 / 40 SLOTS | Real: used stacks / `PackSlotCapacity`; 40 is the true starting capacity |
| 34.2 / 60.0 KG, CARRY bar | Two limits: carried kg / carry capacity, pack kg / storage (6.1) |
| KAR-7C ASSAULT RIFLE, PRIMARY | Field Rifle in `primary`; Scrap Pistol in `secondary` |
| DMG, ROF, RNG, ACC, WT | damage, 60 / fireInterval, range, accuracy, `weightKg`: all real |
| MAG 30, "30 \| 270", AUTO | No magazine or fire mode. Nano charge n / max; for the rifle, ammo kind and rounds carried |
| MUZZLE / OPTIC / MODULE, MOD SLOTS (3/3) | Slots are Grip, Barrel, Nano cell (pistol 3, rifle 2) |
| STABILITY, HANDLING bars | Closest real stats: recoil, aim sway, side kick, recovery, rapid-fire scatter |
| RARITY: RARE | Real, three tiers |
| Paper doll with 8 slots, pips under each | 6 armour slots, 9 implant slots, pack, belt, sling, 2 weapons. Pips could be sockets filled / total (real) |
| Category list Primary … Misc | Derivable from tags (1.3); today's chips are All, Supplies, Salvage, Refined, Mods |
| Credits 12,480 | Real field; starts at 25 |
| LV 2, XP 1,240 / 2,000 | Level real; XP is n / 100 every level |
| HEALTH, HYDRATION, NUTRITION | Health, water, food: real |
| STAMINA, ENERGY, HR, O2, TEMP, RAD | Not in the game. A Stamina number exists as an unread stat only |
| NEURAL SYNC 98 %, IMPLANT STATUS, OCULAR CAL, calibration drift notice | No data (4.4) |
| SCAN RESULT: type, faction, status, threat | Outside this scope (droid threat tiers exist: `DroidThreat`) |
| RESOURCES (NEARBY) | Outside this scope |

## What must not break

1. **Ids are save keys and join keys.** Item ids, slot ids (`primary`, `secondary`, `armour_*`, `implant_*`, `storage`, `belt`, `sling`), weapon ids, mod slot ids (`grip`, `barrel`, `cell`), stat ids and socket **indices** are all persisted or matched by string. `implant_` as a prefix is logic, not naming (`Scripts/CharacterModel.cs:96`, `:288`, `:329`; `Scripts/Crafting/CraftingSession.cs:44`; `Scripts/ItemFacts.cs:74`). Weapon ids containing "pistol" or "rifle" choose the skill and the ammo rule (`Scripts/Combat/WeaponBallistics.cs:78-84`, `Scripts/Combat/BermsBallistics.cs:98-104`).
2. **Every pack change goes through one transaction.** `ShopModel.TryApply` validates credits, stock, stack caps and the three capacity limits against one snapshot and commits once (`Scripts/ShopModel.cs:57-98`). `CharacterModel.Commit` computes the future stats first, then applies inventory and equipment together, then raises `Changed` once (`Scripts/CharacterModel.cs:302-318`). New drag-and-drop, equip, compare or quick-slot code must call `CanEquip`/`TryEquip`, `TryUnequip`, `TryMove`, `CanInstallModification`/`TryInstallModification`, `TryRemoveModification`, `TryUpgradeImplant`, `CraftingModel.CanFit`/`TryFit`/`TryRemove`, and show the returned reason. Do not move quantities directly.
3. **`Changed` fires after the commit and only on success.** Tests count it (`Tests/Editor/CharacterModificationTests.cs:97-109`). Listeners inside a `Changed` handler see the final state. Do not call model methods that raise `Changed` from inside your own `Changed` handler without a guard (`PlayerCombat` defers the sling grant for this reason, `Scripts/Combat/PlayerCombat.cs:302-313`).
4. **Reason strings are asserted by tests and shown to players.** "Requires Strength 12." style text (`Tests/Editor/CharacterModelTests.cs:64`), `stack_full` (`:78`), "carrying capacity" (`:122`), "slot capacity" (`Tests/Editor/CharacterModificationTests.cs:155`, `:161`), "Intellect 11" (`:144`), the condition label containing "jammed" (`Tests/Editor/WeaponConditionTests.cs:94`). Note the mix: `ShopModel` returns codes (`stack_full`, `insufficient_credits`), `CharacterModel` returns sentences, `CraftingModel` returns codes that `CraftingText` turns into sentences. A new screen must translate codes, not print them.
5. **`WeaponConditionTests.PanelsShowConditionAndTheRepairAndOverhaulActions` builds the old UI.** It clones `Assets/AthenHill/UI/CityHUD.uxml`, constructs `FabricatorPanel(root, session, crafting)` and expects a `Label` named `fabricator-stat` containing "CONDITION 65 / 100" and a `Button` named `fabricator-overhaul` (`Tests/Editor/WeaponConditionTests.cs:220-231`). Removing those elements or that class breaks an Edit Mode test in my scope. Other tests likely do the same for other panels.
6. **Authored numbers are pinned by tests.** Pistol and rifle durability 100, pistol wear 0.15, repair amounts 30/20/12/6, repair tool `tool:screwdriver`, overhaul inputs `scrap_alloy` + `nanite:tier1` (`Tests/Editor/WeaponConditionTests.cs:50-63`, `:69`); the Warden Plate Carrier's weight 5.5, no trade, socket ids `outer_plate`, `inner_plate`, `lining`, plate +8 armour, liner +0.04 (`Tests/Editor/CharacterModificationTests.cs:71-96`); three implant sockets (`:42-49`); `CharacterState.version` 2 (`:128`).
7. **Core Lattice implants cannot be removed**, only replaced, and their capacity belongs to the slot (4.1). An inventory that lets the player drag the neural link, ocular display or wrist processor out to the pack will be refused; show them as fixed hardware.
8. **Requirements are tested without the item's own bonus** (`StatsBeforeFit`, `Scripts/CharacterModel.cs:195-200`; test `:61-66`). A comparison view that shows "you 14 / needs 12" must use the same rule or it will promise an equip that is refused.
9. **The `%` unit means a stored fraction.** Print ×100 only for `unit == "%"`; `nanoCostReduction` is a fraction with no unit (5.4). Weapon `criticalChance` is a percent while the character's is a fraction.
10. **Icons are USS classes.** Removing `CityHUD.uss` or `EquipmentIcons.uss` from a document, or renaming a class, silently blanks item art; the fallback is the backpack picture (1.6). `CityHud.iconClasses` must still contain every class in use or old pictures will not clear.
11. **Do not show what has no reader as if it mattered.** Stamina, the character's Nano stat, reload time, heat, projectile velocity, 19 skills and several resistances are numbers with no gameplay behind them (section 7). The player's nano is the weapon charge. Showing a Stamina bar or a magazine counter would be invented data, which the brief forbids.
12. **Two catalogs hold the pack item list.** `session.Shop.Spec(id)` (a clone, no `identifyBy`) and `session.catalog.items` (the asset). Both are read today; keep using whichever a given system already uses.
13. **Condition is per weapon type, quality is per slot or per count.** Do not design an inspection view that implies each cell has its own condition or quality; the data cannot answer that (1.4).
