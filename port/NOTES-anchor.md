# Port notes: Anchor wrist workspace and the completed ocular HUD, 2 December 2026

Owner: anchor interface engineer. Area `anchor`: `unreal/Ashfall/Source/Ashfall/UI/Anchor/`, `UI/AshfallHudWidget.{h,cpp}`,
`Tests/AshfallAnchorTests.cpp`, `Tools/qa/check_anchor.py`, evidence `unreal/evidence/port/20261202/anchor/`. Staging
`~/.local/state/ward-programme/unreal-slice/anchor/staging/` (`.owned` lists `UI/Anchor`, the two HUD files).
Shared files touched (small, additive): `UI/AshfallUiSubsystem.{h,cpp}` (create the Anchor screen, route Inventory /
Journal / Map to it, Device HUD layout, notices into the Anchor while it is open, QA layout).

## State / next steps (keep current)

State at 3 Dec 2026 (`port6`).

- **Wave 6 First-Person Wrist Rig, Tilted 3D Projection & Hologram Figure (green & cooked in `port6`):**
  - Added `/Game/Ashfall/Ported/Anchor/SM_AnchorDevice.uasset` import (`ui_assets.py` -> `ue_pass.sh ui anchor2`, `0` errors) and `+DirectoriesToAlwaysCook=(Path="/Game/Ashfall/Ported/Anchor")` in `Config/DefaultGame.ini`.
  - Added `UI/Anchor/AshfallAnchorWristRig.{h,cpp}` attaching forearm sleeve, contoured glove, `SM_AnchorDevice`, emissive cyan emitter strip, and emitter point light to `AAshfallCharacter::GetFollowCamera()` with smooth raise/lower blend and live `ProjectEmitterToViewport(...)`.
  - Updated `UI/Anchor/AshfallAnchorWidget.{h,cpp}` (`ApplyModal`/`NativeDestruct` wrist toggle, canted `FWidgetTransform` `-1.6°` tilt & `-2.2, 1.4` shear, live emitter-anchored multi-band beam + converging rays in `PaintBeam`, holographic scanlines in `PaintFrame`, QA fields `wristVisible`, `wristRaise`, `deviceMeshLoaded`, `panelTiltDeg`, `hologramFigure`) and `UI/Anchor/AshfallAnchorCharacterApps.cpp` (layered hologram pedestal, emitter cone rays, scanline ribs, live worn gear highlights).
  - Integrated via `ue_integrate.sh anchor` (exit 0). Tests: `Ashfall.Ui` **35/35 PASS** (including `FirstPersonWristRigAndImportedMesh`). Packaged QA: `port6-anchor` **67/67 PASS** (`rc=0`, visually verified in `native/port6-anchor/a01-inventory.png`).

Earlier state at 3 Dec 2026 04:21:

- **In the tree, green:** all nine Anchor apps, Device HUD blocks, backpack column, Drop, `EAshfallModal::Lattice/Slate`,
  primer guidance keys, map discovery + `map` save section, the two `port3-anchor` (60/66) fixes (`NativeOnPreviewKeyDown`
  for `Ctrl+Left/Right` on Map; `UAshfallSessionSubsystem::CloseModal()` handling `Lattice`/`Slate`), **and** the `x1.12`
  `FontPx` scale revert across the 5 non-device Anchor files (`AshfallAnchorApp.cpp`, `AshfallAnchorCharacterApps.cpp`,
  `AshfallAnchorInventoryApp.cpp`, `AshfallAnchorJournalApp.cpp`, `AshfallAnchorWidget.cpp` — 69 sizes restored to base
  integers `10..24`, matching `AshfallAnchorDeviceApps.cpp`).
  Staging == tree (shared `Game/AshfallSessionSubsystem.cpp` parked in `anchor/integrated-shared/`).
- **Tests:** `Ashfall.Ui` **34/34 PASS** (`anchor-type-tests`).
- **Last native check:** `check_anchor.py` **66/66 PASS** (`rc=0`) on `anchor-fix2`
  (`unreal/evidence/slice/20261201/game-run/anchor-fix2/`); Anchor sheets regenerated under
  `unreal/evidence/port/20261202/anchor/sheets/`.
