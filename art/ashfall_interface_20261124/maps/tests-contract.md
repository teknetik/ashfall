# tests-contract: what the tests and native checks pin about the current interface

Mapped 24 Nov 2026 on worktree `ashfall-interface` (HEAD `bca667dff`). Read-only; nothing was run.

Path prefixes used below (all repo-relative):

- `T/` = `unity/AthenHill/Assets/AthenHill/Tests/Editor/`
- `A/` = `unity/AthenHill/Assets/AthenHill/`
- `K/` = `unity/tools/`
- `QA` = `unity/evidence/gameplay-v2/20260930-reqa2/qa.py` (the shared real-input harness most native checks import)

Short names for test files in tables: PPT PackPanelTests, HPT HudPanelsTests, GV2F GameplayV2FixesTests, GV2B GameplayV2Batch2Tests,
CLPT CharacterLoadoutPanelTests, LFT LoadoutFixTests, MPT MerchantPanelTests, TCT TimedCraftingTests, SHCT SteadyHandsCraftTests,
WCT WeaponConditionTests, SST SalvageShopTests, IPT InterfacePresentationTests, PUT PlaytestUiTests, HJHT HomeJournalHotbarTests.

---

## 0. Where the brief is wrong or incomplete

1. **"Lattice" already means the wrist device in the code, tests and saves.** The owner's brief calls the ocular HUD *Lattice* and
   the wrist device *Anchor*. In the code the wrist device is the Lattice: `CityState.Lattice` and `LatticeBoot`
   (`A/Scripts/GameSession.cs:13`), `LatticeShell` (`A/Scripts/LatticeShell.cs:42`), `LatticeWristVisuals`
   (`A/Scripts/Combat/LatticeWristVisuals.cs:11`), element names `lattice-*`, the save block `lattice`
   (`T/LatticeModelTests.cs:65`, `K/check_lattice_device_native.py:125`), the launch flag `--athen-lattice-boot`
   (`K/check_lattice_device_native.py:89`), snapshot key `lattice.wrist` (`A/Scripts/NativeQa.cs:202-204`). "Anchor" appears
   nowhere in tests or tools. Renaming player-facing labels is free; renaming these identifiers breaks 4 Edit Mode fixtures, 4
   native checks and old saves.
2. **Tab does not open the wrist device today.** Tab opens the field pack (`CityState.Inventory`); **F1** opens the wrist device
   (`CityState.Lattice`) with the arm raise (`K/check_lattice_device_native.py:97-99`, `:208-225`). Nine native scripts press Tab
   and expect state `Inventory` (section 4.3).
3. **Opening the pack or the device does not pause the game today.** `Time.timeScale` is 0 only in `MainMenu`, `Paused` and
   `Settings` (`A/Scripts/GameSession.cs:806`); every other window only blocks movement (`player.Blocked`) and switches the input
   map. The brief asks for an explicit decision: this is the existing behaviour to keep or change deliberately.
   `K/check_settings.py:86` and `K/check_startup_menu.py:143` assert `timeScale == 0` in Settings.
4. **The scope list is not self-contained.** `K/check_lattice_trade_native.py` is 29 lines: it launches with
   `check_inventory_redesign.launch` (`:8`, `:16`) and then runs `K/check_hall_district_city_loop.py` with
   `ATHEN_LATTICE_MILESTONE_ONLY=1` (`:21-23`). All its interface assertions live in the city-loop script (mapped in 4.2).
   `K/check_lattice_field_native.py:11-12` imports helpers from `check_inventory_redesign` and `lookbook`.
5. **Five of the listed scripts are an older harness generation** (Sep 2026: `check_ui_reference.py`, `check_draggable_ui.py`,
   `check_settings.py`, `check_settings_options.py`, `check_startup_menu.py`). They use `K/native_client.py` and a hard-coded
   `Builds/LinuxDevelopment/AthenHill.x86_64`, not `QA`. Two of them contradict the current game (section 4.4) and almost
   certainly no longer pass; do not treat them as a contract.
6. **849 is right, but not by counting `[Test]`.** 755 `[Test]` attributes; the rest are `TestCase`/`Values` rows (section 5).
7. **The interface default is Adaptive, not Full.** `AGENTS.md` (showcase row) says "default Full";
   `T/InterfacePresentationTests.cs:169` and `K/check_showcase_interface.py:55` assert Adaptive.

---

## 1. Edit Mode test files that touch the interface

All tests are one assembly (`T/AthenHill.EditModeTests.asmdef`, Editor only, references `AthenHill.Runtime`), namespace
`AthenHill.Tests`. Edit Mode means **no UIDocument, no panel, no layout, no `Awake`**: the trees are detached, so
`resolvedStyle`, `worldBound` and focus do not work, and tests read **inline** styles (`element.style.display.value`),
`enabledSelf`, `ClassListContains`, `text`, `tooltip`, `tabIndex`, `focusable`.

### 1.1 How each file builds the interface

| File (cases) | Builds the UI how | Session rig |
|---|---|---|
| `T/PackPanelTests.cs` (14) | `CloneTree()` of `Assets/AthenHill/UI/CityHUD.uxml` (`:18`); `new PackPanel(root, session, crafting, null, icons)` then `Opened()` (`:77`) | inactive GameObject with `GameSession`, `CraftingSession`, `PlayerCombat`; properties `Shop`, `State`, `Model`, `Session` set by reflection (`:21-35`) |
| `T/HudPanelsTests.cs` (5) | same clone (`:16`); `MerchantPanel(root, session, crafting)` (`:36`), `FabricatorPanel(root, session, crafting)` (`:46`), `CharacterLoadoutPanel(root, session, crafting, ()=>null, ()=>panel.Refresh())` (`:121`), `JournalPanel(root.Q("journal-panel"), session, journal)` (`:147`) | as above plus `ActiveStationId` (`:27`) |
| `T/GameplayV2FixesTests.cs` (16; 5 use UI) | same clone (`:20`); `FabricatorPanel` (`:68`, `:93`), `MerchantPanel` (`:136`, `:268`); also clones `UI/StartupMenu.uxml` (`:144`) and reads every `.uss` that `CityHUD.uxml` depends on (`:292`) | `:23-36` |
| `T/GameplayV2Batch2Tests.cs` (6; 2 use UI) | same clone (`:14`); `MerchantPanel(root, session, null)` (`:27`); reads `UI/CityHUD.uss` as text (`:62`); builds loose `Button`/`TextField`/`ScrollView` for `UiNavigation.TabStops` (`:48`) | `:22-28` |
| `T/CharacterLoadoutPanelTests.cs` (6) | same clone (`:25`); `CharacterLoadoutPanel(root, session, null, ()=>"test_weapon", ()=>panel.Refresh())` (`:26`); a bare `VisualElement` for `ItemFacts.Render` (`:114`) | synthetic `CityCatalog`/`CharacterCatalog` (`:15-27`) |
| `T/LoadoutFixTests.cs` (7; 2 use UI) | same clone (`:139`, `:187`); `CharacterLoadoutPanel` (`:140`), `PackPanel` (`:189`); loads `Resources/UI/ImplantBody.png` bytes (`:67`) | real catalogs |
| `T/MerchantPanelTests.cs` (3; 1 uses UI) | same clone (`:42`); `MerchantPanel(root, session, null)` (`:48`) | `:43-47` |
| `T/TimedCraftingTests.cs` (9; 1 uses UI) | same clone (`:19`); `FabricatorPanel` (`:159`) | `:32-45` |
| `T/SteadyHandsCraftTests.cs` (23; 1 uses UI) | same clone (`:25`); `FabricatorPanel` (`:499`) | own rig |
| `T/WeaponConditionTests.cs` (11; 1 uses UI) | same clone (`:224`); `FabricatorPanel` (`:225`) | own rig |
| `T/SalvageShopTests.cs` (8; 1 uses UI) | same clone (`:115`); `MerchantPanel(root, session, null)` (`:123`) | `:118-122` |
| `T/InterfacePresentationTests.cs` (21) | 17 pure-model tests; `SettingsPanel(new VisualElement(), settings, session)` on an **empty** root (`:196`); the clone only to check names (`:213`); `HudWindowLayout(new VisualElement())` (`:223`) | `GameSettings` with a private `prefix` (`:157-163`) |
| `T/PlaytestUiTests.cs` (6; 1 uses UI) | `StashPanel(new VisualElement(), session, crafting)` on an **empty** root (`:99`); the rest is models and `CombatHud` statics | live rig with input, save, journal (`:26-57`) |
| `T/GateNamesTests.cs` (2) | reads `UI/CityHUD.uxml` and `UI/StartupMenu.uxml` **as text** (`:14`) | none |
| `T/HomeJournalHotbarTests.cs` (12; 1 reads UI) | reads `UI/CityHUD.uxml` as text (`:283`) | live rig |
| `T/AssemblyBenchTests.cs` (22; 1 reads UI) | reads `Data/Assembly/AssemblyHud.uss` as text (`:374`); `AssemblyHud.Covered` rects (`:371-373`) | bench prefab |
| `T/SurvivalTests.cs` (7; 1 reads UI) | checks `UI/Art/<icon>.png` files exist (`:97`) | own rig |

Twelve files hard-code the path `Assets/AthenHill/UI/CityHUD.uxml`. `CityHUD.uxml` pulls in `StartupMenu.uxml` as a template
(`A/UI/CityHUD.uxml:8`) and five stylesheets (`:3-7`).

### 1.2 What each file asserts

**`T/PackPanelTests.cs`** (field pack, the future Anchor inventory app)

- `:59-71` structure: `inventory-content` has exactly the children `pack-col, inventory-details, you-col, preview-col`, in that
  order; buttons `pack-tab-items`, `pack-tab-schematics`, `details-close`; `TextField` `pack-search`; elements `pack-filters`,
  `inventory-grid`, `inventory-overview`, `loadout-left`, `loadout-right`, `colonist-facts`, `you-stats`, `preview-view`,
  `you-progress-fill`; `inventory-scroll` is inside `pack-col`; `CityHUD.uss` contains the text `#modal.pack-modal`;
  `UI/Art/preview-grid.png` exists.
- `:73-83` hotbar strip: `pack-hotbar` inside `pack-col`; ten `Button`s `packbar-slot1`..`packbar-slot10`; slot 3 lacks class
  `empty-slot` (default medkit), slot 5 has it.
- `:85-122` grid: tiles are `Button.inventory-tile` named `inv-<itemId>` in catalog order; `panel.Columns()==1`; label classes
  `pack-ledger-quantity` (text `×1`), `inventory-tile-qty` (`×1`), `inventory-tile-name`; filler cells class `pack-cell`, total
  cells `>= PackPanel.MinimumCells` (24, `A/Scripts/PackPanel.cs:17`) and a multiple of the column count; chips
  `Button.pack-chip`, one per `InventoryView.Categories`; rare tile class `tile-rare`; `SetFilter("mods")` sets
  `pack-filter-name` to `MODS` and class `active-chip` on `pack-filter-mods`; `pack-summary` starts `2 of `; empty search shows
  `inventory-empty` with inline `display:Flex` and `inventory-empty-title` = `Nothing here matches.`;
  `inventory-overview-name`/`-quantity` (no `WEIGHT`); `ToggleItemFormat()` keeps `SelectedKey`.
- `:124-141` schematics tab: tiles named `sch-<recipeId>`; class `short`; `inventory-overview-description` starts `Parts: ` and
  contains `workbench at Salvage`; chip texts exactly `ALL, COMPONENTS, MARK I, MARK II, WEAPONS, WEAPON MODS, ARMOUR, PACKS,
  ARMOUR MODS`.
