# inventory-loadout: map of the current field pack, loadout and previews

Read-only map of the code as it stands on branch `claude/ashfall-interface` (commit `bca667dff`). Nothing was run.

Path shorthand used throughout: **A** = `unity/AthenHill/Assets/AthenHill`. Line numbers are 1-based in the files as read on 24 Nov 2026.

Files read in full: `A/Scripts/PackPanel.cs` (850), `InventoryView.cs` (42), `ItemDetailsView.cs` (129), `ItemFacts.cs` (174), `ItemLocks.cs` (41), `CharacterLoadoutPanel.cs` (824), `CharacterPreview.cs` (292), `AnatomyLayout.cs` (163), `CarryMounts.cs` (167), `PackDrop.cs` (122), `Crafting/WeaponLoadout.cs` (266), `Crafting/RecipePinView.cs` (26), `A/UI/EquipmentIcons.uss` (54), `A/Editor/CharacterPreviewInstaller.cs` (96), the six test files, `unity/tools/check_inventory_redesign.py` (610), `unity/tools/capture_loadout_native.py` (341). Followed out of scope only as far as needed: `A/UI/CityHUD.uxml`, parts of `A/UI/CityHUD.uss` and `A/UI/LatticePack.uss`, `A/Scripts/CityHud.cs`, `GameSession.cs`, `HotbarModel.cs`, `HotbarView.cs`, `CharacterModel.cs`, `Crafting/CraftingModel.cs`, `UiNavigation.cs`, `LatticePanelLayout.cs`, `DevBridgeCommands.cs`, head of `LatticeShell.cs` and `Combat/LatticeWristVisuals.cs`.

## 0. Where the task brief is wrong or assumes something that is not there

| Brief says or implies | What the code has |
|---|---|
| The pack has **sort** | No sort anywhere. Items are listed in catalog order (`InventoryView.Items`, `A/Scripts/InventoryView.cs:27-29`; test "keeps catalog order" `A/Tests/Editor/PackPanelTests.cs:46`). Schematics are ordered by `RecipeGroup` (`PackPanel.cs:383`). |
| Transactions for **drop** and **use** | The pack has neither. There is no "drop item" action and no "use" action in `PackPanel` or `CharacterLoadoutPanel`. Items are used only from the hotbar in play (`GameSession.UseHotbar`, `A/Scripts/GameSession.cs:589-615`). `PackDrop.cs` is something else: G sets the whole worn pack on the ground outside the walls. |
| `A/Resources/WeaponPreviews` holds the weapon previews | It holds one file, `FieldRifle.glb` (9.9 MB, one node, one mesh, 29,785 triangles, 3 images, no skin, no named children). The pistol preview is cloned from the scene object `PlayerCombat.heldPistol`. `CraftWeapon.previewPrefab` is null for both weapons in `A/Data/Crafting/WardCrafting.asset:20` and `:99`, so the two hard-coded fallbacks in `PackPanel.cs:322-323` are what actually run. |
| "cameras, RenderTextures" (plural) | One camera and one RenderTexture, shared by the weapon view, the colonist column and the ARMOUR body map. |
| Hotkeys for Equip / Compare / Mod / Drop (as in the concepts) | None exist. The only pack hotkeys are L (lock), Enter (inspect), digits (hotbar), Delete/Backspace (clear strip cell), arrows, Tab/Esc, Ctrl+Left/Right (switch app). |
| The wrist device is the "Anchor", the ocular HUD the "Lattice" | Today the code and UI call the **wrist device and its app shell "Lattice"** (`LatticeShell`, "LATTICE OS" rail, `LatticePack.uss`, `LatticeWristVisuals`, implant slot `implant_wrist` with core equipment `lattice_wrist_processor`, `A/Resources/CharacterCatalog.asset:714-721`). The pack is already one of five "personal apps" in that shell, labelled **"Loadout"** (`A/Scripts/LatticeShell.cs:11-13`). A 0.65 s left-forearm "wrist check" already plays when an app opens from play (`A/Scripts/Combat/LatticeWristVisuals.cs:14`, `CityHud.cs:430`). |

## 1. Anatomy of the pack window

### 1.1 Host

The pack is not its own window. It is `#inventory-panel` inside the shared `#modal` (`A/UI/CityHUD.uxml:47`, `:90-173`), shown when `session.State==CityState.Inventory` (`A/Scripts/CityHud.cs:355`). `CityHud` adds class `pack-modal` to `#modal` (`CityHud.cs:350`), sets the title "Field pack", subtitle "Pack, loadout and colonist" (`:396`), the footer hint (`:398`) and the close button text "Close · Tab / Esc" (`:362`). `LatticeShell` inserts a status rail as the modal's first child and an app dock as its last (`LatticeShell.cs:52-64`). `LatticePanelLayout.FillModalViewport(root,inventory)` pins `#inventory-panel` to the height of `#modal-scroll`'s viewport (`PackPanel.cs:64`, `A/Scripts/LatticePanelLayout.cs:10-28`).

Style sheets, in load order (`CityHUD.uxml:3-7`): `CityHUD.uss`, `MerchantPanel.uss`, `EquipmentIcons.uss`, `LatticeTerminal.uss`, `LatticePack.uss`. `LatticePack.uss` is last and overrides most pack sizes in `CityHUD.uss`.

### 1.2 Authored tree (CityHUD.uxml)

```
#inventory-panel                                   uxml:90
  .pack-view-tabs                                  uxml:92
    Button #pack-view-browse  .pack-view-tab  "Pack"     uxml:93
    Button #pack-view-fit     .pack-view-tab  "Fit"      uxml:94
    Button #pack-view-detail  .pack-view-tab  "Details"  uxml:95  (display:none except .compact.small-window, LatticePack.uss:116-117)
    Button #pack-view-stats   .pack-view-tab  "Stats"    uxml:96
  #inventory-content .inventory-content            uxml:98   (row of four columns)
    #pack-col .pack-col.tech-panel                 uxml:99
      .pack-tabs                                   uxml:100
        Button #pack-tab-items "PACK"  .pack-tab             uxml:101
        Button #pack-tab-schematics "SCHEMATICS" .pack-tab   uxml:102
        Button #pack-view-format .pack-view-format "Tiles"   uxml:103
        .pack-credit-readout > Label #pack-credit            uxml:104
      #pack-capacity .pack-capacity                uxml:106  (filled by code, 1.3)
      .pack-tools                                  uxml:107
        .pack-search-box > .pack-search-glyph, TextField #pack-search (max-length 32), Label #pack-search-placeholder   uxml:108
        #pack-filters .pack-filters                uxml:109  (chips built by code)
      #pack-ledger-header .pack-ledger-header      uxml:111  (ITEM / QTY / KG / UNIT)
      ScrollView #inventory-scroll                 uxml:116
        #inventory-grid .inventory-grid            uxml:117  (tiles built by code)
        #inventory-empty > #inventory-empty-title, #inventory-empty-subtitle   uxml:118-121
      #inventory-overview (icon, name, quantity, description)  uxml:123-130  — display:none since 2 Oct (`CityHUD.uss:358`), still written by code and read by tests
      .pack-footer > Label #pack-filter-name, Label #pack-summary   uxml:131
      (#pack-hotbar is appended here by code, 1.3)
    #inventory-details .inventory-details.tech-panel   uxml:133  (the item inspector)
      .modal-heading.details-heading > emblem, Label #details-title, Button #details-close   uxml:134-138
      .details-body                                 uxml:139
        .details-icon-frame > #details-icon         uxml:140
        Label #details-quantity, Label #details-prices   uxml:141-142
        ScrollView #details-scroll > Label #details-description   uxml:143-145
        (#inventory-details-facts .item-facts is inserted before the description by ItemDetailsView, ItemDetailsView.cs:32-36)
    #you-col .you-col.tech-panel                    uxml:148
      .pack-tabs > Label "LOADOUT"                  uxml:149  (hidden by LatticePack.uss:18)
      #character-loadout .character-loadout         uxml:150  (everything in 1.4 is built here)
      .loadout > #loadout-left, .colonist-card (#colonist-name, #colonist-faction, #colonist-facts), #loadout-right   uxml:151-159  — legacy
      .you-progress > #you-progress-label, #you-progress-value, #you-progress-fill   uxml:160-163  — legacy
      #you-stats .you-stats                         uxml:164  — legacy
    #preview-col .preview-col.tech-panel            uxml:166
      #preview-fallback .preview-fallback.insignia  uxml:167
      #preview-view .preview-view  (tooltip "Drag to turn · double-click to face")   uxml:168
      four .preview-corner (tl tr bl br)            uxml:169
      .preview-caption > Label #preview-name, Label #preview-hint   uxml:170
```

