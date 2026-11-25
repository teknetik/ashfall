# Code review of tonight's interface code (review-2, 24 November 2026, about 23:45)

Adversarial review of the uncommitted interface programme against `main`, concentrating on the three builders' work
(shot, HUD, workspace with Inventory) and the pages fix. Read-only: no file was edited and no Unity job was run.
`python3 unity/tools/compile_check.py` passes (runtime 263, Editor 225, tests 101 sources).

How the open faults were traced: source reading, the run folders under
`~/.local/state/ward-programme/ashfall-interface-20261124/native/invchk3/run/` (layout JSON and frames of the failing
steps), the Edit Mode summary `editmode-inv1.summary`, `git show main:...` for every behaviour compared with main, and,
for the pointer-capture question, the IL of this Unity's own `UnityEngine.UIElementsModule.dll` (6000.6.0f1),
disassembled with the editor's bundled `ikdasm`.

A = `unity/AthenHill/Assets/AthenHill`.

## The five open faults

| # | Fault | Cause | Owner of the fix |
| --- | --- | --- | --- |
| 1 | Items page lists four kinds after the character pages | Wrong test expectation: the rig's pack starts with three catalog kinds | inventory |
| 2 | Pack item dropped on a worn-kit box is not worn | Captured pointer events never reach the root handler `DropOnFigure` relies on | inventory (with a hook from pages) |
| 3 | Grip socket click does not select; Remove took the pistol | The sockets lie below the fold of `character-scroll`; the check clicks without scrolling and hits the footer; Remove acts on the implicit weapon-slot default | pages (layout, Remove), inventory (check) |
| 4 | Esc during a drag closes the application | Same on main: not a regression | other (GameSession), if it should change |
| 5 | Two droids' enemy bars overlap | Bars are placed independently, with no declutter | hud |

### 1. PackPanelTests.PagesOfTheAnchorBarSwitchThePackViews (inventory, major)

- **Where:** `A/Tests/Editor/PackPanelTests.cs:335`; `A/Scripts/ShopModel.cs:19`; `A/Data/CityCatalog.asset:54`, `:696`, `:798`.
- **Cause:** nothing grants items. `new ShopModel(City().items)` starts every kind at its catalog `startingQuantity`
  (ShopModel.cs:19), and three kinds start at 1: `scrap_coil` (first in catalog order), `targeting_implant_mk1` and
  `field_toolkit`. With `scrap_alloy` granted the Items page correctly lists four kinds. The assertion
  `Tiles(root) == {"inv-scrap_alloy"}` is wrong; the inventory README's guess ("a page visit outside them is the likely
  source") is wrong too: with no `Character` in the rig (`GameSession.Start` never runs) `CharacterLoadoutPanel.Refresh`
  returns at once.
- **Fix:** compare with the carried list, as main's grid test does:
  `Assert.That(Tiles(root),Is.EqualTo(InventoryView.Items(City().items,rig.pack).Select(i=>"inv-"+i.id)));` and, if
  wanted, `Does.Contain("inv-scrap_alloy")`. Correct the README line.

### 2. Dragging a pack item onto a worn-kit box (inventory, blocker)

- **Where:** `A/Scripts/PackPanel.cs:149-152` (root TrickleDown handlers), `:1393-1405` (`DropOnFigure`);
  `A/Scripts/CharacterLoadoutPanel.cs:1440` (`source.CapturePointer`), `:1419-1427` (`DragCallbacks` on the tile),
  `:1462-1488` (`DropAt`), `:151-156` (release watchdog).
- **Cause (confirmed in the engine):** once the drag passes 7 units, `MoveAt` captures the pointer on the pack tile. In
  6000.6, `EventDispatchUtilities.HandleEventAcrossPropagationPath` with `isCapturingTarget` starts the trickle-down loop
  at the capturing element only (IL_0051-IL_006b: the index becomes 0 if `trickleDownPath[0]==target`, else -1), and
  `HandleEvent_BubbleUpAllDefaultActions` runs callbacks only on the target while capturing. So the captured
  PointerUp/MouseUp never reach `#modal`'s TrickleDown handlers: PackPanel's `DropOnFigure` (and the loadout panel's own
  root `Drop`) are dead for a real drag. The tile's own `DragCallbacks` handlers run `DropAt`, which knows only
  `Target`, `HotbarDrop` and `pack-col`, and ends in "Drop onto an equipment slot, a compatible socket, or the pack."
  (`:1488`). The watchdog at `:151-156` calls `DropAt` directly too. The comment at PackPanel.cs:149-150 and APPS.md
  line 207 ("registered before ... so it runs first") rest on a dispatch this Unity does not do.
