# Anchor shell and the Inventory application

Built 24 November 2026 for the Ashfall interface programme (ARCHITECTURE.md section 3.5). Code compiles
(`unity/tools/compile_check.py`: runtime, Editor, tests). **Nothing here has been run in Unity, in Edit Mode tests or in
a player, and no frame of it has been looked at.** Every measurement below is a design value in workspace units, not a
measurement of a rendered frame.

Files (A = `unity/AthenHill/Assets/AthenHill`):

| File | What changed |
| --- | --- |
| `A/Scripts/LatticeShell.cs` | The shell: header, application bar, footer, key hints. `AnchorApp`, `AnchorApps` (pure bar data), `AnchorHint`, `AnchorMark`. The Diagnostics content (the old device home) kept as it was, recoloured. |
| `A/Scripts/PackPanel.cs` | Pages (`Page`, `CurrentPage`, `ShowPage`), the worn-kit figure, the grid to capacity, sort, marks, the drop onto the figure, the inspector views, hints. Every old behaviour kept (section 6). |
| `A/Scripts/ItemDetailsView.cs` | `ShowItem` takes an optional facts filter. New: `InspectorView` (data), `AnchorInspector` (draws it: kind, tag, chip, picture or 3D view, sockets with leader lines, numbers, bars, actions). `ItemLockMark` unchanged. |
| `A/Scripts/InventoryView.cs` | `ItemSort` and `Sorted`, `KindOf`/`KindIcon` from tags, `AnchorInventoryLayout` (pure layout arithmetic). |
| `A/Scripts/CharacterPreview.cs` | A second camera for the selected weapon (`SetItem`, `SetItemActive`, `ItemTurn`, `ItemTilt`, `TryItemPoint`); the copy builder shared with the old weapon view; `ReleaseViews` (what OnDestroy frees, callable from Edit Mode tests). |
| `A/Resources/Interface/Anchor.uss` | New. Every rule is scoped under `#modal.anchor-app` (or styles only elements the shell and inventory create; Larger Text rules hang the same selectors under `.lattice-large-text` / `.af-larger-text`); a test checks this. Colours are kit tokens only. |
| `A/UI/CityHUD.uxml` | Inside `inventory-panel` only: `pack-figure`, `pack-sort`, `pack-view-format` in the tools row, `pack-filters` on its own row under it, `inventory-empty` above `inventory-grid`, and the item pane's new children. |
| `A/Tests/Editor/PackPanelTests.cs` | Two tests updated deliberately, twelve added in it and in two new classes in the same file (`AnchorShellTests`, `AnchorInventoryLayoutTests`). |

**Review round (24 Nov 2026, later).** An independent review found twelve points; section 9 lists what was changed for
each and what was not.

## 1. The shell

The shell is built into the HUD's `modal` by `LatticeShell` and travels with it into the Anchor workspace. While a
personal application is open `#modal` carries `anchor-app`, `anchor-app-<id>` (the current entry) and `af-tokens`;
`Anchor.uss` hangs every rule on those. The modal's old title, emblem, subtitle and footer are hidden by style; its
Close button becomes the close box.

