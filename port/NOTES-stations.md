# Port notes: stations (counter, conversation and system gaps; loot, locker, bunk, Lattice Jack grid, fabricator, bench HUD, knock-down card, photo overlay), 2 December 2026

Owner: stations interface engineer. Area `stations`: staging `~/.local/state/ward-programme/unreal-slice/stations/staging/`
(owned: `UI/Stations`, `UI/AshfallDialogueWidget.*`, `UI/AshfallTradeWidget.*`, `UI/AshfallSystemWidget.*`, plus `Tests/`),
integrate with `ue_integrate.sh stations`. Tests `Ashfall.Ui.Station*` (`Tests/AshfallUiStationTests.cpp`), check
`unreal/Ashfall/Tools/qa/check_stations.py`, evidence `unreal/evidence/port/20261202/stations/` (sheets with
`make_sheets.py`). Also owns the counter steps of `check_slice_loop.py`. Pristine copies of the shared files I edit are kept
in `stations/pristine/` to re-base on; patch helpers and a private syntax check (`stations/tools/syntax.sh`, one clang,
nice 19, only for files without new UCLASSes) in `stations/tools/`.

## State / next steps (keep current)

State at 2 Dec ~20:15 (round finished): last integration run 8 (16:38), both targets green. `ue_test.sh Ashfall.Ui`
28/28; `check_stations.py` **53/53** (`game-run/stations3`, copied to `unreal/evidence/port/20261202/stations/run-stations3/`);
`check_slice_loop.py` **53/53** (`game-run/slice-st1`, second attempt; the first died at start-up, the known engine race).
Sheets: `unreal/evidence/port/20261202/stations/sheets/*.png` (16). **Staged, not integrated:** bench HUD verb card moved
to (1010, 510) as Unity (it sat under the right column); integrate with `ue_integrate.sh stations` when the lock is free.

**Counter darkening, settled (stations1):** mean luminance of the scene beside the panel (x 1300-1900, y 200-900) is
6.5 with the counter drawn and 5.7 with it hidden (`ui.hide trade`, same frame), so the counter adds no shade. The scene
itself is the dark part: the same box is 29.9 in Unity's counter frame (w4-cap-trade 1300-counter-mira-buy) and 58.4 in
R17's shop frame; the conversation frame is 6.1 against Unity's 64.6. That is the booth's lighting and exposure under
the conversation camera (look / world areas), not the interface. Frames: `sheets/counter-shade.png`.

## What is where