- **Fix:** handle the figure inside the drop the tile actually gets. Smallest change within PackPanel: in `Tile()`,
  register a TrickleDown `PointerUpEvent` and `MouseUpEvent` handler on the tile **before** `characterPanel.BindInventory`
  (`:680`) that calls `DropOnFigure` and stops immediate propagation when it wears the item (same element, same phase,
  registration order). To cover the watchdog too, the pages owner adds a hook to `DropAt` (for example
  `public Func<VisualElement,string,bool> DropElsewhere`, called with the picked element and the item before the final
  notice), which PackPanel sets to the `WornDrop` walk and `CharacterModel.TryEquip`. Remove the two root handlers.

### 3. The grip socket click and Remove (pages blocker/major; inventory major)

- **Where:** `invchk3/run/1080-equipment-sidearm-layout.json` and `.png`; `A/Scripts/CharacterLoadoutPanel.cs:482-523`
  (weapon page order), `:276`, `:316`, `:1331-1338`; `unity/tools/check_anchor_inventory_native.py:162`, `:181`.
- **Cause, the click:** at 1080p `character-scroll`'s viewport spans panel y 170-430 while `socket-grip` lies at y
  488-582 (`weapon-sockets` 488-794): the MOD SLOTS are below the fold, under the 332 x 150 weapon picture and the
  numbers (the frame shows no socket at all). `I.click('socket-grip')` passes no `scroll`, so `target()` accepts the
  clipped element (the snapshot says `visible`, see finding R2) and clicks its projected centre (1426, 635), which is the
  footer. The socket never gets the press. (It is not the drag binding: `Clickable.OnPointerUp` checks only `active`,
  and the capture release in `CancelDrag` takes effect after the event, so a Button that is also a drag source still
  clicks, as main's checks show.)
- **Cause, Remove:** with nothing chosen, `Refresh` makes the weapon slot the selection (`:276`) and Remove is enabled
  for it (`:316`), so `RemoveSelected` (`:1336`) unequips the pistol. Same default on main (main `:131`, `:165`), but
  the Anchor page now invites a socket click that silently misses.
- **Fix:** see P1 (layout) and P2 (Remove) and I2 (the check).

### 4. Esc during a drag (other, minor: not a regression)

- **Where:** `A/Scripts/GameSession.cs:154`, `A/Scripts/GameInput.cs:43` (both identical to main),
  `A/Scripts/CharacterLoadoutPanel.cs:144`, `unity/tools/capture_loadout_native.py:256-260` (main's own check reopens the
  pack when Esc closed it), `unity/tools/check_anchor_inventory_native.py:232`.
- **Main did the same.** `GameSession.Update` closes on `input.Cancel` with no drag guard; the loadout panel's KeyDown
  handler cancels the drag but only stops the UI event, not the Input System action. Nothing to restore.
- **If Esc should end only the drag:** in `GameSession.Update` skip `Close()` while a UI drag is live, through a delegate
  CityHud sets (it already has the test: `CityHud.cs:292-293`, pointer captured in the HUD or the Anchor panel; better a
  `pack.Dragging` query so a held button press is not swallowed). Change `check_anchor_inventory_native.py:232`, which
  asserts the close, in the same change.

### 5. Two droids' enemy bars overlap (hud, major)

- **Where:** `A/Scripts/Combat/CombatHud.cs:595-601`.
- **Cause:** each bar is placed at the droid's projected head minus a fixed (64, 44); nothing compares bars.
- **Fix:** each frame, collect the visible bars with their target rectangles (width from `layout.width`, not the 128
  constant, so Larger Text centres too), order by distance (nearest keeps its place), and move each later bar above the
  ones it overlaps (`top = other.yMin - height - gap`, as `AvoidNametags` does at `:553-565`), clamped inside `hud`.
  Place with `style.translate` (the bars carry `UsageHints.DynamicTransform`, which left/top writes do not use).

## Findings by owner

Severity: blocker (broken or plainly unlike the target), major, minor. Most damaging first within each owner.

### inventory

- **I1 (blocker) Drop on a worn-kit box never reaches `DropOnFigure`.** Fault 2 above. `A/Scripts/PackPanel.cs:149-152`.
- **I2 (major) The check clicks and drags to clipped sockets.** `unity/tools/check_anchor_inventory_native.py:162`,
  `:181` call `I.click('socket-grip')` and `I.drag(..., 'socket-grip')` with no `scroll='character-scroll'`, so a socket
  below the fold is "clicked" through the footer and the failure is reported as a product fault. Use
  `I.click('socket-grip', scroll='character-scroll')` and reach the socket before the drag (as the source is reached).
- **I3 (major) `PagesOfTheAnchorBarSwitchThePackViews` expectation.** Fault 1 above. `A/Tests/Editor/PackPanelTests.cs:335`.

### pages

- **P1 (blocker) The weapon page hides its mod sockets.** `A/Scripts/CharacterLoadoutPanel.cs:482-523`, pages section
  of `Anchor.uss`. On the fixed 870 x 563 panel the weapon column's viewport is 260 units tall; the head, the 332 x 150
  weapon slot and the numbers fill it, and MOD SLOTS start 58 units below it. Concept 2 shows the mod slots with the
  weapon; here a player must scroll to find them. Put the sockets beside the weapon picture (or the bars) and shrink
  the picture so head, picture and sockets fit the viewport at 1080p; statistics can scroll.
- **P2 (major) Remove acts on an implicit default.** `CharacterLoadoutPanel.cs:276`, `:316`, `:1331-1338`. A slot chosen
  by `Refresh` (nothing clicked) is Remove's target, so a missed socket click followed by Remove takes the weapon off.
  Keep the default for display, but enable Remove only for an explicitly chosen slot or socket on the weapon pages, or
  say what it removes on the button ("Take off Scrap Pistol", "Remove Stabilised Grip").
- **P3 (minor) A refusal stays on every page.** `CharacterLoadoutPanel.cs:242-252`, `:1341-1346`: `ShowSection` never
  clears `equipment-result`, so the failed figure drop's "Drop onto an equipment slot..." still shows on the Equipment
  page in `invchk3/run/1080-equipment-sidearm.png`. Clear `message.text` (and `rejected`) on a page change.
- **P4 (minor, also on main) Diagnostics: drag Bind onto a key never works.** `A/Scripts/LatticeShell.cs:1094`,
  `:1204-1207`, `:1369-1381`. The Bind button's Clickable captures the pointer on press, so the PointerUp goes to the
  button alone and `DropProgram` on `#modal` never runs (same engine rule as I1); `dragging` also stays set after a
  plain click. The tooltip promises the drag. Handle PointerUp on the Bind button itself (test `e.position` against
  `slotButtons`), clear `dragging` there, or drop the promise from the tooltip.
- **P5 (minor) The ARMOUR live-figure tick outlives the application.** `CharacterLoadoutPanel.cs:839` schedules
  `UpdateLiveFigure` every 33 ms on the page layout; when the pack closes the modal returns to the HUD panel (still in a
  panel, hidden by display), so the tick keeps running in play until the page is rebuilt. Pause it from
  `PackPanel.Closed` (`A/Scripts/PackPanel.cs:349-357`) or check `open`/`panel` in the tick.

### hud

- **H1 (major) The right-hand corner falloff stays over the workspace (and stays off after it closes).**
  `A/Scripts/Interface/Lattice/OcularHud.cs:596-610`. On a device change `UpdateVignette` resets `lastSun` (`:603`) but
  not `lastVignette`; the opacity `a` is unchanged, so `if(Mathf.Abs(a-lastVignette)<.002f)return;` (`:609`) returns
  before the corners are written. Opening the Anchor leaves the right corner and side band at play opacity (up to 0.75
  by day, drawn by the HUD panel over the workspace); closing it leaves them at 0 until the sun visibility moves by 0.01.
  The day clock is normally paused, so in play this persists. The HUD captures did not see it because the QA run set the
  time between play and opening. Fix: also set `lastVignette=-1` at `:603`. (The comment at `:591-593` says the falloff
  drops to a quarter with the Anchor up and `DeviceFalloff` is unused; the code zeroes the right side and keeps the left:
  make the two agree.)
- **H2 (major) Enemy bars overlap.** Fault 5 above. `A/Scripts/Combat/CombatHud.cs:595-601`.
- **H3 (minor) World marks are moved with left/top every frame.** `OcularHud.cs:263-264` (nametags) and
  `CombatHud.cs:600-601` (enemy bars) write `style.left/top` per frame on elements hinted `DynamicTransform`: each write
  is a layout change; `style.translate` moves them on the transform path the hint is for (the compass already does).

### rig

- **R1 (minor) Per-frame allocation while the arm is held.** `A/Scripts/Combat/LatticeWristVisuals.cs:816`:
  `foreach(int digit in new[]{0,2,3})` allocates every LateUpdate through `CurlFingers`; `ThumbBase()` (`:743-747`) and
  `Base()` re-scan the finger list by name each frame. Use a static readonly array and cache the thumb and finger bases
  when `CollectFingers` runs.
- **R2 (minor) The snapshot calls clipped Anchor elements visible.** `A/Scripts/NativeQa.cs:228-236`: `visible` in
  `VisitAnchor` ignores scroll clipping, which is how I2's click went to the footer. Add an `inView` (or `clipped`) field:
  the element's bounds intersected with every ancestor whose overflow is hidden (scroll viewports), and let
  `interface_qa.target()` refuse a point outside it.

### other

- **O1 (minor) Esc during a drag closes the application, as on main.** Fault 4 above; a design question, not a defect.
- **O2 (minor) Older checks lost assertions or read removed names.** `unity/tools/check_draggable_ui.py:133` dropped the
  `Tab -> Inventory` and `j -> Journal` state assertions together with the modal drag; only the drag is impossible now
  (the modal is held on the workspace), so keep the two state checks and skip only their drag. `unity/tools/check_ui_reference.py:84`
  reads `log-scroll` and `chat-footer`, which `CityHUD.uxml` no longer has (also gone: `vitals`, `xp-meter`,
  `mark0`-`mark3`); tests-contract section 0 calls that script a non-contract, so retire or update it rather than let it
  fail with a KeyError.

## Looked at and found sound

- Element names the tests and tools look up (tests-contract 2.1, PackPanel, CharacterLoadoutPanel, LatticeShell
  `lattice-*`): present; the only names gone from `CityHUD.uxml` are listed in O2.
- Inline `style.display` where tests read it (`inventory-details`, `preview-col`, `preview-fallback`, `inventory-empty`,
  `you-pistol-stats`, `.you-stat-note`, `equipment-selection`, `pack-figure`): kept.
- Changed tests against main: `PackPanelTests` replaces main's ledger-first grid test with a tiles-first one (same
  filters, search, empty text and selection-survives-format assertions; `MinimumCells` deliberately gone with the
  capacity-drawn grid); `LatticeWristVisualTests` drops the 0.65 s glance timings with the glance itself (ARCHITECTURE
  3.3) and adds raise, hold and Reduced Motion tests; `GameplayV2FixesTests`, `GateNamesTests`, `LoadoutFixTests` only add
  assertions. Nothing weakened that I could find. The new native checks have no history to compare.