- `:143-176` loadout: `pack-slot-sidearm` and `pack-slot-<slot>` for every loadout slot, all inside `loadout-left` +
  `loadout-right`; class `empty`; `you-pistol-stats` has one child per `statLabels`; `you-stat-recoil` with labels
  `you-stat-delta` (`base`, class `better`), `you-stat-value`; `colonist-mods` = `1 / N`; `you-progress-label` = `CITY VISIT`;
  without a pistol `you-pistol-stats` inline `display:None` and the `.you-stat-note` label `Flex`.
- `:178-224` inspector: `preview-col` inline `None`, `preview-fallback` `Flex`; `inventory-details` `Flex`; `inventory-grid`
  stays enabled; `details-title` class `rarity-rare`; `details-prices` text `Rare part · neither Mira nor Brann will trade it`;
  selecting or pressing Return/KeypadEnter on a tile never sets `session.DetailItemId` (no hidden modal scope).
- `:226-296` `CharacterPreview` (3D colonist and weapon view): render-pass isolation, layer swap, studio lights, `Drag(px)`
  yaw. No element names. This is the existing "inspect a 3D weapon" camera rig.

**`T/HudPanelsTests.cs`**

- `:33-41` names after `MerchantPanel.Refresh()`: `fab-recipe-list`, `fabricator-ingredients`, `fab-slots`, `fab-stats`; labels
  `fabricator-recipe`, `fab-description`, `fab-reason`, `fabricator-stat`, `merchant-empty`; buttons `fabricator-craft`,
  `fabricator-fit`, `fabricator-remove`, `merchant-tab-buy`, `merchant-tab-sell`, `merchant-trade`, `merchant-sell-all`,
  `close`; `merchant-scroll`.
- `:43-86` fabricator: one `Button.fab-recipe` per recipe; `Label.fab-group` texts exactly `REFINED COMPONENTS, MARK I PISTOL
  MODS, MARK II PISTOL MODS, WEAPONS, WEAPON MODS, ARMOUR, PACKS AND PACK UPGRADES, ARMOUR UPGRADES`; class `locked`; 3 ×
  `.fab-slot`; `.fab-stat-row` count = 1 + stat labels; `.fab-input-count` texts like `0 carried · 0 in locker · 1 still
  needed` with classes `have-short`/`have-ok`; `fab-reason` = `Missing parts: 1 × Scavenger's Broken Pistol.`; recoil row cells
  `.fab-stat-cell` = `38, 31, −7` with class `better`; `fab-slot-grip` label `.fab-slot-mod`; `—` when fitted.
- `:88-106` sell list: rows `merchant-item-<id>` appear and disappear; `merchant-sell-all` text `Sell 3 · 3 cr`.
- `:108-139` implants inspector: `equipment-inspector` label text contains `EYE`, `Salvaged Ocular Display`,
  `AUGMENTATION SLOTS  3` (two spaces), then `Warden Optic Suite Mk I`.
- `:141-149` `JournalPanel` over `journal-panel`: `Opened()`, `ShowNotes(true/false)` must not throw with no player.

**`T/GameplayV2FixesTests.cs`**

- `:49-63` `UiNavigation.Columns/GridStep/ListStep` (pure).
- `:65-87` fabricator keyboard model: exactly one focusable `Button.fab-recipe`, named `fab-recipe-<Selected>`; `Move(±1)`;
  focusable buttons inside `fabricator-panel` in this order: the recipe, then `fab-pin, fabricator-craft, fabricator-fit,
  fabricator-remove, fabricator-overhaul`, then `fab-slot-grip, fab-slot-barrel, fab-slot-cell`.
- `:89-112` `FocusAfterAction` names (`fabricator-fit`, `fab-recipe-recipe_grip_stabilised_pistol`); `fab-reason` starts
  `Fitted to your Scrap Pistol` without class `blocked`; `.fab-stat-header` labels `STAT, NOW, WITH MOD, CHANGE`.
- `:133-146` names `radio`, `fab-columns`, `fab-recipes`, `fab-detail`, `fab-pistol`, `merchant-columns`, `merchant-browser`,
  `merchant-detail`, `merchant-scroll`; labels `radio-text`, `radio-speaker`, `merchant-balance`, `merchant-price`; the first
  two buttons in `shop-panel` are `merchant-tab-buy`, `merchant-tab-sell`; `merchant-scroll` is a child of `merchant-browser`;
  `merchant-trade` is not inside that scroll view; `merchant-columns` children = `merchant-browser, merchant-detail`; in
  `StartupMenu.uxml`, `new-game-confirm` and `startup-actions` share a parent.
- `:265-288` rows `merchant-item-<id>` for the six parts; `merchant-trade` text `Buy one · 12 cr`; `.merchant-row-quantity`.
- `:290-311` every catalog item icon class must match the regex
  `\.<icon>\s*(?:,[^{}]*)?\{[^{}]*?background-image:\s*url("…")` in a stylesheet `CityHUD.uxml` depends on, the png must load,
  and 22 salvage/refined/mod icons must be **192 × 192**.
- `:149-174` radio queue and `session.Notify/Record/Radio` (model).

**`T/GameplayV2Batch2Tests.cs`**

- `:31-53` `UiNavigation.TabStops(root.Q("modal"))` with the panels `dialogue-panel, fabricator-panel, inventory-panel,
  grid-panel, pause-panel, settings-panel` hidden by inline style: no `Scroller`/`unity-slider`, nothing inside `hud`, not
  `choice0` or `pack-view-stats`; contains `close, merchant-tab-buy, merchant-tab-sell, merchant-trade`.
- `:55-65` `merchant-balance` is a child of `merchant-toolbar`; `inventory-details` is a child of `inventory-content` and the
  first two children are `pack-col, inventory-details`; `CityHUD.uss` contains `#fabricator-craft:disabled`; the rule
  `.inventory-details { … }` must not contain `position: absolute`.

**`T/CharacterLoadoutPanelTests.cs`**

- `:29-44` buttons `character-tab-primary|secondary|stats|implants|armour`; `character-capacity` contains `/ 100 kg`;
  `equipment-secondary`; `breakdown-<stat>` with class `selected`; `character-stat-details` text (`Carry capacity`,
  `Base 100`, `Scale 0%`, `12.5%`); `raise-strength`.
- `:45-61` `equipment-result` text and class `rejected`; `equipment-secondary` tooltip contains the item name.
- `:74-92` implants: `panel.WantsPreview == false`; `Image` `anatomy-image`; `implant-body-map`; exactly 3
  `Button.modification-socket`; `augmentation-details` appears after `ChooseModification(1)`; `install-augmentation-<item>`;
  `modification-socket-1` class `selected`.
- `:95-119` `ItemFacts.For/Render`: classes `item-fact--bad`, `item-fact-number` (texts `HAVE, NEED, 10, 10, 10, 14`),
  `item-fact-label` (contains `unmet`).

**`T/LoadoutFixTests.cs`**

- `:64-98` `AnatomyLayout.Anchors` against measured regions of `Resources/UI/ImplantBody.png` (1024 × 1536).
- `:103-130` `AnatomyLayout.Arrange` at widths 560, 650, 760, 920, 1200, 1600 and heights 330, 420, 520, 700, 900: boxes
  inside the map, no overlaps, no crossing leaders, inspector keeps `InspectorMinimum`.
- `:132-164` `equipment-<slot>` and `anatomy-node-<slot>` for every IMPLANTS / ARMOUR+STORAGE slot; count of `.anatomy-node`;
  `anatomy-leaders`; `equipment-selection` inline `display:None` on body-map pages and text containing ` · ` on the weapon
  page; inspector copy `EYE`, `Salvaged Ocular Display`, `AUGMENTATION SLOTS  3`, `ARMS`, `No implant installed`,
  `the arms slot`.
- `:178-201` `pack-hotbar-help` contains `reorder` and `1 and 2 follow your weapons`; class `packbar-fixed` on slots 1 and 2
  only; `MoveHotbar`, `ClearHotbar`; no element with class `equipment-drag-ghost` left.

**`T/MerchantPanelTests.cs:39-66`**: `merchant-name` = `Water Flask`; `merchant-after` contains `21`; `merchant-trade`
enabled; selected row `tabIndex 0`, others `-1`; trade is atomic; a full pack disables `merchant-trade`.

**`T/TimedCraftingTests.cs:156-189`**: `fabricator-cancel`, `fab-progress` (inline `None`/`Flex`), `fab-description` contains
`Bench time: 8 s`, recipe button and Craft tooltips, `.fab-recipe-state` = `Working`, `fab-progress-label` = `ProgressText`,
`panel.ActionFocus`/`FocusAfterAction`.

**`T/SteadyHandsCraftTests.cs:495-521`**: `fabricator-build` inline `Flex`, text `Build by hand`; `fabricator-craft` inline
`None` and disabled for a hands-on schematic; `fab-reason` contains `by hand`, never `Auto`.

**`T/WeaponConditionTests.cs:220-230`**: `fabricator-stat` contains `CONDITION 65 / 100`; `fabricator-overhaul` enabled only
with parts.

**`T/SalvageShopTests.cs:113-129`**: `choice0..2`, `shop-panel`, labels `merchant-name`, `merchant-balance`,
`merchant-empty`, `merchant-capacity`, the four merchant buttons, more than 9 `Button.merchant-row`.

**`T/InterfacePresentationTests.cs`**

- `:30-64` `DialogueLayoutRule.Choose/NamePlateSubtitle/Id` (ids `lowerThird`, `centred`, `none`).
- `:73-154` `AdaptiveHudModel`: Full keeps everything at alpha 1; lower-third dialogue hides **all six** panels in both modes
  and restores them; quiet fade after `quietSeconds`; hotbar stays; `Wake(panel)`; windows, combat and Left Alt hold every
  panel; a prompt holds key hints only; `vitalsActive` holds Identity only; Reduced Motion cuts; panel ids in order
  `identity, fieldNotes, log, keyHints, hotbar, compass`.
- `:141-146` `CityHud.IsDisplayedIn` is false for detached or null elements.
- `:166-186` `InterfaceOptions` defaults (camera on, Adaptive; unknown mode reads as Adaptive), round trip through
  `GameSettings.SaveInterface/ResetInterface`, drives `ConversationCamera.Enabled`.
- `:187-208` `SettingsPanel` rows: `Toggle` `conversation-camera`, `DropdownField` `interface-mode` (choices `Full, Adaptive`),
  `Toggle` `bark-captions`, `Toggle` `hit-markers`; the first two inside `controls-page`, captions inside `sound-page`.
- `:211-218` names in the clone: `shade, modal, identity, objective-box, top-actions, chat, key-hints, quickbar,
  dialogue-panel, dialogue-line, dialogue-responses, radio, notice`; labels `objective-title, objective, progress, credits,
  dialogue-text, modal-title, modal-subtitle`; `choice0`..`choice{GameSession.MaxChoices-1}` inside `dialogue-responses`;
  `dialogue-text` inside `dialogue-line`.
- `:219-235` `HudWindowLayout.Add/Hold/Held/Dispose`: a held window's inline `translate` is 0,0; PlayerPrefs key
  `AthenHill.HudLayout.v1.<id>`.

**`T/PlaytestUiTests.cs`**: `:91-121` `StashPanel.StoreAll/StoreAllSalvage/Click(id, fromLocker, shift, ctrl, n)` respect
locks; `:173-181` `CombatHud.ExperienceFraction` and `CombatHud.LevelBadge` (`A/Scripts/Combat/CombatHud.cs:366`, `:369`).