| Piece | File | Unity source translated |
| --- | --- | --- |
| Engine-free rules (counter search/category/bars, pack readout, notice tone, loot takes, StoreMany + IsSalvage, sector grid, video preview, photo controls, knock-down card, bench HUD model) | `UI/Stations/AshfallStationModels.*` | MerchantStock, TradeStationKit, LootPanel, StashPanel, LatticeGridPresenter + GameSession grid, GameSettings video preview, PhotoControls, BurnHud.FillDeathCard, AssemblyHud |
| Station base (frames, soft backing, tiles, pack readout, meters, world bracket, action buttons, choice rows, hints + Esc Close, notice row) | `UI/Stations/AshfallStationWidget.*` | TradeStationKit (StationButton, PackReadout, NoticeLine, HintRow, WorldBracketAnchor) |
| Loot window | `UI/Stations/AshfallLootWidget.*` | Loot/LootPanel.cs |
| Home locker | `UI/Stations/AshfallLockerWidget.*` | Home/StashPanel.cs |
| Bunk rest | `UI/Stations/AshfallRestWidget.*` | Home/RestPanel.cs |
| Lattice Jack sector grid | `UI/Stations/AshfallGridWidget.*` | Interface/Bench/LatticeGridPresenter.cs |
| Fabricator | `UI/Stations/AshfallFabricatorWidget.*` | Crafting/FabricatorPanel.cs (cut down, see mismatches) |
| Bench HUD | `UI/Stations/AshfallBenchHudWidget.*` | Assembly/AssemblyHud.cs |
| Knock-down card, photo overlay | `UI/Stations/AshfallOverlayWidgets.*` | BurnZones/BurnHud.cs (#oc-death), Camera/PhotoMode.cs + PhotoModeModel.cs |
| Manager + entry points + `ui.*` QA | `UI/Stations/AshfallStations.*` | - |
| Counter: search, MAGAZINES shelf + download, MADE tag, stat bars, pack readout, Unity categories | `UI/AshfallTradeWidget.*` | MerchantPanel.cs |
| Conversation voice progress | `UI/AshfallDialogueWidget.*` | CityHud UpdateDialogueVoice (#cv-voice-meter) |
| Settings dropdown lists, video keep-or-revert (15 s) | `UI/AshfallSystemWidget.*` | SettingsPanel.cs + GameSettings.cs |

Shared files changed (additions only): `UI/AshfallUiSubsystem.{h,cpp}` (owns a `UAshfallStations`, forwards modal,
notice, cancel, QA layout/state, input block for the grid/photo pages, HUD layouts for the station modals, `ui.*` QA
through the session's `QaCommandExtensions`), `Game/AshfallSessionSubsystem.h` (one inline hook, below). No kit file changed.

## QA commands (`ui.*`, development builds, through `UAshfallSessionSubsystem::QaCommandExtensions`)

- `ui.open {screen}`: `loot` (`items:[{id,quantity}]`, `source`; default a four-stack scrap heap), `stash`, `rest`,
  `fabricator` (`station`, `title`, `subtitle`), `grid`, `photo`, `knockdown` (`lost:[{id,quantity}]`, `returning:[id]`).
- `ui.close`; `ui.hide|ui.show {screen: trade|dialogue|hud|all}` (render opacity: for measuring what a screen does to the
  scene); `ui.grid.select {index}`; set-up only: `ui.dev.lease` (sets `home_leased`), `ui.dev.recipe {recipe}` (the bridge uses `id` for the command id) (unlocks a schematic).
- `uiSnapshot` gains `stations` (`loot`, `stash`, `rest`, `fabricator`, `grid`, `photo`, `bench`, `knockdown`: open + state)
  and every station widget in `elements` (names `loot-*`, `stash-*`, `rest-*`, `fab-*`, `node<i>`, `grid-*`,
  `photo-panel`, `kd-card`, `bench-hud`, `merchant-search`, `merchant-tab-magazines`, `merchant-detail-bar-<label>`,
  `dialogue-voice`, `popup-<row>-<i>`, `video-countdown`, `keep-video`, `revert-video`, `discard-video`).

## Hooks wanted from other areas (exact call sites)

- **Session (Game/AshfallSessionSubsystem.h, done as a 2-line inline hook in my staging):** `bool OpenStationModal(EAshfallModal)`
  for Loot and Fabricator (no opener existed). Please keep it.
- **Session (wanted, not done):** drive `FAshfallCraftTimer::Update(Core.Now(), Modal == Fabricator, Modal == None || Inventory)`
  from the session tick and call `OnStateChanged` on modal changes; today the Fabricator screen drives it while it is up and
  calls `OnStateChanged(false, true)` when it closes. Magazine purchase (`GameSession.BuyMagazine`) is done in the counter
  (`UAshfallTradeWidget::BuyMagazine`, Unity's texts and checks) and should move to the session.
- **Session date format (task 1d):** `Source/Ashfall/Game/AshfallSessionCore.cpp:1058` uses `FDateTime::ToString(TEXT("%e %b %H:%M"))`.
  `ToString` only knows `%a %A %D %d %m %y %Y %h %H %M %S %s` (Engine `Core/Private/Misc/DateTime.cpp:270-281`), so `%e` and
  `%b` print `e` and `b`. Use `ToFormattedString(TEXT("%e %b %H:%M"))` (strftime style, `DateTime.cpp:304-321`).
- **Combat:** the loot window is wired from my side: `UAshfallStations::Create` sets `FAshfallLootDrops::bLootWindow = true`
  and `FAshfallLootDrops::OpenLootWindow` (Loot/AshfallLootDrops.h) to open the window on the cache, taking through
  `AAshfallSalvageCache::Take/TakeAll`. Knock-down card: after `FAshfallExpeditionLoss::ApplyDeath(..., OutDeath)` in the
  player-combat knock-down path call
  `if (UAshfallStations* S = UAshfallStations::Get(this)) { AshfallStations::FKnockdown K; K.Lost = OutDeath.Lost; K.Returning = OutDeath.Returning; S->ShowKnockdown(K); }`
  (include `UI/Stations/AshfallStations.h`). Grid: set `UAshfallGridWidget::CombatBlock` to return the "droid engaged"
  reason (empty when none).
- **World:** the Lattice Jack console's `Interact` calls `UAshfallStations::Get(this)->OpenGrid()`; relay travel sets
  `UAshfallGridWidget::FastTravel` (terminal id -> move the player, true on success); the home door/locker/bunk actors call
  `UAshfallSessionSubsystem::OpenStash()` / `OpenRest()`; the bunk's screen box for the bracket goes to
  `UAshfallRestWidget::BunkOnScreen`; Brann's workbench (the `fabricator` dialogue action today opens the hands-on bench)
  can open the timed fabricator with `UAshfallStations::Get(this)->OpenFabricator(TEXT("station_field_fabricator"), ...)`.
- **Core/people (photo mode):** the P key -> `UAshfallStations::Get(this)->OpenPhoto()`; the fly camera, lens, depth of
  field, exposure and the colonist's visibility read `UAshfallPhotoWidget::ApplyCamera` (called with the controls on every
  change); F12 capture through `UAshfallPhotoWidget::Capture`. Without them the overlay pauses the game, changes the
  time of day and the HUD, and says capture is not ported.
- **Benches:** the bench HUD reads `UAshfallBenchSubsystem::OpenBench()` and binds `FAshfallAssemblySession::OnLine` for
  Brann's captions; the pin (K) and pack-it-in (Backspace) keys stay with the bench actor, the HUD only shows them.

## Decisions

- Station screens are separate `UAshfallStationWidget`s at z 22 (grid 24, photo 28; bench HUD 4, knock-down card 6),
  shown from the session modal; the grid and photo are stations pages (not session modals yet) that block input through
  the UI subsystem's `ApplyInputBlock`.
- The bench HUD is display only (hit-test invisible) so the bench actor keeps every key and click.
- Loot window: a click takes the stack, Ctrl-click or Enter takes one, R takes all (Unity LootPanel.Click); focus selects.
- Fabricator Esc: first stops a running craft (nothing used), then closes; leaving the modal stops the craft (timer rule).

## Known mismatches against Unity (to check on the sheets)

Seen on the stations3 sheets:
- Type is smaller than the w4 Unity frames on every station (kit scale 10-23 vs the larger w4 lettering); same open question as the interface notes.
- Counter: no IN PACK tag shown for 0 carried (correct); Unity's "Not enough carrying capacity" reason does not appear because the port has no carry-capacity refusal at the counter.
- Fabricator: right column is SCHEMATIC facts, not Unity's weapon STATS (NOW / WITH MOD / CHANGE) table; no Fit to weapon action.
- Grid: no "Your position in Athen Hill is unchanged." line after a link; arcs are thinner than Unity's segment arcs.
- Bench HUD: no first-use AT THE BENCH legend card; Brann's caption only when the bench raises a line; verb card text is the port's wording.
- Loot/locker: no Lock/pinned-progress row, no "Known uses" line in the item card; the locker shows 25 pack cells (Unity 40).
- Photo: no Unity reference frame exists; overlay only (no fly camera).
- Settings: dropdown list and keep-or-revert match Unity's behaviour; Unity draws a lock and RESET VIDEO, the port has DISCARD / APPLY VIDEO.
- The scene behind the stations is the world agents' (stations opened by QA in the street, not at their world objects).