- **Type size confirmation against fresh R17 capture (`anchor-r17-apps`):**
  Captured R17 Anchor frames (`interface/unity-ref/anchor-r17-apps/run/1300-journal.png`, `1300-assistant-page.png`,
  `1300-map-berms.png`; `1300-journal-layout.json` confirms 10 pt labels/tabs, 12 pt body/footer, 15 pt header, 16 pt H1).
  Rendered 1080p pixel cap heights on Journal:
  - Title (`WARDEN'S PRIMER` vs `A RECEIVER UNLISTED`): R17 **12 px**, `anchor-fix1` (with `x1.12`) 16 px -> `anchor-fix2` **13 px** (within 1 px).
  - Subtitle: R17 **9 px**, `anchor-fix1` 10 px -> `anchor-fix2` **9 px** (exact).
  - Section label (`BRIEFING`): R17 **7 px**, `anchor-fix1` 9 px -> `anchor-fix2` **8 px** (within 1 px).
  - Body text: R17 **11 px**, `anchor-fix2` **10–11 px** (within 1 px).

Next steps (Wave 4):
1. Re-run `check_anchor.py` on the cooked `port4` package once packaged.
2. When the first-person arm wave lands, mount the Anchor UMG tree on the tilted wrist quad and beam socket (see section below).

## What is built

| File | What |
| --- | --- |
| `UI/Anchor/AshfallAnchorRules.*` | Pure rules translated from Unity (AnchorApps, AnchorInventoryLayout, InventoryView, AnatomyLayout simplified, OcularCompass, CommsRules, OcularMissionText, OcularHud.SplitPrompt) |
| `UI/Anchor/AshfallAnchorCells.*` | `SAshfallAnchorCells` / `UAshfallAnchorCells`: an interactive field of drawn cells (grid, strip, boxes, rows) with drag and drop, one scroll region with a 3 px track, keyboard focus by position, QA bounds per cell |
| `UI/Anchor/AshfallAnchorApp.*` | `UAshfallAnchorApp`, the base every app derives from (refresh, hints, focus, QA, item pictures, section/meter/item-box drawing) |
| `UI/Anchor/AshfallAnchorWidget.*` | The shell: panel, beam, header, bar, notice line, body, footer, keys, cues, play-time keys (Tab, J, hotbar 7-0), QA commands and snapshot |
| `UI/Anchor/AshfallAnchorInventoryApp.*` | Inventory |
| `UI/Anchor/AshfallAnchorCharacterApps.*` | Equipment (PRIMARY / SECONDARY / ARMOUR & KIT), Implants, Stats |
| `UI/Anchor/AshfallAnchorJournalApp.*` | Journal (MISSIONS, WARD NOTES) |
| `UI/AshfallHudWidget.*` | HUD gaps (below) |

## Anchor workspace: how to add an app

All nine apps exist now. A tenth (or a replacement) plugs into the shell without touching it:

1. Subclass `UAshfallAnchorApp` (`UI/Anchor/AshfallAnchorApp.h`). Build the tree in `NativeOnInitialized` on the body's
   838 x 402 units (`BodyW`, `BodyH`; the panel is 870 x 563 and the body starts at 16, 118). Use the kit
   (`port/NOTES-interface.md`) and, for anything a player clicks, drags or arrows through, a `UAshfallAnchorCells`
   (full example `AshfallAnchorInventoryApp.cpp`; a list with one scroll region `AshfallAnchorDeviceApps.cpp` Craft:
   `PaintBack`, `PaintCell`, `OnSelect`, `OnActivate`, `OnKey`, `ScrollRect` / `ScrollContent`, cells with
   `bScrolls`). Small buttons: `Chip(label, fn, qaName)`. Text that wraps: a `UTextBlock` with `SetWrapTextAt` (the
   Slate reader stacks them in a `UVerticalBox`). Text input: a `UEditableText` (Slate search); the shell ignores the
   one-letter device keys while an editable text has keyboard focus.
2. Override what you need: `Refresh()` (on show and on every session change), `TickApp(dt)` (cheap checks),
   `AppendHints(Out)` (footer hints; the shell adds Ctrl ← → Application and Close, and drops hints by RULES 1.3
   class), `FocusContent()`, `AppendCellsQa` / `AppendStateQa` (QA), `HandleQa(verb, args, err)` for
   `ui.anchor.<verb>`. A free-form view (the Map) overrides the widget's own mouse and key handlers.
3. Register it in the `if (!Reg.Contains(...)) Reg.Add(...)` list at the top of `UAshfallAnchorWidget::NativeOnInitialized`
   (or `UAshfallAnchorWidget::RegisterApp` before the UI subsystem creates its screens).
