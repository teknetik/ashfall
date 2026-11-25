# station-windows: every window and overlay that is not a personal app

Read-only map of the current code, 24 Nov 2026, worktree `ashfall-interface` (HEAD `bca667dff`).
`A` = `unity/AthenHill/Assets/AthenHill`. Every `file:line` below is relative to the repository root with `A` expanded as given.
Nothing was run (no Unity, no tests); every statement comes from reading source, UXML, USS, the saved scene YAML and the test sources.

Contents

1. Where the brief is wrong or incomplete
2. The shared host: one modal, one state machine
3. Inventory of windows and overlays
4. Classification
5. What each needs from a shared component library
6. Dialogue in detail
7. Lattice Jack sector overlay, field Lattice Terminals, mission terminals
8. The bench (Assembly) overlays
9. Tests and native QA that pin this
10. Extension points worth building on
11. Hazards
12. Open questions
13. What must not break

---

## 1. Where the brief is wrong or incomplete

| Brief says | What the code says |
| --- | --- |
| "the mission terminals" are a window to map | They have no interface and no script. `A/Prefabs/MissionTerminal.prefab` contains zero `m_Script` entries: a Meshy visual plus one `BoxCollider` (built by `A/Editor/ImportMissionTerminal.cs:25-110`). The three scene instances are named `Mission Terminal 01..03`. Nothing opens from them. The only code trace is the fallback notice text "Move closer to a colonist or terminal." (`A/Scripts/GameSession.cs:185`). |
| `PartsShopPanel.cs`, `SalvageSalePanel.cs` are windows | Both are dead UI. Neither is constructed anywhere, and the elements they query (`parts-list`, `salvage-list`, `salvage-empty`) are not in `A/UI/CityHUD.uxml`. Only the static `SalvageSalePanel.Sellable` is still called, by `A/Tests/Editor/ShopSellTests.cs:36,38`. Buy parts and Sell salvage are now modes of `MerchantPanel` (`A/Scripts/MerchantPanel.cs:241-249`). Their `.trade-row`/`.part-row`/`.salvage-row` rules in `A/UI/CityHUD.uss:136,620-636` are orphans. |
| `A/UI/MerchantPanel.uss` styles the counter | It is loaded second and almost entirely overridden by `A/UI/LatticeTerminal.uss:164-234,302-303`, which is loaded fourth (`A/UI/CityHUD.uxml:3-7`). Effective merchant size is 860 x 440 px, not the 1280 px in `MerchantPanel.uss:2`. |
| `Berms/FieldDataSlate.cs`, `Berms/FreightPresentation.cs`, `BurnZones/BurnClaim.cs`, `Combat/RangeResetStation.cs`, `Combat/LatticeTerminal.cs` are windows | None builds any UI. All of them talk through `GameSession.Notify` (the notice banner) and `GameSession.Radio` (the radio panel), and change world objects (lights, emission, prompts). |
| `BurnZones/BurnInspect.cs` is a window | It is pure state (target, progress, card text). `A/Scripts/BurnZones/BurnHud.cs` draws it: reticle bar, inspection card, hazard tags. |
| `BenchTutor` "with its .uss" | Correct: `A/Scripts/Assembly/Tutor/BenchTutor.uss`. Note the bench's own sheet is elsewhere: `A/Data/Assembly/AssemblyHud.uss` (not in scope list, but `AssemblyHud` cannot be understood without it). |
| LATTICE = ocular HUD, ANCHOR = wrist device | The code already uses "Lattice" for four different things: the fast-travel network (Lattice Jack, `CityState.Grid`), the field relays (`LatticeTerminal`), the personal-app shell and device model (`CityState.Lattice`, `LatticeShell`, `LatticeModel`, title "Processor" at `A/Scripts/CityHud.cs:425`), and the wrist pose (`LatticeWristVisuals`, started at `A/Scripts/CityHud.cs:430`). The brief's ANCHOR is what the code calls Lattice. Player-facing strings in my scope that say Lattice: `GameSession.cs:177,183,235,502,536-564`, `LatticeTerminal.cs:17,58-72,257,276,314-315`, `CityHud.cs:388`. |

---

## 2. The shared host: one modal, one state machine

Every window in this map except the bench overlays, the burn-zone overlays and the notice/radio/caption strips is a child panel of one element, `#modal`, inside `#shade` (`A/UI/CityHUD.uxml:46-186`). There is no window manager and no stack: exactly one `CityState` is current and exactly one panel is shown.

### 2.1 State machine

`enum CityState { Boot,Play,Dialogue,Shop,Grid,Paused,Inventory,Journal,Credits,Error,Settings,MainMenu,Fabricator,Stash,Rest,Map,Assembly,Loot,Slate,Lattice,LatticeBoot }` (`A/Scripts/GameSession.cs:13`). Values are appended over time; `Assembly`, `Loot`, `Slate`, `Lattice`, `LatticeBoot` are the newest. Personal apps are `Lattice, Inventory, Journal, Map, Slate` (`GameSession.cs:716-718`). Everything else that is not `Play` is in this map or is SYSTEM.

`SetState` (`GameSession.cs:806`) is the single choke point and does all of this on every change:

| Effect | Rule |
| --- | --- |
| Voice | Leaving `Dialogue` for any other state stops the NPC voice (`ActiveNpc.StopSpeaking()`). |
| Gameplay input map | `input.SetGameplay(state==Play)`. Off means the cursor is unlocked and visible (`A/Scripts/GameInput.cs:85,70-79`). |
| Player | `player.Blocked = state!=Play`; `player.Talking = state==Dialogue`. |
| Time | `Time.timeScale = 0` only for `MainMenu`, `Paused`, `Settings`. **All station windows, dialogue, trade, loot, locker, bunk and the Lattice Jack run with the world live.** |
| Audio | `AudioListener.pause` only in `Paused`. |
| Refresh | `Changed` fires; `CityHud.Refresh` redraws (`A/Scripts/CityHud.cs:166,326`). |

Entry points (all refuse unless `State==Play`, except where noted):

| State | Entry | Source |
| --- | --- | --- |
| Dialogue | `Interact()` with an NPC in range | `GameSession.cs:178-182` |
| Shop | Dialogue choice with `action=="shop"` (from Dialogue only) | `GameSession.cs:203` |
| Fabricator | `OpenFabricator(station)` from a `CraftingStationMarker`, or dialogue choice `action=="fabricator"` | `GameSession.cs:769-773`, `210-217`; `A/Scripts/Crafting/CraftingStationMarker.cs:17-23` |
| Assembly | `OpenAssembly(station,recipeId)` from Play, Fabricator or Dialogue | `GameSession.cs:777-781` |
| Grid | `Interact()` near `latticePoint` | `GameSession.cs:183` |
| Stash | `OpenStash(home)`, leased home only | `GameSession.cs:387-392` |
| Rest | `OpenRest(home)`, leased home only | `GameSession.cs:393-398` |
| Loot | `OpenLoot(cache)` | `GameSession.cs:413-417` |

`Open(CityState)` explicitly refuses `Fabricator` and `Assembly` (`GameSession.cs:784`): only a nearby station may open them.

Exit: `Close()` (`GameSession.cs:788`) is the only way out of all of them. It clears `DetailItemId, ActiveStationId, ActiveStation, ActiveAssemblyRecipe, ActiveHome, ActiveLoot`, stops the NPC voice, clears `talking` and `ActiveNpc`, zeroes `GridProgress`, and goes to `Play`. Esc reaches it through the UI action map's `Cancel` (`GameSession.cs:154`, `GameInput.cs:43`, binding `<Keyboard>/escape` at `A/Data/Controls.inputactions:724`). The `#close` button and `#resume` bind to it (`CityHud.cs:110`). There is no "back": closing the counter does not return to the conversation, it returns to play.

Interaction priority for E (`GameSession.cs:177-186`): nearest talkable NPC, then the Lattice Jack, then the Ring Gate area (offline notice), then the nearest `WorldInteractable` (`A/Scripts/Combat/WorldInteractable.cs:18-28`: highest `priority`, then nearest within its own `range`). The prompt string is `GameSession.Prompt` (`GameSession.cs:177`) and is drawn in the `#interaction` button (`CityHud.cs:484`), which is also clickable (`CityHud.cs:132`).

Personal-app hotkeys (Tab, J, M, L, F1, Ctrl+arrows) are ignored in every state in this map: `HandleDeviceShortcut` returns false unless `State==Play` or a personal app (`GameSession.cs:733`).

### 2.2 Shared chrome

`#modal` children, in order (`CityHUD.uxml:47-185`; `LatticeShell` inserts a rail at index 0 and appends a dock, `A/Scripts/LatticeShell.cs:50-58`, shown only for personal apps via `.lattice-personal`, `LatticeShell.cs:288-294`):

| Element | Role | Set by |
| --- | --- | --- |
| `.modal-heading` = `.modal-emblem.diamond` + `#modal-title.title` + `#close` Button | title bar | title: `CityHud.cs:365-426`; close text `"Close · Esc"` (`CityHud.cs:362`) |
| `#modal-subtitle.muted` | one line under the title | same block |
| `#settings-panel` | SYSTEM | not in this map |
| `#modal-scroll` ScrollView | hosts every panel as a sibling: `dialogue-panel, shop-panel, fabricator-panel, inventory-panel, grid-panel, pause-panel, text-panel, journal-panel, stash-panel, loot-panel, rest-panel` | visibility by state: `CityHud.cs:355-356`; scroll reset on every state change `CityHud.cs:438` |
| `#modal-notice.feedback` | the notice text while a window is open | `CityHud.cs:340,358` |
| `.modal-footer` = `#modal-footer-left` ("WARD  /  TIR") + `#modal-footer-right` (key line) | key hints | `CityHud.cs:363-364` and per-state overrides |