| Part | Element | Where (units; the panel is 870 x 563 since section 11, these were the first pass's values) | Content |
| --- | --- | --- | --- |
| Header | `lattice-status` (kept) | absolute, top 8, left 16, right 66, 40 high, rule under it | a plate (`CutFrame`, slanted right end) with the Anchor mark (the wordmark's A, accent triangle amber), `ANCHOR`, `//`, the application's name (`anchor-app-name`, title step) and its key cap (`anchor-app-key`: Tab, M, J, F1 or L; none for the four pages without a key); on the right `anchor-telemetry` (`LINK NOMINAL`/`DEGRADED`, `WARD`/`OUTER BERMS`, the clock) and `anchor-capacity` (`NCU used / max`) |
| Close box | the modal's own `close` | absolute, top 10, right 16, 36 x 36 | CityHud's text hidden (transparent, 1 px), an `AshfallIcon("close")` glyph the shell adds (`anchor-close-glyph`, hidden outside the Anchor). The rule is `#modal.anchor-app > .modal-heading` (direct child only: the item pane's heading is a `.modal-heading` too) |
| Application bar | `lattice-dock` (kept) | absolute, top 52, left 16, right 16, 60 high | band (`CutFrame`), Ctrl ← caps, nine entries (icon 22 over a caption label, no tracking), Ctrl → caps |
| Notice | the modal's own `modal-notice` | its own line under the bar: top 115, left 16, right 16, 20 high | the game's refusal or notice line, one line, ellipsis (in the header it ran over the telemetry) |
| Body | `modal-scroll` | modal padding 140 / 16 / 58 / 16 | the application |
| Footer | `anchor-footer` (new) | absolute, left 36 %, right 16, bottom 6, 44 high (it starts right of the beam's cut, as concept 1) | credits (`anchor-credits`, amber), carried weight against carry capacity (`anchor-carry`, amber **and** the word OVER when over), key hints (`anchor-hints`, at most five, the trailing ones dropped whole when they do not fit), Close hint (`anchor-close-hint`: the application's key, Esc, "Close") |

**Active entry:** a filled cut frame (`cyan-faint`), a 1.5 px cyan outline, a bright icon and a white label with the
kit's white glow (`af-glow-white`). Hover outlines dim cyan; keyboard focus outlines white. The active entry differs in
fill, outline, icon and label, not in colour alone.

**Bar fit** (`LatticeShell.FitBar`, on the bar's and the labels' geometry changes): the widest label is measured
(`MeasureTextSize`) against the narrowest entry. When it does not fit, the bar takes class `anchor-bar-tight`, which
hides the Ctrl caps at its ends and gives their room to the nine entries (the keys stay in the footer's "Ctrl ← →
Application" hint and every entry's tooltip); the caps come back when the labels fit with that room returned. A label
that still does not fit ends in an ellipsis; its tooltip has the full name. Estimated, not measured on a frame: at 1100
units DIAGNOSTICS (about 90 units at 14 px) fits with the caps hidden; with Larger Text (18 px, about 110) it is at the
edge at 1100 and fits from about 1180.

**Key hints** (`AnchorHint`): for the Inventory state the pack says what its focused element does (`PackPanel.Hints`;
a focused inspector button says "Enter · <its label>", "← → Actions", "↑ Back"); for the other applications the shell
reads the footer line their owners already write (`modal-footer-right`, for example "↑↓ · Mission     T · Track     J /
Esc · Close") and draws it as key caps (`AnchorApps.ParseHints`). Close hints in that text are dropped: the footer
always ends with its own. `Tick` compares, without allocating, the state, the focused element (by reference), the pack's
`HintState` (a value struct of page, tab, selection, list view, drag and lock) and the footer text, and rebuilds only on
a change. `FitHints` keeps the leading hints that fit whole (`AnchorInventoryLayout.FitCount`) and hides the rest.

**Footer numbers:** credits are an int compared each frame; the carried weight (a LINQ sum over the pack and the worn
kit) is read when `CharacterModel.Changed` fires, on a refresh, and otherwise at most four times a second (pack changes
have no event); text and tooltip are formatted only when the rounded numbers change.

**Larger Text:** all lettering uses the kit's type variables, so `lattice-large-text` on `#anchor-host` (mirrored by the
rig) or `af-larger-text` scales it. The placed bands grow under Larger Text (end of Anchor.uss): header 46 high, bar at
58 and 74 high, notice line at 136 and 24 high, footer 52 high, modal padding 166 / 16 / 66 / 16. No fixed px font size
is left in the sheet (a test checks). **Reduced Motion:** nothing in the shell or the inventory animates (no USS
transitions, no tweens; the socket meters have `Animate` off); the rig's unfold and app-switch pulse are the rig's.

**Colours (KIT rule 1):** USS colours are `var(--af-color-*)`, backings `var(--af-bg-*)` (the linear-light ones), the
tag chip `var(--af-size-tag-*)`; `--af-tone` values, which the drawn elements read without resolving `var()`, are the
palette's own hex, as Kit.uss writes them. C# fills are tone names (`bg-cell`, `bg-raised`, `cyan-faint`,
`cyan-dim/0.55`) and colours come from `AshfallTokens.Palette`. Off-palette shades the first pass used were moved to the
nearest palette colour (see section 9). The magnifier is the kit's `search` icon and the socket pips the kit's
`SegmentMeter`.

## 2. Application map

| Entry | Element | State | Pack page | Key |
| --- | --- | --- | --- | --- |
| Inventory | `lattice-app-inventory` (kept) | Inventory | `Page.Items` | Tab |
| Equipment | `lattice-app-equipment` (new) | Inventory | `Page.Equipment` (fit view, PRIMARY / SECONDARY / ARMOUR) | |
| Implants | `lattice-app-implants` (new) | Inventory | `Page.Implants` (fit view, IMPLANTS) | |
| Stats | `lattice-app-stats` (new) | Inventory | `Page.Stats` | |
| Craft | `lattice-app-craft` (new) | Inventory | `Page.Schematics` (the Schematics tab) | |
| Map | `lattice-app-map` (kept) | Map | | M |
| Journal | `lattice-app-journal` (kept) | Journal | | J |
| Diagnostics | `lattice-app-lattice` (kept) | Lattice | | F1 |
| Assistant | `lattice-app-slate` (kept) | Slate | | L |

- `PackPanel.CurrentPage` is derived from the pack's own view state, so anything that changes it (the bar, Ctrl+arrows,
  `InspectImplant` from Diagnostics, `CharacterLoadoutPanel`'s own tabs, a drag that opens the Implants page) shows on
  the bar. The shell finds the pack as `inventory-panel.userData`.
- **Ctrl+Left / Ctrl+Right** walk the entries that can open, in bar order (`AnchorApps.Step(from, step, usable)`,
  wrapping; `LatticeShell.Usable` is the same rule that greys the entries). GameSession still asks
  the static `LatticeShell.Adjacent(state, step)`; the live shell turns the step into a pack page where the next entry is
  in the same state (and returns that state, so `SwitchPersonalApp` changes nothing), or sets the page before the state
  changes. Without a shell (Edit Mode) `Adjacent` walks the same bar from the state's own entry.
- **Tab from play** opens the Inventory state on whichever pack page was last shown (unchanged behaviour); the bar's
  Inventory entry opens the Items page.
- Bar keyboard: Left and Right move along the bar (skipping disabled entries), Enter opens, Down enters the page (for
  the Inventory pages `PackPanel.FocusContent`; for Map, Journal, Diagnostics and Assistant the first shown, enabled,
  focusable element in `modal-scroll`). Only handled directions are consumed: Up, and Down where an application has
  nothing focusable, keep the panel's default navigation. Equipment, Implants and Stats are disabled without a
  character, Craft without the crafting data.

## 3. The Inventory application (Items page)

Layout as first built (section 11 has the 870 x 563 panel and the match pass); everything is flex or percentage so it held from about
1100 x 760 to 1400 x 900:

```
#inventory-panel (row)
 ├ #pack-figure            36 % wide, margin-bottom 48 (clear of the beam's cut), cut-corner section frame
 │   ├ #pack-figure-stage  floor rings, the colonist picture, leader lines, worn-kit boxes (62 x 62)
 │   └ #pack-figure-hint   "Drag to turn · double-click to face" (live colonist only)
 └ #inventory-content (column on the Items and Craft pages; row on the fit pages)
     ├ #pack-col           flex, cut-corner section frame
     │   ├ #pack-capacity  BACKPACK · n / m SLOTS ·····  [pack] w / s kg  ▬▬▬ (weight meter, Low 90 %, Critical full)
     │   ├ .pack-tools     search (grows, 150-320) · order (pack-sort) · list toggle (pack-view-format)
     │   ├ #pack-filters   the five category chips, no tracking, wrapping (never clipped) when they do not fit a row
     │   ├ #inventory-scroll > #inventory-empty (message, above) · #inventory-grid   6 cells a row (15.6 % + 1 %), 78 high, cut 6
     │   ├ .pack-footer    filter name · "n of m kinds · k items carried"
     │   └ #pack-hotbar    HOTBAR · ten 40-high cells (1 and 2 set apart)
     ├ #inventory-details  43 % of the height, cut-corner section frame
     │   ├ heading: class tile (kind glyph) · NAME (heading step) · kind · tag chip · actions
     │   └ body: picture column 48 % (3D view or illustration, rarity, sockets with names) | stats column
     │           (three big numbers, bars, comparison line, count line, who trades it, facts table, description)
     ├ #you-col            (fit pages)
     └ #preview-col        (fit weapon pages)
```

Data sources (nothing shown without data behind it):

| Shown | Source |
| --- | --- |
| Worn boxes | `CharacterModel.Equipped(slot)` for the ARMOUR and STORAGE slots and `primary` / `secondary`, in `PackPanel.WornLayout` order (left: head, chest, sling, legs, primary; right: pack, arms, hands, belt, feet, secondary); a slot the table does not name joins the shorter column. Item picture from `ItemSpec.icon`; empty boxes show the slot's glyph. |
| Box pips | sockets filled / total: a weapon's fitted mods / mod slots (`WeaponLoadout`), a worn piece's installed components / `ModificationSockets(slot)`. Drawn by the kit's `SegmentMeter` (amber, one 7-unit segment a socket, no warning thresholds); the numbers are in the box's tooltip. |
| Figure | the live colonist from `CharacterPreview` (tinted toward cyan) while the Items page is open; the measured x-ray figure `Resources/UI/ImplantBody` otherwise (no rig, Edit Mode). |
| Leader lines | live: `CharacterPreview.TryPartPoint(part)` (bones); fallback: `AnatomyLayout` armour anchors. Selected or hovered slot: bright, 1.5 px; others dim, 1 px. Weapons end on the sling (primary) and belt (secondary) points. A part that cannot be found has no line. |
| Pack header | `PackSlotsUsed` / `PackSlotCapacity`; pack weight / storage capacity (`PackWeight` / `StorageCapacity`); `OVER` in words when over. The footer carries the other limit, carried weight / carry capacity. |
| Grid cells | entries, then empty cells up to the real capacity (`AnchorInventoryLayout.CellCount`; none when filtered, searched or the capacity is unknown). Plain count bottom right (schematics keep ×n). Padlock icon when locked (`ItemLocks`); a key cap with the hotbar key when the item is bound to 3–0. |
| Order | `ItemSort`: catalog (default), name, weight per unit, count; stable. |
| Kind and chip glyph | `InventoryView.KindOf` from tags only (there is no category field). |
| Tag | `IN PACK` (+ `· HOTBAR n`), or `WORN · <slot>`. |
| Weapon numbers | `WeaponLoadout.WithCharacter(character)` (or `.Stats` without one): damage, rounds per minute (60 / fire interval, as `ItemFacts`), range; note "WITH YOUR SKILLS AND FITTED MODS". The base STATS rows of the facts table are left out for weapons so two different damage figures never show. |
| Weapon bars | accuracy / 100; recoil / the weapon's own clamp bound (`maxStats.recoil`); condition durability / full with the real thresholds (worn below `spreadBelow`, misfires below `misfireBelow`). |
| Mod slots | `WeaponLoadout.Slots` with `SlotName`; the fitted mod's picture and `CraftingText.FittedName` (quality) in the tooltip; `MOD SLOTS (fitted/total)`. |
| 3D view | `CharacterPreview` item camera: `previewPrefab`, else the held rifle (with `rifleMuzzle`) or `Resources/WeaponPreviews/FieldRifle`, the held pistol (with `muzzlePoint`). Fitted mod children show (named after mod ids). Drag (yaw and tilt), Left / Right keys (15°), double-click to face. The copy is built only while the Items page is open (`AnchorInspector.SetOpen` builds it for the view on show); showing a non-weapon only stops the item camera and keeps the last copy, so arrowing through a mixed grid does not rebuild it. Moving between two different weapons still rebuilds. |
| Weapon leader lines | `CharacterPreview.TryItemPoint(part)`: the fitted mod's transform by item id, or the muzzle for an empty barrel slot (the post-mortem's 3.4 method, re-implemented). Lines run from the top of each mod box to the projected part. |
| Equipment (armour, packs, belt, sling) | up to three of its own modifiers as numbers (`CharacterEquipment.modifiers`), sockets (installed when worn, the empty sockets it offers otherwise), "Worn now: …" when the slot it would go into is occupied. Implants show their sockets on the Implants page only. |
| Consumables | heal (× healing efficiency), nano, overclock seconds as numbers; food and water against the 0–100 survival meters as bars. |
| Stack | quantity / `maxStack` as a bar when the item stacks. |
| Schematics (Craft page) | each part on hand against what it needs as a bar (Low when short), output count. |
| Actions | `Equip` (`CharacterLoadoutPanel.QuickEquip`, the existing transaction), `Lock` / `Unlock` (`ToggleLock`), `Unequip` for a worn box (`CharacterModel.TryUnequip`; a refusal is said as a notice). Buttons run the shown view's action by index at click time (`AnchorInspector.Run`); the view carries its subject (item id, `worn:<slot>`, `schematic:<id>`) in its signature, so two items whose panes read the same still rebuild. |

## 4. Names

Kept on the element that still means the same thing: `modal`, `close`, `lattice-status`, `lattice-dock`,
`lattice-app-lattice` / `-inventory` / `-journal` / `-map` / `-slate`, every `inv-<id>` and `sch-<id>`, `inventory-grid`,
`inventory-scroll`, `inventory-details`, `inventory-content`, `pack-col`, `you-col`, `preview-col`, `preview-view`,
`pack-search`, `pack-filters`, `pack-filter-<id>`, `pack-filter-name`, `pack-summary`, `pack-capacity`,
`pack-slot-capacity`, `pack-weight-capacity`, `pack-hotbar`, `pack-hotbar-help` (hidden, text unchanged),
`packbar-slot1..10`, `pack-view-format`, `details-title`, `details-quantity`, `details-prices`, `details-description`,
`details-icon`, `inventory-overview-*`, the legacy loadout names.

Kept as **hidden aliases** (still pressable by code, not drawn): `pack-view-browse`, `pack-view-fit`, `pack-view-stats`,
`pack-view-detail`, `pack-tab-items`, `pack-tab-schematics`. The bar entries mean those things now; native tools that
click them must click `lattice-app-inventory`, `-equipment`, `-stats` and `-craft` instead.

Added: `lattice-app-equipment`, `-implants`, `-stats`, `-craft`; `anchor-app-name`, `anchor-app-key`, `anchor-brand`,
`anchor-telemetry`, `anchor-capacity`, `anchor-footer`, `anchor-credits`, `anchor-carry`, `anchor-hints`,
`anchor-close-hint`, `anchor-bar-prev`, `anchor-bar-next`; `pack-figure`, `pack-figure-stage`, `pack-figure-image`,
`pack-figure-floor`, `pack-figure-leaders`, `pack-figure-boxes`, `pack-figure-hint`, `pack-worn-<slot>`, `pack-sort`,
`pack-weight-meter`; `details-chip`, `details-kind`, `details-tag`, `details-actions`, `details-action-<equip|unequip|lock>`,
`details-picture`, `details-view`, `details-rarity`, `details-sockets`, `details-sockets-title`, `details-mods`,
`details-leaders`, `details-stats`, `details-numbers`, `details-bars`, `details-compare`.

## 5. Strings

Changed in these files: the dock labels `Lattice`, `Loadout` → the bar's `INVENTORY` … `DIAGNOSTICS`, `ASSISTANT`;
`LATTICE OS` → the `ANCHOR // <APPLICATION>` header; dock tooltips; the wrist port's fallback `Inspect wrist` →
`Inspect the Anchor`; the status line now reads `LINK NOMINAL` / `LINK DEGRADED` (credits moved to the footer);
`SLOTS u / m` → `u / m SLOTS`, `WEIGHT w / l kg` (carried) → pack weight against storage in the header and carried weight
in the footer; tile counts `×n` → `n`.

Left for their owners (not in these files):

| Where | Text | Suggestion |
| --- | --- | --- |
| `A/Scripts/CityHud.cs:463-464` | title `Processor`; footer `Ctrl + arrows · Switch app     Esc · Close` | the title is hidden by Anchor.uss; the footer is read into key hints and shows "Switch app": "Switch application" reads better |
| `A/Scripts/CityHud.cs:434-436`, `:400` | `Field pack` / `Pack, loadout and colonist`; inventory footer; close text `Close · Tab / Esc` | hidden while hosted; can go when the old modal chrome is removed |
| `A/Scripts/GameSession.cs:235` | ` Open Lattice (F1) after leaving the counter to install it.` | "Open Diagnostics on the Anchor (F1) …" |
| `A/Data/CityCatalog.asset:2192-2193` | `Salvaged Lattice Processor`, `Permanent baseline Lattice hardware.` | "Salvaged Anchor", "The Lattice's wrist unit." (ARCHITECTURE 1.1) |
| `A/Data/CityCatalog.asset:2277`, `:2293`, `:2309`, `:2325` | chip descriptions `open Lattice (F1)` | "Diagnostics (F1)" |
| `A/Scripts/CharacterModel.cs:249`, `:262` | `The Lattice core must stay fitted…` | shared by head, eye and wrist; the wrist would say Anchor |
| `GameSession.cs:601,630,634`, `PlayerCombat.cs:560,589` | notice speaker `Lattice` for program messages | a design call (ocular or wrist) |
| `A/Scripts/Slate/SlatePanel.cs:118-120` | `Field Slate`, `Ward Archive · …` | the bar calls it Assistant |
| `A/Scripts/Journal/JournalPanel.cs:47` | `Lattice · Where have I seen this stamp?` | the assistant's voice |
| `unity/README.md:67,70,72,89`, `unity/DESIGN.md:28`, `lore.md` | wrist processor / Lattice apps | ARCHITECTURE 1.1 asks for a lore note |

## 6. Interactions kept (inventory-loadout.md section 2, one by one)

Click, focus and Enter select a cell (Enter never sets `DetailItemId`); double-click quick-equips equipment
(`CharacterLoadoutPanel.BindInventory`); right-click or L on a focused cell locks; dragging a pack item shows the ghost
and, on the Items page, lights the worn boxes it fits (green outline and a plus) and drops on them through
`CharacterModel.TryEquip` (`PackPanel.DropOnFigure`, on the dragged tile itself, registered before the loadout panel's
handlers on it: the tile holds the pointer, so no root handler sees the release; corrected 25 Nov, section 11.1); an implant dragged from the Items page opens the Implants page as the whole pack used to; drops on the strip
(assign, equip to 1 and 2, move, swap, clear) and on the fit pages' slots and sockets are the loadout panel's, unchanged;
strip right-click and Delete clear; digits with a strip cell focused move it, digits with an item selected assign it
(not while typing in search); arrows: search Up goes to the bar entry, Down to the active filter chip; the tools row
(order, list toggle) steps left and right (Left from the first goes to search), Up to the bar, Down to the active chip;
the filter row steps left and right, Up to search, Down to the grid; grid Up from the first row to the active chip, Down from
the last row to the strip, Left from the first column to the worn kit; strip Down to the item pane (its 3D view or first
action); worn kit Up and Down in a column, Left and Right across, Right from the right column into the grid; Esc order,
Tab, Ctrl+Left / Right, comparison (the facts table's "vs worn" rows plus "Worn now"), the hotbar strip and the
schematics (Craft) page all as before. The narrow-window Details view is retired in the Anchor (`pack-view-detail` is
hidden; the item pane is always beside the grid).

Not done: dragging a worn piece off the figure to the pack (use Unequip, or the Equipment page's drag); a use action
(none exists in the game).

## 7. For the next agent (the character pages: Equipment, Implants, Stats)

- The fit pages are `PackPanel.Page.Equipment` / `Implants` / `Stats`; the content is still `CharacterLoadoutPanel` in
  `#you-col`, with `#pack-col` at 31 % on the left and `#preview-col` at 20 % on the weapon sections, laid out by the old
  `LatticePack.uss` rules inside the new shell. `#inventory-content` is a row on those pages. Its own tabs
  (`character-tab-primary|secondary|stats|implants|armour`) are a second row of navigation under the bar: Equipment
  needs PRIMARY, SECONDARY and ARMOUR as sub-pages; IMPLANTS and STATS duplicate bar entries (the bar follows them,
  because `CurrentPage` reads the loadout panel's section).
- `PackPanel.ShowPage(Page.Equipment)` restores the last of PRIMARY / SECONDARY / ARMOUR shown.
- `PackPanel.Hints` returns generic hints for those pages ("↑↓ Move", "Enter Select", "Drag to fit"); give them
  page-specific ones there.
- `CharacterPreview` now has two cameras: the colonist (`previewCamera`, used by the Items page figure, the ARMOUR body
  map and the weapon pages' preview column) and the item view (`SetItem` / `TryItemPoint`), which only the Items page
  uses. Both can run while the inventory is open; their cost is not measured.
- Style the pages in `Anchor.uss` under `#modal.anchor-app #inventory-panel.pack-fit-view` (three ids beat the old
  two-id rules such as `.compact.small-window #inventory-panel #inventory-content .pack-col`).
- The kit's `CutFrame` as an absolutely placed first child (`AddFrame` in PackPanel, class `anchor-section-frame`) gives
  sections their cut corners; outline tones on hover, selection and focus come from `--af-tone` rules on the frame.

## 8. Not verified

- Nothing has been drawn: no Unity Editor, no Edit Mode run, no player frame. The tests compile; they have not run.
- The workspace's logical size: the layout assumes 1100 x 760 to 1400 x 900 units at about one unit per 1080p pixel;
  the rig's automatic size is 870 x 659 today, where the layout is too tight (the bar's nine labels clip first).
- Whether the hosted panel resolves `var()` from Tokens.uss on the workspace root (the shell attaches the kit to the HUD
  root and `af-tokens` to the modal; the rig copies the sheets in order).
- The colonist render's framing under the figure, its tint, and where its bones project (leader ends); the floor rings'
  position under the feet.
- The item camera: framing (side-on along the longest horizontal side; the muzzle may point left), studio light copies,
  the cost of two preview cameras, and whether the held rifle's hierarchy carries anything unwanted.
- USS: property names and brace balance were checked by a script; specificity against the older sheets was reasoned,
  not observed. The 1 px transparent text trick on `#close`.
- Native checks that will change by design: `check_inventory_redesign.py` (ledger default, modal size, "no camera on
  the pack list", clicks on `pack-view-*`), `check_hall_district_city_loop.py` (`pack-view-browse`, `pack-view-stats`),
  `check_anchor_foundation_native.py` (`pack-view-fit`, `pack-view-browse`, `pack-tab-*`), `check_pack.py` (column
  bounds). Exact places for the integration stage: `check_hall_district_city_loop.py:202, 223` (`pack-view-browse`,
  `pack-view-stats`) and `check_inventory_redesign.py:357` ("no camera on the pack list", now reversed on purpose: the
  Items page runs the colonist camera, 640 x 1040 MSAA 4 with shadows, and with a weapon selected the item camera,
  768 x 368 MSAA 4), `:378`, `:547`, `:560` (`pack-view-fit`, `pack-view-stats`). The cost of the two cameras is not
  measured.
- The review fixes below: none was run or seen either; they compile.

## 9. Review round (24 Nov 2026)

| # | Finding | What was done |
| --- | --- | --- |
| 1 | The close-box rule (`#modal.anchor-app .modal-heading`, absolute 40 x 36 top right) also caught the item pane's heading | Now `#modal.anchor-app > .modal-heading`; the details heading also resets position, offsets, size and justification explicitly. The scoping test fails on any descendant `.modal-heading` rule. |
| 2 | Inspector buttons kept the first item's closure when two items' views read the same (wrong-item Lock / Equip) | `InspectorView.subject` (item id, `worn:<slot>`, `schematic:<id>`) is part of the signature; buttons call `AnchorInspector.Run(index)` against the view on show at click time. Test `InspectorActionsActOnTheItemNowSelected` (two salvage items with identical panes). |
| 3 | Per-frame LINQ and string building in `Tick` | Footer: cached numbers, carried weight read on `CharacterModel.Changed`, a refresh, or at most 4 Hz; formatting only on change. Hints: `PackPanel.HintState` value struct, focus by reference, footer text by `string.Equals`; nothing allocated when nothing changed. |
| 4a | Bar labels clip | Tracking removed from bar labels, chips and hint labels; `FitBar` measures and hides the Ctrl caps when needed; Larger Text bar 74 high. |
| 4b | Tools row clipped REFINED and MODS (still focusable) | Filters moved to a row of their own (uxml, inside `inventory-panel`), wrapping instead of `overflow: hidden`; keyboard: search ↓ chips, tools ↓ chips, chips ↑ search, chips ↓ grid. Concept 2's category rail (spec part G) was not built: it needs a fourth column and the workspace size is still being tuned; the row keeps every chip visible. |
| 4c | Leading footer hints cut mid-cap | `FitHints` keeps leading hints that fit whole and hides trailing ones (`AnchorInventoryLayout.FitCount`, tested). |
| 4d | Notice overlapped the telemetry | Own line under the bar (top 115, 20 high); body padding 118 → 140. |
| 5 | Hard-coded colours, backings, font sizes; borders for pips and the magnifier; dock too short for Larger Text | See **Colours** in section 1: tokens, linear-light backings, kit hex only in `--af-tone`; 12 / 14 px sizes now the caption step (a test forbids 10-14 px literals); `SegmentMeter` pips and the `search` icon; Larger Text rules for every placed band. Off-palette shades replaced by the nearest palette colour: label #D3ECF1 → white-dim, #EEFFFF → white, icon #8CC9CE → cyan, tile tones #1F5257 / #12302F → cyan-faint, #4A8392 → cyan-dim, #8EDEED → cyan, #B6FCFA → cyan-bright, focus #FFFFFF → white #EEF2EC, rarity #9AD8AB / #E7A94A → mint / amber, bad #F58A7E → red. Layout sizes in px (widths, offsets) remain, as the kit has no tokens for them. |
| 6 | Keyboard trap on the bar (every arrow consumed) | Only handled directions are consumed; Down in Map, Journal, Diagnostics and Assistant focuses the application's first focusable control. |
| 7 | The weapon copy was destroyed for every non-weapon and built on the fit pages | Kept cached; built only while the Items page is open (see 3D view). |
| 8 | 30 Hz `Rect[]` allocation, tick for the static figure | Reused buffer (`FigureBoxes(..., into)`); the 30 Hz tick runs only for the live colonist; the x-ray figure is laid out on size change, hover and refresh. |
| 9 | Vacuous lock assertion; colonist pass never exercised; leaked camera and textures | The lock test checks the `locked` class before, after and after unlocking, and the tooltip words; the item-camera test starts the colonist camera and checks its pass ran; `CharacterPreview.ReleaseViews` frees the item camera and both textures, called in the tests' `finally`. |
| 10 | Ctrl+arrows ignored unusable entries | `AnchorApps.Step(from, step, usable)` used by `Adjacent` with `LatticeShell.Usable`. Test `CtrlArrowsSkipEntriesThatCannotOpen`. |
| 11 | Footer OVER by colour only; generic hints for a focused action; empty-pack message under rows of empty cells | Footer adds "OVER"; focused actions get their own hints and the generic fallback now says only "Select" and "Move"; `inventory-empty` moved above the grid. |
| 12 | Information for integration | Recorded in section 8. |

## 10. The character pages and Diagnostics

**Files.** `A/Scripts/CharacterLoadoutPanel.cs` (the pages, `ImplantNetworkView`, the pure rules in `CharacterSheet`),
`A/Scripts/AnatomyLayout.cs` (the body map's boxes, dots and leaders), `AnchorDiagnosticsView` and `AnchorDiagnostics` in
`A/Scripts/LatticeShell.cs` (Diagnostics, the device's home application). Styles: the marked **pages section** of
`A/Resources/Interface/Anchor.uss` (between `BEGIN pages section` and `END pages section`). Tests: `CharacterSheetTests`,
`AnchorDiagnosticsTests`, `LoadoutFixTests` (layout and leaders), `CharacterLoadoutPanelTests`.

**Pages.** All built into `#character-loadout` (class `anchor-cl`, its own cut frame) in the pack's `#you-col`:

- **Equipment** (heading strip: PRIMARY, SECONDARY, ARMOUR & KIT; summary on the right: CARRY, then ARMOUR).
  - *Weapon*: name, kind and tags; the weapon as its slot (drop a carried weapon on it); DMG, RPM, RANGE with skills and
    mods; accuracy, recoil and condition bars; mod sockets (drop a carried mod on one) and the selected socket's pane;
    active weapon and field repair; requirements and effects; every statistic as a row. The statistic rows are a
    roving-focus list (Tab reaches it once, Up and Down move in it); the focused or hovered row's breakdown (Base · Mods
    · Skills) shows in `weapon-stat-detail` under the table, and in the row's tooltip.
  - *Armour*: the live colonist (else the measured figure) with a box per slot beside its body part, a leader and a dot;
    the inspector beside it.
- **Implants**: the same body as a scan with the augmentation network and the Lattice line; summary AUGMENTATIONS n / n.
  The three Lattice core units cannot be removed: the inspector's Remove implant and the footer's Remove are both off.
- **Stats**: level, experience, points, vitality, nano charge, carried; Attributes (meter heading from the data: OF 100
  when every attribute shares one maximum, else OF MAX), Skills by category, Derived values by group; the selected row's
  breakdown in the side panel. A skill's maximum caps its trained points, so a skill has no meter there (its range line
  reads TRAINED +n · CAP +1200). The catalog's derived `nano` (read by no gameplay code) is shown as **Nano rating**, apart
  from the head's NANO CHARGE (the weapon charge).
- The legacy `character-capacity` and `character-vitals` lines keep their names and text for tools but are not shown.

**Summary strip.** Whole parts, most important first; `FitSummary` measures against the strip's free width and drops
trailing parts (never cuts one); the tooltip has the whole line. The Lattice core count was dropped: the model keeps the
three core slots fitted, so it never changes.

**Body map.** `AnatomyLayout.Arrange` places the boxes (92 x 60, compact 72 wide; Larger Text 116 x 76, compact 90:
`Metrics.For(largerText)`), the dots and the leaders. `Bend` gives a leader the concept's shape (orthogonal run, then
45 degrees) only when the bent path enters no other box, meets no other leader and passes no other dot by less than 5 px.
The live colonist (ARMOUR) is re-laid out only when a dot moves at least half a map pixel; that re-layout reuses the result
and its scratch lists (nothing allocated) and holds each leader's shape (a straight leader stays straight, a bent one stays
bent while still valid), so leaders do not flicker; a size change decides every shape afresh. The box frames are cached.

**Diagnostics.** `#lattice-home` (class `anchor-diag`): the hardware link (scan figure, the Lattice line through the
three core units, a port per unit with its capacity, fitted implant and augmentation pips with `n/n`), capacity used and
total, CPU, sensor range, nano cost, sensors, the nano charge, the software list (install, load, unload, bind), program
keys 3 to 0 and the faults the game records. The map keeps a height of its own (`min-height` 300) so laying out its
absolute children never collapses it; a press near a dot is compared with the dot where it is drawn (`mapOffset`, the
centring offset). Ports are 128 x 78 (compact 112), 160 x 98 under Larger Text. `lattice-link-state` is kept for tools
and hidden: there is no connectivity data. The narrow-window tabs stay hidden in the Anchor; both columns always show.

**USS notes.** Every rule carries two ids (`#modal.anchor-app #character-loadout` or `#modal.anchor-app #lattice-home`),
so it beats the older sheets for the same elements (CityHUD's green `.character-slot`, `.anatomy-slot`,
`.modification-socket`, `.drop-valid`; LatticePack's `#inventory-content .character-*`; LatticeShell's
`#lattice-home Button` / `Label` sizes, `.lattice-module-row` height, `.lattice-actions` and `.lattice-module-state`
widths, and the `.small-window` rules that hid the hardware column). No type selectors; the kit's lettering steps are
restated where an older id rule set a size. The plus on a box or socket shows only under `.drop-valid`. Larger Text
rules at the end of the section make the fixed rows, tabs, buttons, sockets and Diagnostics columns taller or wider.

### 10.1 Review round (24 Nov 2026, `evidence/match-reference/pages-review.json`)

| # | Finding | What was done |
| --- | --- | --- |
| 1 | No page styles: ~120 classes fell back to the old green rules; the drop plus always showing; picture boxes unsized; the network not absolute | The pages section written (resets for the legacy classes, sizes for every picture, glyph and icon, the plus only under `.drop-valid`, `.anchor-network` absolute, hover, selected and focus tones through `--af-tone`, Larger Text rules) |
| 2 | Diagnostics figure collapsed after its first layout | `.anchor-diag-map` relative, `flex-grow` 1, `min-height` 300; leaders absolute over the map; dots absolute with a size |
| 3 | Older Diagnostics rules leaked onto the kit | The `#lattice-home Button` / `Label` block replaced by class rules; LatticeShell.uss row height, actions and state widths and the small-window hiding overridden |
| 4 | The live figure allocated on every tick and its leaders flickered | 0.5 map-pixel threshold; `Arrange(..., into, holdBends)` reuses the result and scratch lists; allocation-free `SegmentEntersRect` and `PathsMeet`; a cached layout input and cached box frames; shapes held between size changes |
| 5 | Dot clicks missed after centring | Compared with `node + mapOffset` |
| 6 | One-line labels in narrow columns | `af-wrap` on every sentence (hints, refusal reasons, the empty weapon slot, option effects, the Diagnostics hints); the summary fitted by whole parts; the upgrade's parts on a line of their own; the port count `n/n` |
| 7 | Larger Text not handled | Box and port metrics from the setting (`CharacterSheet.LargerText`), and Larger Text rules for rows, tabs and the Stats head |
| 8 | Keyboard users lost the weapon statistic breakdown | Roving-focus rows and the `weapon-stat-detail` line |
| 9 | Cited tests and this section did not exist | `CharacterSheetTests`, `AnchorDiagnosticsTests` (rules on a real LatticeModel; the view built and refreshed on a detached tree), `LoadoutFixTests.BentLeadersEnterNoBoxMeetNoLeaderAndClearEveryDotAtAnySize` and `LiveRelayoutReusesTheResultAndHoldsLeaderShapes`; this section |
| 10 | Footer Remove live for a core unit | Off for a core slot, as in the inspector |
| 11 | Numbers duplicated or shown as states | Legacy capacity and vitals lines hidden (text kept); derived nano named "Nano rating"; the core count dropped from the Implants summary and from Diagnostics |
| 12 | "OF 100" fixed; skill meter against the training cap | Heading from the data; no skill meter, a TRAINED / CAP line |
| 13 | `UpdateVitals` built strings at 5 Hz | Numbers compared first; text only on a change |

**Not verified.** No Unity job ran for this round: no Edit Mode run (the new tests compile with `compile_check.py`), no
build, no frame. The pages section was checked for brace balance and property names by a script; how it looks, its
specificity against the older sheets in the running player, the summary's measured fit and the live figure's cost were
reasoned, not observed. `PackPanel.Hints` still gives generic hints on these pages (outside these files).

### 10.2 Into the game (24-25 Nov 2026, night)

The pages were captured in the player for the first time (`unity/tools/capture_anchor_pages_native.py`: Equipment
PRIMARY, SECONDARY with the grip socket selected, ARMOUR & KIT with the chest picked, Implants with an augmentation
socket picked, Stats in its three groups, Craft and Diagnostics, at 13:00, 20:30, 1280 x 720 and Larger Text) and
driven with real input through the angled surface (`unity/tools/check_anchor_pages_native.py`). Frames, contact sheet
and the record: `evidence/match-reference/final/pages/`. What the first frames showed and what changed:

| Seen | Change |
| --- | --- |
| **The grip socket fault.** The weapon page stacked head, a 332 x 150 weapon box and the numbers, so the MOD SLOTS were below the fold of `character-scroll`; the inventory check's click landed on the footer, and Remove then acted on the weapon slot `Refresh` selects by default and took the pistol off | Concept 2's card in the first view: the weapon (its slot, 92 high) and DMG / RPM / RANGE on the left, ACCURACY / RECOIL / CONDITION and MOD SLOTS (three sockets, box and name) on the right (`anchor-cl-weapon-top`). Remove says what it takes off (`CharacterSheet.RemoveLabel`: Remove mod, Unequip weapon, Remove augmentation, Remove component, Remove implant, Take off) with the item in its tooltip. A press no longer scrolls the page to the pressed control (focus-on-press moved a half-visible socket from under the pointer). Checked: a click selects the socket, Remove returns the grip and never the pistol, at 1080p and 720p. |
| Body-map boxes, the inspector picture and the Lattice core units drew the whole equipment atlas (six tiny pictures) | The atlas classes restate their sampling on square boxes in these hosts (as the Items page does) |
| Five boxes in a column overlapped by 7 units (25 under Larger Text) | `AnatomyLayout.Arrange` shortens the boxes to fit, down to `MinimumBoxHeight` 48 (Larger Text 54); where even that does not fit, the map is as tall as they need and the page scrolls. A box is the name top left, the core mark and pips under it, a square picture on the right. `LoadoutFixTests` asserts no overlap at every size (the old "Larger Text boxes are LargeBoxHeight" assertion was replaced on purpose: boxes are now at most that tall and at least the minimum) |
| Diagnostics: the scan figure 54 units wide between two port columns, software rows with no names, Install / Unload / Bind past the panel's edge, the street through both sections | The three ports stand in one column on the right (`Arrange` keeps a column only where a box stands), so the figure takes the section's height; the column keeps the viewport's height instead of stretching with the list. A row is the name over KIND · NCU, the state, then the actions, inside 440 units; Larger Text puts state and actions on a second line. Both sections on `bg-panel` |
| Stats: column heads over the side panel, not the values; the breakdown one wrapped paragraph cut at the bottom; RANGE "0 to 100000" for unbounded values; CARRIED red | Heads over the rows only (`anchor-cl-main`); the breakdown as Base / Growth / Linked / Flat / Scale (Practice) rows and LINKED TO, in a scroll of its own; no range for unbounded values (the RANGE head only when some value has one); CARRIED over capacity in amber |
| The section fill `bg-cell` let the street through the pages; the weapon preview column had no backing at all | `bg-panel` on the page section; the preview column on `bg-panel` with a frame line |
| Implant socket captions "AUGMENTATION 1" ran into each other; "Empty augmentation slot" broke mid-word; the core chip was cut; a grey sideways scroller under the inspector | AUG 1 / 2 / 3 (`CharacterSheet.SocketCaption`), sockets three across, the pane's name at the label step ("Empty"), the chip on its own line(s); no horizontal scroller in the page and inspector scrolls |
| Review-2 (code) P3, P4, P5, I1 | A refusal is cleared on a page change; Diagnostics decides a Bind drag on the Bind button itself (the button holds the pointer, so the modal's handler never ran); the ARMOUR live figure's tick idles outside the Inventory state; `CharacterLoadoutPanel.DropElsewhere` lets the pack's owner take a drop on its worn-kit figure (not wired yet: PackPanel's) |

Not mine and left as found: the pack column's tools and grid on these pages and the Craft page's grid and card belong
to the inventory section (review-2 findings 3 and 18); a rule this section had for them for one build was removed when
the inventory owner restyled both. Tab opens the Inventory only from play or the Inventory (GameSession): inside
Diagnostics or the Assistant it moves keyboard focus. Esc during a drag closes the application in the same press (as on
main).

## 11. Match pass against concept 1 (24 Nov 2026, evening)

Worked from `evidence/match-reference/CONTENT-v2.md` part 2 (W1-W11, WD1-WD11). Frames, pairs and the record are in
`evidence/match-reference/inventory/` (README there). Where this section and sections 1-3 differ, this one is current.

**Panel.** The workspace is fixed at **870 x 563 units** (`evidence/match-reference/SHOT-v2.md` section 4; the rig applies
it). The placed bands are concept 1's fractions of that height: header 5-35, bar 41-97, notice line 98-113, sections
from 114, item card about 0.632-0.925 of the height (40.5 % of the body), footer 526-559 starting at 35.6 % of the
width (clear of the beam's cut, which is 34 units high over the left 244). The smallest lettering is the caption step,
14 units (12.2 px at the far corner at 1080p). Larger Text: sections from 128, bar 44-106 with icons for the inactive
entries, card 50 % of the body, tools row wrapping its chips.

| # | What changed | Where |
| --- | --- | --- |
| W1, W6 | The backpack has concept 1's grid straight under its header: **five cells a row, three rows in view** (`AnchorInventoryLayout.GridColumns` 5). Search, the five chips, order and list are **one tools row** (`pack-toolbar`; order and list are icon buttons, their words stay their text and tooltip). The filter-name and counts line under the grid is hidden (its labels keep their text); the counts moved into the header (`pack-kinds`: "15 KINDS · 52 ITEMS"). The **hotbar strip stands under the colonist**, two rows of five (CONTENT option A); its keys and navigation moved with it. | `PackPanel.BuildToolbar`, `BuildHotbarStrip`, `HotbarKeys`; Anchor.uss |
| W2, WD2-WD5 | The card spans the right column (`width: auto`). Heading: class tile, the name at the value step (never shrinks; ellipsis only past the card), the kind after it, the tag and the actions at the right end (none shrink); a short rule under it (`details-rule`). Under the statistic rows and bars, comparison, count, prices, facts and description scroll (`details-scroll`), so nothing is squeezed onto another line. Facts: values never shrink, labels give way. | `AnchorInspector` constructor; Anchor.uss |
| W3 | The figure is concept 1's standing hologram: `CharacterPreview.SetHologram(true)` on the Items page gives it its own texture (480 x 1040), a head-to-toe lens (21.5 degrees, camera at 1.0 m) and draws every surface of the colonist in the hologram colour for that pass only (property-block override of the base colour and map; the block it had is put back). The floor rings stand under the feet (`TryGroundPoint`) with a perspective grid below. The fit pages and ARMOUR keep the default view. | `CharacterPreview`, `PackPanel.LayoutFigure`, `DrawFloor` |
| W4 | Section fills are `bg-panel` (were `bg-cell`); the title plate, bar band and footer band `bg-panel` (were `bg-raised`). | `PackPanel`, `LatticeShell` |
| W5, WD1 | Nine equal entries, no Ctrl caps in the bar, count-step labels, dividers between inactive entries. `FitBar` decides from measured widths (`AnchorInventoryLayout.BarNeedsIcons`): when a label could not be whole (Larger Text) the inactive entries show icons only and the active one keeps its name; it never cuts a label. The measurement is divided by the panel's drawing scale (MeasureTextSize answered in texture pixels on the workspace, which put the bar in icon mode at normal size on the first frames). A hidden `anchor-bar-fit` label says what was measured. | `LatticeShell.FitBar` |
| W7, WD7 | Worn boxes are sized from the stage (`AnchorInventoryLayout.BoxFor`: six in a column with at least 8 units between them); empty boxes show the slot glyph at half the box. The six equipment pictures share one atlas (`UI/EquipmentIcons.uss`); the Anchor's scale-to-fit drew the whole sheet in a box (the "cluster of tiny marks"), so the atlas classes restate their sampling on a square box. | `PackPanel.LayoutFigure`; Anchor.uss |
| W8, WD8 | Header: `[Tab] // ANCHOR INVENTORY` (the key as a filled chip before the rule, the name at the value step); telemetry separated with ` · `. | `LatticeShell` |
| W9 | Weapon: concept 1's five rows **DMG, RPM, RNG, ACC, WT** (effective values; WT from the catalog), then RECOIL and CONDITION bars; the mod slots under the turning view with leader lines to the parts. The held weapon's copy took no renderers in first person (the colonist's weapon is drawn shadow-only there), so the turning view never showed: the copy now reads the authored shadow mode. Item texture 900 x 330. | `PackPanel.AddWeapon`, `CharacterPreview.BuildCopy`, `AnchorInspector.BuildNumbers` |
| W10 | Footer hints at the label step with 22-unit key caps; the item's own verbs lead (double-click Equip, drag to wear, Lock; or Hotbar 3-0 for supplies). | `PackPanel.Hints`; Anchor.uss |
| W11 | Weight meter and OVER in amber (no red). | `PackPanel.BuildCapacity` |

Keyboard after the move: the tools row is one row (Left and Right along search, chips, order, list; Up to the bar, Down
into the grid; search Down to the active chip); grid Down from the last row goes to the card; the strip is two rows
(Up and Down between them, Up from the first row to the lowest worn box, Down from the second to the card); a worn
column's lowest box goes Down to the strip.

Open after the last build (inv4b; `evidence/match-reference/inventory/README.md`): a pack item dragged onto a worn-kit
box on the figure is not worn on the workspace (the loadout panel's "Drop onto an equipment slot…" answers instead);
double-click wear works. Esc during a drag closes the application in the same press (GameSession.Close). The weight
meter width and straight inspector leaders were changed after that build and have not been seen.

Tests changed on purpose: `PackShowsTheHotbarStripUnderTheGrid` (the strip is under the colonist, two rows of five),
`InspectorShowsOnlyRealDataForAConsumableAndAWeapon` (the five rows; RECOIL and CONDITION bars). Added
`WornBoxesKeepAGapBetweenThemAtAnyStageSize`, `TheBarKeepsLabelsWholeOrShowsIcons`.

### 11.1 Review-2 refinements (25 Nov 2026)

From `evidence/match-reference/review-2/workspace-review.md` and `code-review.md`; frames, pairs and the finding-by-finding
record in `evidence/match-reference/final/inventory/` (README there). Where this and the text above differ, this is current.

- **Drop onto the worn kit (code review I1).** Section 6's "registered before the loadout panel's own root handlers, so it
  runs first" was wrong for this Unity: once a drag passes 7 units the tile captures the pointer, and a captured
  PointerUp/MouseUp runs callbacks on the capturing element only. The two root handlers are gone. `PackPanel.Tile`
  registers TrickleDown PointerUp and MouseUp handlers on each pack tile **before** `CharacterLoadoutPanel.BindInventory`;
  they call `DropOnFigure` and stop immediate propagation when the piece is worn. The release watchdog's path goes through
  the loadout panel's `DropElsewhere` hook (added by the pages owner), which the pack sets to `WearOnFigure` (the
  `WornDrop` walk and `CharacterModel.TryEquip`).
- **The figure.** `CharacterPreview` makes a still copy of the body for the Items page: every visible renderer of the
  colonist baked in the idle clip's first frame (`AnimationClip.SampleAnimation`, every transform put back afterwards),
  placed relative to the body at y −3000, drawn with `Resources/Interface/Shaders/AnchorFigureHologram.shader` (albedo
  luminance as faint detail, #7FC3D2 at 0.52 opacity, a fresnel edge to #CFFBFF at full opacity, thin lines about 4 cm
  apart; depth-written, straight alpha, alpha-clipped shells kept). It faces the camera (drag still turns it), fills
  `figureSpan` (0.015–0.875) of a 560 × 1040 texture, and is made again only when the colonist's visible meshes change.
  The body-map parts are recorded at that pose (`TryPartPoint` projects them). The live colonist remains the fallback
  when the shader is missing. The floor grid is brighter and wider.
- **Leaders** (`AnchorLeader`, `AnchorInventoryLayout.Route`): worn-kit leaders run horizontally from the box, then at
  45 degrees into the part; mod-socket leaders rise from the top centre of their own box, then 45 degrees onto the model,
  their end clamped into the model's projected bounds (`CharacterPreview.TryItemBounds`).
- **Shell.** Nothing in the rig's corner chamfers (10-unit margin): header from 52 to 774 units, the close box at
  786–816 × 8–38, the footer's content ends at 812 and starts at 30.5 % (clear of the 0.28-wide beam cut). The close hint
  is `[Esc] Close` (the application's key is the header chip and the hint's tooltip); mouse hints are a glyph and one
  word, so two verbs fit. The footer band has no outline of its own (it drew a stray line), a rule along its top. The
  notice line hides (class `anchor-notice-foreign`, visibility) a notice already on show when the application opened
  and the development echo (`Dev`). Bar icons 26 units; the active entry filled `cyan-dim/0.55`.
- **Backpack.** Header 25 units with a cyan-dim rule; the counts label whole or hidden (`PackPanel.FitKinds`, never an
  ellipsis); the weight a short bar. Three whole rows of 50-unit cells (the scroll had `flex-basis: 0` from an older
  sheet: the first build showed no grid at all), pictures 44 units tall and up to 70 wide; the selected cell bright with
  a faint outer glow (`pack-tile-glow`), focus still white. Each chip draws its word as a child (the button keeps its
  text for tools); under Larger Text the chips show their glyph, so the row stays one line and two grid rows show. On
  the character pages' narrow column the chips give way to one filter button (`pack-cycle-filter`, `CycleFilter`) and
  the grid shows whole rows only (`FitPackRows`).
- **The card** takes what the backpack leaves (flex-basis 0). The view fills the picture's width (the item texture takes
  the view's shape, `CharacterPreview.SetItemAspect`; the model fills about 90 % of the width; a cool light at 1.5
  times); under it one line, MOD SLOTS (n/m) left and the rarity right, on the panel's backing over the leaders; then
  the sockets. Statistics: concept 1's 1-unit dividers, ACC with %, bars with a fixed value column, amber (never red)
  at both warnings. Under them `ItemDetailsView.FitStats`: when the numbers and bars leave less than two 19-unit rows,
  **More** (`details-more`) shows the facts and the description in their place (Back returns); an unmet requirement
  reads `NEEDS … · HAVE …` on that line; the facts list ends at the foot of its last whole row, and fades its last 8
  units when it scrolls. Under Larger Text the bars move to the More view when they and the numbers do not fit. The
  count line no longer repeats the rarity; the price line is white-dim.
- **Craft.** Cells at the Items page's size (eight a row on the full-width column) with the same pictures, names in the
  tooltip; each part's name whole on its own line over its bar and count; the description no longer repeats the parts.
- **Pips.** Empty sockets under a worn box are hollow (the kit's meter at Low).

Tests: `PagesOfTheAnchorBarSwitchThePackViews` now compares with the carried list (the rig's pack starts three kinds at
their catalog quantity: the old expectation was wrong, code review I3); added `TheFilterButtonCyclesTheChips`,
`LeadersRunAlongTheirAxisThenAt45Degrees`, `ListsShowWholeRowsOnly`. `check_anchor_inventory_native.py` reaches the grip
socket inside `character-scroll` (code review I2), gives the fixture the Strength 12 the plate carrier asks for, and adds
the chamfer clearances, the whole header counts, the card's foot, the grid's picture size and whole rows, More and Back,
the narrow column's filter button, and the notice line.

### 11.2 Workspace pass (25 Nov 2026, task workspace)

From `evidence/match-reference/final/reports/verify-2.md` (REMAINING 2-13) and the task's own list; frames and the
item-by-item record in `evidence/match-reference/final/a3-workspace/` (README there). Where this and the text above
differ, this is current. Sections 10 and 11 together are the shell, the Inventory and the character pages.

- **Whole rows at every scroll foot** (`AnchorScrollFit` in `InventoryView.cs`; boards RULES 4). Every scroll view of the
  character pages (`character-scroll`, the body map's `equipment-inspector-scroll`, the Stats side panel's
  `character-stat-facts`) and Diagnostics' software column carries class `anchor-fit-rows`: its viewport is shortened
  from the foot (`marginBottom`, the track still runs the full height) to the bottom of the last thing that ends whole:
  a line of text (a wrapped paragraph counts line by line, the kit's 1.2 line box), a box drawn with a fill, border or kit
  frame, a picture, an empty leaf; nothing taller than half the view counts as a row. Fitted only at the top (the first
  view, a page change): a band changed while scrolled moves the end of the scroll range and the rows jumped under the
  pointer. A programmatic scroll (focus kept in view, an offset restored after a rebuild) moves on to the end of the row
  it cut at the top and sets the foot for that offset (`SnapTop`). A press never scrolls (`PointerHeld`): focus on
  press moved the socket from under the pointer and the click was lost. A light poll (5 Hz, work only when the view's
  size, offset or content height changed) catches content that grows out of its container without a geometry event (the
  body map's inspector). The Items page keeps its own fits (`FitPackRows`, `FitStats`).
- **The scroll track** in every Anchor scroll view: an 8-unit transparent hit area, a 3-unit `cyan-faint` track at its
  right edge, a 3-unit `cyan-dim` thumb at least 40 long, `cyan` while hovered or dragged (RULES 4; was a 5-unit thumb
  and no track).
- **Diagnostics**: the software column is a scroll of its own (`lattice-software-scroll`) inside its section; the page is
  the modal scroll's height exactly, so the hardware link stands still and the modal scroll has nothing to cut.
- **ARMOUR & KIT** shows the Items page's still hologram (`CharacterPreview.SetHologram` on that page too), not the live
  colonist holding his wrist up. **Leaders end at the body's outline** on both figures: `CharacterPreview` samples about
  9,000 vertices of the still copy and projects them into 200 bands of the picture's height (made again only when the
  camera moved), `TryFigureSpan(v)` gives the body's left and right edge there, and
  `AnchorInventoryLayout.EdgeEnd` ends each leader 3 units off the edge on its box's side, at the part's height when the
  route (along the row, then 45 degrees) can reach it, else as near as the route allows, and cut where the route would
  first enter the body. Hidden QA labels `pack-figure-outline` and `armour-figure-outline` list each leader's side, end
  and the outline at that height; the image carries `anchor-figure-hologram`. The Implants scan keeps its internal
  network and dots (an x-ray of implant sites).
- **Two weights in words**: the pack header reads `PACK 28.2 / 30 kg` (the pack against its storage) and the footer
  `CARRY 52.4 / 30 kg OVER` (everything carried against carry capacity); the footer's weight glyph went, so its second
  key hint fits again.
- **Equipment**: the turning view's column is a section like the others (a cut frame on `bg-panel`, the kit's cyan
  corner marks; the old sheet's mint brackets hidden); the rifle fills the PRIMARY SLOT box (`rifle.png` is a square
  picture with the rifle across 79 % of it: scaled to cover) and the worn-kit box (124 %); the foot names the selection on
  up to two lines with no ellipsis (`Grip · Stabilised Pistol Grip`); the body map's inspector no longer repeats the
  foot's Take off / Remove implant (it shows its own only while a socket is selected and the foot names that).
- **Stats**: Derived values have no meter column (a RANGE heading stood over empty cells): name and NOW; a bounded value's
  range is in its tooltip and in the side panel. Narrow headings wrap (`AUGMENTATION SLOTS 3`).
- **Larger Text**: the narrow pack column's header wraps its slots to a second line and an item's hotbar key stands at
  the cell's top left, clear of its count.
- **The weapon card**: the picture foot stands under the socket row, so a mod box's leader rises straight into the view;
  its end is the projected vertex of the model nearest the part (`CharacterPreview.TrySnapToItem`, about 4,000 sampled
  vertices of the readable meshes), else clamped into the model's bounds; the MOD SLOTS count is hidden (the boxes name
  themselves, as concept 1's do), the rarity keeps the line's right end.
- **Floor grid** stays between the box columns.
- **A pack item dropped on the Items page figure away from a box** changes nothing (as on main) and the refusal shows on
  the notice line ("Drop it on a worn-kit box to wear it."); on a box it is worn, through `DropElsewhere` as well.

Tests: `ScrollFootEndsOnAWholeRow`, `LeadersEndAtTheBodysEdge` (PackPanelTests); `CharacterSheetTests.FooterRemove…`
changed on purpose (the inspector's own Remove is absent while no socket is selected). Native:
`check_anchor_pages_native.py` asserts no cut lettering at rest on every page and after each selection, no ellipsis on
the Equipment foot, the hologram and the leaders' ends on ARMOUR & KIT, the foot's Take off, no Derived meter heading
and Diagnostics' own scroll; `check_anchor_inventory_native.py` the PACK / CARRY words, the Items figure's hologram and
leader ends, no cut lettering, and the drop on the figure away from a box. `check_draggable_ui.py` again asserts Tab →
Inventory and J → Journal (hosted on the Anchor; only the Paused modal is dragged); `check_ui_reference.py` is retired
(`maps/qa-tooling.md` section 0.8).

## 12. Map, Journal, Assistant and the first start (25 Nov 2026, task `apps`)

Built to the apps boards (`boards/apps/SPEC.md`, `RULES.md`); frames, board pairs and the record are in
`evidence/match-reference/final/a3-apps/` (README there). Where this section and the text above differ, this is current.

| File | What changed |
| --- | --- |
| `A/Scripts/Journal/JournalPanel.cs` | Tabs, list and detail on the kit; the list and the detail are ScrollViews; rows with the mission's glyph (tracked `objective` amber, active `waypoint`, complete `check` mint), title and the giver in capitals (no `TRACKED ·` prefix: the glyph, the amber edge and the chip say it); title and meta in capitals; status chip; steps with box glyphs and the current step's amber band; NOW with its marker line in amber (rich text); reward with `credits`; Track as words and a `T` key cap. A pinned mission's Track is unavailable (0.45, `pin`, no key cap) and T or a press on it is refused (amber outline for 60 ms, `CitySoundCue.Unavailable`), nothing changes; a completed mission has no Track. Ward notes: the sketch on a warm plate (captions in capitals), the stamp question as a button, its answer under a cyan rule, the evidence in `journal-notes-text` (one rich-text label: tools read it whole), the city's notes under their own head. The panel takes the height of the modal scroll view's viewport (`FitToViewport`). Also `AnchorAppKit` (lettering, heads, key caps, icons, scroll views) and `AnchorAppFrame` (a cut frame behind a control that follows idle, hover, selected, focused and refused). |
| `A/Scripts/Map/WorldMapPanel.cs` | The sheet 490 wide with its plates (source, scale with a drawn bracket bar, north, the sheet's own Pan / Zoom hints) and focus brackets; one scrolling column (`map-side`; `map-places-scroll` a plain container) with section heads, key-cap buttons (`Centre on me [C]`, `Whole sheet [F]`, stacked under Larger Text; `Show on the sheet [T]`), the place rows with their kind's glyph and the chosen place selected; labels in capitals placed by `WorldMapMath.PlaceLabels` (below) and anchored on the side that faces their mark; the chosen place's mark in a `Bracket`. |
| `A/Scripts/Map/WorldMapMath.cs` | `PlaceLabels` (SPEC 1.4: eight positions, refused off the sheet, on a kept label or plate, on another mark's disc, crossed by a trail or a ring's edge, or nearer a neighbour's mark; the chosen, YOU ARE and tracked places (97-99) take a knockout plate or a neighbour's side rather than hide; a mark under a plate gets none), `EdgePoint` (edge arrows slide clear of the plates), `Crossed`, `SegmentHitsRect`, `CircleEdgeCrossesRect`, `LabelRect`, `LabelAnchor`, `CaptionLabelSize`. `Declutter` is unchanged. |
| `A/Scripts/Map/WorldMapRenderer.cs` | For the Anchor sheet only (the field instrument and the HUD's survey disc keep their look): the survey through the boards' ramp (`Resources/Interface/Shaders/AnchorMapSurvey.shader`, blitted once into a texture; tint `#7fb4b8` without it); trails cyan dashes over a dark under-stroke; marks re-toned on dark discs (sites cyan-bright, cleared grey with a check, waystations mint, gates white, Home a `bed` on a disc), respawn ring mint, cross red, tracked amber (ring and diamond, dashed area, or edge arrow), the colonist a white arrow; edge arrows clear of `Keepout`. |
| `A/Scripts/Map/WorldMapQa.cs` | Snapshot `map.labels` (where each label went, knockout), `selectedPlace`, `surveyRamped`. |
| `A/Scripts/Slate/SlatePanel.cs` | The bar: `[Alt] + [←] [→]` (history buttons, a `lock` when there is no history), home, the address with a `search` glyph showing the caption path (`WARD ARCHIVE › SCHEMATICS › …`, `slate-path`) until it has focus, `Go [Enter]`; the page on a cut frame (focusable: it takes the keyboard after a link replaces the focused element, so Alt+arrows keep working); page HTML as kit lettering (h1 heading in capitals via `<uppercase>` so the text keeps the archive's words, h2 section heads, tables with grey heads, links as cyan `›` rows or words, no underline, notices with a `lock`); search results as rows (`slate-result-<path>`: the kind's glyph or a `lock`, title, the index section's name, the snippet; sealed in amber); no hits with a `search` glyph; the Archivist's column with `Ask [Enter]`, the status beside it, the answer on a cell backing under a cyan rule and its `See:` line as a SEE head and link rows (`slate-link-<path>`). An outside link sets the status in amber and plays the unavailable cue. |
| `A/Scripts/LatticeShell.cs` (first-start part only) | `LatticeBootView`: the overlay in the ocular language: a ring of six blocks (one a line; mint when all are lit) with a reticle, one row a line with its glyph and tone, the module lines, `[Any key] Skip`, a scrim and a vignette (textures made at runtime, alphas for linear blending), right of centre; a new line fades in and rises 8 over 200 ms, the sweep grows over 300 ms, a block lights over 140 ms (Reduced Motion: all at once). The hidden first child `lattice-boot-text` keeps the whole log as one text for tools. |
| `A/Resources/Interface/Anchor.uss` | The applications section between `BEGIN applications section` and `END applications section`. |
| Tests | `WorldMapTests` (four label and edge-arrow tests), `HomeJournalHotbarTests.JournalPanelDrawsTheAnchorBoardAndRefusesTrackingAPinnedMission`, `SlateTests.AssistantDrawsPathsSearchRowsAndSealedPages`, `LatticeFirstStartTests` (in `LatticeTerminalTests.cs`). |
| QA | `unity/tools/capture_anchor_apps_native.py`, `unity/tools/check_anchor_apps_native.py`. |

Kept: every element name tools and tests read (SPEC 1.2, 2.2, 3.2, 4.2), every key and behaviour (M, J, L, Esc, the bar,
Ctrl+arrows; the map's drag, wheel, double-click, arrows/WASD, +/-, C, T, F; the journal's arrows, T, double-click,
tabs; the Assistant's Enter, Alt+arrows, links), the map's scale on reopening, the journal footer line (CityHud's).

Not done (owners elsewhere): the journal's per-page footer line (SPEC 2.1: `CityHud.cs` writes it on every refresh);
interface sounds (`CityAudio` has no cues for them yet: only the refused press plays `Unavailable`); the map's eased
centring (SPEC 1.8, a proposal); journal icons before each evidence source (the evidence is one label tools read).