4. Its session window: `UAshfallAnchorWidget::ModalOf(app)`. Pack pages (Inventory .. Craft) use `EAshfallModal::Inventory`;
   Journal, Map, Diagnostics (`Lattice`) and Assistant (`Slate`) have their own modal, personal window and play key
   (J, M, F1, L in `BindPlayInput`). A new modal needs `EAshfallModal`, `TogglePersonalWindow`'s personal list
   (session), `ModalOf`, `Usable`, `ApplyModal` and the Device HUD layout case in `UAshfallUiSubsystem::ApplyModal`.
5. QA: `ui.anchor.open {app: "craft"}` opens any entry by id, label or element name; the snapshot's `anchor` block
   (also in `ui-layout.json`) carries `open`, `app`, `usable`, `hints`, `notice` and your `state`.

Pitfalls: the build has `-Werror -Wshadow` and every widget has a member `Slot` (UWidget) and `Padding`, so no locals
by those names; `using FHint = FAshfallAnchorHint`; a `UAshfallAnchorCells` must be constructed and added to a panel
before `Get()` is configured; raise `C.Layer` after every frame fill.

## Device apps: data and rendering

- **Craft** reads the crafting model: every recipe by group, known first, sealed ones greyed with a lock and their
  `LockedHint`; parts as have / need with the locker share (`Available`, `FromReserve`: pack first, then the home
  locker), tools (`ToolState`), `UnmetRequirement`, `CanCraft` at the recipe's own station, and where it is made
  (Brann's workbench, Torr's armour bench, the fabrication bench; "built by hand" when the recipe has an assembly
  job). P or PIN sets the single pin (`SetPinnedRecipe`); a sealed schematic is refused.
- **Map**: `port/tools/make_world_map.py` writes `port/data/world_map.json` from Unity `WorldMapData.cs` (city and
  Berms places, sites at their QA landmarks with Unity's names, radius 55, home, gate respawn, waystation) and the two
  survey layers' world rectangles. The importer's `ui` step (`Content/Python/ashfall/ui_assets.py copy_anchor_data`)
  copies that json and Unity's two survey PNGs (`Art/WorldMap/WorldMap_{berms,city}.png`) to
  `Content/Ashfall/Data/Json/UI/Map/`; the game loads the PNGs at runtime with `FImageUtils::ImportFileAsTexture2D`
  (no texture assets, so nothing to cook; the folder must be staged as non-UFS data for a packaged build, like the
  other `Data/Json` folders). Discovery (`FAshfallWorldMap`) is ticked from the HUD every 0.5 s: sites within 55 m,
  the depot only from the primer's Depot step, the waystation by its check-in flag, the depot once the primer is done
  (Unity `Implied`), a "… marked on your map · M" notice. The knock-down cross comes from the combat area's `Downed`
  event at the last sampled position. Saved as Unity's MapState (`discovered`, `downed`, `downedX`, `downedZ`) in the
  `map` save section; a save loaded before the section registered is applied from its passthrough.
  Layout as Unity's check-map frame: survey pane at left (survey chip, N, scale bar, places, sites, Home once
  leased, green respawn ring, red cross, tracked diamond, the player arrow), YOU ARE / TRACKED / IF YOU GO DOWN /
  PLACES at right. Wheel or + / - zooms, drag or arrows pan, C centres.
- **Diagnostics** reads the Lattice model: NCU used / total, sensor mode (DEGRADED / SURVEY / TACTICAL) and range,
  every module and program from `port/data/lattice_catalog.json` with ONLINE / INSTALLED / NOT INSTALLED, its tier,
  NCU cost, description, status and chip; INSTALL and LOAD / UNLOAD call `TryInstall` / `TrySetEnabled`.
- **Assistant / Field Slate (L)**: `FAshfallSlateArchive` (engine-free, tested) reads the Ward Archive Unity's
  `wiki/build_wiki.py` generated (`Resources/Slate/index.json` and 136 `pages/*.html`, copied by the same importer
  step to `Data/Json/UI/Slate/`). Pages are parsed into blocks (h1, h2, p, lede, foot, notice, li, hr) and links;
  each block is a kit `UTextBlock` in a vertical box (h1 caps 21, h2 cyan caps 14, body 15, lede dimmer, foot 12
  grey, notices amber); links, Back and search hits are drawn cells in the left column. Gates: `recipe:` the crafting
  model knows it, `npc:` spoken to, `terminal:` unlocked, `scan:` / `signal:` the Lattice discovery; a sealed page
  says "No schematic on file." with its hint. Search ranks titles, then keywords, then the body (Unity scoring); the
  offline Archivist answers with the best page's summary and "See:" up to four titles. No online help.