- USS: every `var(--...)` used in Tokens, Kit, Ocular, Anchor, AnchorHost and StartupMenu is defined; no unsupported
  property or selector (no `gap`, `z-index`, `calc()`, `@media`); the equipment atlas restates its sampling on square boxes
  in both the inventory and pages sections.
- Shaders: the three Anchor shaders live under `Resources/Interface/Shaders`, are loaded with `Resources.Load<Shader>`
  and use no keywords, so nothing is stripped.
- Modal hosting: `AnchorSurface.Host/Unhost` put the modal back at its index, switch the document off, retarget the idle
  texture and restore `deselectOnBackgroundClick`; `AnchorController.Stow` restores the overlay camera's post-processing
  and anti-aliasing and its enabled state; the point light is disabled, not dimmed.
- HUD per-frame work: OcularHud, CombatHud, HotbarView and LatticeShell compare numbers before formatting; the Anchor
  occlusion pass allocates nothing.

## Not verified

- No frame was taken: P1's layout and H1's corner opacity are from code and the existing run JSON and frames, not new
  captures. The character pages and Diagnostics after the pages review round were not seen in a frame by me either.
- I1's fix and P4's mechanism rest on the engine IL, not on a run of the fixed code.
- Frame cost of anything here (H3, R1, P5) was not measured.