Shared classes actually used by the windows in this map:

| Class / id | Defined | Used by |
| --- | --- | --- |
| `.panel` (frame; now a flat 1 px rail border) | `CityHUD.uss:6`, overridden `LatticeTerminal.uss:27-33` | `#modal`, notice, radio, burn cards, loot toast |
| `.tech-panel` | `CityHUD.uss:151`, `LatticeTerminal.uss:75-78` | item details pane (`ItemDetailsView.Build`, `A/Scripts/ItemDetailsView.cs:45`) |
| `.title`, `.muted`, `.small`, `.body-copy` | `CityHUD.uss:7-9,131`, `LatticeTerminal.uss:41-42` | all |
| `Button` base, `:focus`, `.selected`, `.active-tab` | `LatticeTerminal.uss:45-70` | all |
| `.inventory-tile`, `.inventory-tile-icon/-name/-qty`, `.tile-rare`, `.tile-uncommon`, `.tile-lock*` | pack sheet; locks `CityHUD.uss:894-899`; list look `LatticeTerminal.uss:325-333` | locker and loot (`StashPanel.TransferTile`, `A/Scripts/Home/StashPanel.cs:202-213`) |
| `.inventory-details`, `.details-*`, `.item-details*`, `.item-facts*`, `.item-fact*` | `CityHUD.uss:911-935`, `LatticeTerminal.uss:262-265,343-350` | locker, loot tooltip, merchant facts table |
| `.stash-*` | `CityHUD.uss:790-797,908-925`, `LatticeTerminal.uss:258-260,325-333` | locker and loot |
| `.merchant-*` | `MerchantPanel.uss`, `LatticeTerminal.uss:164-234` | counter |
| `.fab-*`, `.have-short/.have-ok`, `.recipe-pin*` | `CityHUD.uss:645-693,973-975`, `LatticeTerminal.uss:266-277` | fabricator; `.recipe-pin-row` also in merchant and loot |
| `.movable-window`, `.window-drag-grip`, `.window-dragging`, `.no-window-drag`, `.ctrl-click-control` | `A/Scripts/HudWindowLayout.cs:18-21,35,40,140`; `CityHUD.uss:118-119` | `#modal` is a movable window (`CityHud.cs:73`) |
| Root classes `compact`, `small-window`, `lattice-large-text`, `startup-settings`, `assembly-open` | `CityHud.cs:323-324,330,339`; `AssemblyHud.cs:122` | responsive rules everywhere |

### 2.3 Size rules

`PanelSettings` scales with screen size against 1920 x 1080, match 0.5 (`A/UI/CityPanel.asset:21-29`), so every px below is a reference pixel. `compact` is set when the root is under 1780 px wide; `small-window` when the screen is under 1500 x 900 (`CityHud.cs:323-324`). `lattice-large-text` follows Settings › Interface text (`CityHud.cs:330`).

`CityHud.Refresh` sets one or more size classes on `#modal` per state (`CityHud.cs:345-350`). Effective values after the later sheet wins:

| Window | Modal class | Effective width x height | small-window | Source |
| --- | --- | --- | --- | --- |
| default (Dialogue centred, Grid, Rest) | none | 860 px, max-height 88 %, scroll max 620 | 860 | `CityHUD.uss:124,130` |
| Dialogue lower third | `#shade.dialogue-lower-third` | 860 px, max-width 94 %, max-height 42 %, scroll max 250, 14 px above the bottom edge | 1130 | `LatticeTerminal.uss:130-131,150`; `CityHUD.uss:820` |
| Shop | `wide-modal merchant-modal` | 860 x 440, max-height 91 % | 1050 x 575 | `LatticeTerminal.uss:165,217,302-303` |
| Fabricator | `wide-modal` | 1120, max-width 96 %, scroll max 690 | 1280 | `LatticeTerminal.uss:237,290`; `CityHUD.uss:640-641` |
| Stash | `wide-modal transfer-modal` | 1120, scroll max 700; columns 370 px high, details 254 px | 1310 | `LatticeTerminal.uss:238,258-260,291`; `CityHUD.uss:905` |
| Loot | `loot-modal` | 540, max-width 92 %; grid scroll 120-300 px; tooltip 270 | 710 | `LatticeTerminal.uss:239,293,335`; `CityHUD.uss:939-941` |

`#shade` covers the screen with `rgba(4,10,7,0.36)` (`LatticeTerminal.uss:34`) and centres the modal (`CityHUD.uss:123`). It is shown for every non-play state except `MainMenu`, `Assembly` and `LatticeBoot` (`CityHud.cs:340`).

### 2.4 Dragging

`#modal` is registered once with `HudWindowLayout` under the id `modal` (`CityHud.cs:73`). The player can drag it by any non-control area, or Ctrl-drag from a control; the offset is saved in PlayerPrefs under `AthenHill.HudLayout.v1.modal` (`HudWindowLayout.cs:26,95-100,184-196`; `QA.` infix under `--athen-qa`, line 28). One saved placement serves every window that uses the modal. The lower-third dialogue suspends it with `windowLayout.Hold(modal,true)` (`CityHud.cs:522`). Pause › "Reset UI positions" clears it (`CityHud.cs:143`).

### 2.5 Focus and keyboard

- `#hud` is disabled while any modal state is open, except at the bench (`CityHud.cs:336`); every HUD element is made unfocusable (`CityHud.cs:193-198`).
- Tab / Shift+Tab cycle only inside `#modal` (`CityHud.cs:200-211`, `214-225`; stops from `A/Scripts/UiNavigation.cs:55-71`).
- Default focus on opening (`CityHud.cs:439-466`): Dialogue `choice0`; Shop `merchant.Opened()`; Stash `stashPanel.Opened()`; Loot `lootPanel.Opened()`; Rest `restPanel.Opened()`; Fabricator `fabricator.Opened()`; Grid and anything else `#close`.
- `EnsureModalFocus` runs after every refresh while modal and moves focus to a usable neighbour, else `#close` (`CityHud.cs:237-257`); in Fabricator it asks `fabricator.ActionFocus` (`CityHud.cs:244`).
- Arrow keys arrive as `NavigationMoveEvent`; lists consume them once with `UiNavigation.Consume` (`UiNavigation.cs:41-45`).
- Pointer-over-UI test for the wheel and fire: any `Button`, `ScrollView` or `.movable-window` under the pointer (`CityHud.cs:292-300`).

### 2.6 Messages that every station uses instead of a window

| Channel | API | Element | Timing | Notes |
| --- | --- | --- | --- | --- |
| Notice | `Notify(text,speaker)` `GameSession.cs:807` | `#notice` in play, `#modal-notice` in a window (`CityHud.cs:340,358`) | 2.5 s + 0.25 s per word, clamped 4-10 s; unscaled time (`GameSession.cs:169,807`) | One at a time; a new one replaces the old. Also logged. 460 px wide (`LatticeTerminal.uss:124`). |
| Radio | `Radio(text,speaker,gap,tag,urgent)` `GameSession.cs:810` | `#radio` under the compass (`CityHud.cs:341-343`) | queue; `RadioQueue.Timing` 2.5 s + 0.3 s per word, 5-24 s (`A/Scripts/RadioQueue.cs:12-19`); counts down only in `Play` (`GameSession.cs:170`) | Notice drops below it (`CityHud.cs:268-273`). |
| Log | `Record` / `AddLog` `GameSession.cs:812-813` | `#log` in `#chat` | last 16 lines | Every dialogue line and choice lands here. |
| Bark caption | `BarkCaptionView.Show(who,text)` `A/Scripts/Npc/BarkCaptionView.cs:33` | `#bark-caption` (`CityHUD.uxml:28`, `CityHUD.uss:802-807`) | owner decides | Used by NPC barks, Brann at the bench (`BenchVoice`), and the tutor. Never logged. |
| Loot / XP toast | `CraftingSession.Collected` → `CombatHud.ShowPickup` | `.loot-toast` (`A/Scripts/Combat/CombatHud.cs:133-141,395-403`) | `toastSeconds` 4.5 | Fed by `CraftingSession.Collect/Take` (`A/Scripts/Crafting/CraftingSession.cs:290,304`). |
| Sound | `Cue(CitySoundCue)` `GameSession.cs:76` | none | | Only four cues exist: `Trade, Unavailable, LatticeOpen, LatticeLink` (`A/Scripts/CityAudio.cs:5`). |

---

## 3. Inventory of windows and overlays

Legend. Host: M = panel inside the shared `#modal`; O = own absolutely-positioned overlay on the HUD root; N = no UI of its own (notice/radio/world only). World: all rows run with `timeScale` 1 unless stated.