## The first-person arm wave: what the Anchor needs from it

The panel is drawn flat in screen space until then. To project it as Unity does, the arm wave must provide:

- **Camera**: the first-person view camera (or a component on it) the Anchor can query for its transform and FOV
  each frame while the Anchor is open, with the view held still (look locked) as Unity's `AnchorView` does; the 1080p
  reference puts the panel at x 885-1775, y 87-658 (SHOT-v2) with about 9 degrees of yaw towards the player.
- **Arm pose**: a raise / lower of the left forearm across the bottom-right of the view (Unity `AnchorArmPose`: about
  0.35 s each way, cut under Reduced Motion), with events or a 0..1 progress value the Anchor can drive its unfold
  from, and the right hand free (the pointer is the mouse).
- **Panel quad**: a socket on the left wrist device (`anchor_panel`) whose transform places a 870 x 563-unit quad
  (draw size 1292 x 837 px, 1.485 px per unit) above the forearm, facing the camera; the Anchor will host its UMG
  tree on a `UWidgetComponent` there (or render-target + quad) and needs hit-testing through it for the pointer.
- **Beam anchor**: a second socket at the device's light edge (`anchor_beam`) for the beam's origin; the beam ends on
  the quad's bottom edge. Today it rises from below the frame to the panel's bottom-left cut.

## Deviations from Unity (honest list)

- **Not a world-space projection.** Unity renders the 870 x 563 panel to a texture on a quad above the raised left
  forearm (six shaders, a first-person arm pose, pointer ray-cast). The port draws the same panel in screen space at
  the place the quad stands at 1080p (SHOT-v2: x 885-1775, y 87-658), flat (no 9-degree yaw), with the backing
  (#102832 at 0.86), edge glow, cut corners, an unfold (0.22 s, cut under Reduced Motion) and an app-switch pulse. The
  beam rises from below the frame to the panel's bottom-left cut, because the player has no first-person arm rig or
  wrist socket in the port (Player area). Interface Scale does not apply (RULES 6), Larger Text does.
- Inventory: no search field (no text input in the kit yet), no list view toggle, no turning 3D item view or hologram
  colonist (the kit's vitals-figure outline stands for the body; leaders end on parts measured on that figure), no
  drag off the figure. **Use** is a card action for consumables (Unity had none; it calls the core's UseItem) and
  **Drop** is not offered (no session API to drop an item; see Hooks).
- Equipment weapon pages show the numbers, bars, mod slots and fitting from the pack, not Unity's turning weapon view.
- Character pages have no backpack column beside the body map (Unity shows the pack grid there); the body is the kit's
  vitals-figure outline, not the cyan hologram colonist; slot boxes are 120 x 52 (Unity 92 x 60).
- Seen on the sheets and not yet fixed: under Larger Text the backpack header's item count runs into the PACK weight;
  the stats meters read value / 100 so skills show nearly empty tracks; the weapon block, drawn-weapon hotbar state and
  the primer's world mark were not exercised (no weapon or primer guidance in the city loop); the HUD's minimap does
  not exist in Unity's play HUD either (Minimap is a Diagnostics capability), so none was built.

## Hooks wanted from other areas

- Player (people area): Tab, J, 7, 8, 9, 0 are bound by the Anchor's own mapping context in play (`IMC_Anchor`,
  priority 2, pushed input component). If the controller later maps those keys, remove them from
  `UAshfallAnchorWidget::BindPlayInput`. 1-6 in play go to the session through the combat area's `OnNumberKeyPressed`
  binding (not duplicated here).
- Session: a drop / discard call for the pack (`UAshfallSessionSubsystem::DropItem(id, n)`), and `EAshfallModal`
  values for Diagnostics and Assistant (above).
- Combat: an ammunition count for the weapon block's tag (`UAshfallPlayerCombat::ActiveAmmoCount()`; Unity
  `CombatHud.AmmoTag`). The weapon block reads `IsArmed`, `ActiveSlot`, `GetNano`, `Stats().NanoMax/NanoPerShot`,
  `Automatic` today.
- World (map): the world map's places for the place under the compass (today a table of city landmarks within reach,
  else THE WARD / OUTER BERMS) and the field orders' guidance points (today the journal's target keys resolve to NPCs,
  people and QA landmarks of the same name).
- Weather: the status block still shows CALM / QUIET; read the weather subsystem's front state when it is exposed.