**Text-only files**: `T/GateNamesTests.cs:15-17` (`CityHUD.uxml` contains `text="Return to East Gate"` and
`R · Return to East Gate`; `StartupMenu.uxml` contains `tooltip="Resume your saved game"` and `Enter the city at East Gate`;
neither contains `West Gate`). `T/HomeJournalHotbarTests.cs:283-288` (`CityHUD.uxml` contains `name="journal-panel"`,
`name="stash-panel"`, `name="rest-panel"`, `name="objective-title"`, `name="slot1"`..`name="slot10"` and the text
`Open journal · J`; `CityState` has `Journal, Stash, Rest` and no `Notes`). `T/AssemblyBenchTests.cs:371-375` (see 2.4).
`T/SurvivalTests.cs:97` (`UI/Art/<icon without "-icon">.png` exists for every provision).

### 1.3 Presentation logic tested with no elements at all

These do not touch UI Toolkit, but they are the models the HUD and the windows draw from. A rebuild that keeps the model and
replaces the drawing leaves them green; a rebuild that moves logic into new presentation code must keep these APIs.

| File | What it pins |
|---|---|
| `T/InventoryTests.cs` | `InventoryView.Items/Overview/Details`; `:41-65` `session.ToggleInventory()` only from Play, `player.Blocked` while open, `Close()` first clears details, no toggle from Shop/MainMenu/Settings |
| `T/LatticeNavigationTests.cs` | `WorldMapMath.HeadingToPanel/RotatePanel`; `MapView` for the field minimap; `:36-46` `MinimapPresentation.Step(mode, changed, held, reducedMotion, now, dt)` (`A/Scripts/HudPresentation.cs:73`); `LatticeSensors.InRange` |
| `T/LatticeWristVisualTests.cs` | `Resources/Lattice/WristProcessor` has children `Wrist strap` and `Controller housing`, no colliders; `LatticeWristVisuals.ThirdPersonRevealOpacity` (0.17 s < 0.1, 0.32 s in 0.4–0.6, 0.42 s = 1) and `CheckWeight` (0 → 1 by 0.25 s, back to 0 by 0.65 s) |
| `T/LatticeModelTests.cs` | install/enable, NCU capacity, save restore, typed hotbar bindings (`HotbarModel.AssignProgram`) |
| `T/LatticeTerminalTests.cs` | terminal logic, `CityState.Grid`, `session.GridDestinations`, `SelectDestinationById`, notices, world-map relay marker |
| `T/WorldMapTests.cs` | `MapView`, scale bar 70–175 px (`:51`), label declutter, discovery, save; `:171-179` **only `UI/Map` is bound to M** |
| `T/WorldAtmospherePolishTests.cs` | `:49-54` music duck per `CityState` (Play 1, Dialogue/Stash/Rest/Map 0.65, Grid 0.4); `:131-139` `MapView` degenerate inputs |
| `T/CombatFeelTests.cs` | `:91-121` `HitMarkerState` (kill > critical > hit, fade, pop, no pop under Reduced Motion); `:123-141` shake; `:146-158` `VitalityWarning.Intensity/Pulse` (the low-vitality edge) |
| `T/BermsCombatProgressionTests.cs:166-167` | `CombatHud.FormatAmmoHud` contains `AP`/`18`, `STD`/`fallback` |
| `T/NpcBarkTests.cs:129-133` | `BarkRules.CaptionSeconds` (2.2 s minimum, take + beat, 8 s cap) |
| `T/BenchTutorTests.cs:190-247`, `T/BenchVisibilityTests.cs:120-132` | `BenchTutor.CaptionFlash/CaptionHeld/CaptionText/PromptKey`, `session.ActionLine` text |
| `T/ReducedMotionSettingsTests.cs` | `GameSettings.ReadReducedMotion/SaveReducedMotion`, QA prefix isolation, `session.ToggleReducedMotion()` |
| `T/ShowcaseCameraTests.cs:152-207` | photo mode rows (`PhotoControls`, `PhotoRow`), files |
| `T/SlateTests.cs` | Field Slate archive, search, gates, offline and online assistant, `LatticeRequirementAdvisor.Answer`; no `SlatePanel` |
| `T/ShopSellTests.cs:33-39`, `:64-86` | `SalvageSalePanel.Sellable` (static); `session.SellSalvage` only in `CityState.Shop`; notice `Mira does not buy that.` |
| `T/HomeJournalHotbarTests.cs` | `:55-65` input bindings; `HotbarModel`; `session.AssignHotbar/UseHotbar` (notice `Hotbar 9 is empty`); journal tracking |
| `T/SaveGameTests.cs`, `T/SurvivalTests.cs`, `T/FieldSupplyTests.cs`, `T/CarryMountsTests.cs`, `T/DevBridgeTests.cs` | hotbar and lattice save shape, `session.notice` wording, `CityState` gating of trade and dev commands |
| `T/FieldOrderTests.cs:114`, `:154`, `:164`, `:319` | the Field Notes objective string, including hard-coded rich text `<color=#8C877A>…</color>`, `•` bullets and newlines |
| `T/ArmourVestOrderTests.cs`, `T/IdentifyTests.cs:122`, `T/OpeningPacingTests.cs`, `T/JournalBenchTextTests.cs`, `T/FreightInvestigationTests.cs:131-138` | objective, journal and Field Notes wording |
| `T/CraftingSkillsToolsTests.cs`, `T/WeaponLoadoutTests.cs`, `T/RecipeChainTests.cs`, `T/CraftingProgressionPolishTests.cs:66-73`, `T/SteadyHandsTwoVisitTests.cs`, `T/CraftingSliceTests.cs:63` | `CraftingText` strings and the recipe pin |
| `T/BenchPlaytestTests.cs:298-306`, `T/BurnZonesTests.cs:319-325` | `Bench` map: A/E/D = `Shimmy`, V = `Swivel`, G = `ResetView`; Gameplay `Inspect` is Z and nothing else is on Z |

---

## 2. Consolidated contract

### 2.1 Element names looked up (sorted)

Where defined: `hud:N` = `A/UI/CityHUD.uxml` line N, `menu:N` = `A/UI/StartupMenu.uxml` line N, otherwise the script that
creates it. Native columns cite `script:line` with `K/` omitted (`city_loop` = `check_hall_district_city_loop.py`).