| # | Window / overlay | Owner | Host | State | How it is built | Opens | Closes | Input it captures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Dialogue | `CityHud` (no panel class) | M `#dialogue-panel` | `Dialogue` | Authored UXML (`CityHUD.uxml:53`), text set in `CityHud.cs:373-378` | E on an NPC (`GameSession.cs:182`) | Esc, `#close`, a `close` choice; `shop`/`fabricator` choices move to another window | Cursor free; Tab cycles, Enter/click on `choice0-3`. No number keys. |
| 2 | Merchant counter | `MerchantPanel` (`A/Scripts/MerchantPanel.cs:37`) | M `#shop-panel` | `Shop` | Built in code into the cleared `#shop-panel` (`MerchantPanel.cs:57-96`); height pinned to the scroll viewport (`A/Scripts/LatticePanelLayout.cs:10-28`) | Dialogue choice `shop` only | Esc, `#close` → Play | Search TextField; ↑/↓ in the ledger (`MerchantPanel.cs:256-261`); Tab; click; Tab in the search field is rerouted (`MerchantPanel.cs:250-255`) |
| 3 | Fabricator (timer bench window) | `FabricatorPanel` (`A/Scripts/Crafting/FabricatorPanel.cs:17`) | M `#fabricator-panel` | `Fabricator` | Authored three-column UXML (`CityHUD.uxml:55-89`); rows, slots, stat table and three extra buttons (`fab-pin`, `fabricator-overhaul`, `fabricator-build`) added in code (`FabricatorPanel.cs:50-61,69-114`) | E at a `CraftingStationMarker` when no hands-on job is due; dialogue `fabricator` choice | Esc, `#close`; "Build by hand" leaves for the bench (`FabricatorPanel.cs:175`) | ↑/↓/→ in the schematic list (`FabricatorPanel.cs:159-170`), roving tab stop, Tab, Enter |
| 4 | Bench (hands-on job) | `AssemblySession` + `AssemblyHud` (`A/Scripts/Assembly/AssemblyHud.cs:10`) | O `#assembly-hud` | `Assembly` | Built in code per sitting on the CityHud document root (`A/Scripts/Assembly/AssemblySession.cs:209-215`), own sheet `A/Data/Assembly/AssemblyHud.uss` | E at a station with a job due (`A/Scripts/Crafting/AssemblyHost.cs:148-160`), "Build by hand", dialogue `fabricator` choice | Esc steps back with the job kept; hold Backspace (or hold the on-screen control) abandons | Own `Bench` action map (`GameInput.cs:25`); cursor free; bench camera; K toggles the recipe pin (`AssemblySession.cs:124`, read from `Keyboard.current`) |
| 5 | Bench tutor prompt and note | `BenchTutor` (`A/Scripts/Assembly/Tutor/BenchTutor.cs:19`) | O `#bench-tutor-prompt`, `#bench-tutor-note` | `Assembly` (Brann's station only) | Built in code on the CityHud root (`BenchTutor.cs:325-336,390-400`), sheet `BenchTutor.uss` | First hand-made job of a recipe, Settings "Brann's guidance" on | Follows the job | None (all `PickingMode.Ignore`); reads the Bench `Hint` action (`BenchTutor.cs:134-138`) |
| 6 | Bench look | `BenchLook` (`A/Scripts/BenchLook/BenchLook.cs:26`) | N | follows `AssemblySession.State` | No UI. Materials, wipe masks, lamps | Bench opens | Bench closes | None |
| 7 | Home locker | `StashPanel` (`A/Scripts/Home/StashPanel.cs:14`) | M `#stash-panel` | `Stash` | Built in code: two tile columns + `ItemDetailsView` + selection line + six action buttons (`StashPanel.cs:28-56`) | E at the locker (`A/Scripts/Home/WardHome.cs:37`) | Esc, `#close` | Click, Shift-click, Ctrl-click, double-click, right-click, Enter, Shift+Enter, L (`StashPanel.cs:183-194`) |
| 8 | Loot pop-up | `LootPanel` (`A/Scripts/Loot/LootPanel.cs:19`) | M `#loot-panel` + floating tooltip reparented to the HUD root | `Loot` | Built in code (`LootPanel.cs:37-62`) | E on a `SalvageCache` (`A/Scripts/Loot/SalvageCache.cs:84-90`); end of a heap search (`CraftingSession.cs:265-271`) | Esc, `#close`, emptied cache, expired cache, **any damage taken** (`LootPanel.cs:80-83`), "Inventory · I" | Click, Ctrl-click, right-click, Enter, L on tiles; polled every frame: R, I, gamepad north and west (`LootPanel.cs:84-87`) |
| 9 | Bunk | `RestPanel` (`A/Scripts/Home/RestPanel.cs:7`) | M `#rest-panel` | `Rest` | Built in code: one text label + three buttons (`RestPanel.cs:14-23`) | E at the bunk (`WardHome.cs:38`) | A choice (rests, saves, closes: `GameSession.cs:438-454`), Esc, `#close` | Buttons only |
| 10 | Lattice Jack sector overlay | `CityHud` (no panel class) | M `#grid-panel` | `Grid` | Authored UXML (`CityHUD.uxml:174`): status label, `#tunnel` with four rings, `ProgressBar`, three node buttons, selection label | E within 3.15 m of `latticePoint` (`GameSession.cs:174,183`) | Esc, `#close`; a terminal fast travel closes it (`GameSession.cs:529`) | Buttons only |
| 11 | Field Lattice Terminal | `LatticeTerminal` (`A/Scripts/Combat/LatticeTerminal.cs:135`) | N | stays `Play` | No UI. Prompt text, status lights, emission | E | n/a | E only; a second E within 6 s travels (`LatticeTerminal.cs:153,265-278`) |
| 12 | Range reset station | `RangeResetStation` (`A/Scripts/Combat/RangeResetStation.cs:5`) | N | `Play` | No UI | E | n/a | E |
| 13 | Field data slate | `FieldDataSlate` (`A/Scripts/Berms/FieldDataSlate.cs:185`) | N | `Play` | No UI. The whole body goes out as one notice (`FieldDataSlate.cs:234-236`) | E | n/a | E |
| 14 | Freight points and presentation | `FreightPoint` (`A/Scripts/Berms/FreightPoint.cs:10`), `FreightPresentation` (`A/Scripts/Berms/FreightPresentation.cs:6`) | N | `Play` | No UI. Notices, prompts, world objects, a generated ping (`FreightPresentation.cs:26-33`) | E, or walking near the worker (`FreightPresentation.cs:86-92`) | n/a | E |
| 15 | Burn inspect (scan) | `BurnInspect` state (`A/Scripts/BurnZones/BurnInspect.cs:7`), drawn by `BurnHud` | O `.burn-reticle`, `.burn-card`, `.burn-tag` | `Play`, in the Berms | Built in code under `#hud` (`A/Scripts/BurnZones/BurnHud.cs:49-76`) | Hold Z (`Inspect`, `Controls.inputactions:664`) on a hazard or salvage for `expedition.rules.inspectSeconds` (0.7 s when there is no expedition) (`BurnInspect.cs:49-61`) | Card stays 7 s (`BurnInspect.cs:65`); tags stay for the run | Held key only |
| 16 | Burn claim warning | `BurnClaim` (`A/Scripts/BurnZones/BurnClaim.cs:7`) | N | `Play` | No UI. Urgent radio line + notice (`BurnClaim.cs:46,61`) | Proximity | n/a | None |
| 17 | Burn-zone status, departure card, work bar, death card | `BurnHud` | O `.burn-status`, `#burn-departure`, `.burn-work`, `.burn-death` | `Play` | Built in code (`BurnHud.cs:57-75`) | Outside Ward / near the gate / working salvage / after a death | Timers and position | None |
| 18 | Notice banner | `GameSession.Notify` | O `#notice` / `#modal-notice` | any | Authored | any caller | timer | None |
| 19 | Radio panel | `RadioQueue` | O `#radio` | shown when started | Authored | `Radio()` | queue timer | None |
| 20 | Bark caption strip | `BarkCaptionView` | O `#bark-caption` | Play, and the bench | Authored, or built if missing (`BarkCaptionView.cs:16-24`) | owners | owners | None |
| 21 | Interaction prompt | `CityHud` | O `#interaction` Button | Play | Authored (`CityHUD.uxml:29`) | `Prompt` non-empty | prompt empty | Click = E (`CityHud.cs:132`) |
| 22 | Loot/XP toast, heap search bar | `CombatHud` | O `.loot-toast`, `.search-progress` | Play | Built in code (`CombatHud.cs:133-140`) | pickups, kills, searching | timer | None |
| 23 | Mission terminals | none | none | none | Prop only | never | n/a | None |

Rows 18-22 are LATTICE-HUD territory and are listed only because every station in this map depends on them.

Other world interactables outside the scope list that follow the same no-window pattern (checked by counting `Notify`/`Radio`/UI use, not read in full): `Loot/SalvageNode.cs` (hold-search → `SearchHeap` → loot window), `Berms/LockedSalvageCache.cs`, `Berms/SurveyCairn.cs`, `Berms/BermsActivities.cs`, `Berms/FreightLoadingJob.cs`, `BurnZones/BurnSalvage.cs`, `BurnZones/BurnPiece.cs`, `BurnZones/BurnZone.cs` (Warden post), `Combat/CheckpointNotice.cs`, `Combat/BermsTutorial.cs` (arms locker), `Home/HomeDoor.cs`, `PackDrop.cs`. None of them creates a `VisualElement`.

The saved scene's interaction prompts (from `A/Scenes/AthenHill.unity`, `prompt:` fields) confirm the roster: four crafting stations (`station_field_fabricator` x2 with titles "Field fabricator" and "Salvage workbench", `station_armour_bench` "Armour bench", `station_fabrication_bench` "Fabrication bench"), six field data slates, two Warden posts, three survey cairns, one Lattice Terminal, the range reset, the arms locker, the checkpoint briefing, three locked crates, 23 burn "Inspect the ..." nodes.

### 3.1 Per-window notes

**Merchant counter** (`MerchantPanel.cs`)

- Layout: toolbar (BUY, SELL, MAGAZINES tabs, balance) / two columns: browser (search, six filter chips, ledger header, scroll of rows, empty label, count, "Details / trade") and detail (back button, scroll with rarity, name, art, description, pinned-recipe row with Lock, facts, effects; checkout with price, balance after, primary trade button, "Sell stack", reason) / capacity line (`MerchantPanel.cs:59-96`).
- Rows are rebuilt only when a signature string changes (`MerchantPanel.cs:118-138`); focus is restored by element name. Selection is a roving tab stop (`tabIndex` 0 / -1, lines 101, 139); a test asserts it (`A/Tests/Editor/MerchantPanelTests.cs:53-54`).
- Row names are `merchant-item-<itemId>`; filter chips `merchant-filter-<lowercase>`; tabs `merchant-tab-buy|sell|magazines`.
- The one trade button routes to four session verbs (`MerchantPanel.cs:241-248`): `BuyMagazine`, `SellSalvage(id,1)`, `Trade(id,false)`, `BuyPart`, `Trade(id,true)`. "Sell stack" is `SellSalvage(id,quantity)` (line 249). All of them require `State==Shop` (`GameSession.cs:222,249,261,275`).
- Vendor identity comes from `session.ActiveNpc`, which survives the Dialogue → Shop change (`GameSession.cs:114-115`). The panel resets its mode when vendor or shop title changes (`MerchantPanel.cs:105-106`).
- Small-window mode hides the detail column and swaps with `.merchant-inspecting` (`MerchantPanel.cs:230-240`, `LatticeTerminal.uss:216,227-231`).
- Title and subtitle come from `ShopProfile.title/subtitle` (`CityHud.cs:381-382`, `A/Scripts/NpcDefinition.cs:15`).
- While the counter is open the NPC still has `talking==true` (it is cleared only in `Close`), so the talk animation and the turn to face the player continue (`A/Scripts/NpcAgent.cs:69,75`); the conversation camera blends out because its `Wanted` needs `State==Dialogue` (`A/Scripts/Camera/ConversationCamera.cs:83`).

**Fabricator** (`FabricatorPanel.cs`, `CraftingSession.cs`)

- Three columns: grouped schematic list / selected schematic (title, Pin recipe, description plus conditions, input rows with have/need and optional Lock buttons, actions, progress, reason) / weapon slots and a NOW / WITH MOD / CHANGE stat table.
- Row state text is one of Pinned, Working, On the bench, Locked, Fitted, By hand, Ready, xN (`FabricatorPanel.cs:252`).
- Actions call `CraftingSession.Craft/Fit/Remove/Overhaul/CancelCraft/OpenAssembly` (`FabricatorPanel.cs:175-212`), all of which require `State==Fabricator` (`CraftingSession.cs:197-199`).
- Timed job: one at a time; the window must stay open. Leaving the state cancels it with nothing used (`CraftingSession.cs:62-66,78`); **damage cancels it** (`CraftingSession.cs:67`). Progress is polled every 100 ms by a UI scheduler (`FabricatorPanel.cs:66,193-205`); reduced motion steps the bar in tenths (line 201).
- A schematic with a hands-on job never shows Fabricate: only "Build by hand" / "Back to the bench" (`FabricatorPanel.cs:322-330`).
- Title and subtitle are the station's (`CityHud.cs:366-371`); notices are signed with the station title (`CraftingSession.cs:196`).

**Home locker** (`StashPanel.cs`)

- Tiles are `stash-pack-<id>` and `stash-locker-<id>` (`StashPanel.cs:64,182`). Buttons: `stash-store-one`, `stash-store-all`, `stash-take-one`, `stash-take-all`, `stash-store-every`, `stash-store-salvage` (lines 48-55).
- Single moves go through `GameSession.MoveStash` (needs `State==Stash`, `GameSession.cs:419-435`). "Store all" and "Store all salvage" call `session.Stash.Store` directly and do not check the state (`StashPanel.cs:101-132`); tests call them without a window (`A/Tests/Editor/PlaytestUiTests.cs:91`).
- The details pane follows the pointer, then the selection (`StashPanel.cs:161-175`).
- `StashPanel.TransferTile` and `StashPanel.KeyboardSubmit` are public statics reused by `LootPanel` (`LootPanel.cs:227,239`).
- In the active sheet the "grid" is a single-column ledger of 25 px rows (`LatticeTerminal.uss:325-333`), not tiles.

**Loot pop-up** (`LootPanel.cs`)

- Shows only the cache. The pack side (`inPack`) is vestigial: `Fill` is only ever called with `inPack=false` (`LootPanel.cs:168`).
- Plain click takes the whole stack; Ctrl-click one; Enter one, Shift+Enter the stack; gamepad submit one (`LootPanel.cs:144-150,234-239`).
- `Opened()` moves the tooltip element out of the panel to the top-level child of the visual tree so the scroll view does not clip it (`LootPanel.cs:71-73`).
- `Tick()` is called from `CityHud.LateUpdate` (`CityHud.cs:480`) and polls `Keyboard.current` and `Gamepad.current` directly.
- `LootPanel.QuickLoot` (env `ATHEN_QUICK_LOOT=1` or bridge `dev.ui.quickLoot`) bypasses the window entirely (`LootPanel.cs:21-23`, `SalvageCache.cs:87`, `CraftingSession.cs:265`).
- The doc comment says T takes all; the code and the footer say R (`LootPanel.cs:24,76,85`).

**Bunk** (`RestPanel.cs`): `rest-morning` (06:30), `rest-evening` (18:30), `rest-short`. `GameSession.Rest` sets the clock, charges food and water for the hours slept, restores health and nano, sets `home_rested`, clears `LastTerminalId`, closes, teleports to the wake point, notifies and fires `HomeChanged` (autosave) (`GameSession.cs:438-454`).

**Field data slate**: the notice is `"Data slate logged: <title> (<author>). <body> [Warden cipher NNN logged]"` (`FieldDataSlate.cs:234-236`). Bodies run 40-60 words, so the notice is capped at 10 s in a 460 px strip. Progress is stored as story flags `slate:<id>` and `cipher:<code>` (`FieldDataSlate.cs:42-46,169-179`).

**Burn inspect**: target chosen by angle off the crosshair with a line-of-sight test (`BurnInspect.cs:67-111`). Public read state for a renderer: `HazardTarget, SalvageTarget, HasTarget, Progress, Holding, CardTitle, CardState, CardRead, CardUntil, Inspections, Known` (`BurnInspect.cs:14-25`). `BurnHud` draws: a 260 px bar under the crosshair, a 540 px card low centre, 80 px world-anchored tags for known hazards within 18 m (`BurnHud.cs:122-136,179-199`).

---

## 4. Classification

| Class | Members | Why |
| --- | --- | --- |
| Conversation | Dialogue (1) | A person; eye contact and the conversation camera matter. |
| Merchant counter | Merchant counter (2), including its BUY / SELL / MAGAZINES modes | Always entered from a conversation with the trader; the trader stays `ActiveNpc`. |
| Physical station, bench or terminal | Fabricator (3), Bench (4) with tutor (5) and look (6), Bunk (9), Lattice Jack (10), Field Lattice Terminal (11), Range reset (12) | Bound to a world object the player stands at (`ActiveStation`, `ActiveHome`, `latticePoint`, a `WorldInteractable`). |
| Container | Home locker (7), Loot pop-up (8) | Two-sided or one-sided item transfer against the pack. |
| Document / reading | Field data slate (13), freight page, sketch, lane and worker reads (14), Warden posts, checkpoint briefing | Text that today is pushed through the 10-second notice. No reader exists. |
| Ocular (belongs to the LATTICE HUD, not to a station) | Burn inspect (15), burn status / work / death / departure cards (17), notice (18), radio (19), bark captions (20), interaction prompt (21), toasts and search bar (22), claim warning (16) | Drawn in the player's view during play, no world object owns the picture. |
| No interface | Mission terminals (23), `BenchLook` (6), `FreightPresentation` | Props and world presentation. |

---

## 5. What each needs from a shared component library

Columns are component kinds; a cell says what the current window uses, so a replacement can be checked against it.

| Window | Lists | Grids / tiles | Inspector | Tabs / chips | Buttons | Progress | Toasts / lines |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dialogue | up to 4 response rows (`MaxChoices`, `GameSession.cs:82`) | no | no | no | response buttons, Close | no | modal notice (gifts, schematics learned, lease refusal) |
| Merchant | ledger rows: icon, name, optional meta line, carried count, unit price; roving selection; ↑/↓; empty state; "n of m" count | no | two-column inspector: rarity/category line, name, art, description, key-value facts, sectioned facts table (`ItemFacts.Render`), "vs equipped" comparison lines, price, balance-after, reason line (ok / rejected) | 3 mode tabs (one conditional), 6 filter chips with disabled state, search field | primary (trade), secondary (Sell stack, Lock), small-window Back / Details | no | modal notice for every trade; capacity line |
| Fabricator | grouped list with headings, per-row state badge, locked / ready / fitted / working / selected styling; roving tab stop | slot cards (weapon sockets) | recipe detail: title, pin, description, condition lines, input rows with have/need colouring and inline Lock buttons; stat comparison table (now / with / change, better / worse) | no | Fabricate, Fit, Remove, Overhaul, Build by hand, Pin, Cancel; each with enabled state and tooltip | timed bar with remaining time, Cancel beside it | reason line (blocked / fitted); modal notice |
| Bench (AssemblyHud) | key legend rows | no | no | no | hold-to-confirm (abandon) with fill; pin button; bit button | gauge with an acceptance band; hold fill | stage line, action line, cue line with tone (good / warn / wrong), target ring with label, caption band |
| Bench tutor | no | no | no | no | no | no | prompt card with MOUSE / KEYS chips placed beside a screen rect (`BenchTutorPrompt.Place`), unlabelled note |
| Home locker | two ledgers with headings carrying capacity | tiles with icon, name, quantity, rarity class, lock mark | shared `ItemDetailsView` that follows hover then selection | no | six actions with dynamic labels ("Store stack · 12") | no | selection line; modal notice |
| Loot | one ledger | same tiles | `ItemDetailsView` as a tooltip anchored beside a tile | no | Take 1, Take stack, Take all, Inventory, Lock | no | carry line, result line, pinned-recipe progress, modal notice |
| Bunk | no | no | no | no | three choices | no | body text |
| Lattice Jack | destination buttons, two-line (name + description) | no | no | no | node buttons, Close | determinate bar, plus the four-ring tunnel animation | status and selection lines; notice |
| Field terminal, range, slates, freight | no | no | **needs a document reader** (title, author, location, body, cipher) | no | **needs a confirm / two-step control** (terminal: save then travel) | no | notice, radio |
| Burn inspect | no | no | scan card (title, state, read) | no | no | hold bar at the reticle | world-anchored tags |

Cross-cutting pieces every replacement needs, with the current implementation to copy behaviour from:

| Piece | Current implementation |
| --- | --- |
| Item tile with lock mark | `StashPanel.TransferTile` (`StashPanel.cs:202-213`), `ItemLockMark` (`ItemDetailsView.cs:111-128`) |
| Item inspector | `ItemDetailsView.Build / ShowItem / ShowText` (`ItemDetailsView.cs:42-97`) |
| Facts table | `ItemFacts.For / Render / AnyUnmet`, sections `SLOT, STATS, CARRIES, REQUIRES, ITEM` (`A/Scripts/ItemFacts.cs:26,51-52,133,136`). `ItemFacts.Use(session,crafting)` is a static registration every panel repeats (`MerchantPanel.cs:56`, `StashPanel.cs:30`, `LootPanel.cs:39`). |
| Pinned-recipe progress + lock toggle | `RecipePinView.Progress / UpdateLock` (`A/Scripts/Crafting/RecipePinView.cs:7-24`), used by merchant, loot and fabricator |
| Keyboard list and grid stepping | `UiNavigation.ListStep, GridStep, Columns, Cycle, TabStops, KeepFocusVisible, Consume` (`UiNavigation.cs`) |
| Fill a scroll viewport | `LatticePanelLayout.FillModalViewport` (`LatticePanelLayout.cs:10`) |
| Movable window + hold | `HudWindowLayout.Add / Hold / Held / Reset` (`HudWindowLayout.cs:32,56,60,47`) |
| Caption strip | `BarkCaptionView.Bind` (`BarkCaptionView.cs:13`) |
| Text for reasons and names | `CraftingText.*` (used throughout `FabricatorPanel` and `CraftingSession`), `MerchantPanel.FriendlyReason` (`MerchantPanel.cs:225`) |

---

## 6. Dialogue in detail

### 6.1 Data

`A/Scripts/NpcDefinition.cs:8-11,43-54`:

- `NpcDefinition { id, displayName, role, entries[], nodes[], shop, firstVisitGift, firstVisitGiftCount }`.
- `DialogueNode { id, title, text, voice (AudioClip), choices[] }`.
- `DialogueChoice { id, label, next, action, requires, setFlag }`. `action` is one of `""` (go to `next`), `close`, `shop`, `fabricator`, `lease_home`. Asset counts over the 12 `A/Data/npc_*.asset` files: 83 empty, 80 close, 31 shop, 14 fabricator, 1 lease_home.
- `DialogueEntry { node, requires }`: the first entry whose condition holds picks the opening node, else `greeting` (`A/Scripts/QuestConditions.cs:115-120`).
- Conditions are `QuestConditions` expressions: `primer, pistol, order:ID, stage:NAME, reported, freeplay, flag:ID, carry:ITEM, recipe:ID, bench, handmade:ID, errand:ID[:stage]`, comma = and, `!` = not (`QuestConditions.cs:36-96`).
- Voice coverage in the assets: 81 of 91 nodes have a `voice` clip (Brann 23/24, Linn 11/12, Mira 3/3, Nadje 4/4, Oren 3/5, Ossa 10/10, Pell 5/8, Rell 2/2, Tamsin 7/7, Torr 11/11, Vex 2/2, freight Daro 0/3). ElevenLabs is on hold, so unvoiced nodes stay text-only.

### 6.2 Flow

```
E in Play, NPC in range and talkable
  GameSession.Interact()                                  GameSession.cs:178-182
    Device.Discover("npc:<id>")
    ActiveNpc = n; dialogueNode = StartNode(n.definition) QuestConditions.cs:115
    n.talking = true                                       NpcAgent.cs:30
    first city-visit conversation → FirstVisitGift         GameSession.cs:189-196
    SetState(Dialogue)                                     GameSession.cs:806
    AddLog(name, node.text)
    SpeakDialogue()                                        GameSession.cs:795-804
       model.Identify("<npc>:<node>") → schematic notice
       model.Gift("<npc>:<node>")     → flag + notice
       SpeakNode() → NpcAgent.Speak(node, Settings, CityAudio.steps)
    Talked(n)  → FieldOrders.OnTalked (reports, hand-overs), WardSaveGame (autosave), BarkDirector (hold greeting)

Choice i (button choice<i>)                               CityHud.cs:144 → GameSession.Choose  :197-219
    AddLog("You", label); SetFlag(setFlag)
    "shop"       → SetState(Shop)            (ActiveNpc kept)
    "close"      → Close()
    "lease_home" → LeaseHome(); on success go to next node, speak; on refusal stay on the node
    "fabricator" (and npc.workbench) → stop voice, clear talking and ActiveNpc,
                   then CraftingSession.UseStation(bench) (bench job) else SetState(Fabricator)
    otherwise    → dialogueNode = next; AddLog; SpeakDialogue(); Changed
```

Facts an implementer must keep:

- `GameSession.Dialogue` resolves the node with `nodes.First(x=>x.id==dialogueNode)` (`GameSession.cs:81`): a `next` that names a missing node throws.
- `Choices` is filtered by condition and cut at `MaxChoices = 4` (`GameSession.cs:82-84`, `QuestConditions.cs:122-127`). The index passed to `Choose` is an index into the filtered list, not into the authored list. Pell's `greeting` node has five authored choices (`A/Data/npc_pell.asset`, three of them conditional).
- There is no line-by-line paging, no typewriter and no auto-advance: one node is one block of text and one voice clip, shown until a choice is made.
- Every node shown and every choice taken is appended to the 16-line event log.
- A `fabricator` choice on an NPC without a `workbench` falls through to the "go to next" branch (`GameSession.cs:210,218`).

### 6.3 Voice

`NpcAgent.Speak` (`NpcAgent.cs:35-56`): stops the previous clip; returns silently when the node has no clip; otherwise lazily creates a child "Dialogue voice" `AudioSource` at 1.55 m with `spatialBlend 0.7`, linear rolloff 1.5-14 m, priority 80, routed to the mixer group of `CityAudio.steps`, volume `voiceGain (0.8) x Settings.Sound.effects`. Volume follows a settings change live (`GameSession.cs:39`). The clip is stopped when the state leaves `Dialogue` (`GameSession.cs:806`), on `Close` (`:788`) and before a `fabricator` hand-off (`:213`). Nothing waits for the clip to end and nothing is driven by its length.

### 6.4 The NPC and the player

- NPC: `talking` runs the talk clip and, with `faceSpeaker`, turns the body toward the player and back afterwards (`NpcAgent.cs:69-89`; reduced motion snaps). A walking resident holds its place while `talking` (`A/Scripts/AmbientWalker.cs:58`).
- Player: `player.Talking` is set in `SetState`; the conversation camera sets `PlayerMotor.TalkYaw` so the colonist faces the NPC in third person (`ConversationCamera.cs:93-98`).
- Camera: `ConversationCamera.Compose` eases over 0.6 s to an over-the-shoulder shot with depth of field, falling back to the player's eye line when the shoulder shot is blocked; in first person only depth of field is applied (`ConversationCamera.cs:86-118,146-163`). It is wanted only while `State==Dialogue && ActiveNpc && !photo mode` and when both `ConversationCamera.Enabled` (Settings › Conversation camera, `A/Scripts/GameSettings.cs:38,172`) and the serialized `framingEnabled` are on (`ConversationCamera.cs:83`).

### 6.5 The two layouts

`DialogueLayout { None, Centred, LowerThird }` and the pure rule `DialogueLayoutRule.Choose` (`A/Scripts/HudPresentation.cs:7,27-33`):

| Condition | Layout |
| --- | --- |
| dialogue not open | None |
| camera off (setting, component, photo mode) or a fixed review view | Centred |
| camera engaged | LowerThird if it is framing (third person, shoulder or eye line), else Centred (first person) |
| camera not engaged yet | LowerThird for the first 0.25 s (`Grace`) unless already in first person, then Centred |

`CityHud.UpdateDialogueLayout` evaluates it in `Refresh` and every `LateUpdate` (`CityHud.cs:372,485,511-524`) and, on a change, toggles the class `dialogue-lower-third` on `#shade`, holds or releases the modal's drag offset, and rewrites the heading. `CityHud.Layout` is public (`CityHud.cs:57`).

The two layouts are the same elements restyled; nothing is rebuilt.

| Aspect | Centred | Lower third |
| --- | --- | --- |
| Shade | dim `rgba(4,10,7,0.36)` (`LatticeTerminal.uss:34`) | transparent, modal pushed to the bottom with 14 px margin (`CityHUD.uss:813`, `LatticeTerminal.uss:130`) |
| Modal | 860 px, max-height 88 % (`CityHUD.uss:124`) | 860 px, max 94 % wide, max-height 42 %, padding 8/12 (`LatticeTerminal.uss:131`); small-window 1130 (`:150`) |
| Name plate | `#modal-title` = display name; `#modal-subtitle` = node title (`CityHud.cs:530`) | `#modal-title` = NAME IN CAPITALS, 15 px; `#modal-subtitle` = "role · topic", with the topic dropped when it repeats the role (`CityHud.cs:531-532`, `HudPresentation.cs:37-43`, `LatticeTerminal.uss:134,136`) |
| Body | `#dialogue-line` over `#dialogue-responses`, stacked | row: line on the left (flex), responses on the right at 37 % with a left rule (`CityHUD.uss:821-824`, `LatticeTerminal.uss:137-142`) |
| Line text | `#dialogue-text.body-copy`, 16 px (`LatticeTerminal.uss:128`); 22 px small-window, 24 px large text (`:148,161`) | same |
| Responses | `choice0..3` Buttons, min-height 25 px, left-aligned (`CityHUD.uss:134`, `LatticeTerminal.uss:129`) | min-height 24 px (`LatticeTerminal.uss:143`); 32 px small-window (`:149`) |
| "YOUR RESPONSE" heading | exists in UXML, hidden in both layouts (`LatticeTerminal.uss:144`) | same |
| Scroll | `#modal-scroll` max 620 px | max 250 px (`CityHUD.uss:820`) |
| Footer | shown | hidden (`CityHUD.uss:827`) |
| Close button | "Close · Esc" | same, smaller (`LatticeTerminal.uss:135`) |
| Dragging | allowed, saved | held at the authored place (`CityHud.cs:522`) |
| Rest of the HUD | panels stay (but `#hud` is disabled) | every HUD panel fades out: `AdaptiveHudModel.Target` returns 0 for all six panels while `lowerThird` (`HudPresentation.cs:112`, `CityHud.cs:586`) |

In both layouts nametags are hidden (they need `State==Play`, `CityHud.cs:496`), the interaction prompt is hidden (`Prompt` is empty outside play), and `#notice` is replaced by `#modal-notice`.

Responses: only as many buttons as there are filtered choices are displayed (`CityHud.cs:376-377`); focus starts on `choice0` (`CityHud.cs:461`); Tab / Shift+Tab cycle; Enter or click chooses. No number-key shortcuts exist. There is no "continue" affordance because there is nothing to continue: a node with a single `close` choice is how a line ends.

### 6.6 Entry and exit points

| Point | Where |
| --- | --- |
| Enter | `GameSession.Interact` (`GameSession.cs:182`); the `#interaction` button calls the same (`CityHud.cs:132`) |
| Who can be talked to | `session.npcs` within `interactionRange` 2.4 m, plus `NpcAgent.CanBeTalkedTo` line-of-sight when `talkNeedsSight` (`GameSession.cs:173`, `NpcAgent.cs:16-29`) |
| Advance | `GameSession.Choose(i)` (`GameSession.cs:197`) |
| Leave to the counter | `action=="shop"` → `Shop` |
| Leave to a bench | `action=="fabricator"` → `Assembly` or `Fabricator` |
| Leave to play | `action=="close"`, Esc, `#close` → `Close()` |
| Events out | `Talked` (`GameSession.cs:88`), `FlagSet` (`:112`), `Changed`, `SoundRequested`, `Traded` (lease) |
| QA state | `CityHud.Qa()` → `dialogueLayout, shadeDimmed, modalHeld, conversationCamera...` (`CityHud.cs:605-624`) |

---

## 7. Lattice Jack sector overlay, field Lattice Terminals, mission terminals

**Lattice Jack (CityState.Grid).** One physical Jack: the Meshy ring's console; `latticePoint` and `latticeRange` 3.15 m (`GameSession.cs:46-47,174`).

- Opening sets `GridProgress=0`, clears `selectedDestination`, logs "Signal acquired. Opening the sector lattice." and plays `LatticeOpen` (`GameSession.cs:183`).
- `GridProgress` rises to 1 over `catalog.transitionSeconds` = 1.25 s using scaled `deltaTime`, firing `Changed` every frame (`GameSession.cs:168`; `A/Data/CityCatalog.asset:2449`).
- While below 1 and reduced motion is off, `CityHud.LateUpdate` shows `#tunnel` and animates four `.tunnel-ring` elements by percent size and opacity, speed `tunnelSpeed` (`CityHud.cs:14,481-483`; `CityHUD.uss:443-444`). With reduced motion the tunnel is simply not shown.
- At 1 the three node buttons appear (`CityHud.cs:388-390`): `node0..2` are hard-wired to `catalog.destinations[0..2]` (Crosswind Reach, Drywater Works, Beacon Dunes; `CityCatalog.asset:2439-2448`), text "name\ndescription".
- Choosing one calls `SelectDestination(i)` (`CityHud.cs:145`, `GameSession.cs:497-508`): sets `selectedDestination`, sets `linked=true` (the city-visit objective), notifies "Link established to X." and plays `LatticeLink`. **The player does not move and the window stays open.** The selection label then reads "Link established. Your position in Athen Hill is unchanged." (`CityHud.cs:390`).
- Title "Sector lattice", subtitle "Lattice Jack · Athen Hill uplink" (`CityHud.cs:388`).

**Fast travel exists in the model but has no button here.** `GameSession.GridDestinations` appends one target per unlocked Berms terminal (`GameSession.cs:495-496`, `LatticeTerminal.cs:93-116`), and `SelectDestination(index>=3)`, `SelectDestinationById("terminal:<id>")`, `SelectTerminalDestination` and `FastTravelToTerminal` implement the jump (`GameSession.cs:505-551`). The HUD binds and fills only `node0..2` (`CityHud.cs:145,389`), and nothing else in `A/Scripts` or `unity/tools` calls those methods; only `A/Tests/Editor/LatticeTerminalTests.cs:192,271-272` does. Ward → Berms travel is therefore not reachable by a player today.

**Field Lattice Terminal** (`LatticeTerminal.cs:238-283`): one E key, three outcomes decided by `LatticeTerminalLogic.EvaluateInteraction`: combat blocked (notice), missing key (notice, plus a one-time Ossa radio hint), unlock with the Warden Relay Key (saves, notice, radio), or online: first E saves and arms travel for 6 s with the prompt changing to "E · Fast Travel to Ward (Lattice Jack)", second E within the window travels to Ward (`GameSession.FastTravelToWard`, `GameSession.cs:553-567`). Prompt strings come from `LatticeTerminalLogic.PromptText` (`LatticeTerminal.cs:66-73`). State saved: `UnlockedTerminals`, `LastTerminalId` (`GameSession.cs:463-488`).

**Mission terminals**: see section 1. Props only.

---

## 8. The bench (Assembly) overlays

- `CityState.Assembly` shows no modal and no shade; `#hud` stays enabled (`CityHud.cs:335-336,340`); navigation events are swallowed as in play (`CityHud.cs:202,229-232`); focus is blurred on entry (`CityHud.cs:445`).
- `AssemblySession.Update` opens a sitting when `State==Assembly && ActiveStationId==bench.stationId` and the recipe matches, and shuts it when that stops being true (`AssemblySession.cs:116-122`). Opening enables the `Bench` action map, moves the camera rig, and creates `AssemblyHud` on the CityHud document root (`AssemblySession.cs:204-216`). Shutting disables the map, exits the rig and disposes the HUD (`AssemblySession.cs:338-339`).
- `AssemblyHud` adds the root class `assembly-open`, which hides `#quickbar, #key-hints, #chat, #compass, #identity, #top-actions, #nametags` and moves `#bark-caption` to a top band (`AssemblyHud.uss:4-9`); Field Notes (`#objective-box`) stays and moves to `top: 20px` (`LatticeTerminal.uss:315`).
- Elements (all built in `AssemblyHud.cs:47-88`): `assembly-stage`, `assembly-guide` > `assembly-action`, `assembly-cue-box` > `assembly-cue` + `assembly-gauge` (`-band`, `-fill`), `assembly-legend` (13 key rows, shown 30 s on first use, key `athen.assembly.legendSeen` in PlayerPrefs, lines 12, 123), `assembly-leave`, `assembly-pin` (Button), `assembly-abandon` (pointer-capturing hold control), `assembly-bit`, `assembly-target` (+ label).
- **Screen rectangles are a contract.** `AssemblyHud.Covered` lists eight rectangles of the 1920 x 1080 reference panel that the bench camera must keep the work out of (`AssemblyHud.cs:16-27`). `AssemblySession` uses them at runtime (`AssemblySession.cs:1559`), `A/Editor/AssemblySightCheck.cs:71,98-99` checks every action against them, and `A/Tests/Editor/AssemblyBenchTests.cs:371-375` asserts them and a literal line of `AssemblyHud.uss`.
- `BenchTutor` listens only (`BenchTutor.cs:108-120`), sets `AssemblySession.LineFor` so the bench's action line shows the tutor's text (`BenchTutor.cs:118,156-175`), speaks through `BenchVoice.SayLine`, and draws a prompt placed beside the projected bounds of the target (`BenchTutor.cs:273-298`) inside a safe area `SafeTop 170, SafeBottom 90, SafeSide 16, Gap 28` (`BenchTutor.cs:349`). The setting key is `AthenHill.Settings.v1.BenchGuidance` (`BenchTutor.cs:21`). It only binds at `stationId == "station_field_fabricator"` (`BenchTutor.cs:57,61`).
- `BenchLook` (overview): execution order 1500, on the scene root "Steady Hands bench light". While the bench is in use it swaps real parts onto Bench Surface materials, uploads wipe masks, fades a work lamp up over 0.6 s, dims the shop lamps to 0.4 and the old fabricator screen to 0.12, drives the cure lamp, hides enclosed parts, and enables shadow casting on bench parts; everything is restored on leaving (`BenchLook.cs:8-23,404-433`). It reads only `AssemblySession.State` and the bench; it has no UI and no input. Dev switch `ATHEN_BENCH_LOOK` (`BenchLook.cs:127-129`).

---

## 9. Tests and native QA that pin this

Edit Mode tests (not run here) that load `CityHUD.uxml` and query names, or call panel methods by reflection:

| Test | Pins |
| --- | --- |
| `A/Tests/Editor/InterfacePresentationTests.cs:211-218` | Names `shade, modal, identity, objective-box, top-actions, chat, key-hints, quickbar, dialogue-panel, dialogue-line, dialogue-responses, radio, notice`; labels `dialogue-text, modal-title, modal-subtitle, ...`; `choice0..3` inside `dialogue-responses`; `dialogue-text` inside `dialogue-line` |
| `InterfacePresentationTests.cs:30-63` | `DialogueLayoutRule.Choose`, `Grace`, `NamePlateSubtitle`, `Id` ("lowerThird", "centred", "none") |
| `InterfacePresentationTests.cs:219-234` | `HudWindowLayout.Hold/Held` and the PlayerPrefs key prefix `AthenHill.HudLayout.v1.` |
| `A/Tests/Editor/HudPanelsTests.cs:33-41` | `fab-recipe-list, fabricator-ingredients, fab-slots, fab-stats, fabricator-recipe, fab-description, fab-reason, fabricator-stat, merchant-empty, fabricator-craft, fabricator-fit, fabricator-remove, merchant-tab-buy, merchant-tab-sell, merchant-trade, merchant-sell-all, close, merchant-scroll` |
| `HudPanelsTests.cs:43-86` | `new FabricatorPanel(root,session,crafting)`, `Opened`, `Select`, `Refresh`; classes `fab-recipe, fab-group, fab-slot, fab-stat-row, fab-stat-name, fab-stat-cell, fab-input-count, have-short, have-ok, locked, better`; group heading texts; exact count strings; private `Craft` by reflection; `fab-slot-grip` |
| `HudPanelsTests.cs:88-106`, `A/Tests/Editor/MerchantPanelTests.cs:39-66` | `new MerchantPanel(root,session,crafting)`, `Refresh, Select, SetMode`; private `Trade` and `SellStack` by reflection; `merchant-item-<id>` names and `tabIndex`; `merchant-name, merchant-after, merchant-trade, merchant-sell-all` texts |
| `A/Tests/Editor/HomeJournalHotbarTests.cs:281-288` | UXML text contains `name="stash-panel"`, `name="rest-panel"`; enum names `Stash, Rest` exist |
| `A/Tests/Editor/PlaytestUiTests.cs:91-171` | `StashPanel.StoreAll / StoreAllSalvage`, lock behaviour, `CraftingSession.Take` |
| `A/Tests/Editor/AssemblyBenchTests.cs:369-376` | `AssemblyHud.Covered`, `CoveredBy`, and the literal USS line `.assembly-open #bark-caption { bottom: auto; top: 68px; }` |
| `A/Tests/Editor/BenchTutorTests.cs:149-167` | `BenchTutorPrompt.Place / Covered` and the `Safe*` constants |
| `A/Tests/Editor/LatticeTerminalTests.cs` | `LatticeTerminalLogic` and `GameSession` travel methods |
| `A/Tests/Editor/ShopSellTests.cs:36,38` | `SalvageSalePanel.Sellable` |
| `A/Tests/Editor/GameplayV2FixesTests.cs:290-303` | every item icon class resolves to a `background-image` in a `.uss` that `CityHUD.uxml` depends on |

Native QA (`unity/tools/*.py`, not run here) drives the real player. It reads `ui-layout.json`, which `NativeQa.UiSnapshot` writes by walking the **whole visual tree** and recording each named element's name, type, visibility, enabled, focusable, tabIndex, text, bounds, font size and classes, plus `state`, `focused` and `modalTabStops = UiNavigation.TabStops(root.Q("modal"))` (`A/Scripts/NativeQa.cs:206-218`). Scripts then click elements by name at their bounds. Quoted-string occurrences across `unity/tools` (a plain text count: `interaction`, `notice`, `radio`, `modal` and `shade` may also be snapshot keys in some scripts, and two of the matching files are the browser dev UI with DOM ids of its own): `interaction` 95, `notice` 70, `modal` 30, `choice0` 21, `merchant-trade` 19, `merchant-item-` 19, `merchant-filter-all` 8, `merchant-scroll` 7, `fabricator-build` 7, `node0` 6, `merchant-tab-buy` 6, `fabricator-craft` 6, `fab-pin` 5, `radio` 5, `merchant-tab-sell` 5, `merchant-search` 5, `fab-reason` 4, `assembly-target` 4, `shade` 4, and single uses of `loot-take-all, loot-lock-part, stash-store-salvage, stash-take-one, stash-store-every, stash-locker-medkit, rest-morning, node1, choice1, dialogue-text, bark-caption, bench-tutor-prompt, assembly-pin, assembly-bit-do, burn-risk, modal-title, modal-footer-right, merchant-*` details. The city loop is literally `tap e → click choice0 → click merchant-trade → Escape → tap e → click node0` (`unity/tools/city_loop_check.py:41-53`). 26 files under `unity/tools` match `choice0|merchant-|stash-|loot-|fabricator-|dialogueLayout|modalTabStops` (23 check or capture scripts, `native_client.py`, and the two dev UI files).

`CityHud.Qa()` (`CityHud.cs:605-643`) is serialized into `snapshot.json → hud`, including `playtest.stash` bounds by element name (`stash-pack, stash-locker, stash-actions`) and `lootPanel.Qa()`.

---

## 10. Extension points worth building on

See the structured `hooks` list. In short: the state machine and its verbs are already cleanly separate from every panel; `DialogueLayoutRule`, `LatticeTerminalLogic`, `MerchantStock`, `FieldSlateCatalog`, `BurnInspect`, `UiNavigation`, `ItemFacts`, `ItemDetailsView`, `RecipePinView`, `BarkCaptionView` and `HudWindowLayout` are presentation-neutral and unit-tested.

---

## 11. Hazards

1. **The world never stops behind these windows.** `timeScale` stays 1 (`GameSession.cs:806`) while the player is `Blocked` with the cursor free. Only Loot closes on damage (`LootPanel.cs:83`) and only the fabricator's timed job is cancelled by damage (`CraftingSession.cs:67`). Dialogue, the counter, the locker, the bunk and the Lattice Jack do nothing when the player is hit. A slower, prettier open or close animation lengthens that exposure. The brief asks for an explicit pause decision for the Anchor; the same decision is owed for these.
2. **One modal, one state.** Any design that shows a station surface and a personal app together (compare a shop item with the pack, read the journal at the bench) has no state to live in. `Close()` always returns to `Play`; there is no return to the conversation after the counter.
3. **Session verbs are gated by `State`.** `Trade, SellSalvage, BuyPart, BuyMagazine` need `Shop`; `MoveStash` needs `Stash`; `Rest` needs `Rest`; `Craft, Fit, Remove, Overhaul` need `Fabricator`; `Choose` needs `Dialogue`; `SelectDestination` needs `Grid` with `GridProgress>=1`. A new presentation must keep driving the same states or the verbs silently return false.
4. **Leaving `Fabricator` cancels the running job** on the very next `Changed` (`CraftingSession.cs:62-66`). Any transition that passes through another state, even for one frame, kills a timed craft.
5. **`SetState` stops the voice whenever the state leaves `Dialogue`.** An intermediate state between Dialogue and Shop for a transition would cut the trader's line, as it already does on entering the counter.
6. **`ActiveNpc` doubles as the vendor.** `Vendor` and `ActiveShop` fall back to Mira / a default profile when `ActiveNpc` is null (`GameSession.cs:114-116`). Opening the counter without a conversation would trade at Basic General's rules with every trader.
7. **Choice index is an index into the filtered list** (section 6.2). Rendering the authored list and passing its index picks the wrong branch. More than four valid choices are cut without notice.
8. **Element names are an external contract** for about two dozen native QA scripts and about ten Edit Mode test files (section 9). `MerchantPanel` and `FabricatorPanel` are constructed by tests with `(root, session, crafting)` against a `CloneTree()` of `CityHUD.uxml`, and private methods `Trade`, `SellStack`, `Craft` are invoked by name through reflection.
9. **Other systems find the HUD by type and by element name.** `AssemblySession.cs:209`, `BenchTutor.cs:101,234,280`, `BenchVoice.cs:94`, `BarkDirector.cs:146`, `PhotoMode.cs:99,333` call `FindAnyObjectByType<CityHud>()` and take its `UIDocument`. `BurnHud.cs:51,62` needs `#hud` and `#identity`; `BenchTutorNote` looks up `assembly-action` by name (`BenchTutor.cs:406`); `BarkCaptionView` needs `bark-caption` or `#hud`.
10. **Bench screen rectangles.** `AssemblyHud.Covered`, the USS, the sight checker and a test that greps a literal USS line move together or the bench's camera puts work under the interface (section 8).
11. **The loot tooltip is reparented** to the top of the visual tree on open (`LootPanel.cs:71-73`) and positioned in that parent's coordinates. A world-space or render-texture host changes what "top" and "beside" mean.
12. **Raw device polling inside panels.** `LootPanel.Tick` reads `Keyboard.current` R and I and gamepad north / west; `StashPanel.KeyboardSubmit` reads Enter and Space; `AssemblySession` reads K. They are not in `Controls.inputactions` and cannot be rebound or found by reading the asset.
13. **Sheet order decides sizes.** `LatticeTerminal.uss` overrides `CityHUD.uss` and `MerchantPanel.uss` by coming later with equal specificity (`CityHUD.uxml:3-7`). Reordering or splitting sheets changes every window's size.
14. **One saved drag offset for all modal windows** (`AthenHill.HudLayout.v1.modal`). A dragged dialogue moves the counter, the locker and the pause menu too. Dialogue's lower third relies on `Hold`.
15. **Signature-based rebuilds restore focus by element name** (`MerchantPanel.cs:121,137`, `StashPanel.cs:145-147`, `LootPanel.cs:167-169`). Renamed or pooled rows lose keyboard focus after every trade.
16. **`StoreAll` / `StoreAllSalvage` bypass the state check** and write the stash directly (`StashPanel.cs:123`); they also carry gameplay rules (`IsSalvage`, lock skipping, the `home_stored` flag). That logic lives in the panel class, not the session.
17. **`MerchantStock`, `PartsShopPanel.Stocked`, `SalvageSalePanel.Sellable`, `StashPanel.IsSalvage`, `FabricatorPanel.ModSummary`** are gameplay or text rules that live in panel files. Deleting a panel file deletes rules that tests and other code call.
18. **Player-facing "Lattice" strings** in this scope mean the travel network and the relays (section 1). Renaming the wrist device to Anchor and the eye HUD to Lattice without touching these makes three meanings of one word visible to the player.
19. **The notice is the only reader.** Slate bodies, the freight page and the checkpoint briefing vanish after at most 10 s and are otherwise only in the 16-line log. Shrinking or restyling the notice for an unobtrusive HUD removes the only way to read them.
20. **`GridProgress` uses scaled time and fires `Changed` every frame for 1.25 s** (`GameSession.cs:168`), which re-runs the whole `CityHud.Refresh`. A longer transition multiplies that cost.

---

## 12. Open questions

1. Is Ward → Berms fast travel at the Lattice Jack meant to be reachable? The model supports it and tests cover it; the HUD has no button (section 7). I could not find a design record either way inside the worktree.
2. Collected field data slates: `FieldSlateCatalog.Collected` and `CollectedCiphers` exist (`FieldDataSlate.cs:135-166`) but nothing in `A/Scripts` calls them outside that file and `LockedSalvageCache`. I did not find a place where the player can re-read a slate except by walking back to it. Whether the journal was meant to list them is not established.
3. Should the trader's counter return to the conversation on close? Today it cannot.
4. Whether anything outside the repository (Carl's saved PlayerPrefs, promo captures) depends on the modal's saved drag offset key.
5. Whether the `fab-progress` 100 ms scheduler keeps running while `#hud`'s document is hidden was not verified at runtime; the comment at `FabricatorPanel.cs:65` says it only runs while the HUD is shown.
6. I did not read `AssemblySession.cs` in full (about 1,600 lines; outside the scope list). Sections on the bench rely on its lines 95-125, 165-260, 322-339, 684-700 and 1559 only.
7. Gamepad support: `Interact`, `Cancel`, `Map`, `DeviceHome`, `Inspect` have keyboard bindings only in the lines I read (`Controls.inputactions:422,664,724,735,746`), while `LootPanel` and `StashPanel` have explicit gamepad paths. I did not establish whether a gamepad can open these windows at all.
8. The effective font and row sizes in section 2.3 are derived by reading rule order and specificity in three sheets, not by measuring a running panel.

---

## 13. What must not break

Gameplay

- Every verb in section 2.1 and hazard 3, with its state gate, notices, sound cue and events: `Trade, SellSalvage, BuyPart, BuyMagazine, MoveStash, Rest, LeaseHome, Choose, SelectDestination, OpenLoot, OpenStash, OpenRest, OpenFabricator, OpenAssembly, Close`.
- City-visit objective flags set by these windows: `boughtFlask` on buying `water_flask` (`GameSession.cs:230`), `soldScrap` on selling any salvage (`:239,253`), `linked` on choosing a Lattice destination (`:502`), `Spoken` on first conversations (`:182`).
- Dialogue side effects on showing a node: schematic identification and one-time gifts (`GameSession.cs:795-804`), first-visit gifts (`:189-196`), `Talked` for field orders and errands, the autosave.
- Timed fabrication rules: nothing is consumed until completion; Esc, Cancel, leaving and damage stop it with nothing used; a job is not saved.
- Loot rules: what does not fit stays in the cache in the world; a hit closes the window; the open cache is never evicted (`CraftingSession.cs:183-184`); `QuickLoot` keeps bypassing the window for QA.
- Item locks: right-click or L on a tile in the locker and loot window; locked kinds are never sold or bulk-stored.
- The bench: Esc keeps the job, hold-to-abandon returns parts, the `Bench` action map, the first-use legend, the pin toggle, the tutor's taper and its settings switch, the covered rectangles.
- Field Lattice Terminal: key gate, permanent unlock, combat lock, save then 6-second armed travel on the same key.
- Burn inspect: hold time, range, line of sight, the 7-second card, known-hazard tags cleared on a new run.

Saves (nothing in this scope has its own save file; these are the fields these windows write)

- Story flags through `SetFlag`: dialogue `setFlag`, `home_leased / home_stored / home_rested`, `slate:<id>`, `cipher:<code>`, `terminal_hint:<id>`, freight flags, gift flags.
- `UnlockedTerminals`, `LastTerminalId`, `selectedDestination`, `Spoken`, the stash, item locks, known recipes and magazines, the bench job blob with the tutor's note under `Notes["tutor"]`.
- PlayerPrefs: `AthenHill.HudLayout.v1.*`, `athen.assembly.legendSeen`, `AthenHill.Settings.v1.BenchGuidance`, the bark captions key.

Input

- E to interact with the priority order NPC → Lattice Jack → Ring Gate → nearest `WorldInteractable`; the clickable prompt.
- Esc closes every window in this map and steps back from the bench; it never pauses from inside one.
- Tab / Shift+Tab stay inside the open window; arrows step lists once per press; Enter confirms the focused control.
- Locker and loot mouse grammar: click, Shift-click, Ctrl-click, double-click, right-click; R and I in loot; L to lock.
- Personal-app hotkeys stay inert while a station window is open.
- Cursor free in every window; locked again on return to play.

Tests and QA

- The element names and constructor signatures in section 9, or the tests and the native scripts are updated in the same change.
- `ui-layout.json` keeps listing named, visible, enabled elements with usable bounds for whatever replaces `#modal`; `modalTabStops` keeps meaning "the tab stops of the open window".
- `CityHud.Qa()` keeps `dialogueLayout`, `shadeDimmed`, `modalHeld`, `playtest.stash`, `playtest.loot`.

Accessibility

- Reduced motion: no tunnel animation, stepped progress bars, snapped NPC turn and camera cut, no rare-cache pulse.
- `small-window` and `lattice-large-text` variants for every window; the merchant's single-column inspect mode at small sizes.
- Text stays the fallback for every voiced line; unvoiced nodes (10 of 91) must read exactly like voiced ones.