"Legacy" = the pre-character-sheet loadout. `CharacterLoadoutPanel.Refresh` hides those three blocks with class `character-legacy-hidden` whenever `session.Character!=null` (`CharacterLoadoutPanel.cs:123-126`), which is always the case in the game. They are still built and updated (`PackPanel.BuildLoadout` `:696-725`, `BuildStats` `:726-758`, `UpdateYou` `:759-810`) and **Edit Mode tests assert on them**, because the test rig has no Character (`PackPanelTests.cs:143-176`).

### 1.3 Parts built by `PackPanel`

| Part | Built in | Names and classes |
|---|---|---|
| Capacity meters | `BuildCapacity` `PackPanel.cs:283-296` | two `.pack-capacity-meter` each with Label `.pack-capacity-value` (`#pack-slot-capacity`, `#pack-weight-capacity`), `.pack-capacity-track` > `.pack-capacity-fill` (+ `.capacity-full`), Label `.pack-capacity-help` (hidden, `LatticePack.uss:31`). Text: `SLOTS  u / m`, `WEIGHT  w / l kg` (`UpdateCapacity` `:297-309`) |
| Filter chips | `BuildChips` `:572-584` | Button `#pack-filter-<id>` `.pack-chip` (+ `.active-chip`), `userData`=filter id. Items: `InventoryView.Categories` (all, supplies, salvage, refined, mods; `InventoryView.cs:17-24`). Schematics: "all" plus one per `RecipeGroup` that has recipes (labels in `groupChips`, `PackPanel.cs:19`) |
| Grid / ledger rows | `Tile` `:429-467`, filled by `RebuildGrid` `:386-427` | Button named `inv-<itemId>` or `sch-<recipeId>`, class `.inventory-tile` (+ `.tile-uncommon`/`.tile-rare`, `.ready`, `.short`, `.selected`, `.locked`). Children: `.inventory-tile-icon` (+ the item's icon class), `.inventory-tile-name`, and either (tiles) `.inventory-tile-qty` + `.inventory-tile-bar` or (ledger) `.pack-ledger-quantity.terminal-table-value` + `.pack-ledger-mass.terminal-table-value`. Padlock `.tile-lock` > `.tile-lock-shackle`, `.tile-lock-body` (`ItemLockMark.Apply`, `ItemDetailsView.cs:114-125`). Tile view pads the grid with plain `.pack-cell` elements to full rows and at least `MinimumCells`=24 (`:17`, `:402-403`) |
| Hotbar strip | `BuildHotbarStrip` `:116-158` | `#pack-hotbar .pack-hotbar` appended to `#pack-col` > `.pack-hotbar-head` (Label `.pack-hotbar-title` "HOTBAR", Label `#pack-hotbar-help`) and `.pack-hotbar-row` with ten Buttons `#packbar-slot1..10`, classes `.hotbar-slot.packbar-slot` (+ `.packbar-fixed` on 1-2, `.packbar-fixed-last` on 2, `.empty-slot`, `.weapon-slot`, `.slot-depleted`, `.slot-unmounted`, `.drop-target`). `userData`=`HotbarDrop{slot}`. Cell content comes from the HUD's own renderer: `HotbarView.Describe/Fill/MarkCarry` (`RefreshHotbarStrip` `:178-195`, `HotbarView.cs:53,93,111`) |
| Legacy loadout cells | `BuildLoadout` `:696-725` | `.loadout-slot` > Label `.loadout-slot-label`, `#pack-slot-<slot>` `.loadout-cell` (slots: `sidearm` + the pistol loadout's slots); facts rows `#colonist-<id>` |
| Legacy stats | `BuildStats` `:726-758` | `#you-vitality`, `#you-nano`, `#you-pistol-stats` > `#you-stat-<stat>` with `.you-stat-value`, `.you-stat-delta` (+ `.better`/`.worse`), `.you-stat-note` |

### 1.4 Parts built by `CharacterLoadoutPanel` inside `#character-loadout`

Constructor, `CharacterLoadoutPanel.cs:54-99`:

```
#character-loadout
  .character-tabs                      :59   Buttons #character-tab-primary|secondary|stats|implants|armour  .character-tab  (:60-64)
  Label #character-capacity            :65   "CARRY x / y kg   PACK x / y kg" (display:none, `CityHUD.uss:369`; still asserted by `CharacterLoadoutPanelTests.cs:32`)
  Label #character-vitals              :66
  #character-stat-groups               :67   Buttons #character-stat-group-attributes|skills|derived  (:68-72)
  #character-stat-header               :73
  ScrollView #character-scroll         :74   (body = contentContainer, rebuilt per page)
  Label #character-stat-details        :75
  Label #equipment-selection           :76
  .character-actions                   :77   Buttons #character-equip "Equip selected", #character-remove "Remove", #character-upgrade "Upgrade"  (:78-80)
  Label #equipment-result .character-result (+ .rejected)   :81
```

Page bodies (rebuilt whenever the signature string at `:136-140` changes):

| Page (`section`) | Built in | Elements |
|---|---|---|
| PRIMARY / SECONDARY | `BuildEquipment` `:204-250` | Button `#equipment-<slotId>` `.character-slot` (`userData`=`Target{slot}`); `#weapon-picture .weapon-picture` + item icon class (2D picture, `:212-213`); optional on-bench notice (`:216-217`); Button `#activate-<slot>` "Make active"/"Active weapon" (`:221`); CONDITION block with `#weapon-repair` or `#weapon-repair-cancel` (`BuildCondition` `:252-270`); "ATTACHMENT SLOTS" `.weapon-sockets` with Buttons `#socket-<slot>` `.character-slot.weapon-socket` (`userData`=`Target{socket,weapon}`, `:228-234`); "WEAPON STATS" one `Foldout #weapon-stat-<statId>` `.character-breakdown` per `WeaponStats.Ids` entry (22 of them) with a "Base · Mod · Character" line (`:240-249`) |
| IMPLANTS / ARMOUR | `BuildAnatomy` `:343-412` | `#anatomy-layout .anatomy-layout` > `#implant-body-map` or `#armour-body-map` `.anatomy-map` containing `Image #anatomy-image .anatomy-image` (+ `.armour-live-figure` or `.armour-anatomy-image`), `#anatomy-leaders .anatomy-leaders` (painted in `DrawLeaders` `:331-342`), then per slot a Button `#equipment-<slotId>` `.character-slot.anatomy-slot` (+ `.compact`) and a dot `#anatomy-node-<slotId>` `.anatomy-node` (+ `.selected`); beside the map `ScrollView #equipment-inspector-scroll` > `#equipment-inspector .equipment-inspector` (heading, title, `.equipment-inspector-icon`, description, `DescribeItem` text, `#modification-sockets .modification-sockets` with Buttons `#modification-socket-<i>` `.character-slot.modification-socket`, then `#augmentation-details .augmentation-details` with `#remove-augmentation` and `#install-augmentation-<itemId>` buttons, `BuildModificationPanel` `:489-513`). Empty slot: guidance copy (`EmptySlotCopy` `:414-431`) and Buttons `#equip-carried-<itemId>` (`CompatibleEquipment` `:480-488`) |
| STATS | `BuildStats` `:544-566`, `StatRow` `:597-621` | header cells `.character-stat-caption`/`.character-stat-number`/`.character-stat-points`; per row `.character-stat-line` > Button `#breakdown-<id>` `.character-stat-select` (+ `.selected`) and, for attributes and skills, Button `#raise-<id>` "+" |

All slot buttons come from one factory, `EquipmentButton` (`:525-536`): `.character-slot` (+ `.empty`) > `.character-slot-icon` (item icon class, or a "+" Label `.character-slot-empty-mark`) and `.character-slot-copy` > `.character-slot-label`, `.character-slot-value`.

### 1.5 Views, tabs, formats

Two independent sets of tabs plus a format toggle. All state is in memory on the single `PackPanel` instance, so it survives closing and reopening the pack but is not saved.

| Control | State field | Effect |
|---|---|---|
| `#pack-view-browse` / `-fit` / `-stats` / `-detail` | `fitView`, `statsView`, `detailsView` (`PackPanel.cs:45`), `SetView` `:271-276` | Classes on `#inventory-panel`: `pack-fit-view`, `pack-stats-view`, `pack-detail-view` (`:237-239`). Browse: pack 54 % + inspector. Fit: pack 31 % + loadout column (+ preview column 20 % on weapon pages). Stats: loadout column only, on its STATS page. Details: narrow windows only, inspector replaces the list (`LatticePack.uss:11-21`, `:116-123`) |
| `#pack-tab-items` / `#pack-tab-schematics` | `ActiveTab` (`Tab.Items`/`Tab.Schematics`, `:14`, `:48`), `SetTab` `:340-346` | Swaps grid content and chips. The Schematics tab is hidden until the crafting model exists (`:203`) |
| `#pack-view-format` | `tilesView` (`:45`), `ToggleItemFormat` `:260-264` | Default is the **ledger** (one row per item: icon, name, QTY, KG/UNIT). "Tiles" switches to 64 px cells. Schematics always use tiles (`Ledger` `:503`). Button text shows the *other* format (`:234`) |
| `#character-tab-*` | `section`, `fitSection` (`CharacterLoadoutPanel.cs:20`), `ShowSection` `:102-112` | Default `SECONDARY`. STATS chosen from here sets `statsView` through `RefreshLoadout` (`PackPanel.cs:265-270`) |
| `#character-stat-group-*` | `statGroup` (default "Derived", `:21`) | Attributes / Skills / Derived table |
| Filter chips | `itemFilter`, `schematicFilter` (`PackPanel.cs:44`), `SetFilter` `:347-351` | A filtered-out selection moves to the first visible entry (`:389-393`) |
| Search | `searchText`, `ApplySearch` `:353-358` | Case-insensitive substring on the **name only**, trimmed (`InventoryView.Matches`, `InventoryView.cs:30`) |

Footer text: `#pack-filter-name` and `#pack-summary` ("n of m kinds · k items carried" / "n of m known · k with parts on hand", `PackPanel.cs:414-426`). Credits: `#pack-credit` (`:246`).

## 2. Interactions and where they are handled

### 2.1 Pointer

| Gesture | On | Result | Handler |
|---|---|---|---|
| Click | grid tile | selects (via the button's focus) and shows it in the inspector | `FocusInEvent` → `Select` `PackPanel.cs:450`, `ClickEvent` `:451-455`, `Select` `:468-474` |
| Double-click | grid tile | (a) if the item is equipment: quick-equip into the slot it fits, switching the loadout page; (b) on narrow windows in Browse view: open the Details view. Both handlers fire | (a) `BindInventory` `CharacterLoadoutPanel.cs:668-672` → `QuickEquip` `:796-804`; (b) `PackPanel.cs:454` → `OpenNarrowDetails` `:484-488` |
| Right-click | item tile | lock / unlock the item kind | `PackPanel.cs:463` → `ToggleLock` `:490` |
| Hover | tile, legacy slot cell | writes the hidden overview strip only | `:448-449`, `:711-712`, `UpdateOverview` `:587-616` |
| Drag (left, >7 px) | item tile | starts an item drag; a ghost (icon + name) follows the pointer; the loadout page that holds the item's slot is shown and fitting slots get `.drop-valid`; Fit view is forced | `BindDrag` `CharacterLoadoutPanel.cs:673-682`, `MoveAt` `:716-738` (threshold `:718`), `ShowWhereItGoes` `:779-794`, `PackPanel.RefreshLoadout` `:267` |
| Drag | equipped slot button, weapon socket button | drags the equipped item / fitted mod | `BindDrag` calls at `:211`, `:233`, `:371` |
| Drag | strip cell 3-0 | drags the hotbar binding (cells 1-2 do not drag) | `BindHotbarCell` `:685-694` |
| Drop | see table below | | `DropAt` `:744-770` |
| Right-click | occupied strip cell 3-0 | clears it | `PackPanel.cs:133` |
| Click | strip cell | focuses it (needed for the digit-key move) | default Button focus |
| Left-drag | `#preview-view` | turns the weapon / colonist (yaw only) | `DragStart/Move/End` `PackPanel.cs:829-839`, registered `:95-98` |
| Double-click | `#preview-view` | yaw back to 0 | `:99` |
| Left-drag, double-click | `#anatomy-image` on ARMOUR (live figure) | same turn / face | `CharacterLoadoutPanel.cs:357-361` |
| Click | slot button, socket button, stat row, action buttons | select / act | `ChooseSlot` `:271-274`, socket lambda `:231`, `ChooseModification` `:275`, `SelectStat` `:567-583`, actions `:78-80` |
| Ctrl + left press | any drag source | **no drag starts** (`e.ctrlKey` test at `:677` and `:689`): Ctrl-drag is reserved for moving HUD windows (`A/Scripts/HudWindowLayout.cs:136`, controls copy `CityHUD.uxml:175`) | |

Drop targets, resolved by walking up from `panel.Pick(position)` and reading `userData` (`:747-748`):

| Dragged from | Dropped on | Result (`DropAt`) |
|---|---|---|
| strip cell | another strip cell | `MovedOnHotbar(from,to)` → `PackPanel.MoveHotbar` (move or swap) `:754` |
| strip cell | anywhere else | `MovedOnHotbar(from,0)` → `ClearHotbar` `:753` |
| pack tile | strip cell 1 or 2 | equip as primary / secondary: `Place(item,…,weaponSlot,…)` `:761` |
| pack tile | strip cell 3-0 | `DroppedOnHotbar(item,slot)` → `session.AssignHotbar` `:762` |
| equipped slot or socket | strip cell | refused: "Only carried items go on the hotbar…" `:760` |
| anything | element with `Target` userData (slot button, socket button) | `Place(item,slot,socket,weapon,dest.slot,dest.socket,dest.weapon)` `:764` |
| equipped slot / socket | anywhere inside `#pack-col` | unequip / remove mod back to the pack `:765-768` |
| anything | elsewhere | refused: "Drop onto an equipment slot, a compatible socket, or the pack." `:769` |

Drag plumbing worth knowing: the same handlers are registered on the root (trickle-down) and on each source (`:82-87`, `DragCallbacks` `:701-709`); both Pointer and Mouse event variants are handled; a 100 ms scheduled watchdog drops after two ticks with the left button up (`:93-98`); `CancelDrag` (`:806-815`) runs on a new press, Escape, pointer cancel, capture loss, page change (`ShowSection` `:105`), tab change (`PackPanel.SetTab` `:343`) and `PackPanel.Closed` (`:221`). `RemoveGhosts` deletes every `.equipment-drag-ghost` under the root (`:817-821`). The ghost is positioned at pointer − 36 px (`:733`).

### 2.2 Keyboard

| Key | Context | Result | Handler |
|---|---|---|---|
| Tab (no Shift) | Play or Inventory | toggle the pack | `GameSession.HandleDeviceShortcut` `A/Scripts/GameSession.cs:743-744` (reads `Keyboard.current` directly; there is no "Inventory" input action). Suppressed while a TextField has focus, a pointer is captured or a HUD window is being dragged (`AppKeyboardBusy`, `CityHud.cs:274-279`) |
| Esc | Inventory | close (first clears `DetailItemId` if set) | `GameSession.cs:154`, `Close` `:788` |
| Esc | during a drag | cancels the drag (`CharacterLoadoutPanel.cs:86`). The native check tolerates the pack also closing (`unity/tools/capture_loadout_native.py:256-260`) |
| Ctrl + Left / Right | any personal app | previous / next app | `GameSession.cs:737-741` |
| Arrows (also WASD outside the search field) | `#pack-col` | one handler for search, strip, chips, tabs and grid | `Navigate` `PackPanel.cs:520-570`, registered trickle-down `:94` |
| ↑ / ↓ in search | search field | ↑ to the active tab button, ↓ to the grid (or chips); Left/Right stay with the caret | `:526-533` |
| Enter in search | search field | focus the grid | `:92` |
| Arrows in grid | tile | `UiNavigation.GridStep` with `Columns()`; ↑ from the first row goes to the active chip; ↓ from the last row goes to strip cell 1 | `:562-569` |
| Arrows on chips / tabs / strip | | Left/Right step; ↑/↓ move between the bands | `:534-561` |
| Enter / keypad Enter | tile | select and (narrow windows) open Details; never sets `DetailItemId` | `OnTileKey` `:475-483` |
| L | focused item tile | lock / unlock | `:477`. The global L (Field Slate) is held back while an `inv-` tile has focus (`session.LockKeyOwned`, `CityHud.cs:125-126`, `GameSession.cs:747`) |
| 1-9, 0 (also keypad) | strip cell focused | move that cell to the pressed slot (swap); 1-2 refuse with a notice | `PackPanel.cs:140-152` |
| 3-9, 0 | item selected, no strip cell or TextField focused, Items tab | assign the selected item to that hotbar slot; 1/2 give a notice | `:153-156` |
| Delete / Backspace | strip cell | clear it | `:134` |
| Arrows in the loadout column | `#character-loadout` | tabs Left/Right, ↓ into the page; body-map slots ↑/↓ in list order, → into the inspector, ← back to the selected slot | `NavigateHost` `CharacterLoadoutPanel.cs:432-479` |
| ↑ / ↓ | stat rows | step, selecting on focus | `StatRow` `:601-608` |

Focus on open: Stats tab if the stats view is up, else the Details tab on narrow windows, else the selected tile, else the modal's Close button (`PackPanel.Opened` `:214`).

Not present: Shift-click, Alt-click, split stack, context menu, hotkeys for equip/compare/mod/drop.

Tooltips: tiles, slots, strip cells and the preview set `.tooltip` strings, but I found no runtime tooltip presenter (no `TooltipEvent` handler under `A/Scripts`). Treat the strings as data that tests read (`CharacterLoadoutPanelTests.cs:58`) unless another mapper finds the presenter.

## 3. Model transactions

The panels never mutate inventory themselves. Every change goes through one of these; all return `bool` with an `out string reason`. `CharacterLoadoutPanel.Result` (`:634-639`) writes the outcome to `#equipment-result`, forces a rebuild and, on refusal, also raises a `session.Notify` notice. `HumanReason` (`:640-646`) turns reason codes into sentences (`CraftingText.Reason`).

### 3.1 Router: `CharacterLoadoutPanel.Place` (`:647-666`)

`void Place(string item,string fromSlot,string fromSocket,string fromWeapon,string toSlot,string toSocket,string toWeapon)`

| Case | Call |
|---|---|
| target is a weapon socket | `Craft.TryFit(toWeapon,item,out reason)`; refused first if the item came from a slot/socket or the mod's slot ≠ the socket (`:651-657`) |
| target slot, an augmentation socket is selected on that slot, item is a `CharacterModification` from the pack | `Character.TryInstallModification(toSlot,selectedModification,item,out reason)` (`:660`) |
| target slot, item came from a weapon socket | refused (`:661`) |
| target slot, item came from another slot | `Character.TryMove(fromSlot,toSlot,out reason)` (`:662`) |
| target slot, item from the pack | `Character.TryEquip(item,toSlot,out reason)` (`:663`) |

Callers: "Equip selected" (`:78`), drops (`:761`, `:764`), `QuickEquip` (`:803`).

### 3.2 Signatures

| Action | Signature | File:line | Notes |
|---|---|---|---|
| Equip | `bool CharacterModel.TryEquip(string itemId,string slot,out string reason)` | `A/Scripts/CharacterModel.cs:212` | Swaps the old item back to the pack and returns its installed components in the same commit; checks `CanEquip` (`:186`: slot lock, compatibility, quantity, requirements, installation facility) |
| Unequip | `bool TryUnequip(string slot,out string reason)` | `:246` | Refuses a bench-locked slot and Lattice core slots ("The Lattice core must stay fitted…") |
| Move between slots | `bool TryMove(string source,string destination,out string reason)` | `:258` | Swaps, carrying components and crafted quality |
| Install augmentation / component | `bool TryInstallModification(string equipmentSlot,int socketIndex,string itemId,out string reason)`; pre-check `CanInstallModification(…)` | `:118`, `:107` | Called from the inspector's `#install-augmentation-*` button (`CharacterLoadoutPanel.cs:508`) and from `Place` |
| Remove augmentation | `bool TryRemoveModification(string equipmentSlot,int socketIndex,out string reason)` | `:127` | `#remove-augmentation` (`CharacterLoadoutPanel.cs:498`), "Remove" (`:627`) |
| Upgrade implant | `bool TryUpgradeImplant(string slot,out string reason)` | `:284` | "Upgrade" button, IMPLANTS page only (`CharacterLoadoutPanel.cs:166`, `:632-633`); costs credits and ingredients |
| Raise attribute / skill | `bool TryRaiseAttribute(string id,out string reason)`, `bool TryRaiseSkill(string id,out string reason)` | `:372`, `:379` | `#raise-<id>` (`CharacterLoadoutPanel.cs:622-623`) |
| Fit weapon mod | `bool CraftingModel.TryFit(string weaponId,string itemId,out string reason,string stationId=null)` (and the pistol shorthand `TryFit(string itemId,out string reason)`) | `A/Scripts/Crafting/CraftingModel.cs:240`, `:223` | Reason codes: `missing_weapon`, `on_bench`, `not_a_mod`, `wrong_slot`, `unmet_requirements`, `missing_tool`, `already_fitted`, `not_carried`, `stack_full` (`:226-238`, tests `WeaponLoadoutTests.cs:70,102,115-120`). The old mod returns to the pack in the same transaction |
| Remove weapon mod | `bool TryRemove(string weaponId,string slot,out string reason)` (and `TryRemove(string slot,…)`) | `:256`, `:254` | "Remove" (`CharacterLoadoutPanel.cs:628`), drag to pack (`:767`) |
| Make weapon active | `bool PlayerCombat.SelectWeapon(string slot)` | `A/Scripts/Combat/PlayerCombat.cs:282` | `#activate-<slot>` (`CharacterLoadoutPanel.cs:221`) |
| Field repair | `bool CraftingSession.BeginFieldRepair(string weaponId,out string reason)`, `bool CancelRepair(string why=null)` | `A/Scripts/Crafting/CraftingSession.cs:119`, `:148` | `#weapon-repair`, `#weapon-repair-cancel` (`CharacterLoadoutPanel.cs:265-269`). The repair keeps ticking only in `Play` or `Inventory` state (`CraftingSession.cs:70`) |
| Assign hotbar | `bool GameSession.AssignHotbar(int slot,string itemId)` | `A/Scripts/GameSession.cs:639-654` | Checks `CarryMounts.CanAssign` first, then `HotbarModel.Assign(int slot,string itemId,out string reason)` (`A/Scripts/HotbarModel.cs:49`; reasons `weapon_slot`, `not_usable`, `bad_slot`). Notices and sound cue included |
| Move / swap hotbar | `bool PackPanel.MoveHotbar(int from,int to)` → `HotbarModel.Swap(int a,int b)` | `PackPanel.cs:160-172`, `HotbarModel.cs:77` | |
| Clear hotbar | `bool PackPanel.ClearHotbar(int slot)` → `HotbarModel.Clear(int slot)` | `PackPanel.cs:173-177`, `HotbarModel.cs:71` | |
| Lock | `void PackPanel.ToggleLock(string id)` → `bool GameSession.ToggleLock(string id)` → `bool ItemLocks.Toggle(string id)` | `PackPanel.cs:490`, `GameSession.cs:403-409`, `A/Scripts/ItemLocks.cs:26` | Per item id, not per cell. Saved as `WardSaveData.lockedItems` (`A/Scripts/Save/WardSaveData.cs:51`, `WardSaveGame.cs:124,174`) |
| Drop item | none | | |
| Use item | none in the pack; `GameSession.UseHotbar(int slot)` in play only | `GameSession.cs:589-615` | |
| Set the pack down | `PackDrop.SetDown()`, `PickUp(string notice)`; G in play (`session.input.Pressed("PackDrop")`) | `A/Scripts/PackDrop.cs:89-111`, `:83` | Not a pack-window action. While down and out of reach, `ShopModel.CapacityFailure` refuses anything that adds to the pack (`:69-73`); mounts on the `storage` slot stop counting (`CarryMounts.SlotSetDown`, `:66`) |

Carry rules behind the hotbar: `CarryMounts.Evaluate(CharacterModel,Func<int,string> hotbarItem,Func<string,bool> excludedSlot=null)` returns a `CarryReport` (`A/Scripts/CarryMounts.cs:71-80`); `CanAssign(CharacterModel,Func<int,string>,int slot,string itemId,out string reason)` (`:82-91`). Demand priority is secondary, primary, then hotbar 3 to 10, matched by augmenting paths (`:93-118`). The report is cached on the session (`GameSession.Carry`, `GameSession.cs:575-586`).

Weapon stat math used by every inspector: `WeaponLoadout.Stats`, `Base`, `WithCharacter(CharacterModel)` and `Preview(string slot,string itemId,CraftQuality q=Standard)` (`A/Scripts/Crafting/WeaponLoadout.cs:48-60`, `:150-161`). `Set` and `Replace` are `internal`: only `CraftingModel` writes slots (`:125`, `:133-148`).

## 4. The 3D previews (`CharacterPreview`)

One `MonoBehaviour` in the city scene (`A/Scenes/AthenHill.unity:211131-211154`), referenced by `CityHud.characterPreview` (`:254422`) and passed to `PackPanel` (`CityHud.cs:108`, with a `FindAnyObjectByType` fallback).

### 4.1 Rig

| Item | Value | Source |
|---|---|---|
| Camera | one child "Preview camera", disabled when idle, depth −20, `cullingMask = 1<<previewLayer`, clear = solid colour (0,0,0,**0**), HDR off, no post, no URP AA, no colour/depth texture, volume mask 0, **shadows on** | installer `A/Editor/CharacterPreviewInstaller.cs:41-47`; re-applied on every activation `CharacterPreview.cs:161-165` |
| Layer | 10 "CharacterPreview" (`unity/AthenHill/ProjectSettings/TagManager.asset:18`); layer 9 "ViewModel" is excluded (`excludeLayers` = 512) | scene `:211143-211146` |
| RenderTexture | 640 × 1040, ARGB32, 24-bit depth, MSAA 4, named "Colonist preview"; created on first activation, kept for the session, released in `OnDestroy` | `CharacterPreview.cs:29-30`, `:154-158`, `:144`; scene `:211148-211149` |
| Framing (colonist) | FOV 24°, distance 5 m in front of the colonist, camera height 1.15 m, look-at height 0.92 m, near .1 far 100 | `:32-37`, `Frame` `:228-236` |
| Studio lights | three children of the camera, enabled only during the preview pass, `cullingMask` = preview layer: key spot (26, range 11, 42°, soft shadows), fill point (7), rim spot (5) | installer `:52-54`, `:58-68`. The installer never replaces an existing rig, so the scene may hold tuned values; I did not read the scene's light components |
| Muted lights | `muteLights` (the clock's key light and sky fill) and, with `muteNearbyLights`, every non-directional light whose range + 1.2 m reaches the subject, for the preview pass only | `Begin` `:271-275`, installer `:74-75` |

### 4.2 Colonist mode

It does **not** clone the colonist. The camera sits in the world in front of the real player, and for its own pass only (`RenderPipelineManager.beginCameraRendering`/`endCameraRendering`, `:142`) `Begin` (`:258-278`) moves every collected renderer to the preview layer, turns `ShadowsOnly` back to `On` (first person hides the body that way) and switches the lights; `Restore` (`:280-289`) puts everything back. Renderers are collected once per activation by `CollectRenderers` (`:239-257`): everything under `player.visual` except layers in `excludeLayers`, particle/line/trail renderers and renderers authored as `ShadowsOnly`.

Consequences: the picture shows the colonist's live pose, animation and worn kit; anything parented under the colonist's visual hierarchy on a non-excluded layer is drawn into it.

### 4.3 Weapon mode

`bool SetWeapon(GameObject source,WeaponLoadout loadout)` (`:83-122`) builds a display-only copy under a `DontSave` root at y = −10000: `MeshFilter` meshes are shared, skinned meshes are baked once (`:105-110`), no colliders, scripts or animators; muzzle-flash cards and shadow-only renderers are left out (`:89`, `:100`). A child whose **name equals a modifier item id** is shown only while that mod is fitted (`:97`). The copy is scaled so its longest dimension is 0.34 m when the weapon id contains "pistol", else 0.9 m (`:117-119`). Its renderers are disabled except during the preview pass (`:103`, `:267`, `:283`). The cache key is the source's entity id plus the fitted mods (`:85-86`); a change resets yaw to 0 (`:87`).

Framing: camera direction (.9, .22, 1) normalised, rotated by yaw, at `radius / sin(half-FOV) × 1.13` from the bounds centre (`:216-227`); the studio lights are moved and rescaled to the weapon's size (`FrameWeaponStudio` `:70-79`) and restored by `ShowCharacter` (`:123-127`).

Which model: `PackPanel.RefreshPreview` (`PackPanel.cs:310-338`) takes `definition.previewPrefab`, else `Resources.Load<GameObject>("WeaponPreviews/FieldRifle")` for `field_rifle`, else `Combat.heldPistol` for `scrap_pistol` (`:320-324`). The weapon shown is whatever is **equipped** in the page's slot (`PreviewWeaponItem`, `CharacterLoadoutPanel.cs:31`), not the item selected in the grid.

### 4.4 Rotation input

Yaw only. `Drag(float referencePixels)` adds `pixels × dragDegreesPerPixel` (0.45) and wraps to ±180 (`CharacterPreview.cs:209`). No pitch, zoom or pan. Yaw resets on pack open (`PackPanel.cs:212`), on a weapon change, on `ShowCharacter`, and on double-click.

### 4.5 How it reaches the UI

| Where | How |
|---|---|
| `#preview-view` (weapon pages) | `previewView.style.backgroundImage = Background.FromRenderTexture(preview.Texture)`, scale-to-fit, over the tiled `Art/preview-grid.png` (`PackPanel.cs:328`, `CityHUD.uss:302-303`) |
| `#anatomy-image` (ARMOUR page) | `Image.image = preview.Texture`, refreshed by a 33 ms schedule that also re-projects the dots (`UpdateLiveFigure`, `CharacterLoadoutPanel.cs:312-330`, schedule `:362`) |
| IMPLANTS page | no camera: static `Resources/UI/ImplantBody.png` (`:350`); `WantsPreview` is false for IMPLANTS (`:27`, test `CharacterLoadoutPanelTests.cs:83`) |

When it runs: `preview.SetActive(open && wants && available)` where `wants = fitView && !statsView && section ∈ {PRIMARY, SECONDARY, ARMOUR}` (`PackPanel.cs:312`, `:327`). `#preview-col` is shown on the two weapon pages only; on ARMOUR the body map is the picture (`:332`). `PackPanel.Closed` stops the camera (`:224`). Without a rig or model, `#preview-fallback` (the insignia) and a hint text stand in (`:333-335`). `#preview-name` shows the weapon name or "COLONIST" (`:336`).

### 4.6 Cost (read from code, not measured)

- One extra URP camera render per frame while active, with shadows, MSAA 4 at 640 × 1040, no throttle (`LateUpdate` `:211`). By arithmetic the target is roughly 24 MB (colour and depth at 4 samples plus the resolve); not measured.
- Per pass: a layer and shadow-mode swap over all colonist renderers, a distance test over every non-directional scene light collected at activation, three studio lights on.
- Per activation: `GetComponentsInChildren<Renderer>` on the colonist and `FindObjectsByType<Light>` over the scene (`:249-256`).
- ARMOUR page adds a 33 ms UI schedule with up to nine `WorldToViewportPoint` calls.
- Native checks that pin the behaviour: no camera on the pack list (`check_inventory_redesign.py:357`), none on IMPLANTS (`:384`), active and not showing a weapon on ARMOUR (`:408`), active and showing a weapon on PRIMARY/SECONDARY and rotated by a real drag (`:461-465`), stopped on close (`:468`). The dev bridge exposes `preview {available, active, showingWeapon, yaw}` (`A/Scripts/DevBridgeCommands.cs:254`).

## 5. Body maps

### 5.1 Slot lists

From `A/Resources/CharacterCatalog.asset:671-745`. A page shows the slots whose `section` matches; the ARMOUR page also takes the STORAGE section (`CharacterLoadoutPanel.cs:130`, `:366`).

| Page | Slots in catalog order (id → label) |
|---|---|
| PRIMARY | `primary` → Primary |
| SECONDARY | `secondary` → Secondary |
| ARMOUR (9) | `armour_head` Head, `armour_arms` Arms, `armour_hands` Hands, `armour_chest` Chest, `armour_legs` Legs, `armour_feet` Feet, `storage` "Backpack / device" (shown as "Pack", `:370`), `belt` Belt, `sling` Sling |
| IMPLANTS (9) | `implant_head` Head, `implant_eye` Eye, `implant_arms` Arms, `implant_wrist` Wrist, `implant_hand` Hand, `implant_chest` Chest, `implant_waist` Waist, `implant_legs` Legs, `implant_feet` Feet |

Core slots with built-in equipment: `implant_head` (`lattice_neural_link`), `implant_eye` (`lattice_ocular_display`), `implant_wrist` (`lattice_wrist_processor`) (`CharacterCatalog.asset:698-721`); they cannot be emptied (`CharacterModel.cs:249`).

Sockets: every implant slot always offers three sockets, `augmentation_1..3`, type `implant` (hard-coded `ImplantSockets`, `CharacterModel.cs:88-97`). Armour, pack, belt and sling sockets come from the equipment's `modificationSockets` (`:97`).

### 5.2 `AnatomyLayout` anchors

Anchors are pixel positions on the 1024 × 1536 figure image, stored as UV (u right, v down) with the box column they use; the part name is the slot id after its first underscore (`Part`, `A/Scripts/AnatomyLayout.cs:60`).

| Part | Implants (`:35-46`) | Column | Armour (`:47-58`) | Column |
|---|---|---|---|---|
| head | 512, 80 | left | 512, 80 | left |
| eye | 540, 131 | right | | |
| arms | 683, 410 | right | 683, 410 | right |
| chest | 512, 385 | left | 512, 385 | left |
| wrist | 792, 735 | right | | |
| waist | 512, 590 | left | | |
| hand / hands | 810, 782 | right | 810, 782 | right |
| legs | 415, 880 | left | 415, 880 | left |
| feet | 653, 1413 | right | 653, 1413 | right |
| storage | | | 650, 318 | right |
| belt | | | 560, 600 | right |
| sling | | | 380, 330 | left |

A slot with no table entry gets a fallback point on the spine spread by index (`AnchorFor` `:70-75`).

Layout (`Arrange` `:86-115`): fits the figure into the row beside an inspector of at least 160 px; boxes are 112 × 50 with 6 px spacing and a 10 px leader gap, or 88 px "compact" boxes without the icon when that gives the figure at least 10 % more width (`:17-22`, `:92-95`); boxes stack in one column per side as close to their anchor's height as possible without overlap (`Stack` `:118-143`); the leader runs from the box edge facing the figure to the anchor. Constants: `ImageAspect` 1024/1536, `FigureLeft/Right` .13/.87 (static image), `PreviewFigureLeft/Right` .2/.8 (live colonist) (`:24-27`, `:85`). Fallback size 900 × 400 (`:22`).

### 5.3 ARMOUR page: live anchors

Since 24 Nov 2026 the ARMOUR page's figure is the live colonist texture when a `CharacterPreview` exists (`liveFigure`, `CharacterLoadoutPanel.cs:349`). Each dot is the mean of named bones projected through the preview camera (`CharacterPreview.TryPartPoint` `CharacterPreview.cs:198-208`):

| Part | Bones (Meshy rig names) | Offset |
|---|---|---|
| head | Head | +0.09 m up |
| chest | Spine02, Spine01 | |
| arms | LeftArm, LeftForeArm | |
| hands | LeftHand | |
| storage | LeftShoulder, LeftArm | +0.04 m up |
| sling | RightShoulder, RightArm | +0.04 m up |
| belt | Hips, LeftUpLeg | |
| legs | RightUpLeg, RightLeg | |
| feet | LeftFoot | |

(`CharacterPreview.cs:172-183`.) Limb boxes change column when the colonist is turned; head and chest keep theirs (`CharacterLoadoutPanel.cs:322-324`). Without a preview (all Edit Mode tests) the page falls back to the static image and the armour anchor table.

## 6. Comparison and inspection features that exist today

| Feature | Where | What it shows |
|---|---|---|
| Item inspector | `ItemDetailsView` (`A/Scripts/ItemDetailsView.cs:65-88`), bound to the authored pane (`Bind` `:39`); `Build(name,iconClasses)` (`:42-58`) makes detached copies for the locker and the loot window | name (rarity class on the title), "n carried · Rarity", who trades it (`PackPanel.PriceLine` `PackPanel.cs:651-658`), facts table, description, "Known uses: … (workbench)" (`KnownUses` `:61`), lock note |
| Facts table | `ItemFacts.For(id,item,character,craft)` → `List<ItemFact>` (`A/Scripts/ItemFacts.cs:52-128`), drawn by `Render` (`:136-165`) | sections SLOT, STATS, CARRIES, REQUIRES, ITEM. REQUIRES rows carry HAVE / NEED columns and `bad` when unmet (class `item-fact--bad`, label suffix " · unmet"). Also used by the merchant (`MerchantPanel.cs:195-196`) |
| Comparison with what is worn | `ItemFacts.cs:88-96` | **Only** for carry modifiers (Storage, Pack slots, Carry bonus) of equipment: "(+x vs worn)", red when lower |
| Weapon stat breakdown | `CharacterLoadoutPanel.cs:240-249` | per stat: effective value, and "Base · Mod · Character" in a foldout |
| Weapon condition | `BuildCondition` `:252-270` | condition line, next field repair, repair button |
| Mod effect vs base | legacy `UpdateYou` (`PackPanel.cs:795-808`) and `SlotOverview` (`:625-647`, uses `WeaponLoadout.Preview(slot,null)`) | hidden in the game (legacy block and the overview strip are not displayed) |
| Character stat breakdown | `SelectStat` `CharacterLoadoutPanel.cs:567-583` | Base, Growth, Linked, Flat, Scale, range and dependencies |
| Schematic parts | `UpdateDetails` `PackPanel.cs:676-685` | parts with available / needed, "PARTS ON HAND" or "PARTS SHORT" |
| Empty-slot guidance | `EmptySlotCopy` `CharacterLoadoutPanel.cs:414-431`, `CompatibleEquipment` `:480-488` | what fits the slot, and an Equip button per carried candidate |
| Rarity | `ItemSpec.rarity` (Common, Uncommon, Rare; `A/Scripts/CityCatalog.cs:6,10`) | tile bar colour, title colour |
| Crafted quality | `WeaponLoadout.Quality(slot)` (`WeaponLoadout.cs:117`), shown via `CraftingText.FittedName` in socket tooltips and the selected-socket copy (`CharacterLoadoutPanel.cs:233`, `:238`) | Rough / Standard / Fine of a fitted mod |
| Pinned-recipe progress | `RecipePinView.Progress(model,item)` (`A/Scripts/Crafting/RecipePinView.cs:7-14`) | used by the merchant and loot windows, **not** by the pack |

Not present: comparing a pack weapon with the equipped weapon, comparing armour stats with the worn piece, mod stat preview before fitting (the `Preview` call exists in the model but no visible UI uses it), annotations on the 3D weapon, item condition for anything but weapons.

Item pictures: 2D only. Each `ItemSpec.icon` is a USS class (`CityCatalog.cs:15-16`) backed by an image in `A/UI/Art` (about 77 distinct `*-icon` classes in `CityHUD.uss`), plus the six-cell `EquipmentIcons.png` atlas (`A/UI/EquipmentIcons.uss:1-19`). `CityHud` collects the set of icon classes from the catalog (`CityHud.cs:24`, `:107`) and the panels remove every known class before adding one (`PackPanel.SetIcon` `:842-848`, `ItemDetailsView.SetIcon` `:98-104`).

## 7. What opens the pack, initial state, public API

### 7.1 Entry points

| Trigger | Path |
|---|---|
| Tab | `GameSession.HandleDeviceShortcut` → `TogglePersonalApp(CityState.Inventory)` (`GameSession.cs:743-756`) |
| HUD button `#inventory-button` | `session.Open(CityState.Inventory)` (`CityHud.cs:132`); only from Play or Paused (`GameSession.cs:786`) |
| Dock button `#lattice-app-inventory` ("Loadout") | `session.SwitchPersonalApp` (`LatticeShell.cs:62`) |
| Ctrl + Left / Right from another app | `GameSession.cs:737-741` |
| Lattice home: click an implant port or the scan | `session.SwitchPersonalApp(Inventory)` then `pack.InspectImplant(slot)` (`CityHud.cs:120-123`) → Fit view, IMPLANTS page, that slot selected and focused (`PackPanel.cs:277-282`, `CharacterLoadoutPanel.cs:113-119`) |
| Code | `session.ToggleInventory()` (`GameSession.cs:761`) |

On the state change `CityHud.Refresh` calls `pack.Opened()` (`CityHud.cs:444`), `pack.Refresh()` on every refresh while open (`:397`) and `pack.Closed()` on leaving (`:436`). Entering a personal app from play plays the wrist check (`:430`) and the `LatticeOpen` cue (`GameSession.cs:728`).

Game state while open: `SetState` (`GameSession.cs:806`) disables gameplay input, sets `player.Blocked`, and leaves `Time.timeScale` at 1 (only MainMenu, Paused and Settings stop time). **The pack does not pause the game.** The 200 ms live schedule shows vitality and nano moving (`PackPanel.cs:215`, `UpdateLive` `:812-825`).

### 7.2 Initial state

First open in a session: Browse view ("Pack"), Items tab, ledger format, filter "all", empty search, the first carried item selected and focused, loadout page SECONDARY (shown only after choosing Fit), stat group Derived. Later opens keep whatever was left. Each open resets the preview yaw (`:212`).

### 7.3 Public API

`PackPanel` (`PackPanel.cs`):

| Member | Line |
|---|---|
| `enum Tab { Items, Schematics }` | 14 |
| `const int MinimumCells = 24` | 17 |
| `const string HotbarHelp` | 113 |
| `Tab ActiveTab {get;}`, `string SearchText`, `string Filter`, `IReadOnlyList<string> VisibleKeys`, `string SelectedKey`, `bool DetailsOpen` | 48-54 |
| `PackPanel(VisualElement root,GameSession session,CraftingSession crafting,CharacterPreview preview,HashSet<string> iconClasses)` | 58 |
| `bool MoveHotbar(int from,int to)`, `bool ClearHotbar(int slot)` | 160, 173 |
| `void Opened()`, `void Closed()`, `void Refresh()` | 209, 218, 227 |
| `void ToggleItemFormat()` | 260 |
| `void InspectImplant(string slot)` | 277 |
| `void SetTab(Tab tab)`, `void SetFilter(string id)`, `void SetSearch(string text)` | 340, 347, 352 |
| `void ToggleLock(string id)` | 490 |
| `int Columns()` | 504 |
| `static string PriceLine(ItemSpec item)` | 651 |
| `string DescribeItem(string id)` | 693 |

External callers: `CityHud` only (`CityHud.cs:108,122,127,128,191,280,397,436,444`); `pack.DescribeItem` is handed to `StashPanel` and `LootPanel` (`:127-128`); `ItemDetailsView` calls `PackPanel.PriceLine` (`ItemDetailsView.cs:72`).

`CharacterLoadoutPanel`: ctor `(VisualElement root,GameSession session,CraftingSession crafting,Func<string> selectedItem,Action changed)` (`:54`); `CurrentSection`, `WantsPreview`, `Dragging`, `FitSection`, `PreviewWeaponItem` (`:26-31`); `Func<CharacterPreview> Preview` (`:45`); `Action<string,int> DroppedOnHotbar`, `Action<int,int> MovedOnHotbar` (`:50-52`); `ShowSection(string)` (`:102`), `InspectImplant(string)` (`:113`), `Refresh()` (`:120`), `UpdateVitals()` (`:170`), `DescribeItem(string)` (`:183`), `static EmptySlotCopy(…)` (`:414`), `BindInventory(Button,string)` (`:668`), `BindHotbarCell(VisualElement,int,Func<string>)` (`:685`), `QuickEquip(string)` (`:796`), `CancelDrag()` (`:806`).

`CharacterPreview`: `Yaw`, `Texture`, `Active`, `ShowingWeapon`, `Aspect`; `SetWeapon(GameObject,WeaponLoadout)`, `ShowCharacter()`, `SetActive(bool)`, `TryPartPoint(string,out Vector2)`, `Drag(float)` (`CharacterPreview.cs:41-43,57,83,123,147,195,198,209`).

`ItemFacts.Use(session,crafting)` sets process-wide statics that every item panel shares (`ItemFacts.cs:28-32`; called by the pack, merchant, stash and loot panels).

## 8. Sizing rules and the tests that pin them

Panel: `A/UI/CityPanel.asset:21-29`, scale with screen size, reference 1920 × 1080, match 0.5. Element bounds reported to the QA tools are in reference pixels; the tools convert to window pixels (`check_inventory_redesign.py:130-138`).

Root classes that change sizes (`CityHud.cs:323-324`, `:330`): `compact` when the root is narrower than 1780 reference px; `small-window` when the window is under 1500 px wide or 900 px high; `lattice-large-text` from the interface setting.

| Rule | Value | Source |
|---|---|---|
| Pack modal | 1000 × 512 px, max-height 92 %; small-window 1176 × 648 | `LatticePack.uss:2`, `:97` (overrides `CityHUD.uss:147` 1740 px) |
| Columns | pack 54 %; Fit view: pack 31 %, loadout flex, preview 20 %; Stats view: pack hidden; narrow (`.compact.small-window`): pack 100 %, inspector overlaid and swapped by the Details tab, Fit pack 33 % | `LatticePack.uss:11-21`, `:116-123` |
| Inspector position | a sibling immediately right of `#pack-col`, never absolutely positioned in `CityHUD.uss` | uxml:133 |
| Tile | 64 × 64, 5 px right/bottom margin, icon 47 px | `CityHUD.uss:225`, `:230` |
| Grid columns | `floor((width + .5) / 69)`, 414 px assumed before layout (6 columns); read from laid-out cells afterwards | `PackPanel.cs:504-512` |
| Minimum cells | 24, rows always completed | `PackPanel.cs:17`, `:402` |
| Ledger row | 25 px; 34 px small-window; 39 px large text; QTY and KG columns 64 px (84 small-window) | `LatticePack.uss:46-48`, `:98`, `:102`, `:110` |
| Ledger text | 13 px; 19 px small-window; 22 px large text | `LatticePack.uss:53-55`, `:99-101`, `:111-113` |
| Strip cell | height 35 px, art 20 px | `LatticePack.uss:64-66` |
| Inspector icon | 54 × 52 px in the pack | `LatticePack.uss:73` |
| Body-map box | 112 × 50 px (must equal `AnatomyLayout.BoxWidth/BoxHeight`), compact 88 px, node 9 px | `CityHUD.uss:399`, `:406`; `AnatomyLayout.cs:17-20` |
| Body map height | the `#character-scroll` viewport height; only the inspector scrolls | `FitAnatomyViewport` `CharacterLoadoutPanel.cs:278-288` |
| Weapon picture | 162 px high | `CityHUD.uss:385` |
| Preview view | inset 10 / 16 / 10 / 44 px inside `#preview-col`, scale-to-fit | `CityHUD.uss:303` |
| Preview texture | 640 × 1040 | scene `:211148` |
| Drag ghost | 72 × 72 px icon, caption below | `CityHUD.uss:187-189` |
| Drag threshold | 7 px | `CharacterLoadoutPanel.cs:718` |

Tests and checks that pin sizes or structure:

| Check | Pins | Where |
|---|---|---|
| Pack modal ≈ 1000 × 512 physical px at 1920 × 1080 (accepts 930-1070 × 450-590) | modal size | `check_inventory_redesign.py:352-356` |
| Ledger mass values 12-14 physical px at 1080p | font size | `:358-359` |
| Stats modal ≈ 784 × 432 physical px at 1280 × 720 (730-840 × 380-482); stat header fonts 11-12, values 12-15 px | small-window size and fonts | `:552-558` |
| Inspector's left edge at or right of the pack column's right edge | adjacency | `:348-350` |
| Body map fully inside the `character-scroll` viewport | map does not scroll | `:392-396` |
| `#inventory-content` children are exactly `pack-col, inventory-details, you-col, preview-col` | column order | `PackPanelTests.cs:63`; first two also `GameplayV2Batch2Tests.cs:61` |
| `CityHUD.uss` contains `#modal.pack-modal`; `.inventory-details` rule has no `position: absolute`; `A/UI/Art/preview-grid.png` exists | style text | `PackPanelTests.cs:68-70`, `GameplayV2Batch2Tests.cs:64` |
| Ledger `Columns()==1`; tile view has ≥ `MinimumCells` cells and full rows | grid | `PackPanelTests.cs:93`, `:99-100` |
| Ten strip cells `packbar-slot1..10` inside `pack-col` | strip | `PackPanelTests.cs:73-83` |
| 2 × 6 widths × 5 heights: inspector keeps 160 px + 12 px margin, figure keeps 1024:1536, boxes inside the map and not overlapping, leaders end on anchors and cross nothing | `AnatomyLayout.Arrange` | `LoadoutFixTests.cs:103-130` |
| Every anchor inside its measured region of `ImplantBody.png`, not on the dark background, inside `FigureLeft..FigureRight`, on its box's side; every catalog slot has an anchor | anchor table | `LoadoutFixTests.cs:48-98` |
| Same geometry on the running game at 1920×1080, 1280×720, 1440×1080, 1920×800 | body maps | `capture_loadout_native.py:150-197`, `:232-233`, `:317-323` |
| Weapon copy keeps the source's proportions; camera at least `distance` from the player | preview | `PackPanelTests.cs:245`, `:276` |

A likely stale check, by reading only: `capture_loadout_native.py:155` requires `#anatomy-image` to be 1024:1536 on **both** pages and `:166` requires each armour dot to fall in a region of the static figure. With the live colonist the ARMOUR image has the preview's 640:1040 aspect and its dots come from bones (5.3). I did not run it; AGENTS.md records its last pass on 20 Nov, before the 24 Nov live-figure change.

## 9. Names other code and tools depend on

Element names used outside the scope files (in addition to the two tools in scope):

| Name | Used by |
|---|---|
| `inv-<itemId>`, `inventory-scroll` | `check_hall_district_city_loop.py`, `check_home_journal_native.py`, `check_lattice_field_native.py`, `check_pack.py`, `check_playtest_ui_native.py`, `check_rifle_quest.py`; `CityHud.cs:126` (the L-key guard tests the `inv-` prefix) |
| `pack-view-browse`, `pack-view-stats`, `breakdown-<id>`, `character-stat-details`, `character-stat-group-derived`, `details-title` | `check_hall_district_city_loop.py` |
| `packbar-slot<n>`, `pack-hotbar` | `check_home_journal_native.py` |
| `character-tab-<page>`, `equipment-<slot>`, `equipment-result`, `character-scroll` | `check_rifle_quest.py`, `capture_npc_rebuild_native.py`, `check_crafting_flow_native.py` |
| `weapon-repair`, `weapon-repair-cancel` | `check_crafting_flow_native.py` |
| `pack-col`, `pack-search`, `pack-slot-barrel`, `preview-col`, `preview-view`, `inventory-details`, `inventory-overview-name` | `check_pack.py` |
| `equipment-inspector` | `HudPanelsTests.cs:125,137` |
| `slot<n>` (HUD hotbar) with class `empty-slot` | `capture_loadout_native.py:125-127` |
| class `equipment-drag-ghost` | `capture_loadout_native.py:116-118`, `LoadoutFixTests.cs:198` |

Private members reached by reflection in tests: `PackPanel.Select`, `PackPanel.OnTileKey` (`PackPanelTests.cs:201,207,219`); `CharacterPreview.weaponRoot`, `Begin`, `End` (`:241,246,248,277`); `CharacterLoadoutPanel` fields `section`, `selectedSlot`, `signature` and methods `SelectStat`, `SelectStatGroup`, `Place`, `RemoveSelected`, `ChooseModification` (`CharacterLoadoutPanelTests.cs:14,34,37-41,48,56,59,82,87`; `LoadoutFixTests.cs:143,150-160`).

## What must not break

1. **All inventory changes stay model transactions** with their refusal reasons surfaced: `Place` routing (`CharacterLoadoutPanel.cs:647-666`), `TryEquip/TryUnequip/TryMove/TryInstallModification/TryRemoveModification/TryUpgradeImplant` (`CharacterModel.cs`), `TryFit/TryRemove` (`CraftingModel.cs`), `AssignHotbar` (`GameSession.cs:639`). A rejected drop must leave pack and equipment unchanged and report why (`CharacterLoadoutPanelTests.cs:45-52`; `check_inventory_redesign.py:426-455` asserts mass, slots, stats and quantities round-trip through real drags).
2. **Slot refusals that protect other systems**: a weapon on Brann's bench cannot be unequipped, swapped or modded (`CharacterModel.SlotLocked` `CharacterModel.cs:210`, `CraftingModel.cs:229,260`); the three Lattice core implant slots cannot be emptied (`CharacterModel.cs:249`, `:262`).
3. **Hotbar rules**: slots 1-2 follow the equipped primary and sidearm and never move; 3-10 hold consumables or installed programs; one item sits in one slot; carry mounts gate assignment and use (`HotbarModel.cs:27-65`, `CarryMounts.cs:82-91`, `GameSession.cs:606-611`). The strip and the HUD hotbar must show the same thing (`HotbarView.Describe`), and the order must survive a save (`capture_loadout_native.py:329-337`, `LoadoutFixTests.cs:167-176`).
4. **Saves**: nothing in the scope files writes a save field of its own, but they read and write state that is saved: `hotbar` (`WardSaveData.cs:29`), `lockedItems` (`:51`), character `equipped` and `modifications`, crafting `weapons[].fitted` and condition. View state (view, tab, format, filter, search, selection, loadout page) is in memory only and must not start being required by a save.
5. **Keys**: Tab toggles, Esc closes, Ctrl+Left/Right switches app, L locks only while an `inv-` tile has focus and otherwise opens the Field Slate, digits assign or move hotbar cells only while the pack is open and no TextField has focus, G sets the pack down in play. Typing in the search field must not trigger Tab, L or digits (`CityHud.cs:274-279`, `PackPanel.cs:142`).
6. **No pause**: opening the pack leaves time running (`GameSession.cs:806`); a field repair keeps ticking only in `Play` or `Inventory` (`CraftingSession.cs:70`). If the pack moves to a different `CityState`, or the Anchor gets its own state, repairs will be cancelled unless that rule is updated. The brief asks for an explicit decision; today's behaviour is "not paused, player blocked".
7. **Preview isolation**: the preview pass must restore layers, shadow modes, light states and studio light transforms exactly (`PackPanelTests.cs:226-296`); the weapon copy must have no colliders or behaviours; the camera must be off whenever nothing shows it (`check_inventory_redesign.py:357,384,468`).
8. **Drag hygiene**: at most one `.equipment-drag-ghost`, none after drop, Escape, closing the pack mid-drag or a page change; Ctrl+press never starts an item drag (`capture_loadout_native.py:246-269`).
9. **Element names in section 9** and the reflected private members, or the tests and native tools that use them must change in the same step.
10. **Sizes in section 8** that tools assert (modal 1000 × 512 at 1080p, 784 × 432 at 720p, font pixel ranges, inspector adjacency, body map not scrolling, `AnatomyLayout` invariants). A world-space or re-shaped workspace will fail these as written; they need to be re-stated, not silently dropped.
11. **`ItemDetailsView`, `ItemFacts`, `ItemLockMark` and `RecipePinView` are shared** with the home locker, the loot window, the merchant and the fabricator (`StashPanel.cs:44,205,211`, `LootPanel.cs:48,178-196`, `MerchantPanel.cs:182-196`, `FabricatorPanel.cs:314`). Changing their classes or structure changes four other windows.
12. **Legacy loadout elements** (`loadout-left/right`, `colonist-facts`, `you-stats`, `you-progress-*`, `inventory-overview-*`, `pack-slot-*`) are invisible in the game but asserted by `PackPanelTests.cs:66,120-121,135,143-176` and `check_pack.py`.
13. **The colonist preview shows the real colonist in his live pose.** A raised forearm, a wrist device or a hologram parented under `player.visual` (on any layer other than 9, and not a particle, line or trail renderer) will appear in the ARMOUR body map and the colonist column, and the "arms" and "hands" dots follow `LeftArm`/`LeftForeArm`/`LeftHand` (`CharacterPreview.cs:172-183`, `:249-254`), the same arm the existing wrist check raises (`LatticeWristVisuals.cs:15-16`).
14. **`ItemFacts` statics** (`ItemFacts.cs:28-32`) are process-wide and last-writer-wins; a second UI root must keep calling `ItemFacts.Use` with the same session.

## Open questions

- Is there a runtime tooltip presenter? None found under `A/Scripts`; if none, every `tooltip` string in the pack is invisible to players today.
- Does Esc during a drag also close the pack (drag cancel is a UI event, close comes from the input action)? The native tool allows for both.
- Whether `capture_loadout_native.py` still passes on the ARMOUR page after the 24 Nov live-figure change (section 8). Not run.
- The tuned values of the three studio lights in the scene (only the installer defaults were read).
- Whether `PlayerCombat.heldPistol` has children named after mod item ids, which is what lets the weapon view show fitted mods (`CharacterPreview.cs:97`). `FieldRifle.glb` has no such children, so rifle mods cannot show and there are no socket transforms to hang annotations on.
- What else calls `GameSession.Changed` often enough to matter: every change triggers `CityHud.Refresh` → `PackPanel.Refresh`, which rebuilds the grid only when its signature changes (`PackPanel.cs:394-405`) but re-runs the loadout signature string each time (`CharacterLoadoutPanel.cs:136-140`).
- Whether taking damage or being knocked down while the pack is open closes it (outside this scope).