| Name | Defined | Edit Mode | Native |
|---|---|---|---|
| `ambience-volume`, `effects-volume`, `master-volume`, `music-volume` | `A/Scripts/SettingsPanel.cs:47-51` | – | check_settings_options:75,86-96; check_settings:77 |
| `anatomy-image` | `A/Scripts/CharacterLoadoutPanel.cs:350` | CLPT:84 | capture_loadout_native:152 |
| `anatomy-leaders` | `CharacterLoadoutPanel.cs:365` | LFT:147 | – |
| `anatomy-node-<slot>` | `CharacterLoadoutPanel.cs:372` | LFT:145 | capture_loadout_native:158 |
| `anti-aliasing`, `shadow-quality`, `texture-quality`, `post-processing`, `v-sync`, `window-mode` | `SettingsPanel.cs:93-104` | – | check_settings_options:99-103,112 |
| `apply-video`, `keep-video`, `revert-video` | `SettingsPanel.cs:112-117` | – | check_settings:97,103-104,109; check_settings_options:105-119; check_startup_menu:153,174,177; check_lattice_navigation:131 |
| `augmentation-details` | `CharacterLoadoutPanel.cs:491` | CLPT:86,88,91 | check_inventory_redesign:386,566 |
| `bark-captions` | `SettingsPanel.cs:57` | IPT:199 | check_showcase_interface:65-66 |
| `breakdown-<stat>` | `CharacterLoadoutPanel.cs:600` | CLPT:35,38 | check_inventory_redesign:548; city_loop:227,231 |
| `burn-risk` | `A/Scripts/BurnZones/BurnHud.cs:61` | – | check_lattice_navigation:344 |
| `camera-shake`, `camera-shake-value` | `SettingsPanel.cs:72`, `:132` | – | check_showcase_interface:51-54 |
| `character-capacity` | `CharacterLoadoutPanel.cs:65` | CLPT:32 | – |
| `character-scroll` | `CharacterLoadoutPanel.cs:74` | – | check_inventory_redesign:380,393,403,416; check_lattice_device_native:55 |
| `character-stat-details` | `CharacterLoadoutPanel.cs:75` | CLPT:36,40,43 | check_inventory_redesign:550; city_loop:237 |
| `character-stat-group-<group>` | `CharacterLoadoutPanel.cs:70`, `:548` | – | city_loop:224 (`-derived`) |
| `character-tab-<primary\|secondary\|stats\|implants\|armour>` | `CharacterLoadoutPanel.cs:62` | CLPT:31 | check_inventory_redesign:379,402,458,561; capture_loadout_native:215,218,234,268 |
| `chat`, `chat-heading`, `chat-footer`, `log`, `log-scroll` | hud:30 | IPT:214 (`chat`) | check_ui_reference:84,88,89; check_draggable_ui:124; city_loop:265 |
| `choice0`, `choice1`, `choice2`… | hud:53; `A/Scripts/CityHud.cs:144` | IPT:216; SST:116; GV2B:45 | check_inventory_redesign:476; check_lattice_device_native:187; check_lattice_navigation:77-78; check_home_journal_native:212,216; check_ui_reference:67 |
| `close` | hud:48 | HPT:39; GV2B:46 | – |
| `colonist-facts`, `colonist-mods` | hud:156; `A/Scripts/PackPanel.cs:722` | PPT:66,164 | – |
| `compass` | hud:22 | – | check_ui_reference:89; check_draggable_ui:124; city_loop:265 |
| `compass-tracked` | `A/Scripts/Combat/CombatHud.cs:152` | – | check_home_journal_native:203 |
| `controls-page`, `sound-page` | `SettingsPanel.cs:45`, `:43` | IPT:203-204 | – |
| `controls-tab`, `sound-tab`, `video-tab` | `SettingsPanel.cs:36-38` | – | check_showcase_interface:50,63; check_lattice_navigation:105,117; check_settings:88; check_settings_options:98,121; check_startup_menu:148,165 |
| `conversation-camera` | `SettingsPanel.cs:76` | IPT:199 | check_showcase_interface:51,59 |
| `credits` | hud:24 | IPT:215 | check_ui_reference:88 (font size) |
| `credits-button`, `inventory-button`, `hint-pause` | hud:175, hud:24, hud:43 | – | check_ui_reference:65-66 |
| `details-close`, `details-prices`, `details-quantity` | hud:137,142,141 | PPT:64,190,205 | – |
| `details-title` | hud:136 | PPT:189,193,202,208,221 | check_inventory_redesign:350,365; check_pack:130; city_loop:212 |
| `dialogue-line`, `dialogue-responses`, `dialogue-text` | hud:53 | IPT:214-217 | – |
| `dialogue-panel` | hud:53 | IPT:214; GV2B:38 | QA:1115 |
| `equipment-<slot>` | `CharacterLoadoutPanel.cs:370` (also `:118`, `:210`) | CLPT:33,58; LFT:145 | check_inventory_redesign:380,403,416,426,442; capture_loadout_native:158,235-243,255 |
| `equipment-inspector` | `CharacterLoadoutPanel.cs:380` | HPT:125,137; LFT:152,157 | – |
| `equipment-inspector-scroll` | `CharacterLoadoutPanel.cs:146` | – | check_inventory_redesign:385,388,398,404-410,563; check_lattice_device_native:276-277 |
| `equipment-result` | `CharacterLoadoutPanel.cs:81` | CLPT:50-51 | check_inventory_redesign:177 |
| `equipment-selection` | `CharacterLoadoutPanel.cs:76` | LFT:148,161 | capture_loadout_native:193 |
| `fab-columns`, `fab-recipes`, `fab-detail`, `fab-pistol` | hud:56,57,61,82 | GV2F:137 | – |
| `fab-description`, `fab-reason`, `fabricator-recipe`, `fabricator-stat` | hud:63,80,62,83 | HPT:38,69; GV2F:97,108; TCT:164; SHCT:504,514; WCT:226 | – |
| `fab-pin` | `A/Scripts/Crafting/FabricatorPanel.cs:50` | GV2F:85 | – |
| `fab-progress`, `fab-progress-label`, `fabricator-cancel` | hud:71,72,77 | TCT:162,178 | – |
| `fab-recipe-<recipeId>` | `FabricatorPanel.cs:81` | GV2F:73,84,105; TCT:165,175; HPT:51 | – |
| `fab-recipe-list`, `fabricator-ingredients`, `fab-slots`, `fab-stats` | hud:59,65,84,86 | HPT:37 | – |
| `fab-slot-<grip\|barrel\|cell>` | `FabricatorPanel.cs:109` | GV2F:86; HPT:84 | – |
| `fabricator-build`, `fabricator-overhaul` | `FabricatorPanel.cs:59`, `:55` | SHCT:501; GV2F:85; WCT:227 | – |
| `fabricator-craft`, `fabricator-fit`, `fabricator-remove` | hud:67-69 | HPT:39,67-83; GV2F:85,98,102; TCT:162-188; SHCT:501 | – |
| `fabricator-panel` | hud:55 | GV2F:82; GV2B:38 | – |
| `frame-limit`, `graphics-preset`, `resolution` | `SettingsPanel.cs:105`, `:96`, `:91` | – | check_lattice_navigation:129-130; check_settings:89-109; check_settings_options:109,113,119; check_startup_menu:150,167-169 |
| `grid-panel`, `inventory-panel`, `pause-panel`, `settings-panel` | hud:174, 90, 175, 50 | GV2B:38 | QA:1115 (`pause-panel`) |
| `hit-markers` | `SettingsPanel.cs:73` | IPT:205 | check_showcase_interface:51 |
| `hotbar` | hud:31 | – | check_ui_reference:89,91; city_loop:266 |
| **`hud`** | hud:9 | GV2B:44 | the pixel-mapping reference in check_inventory_redesign:132; check_playtest_ui_native:39; capture_loadout_native:61; check_draggable_ui:62; check_settings_options:76; check_lattice_navigation:151,327; check_lattice_field_native:113; city_loop:208,264; check_ui_reference:87; check_startup_menu:130,187 |
| `identity` | hud:10 | IPT:214 | check_lattice_navigation:345; check_ui_reference:89; check_draggable_ui:124,138; city_loop:265; `A/Scripts/CityHud.cs:641` |
| `implant-body-map` | `CharacterLoadoutPanel.cs:348` | CLPT:84 | check_inventory_redesign:384,392 |
| `install-augmentation-<item>`, `remove-augmentation` | `CharacterLoadoutPanel.cs:508`, `:498` | CLPT:88 | check_inventory_redesign:388,398,406,410; check_lattice_device_native:277 |
| `interaction` | hud:29 | – | check_draggable_ui:126; city_loop:266 |
| `interface-mode` | `SettingsPanel.cs:78` | IPT:199 | check_showcase_interface:51,55,61; check_lattice_navigation:114 |
| `inv-<itemId>`, `sch-<recipeId>` | `PackPanel.cs:15` (prefixes) | PPT:94-134,201-219 | check_inventory_redesign:346,426,441; check_pack:34,126; check_playtest_ui_native:150; check_home_journal_native:158-172; capture_loadout_native:251-303; city_loop:203; `A/Scripts/CityHud.cs:126` |
| `inventory-content` | hud:98 | PPT:62; GV2B:60-61 | – |
| `inventory-details` | hud:133 | PPT:63,186,192; GV2B:60-61 | check_inventory_redesign:349; check_pack:131; QA:1115 |
| `inventory-details-facts` | **defined nowhere** | PPT:204 (null-safe) | – |
| `inventory-empty`, `inventory-empty-title`, `inventory-grid` | hud:118,119,117 | PPT:66,114,115,188,206,223 | – |
| `inventory-overview`, `-name`, `-quantity`, `-description` | hud:123,126,127,128 | PPT:66,120,121,135 | check_pack:117 (`-name`) |
| `inventory-scroll` | hud:116 | PPT:67 | check_inventory_redesign:346,426,441; check_home_journal_native:101,106; check_lattice_field_native:144; city_loop:221 |
| `journal-mission-<id>` | `A/Scripts/Journal/JournalPanel.cs:101` | – | check_home_journal_native:196 |
| `journal-panel`, `stash-panel`, `rest-panel` | hud:177,178,181 | HPT:147; HJHT:284 (text) | – |
| `key-hints` | hud:43 | IPT:214 | check_ui_reference:89,91; check_draggable_ui:126; city_loop:266 |
| `lattice-action-<module>` | `A/Scripts/LatticeShell.cs:220` | – | check_lattice_device_native:94; check_lattice_navigation:98,243-307 |
| `lattice-app-<app>` | `LatticeShell.cs:62` | – | check_lattice_field_native:102 (`-lattice`) |
| `lattice-bind-<module>`, `lattice-hotbar-<n>` | `LatticeShell.cs:223`, `:123` | – | check_lattice_device_native:290-291,352-353 |
| `lattice-boot-overlay` | `LatticeShell.cs:135` | – | check_lattice_device_native:117,141,439 |
| `lattice-port-<slot>` | `LatticeShell.cs:103` | – | check_lattice_device_native:274; check_lattice_field_native:119 |
| `lattice-tab-hardware`, `lattice-tab-software` | `LatticeShell.cs:72`, `:71` | – | check_lattice_device_native:272-273,286-287; check_lattice_field_native:118 |
| `loadout-left`, `loadout-right` | hud:152,158 | PPT:66,150 | – |
| `loot-pack-grid` | **defined nowhere** | – | check_playtest_ui_native:183 (must be absent or hidden) |
| `loot-take-all` | `A/Scripts/Loot/LootPanel.cs:59` | – | check_playtest_ui_native:184 (text contains `R`) |
| `merchant-after`, `merchant-name`, `merchant-price`, `merchant-capacity`, `merchant-empty` | `A/Scripts/MerchantPanel.cs:93,86,92,96,77` | MPT:49-50; GV2F:138; SST:124; HPT:38 | – |
| `merchant-back`, `merchant-inspect` | `MerchantPanel.cs:84`, `:80` | – | check_inventory_redesign:540-543 |
| `merchant-balance`, `merchant-toolbar` | `MerchantPanel.cs:63`, `:59` | GV2F:138; GV2B:58; SST:124 | – |
| `merchant-browser`, `merchant-columns`, `merchant-detail` | `MerchantPanel.cs:65,64,83` | GV2F:137-143; GV2B:59 | check_inventory_redesign:491 |
| `merchant-detail-scroll` | `MerchantPanel.cs:85` | – | city_loop:220 |
| `merchant-filter-<all\|mods\|supplies…>` | `MerchantPanel.cs:71` | – | check_inventory_redesign:121,493,513,516,526; city_loop:177,185 |
| `merchant-item-<itemId>` | `MerchantPanel.cs:124` | HPT:93-103; GV2F:270,283; MPT:53-54 | check_inventory_redesign:479,505-527; check_lattice_device_native:203; check_lattice_navigation:88; `K/native_client.py:55-56` |
| `merchant-ledger-header` | `MerchantPanel.cs:72` | – | check_inventory_redesign:120 |
| `merchant-scroll` | `MerchantPanel.cs:76` | HPT:40; GV2F:137,141-142 | check_inventory_redesign:122,510-527; city_loop:219 |
| `merchant-search` | `MerchantPanel.cs:66` | – | check_inventory_redesign:501-506; check_lattice_device_native:194; check_lattice_navigation:84 |
| `merchant-sell-all` | `MerchantPanel.cs:95` | HPT:39,98,101; SST:125 | – |
| `merchant-tab-buy`, `merchant-tab-sell` | `MerchantPanel.cs:60-61` | HPT:39; GV2F:140; GV2B:46; SST:125 | check_inventory_redesign:525; city_loop:176,184 |
| `merchant-trade` | `MerchantPanel.cs:94` | HPT:39; GV2F:142,271,285; GV2B:46; MPT:51,62; SST:125 | check_inventory_redesign:519,529; check_lattice_device_native:204; check_lattice_navigation:91; city_loop:179,187 |
| `minimap`, `minimap-title`, `minimap-bearing` | `CombatHud.cs:449`; `A/Scripts/Map/MinimapView.cs:36`, `:42` | – | check_lattice_navigation:149-150,175,184,229-337 |
| `minimap-orientation`, `minimap-zoom` | `SettingsPanel.cs:81-82` | – | check_lattice_navigation:115-116 |
| **`modal`** | hud:47 | IPT:214; GV2B:41 | check_inventory_redesign:352,552; check_pack:83,140; check_draggable_ui:133,135; check_lattice_field_native:114; city_loop:214,217,240; `A/Scripts/NativeQa.cs:217`; QA:1115 |
| `modal-footer-right` | hud:184 | – | check_playtest_ui_native:131 |
| `modal-scroll` | hud:51 | – | check_lattice_device_native:55; check_lattice_field_native:119; city_loop:238 |
| `modal-title`, `modal-subtitle` | hud:48-49 | IPT:215 | – |
| `modification-socket-<n>` | `CharacterLoadoutPanel.cs:159`, `:406` | CLPT:89 | check_inventory_redesign:382,385,404,563; check_lattice_device_native:276 |
| `mute-all`, `next-track`, `test-effect`, `reset-sound`, `reset-controls` | `SettingsPanel.cs:48,63,64,65,88` | – | check_settings:74,81-83; check_showcase_interface:78 |
| `nametag-<npcId>` | `A/Scripts/CityHud.cs:156` | – | check_draggable_ui:130 |
| `new-game-confirm`, `startup-actions` | menu:18, menu:13 | GV2F:145 | QA:1115 |
| `notice` | hud:25 | IPT:214 | check_draggable_ui:123; city_loop:266 |
| `objective`, `progress` | hud:23 | IPT:215 | – |
| `objective-box` | hud:23 | IPT:214 | check_ui_reference:89,91; check_draggable_ui:124; city_loop:265 |
| `objective-title` | hud:23 | IPT:215; HJHT:284 | check_home_journal_native:201 (text contains `ROOF`) |
| `pack-col` | hud:99 | PPT:63,67,79; GV2B:61 | check_inventory_redesign:348; check_pack:83,140 |
| `pack-filter-<category>`, `pack-filter-name`, `pack-filters`, `pack-summary` | `PackPanel.cs:581`; hud:131,109,131 | PPT:66,107,108,111 | – |
| `pack-hotbar`, `pack-hotbar-help` | `PackPanel.cs:119`, `:122` | PPT:78; LFT:190 | check_home_journal_native:155; capture_loadout_native:307 |
| `packbar-slot1`..`packbar-slot10` | `PackPanel.cs:129` | PPT:80-82; LFT:191-195 | check_home_journal_native:155-173; capture_loadout_native:248-303 |
| `pack-search` | hud:108 | PPT:65 | check_inventory_redesign:370,373; check_pack:105 |
| `pack-slot-<slot>` (`sidearm`, `grip`, `barrel`…) | `PackPanel.cs:707` | PPT:149-173 | check_pack:114 |
| `pack-slot-capacity`, `pack-weight-capacity` | `PackPanel.cs:293-294` | – | check_inventory_redesign:351 |
| `pack-tab-items`, `pack-tab-schematics` | hud:101-102 | PPT:64 | – |
| `pack-view-browse`, `pack-view-fit`, `pack-view-stats` | hud:93,94,96 | GV2B:45 | check_inventory_redesign:378,547,560; city_loop:202,223 |
| `preview-col`, `preview-fallback`, `preview-view`, `preview-name` | hud:166,167,168,170 | PPT:63,66,183-194 | check_inventory_redesign:211,384,461,566; check_pack:83,119,132,140 |
| `quickbar` | hud:31 | IPT:214 | check_draggable_ui:121,126,129,138 |
| `radio`, `radio-text`, `radio-speaker` | hud:26 | IPT:214; GV2F:137-138 | city_loop:265 |
| `raise-<attribute>` | `CharacterLoadoutPanel.cs:620` | CLPT:42 | – |
| `reduced-motion`, `reset-ui`, `settings-button` | hud:175 | – | check_showcase_interface:22,112,120; check_draggable_ui:77; check_lattice_navigation:104; check_settings:71; check_settings_options:71; check_startup_menu:195 |
| `rest-morning` | `A/Scripts/Home/RestPanel.cs:20` | – | check_home_journal_native:250 |
| `settings-reduced-motion` | `SettingsPanel.cs:54` | – | check_lattice_device_native:449; check_startup_menu:146 |
| `shade` | hud:46 | IPT:214 | – |
| `shop-panel` | hud:54 | GV2F:139; SST:117 | – |
| `slate-address`, `slate-question` | `A/Scripts/Slate/SlatePanel.cs:51`, `:62` | – | check_lattice_field_native:82,92 |
| **`slot1`..`slot10`** | hud:32-41 (bound at `A/Scripts/HotbarView.cs:23`) | HJHT:285 (text) | check_home_journal_native:179; capture_loadout_native:126; check_draggable_ui:115-129; check_ui_reference:54,66; **`A/Scripts/NativeQa.cs:198`** |
| `socket-<…>`, `weapon-picture` | `CharacterLoadoutPanel.cs:231`, `:212` | – | check_inventory_redesign:461 |
| `start-game`, `startup-settings`, `startup-screen` | menu:15, 16, 3 | – | check_startup_menu:120,128,138,162,164,188; check_lattice_device_native:447 |
| `stash-pack-<item>`, `stash-locker-<item>` | `A/Scripts/Home/StashPanel.cs:64`, `:182` | – | check_playtest_ui_native:123-146; check_home_journal_native:239 |
| `stash-store-every`, `stash-store-salvage`, `stash-take-one` | `StashPanel.cs:52,54,50` | – | check_playtest_ui_native:139,143; check_home_journal_native:235,240 |
| `stash-pack`, `stash-locker`, `stash-actions`, `xp-row`, `xp-level`, `xp-value`, `level-up-badge` | read by `A/Scripts/CityHud.cs:633-641` | – | check_playtest_ui_native:99-119 through `hud.playtest` |
| `top-actions` | hud:24 | IPT:214 | check_ui_reference:89,91; check_draggable_ui:126; city_loop:265 |
| `you-col`, `you-stats`, `you-progress-fill`, `you-progress-label` | hud:148,164,162,161 | PPT:63,66,165 | check_pack:83,140 (`you-col`) |
| `you-pistol-stats`, `you-stat-<stat>` | `PackPanel.cs:746`, `:750` | PPT:153-175 | – |
| `<group>-drag-handle` | `A/Scripts/HudWindowLayout.cs:39` | – | check_draggable_ui:127 |

