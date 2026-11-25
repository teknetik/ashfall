# scan-world-data: what the game really knows about the things a player can look at

Read-only map of the current code, made 24 Nov 2026 on worktree `ashfall-interface` (branch `claude/ashfall-interface`, HEAD `bca667dff`).
Nothing was run in Unity. Scene and prefab facts come from reading YAML; where a value comes from YAML it says so.

**Path convention.** `A/` = `unity/AthenHill/Assets/AthenHill/`. Every `A/...:N` below is repo-relative with that prefix expanded, line N.

**Purpose.** The Lattice ocular HUD is to show "scan" information about colonists, droids, resources, merchants and the environment. This map lists
every field the game holds, the call that reads it, and what (if anything) stops the player knowing it today, so the new presentation shows only
true data and does not break gameplay, saves, input or tests.

---

## 0. Where the brief is wrong or loose

| Brief says | What is true |
|---|---|
| `A/Scripts/WorldInteractable.cs` | The file is `A/Scripts/Combat/WorldInteractable.cs`. |
| "ShopModel.cs (profiles and services)" | `ShopModel` is the **player's pack and wallet**, not a merchant (`A/Scripts/ShopModel.cs:6-20`; created once at `A/Scripts/GameSession.cs:120`). What a counter offers is `ShopProfile` in `A/Scripts/NpcDefinition.cs:13-41`, applied by `MerchantStock` in `A/Scripts/MerchantPanel.cs:12-28`. |
| FeralDroid "awareness" | There is no awareness or suspicion value. A droid has a discrete `DroidState` (`A/Scripts/Combat/FeralDroid.cs:11`), a boolean `Engaged` (`:241`) and a sight radius (`:119`). It either has not seen the player or is hostile. |
| LatticeModel "programs that scan or sense" | One program senses: Field Scan Ping (`A/Scripts/LatticeModel.cs:17`, run at `A/Scripts/Combat/PlayerCombat.cs:566-591`). It writes archive discoveries; it shows nothing on the HUD. EMP, Overcharge and Nano Repair are combat/heal verbs. Passive sensing is three *modules*, not programs (section 3.2). |
| "terminal" as one kind | Four different things: the Ward Lattice Jack (a point on `GameSession`, no component), the Berms `LatticeTerminal`, the `WardenWaystation` (walk-in trigger), and the three city "mission terminals", which are **decorative**: `A/Prefabs/MissionTerminal.prefab` contains no script at all. |
| Weather "temperature if any" | None. No temperature exists anywhere in `A/Scripts` (grep, section 6). |
| AGENTS.md: "128 pages" in the Slate archive | `A/Resources/Slate/index.json` holds 135 pages (87 open, 41 `recipe:`, 4 `scan:`, 1 each `npc:`, `signal:`, `terminal:`). |

---

## 1. One table per kind of thing

Columns: **Field** (what the game holds) · **Read it with** · **What gates knowing it today**.
"No gate" means the current HUD or data already exposes it to any player, or nothing reads it at all (stated which).

### 1.1 Colonist who talks (`NpcAgent` + `NpcDefinition`)

Twelve `NpcAgent`s are listed in `GameSession.npcs` in the saved scene (`A/Scenes/AthenHill.unity:553013-553025`); twelve definitions exist in
`A/Data/npc_*.asset` (brann, freight_daro, linn, mira, nadje, oren, ossa, pell, rell, tamsin, torr, vex).

| Field | Read it with | Gate today |
|---|---|---|
| Stable id (`npc_mira` …) | `agent.definition.id` (`A/Scripts/NpcDefinition.cs:45`) | none; internal |
| Display name | `agent.definition.displayName` (`A/Scripts/NpcDefinition.cs:45`); e.g. `A/Data/npc_ossa.asset:16` "Warden Ossa" | **No discovery gate.** The nametag is built for every agent at HUD start (`A/Scripts/CityHud.cs:148-157`) and shown within 34 m, on screen, with a clear camera ray (`A/Scripts/CityHud.cs:495-496`, `:647-654`). A never-met colonist's name is visible. |
| Role (free text) | `agent.definition.role` (`A/Scripts/NpcDefinition.cs:45`) | Same as name: second line of the nametag (`A/Scripts/CityHud.cs:155`) and the dialogue name plate (`A/Scripts/CityHud.cs:532`). |
| Counts for the four-colonist city visit | `agent.countsForCityVisit` (`A/Scripts/NpcAgent.cs:9`); scene: 4 true, 8 false | Drives the "!" tag and its 80 m range (`A/Scripts/CityHud.cs:494-495`, `:503`). |
| Has the player talked to them | Two stores. (a) `session.Spoken.Contains(id)`: **only** the four city-visit colonists (`A/Scripts/GameSession.cs:61`, `:182`). (b) `session.Device.HasDiscovery("npc:"+id)`: every colonist ever talked to (`A/Scripts/GameSession.cs:182`, `A/Scripts/LatticeModel.cs:165`). | Set by pressing E on them. Read today only by the Slate gate (`A/Scripts/Slate/SlatePanel.cs:99`). |
| Currently in conversation / barking | `agent.talking` (`A/Scripts/NpcAgent.cs:30`), `agent.barking` (`:32`), `session.ActiveNpc` (`A/Scripts/GameSession.cs:57`) | none |
| Keeps a workbench | `agent.workbench` (`A/Scripts/NpcAgent.cs:11`), a `CraftingStationMarker` | Reached by a dialogue choice with action `fabricator` (`A/Scripts/GameSession.cs:210-217`) or E at the bench. |
| Needs line of sight to talk | `agent.talkNeedsSight` (`A/Scripts/NpcAgent.cs:13`); scene: one agent (Torr) | `agent.CanBeTalkedTo(feet, player, mask)` (`A/Scripts/NpcAgent.cs:16-29`), tested by `A/Tests/Editor/TalkSightTests.cs`. |
| Dialogue openings and their conditions | `definition.entries` (`A/Scripts/NpcDefinition.cs:47`), resolved by `session.StartNode(def)` (`A/Scripts/GameSession.cs:86`) | `QuestConditions` expressions per entry (e.g. `A/Data/npc_ossa.asset:18-34`). This is the only "has something new to say" signal. |
| First-visit gift | `definition.firstVisitGift`, `firstVisitGiftCount` (`A/Scripts/NpcDefinition.cs:52-53`) | Given on first talk of a city-visit colonist (`A/Scripts/GameSession.cs:182`, `:189-196`). Must not be previewed. |
| What they can teach (identification) | `ItemSpec.identifyBy` = an NPC id (`A/Scripts/CityCatalog.cs:14`); `CraftingModel.NeedsIdentifying(itemId)` | Mechanism kept, unused in shipped data (`A/Tests/Editor/IdentifyTests.cs:8-12`). |

Values in the shipped assets (id · displayName · role): `npc_mira` Mira "Basic General" (`A/Data/npc_mira.asset:15-17`); `npc_torr` Torr
"Local fixer" (`A/Data/npc_torr.asset:15-17`; his later nodes are titled "Armourer", `:61`); `npc_ossa` "Warden Ossa" "West Gate watch"
(`A/Data/npc_ossa.asset:15-17`); `npc_nadje` Nadje "Karaveen trader" (`A/Data/npc_nadje.asset:15-17`); `npc_rell` "Warden Rell"
"Checkpoint sentry" (`A/Data/npc_rell.asset:15-17`); `npc_vex` Vex "Free Column guard" (`A/Data/npc_vex.asset:15-17`); brann "Salvage dealer";
tamsin "Field Supply"; linn "Elder of the hill"; pell "Node 07 tally clerk"; oren "water carrier"; freight_daro Daro "Karaveen caravan porter".

**Not held for any colonist:** faction, disposition, reputation, level, health, occupation as a typed value, schedule. Words like "Warden",
"Karaveen", "Free Column" occur only inside `displayName`, `role` and dialogue text.

### 1.2 Walker or resident (`AmbientWalker` + `NpcBarker`)

Eight `AmbientWalker`s and fourteen `NpcBarker`s are in the scene. Nadje, Pell and Oren are both walkers and `NpcAgent`s (they can be talked to);
Daro, Sel, Anso and the yard mechanic are walkers only.

| Field | Read it with | Gate today |
|---|---|---|
| Name (caption name) | `barker.DisplayName` (`A/Scripts/Npc/NpcBarker.cs:38`): the NPC definition's name if it has an agent, else `BarkSet.displayName` (`A/Scripts/Npc/BarkSet.cs:33`), else the GameObject name | Shown only as the speaker of a bark caption. Pure walkers get **no nametag** (nametags iterate `session.npcs` only, `A/Scripts/CityHud.cs:149`). |
| Speaker id | `barker.SpeakerId` (`A/Scripts/Npc/NpcBarker.cs:37`); e.g. `walker_daro`, `walker_sel`, `walker_anso`, `resident_oren` (`A/Data/Barks/*.asset:15`) | none |
| Is a pure walker | `barker.Walker` (`A/Scripts/Npc/NpcBarker.cs:33`) | none |
| At a work stop now | `walker.AtWork` (`A/Scripts/AmbientWalker.cs:36`), `barker.AtWork` (`A/Scripts/Npc/NpcBarker.cs:36`); the stop has a free-text `label` (`A/Scripts/AmbientWalker.cs:20`) | none; nothing shows it |
| Role / occupation | **None for pure walkers.** Daro "porter", Sel "nanofab technician", Anso "grower" exist only in AGENTS.md and bark text. The yard mechanic has no bark set and no name in data. | n/a |

### 1.3 Merchant (a colonist whose dialogue offers a counter)