### 2.2 USS classes looked up

| Class | Edit Mode | Native |
|---|---|---|
| `inventory-tile`, `pack-cell`, `pack-chip`, `active-chip`, `tile-rare`, `short` | PPT:36,99,101,103,108,134,136 | – |
| `pack-ledger-quantity`, `inventory-tile-qty`, `inventory-tile-name` | PPT:94,103,104 | – |
| `pack-ledger-mass` | – | check_inventory_redesign:358 (font px) |
| `empty-slot` | PPT:81-82; LFT:194-195 | check_home_journal_native:180; capture_loadout_native:127 |
| `empty` (loadout slot), `you-stat-delta`, `you-stat-value`, `you-stat-note`, `better`, `rarity-rare` | PPT:151-189 | – |
| `packbar-fixed` | LFT:191-192 | – |
| `equipment-drag-ghost` | LFT:198 | capture_loadout_native:118 (also any name containing `tooltip`) |
| `fab-recipe`, `fab-group`, `locked`, `fab-slot`, `fab-stat-row`, `fab-input-count`, `have-short`, `have-ok`, `fab-stat-name`, `fab-stat-cell`, `fab-slot-mod` | HPT:48-84 | – |
| `fab-stat-header`, `blocked` | GV2F:108,110 | – |
| `fab-recipe-state` | TCT:175 | – |
| `merchant-row`, `merchant-row-quantity` | SST:126; GV2F:283 | – |
| `selected`, `rejected`, `modification-socket` | CLPT:35,38,51,85,89 | – |
| `anatomy-node` | LFT:146 | – |
| `item-fact--bad`, `item-fact-number`, `item-fact-label` | CLPT:115-118 | – |
| `locked` (stash and pack cells) | – | check_playtest_ui_native:136,151 |
| `character-stat-number` | – | check_inventory_redesign:557 (font px) |
| `checkpoint-guidance` | – | check_lattice_navigation:338 |
| `loot-toast-line` | – | QA:709 |

### 2.3 Files, paths and asset contents pinned

| Pinned | By |
|---|---|
| `Assets/AthenHill/UI/CityHUD.uxml` loads as a `VisualTreeAsset` and contains every name in 2.1 marked `hud:` | 12 Edit Mode files (1.1) |
| `Assets/AthenHill/UI/StartupMenu.uxml` loads; `new-game-confirm` and `startup-actions` siblings | GV2F:144-145 |
| `Assets/AthenHill/UI/CityHUD.uss` contains `#modal.pack-modal`, `#fabricator-craft:disabled`; `.inventory-details {…}` without `position: absolute` | PPT:68-69; GV2B:62-64 |
| every item icon class has a `background-image: url("…")` rule in a stylesheet `CityHUD.uxml` depends on | GV2F:292-308 |
| `Assets/AthenHill/UI/Art/preview-grid.png`; `UI/Art/<provision icon>.png` | PPT:70; `T/SurvivalTests.cs:97` |
| `Assets/AthenHill/Resources/UI/ImplantBody.png`, aspect = `AnatomyLayout.ImageAspect` | LFT:67-68 |
| `Assets/AthenHill/Data/Assembly/AssemblyHud.uss` contains exactly `.assembly-open #bark-caption { bottom: auto; top: 68px; }` | `T/AssemblyBenchTests.cs:374-375` |
| `Resources/Lattice/WristProcessor` with `Wrist strap`, `Controller housing` | `T/LatticeWristVisualTests.cs:11-18` |
| `Assets/AthenHill/Data/Controls.inputactions` bindings (2.6) | HJHT:57-64; `T/WorldMapTests.cs:173-178`; `T/BenchPlaytestTests.cs:300-305`; `T/BurnZonesTests.cs:321-324` |
| `Resources/Slate/index.json` and its pages | `T/SlateTests.cs:97-115` |

### 2.4 Assertions that pin pixel sizes, font sizes or positions

These need a deliberate update when the look changes. Edit Mode first, then native.

| Pin | Where |
|---|---|
| 22 salvage/refined/mod icon textures are 192 × 192 | `T/GameplayV2FixesTests.cs:309` |
| pack shows at least 24 cells, a whole number of rows (`PackPanel.MinimumCells`) | `T/PackPanelTests.cs:99-100` |
| pack list is one column (`panel.Columns()==1`) | `T/PackPanelTests.cs:93` |
| body-map layout valid at 30 sizes from 560×330 to 1600×900 | `T/LoadoutFixTests.cs:106-108` |
| body-part regions on the 1024×1536 figure | `T/LoadoutFixTests.cs:48-63`; `K/capture_loadout_native.py:25-39` (kept in step by hand) |
| bench HUD rectangles in 1920×1080 panel space: (960,100) is `Brann's captions`, (1700,1030) is `the pack-it-in control`, (960,540) free; every covered rect ends by y 160 or starts at y 1000 | `T/AssemblyBenchTests.cs:371-373` |
| bench caption strip `top: 68px` | `T/AssemblyBenchTests.cs:375` |
| world-map scale bar 70–175 px | `T/WorldMapTests.cs:51` |
| wrist raise timing: reveal < 0.1 at 0.17 s, 1 at 0.42 s; pose 0 → 1 by 0.25 s, 0 again by 0.65 s | `T/LatticeWristVisualTests.cs:23-35` |
| adaptive HUD timing in the test's model: fade in 0.2 s, fade out 0.5 s, quiet 5 s | `T/InterfacePresentationTests.cs:69`, `:92-98` |
| dialogue camera grace 0.25 s | `T/InterfacePresentationTests.cs:46-48`; `A/Scripts/HudPresentation.cs:20` |
| pack window ≈ 1000 × 512 physical px at 1080p (930–1070 × 450–590) | `K/check_inventory_redesign.py:356`; `K/check_hall_district_city_loop.py:215` |
| stats window ≈ 784 × 432 px at 720p | `K/check_inventory_redesign.py:556`; `K/check_hall_district_city_loop.py:241` |
| shop window ≈ 860 × 440 px at 1080p; `merchant-scroll` ≥ 100 px, `merchant-detail-scroll` ≥ 90 px, `inventory-scroll` ≥ 75 px high | `K/check_hall_district_city_loop.py:218-221` |
| `.pack-ledger-mass` text 12–14 physical px at 1080p | `K/check_inventory_redesign.py:359` |
| `.character-stat-number` text: first five 11–12 px, the rest 12–15 px at 720p | `K/check_inventory_redesign.py:558` |
| item details start at or right of the pack column's right edge (−3 px) | `K/check_inventory_redesign.py:350` |
| merchant detail right of the browser; chip row, header and list rows disjoint at 1080p and 720p | `K/check_inventory_redesign.py:492`, `:578` |
| `implant-body-map` wholly inside `character-scroll` | `K/check_inventory_redesign.py:394-396` |
| quiet HUD covers under 5 % of the screen at 1080p and 720p (union of `identity, compass, objective-box, top-actions, radio, chat, hotbar, notice, interaction, key-hints`) | `K/check_hall_district_city_loop.py:264-282` |
| device window (`modal`) inside `hud` at 1440×1080, 1920×800, 1280×720 | `K/check_lattice_field_native.py:108-116` |
| minimap inside `hud` at 720p; mission guidance does not overlap it; `burn-risk` starts ≥ 5 px below `identity` | `K/check_lattice_navigation.py:326-348` |
| minimap drag moves > 30 px left and > 20 px up, restores within 1 px | `K/check_lattice_navigation.py:176`, `:275`, `:319` |
| first-person wrist check: ≥ 100 green-phosphor pixels (g ≥ 65, g−r ≥ 24, g−b ≥ 8) in the lower-left crop x 10–24.5 %, y 59–90 % | `K/check_lattice_device_native.py:233-242`, `:221-223` |
| XP row inside `identity`; locker columns, actions and footer inside `modal`; `modal` inside the panel at 1920×1080, 1280×720, 3840×2160 | `K/check_playtest_ui_native.py:101-119` |
| body-map figure aspect 1024/1536 ± 0.01; dots on their body part at four window sizes | `K/capture_loadout_native.py:155`, `:318` |
| settings slider: click lands at `x + 217 + (width − 217)/2`, i.e. a 217 px label column | `K/check_settings_options.py:82` |
| hotbar slots square within 5 %; dragged window clamps to x,y ≥ 7; positions persist within 2 px | `K/check_draggable_ui.py:116`, `:135`, `:142` |
| small windows: `log` and `credits` font ≥ 20; seven HUD groups inside the window and five pairs not overlapping | `K/check_ui_reference.py:88-92` |

### 2.5 Texts asserted (player-facing wording that tests compare)

Edit Mode: the chip and group captions in 1.2 (PPT:136, HPT:50, GV2F:111); `Nothing here matches.` (PPT:115); `×1` (PPT:94);
`MODS` (PPT:107); `CITY VISIT` (PPT:165); `Rare part · neither Mira nor Brann will trade it` (PPT:190);
`Parts: ` / `workbench at Salvage` (PPT:135); `N carried · N in locker · N still needed` (HPT:60-65);
`Missing parts: 1 × Scavenger's Broken Pistol.` (HPT:69); `Sell 3 · 3 cr` (HPT:98); `Buy one · 12 cr` (GV2F:271);
`Fitted to your Scrap Pistol` (GV2F:108); `Build by hand` (SHCT:502); `Working` (TCT:175); `Bench time: ` (TCT:164);
`CONDITION 65 / 100` (WCT:226); `AUGMENTATION SLOTS  3`, `Salvaged Ocular Display`, `No implant installed`, `the arms slot`
(HPT:126; LFT:153,158); `reorder`, `1 and 2 follow your weapons` (LFT:190); `Return to East Gate`,
`R · Return to East Gate`, `Enter the city at East Gate`, `Resume your saved game` (`T/GateNamesTests.cs:15-16`);
`Open journal · J` (HJHT:286); dropdown choices `Full`, `Adaptive` (IPT:201).

Native: `N UP` (`K/check_lattice_navigation.py:250`); a text starting `OPTICAL INTERFACE` and containing `LATTICE ONLINE`
(`K/check_lattice_device_native.py:455-456`); `Train Rifle` and `Rifle X / 20. Need Y more`
(`K/check_lattice_field_native.py:85-88`); `Search: records/identity` (`:98`); footer contains `Shift-click` and `Ctrl-click`
(`K/check_playtest_ui_native.py:132`); `loot-take-all` contains `R` (`:184`); `LV 1`, `0 / 100`, `LEVEL UP` (`:100-105`);
`objective-title` contains `ROOF` (`K/check_home_journal_native.py:202`); `character-stat-details` contains `Movement`,
`Base`, `Growth`, `Dependencies`, `Agility`, `%` (`K/check_hall_district_city_loop.py:242`); camera-shake value starts `100`
(`K/check_showcase_interface.py:54`); help line contains `reorder` and `1 and 2` (`K/capture_loadout_native.py:308`).

### 2.6 Behaviour that must survive unchanged

Input and state

- Gameplay map: `Fire` on left mouse and F; no `Orbit`; `Slot0` on 0 and `Slot1`…`Slot0` for all ten; `FreeCursor` on Left
  Alt (HJHT:57-64). M is bound once, to `UI/Map` (`T/WorldMapTests.cs:171-179`). `Inspect` alone on Z
  (`T/BurnZonesTests.cs:319-325`). Bench keys A/E/D, V, G (`T/BenchPlaytestTests.cs:298-306`).
- `session.ToggleInventory()` works only from Play; open pack blocks the player; `Close()` clears details before closing; no
  toggle from Shop, MainMenu or Settings (`T/InventoryTests.cs:54-62`).
- Inspecting an item never creates a second modal scope: one Escape closes the pack (PPT:209, 222;
  `K/check_inventory_redesign.py:367`).
- `CityState` names are read as strings by every native check (4.3). `Notes` must not come back (HJHT:288).

Windows and focus

- `UiNavigation.TabStops(modal)`: no scrollbars, nothing behind the modal, disabled controls skipped, one stop per field
  (GV2B:41-52). Fabricator: one tab stop for the whole schematic list and the action order in GV2F:83-86. Merchant: only the
  selected row has `tabIndex 0` (MPT:53-54).
- Fabricator actions act on the visibly selected schematic and report where focus goes next (`FocusAfterAction`,
  `ActionFocus`; GV2F:95-106, TCT:174, 188).
- Selection survives a layout switch (`ToggleItemFormat`, PPT:95-97) and a refresh.
- `HudWindowLayout.Hold` puts a moved window back at its authored place while held (IPT:219-235).

HUD rules

- `AdaptiveHudModel` rules and panel ids (IPT:73-154); `MinimapPresentation.Step` (`T/LatticeNavigationTests.cs:36-46`);
  `DialogueLayoutRule` (IPT:30-64); Reduced Motion cuts instead of fading everywhere it is tested (IPT:147-153;
  `T/CombatFeelTests.cs:110-121`, `:146-158`; `T/LatticeNavigationTests.cs:41`).
- `session.Notify/Record/Radio` never overwrite each other; pickups are logged without a banner (GV2F:164-174); radio timing
  and queue (GV2F:149-162; GV2B:68-99).
- The implants page never starts the 3D preview camera (`WantsPreview == false`, CLPT:83;
  `K/check_inventory_redesign.py:384`); the preview camera stops when the pack closes (`:468`); the pack list has no idle
  turntable (`:357`).

Transactions through panels

- Buying, selling, crafting, fitting, removing, overhauling, storing and equipping go through the session and are atomic
  (HPT:88-106; GV2F:265-288; MPT:56-63; TCT:156-189; CLPT:45-61; PUT:91-121). A rejected drop changes nothing and reports why.
- Locks: locked kinds are skipped by Store all, Store all salvage and selling (PUT:91-134).
- Hotbar: 1 and 2 fixed to weapons, items move or swap, one slot per item, order saved (LFT:167-176; HJHT:75-94).

Saves and preferences

- Save stays version 4; `hotbar`, `lockedItems`, `map`, `lattice`, `survival`, `stash`, `journal` are additive
  (`T/WorldMapTests.cs:133`; PUT:71; `T/LatticeTerminalTests.cs:211`; HJHT:205).
- PlayerPrefs keys: `AthenHill.HudLayout.v1.<id>` (IPT:234); settings under prefix `AthenHill.Settings.v1.`
  (`A/Scripts/GameSettings.cs:87`) with keys `Interface`, `ReducedMotion` and a separate `QA.` namespace
  (`T/ReducedMotionSettingsTests.cs:22-23`; `K/check_inventory_redesign.py:98`).

### 2.7 Constructor signatures and private members the tests reach by reflection

Changing these breaks tests even when behaviour is unchanged.

| Member | Declared | Used by |
|---|---|---|
| `PackPanel(VisualElement root, GameSession, CraftingSession, CharacterPreview, HashSet<string> iconClasses)` | `A/Scripts/PackPanel.cs:58` | PPT:77; LFT:189 |
| `PackPanel.Select(string)`, `OnTileKey(KeyDownEvent,string)` (private) | `PackPanel.cs:468`, `:475` | PPT:201,219 |
| `PackPanel` public: `Opened`, `Refresh`, `Columns`, `SelectedKey`, `ToggleItemFormat`, `SetFilter`, `SetSearch`, `SetTab(Tab)`, `MoveHotbar`, `ClearHotbar`, `MinimumCells` | `PackPanel.cs` | PPT; LFT:193-197 |
| `MerchantPanel(VisualElement hud, GameSession, CraftingSession)`; private `Trade()`, `SellStack()`; public `Refresh`, `Select`, `SetMode(bool)` | `A/Scripts/MerchantPanel.cs:54`, `:241`, `:249`, `:101` | HPT:36,99,102; GV2F:279; MPT:56 |
| `FabricatorPanel(VisualElement root, GameSession, CraftingSession)`; `Opened`, `Select`, `Move`, `Order`, `Selected`, `Craft`, `Fit`, `Remove`, `Cancel`, `Overhaul`, `BuildByHand`, `UpdateProgress`, `ProgressShown`, `ProgressText`, `ActionFocus`, `FocusAfterAction`, static `ModSummary` | `A/Scripts/Crafting/FabricatorPanel.cs:44`, `:131`, `:176`, `:370` | HPT; GV2F; TCT; SHCT; WCT |
| `CharacterLoadoutPanel(VisualElement root, GameSession, CraftingSession, Func<string> selectedItem, Action changed)`; private fields `section`, `selectedSlot`, `signature`; private `SelectStat`, `SelectStatGroup`, `Place` (7 string arguments), `RemoveSelected`, `ChooseModification`; public `Refresh`, `WantsPreview`, `DescribeItem`, static `EmptySlotCopy` | `A/Scripts/CharacterLoadoutPanel.cs:54`, `:20`, `:567`, `:537`, `:647`, `:624`, `:275`, `:414` | CLPT:14,34,48,59,87; HPT:110-135; LFT:143-160 |
| `JournalPanel(VisualElement panel, GameSession, QuestJournal)`; `Opened`, `ShowNotes(bool)` | `A/Scripts/Journal/JournalPanel.cs:21` | HPT:147-148 |
| `SettingsPanel(VisualElement panel, GameSettings, GameSession)`; `Dispose` | `A/Scripts/SettingsPanel.cs:32` | IPT:196,207 |
| `StashPanel(VisualElement panel, GameSession, CraftingSession, …)`; `StoreAll`, `StoreAllSalvage`, `Click`, static `IsSalvage` | `A/Scripts/Home/StashPanel.cs:28` | PUT:95-118 |
| `HudWindowLayout(VisualElement root)`; `Add`, `Hold`, `Held`, `Dispose` | `A/Scripts/HudWindowLayout.cs:23` | IPT:223-232 |
| `GameSettings` private field `prefix`, private generic `Read<T>(string, T)`, properties `Sound`, `Video`, `Draft` | `A/Scripts/GameSettings.cs:87`, `:141` | IPT:161-164,190-192; `T/ReducedMotionSettingsTests.cs:33` |
| `GameSession` properties set by reflection: `Shop`, `State`, `ActiveStationId`, `Character`, `Journal`, `HasStarted`, `Device`, `GridProgress`, `ActiveNpc`; private `Awake` | `A/Scripts/GameSession.cs` | most rigs |
| `CharacterPreview` private `weaponRoot`, `Begin`, `End` | `A/Scripts/CharacterPreview.cs:52`, `:258`, `:279` | PPT:241-248,277 |
| `CityHud.IsDisplayedIn` (static) | `A/Scripts/CityHud.cs:259` | IPT:144-145 |

---

## 3. Test files with no interface dependence (list only)