| Field | Read it with | Gate today |
|---|---|---|
| Is a merchant at all | **Not** `definition.shop != null` (see hazard H6). Truth is: some `DialogueChoice.action == "shop"` in `definition.nodes` (`A/Scripts/NpcDefinition.cs:8`). In shipped data: Mira, Brann, Tamsin, Nadje. | none |
| Counter title and subtitle | `definition.shop.title`, `.subtitle` (`A/Scripts/NpcDefinition.cs:15`); e.g. `A/Data/npc_nadje.asset:93-94` | Shown after choosing the shop option (`session.ActiveShop`, `A/Scripts/GameSession.cs:115`). |
| Service: sells supplies and equipment | `shop.supplies` + `shop.stockTags` / `excludeTags` (`A/Scripts/NpcDefinition.cs:16-22`), test `shop.Stocks(item)` (`:33-40`) | none |
| Service: sells crafting parts | `shop.parts` (`A/Scripts/NpcDefinition.cs:17`), item test `ShopModel.SellsAsPart` (`A/Scripts/ShopModel.cs:37`) | none |
| Service: buys raw salvage | `shop.salvage` (`A/Scripts/NpcDefinition.cs:18`), `ShopModel.BuysAsSalvage` (`A/Scripts/ShopModel.cs:34`) | none |
| Service: magazine shelf (schematics) | `shop.magazines` (`A/Scripts/NpcDefinition.cs:24`) | none |
| Service: buys hand-made goods | `shop.buysMade` tags, `shop.BuysMade(item)` (`A/Scripts/NpcDefinition.cs:26-32`) | none |
| Service: keeps a workbench | `agent.workbench` (1.1); action `fabricator` in dialogue (Brann, Torr) | none |
| Service: housing lease | Dialogue action `lease_home` (`A/Scripts/GameSession.cs:205-209`), Linn only | Flag `home_asked` / `home_leased` |
| Stock levels, opening hours, prices by trader | **Do not exist.** Prices are per item (`ItemSpec.buyPrice/sellPrice/partsPrice`, `A/Scripts/CityCatalog.cs:9`, `:18`); stock is infinite; shops never close. | n/a |

Shipped profiles (YAML): Mira supplies+parts+salvage, excludes `field_supply_only` and `provisions_only` (`A/Data/npc_mira.asset:75-85`);
Brann parts+salvage, buys `made:weapon`, `made:component`, `made:armour`; Tamsin supplies tagged `field_supply`, magazines, buys `made:pack`;
Nadje supplies tagged `provisions` (`A/Data/npc_nadje.asset:92-101`).

### 1.4 Droid, hound or hostile scavenger (`FeralDroid` + `DroidThreat` + `DroidWeakPoint` + `LootSource`)

Every hostile is a `FeralDroid`, including the organic ones. Shipped prefabs (YAML, `A/Prefabs/OuterBerms/*.prefab`, `A/Prefabs/BurnZones/*.prefab`):

| displayName | kind | attack | organic | level | XP | max HP | armour (FeralDroid / DroidThreat) | weak point (label ×mult) | loot table |
|---|---|---|---|---|---|---|---|---|---|
| Feral worker droid | Walker | Melee | no | 1 | 12 | 130 | 0 / 0 | optic ×1.5 | loot_feral_worker_droid |
| Feral scrap drone | Hover | Melee | no | 1 | 8 | 75 | 0 / 0 | optic ×1.5 | loot_feral_scrap_drone |
| Feral gunner droid | Walker | Ranged | no | 2 | 25 | 150 | 0 / 2 | optic ×1.5 | loot_feral_gunner |
| Feral lancer drone | Hover | Ranged | no | 2 | 30 | 95 | 0 / 2 | optic ×1.5 | loot_feral_lancer |
| Scrap Reaper | Walker | Melee + lunge | no | 3 | 60 | 400 | 14 / 0 | optic ×1.25 | loot_scrap_reaper |
| Post Sentinel | Wheeled | Ranged | no | 3 | 70 | 560 | 14 / 0 | optic ×1.25 | loot_post_sentinel |
| Depot Foreman (variant of the worker) | Walker | Melee + slam every 3rd | no | 3 | 150 | 1400 | ? / 4 | optic ×1.25 | loot_depot_foreman |
| Cinder hound | Walker | Melee | **yes** | 1 | 10 | 55 | 0 / 0 | head ×1.5 | loot_cinder_hound |
| Berms scavenger (blade) | Walker | Melee | **yes** | 2 | 22 | 110 | 0 / 0 | head ×1.5 | loot_berms_scavenger |
| Berms scavenger (gun) | Walker | Ranged | **yes** | 2 | 25 | 95 | 0 / 0 | head ×1.5 | loot_berms_scavenger |

(Foreman overrides at `A/Prefabs/OuterBerms/FeralDepotForeman.prefab:32-33`, `:76-77`, `:232-237`, `:520-529`. The two armour columns are two
different serialized fields: hazard H4.)

| Field | Read it with | Gate today |
|---|---|---|
| Display name | `droid.displayName` (`A/Scripts/Combat/FeralDroid.cs:28`) | Shown on the health bar only when the droid is alive **and** (damaged **or** not Idle/Returning), on screen, within `enemyBarDistance` 32 m (`A/Scripts/Combat/CombatHud.cs:21`, `:498-499`). No line-of-sight test: the bar draws through walls. An undisturbed droid shows nothing. |
| Locomotion class | `droid.kind` : `DroidKind { Walker, Hover, Wheeled }` (`A/Scripts/Combat/FeralDroid.cs:8`, `:27`) | Never shown. Recorded per kind by Field Scan as `scan:walker` / `scan:hover` / `scan:wheeled` (`A/Scripts/Combat/PlayerCombat.cs:586`). |
| Organic (flesh, not a machine) | `droid.organic` (`A/Scripts/Combat/FeralDroid.cs:38`) | Never shown. EMP does nothing to it (`:476`); Field Scan skips it (`A/Scripts/Combat/PlayerCombat.cs:572`). |
| Melee or ranged | `droid.attackMode` (`A/Scripts/Combat/FeralDroid.cs:127`), `droid.Ranged` (`:257`) | Never shown. |
| Behaviour state | `droid.State` : `DroidState { Idle, Alert, Chase, Windup, Recover, Stagger, Returning, Dead, Firing, LungeTell, Lunge }` (`A/Scripts/Combat/FeralDroid.cs:11`, `:227`) | Shown only as the world tell: optic glow and eye light (`:430-434`, `:869-898`), aim laser (`:548-553`). |
| Hostile to the player now | `droid.Engaged` (`A/Scripts/Combat/FeralDroid.cs:241`, private `Hostile` at `:353`) | Implied by the bar appearing. |
| Dormant far away | `droid.FarIdle` (`A/Scripts/Combat/FeralDroid.cs:243`) | none; internal cost saving |
| Health now / max | `droid.Health.Current`, `.max`, `.Fraction`, `.Alive` (`A/Scripts/Combat/Health.cs:9`, `:16-18`) | Bar fill, same gate as name (`A/Scripts/Combat/CombatHud.cs:504`). |
| Design level | `droid.GetComponent<DroidThreat>().level` (`A/Scripts/Combat/DroidThreat.cs:65`) | Never shown as a number. |
| Threat tier relative to **this** player | `DroidThreat.Tier(droid, combat)` → `ThreatTier { Easy, Normal, Danger }` (`A/Scripts/Combat/DroidThreat.cs:5`, `:79`); the numbers behind it in `DroidThreat.Estimate` → `ThreatEstimate` (`:7-13`, `:81-134`) | The bar **tint** (grey / green / red) is applied to every visible bar with no module check (`A/Scripts/Combat/CombatHud.cs:491-495`, `:524-532`). The **text** "LOW / MODERATE / HIGH THREAT" needs `Device.Has(LatticeCapability.ThreatAnalysis)` (`:512-518`, `:522`). Minimap droid dots carry the tier and need Minimap tier ≥ 2 (`A/Scripts/Map/LatticeSensors.cs:85-93`). |
| Armour | Real mitigation: `droid.armour`, `droid.EffectiveArmour` (`A/Scripts/Combat/FeralDroid.cs:60`, `:250`). Tier rule and player shots: `DroidThreat.armour` (`A/Scripts/Combat/DroidThreat.cs:69`, `A/Scripts/Combat/PlayerCombat.cs:712`). | Never shown. |
| EMP-stripped now | `droid.EmpDisrupted`, `droid.ActiveArmourStrip` (`A/Scripts/Combat/FeralDroid.cs:248-249`) | Bar name gains " · EMP" (`A/Scripts/Combat/CombatHud.cs:508`). |
| Weak point | `droid.GetComponent<DroidWeakPoint>()`: `label` ("optic" / "head"), `damageMultiplier`, `Centre`, `WorldRadius`, `Hits` (`A/Scripts/Combat/DroidWeakPoint.cs:14-24`, `:33-43`) | Never shown before a hit. After a hit: critical marker, and `combat.LastHit.zone` holds the label (`A/Scripts/Combat/PlayerCombat.cs:724`). |
| Next strike is a heavy slam | `droid.Slamming` (`A/Scripts/Combat/FeralDroid.cs:238`) | World tell only (brighter glow, `:883`). |
| Attack ranges and damage | public tuning fields: `aggroRadius`, `leashRadius`, `attackRange`, `strikeDamage`, `fireRange`, `preferredRange`, `boltDamage`, `burstCount`, `slamDamage`, `slamRadius`, `lungeDamage` (`A/Scripts/Combat/FeralDroid.cs:31-33`, `:44`, `:89`, `:133-138`) | Never shown. |
| Current sight radius (weather-adjusted) | `droid.SightRadius` (`A/Scripts/Combat/FeralDroid.cs:119`) | Never shown. |
| Home point | `droid.Home` (`A/Scripts/Combat/FeralDroid.cs:226`) | Never shown. |
| What it drops | `droid.GetComponent<LootSource>().lootTableId` (`A/Scripts/Crafting/LootSource.cs:13`) → `CraftingCatalog.lootTables` entries with chance, quantity range, pity (`A/Scripts/Crafting/CraftingCatalog.cs:108-120`) | Not shown in the world. The Slate part pages list "Found at" places and are open (section 3.3). |
| Head position for a label | `droid.BarAnchor` (`A/Scripts/Combat/FeralDroid.cs:235`) | n/a |
| Which group it belongs to | parent `DroidEncounter`: `displayName`, `Total`, `Remaining`, `Cleared`, `Spawned`, `Parked`, `Leader` (`A/Scripts/Combat/DroidEncounter.cs:15`, `:35-42`) | Group names ("Scrap Reaper pack", "Gunner nest · relay knoll") are never shown to the player; only QA reads them (`A/Scripts/BurnZones/BurnQa.cs:31`). `Cleared` dims the compass site (`A/Scripts/Combat/BermsCompassPoint.cs:20`). |
| Scavenger disposition (burn-zone claims) | `BurnClaim.Warned`, `.Provoked`, `.Grace` vs `graceSeconds` (`A/Scripts/BurnZones/BurnClaim.cs:9`, `:13-15`) | Radio line and a notice when warned (`:46`). This is the only "not yet hostile" disposition in the game. |