ActorAirMotionTests, AmbientWalkerStopsTests, ArmPoseMathTests, ArmourBenchArtTests, ArmourBenchSteadyHandsTests,
ArmourEconomyTests, ArmourTraining (helper, no tests), ArmourVoiceTests, AssemblyJobTests, BenchStationTests,
BermsDangerTests, BermsExpanseTests, BermsExplorationTests, BermsProgressionDataTests, BrannJobsTests, CharacterFeelTests,
CharacterModelTests, CharacterModificationTests, CharacterMotionAssetTests, CheckpointAssetTests, CombatAudioTests,
CombatBalanceTests, CombatVerbsTests, DayNightTests, FPHandsV2Tests, GameplayV2SceneTests, HealthTests, LightBudgetTests,
LivingWardTests, LootTests, NativeTreeShadowReviewTests, NextLevelEnemiesTests, OuterBermsRobotAssetTests,
PlayerLocomotionTests, PlayerRenderPoseTests, PlaytestWorldCombatTests, RifleHandsTests, ShopModelTests,
SteadyHandsFirstBuildTests, TalkSightTests, TorrOrenPlaytestTests, WardenKitTests, WastelandAtmosphereTests, WeatherTests.

(44 files. Checked by searching each for UI Toolkit types, panel and HUD class names, `.uxml`/`.uss`, UI asset paths,
`session.notice`, objective, hotbar and `CityState`. BermsDangerTests, CombatVerbsTests, DayNightTests and
WastelandAtmosphereTests mention Reduced Motion only for world effects. BermsExplorationTests uses `WorldMapDiscovery` for
survey cairns, a gameplay rule.)

The 34 files in 1.3 sit between the two groups: no elements, but they pin the models and wording the interface shows.

---

## 4. Native checks

### 4.1 How they see the interface

- The player runs with `--athen-qa <dir>` (`K/check_inventory_redesign.py:99`). Commands are files in that folder; answers
  are `snapshot.json`, `ui-layout.json`, `dev-state.json`, `crafting.json`, `settings.json`, `pointer.json`, `profile.json`.
- **`uiSnapshot`** (`A/Scripts/NativeQa.cs:206-218`) walks `document.rootVisualElement.panel.visualTree` and writes every
  element that has a name or is a `TextElement`: `name, type, visible, enabled, focusable, tabIndex, delegatesFocus, text,
  value, choices, bounds (worldBound in panel units), fontSize, classes, hasBackground`; plus `width, height, state, focused,
  modalTabStops`. Any named UI Toolkit element on that one panel is therefore visible to native checks with no extra code.
- `document` is `FindAnyObjectByType<UIDocument>()` (`A/Scripts/NativeQa.cs:41`). The scene has **one** UIDocument; photo mode
  is deliberately hosted inside it "so the scene keeps a single UIDocument for QA and focus handling"
  (`A/Scripts/Camera/PhotoMode.cs:336`). Panel settings: scale with screen size, reference 1920 × 1080, match 0.5
  (`A/UI/CityPanel.asset:21-29`).
- Scripts turn panel bounds into window pixels with the `hud` element's bounds as the full-panel rectangle
  (`K/check_inventory_redesign.py:130-138`), then send real XTEST clicks, drags and wheel ticks. One script assumes 1920 × 1080
  directly (`K/check_lattice_device_native.py:54`); the start menu uses `startup-screen` (`K/check_startup_menu.py:120-121`).
- Keyboard focus is read from `snapshot.json` `session.focused` (`A/Scripts/NativeQa.cs:204`); `QA.focus_ui`/`activate`
  press Tab until the named element has focus, then Return (`QA:410-422`).
- `snapshot.json` is written every frame and dereferences `Q<Button>("slot1")` (`A/Scripts/NativeQa.cs:198-199`).

### 4.2 Per script

Names are in 2.1; this table gives state read, keys pressed and screenshots.

| Script | Launch and fixture | State read (beyond `session.state`) | Real keys and pointer | Captures |
|---|---|---|---|---|
| `K/check_lattice_device_native.py` | `QA.launch` with `--athen-lattice-boot`; fresh save, a legacy v4 fixture, a Reduced Motion run | `lattice.{bootSeen,used,max,minimap}`, `lattice.wrist.{active,firstPerson,overlay,checkMounted,blend,armourFit,bodyMounted,pistolMounted,rifleMounted,pistol,rifle}`, `camera.firstPerson`, `combat.{health,Nano,enemies,viewModelVisible,rifleViewModelVisible}`, `session.{notice,credits}`, `interaction.{prompt,shop}`, the save file | Return, F1 (open device, also skips boot), Escape, E, 1, 2, 5, 7, G, Ctrl+A, typing; clicks with wheel scrolling | `01-optical-boot`, `02-baseline-hud`, `02-first-person-bare-wrist`, `03-field-supply-chips`, `04-third-person-wrist`, `05-capacity-and-program`, `06-first-person-guards`, `07-pistol-handoff`, `07-rifle-handoff`, `07-*-resumed`, `08-continue`, `09-reduced-motion-boot`; frame profiles |
| `K/check_lattice_field_native.py` | `showcase_qa.kit_save` plus cargo and an active cartography module, twice | `map.navigation.contacts`, frame profiles (`allocatedBytes`, `layoutPasses`), all visible text | Tab, Escape, Left Alt, W, F1, J, M, L, typing, Ctrl+A, Return; wheel over `inventory-scroll` | `assistant-known-rifle`, `home-1440x1080`, `home-1920x800`, `home-1280x720`, `inspect-wrist-720`; samples `quiet`, `scrolling-pack`, `walking` |
| `K/check_lattice_navigation.py` | old-format v4 save, then a restart at 720p with the same config | `map.navigation.{tier,threat,headingUp,widthMetres,contacts,diagnostic,identitySeen,legacy}`, `map.view.scale`, `lattice.used`, `showcase.photo.active`, `settings.json` `{previewing,frameLimit}`, the save file | M, Escape, E, F1, P, 2, F, W, Left Alt, Tab/Return/Home/Down through Settings, Alt + left-drag on `minimap-title` | `legacy-full-survey`, `tamsin-sensor-counter`, `ward-north-up`, `video-preview`, `photo-hidden-survey`, `signal-<text>`, `berms-tactical`, `berms-legacy-720`, `berms-survey-720` |
| `K/check_lattice_trade_native.py` → `K/check_hall_district_city_loop.py` | fresh save | `session.{credits,quantities,boughtFlask,soldScrap,spoken,focused}`, `cursor.visible`, `camera.yaw`, `modalTabStops` | E, W, Tab, Shift+Tab, Return, Down, Escape, relative mouse motion | `hud_quiet_1080`, `shop_open`, `shop_after_trade`, `basic_general_sign_after_trade`, `pack_purchased_flask_1080`, `pack_stats_720`, `hud_quiet_720`; writes `lattice-trade.json` |
| `K/check_inventory_redesign.py` | version-3 fixture from a seed save, High preset, own systemd scope | `dev-state.json` `character.{equipped,modifications,stats,packSlotsUsed,packSlotCapacity,carryWeight,packWeight,…}`, `preview.{active,showingWeapon,yaw}`, `session.{purchases,sales}`; `settings.json`; `session.quantities` | Tab, Right, Return, Escape, E, Shift+Tab, Ctrl+A, BackSpace, typing; clicks, wheel, 16-step drags between `equipment-*` and `inv-*`, drag on `preview-view` | `01-pack-details-1080`, `02-implants-augmentation-1080`, `03-armour-motor-1080`, `04-primary-overview-1080`, `04-primary-rotated-1080`, `05-secondary-*`, `06-merchant-details-1080`, `07-merchant-1280x720`, `08-stats-1280x720`, `08-implants-1280x720`, `failure-state` |
| `K/check_showcase_interface.py` | `kit_save`; one restart on the same config | `hud.{interfaceMode,conversationCamera,conversationCameraSetting,barkCaptions,hidden,opacity,topCentre.depth}`, `showcase.photo.{active,selected,hudVisible}`, `interaction.prompt` | Escape, Tab, Return, Home, Left Alt, P, Down; bridge `interfaceMode` | `settings-controls`, `settings-sound`, `adaptive-quiet`, `photo-mode-hud-shown` |
| `K/check_playtest_ui_native.py` | `kit_save` with salvage; one restart | `hud.playtest.{xp,stash,loot,locks,modal,panel}` (`A/Scripts/CityHud.cs:626-643`), `home.stash`, `crafting.json` caches, the save file | Tab, Escape, L (lock), E, R (take all); Shift-click, Ctrl-click, right-click, hover; bridge `dev.ui.xp`, `dev.ui.stash`, `dev.ui.cache`, `dev.ui.save`, `resize` to 1920×1080, 1280×720, 3840×2160 | `xp-level-up`, `locker-<w>x<h>` × 3, `locker-locked-cell`, `pack-locked-cell`, `loot-window`, `after-take-all` |
| `K/check_pack.py` | a copied save plus extra items (30 Sep 2026; records, asserts nothing) | `session.focused` after each key | Tab, arrows, Return, typing, BackSpace, Escape; hover and drag on `preview-view` | `01-pack-1080`, `02-schematics`, `03-filter-mods`, `04-search-alloy`, `05-hover-barrel-slot`, `06-colonist-turned`, `07-details-shard`, `08-pack-1280x720` |
| `K/check_home_journal_native.py` | v3 fixture with a legacy hotbar; one restart | `hotbar[]`, `cursor.{lockState,visible,freed}`, `journal.{missions,tracked,trackedTarget,trackedLabel}`, `home.{leased,doorOpen,doorLocked,insideZone,confined,stash,stored,rested}`, `combat.{health,Armed,weaponId,ShotsFired}`, `camera.firstPerson`, `interaction.{npc,choices}`, `burn.Outside`, the save file | Tab, Escape, Left Alt, 7, 0, 2, J, T, E, left mouse; drags `inv-*` → `packbar-slot*` | `pack-with-hotbar-strip`, `pack-hotbar-assigned`, `hud-hotbar`, `journal-order`, `journal-home`, `compass-tracked`, `linn-housing`, `home-*`, `stash-open`, `stash-moved`, `rest-open`, `woke-at-bunk`, `cam_home_*`, `continue-at-home` |
| `K/capture_loadout_native.py` | `kit_save` plus belt, patrol pack and a head implant; one restart | `hotbar[]`, `session.{notice,focused}`, the save file | Tab, Escape, 7, 8; drags between `packbar-slot*`, `inv-*`, `equipment-*`; right-click; Escape and Tab held mid-drag; four window sizes | `implants-<size>`, `armour-<size>` × 4 sizes, `implants-eye-selected-1920x1080`, `implants-head-selected-1920x1080`, `drag-in-progress`, `hotbar-3-onto-5`, `hotbar-final-order`, `hud-after-restart` |
| `K/check_startup_menu.py` | fixed `LinuxDevelopment` build or `ATHEN_MENU_PLAYER` | `session.{state,focused,reducedMotion}`, `audio.paused`, `settings.json` `{timeScale,previewing}`, `player.position`, window size | W, Space, Escape, Tab, Return, Home, Down; mouse click on `startup-settings` | `startup-1920x1080`, `startup-settings-sound`, `startup-settings-video`, `startup-1280x720`, `started-game` (each must not be blank: summed channel deviation > 15) |
| `K/check_settings.py` | fixed build or `ATHEN_SETTINGS_PLAYER`; one restart | `settings.json` `{sound,video,draft,previewing,msaa,renderScale,track,timeScale}`, `audio.volume`, `player.position` | Escape, Tab, Return, Home, End, Left, Right, Down, W | `sound-initial`, `sound`, `video-initial`, `video-confirm`, `video-1280x720`, `video-timeout`, `restarted-1280x720` |
| `K/check_settings_options.py` | as above | `settings.json`, `audio.{volume,sources[].group}` | as above plus a mouse click on the master slider | `sound-mouse-and-channels`, `video-custom-options`, `fullscreen-preview`, `video-1024x768`, `sound-1024x768` |
| `K/check_draggable_ui.py` | fixed build; optional Xvfb | `session.{state,notice}`, `camera.{yaw,pitch}`, `player.position` | Escape, Tab, J, 5; left-drags, Ctrl-drags | `default-square-hotbar`, `dragged-inventory`, `dragged-journal`, `dragged-paused`, `custom-layout`, `restored-layout`, `custom-1280x720`, `custom-1024x768` |
| `K/check_ui_reference.py` | fixed build, switches the monitor to 1920×1080 with `xrandr` | `session.{state,focused,notice}`, `pointer.json` `overUi` | 5, 6, Escape, E, Tab, Return | `hud-follow`, `hud-1080p`, `hotbar-click`, `inventory`, `notes`, `pause`, `credits`, `shop-final`, `cam_hill`, `cam_gate`, `hud-<w>x<h>`, `inventory-<w>x<h>` |

### 4.3 State names and timing the scripts depend on

- States compared as strings: `MainMenu`, `Play`, `Paused`, `Settings`, `Dialogue`, `Shop`, `Inventory`, `Journal`, `Map`,
  `Slate`, `Lattice`, `LatticeBoot`, `Stash`, `Rest`, `Loot`.
- Tab → `Inventory`: `K/check_inventory_redesign.py:343-345`, `:368`, `:546`; `K/check_lattice_field_native.py:141-142`;
  `K/check_pack.py:79`; `K/check_playtest_ui_native.py:149`; `K/check_home_journal_native.py:149-150`;
  `K/capture_loadout_native.py:200-203`; `K/check_showcase_interface.py:105`; `K/check_hall_district_city_loop.py:200-201`;
  `K/check_draggable_ui.py:131`. Tab again or Escape returns to `Play`.
- F1 → `Lattice`, J → `Journal`, M → `Map`, L → `Slate`, each from the previous window without closing it first
  (`K/check_lattice_field_native.py:79-81`); the `lattice-app-lattice` dock button returns to `Lattice` (`:102-103`); a
  hardware port click moves to `Inventory` (`:119-120`).
- Several scripts press Tab, wait 0.6–0.8 s and read the layout or click at once (`K/check_showcase_interface.py:105`,
  `K/check_pack.py:139`, `K/check_playtest_ui_native.py:149`). An open animation must leave the state set and the elements
  hit-testable inside that time, or these need longer waits.
- The wrist raise is expected to reach `blend ≥ 0.97` within 2 s of F1 and hand back within 2 s of Escape
  (`K/check_lattice_device_native.py:215`, `:225`); under Reduced Motion it must not activate at all (`:461-462`); while idle
  and unarmed in first person the overlay camera must be off (`:392`).
- Cursor: locked and hidden in Play; free in any window and while Left Alt is held
  (`K/check_home_journal_native.py:147-150`, `:177`, `:181-182`). The harness never moves the pointer while the cursor is
  locked (`QA:160-170`).
- Dialogue choices are reached as `choice<N>` by Tab and Return; Escape leaves.
- Typing in `slate-question` must not trigger the J/M/L/F1 shortcuts (`K/check_lattice_field_native.py:90`); letters typed in
  `pack-search` must not move focus (`K/check_pack.py:102-105`).

### 4.4 Stale or weak scripts in the list

- `K/check_ui_reference.py:63` expects key 5 → `Inventory`, key 6 → a `Notes` state, and `:54-56` a click on `slot1` giving a
  `Water Flask` notice. `CityState` has no `Notes` (`A/Scripts/GameSession.cs:13`; HJHT:288) and slot 1 is the primary weapon
  since 5 Oct 2026 (HJHT:79). Last touched 5 Oct 2026.
- `K/check_draggable_ui.py:117` expects slots 1–6 enabled and 7–10 disabled, `:122` the same `Water Flask` notice, `:135`
  key 5 opening a modal. Same vintage.
- `K/check_pack.py` asserts nothing; it records focus and layout into `report.json`.
- `K/check_settings.py`, `K/check_settings_options.py`, `K/check_startup_menu.py` use names that still exist (2.1) but were
  not run here; whether they pass on the current build is unknown.
- Ten of the fifteen listed scripts use `QA`: the four `check_lattice_*`, `check_inventory_redesign`,
  `check_showcase_interface`, `check_playtest_ui_native`, `check_home_journal_native`, `capture_loadout_native` and
  `check_pack`. The first nine are the ones with assertions that reflect the current game. The city loop behind
  `check_lattice_trade_native` uses `K/native_client.py` with real input.

---

## 5. How many tests, and how to run a filtered set

- 95 `.cs` files, 96 fixtures (`AssemblyBenchTests.cs` holds two; `ArmourTraining.cs` is a helper with none), all in namespace
  `AthenHill.Tests`, one assembly `AthenHill.EditModeTests`. No `[Category]` attributes and no Play Mode tests.
- **849 cases** in the last recorded run (`unity/evidence/lattice/20261124/editmode.xml`, 849 passed, 285 s). That file was
  produced in the Codex worktree (`/home/teknetik/.codex/worktrees/lattice-interface/…` in its assembly path), with the same
  95 fixture names as this worktree. By source: 755 `[Test]` + 17 `TestCase`-only methods = 772 methods; parameter rows
  bring it to 849 (`BenchPlaytestTests` 37, `BenchVisibilityTests` 42 through `Values`/`ValueSource`).
- Filtering works by fixture name: `art/salvage_shop_20261001/run_tests.sh:7` passes `-testFilter "<filter>"` to
  `-runTests -testPlatform EditMode`. The programme's own `editmode.sh` wrapper is outside the repository and was not read.

Suggested sets (case counts from the recorded run):

| Set | Fixtures | Cases |
|---|---|---|
| A. builds real UI | PackPanelTests 14, HudPanelsTests 5, GameplayV2FixesTests 16, GameplayV2Batch2Tests 6, CharacterLoadoutPanelTests 6, LoadoutFixTests 7, MerchantPanelTests 3, TimedCraftingTests 9, SteadyHandsCraftTests 23, WeaponConditionTests 11, SalvageShopTests 8, InterfacePresentationTests 21, PlaytestUiTests 6 | 135 |
| B. reads UI files as text | GateNamesTests 2, HomeJournalHotbarTests 12, AssemblyBenchTests 21 (+ AssemblyInstalledBenchTests 1), SurvivalTests 7 | 43 |
| C. HUD and device models | InventoryTests 5, LatticeNavigationTests 7, LatticeWristVisualTests 3, LatticeModelTests 5, LatticeTerminalTests 6, WorldMapTests 13, WorldAtmospherePolishTests 10, CombatFeelTests 14, BermsCombatProgressionTests 6, NpcBarkTests 11, BenchTutorTests 12, ReducedMotionSettingsTests 4, ShowcaseCameraTests 21, SlateTests 15, ShopSellTests 5, SaveGameTests 16, FieldOrderTests 8 | 161 |

A filter for interface work is A + B + C: 35 fixtures, 339 cases. Example value for `-testFilter` (a regular expression
on the full name): `AthenHill\.Tests\.(PackPanel|HudPanels|GameplayV2Fixes|GameplayV2Batch2|CharacterLoadoutPanel|LoadoutFix|MerchantPanel|TimedCrafting|SteadyHandsCraft|WeaponCondition|SalvageShop|InterfacePresentation|PlaytestUi|GateNames|HomeJournalHotbar|AssemblyBench|AssemblyInstalledBench|Survival|Inventory|LatticeNavigation|LatticeWristVisual|LatticeModel|LatticeTerminal|WorldMap|WorldAtmospherePolish|CombatFeel|BermsCombatProgression|NpcBark|BenchTutor|ReducedMotionSettings|ShowcaseCamera|Slate|ShopSell|SaveGame|FieldOrder)Tests`.
The filter syntax was taken from the in-repo script, not tried. The full 849 still has to pass before a build.

---

## 6. What must not break

1. **`Assets/AthenHill/UI/CityHUD.uxml` must keep loading from that path with the names marked `hud:` in 2.1**, or the 36
   cases in 12 Edit Mode files that clone it fail at construction, plus the two that read it as text. If the Anchor apps get
   new UXML, either keep these names in this file or move the tests in the same change.
2. **Panels must still construct and refresh on a detached tree** with no UIDocument, no `CityHud`, a null `CraftingSession`
   (MPT:48), a null `CharacterPreview` (PPT:77) and, for `SettingsPanel` and `StashPanel`, an empty root. New presentation code
   that needs a camera, a render texture, a world-space host or `resolvedStyle` in its constructor breaks every panel test.
3. **Visibility that tests read is inline `style.display`**: `inventory-empty`, `you-pistol-stats`, `.you-stat-note`,
   `preview-col`, `preview-fallback`, `inventory-details`, `fab-progress`, `fabricator-build`, `fabricator-craft`,
   `equipment-selection`. Moving these to class toggles makes the tests read `Null`.
4. **One UIDocument, with `slot1` and `modal` in it.** `A/Scripts/NativeQa.cs:41` takes any UIDocument;
   `:198-199` dereferences `slot1` every frame; `:217` needs `modal`. A second document for a world-space Anchor, or removing
   those two elements, breaks every native check, not just the interface ones.
5. **`hud` must stay a full-panel element**, because every script maps panel units to window pixels through its bounds
   (2.1). If the Anchor is drawn into a render texture or tilted in the world, `worldBound` no longer maps linearly to the
   screen and every native click, drag and wheel on Anchor content misses. That is the main cost of a true world-space
   interactive panel for this project's QA.
6. **`CityState` names and the keys Tab, F1, J, M, L, P, Escape, E, 1–0, G, T, R, Left Alt** as used in 4.3. Changing what Tab
   opens changes nine scripts.
7. **Identifiers that say "lattice"** for the wrist device: state names, element names, save block, launch flag, snapshot
   key (section 0, item 1).
8. **Transactions stay in the session and models.** Tests drive buy, sell, craft, fit, equip, store and hotbar moves through
   panels and compare model state; presentation may change, the calls and their atomic results may not (2.6).
9. **The reflected members in 2.7.** Renaming a private field such as `CharacterLoadoutPanel.section` fails tests with a
   null reference, not a readable message.
10. **Wording in 2.5**, including the East Gate strings, `Open journal · J`, the chip and group captions and the hard-coded
    `<color=#8C877A>` in the objective text (`T/FieldOrderTests.cs:114`): a new palette will not change that colour unless the
    model string is changed with its test.
11. **Icon rules**: each item icon needs a `.‹icon› { background-image: url("…") }` rule in a stylesheet `CityHUD.uxml`
    depends on, with a 192 × 192 texture for the 22 salvage icons (GV2F:290-311). Replacing icons with 3D item renders must
    keep or re-target this test.
12. **Reduced Motion** cuts every fade and skips the wrist pose (IPT:147-153; `K/check_lattice_device_native.py:461-462`;
    `K/check_showcase_interface.py:111-119`).
13. **The pixel pins in 2.4** will fail by design when window sizes and type sizes change. Update them in the same change as
    the layout, with the new target written in the check's message.
14. **The green-phosphor pixel test** (`K/check_lattice_device_native.py:233-242`) fails if the wrist display moves from the
    lower left or stops being green; it is non-fatal in the loop but still sets `passed` to false (`:481-482`).
15. **Save version 4 and the PlayerPrefs keys in 2.6.**