**Not held:** faction, a "type" such as Logistics/Courier, neutral or friendly machines (the Berms mining droid in Ward is an `ActorAnimation`
prop, not a `FeralDroid`), battery, model number, kill count per kind.

### 1.5 Salvage node: scrap heap, carcass, crate, strongbox (`SalvageNode`)

All 41 in the scene are instances of one prefab (`A/Prefabs/OuterBerms/SalvageHeapNode.prefab:50-70`) with per-instance names and loot tables.
"Scrap heap", "Mining droid carcass", "Caravan strongbox", "Warden arms crates", "Fallen drone" are the **same component**; the only
difference is two strings.

| Field | Read it with | Gate today |
|---|---|---|
| Name | `node.displayName` (`A/Scripts/Loot/SalvageNode.cs:11`); scene overrides e.g. "Roadside scrap", "Pump-house strongbox", "Reaper cache" | Shown inside the E prompt when within range 2.6 m (`readyPrompt`, `:19`; prefab `:50-51`). |
| Loot table | `node.lootTableId` (`A/Scripts/Loot/SalvageNode.cs:12`); scene uses `loot_scrap_heap` (prefab default), `loot_berms_outer`, `loot_nextlevel_crate`, `loot_drone_wreck`, `loot_wreck_carcass`, `loot_nextlevel_strongbox`, `loot_berms_outpost`, `loot_scavenger_camp`, `loot_caravan_strongbox` | Never shown. |
| State | `node.Search.State` : `SalvageNodeState { Ready, Searching, Depleted }` (`A/Scripts/Loot/LootBook.cs:169`, `:175`) | Ready light and motes (`A/Scripts/Loot/SalvageNode.cs:73-80`); prompt text. |
| Search progress 0..1 | `node.Progress` (`A/Scripts/Loot/SalvageNode.cs:31`); the one being searched: `SalvageNode.Searching` (`:29`) | HUD search bar while searching. |
| Time until it can be searched again | `node.Search.RespawnRemaining(Time.time)` (`A/Scripts/Loot/LootBook.cs:185`) | In the depleted prompt (`A/Scripts/Loot/SalvageNode.cs:67-71`). |
| Search time, respawn time | `node.searchSeconds` 1.2 s, `node.respawnSeconds` 270 s (`A/Scripts/Loot/SalvageNode.cs:13`, `:15`) | none |
| **Contents** | **Do not exist until the search completes.** The roll happens at `A/Scripts/Loot/SalvageNode.cs:63` → `CraftingSession.SearchHeap` → `Loot.Roll(table)` (`A/Scripts/Crafting/CraftingSession.cs:255-259`). | n/a (hazard H10) |
| **Material / composition** | **Does not exist.** No material enum, no tag on the node. | n/a |

### 1.6 Salvage cache: the glowing drop at a wreck or beside a heap (`SalvageCache`)

| Field | Read it with | Gate today |
|---|---|---|
| Exists nearby | static `SalvageCache.Active` (`A/Scripts/Loot/SalvageCache.cs:47`) | Minimap salvage dots need Minimap tier ≥ 2 and `SensorRange` (`A/Scripts/Map/LatticeSensors.cs:101-107`). |
| Contents (already rolled) | `cache.Contents.Stacks` (item id + quantity), `.Empty`, `.Quantity(id)` (`A/Scripts/Loot/SalvageCache.cs:44`, `A/Scripts/Loot/LootBook.cs:103-123`) | Shown in the loot window after E (`A/Scripts/Loot/SalvageCache.cs:84-90`). The prompt shows only the stack count (`:38`, `:109`). |
| Best rarity inside | `cache.Rarity` : `ItemRarity { Common, Uncommon, Rare }` (`A/Scripts/Loot/SalvageCache.cs:46`, `:103`) | Already visible to everyone as the glow colour (`:95-99`). |
| Where it came from | `cache.Source` (a droid's or heap's display name) (`A/Scripts/Loot/SalvageCache.cs:45`) | Not shown in the world. |
| Age / expiry | `cache.SpawnedAt`, `cache.lifetimeSeconds` (600 s set by `A/Scripts/Crafting/CraftingSession.cs:21`, `:189`) | Not shown. |
| Per-item facts | `session.Shop.Spec(itemId)` → `ItemSpec` name, description, rarity, tags, weightKg, sellPrice (`A/Scripts/CityCatalog.cs:7-21`) | none |

### 1.7 Locked cache (`LockedSalvageCache`), three in the scene

| Field | Read it with | Gate today |
|---|---|---|
| Name | `cache.displayName` (`A/Scripts/Berms/LockedSalvageCache.cs:95`): "Padlocked Warden Crate", "Powered Salvage Locker", "Warden Cipher Crate" | E prompt at range 2.8 m (scene YAML). |
| Lock type | `cache.lockType` : `CacheLockType { Padlock, JunctionBox, CipherCrate }` (`A/Scripts/Berms/LockedSalvageCache.cs:6`, `:96`) | Told by the prompt (`:228-234`). |
| What opens it | `cache.requiredItemId` + `requiredItemCount` (junction box), `cache.requiredCipherCode` (cipher) (`A/Scripts/Berms/LockedSalvageCache.cs:99-102`) | The item name is told only after a failed E (`:191-196`). The cipher code itself must never be shown: it is learned from a `FieldDataSlate` (flag `cipher:<code>`, `A/Scripts/Berms/FieldDataSlate.cs:43-46`). |
| Unlocked / looted | `cache.Unlocked`, `cache.Looted` (`A/Scripts/Berms/LockedSalvageCache.cs:112-113`); saved as flags `cache_open:<id>`, `cache_looted:<id>` (`:16-17`, `:27-28`) | Lock visual and status light (`:221-222`). |
| Loot table | `cache.lootTableId` (`A/Scripts/Berms/LockedSalvageCache.cs:97`) | Never shown; rolled on loot (`:212`). |

### 1.8 Burn-zone salvage and loose pieces (`BurnSalvage`, `BurnPiece`), 22 nodes in the scene

| Field | Read it with | Gate today |
|---|---|---|
| Name and verb | `node.title`, `node.verb` (Pry / Scrape / Unbolt / Strip / Cut / Break / Extract / Pull / Force) (`A/Scripts/BurnZones/BurnSalvage.cs:10`) | Prompt "E · Inspect the …" at 2.2 m (scene YAML). |
| What it yields | `node.pieceItem` (an item id) × `node.count`, or `node.lootTable` for a locker (`A/Scripts/BurnZones/BurnSalvage.cs:12-14`) | **Gated by inspection.** First E, or holding Z on it, sets `Inspected` and opens the card (`:82`, `A/Scripts/BurnZones/BurnInspect.cs:42`, `:61`). Card text from `node.State()`: pieces left, kilograms, effort, loudness, whether it fits the pack (`A/Scripts/BurnZones/BurnSalvage.cs:165-177`). |
| Authored description | `node.read` (`A/Scripts/BurnZones/BurnSalvage.cs:17`) | On the inspection card. |
| Effort and noise | `node.seconds`, `node.noise`, `node.Loudness` ("quiet" / "noisy" / "loud") (`A/Scripts/BurnZones/BurnSalvage.cs:15`, `:163`) | In the prompt after inspection (`:160`). |
| Locked until the pocket is quiet | `node.requiresClear` and `zone.Quiet` (`A/Scripts/BurnZones/BurnSalvage.cs:18`, `:83`) | Prompt and card. |
| Progress, being worked, finished, loose pieces | `node.Progress`, `.Holding`, `.Finished`, `.Loose`; static `BurnSalvage.Current`, `.Working` (`A/Scripts/BurnZones/BurnSalvage.cs:29-34`, `:54-55`) | Work bar (`A/Scripts/BurnZones/BurnHud.cs:125-128`). |
| Loose piece item and weight | `piece.ItemId` (`A/Scripts/BurnZones/BurnPiece.cs:13`); prompt "E · Lift <name> (<kg> kg)" (`:22`) | none |

### 1.9 Crafting station (`CraftingStationMarker`), four in the scene

| Field | Read it with | Gate today |
|---|---|---|
| Station id | `marker.stationId` (`A/Scripts/Crafting/CraftingStationMarker.cs:9`): `station_field_fabricator` (twice: the gate tool cart and Brann's bench), `station_armour_bench`, `station_fabrication_bench` | none |
| Title, subtitle | `marker.title`, `marker.subtitle` (`A/Scripts/Crafting/CraftingStationMarker.cs:11-12`) | Heads the fabricator window; the E prompt is the `WorldInteractable.prompt` (ranges 1.7 to 2.4 m in the scene). |
| Station name and tools | `CraftingCatalog.stations[]` : `CraftStation { id, name, tools[] }` (`A/Scripts/Crafting/CraftingCatalog.cs:100`) | none |
| A hands-on job is due here | `CraftingSession.UseStation(marker)` decides (`A/Scripts/Crafting/CraftingStationMarker.cs:17-23`) | Has side effects: do not call it to probe. |
| Open station right now | `session.ActiveStation`, `session.ActiveStationId` (`A/Scripts/GameSession.cs:52-54`) | none |

### 1.10 Terminal, relay, post, slate, board

| Thing | Fields and reads | Gate today |
|---|---|---|
| Ward Lattice Jack | No component. `session.latticePoint` + `session.latticeRange` 3.15 m (`A/Scripts/GameSession.cs:46-47`; scene YAML `latticeRange: 3.15`). Prompt "E · Use Lattice Jack" (`:177`). Linked once: `session.linked` (`:65`). | none |
| Ring Gate | `session.ringPoint` is **unassigned in the saved scene** (`ringPoint: {fileID: 0}`), so `NearRing` (`A/Scripts/GameSession.cs:175`) is always false and its prompt and notice are dead code. | n/a |
| Berms Lattice Terminal (`LatticeTerminal`, 1 in scene, id `berms_mid`) | `terminalId`, `displayName`, `requiredKeyId` (`A/Scripts/Combat/LatticeTerminal.cs:137-139`); `Unlocked`, `HasKey`, `TravelArmed`, `MapId` (`:163-167`); static `All` (`:154`); blocked while any droid is engaged: `LatticeTerminalLogic.AnyDroidEngaged()` (`:35-45`) | Prompt text from `LatticeTerminalLogic.PromptText` (`:66-73`), range 3.2 m. Using it records `terminal:<id>` on the device (`:240-242`), which opens the `records/waystation` Slate page. |
| Warden waystation (`WardenWaystation`, 1) | `id`, `displayName`, `discoverRadius` (10 default, 11 in scene) (`A/Scripts/Combat/WardenWaystation.cs:10-16`); `Found`, `Flag` = `waystation:<id>` (`:22-23`); static `All` (`:21`) | Found by walking within the radius (`:38-43`). |
| Warden post at a burn zone | `zone.post` (a `WorldInteractable`), `zone.warning`, `zone.tier` (`A/Scripts/BurnZones/BurnZone.cs:14`, `:23-24`) | Read with E at 2.3 m; plays as a radio line (`:388-391`). |
| Checkpoint notice (`CheckpointNotice`, 1) | `speaker`, `message` (`A/Scripts/Combat/CheckpointNotice.cs:9-10`) | E at 2 m. |
| Field data slate (`FieldDataSlate`, 6) | `slateId`; catalog entry: Title, Author, LocationHint, Body, CipherCode, CipherTargetCacheId (`A/Scripts/Berms/FieldDataSlate.cs:10-20`, `:188`) | Read with E at 2.6 m; sets `slate:<id>` and `cipher:<code>` flags (`:42-46`, `:177`). |
| Contract board (`BermsContractBoard`) | `boardId`, `issuerFilter`; tracker `Active`, `Progress`, `CanTurnIn` (`A/Scripts/Berms/BermsActivities.cs:510-516`, `:611-613`) | Prompt text. |
| Range reset station | No readable state (`A/Scripts/Combat/RangeResetStation.cs:5-18`). | E at 1.8 m. |
| City mission terminals (3) | **Nothing.** `A/Prefabs/MissionTerminal.prefab` has no scripts. | n/a |

### 1.11 Door and home

| Field | Read it with | Gate today |
|---|---|---|
| Home name | `home.displayName` "Container home" (`A/Scripts/Home/WardHome.cs:11`) | Stash window subtitle. |
| Leased | `home.Leased` = flag `home_leased` (`A/Scripts/Home/WardHome.cs:9`, `:27`) | Linn's dialogue. |
| Lease price, locker slots | `home.leasePrice` 40, `home.lockerSlots` 60 (`A/Scripts/Home/WardHome.cs:13`, `:15`) | Linn's line names the price. |
| Door locked / how far open | `door.Locked`, `door.OpenFraction` (`A/Scripts/Home/HomeDoor.cs:23-24`); opens within `openDistance` 2.4 m (`:16`, `:38-39`) | Locked notice text `door.lockedNotice` on E (`:20`, `:34`). |
| Locker and bunk | `home.locker`, `home.bunk` (`WorldInteractable`s, enabled once leased) (`A/Scripts/Home/WardHome.cs:20-22`, `:46-47`) | Lease. |
| Any other door | **None.** Shop doors, gates and the other container homes have no door component; they are static geometry with colliders. | n/a |

### 1.12 Hazard zone

| Thing | Fields and reads | Gate today |
|---|---|---|
| Burn zone pocket (`BurnZone`, 2: "The Cinderline" tier 2 radius 23, "The Bloomworks" tier 4 radius 27) | `id`, `title`, `tier`, `radius` (`A/Scripts/BurnZones/BurnZone.cs:13-15`); `Quiet`, `Inside`, `Distance`, `Noise`, `Responded`, `Responders` (`:67-74`); static `BurnZone.All`, `BurnZone.Current` (`:51-53`); arrays `hazards`, `salvage`, `encounters`, `claims` (`:18-21`) | Status line shows the title and "QUIET FOR NOW" / "HOSTILE" only when inside (`A/Scripts/BurnZones/BurnHud.cs:105-106`; `Inside` = within radius + 2 m, `A/Scripts/BurnZones/BurnZone.cs:167`). Minimap ring needs Minimap tier ≥ 2 (`A/Scripts/Map/LatticeSensors.cs:94-100`). `Noise` is never shown. |
| Single hazard (`BurnHazard`, 18) | `id`, `title`, `kind` : `BurnHazardKind { Heat, Fire, Jet, Gas, Nanite, Span, Overhead }` (`A/Scripts/BurnZones/BurnHazard.cs:8-9`, `A/Scripts/BurnZones/BurnRules.cs:7`); `read` (authored text, `:10`); `radius`, `inner`, `height`, `intensity` (`:11-12`); cycle `off/warn/on` (`:18`); `rings` dose bands (`:20`); `weakKg`, `dwell` (`:22`); live `Phase` : `BurnCycle { Off, Warn, On }`, `Condition` : `BurnCondition { Sound, Weak, Failing }`, `HasFallen`, `Giving` (`:37-40`); `Focus`, `FocusRadius` (`:51-52`); ready-made text `State()` (`:242-258`) and short `Tag()` (`:259`) | **Gated by Inspect.** Hold Z (`Inspect` action, `A/Data/Controls.inputactions:256`, bound to `<Keyboard>/z` `:664`) on it for `inspectSeconds` 0.7 s within `inspectRange` 16 m (`A/Scripts/BurnZones/BurnRules.cs:42`, `A/Scripts/BurnZones/BurnInspect.cs:44-62`). Then a card for 7 s (`:65`) and a persistent tag within 18 m (`A/Scripts/BurnZones/BurnHud.cs:17`, `:179-199`). The known set is `inspect.Known` (`A/Scripts/BurnZones/BurnInspect.cs:25`), cleared on a new sortie (`:38`), **not saved**. Without inspection the player has only the particle tells and sounds. |
| Player's exposure | `expedition.Heat` 0..100, `expedition.Dose` 0..100, `expedition.Burning`, `expedition.Choking`, `expedition.HealCeiling`, `expedition.TreatmentsLeft`, `expedition.Outside` (`A/Scripts/BurnZones/Expedition.cs:46-61`, `:97`) | Shown while outside Ward (`A/Scripts/BurnZones/BurnHud.cs:117-120`). Heat hurts from 70 (`A/Scripts/BurnZones/BurnRules.cs:17`). |
| Contamination band underfoot | `BurnMath.Band(h.rings, distance)` 0 clean, 1 glitter, 2 amber, 3 black glass (`A/Scripts/BurnZones/BurnRules.cs:72-77`) | Audio crackle only (`A/Scripts/BurnZones/BurnZone.cs:289-301`). |
| Resistances | `expedition.Resistance("thermalResistance" | "toxinResistance" | "nanoResistance")`, capped at 0.75 (`A/Scripts/BurnZones/Expedition.cs:101-107`) | Character sheet only. |
| Scavenger claim | `BurnClaim.radius` 10, `graceSeconds` 6, `Warned`, `Provoked`, `Grace` (`A/Scripts/BurnZones/BurnClaim.cs:9-15`) | Radio warning. |
| Tier-3 danger areas | `BermsDangerAtmosphere.dangerZones[]` : id, displayName, center, radius, tier, warningLine (`A/Scripts/Combat/BermsDangerAtmosphere.cs:14-21`); `ActiveZoneId`, `CurrentThreat` 0..1 (`:212-213`) | A radio warning on entry; ash and crackle. `CurrentThreat` is an atmosphere driver, not a measured quantity. |
| Dust front | section 5 | Ossa's radio line once per front (`A/Scripts/Weather/WeatherDirector.cs:199-214`). |

### 1.13 Landmark or site

| Thing | Fields and reads | Gate today |
|---|---|---|
| Map place (`MapPlace`) | `id`, `name`, `kind` : `MapPlaceKind { Gate, Landmark, Shop, Service, Home, BermsPlace, Site, Waystation }`, `Position`, `radius` (`A/Scripts/Map/WorldMapData.cs:11`, `:14-26`); all places: `session.Map.Places` (`A/Scripts/Map/WorldMap.cs:88-95`) | `session.Map.Shown(place)` (`A/Scripts/Map/WorldMap.cs:151-163`): city and gate places always (19 city places `A/Scripts/Map/WorldMapData.cs:142-163`, 3 Berms places `:165-170`); Home once leased; Sites and Waystations once discovered. |
| Site discovery | `session.Map.Discovered(id)` (`A/Scripts/Map/WorldMap.cs:166`), `session.Map.DiscoveredIds` (`:34`) | Standing within `siteRadius` 55 m, horizontal (`A/Scripts/Map/WorldMap.cs:16`, `:67`; `A/Scripts/Map/WorldMapMath.cs:126-130`); or a survey cairn; the machine depot only once the primer reaches its Depot step (`A/Scripts/Map/WorldMapData.cs:59`). Saved in `MapState.discovered` (`:9`). |
| Site cleared of droids | `session.Map.Cleared(place)` (`A/Scripts/Map/WorldMap.cs:165`) | Compass dim, map. |
| Compass point (`BermsCompassPoint`, 20: 18 sites, the waystation, West Gate) | `displayName`, `kind` : `Kind { Site, Waystation, Gate }`, `maxDistance` 650, `Shown`, `Cleared`; static `All` (`A/Scripts/Combat/BermsCompassPoint.cs:10-20`) | **Not gated by map discovery.** While in the Berms every site within 650 m and ±92° is a compass tick, and the one within 7° of centre is named with its distance (`A/Scripts/Combat/CombatHud.cs:231-251`, `:278`). So an undiscovered site's name is already readable on the compass. |
| Survey cairn (`SurveyCairn`, 3) | `cairnId`, `displayName`, `surveyRadius` 140, `Surveyed` (flag `cairn:<id>`); static `All` (`A/Scripts/Berms/SurveyCairn.cs:61-70`) | E at 3 m marks every allowed site within 140 m (`:100-135`). |
| Freight investigation point (`FreightPoint`, 10) | `action` : `FreightAction`, `targetLabel` (`A/Scripts/Berms/FreightPoint.cs:7`, `:12-13`) | Each point is enabled only while its story flags hold (`:35-68`). `targetLabel` strings such as "FREIGHT SEAL BOX" exist in the scene. |
| Distress beacon | `signalId`, `displayName`, `triggerRadius` 115, `arrivedRadius` 14 (`A/Scripts/Berms/BermsActivities.cs:58-65`) | Radio pings with bearing and range inside the trigger radius (`:99-102`). |
| Tracked mission target | `session.Journal.Tracked` → `target`, `targetLabel`, `droid` (read at `A/Scripts/Combat/CombatHud.cs:409-413`); `session.Map.Tracked(out mission)` (`A/Scripts/Map/WorldMap.cs:188`) | On-screen within 60 m, edge-pinned to 400 m (`A/Scripts/Combat/CombatHud.cs:25`, `:406`, `:421-430`). |
| Hill tree, city-visit objective | `session.hillPoint`, `hillRadius` 7, `visitedHill` (`A/Scripts/GameSession.cs:46-47`, `:65`, `:164`) | none |
| Region / area name for "where am I" | **No field.** Available truths: `combat.InBerms` (x < −58.3, `A/Scripts/Combat/PlayerCombat.cs:34`, `:89`), `BurnZone.Current?.title`, `BermsDangerAtmosphere.ActiveZoneId`, nearest shown `MapPlace`. | n/a |

---

## 2. The five places "what the player knows" is stored

A scan card that respects "only what was legitimately discovered" has exactly these ledgers to consult. All are saved except where noted.

| Ledger | API | Holds | Written by |
|---|---|---|---|
| Lattice discoveries | `session.Device.HasDiscovery(id)` / `.Discover(id)` (`A/Scripts/LatticeModel.cs:165-170`); saved as `LatticeState.scannedIds` (`:12`, `:173-177`) | `npc:<npcId>` (talked to), `terminal:<id>` (used), `scan:walker|hover|wheeled`, `scan:north_dunes_wreck` (Field Scan), `signal:identity_conflict` (story beat) | `A/Scripts/GameSession.cs:182`, `A/Scripts/Combat/LatticeTerminal.cs:242`, `A/Scripts/Combat/PlayerCombat.cs:586-587`, `A/Scripts/Map/LatticeSensors.cs:69` |
| Story flags | `session.HasFlag(id)` / `SetFlag` (`A/Scripts/GameSession.cs:63`, `:105-110`) | `waystation:<id>`, `cairn:<id>`, `cache_open:` / `cache_looted:<id>`, `slate:<id>`, `cipher:<code>`, `home_leased`, freight flags, dialogue flags | many |
| Map discovery | `session.Map.Discovered(id)` (`A/Scripts/Map/WorldMap.cs:166`) | `site:<slug>`, `waystation:<id>`, `lattice:<terminalId>` | walking, cairns |
| Known recipes | `CraftingSession.Model.Knows(recipeId)` (used at `A/Scripts/Slate/SlatePanel.cs:97`) | schematics | pickups, magazines, dialogue |
| City-visit conversations | `session.Spoken` (`A/Scripts/GameSession.cs:61`) | the four counted colonists only | `A/Scripts/GameSession.cs:182` |
| Hazards read this sortie (**not saved**) | `BurnInspect.Known` (`A/Scripts/BurnZones/BurnInspect.cs:25`); `BurnSalvage.Inspected` (`A/Scripts/BurnZones/BurnSalvage.cs:29`, reset by `ResetState` `:76`) | inspected hazards and nodes | hold Z / first E |

### 2.1 The Slate archive's idea of "discovered"

`SlateArchive` itself is pure: a page is open when its `gate` is empty or `Gate(gate)` returns true (`A/Scripts/Slate/SlateArchive.cs:45`, `:79`).
The live gate function is `SlatePanel.GateOpen` (`A/Scripts/Slate/SlatePanel.cs:89-105`):

| Gate prefix | Open when | Pages using it (`A/Resources/Slate/index.json`) |
|---|---|---|
| (empty) | always | 87: all 73 part/item pages, **all 9 place pages**, 4 guides, the index |
| `recipe:<id>` | `CraftingModel.Knows(id)` | 41 schematic pages |
| `place:<mapId>` | `session.Map.Discovered(id)` | **none shipped** |
| `npc:<id>` | `session.Spoken.Contains(id)` or the `npc:` discovery | `records/basic-general` (Mira) |
| `scan:<x>` | the `scan:` discovery | `records/walker`, `records/hover`, `records/wheeled`, `records/north-dunes-wreck` |
| `signal:<x>` | the discovery | `records/identity` |
| `terminal:<id>` | the discovery | `records/waystation` |

Locked `recipe:` and `place:` pages are still **listed** (title and `lockedHint` visible); locked `npc:` / `scan:` / `signal:` / `terminal:` pages
are hidden entirely until opened (`A/Scripts/Slate/SlateArchive.cs:48-53`, `:76`, `:97-100`).
The four `scan:` record pages each hold one sentence ("The field scan logged a machine moving on legs."): there is no bestiary data behind a
scan, only the fact that the kind was scanned.

### 2.2 Lattice modules and programs (what the implants can detect)

Catalog: `A/Resources/LatticeCatalog.asset` (7 entries). Capabilities: `LatticeCapability { None, Minimap, ThreatAnalysis, LegacySignal }`
(`A/Scripts/LatticeCatalog.cs:6`).

| id | kind | capability · tier | cost | starter | source | What it unlocks today |
|---|---|---|---|---|---|---|
| `cartography_mk1` | Module | Minimap · 1 | 2 | no | chip `cartography_chip_mk1` | The minimap at all (`A/Scripts/Map/MinimapView.cs:57-58`) |
| `tactical_sensor_mk2` | Module | ThreatAnalysis · 2 | 3 | no | chip `tactical_sensor_chip_mk2`, needs Mk I installed | Droid, burn-zone and salvage-cache contacts on the minimap (`A/Scripts/Map/LatticeSensors.cs:85-108`); the "… THREAT" text on enemy bars (`A/Scripts/Combat/CombatHud.cs:512`) |
| `legacy_signal_mk3` | Module | LegacySignal · 3 | 2 | no | discovery `signal:identity_conflict` | A signal contact near the charted depot or the conflict droid (`A/Scripts/Map/LatticeSensors.cs:109-126`) |
| `emp_pulse` | Program | none | 1 | **yes** | built in | EMP verb |
| `nano_overcharge` | Program | none | 1 | **yes** | built in | Overcharge verb |
| `field_scan_ping` | Program | none | 3 | no | chip `field_scan_chip` | Records machine kinds and the wreck in the archive |
| `nano_repair` | Program | none | 2 | no | chip `nano_repair_chip` | Heals from nano charge |

Reads: `device.Has(cap)`, `device.Tier(cap)` (a ThreatAnalysis module also counts as a Minimap tier, `A/Scripts/LatticeModel.cs:60-74`),
`device.Online(id)` (`:59`), `device.Status(id)` (`:120-128`), `device.CapacityUsed` / `CapacityMax` (`:31-32`), `device.SensorRange`
= 36 m + the `latticeSignalRange` stat (`:33`), `device.Modules` (`:29`), `device.Changed` (`:34`).
**A new game has no sensing module online**: no minimap, no contacts, no threat text. Only the two starter programs.

---

## 3. How the game decides what the player is looking at or near

There is **no general "look target"**. Nothing in the game raycasts from the crosshair to find an NPC, a heap or a station. Interaction is by
distance from the player's feet; only shooting and burn-zone Inspect use the view direction.

| Mechanism | Rule | Distance / angle | Where |
|---|---|---|---|
| Talk to a colonist | Nearest `NpcAgent` in `session.npcs` by 3D distance from the player transform; plus a head-to-head ray (1.6 m → 1.55 m) only for agents with `talkNeedsSight` | `interactionRange` 2.4 m | `A/Scripts/GameSession.cs:44`, `:173`; `A/Scripts/NpcAgent.cs:16-29` |
| Lattice Jack | distance to `latticePoint` | 3.15 m | `A/Scripts/GameSession.cs:174` |
| Any other usable thing | `WorldInteractable.Nearest(position)`: among enabled interactables within their own `range`, highest `priority`, then nearest. No facing test, no line of sight. | per object: 1.55 to 3.5 m in the scene (default 2.4) | `A/Scripts/Combat/WorldInteractable.cs:10-28` |
| Precedence for E and for the prompt | colonist > Lattice Jack > Ring Gate > world interactable | n/a | `A/Scripts/GameSession.cs:177`, `:178-186` |
| The prompt string | `session.Prompt` (empty unless `State == Play`) | n/a | `A/Scripts/GameSession.cs:177`; drawn at `A/Scripts/CityHud.cs:484` |
| Colonist nametag | On screen, within 34 m of the tag point (2.15 m above the root), 80 m for an unmet city-visit colonist, clear ray from the **camera**; hidden for the colonist named in the prompt | 34 m / 80 m | `A/Scripts/CityHud.cs:488-500`, `:503`, `:647-654` |
| Enemy bar | on screen, engaged or damaged, distance from the **player** | 32 m | `A/Scripts/Combat/CombatHud.cs:21`, `:497-499` |
| Shot | ray from the camera, started past the boom, along the view with a scatter cone | weapon `stats.range` (pistol 30 m, rifle 95 m per AGENTS.md) | `A/Scripts/Combat/PlayerCombat.cs:647-664` |
| Aim assist | if the ray hit no live target: nearest `Health.Targets` entry by angle, unobstructed | `stats.aimAssist` degrees (base `aimAssistDegrees` 3.5°) | `A/Scripts/Combat/PlayerCombat.cs:29`, `:669`, `:810-824` |
| Weak-point test | the shot ray against a sphere at the anchor | radius 0.13 to 0.21 m × root scale, depth tolerance 0.42 m; ×1.2 with overcharge + eye implant | `A/Scripts/Combat/DroidWeakPoint.cs:18-22`, `:47-48`; `A/Scripts/Combat/PlayerCombat.cs:674-677` |
| **Burn Inspect (the one existing "scan what I look at")** | Hold Z. Among hazards and salvage of zones in reach: angle off the camera forward ≤ `aimSlack` 4° + the target's angular size; body within range; nothing solid within (distance − size − 0.8 m). Best score wins; hold 0.7 s. | 16 m | `A/Scripts/BurnZones/BurnInspect.cs:13`, `:67-111`; `A/Scripts/BurnZones/BurnRules.cs:42` |
| Minimap contacts | circle around the player on XZ; burn zones measured to their edge | `device.SensorRange` (36 m + stat), sampled every 0.30 s **only while the minimap is shown** | `A/Scripts/Map/LatticeSensors.cs:46-50`, `:77-108`; `A/Scripts/Map/MinimapView.cs:10`, `:116-121` |
| Field Scan Ping | circle around the player, living non-organic droids; the charted North dunes wreck | `device.SensorRange` | `A/Scripts/Combat/PlayerCombat.cs:566-591` |
| Identity-conflict story beat | first time an engaged living droid is within sensor range in the Berms, checked every 0.25 s | `device.SensorRange` | `A/Scripts/Map/WorldMap.cs:59-63`; `A/Scripts/Map/LatticeSensors.cs:52-75` |
| Site discovery | horizontal distance to the site anchor | 55 m | `A/Scripts/Map/WorldMap.cs:16`, `:67` |
| Waystation found | 3D distance | 10 m (11 in scene) | `A/Scripts/Combat/WardenWaystation.cs:16`, `:39` |
| Compass site label | bearing within 7° of the camera heading; ticks within ±92° | 6 to 650 m | `A/Scripts/Combat/CombatHud.cs:234`, `:246`, `:251` |
| Burn zone "inside" | horizontal distance to the centre | radius + 2 m | `A/Scripts/BurnZones/BurnZone.cs:165-168` |
| Burn zone ticking / detail | beyond the edge | ticks within 30 m, effects within 75 m | `A/Scripts/BurnZones/BurnZone.cs:33-35`, `:169`, `:179` |
| Colonists noticing the player | head turn within `focusRadius` 4 m, active within 40 m of the camera; greet 5.5 m, idle remark 9 m, weapon reaction 12 m, walker passing remark 3.2 m | as listed | `A/Scripts/ActorLookAt.cs:16`, `:31`; `A/Scripts/Npc/NpcBarker.cs:14-21` |
| Droids noticing the player | distance < `SightRadius` (aggro 17 to 36 m by prefab, × weather visibility, floor 0.5) and a clear ray eye 1.3 m → player 1.2 m; pack call within `packRadius` | per prefab | `A/Scripts/Combat/FeralDroid.cs:119`, `:380`, `:750-756`; `A/Scripts/Combat/DroidEncounter.cs:68-79` |
| Droids existing at all | an encounter spawns its droids when the player is within `activateWithin` (55 to 75 m in the scene; 0 = scripted) and parks them beyond `parkBeyond` (120 to 170 m). Parked droids are inactive and leave `FeralDroid.Active`. | as listed | `A/Scripts/Combat/DroidEncounter.cs:26`, `:34`, `:104-123`, `:133-134`; `A/Scripts/Combat/FeralDroid.cs:309-310` |

Registries a scanner can iterate without scene searches: `FeralDroid.Active` (`A/Scripts/Combat/FeralDroid.cs:229`), `Health.Targets`
(`A/Scripts/Combat/Health.cs:24`; includes range plates and padlocks), `SalvageCache.Active`, `BurnZone.All`, `LockedSalvageCache.All`
(`A/Scripts/Berms/LockedSalvageCache.cs:110`), `SurveyCairn.All`, `LatticeTerminal.All`, `WardenWaystation.All`, `BermsCompassPoint.All`,
`session.npcs`, `session.Map.Places`. **There is no registry of `SalvageNode`, `BurnSalvage`, `CraftingStationMarker` or `WorldInteractable`
that code outside can read**: `WorldInteractable.active` is private (`A/Scripts/Combat/WorldInteractable.cs:14`); burn salvage is reachable
through `zone.salvage`.

---

## 4. Environmental values that exist

| Value | API | Range and meaning | Caveats |
|---|---|---|---|
| Time of day | `CityTimeOfDay.Hour` (`A/Scripts/CityTimeOfDay.cs:22`) | float 0..24 | **The live profile starts paused at 17:00** (`A/Art/Atmosphere/Dustbowl/WardDustbowl.asset:16-17`; the scene uses that profile). In normal play only the bunk moves it (`A/Scripts/GameSession.cs:443-444`); otherwise only developer tools and photo mode. A HUD clock would show a time that does not advance. `Paused`, `Speed` at `:24-25`; `TimeChanged` event `:32`. A full cycle is 40 real minutes when running. |
| Sun and lamps | `clock.SunVisibility`, `clock.LampStrength` (0..1), `clock.CurrentFrame` (`A/Scripts/CityTimeOfDay.cs:28-31`) | lighting drivers, good for "day / dusk / night" | Not a light meter at the player's position. No lux value exists. |
| In Ward or in the Berms | `combat.InBerms` (`A/Scripts/Combat/PlayerCombat.cs:89`), `expedition.Outside` (`A/Scripts/BurnZones/Expedition.cs:46`), blend `clock.BermsWeight` 0..1 over 28 m (`A/Scripts/CityTimeOfDay.cs:23`, `:245-256`) | boolean / 0..1 | The wall is world X = −58.3 in three places (`A/Scripts/Combat/PlayerCombat.cs:34`, `A/Scripts/CityTimeOfDay.cs:245`, `A/Scripts/Combat/BermsDangerAtmosphere.cs:201`). |
| Weather state | `WeatherConditions.State` : `WeatherKind { Calm, Breezy, Gusting, FrontBuildUp, FrontPeak, FrontClearing }` (`A/Scripts/Weather/WeatherModel.cs:7`, `:327`); `WeatherSchedule.IsFront(kind)` (`:147`); `WeatherConditions.Active` (`:328`) | enum | Static, reset to clear air when there is no director (`:336-342`). Weather is **not saved**; every load starts calm with an 8 minute grace and no front before 15 minutes (`:91-93`). No front before the primer is complete (`:275-276`). |
| Visibility | `WeatherConditions.Visibility` (`A/Scripts/Weather/WeatherModel.cs:318`) | 1 = clear; about 0.45 at a front's peak; = 1 / haze (`:279`) | A real gameplay value: it shrinks droid sight (`A/Scripts/Combat/FeralDroid.cs:119`). Unitless; it is not metres. |
| Wind | `WeatherConditions.Wind` (world XZ, metres per second, gusts included), `.WindStrength` (multiple of the authored sway), `.WindRate` (`A/Scripts/Weather/WeatherModel.cs:320-324`) | speed = 5 m/s × amplitude (`A/Scripts/Weather/WeatherDirector.cs:35`, `:161`); calm about 4 m/s, peak about 8.5 to 12 m/s | Direction is a **fixed** authored vector blowing towards (0.95, 0, 0.31), i.e. from the west-south-west (`A/Scripts/Weather/WeatherDirector.cs:33`). It never turns. Under Reduced Motion gusts are zero (`:140`). |
| Dust | `WeatherConditions.DustEmission` (particle multiplier), `WeatherDirector.Active.Mix.sand` 0..1, `.haze`, `.sunDim`, `.warmth` (`A/Scripts/Weather/WeatherModel.cs:12-29`, `:326`; `A/Scripts/Weather/WeatherDirector.cs:75`) | drivers | `sand` > 0 only during a front. |
| Time left in the current state | `WeatherDirector.Active.Schedule.Remaining`, `.Fronts`, `.SinceFront` (`A/Scripts/Weather/WeatherModel.cs:133-136`; `A/Scripts/Weather/WeatherDirector.cs:77`) | seconds | Exposing it is a forecast the player has never had. |
| Heat exposure | `expedition.Heat` 0..100 (`A/Scripts/BurnZones/Expedition.cs:49`) | a **gauge**, not degrees; climbs near burn-zone heat sources, cools elsewhere (`A/Scripts/BurnZones/BurnRules.cs:59-60`) | Only meaningful outside Ward. |
| Nanite contamination | `expedition.Dose` 0..100 (`A/Scripts/BurnZones/Expedition.cs:50`); heal ceiling `expedition.HealCeiling` (`:54`) | a gauge; each 25 costs 12 % of healable vitality (`A/Scripts/BurnZones/BurnRules.cs:79`) | Lore: nanotech contamination, **never nuclear** (AGENTS.md, burn zones row). Purged on re-entering Ward (`A/Scripts/BurnZones/Expedition.cs:201-212`). |
| Burning / choking | `expedition.Burning`, `expedition.Choking` (`A/Scripts/BurnZones/Expedition.cs:61`, `:97`) | booleans | |
| Zone noise | `zone.Noise` 0..150, responders at 80 (`A/Scripts/BurnZones/BurnZone.cs:67`, `:349`; `A/Scripts/BurnZones/BurnRules.cs:38`) | hidden today | Showing it changes how readable the responder mechanic is. |
| Danger pressure | `BermsDangerAtmosphere.CurrentThreat` 0..1 (`A/Scripts/Combat/BermsDangerAtmosphere.cs:212`) | blend of depth into the Berms and droids within 65 m | An ambience driver. |
| Load | `expedition.CarriedKg`, `.PackKg`, `.CapacityKg`, `.LoadScale` (`A/Scripts/BurnZones/Expedition.cs:55-58`) | kilograms, speed factor | Re-weighed every 0.25 s (`:117-118`). |
| Food and water (player, seen in passing) | `session.Survival.Model.Food`, `.Water` 0..100, `.FoodLevel`, `.WaterLevel` : `SurvivalLevel { Fine, Low, Empty }` (`A/Scripts/Survival/SurvivalModel.cs:36`, `:45-52`) | low at ≤ 25 | Owned by another map. |

---

## 5. What does NOT exist and must not be invented

Checked by grep over `A/Scripts` (case-insensitive: temperature, celsius, oxygen, O2, heart rate, bpm, radiation, sievert, mSv, faction,
disposition, reputation, hostility, neuralSync, ocular, calibration). The only hits were an unrelated light colour temperature and the
`stamina` stat noted below.

Both concept images show values the game does not have. Each row is something visible in `concept-1` or `concept-2`.

| Concept label | Status |
|---|---|
| HR / heart rate "72 bpm", "110" | Does not exist. |
| O₂ "98 %" | Does not exist. No oxygen, breath or suffocation system. Gas hazards "choke" as damage and a boolean (`A/Scripts/BurnZones/Expedition.cs:97`). |
| TEMP "36.6 °C", ambient "26 °C" | Does not exist, body or ambient. `expedition.Heat` is a 0..100 exposure gauge. |
| RAD "0.03 mSv/h" | Does not exist and contradicts the lore (contamination is nanite, never nuclear). The true analogue is `expedition.Dose`. |
| STAMINA bar | No stamina meter. A derived stat named `stamina` is defined (`A/Resources/CharacterCatalog.asset:418`) and reduced by heavy armour (`A/Scripts/CharacterModel.cs:458`), but nothing in `A/Scripts` reads it, drains it or blocks sprinting with it. Sprint is blocked only by an empty water meter (`A/Scripts/PlayerMotor.cs:25`, `:76`). |
| NEURAL SYNC %, IMPLANT STATUS, OCULAR CAL, "calibration drift" notice, ANCHOR SYNC %, TIR_NET ONLINE, signal bars, "LATTICE v3.7.x" | None exist. The real device facts are capacity used / max, per-module status strings, sensor range and `BootSeen` (section 2.2). |
| Scan card FACTION | No faction field on anything. |
| Scan card TYPE "Logistics", "Courier Droid" | No such classification. Real: `displayName`, `DroidKind`, melee/ranged, organic. |
| Scan card STATUS "Idle" | Real: `DroidState`. |
| Scan card THREAT "Low" | Real: `ThreatTier` (Easy / Normal / Danger), relative to the player's current weapon and level. |
| THREATS (SCAN): hostile / **neutral** / civilian counts | "Hostile" can be counted truthfully (engaged droids within sensor range). There are **no neutral entities**. "Civilian" would be colonists and walkers; no code counts them and they carry no such classification. |
| RESOURCES (NEARBY): "Scrap Metal ~18 m", "Electronics", "Chemicals" | No resource typing on world objects. A `SalvageNode` has a name and a loot table id; a `SalvageCache` has real item stacks. Item categories exist only as free-form `ItemSpec.tags`. |
| Coordinates "TIR −41.336, 115.772" | No geographic coordinate system. World X/Z metres exist (`player.transform.position`). |
| "THE WARD [HUB]", "MID-RIM COLONY/SECTOR" | No region or sector name data. "Mid-Rim" is not in `lore.md` canon as far as this map checked (not verified against `lore.md`). |
| Courier droids, flying craft, crowds of civilians | Not in the game. |
| Item condition on world objects, NPC health, NPC level, NPC mood | Do not exist. |
| A neutral or friendly machine that can be scanned | Does not exist. |
| Per-droid "known vulnerabilities" knowledge | No per-player knowledge of weak points or armour. Only `scan:<kind>` per locomotion class. |
| Salvage "potential" or yield estimate | Does not exist; loot is random with pity counters and is rolled on completion. |

Real values the concepts happen to match: vitality, nano charge ("ENERGY"), food and water, carried weight / capacity, level and experience,
compass heading, tracked mission and its distance, hotbar, time of day (with the caveat in section 4), weapon and ammunition.

---

## 6. Hooks worth building on

| Hook | Why |
|---|---|
| `A/Scripts/BurnZones/BurnInspect.cs:67-111` | A working "hold a key, look at a thing, reveal its card" loop with cone, range, occlusion and progress. The scoring function is the obvious seed for a general ocular scan. |
| `A/Scripts/BurnZones/BurnHazard.cs:242-259`, `A/Scripts/BurnZones/BurnSalvage.cs:165-177` | `State()` / `Tag()` already produce truthful, player-facing scan text for hazards and salvage. |
| `A/Scripts/LatticeModel.cs:165-170` | The discovery set, saved, namespaced by prefix. New per-kind knowledge (for example a finer droid key) is an additive string. |
| `A/Scripts/LatticeModel.cs:60-74` + `A/Resources/LatticeCatalog.asset` | Capability tiers already gate sensing. New capabilities are an enum value plus catalog rows (documented change, not silent). |
| `A/Scripts/Map/LatticeSensors.cs:8-22`, `:77-127` | `SensorContact` list (kind, XZ position, radius, threat tier) within sensor range. |
| `A/Scripts/Combat/DroidThreat.cs:81-134` | `ThreatEstimate` exposes shots to kill, time to kill, droid DPS, time to down: real combat telemetry. |
| `A/Scripts/Combat/FeralDroid.cs:229`, `:235`, `:241` | Registry, label anchor and hostility flag for world-space brackets. |
| `A/Scripts/Combat/DroidWeakPoint.cs:36-43` | World position and radius of the weak point, for a marker once the player is entitled to it. |
| `A/Scripts/GameSession.cs:173`, `:176-177` | The one place that decides the interaction target and prompt. A contextual prompt should read these, not reimplement them. |
| `A/Scripts/Npc/NpcBarker.cs:37-38` | The only name source for pure walkers. |
| `A/Scripts/Weather/WeatherModel.cs:315-343` | Static, allocation-free weather readout. |
| `A/Scripts/Slate/SlateArchive.cs:45`, `:79` | Gate function is injected; the same function can answer "does the player know X" for a scan card. |
| `A/Scripts/CityHud.cs:647-654` | Camera-to-point occlusion test already used for nametags. |

---

## 7. Hazards

- **H1. The prompt string is a test contract.** `session.Prompt` (`A/Scripts/GameSession.cs:177`) is exported in the native snapshot
  (`A/Scripts/NativeQa.cs:204`, key `interaction.prompt`) and about 30 scripts in `unity/tools/*.py` read it; several match literal text
  such as "Talk to Vex", "Talk to Brann". Individual prompts are also authored strings on components (`readyPrompt`, `promptFormat`, …).
  Re-wording or moving this text breaks native checks even though no Edit Mode test asserts it.
- **H2. Interaction is distance-only.** Adding a "must look at it" rule, or changing `interactionRange` 2.4 / `WorldInteractable.range`
  / the colonist-first precedence, changes what E does (Brann behind his counter, benches at 1.7 m, burn salvage priority at
  `A/Scripts/BurnZones/BurnSalvage.cs:154-156`).
- **H3. Names and roles of unmet colonists are shown today**, and the "!" tag at 80 m is the opening's guidance
  (`A/Scripts/CityHud.cs:492-495`). Hiding identity until "legitimately discovered" is a design change to the first five minutes.
- **H4. Two armour fields that disagree.** Damage taken uses `FeralDroid.armour` via `Health.AdjustIncomingDamage`
  (`A/Scripts/Combat/FeralDroid.cs:279`, `:306-307`) **and** player shots also subtract `DroidThreat.armour`
  (`A/Scripts/Combat/PlayerCombat.cs:710-715`); the tier rule uses only `DroidThreat.armour` (`A/Scripts/Combat/DroidThreat.cs:24`).
  Shipped prefabs: Reaper 14 / 0, Sentinel 14 / 0, Gunner 0 / 2. A scan card showing "armour" must pick deliberately; do not "fix" either.
- **H5. `DroidKind` is locomotion, not species.** Hounds and human scavengers are `Walker` with `organic = true`. A card that prints the
  kind, or that calls everything in `FeralDroid.Active` a "droid", mislabels them.
- **H6. Every definition carries a default `ShopProfile`.** Ossa, Linn and Daro's assets contain a `shop:` block titled "Basic General /
  Mira · Supplies, parts and salvage" (`A/Data/npc_ossa.asset:200-208`); Rell, Vex and Torr have none in YAML and get the C# default
  (`A/Scripts/NpcDefinition.cs:15`, `:49`). "Has a shop" must be derived from dialogue actions.
- **H7. `role` strings are stale or carry old names.** Torr "Local fixer" (he is the armourer), Vex "Free Column guard", Mira's role is her
  shop name. They are shown to players today. AGENTS.md section 2 says player-facing names are to be reconciled in a deliberate content pass,
  not as a side effect.
- **H8. `LatticeSensors.Sample` runs only while the minimap is visible** (`A/Scripts/Map/MinimapView.cs:116-121`) and clears a shared
  list (`A/Scripts/Map/LatticeSensors.cs:79`). An ocular readout that reads `Contacts` without the minimap sees a stale or empty list.
- **H9. `ObserveEncounter` is a one-time story beat**, deliberately independent of display (`A/Scripts/Map/LatticeSensors.cs:24-25`,
  `:52-75`). It must keep running from `WorldMap.Update` and must not be tied to HUD visibility or to a scan action.
- **H10. Loot does not exist before it is rolled, and rolling is stateful.** `LootBook.Roll` advances the saved generator and the pity
  counters (`A/Scripts/Loot/LootBook.cs:59-86`). Never call it to preview a heap, a locker or a droid's drop.
- **H11. Everything in this scope freezes or cancels outside `CityState.Play`.** Droids stop thinking
  (`A/Scripts/Combat/FeralDroid.cs:360`), burn zones stop ticking (`A/Scripts/BurnZones/BurnZone.cs:176`), a heap search is cancelled
  (`A/Scripts/Loot/LootBook.cs:193`), burn salvage work lets go (`A/Scripts/BurnZones/BurnSalvage.cs:90`), Inspect resets
  (`A/Scripts/BurnZones/BurnInspect.cs:48`), the prompt is empty, nametags and bars hide. Whether opening the Anchor leaves `State == Play`
  decides all of this at once; the brief requires that decision to be explicit.
- **H12. `Spoken.Count == 4` is the city-visit objective** (`A/Scripts/GameSession.cs:79-80`). Never add other colonists to `Spoken` to
  record "met"; use the `npc:` discovery.
- **H13. Compass and archive already name undiscovered places.** Compass points ignore map discovery (section 1.13) and all nine Slate
  place pages are ungated. Treating either as "discovered" would mark everything known.
- **H14. Burn knowledge is per sortie and unsaved.** `BurnInspect.Known` clears on `Expedition.Renewed`; `BurnSalvage.Inspected` resets on
  load and renew. Persisting it changes the loop "read before you commit".
- **H15. `Health.Targets` is not a droid list** (range plates, padlock health). Filter by `FeralDroid`.
- **H16. The day clock is paused by default.** A prominent HUD clock shows 17:00 until the player sleeps.
- **H17. Tier is recomputed with `GetComponent` per call** (`A/Scripts/Combat/DroidThreat.cs:84`); the HUD throttles it to every 0.75 s
  (`A/Scripts/Combat/CombatHud.cs:71`, `:484-495`). Per-frame calls for every droid in view are a cost on a GPU-bound, 60 fps-marginal game.
- **H18. `CraftingSession.UseStation`, `WorldInteractable.Use`, `SalvageCache.Use` act.** None is a query.
- **H19. Saved identifiers.** `LatticeState.scannedIds` strings, flag prefixes (`waystation:`, `cairn:`, `cache_open:`, `cache_looted:`,
  `slate:`, `cipher:`), map ids (`site:<slug of displayName>`, `A/Scripts/Map/WorldMap.cs:120`) are in saves. Renaming a compass point's
  `displayName` changes its site id and orphans its discovery.

---

## 8. Tests that pin this scope

| Test file (`A/Tests/Editor/`) | Pins |
|---|---|
| `IdentifyTests.cs` | Ossa's `servo` / `servo_look` nodes and entry order in `npc_ossa.asset` (`:65-71`); `ItemSpec.identifyBy`; `CraftingModel.Identify / NeedsIdentifying`; `DialogueFlow.StartNode`; Brann's entries. |
| `TalkSightTests.cs` | `NpcAgent.CanBeTalkedTo` signature and behaviour: wall blocks, 1.1 m bench does not, player's own collider ignored. |
| `LatticeNavigationTests.cs` | `LatticeSensors.InRange` to a point and to a hazard edge (`:49-55`). |
| `LatticeModelTests.cs`, `SaveGameTests.cs` | Discovery set semantics and round trip (`scan:walker`, `signal:identity_conflict`). |
| `CombatBalanceTests.cs` | `DroidThreat.Estimate` tiers for the shipped droids and weapons. |
| `CombatFeelTests.cs` | `DroidWeakPoint`, `WeakPointMath`. |
| `BurnZonesTests.cs` | `BurnMath`, `ExpeditionLoss`, burn rules. |
| `BermsExplorationTests.cs` | `SurveyCairnLogic`, `LockedCacheLogic`, `WorldMapDiscovery`. |
| `WorldMapTests.cs`, `LatticeTerminalTests.cs`, `WorldAtmospherePolishTests.cs` | Discovery, primer rule, terminal prompts and logic. |
| `LootTests.cs`, `PlaytestUiTests.cs` | `LootBook`, `SalvageContents`, `SalvageSearch`, cache eviction. |
| `SlateTests.cs` | `SlateArchive` gates, listing, search. |
| `WeatherTests.cs`, `WastelandAtmosphereTests.cs` | `WeatherSchedule`, `WeatherRules`, `WeatherConditions`, `WastelandAtmosphere`. |
| `NpcBarkTests.cs`, `MerchantPanelTests.cs`, `ShopSellTests.cs`, `FieldSupplyTests.cs`, `SalvageShopTests.cs`, `ArmourEconomyTests.cs` | Bark rules; `ShopProfile` / `MerchantStock` per trader. |
| `GameplayV2SceneTests.cs`, `NextLevelEnemiesTests.cs`, `OuterBermsRobotAssetTests.cs`, `BermsExpanseTests.cs` | Saved-scene and prefab facts about encounters, droids, caches. |

No Edit Mode test references the HUD class names `nametag`, `enemy-bar`, `lattice-threat`, `burn-card`, `burn-tag`, `minimap`, nor
`QuestTagRange`. Native checks do read HUD state through `CityHud.Qa()`, `BurnQa.State` (`A/Scripts/BurnZones/BurnQa.cs:9-34`: `inspect.CardTitle`,
`CardState`, `cardShown`, `statusShown`, hazard and salvage state) and `WorldMapQa.State`.

---

## 9. What must not break

1. **E keeps doing what it does.** Same target selection and precedence (`A/Scripts/GameSession.cs:173-186`), same ranges, no new facing
   requirement unless decided and tested. `session.Prompt` keeps returning the same strings, or every native check that reads it is updated.
2. **No new truth.** A scan may show only fields from section 1. Nothing from section 5 (heart rate, oxygen, temperature, radiation,
   stamina meter, faction, neural sync, calibration, coordinates, resource types, neutral machines) may be displayed as a reading.
3. **No preview of random or scripted outcomes.** Never call `LootBook.Roll`, `SearchHeap`, `DropLoot`, `UseStation`, `Use()`, `Discover()`
   or `SetFlag()` from presentation code to learn something.
4. **Knowledge ledgers stay as they are in saves.** `LatticeState.scannedIds`, `Flags`, `MapState.discovered`, `Spoken`: same strings, same
   meaning. `Spoken` stays four colonists.
5. **The identity-conflict beat and site discovery keep running without any HUD open** (`A/Scripts/Map/WorldMap.cs:53-77`).
6. **Sensing stays behind its modules unless a change is documented.** No minimap contacts or threat text for a player without the module.
   The existing leaks (bar tint without Threat Analysis; compass names for undiscovered sites; unmet colonists' names) are current
   behaviour: widening or closing them is a design decision to record, not a side effect.
7. **Burn-zone reads stay earned.** Hazard condition and salvage yield appear only after Inspect (hold Z, `Inspect` action) or first E; the
   0.7 s hold, 16 m range and per-sortie reset stay unless changed on purpose. `BurnQa` keys keep working.
8. **Non-Play states keep freezing droids, hazards, searches and work**, or the change in pause behaviour is explicit and re-tested.
9. **Droids, hounds and scavengers are labelled by what they are** (`displayName`, `organic`), not by `DroidKind` alone.
10. **Merchant services come from dialogue actions and the active `ShopProfile`**, not from `definition.shop` existing.
11. **`role` and `displayName` text is content.** Do not rewrite it, and do not derive faction from it, without the content pass AGENTS.md asks for.
12. **Weather and clock APIs stay read-only for the HUD.** Do not unpause the clock, write `WeatherConditions`, or force weather to make a
    readout look alive.
13. **Tests in section 8 stay green**, in particular `IdentifyTests` (Ossa's dialogue data), `TalkSightTests` (`CanBeTalkedTo`), the
    sensor range test, `CombatBalanceTests` (tier thresholds) and `SlateTests` (gates).
14. **Cost.** No per-frame `DroidThreat.Estimate` over all droids, no per-frame scene searches; use the static registries and the existing
    throttles (0.75 s tiers, 0.30 s contacts, 0.25 s weigh).
