# input-modality: input, window states, cursor, interaction, camera mode, conversation and clock

Map of the code as it stands on branch `claude/ashfall-interface` (HEAD `bca667dff`), read on 24 Nov 2026. Read-only: nothing was run.

Path shorthand used below:

- `S/` = `unity/AthenHill/Assets/AthenHill/Scripts/`
- `IA` = `unity/AthenHill/Assets/AthenHill/Data/Controls.inputactions`
- `SCENE` = `unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity`
- `T/` = `unity/AthenHill/Assets/AthenHill/Tests/Editor/`

Files read in full: `GameInput.cs` (88 lines), `GameSession.cs` (815), `PlayerMotor.cs` (112), `Combat/WorldInteractable.cs` (30), `NpcAgent.cs` (92), `NpcDefinition.cs` (55), `UiNavigation.cs` (83), `Camera/ConversationCamera.cs` (205), `Camera/ConversationFraming.cs` (144), `CityTimeOfDay.cs` (318), and `IA` (1,795 lines, parsed as JSON). Read in full outside the scope because they hold the answers: `FollowCamera.cs`, `CityHud.cs`, `LatticeShell.cs`, `Combat/LatticeWristVisuals.cs`, `HudWindowLayout.cs`, `DeveloperTimeMenu.cs`, `Camera/CinematicCamera.cs`, `Combat/Health.cs`. Other files were read only at the lines cited.

---

## 0. Where the brief is wrong or incomplete

1. **The wrist device already exists, and it is called Lattice, not Anchor.** The owner's brief calls the ocular HUD "Lattice" and the wrist device "Anchor". In the code the *wrist device* is the Lattice: `CityState.Lattice` and `CityState.LatticeBoot` (`S/GameSession.cs:13`), `LatticeShell` ("LATTICE OS" rail, `S/LatticeShell.cs:53`), `LatticeWristVisuals` ("Lattice wrist processor", `S/Combat/LatticeWristVisuals.cs:180`), `LatticeModel` (`GameSession.Device`, `S/GameSession.cs:25,134`). "Lattice Jack" and "Field Lattice Terminal" are also world objects (fast travel, `S/GameSession.cs:174,462-567`). Player-facing strings say "Open Lattice (F1)" (`S/GameSession.cs:235`). Renaming needs a decision; identifiers, save fields (`WardSaveData` device state, `S/Save/WardSaveData.cs:30`) and QA state strings should stay.
2. **Five "personal apps" already share one shell and one state family**: Lattice home (F1), Inventory (Tab), Journal (J), Map (M), Slate/Assistant (L) (`S/LatticeShell.cs:11-13`, `S/GameSession.cs:716-718`). Equipment, implants and stats are pages inside the Inventory state (PackPanel), and crafting is not a personal app at all: the fabricator opens only at a workbench (`S/GameSession.cs:769-773,784`).
3. **A wrist raise already exists, but it is a 0.65 s one-shot "wrist check", not a held pose** (`S/Combat/LatticeWristVisuals.cs:14,62-69,305-316`). The window itself is still the flat UI Toolkit modal over a dark shade (`S/CityHud.cs:340`).
4. **The game clock does not advance in normal play.** The scene's profile is `WardDustbowl` (`SCENE:461639`, guid `55d8c53f5e2405475973f91a481963e7`) with `defaultHour: 17`, `startPaused: 1` (`unity/AthenHill/Assets/AthenHill/Art/Atmosphere/Dustbowl/WardDustbowl.asset:16-17`), and no gameplay code clears `Paused` (section 9). A HUD clock like the concept's "18:42" would show 17:00 until the player sleeps.
5. **There is no first/third-person toggle key.** The mouse wheel zooms the boom to zero (section 7).
6. **No gamepad bindings exist** in `IA` (`controlSchemes` is empty; every binding is Keyboard or Mouse). Only `LootPanel` reads `Gamepad.current` (`S/Loot/LootPanel.cs:84-87`).

---

## 1. Key and mouse map

### 1.1 How input is wired

- `GameInput` clones the asset at `OnEnable` and holds four maps: `Gameplay` (required), `UI` (required), `Photo` (optional), `Bench` (optional). `UI` and `Gameplay` are enabled at start; `Bench` is disabled (`S/GameInput.cs:65`). `FindActionMap("Gameplay",true)`, `FindActionMap("UI",true)`, `gameplay["Jump"]` and `ui["Cancel"]` throw if missing.
- Every gameplay read goes through `GameInput` and returns nothing while the Gameplay map is disabled: `Move` (26), `Run` (27), `Look` (34), `Zoom` (36), `Held(name)` (37), `Pressed(name)` (38), `FirePressed`/`FireHeld` (40-41), `ConsumeJump`/`ConsumeDodge` (83-84). Unknown action names return false (`FindAction(name,false)`), they do not throw.
- The Gameplay map is enabled only in `CityState.Play` (`S/GameSession.cs:806`). So "blocked when" for every Gameplay action below is: **any state other than Play, and while photo mode or the bench owns input**, plus the extra conditions listed.
- UI Toolkit navigation (arrows/WASD to `NavigationMoveEvent`, Enter to `NavigationSubmitEvent`, Tab to Next/Previous) comes from a second, separate asset: the scene's `InputSystemUIInputModule` on "UI Event System" uses an embedded `DefaultInputActions` (`SCENE:66575-66589`, `SCENE:67719-67737`, `m_CursorLockBehavior: 0`). It is not `IA`.

### 1.2 Gameplay map (`IA` map at line 6, bindings from line 275)

| Input | Action (`IA` line) | Handler | Extra blocking beyond "not Play" |
|---|---|---|---|
| W A S D, arrow keys | `Move` (10) | `S/PlayerMotor.cs:65` (FixedUpdate); dodge direction `S/Combat/PlayerCombat.cs:440` | `PlayerMotor.Blocked` zeroes it (65). Not stopped by Left Alt |
| Left Shift | `Run` (20) | `S/PlayerMotor.cs:76` | `SpeedScale<1` (aiming, `PlayerCombat.cs:409`) or `SprintBlocked` (empty water meter) |
| Mouse move | `Look` (30) | `S/FollowCamera.cs:95` | Zero unless `Looking` (cursor locked, window focused, Left Alt up) and for 2 frames after a lock (`S/GameInput.cs:31-34,75`); FollowCamera skips entirely in photo mode, at the bench and with `FixedView` (`FollowCamera.cs:88-92`) |
| E | `Interact` (40) | Press: `S/GameSession.cs:161` to `Interact()` (178). Hold: `S/BurnZones/BurnSalvage.cs:90` | none |
| R (hold 1 s) | `Reset` (50) | `S/GameSession.cs:159`, `ResetHoldSeconds=1` (789) to `ResetPlayer()` (790) | A tap does nothing in play |
| 1 2 3 4 5 6 7 8 9 0 | `Slot1`…`Slot0` (60-110, 140-160, 190) | `S/GameSession.cs:162` to `UseHotbar(slot)` (589). 1 = primary weapon, 2 = sidearm (`HotbarModel.WeaponSlot`, `S/HotbarModel.cs:32`), 3–0 = item or Lattice program. Also read by `S/Npc/BarkDirector.cs:159` | Carry-mount and program rules inside `UseHotbar` (593-614) |
| Mouse wheel | `Zoom` (120) | `S/FollowCamera.cs:106-107` | Returns 0 when the cursor is free **and** the pointer is over a HUD control (`S/GameInput.cs:36`, `S/CityHud.cs:292-300`); ignored in a confine zone (`FollowCamera.cs:106`) |
| Space | `Jump` (130) | Queued on `performed` (`S/GameInput.cs:65,81`), consumed in `S/PlayerMotor.cs:70,74` | `Blocked`, dodging, not grounded |
| Right mouse | `Aim` (170) | `S/Combat/PlayerCombat.cs:407` | Needs `Armed` |
| Left mouse, F | `Fire` (180) | `S/Combat/PlayerCombat.cs:430` via `FirePressed`/`FireHeld` | **Left Alt held** (`S/GameInput.cs:40-41`); needs `Armed`; `PlayerCombat.Update` returns at 418 when not Play |
| Left Alt (hold) | `FreeCursor` (200) | `S/GameInput.cs:29` (`CursorFreed`) | See section 3 |
| P | `PhotoMode` (210) | `S/Camera/PhotoMode.cs:110` to `Open()` (141) | `CanOpen` (102-103): started, Play, not `FixedView`, no popup |
| C | `Dodge` (220) | Queued (`S/GameInput.cs:65,82`), consumed `S/Combat/PlayerCombat.cs:424` to `TryDodge()` (432) | Dead, `Blocked`, nano cost in the Berms |
| V | `Shove` (229) | `S/Combat/PlayerCombat.cs:427` | Only when `Armed` (425) |
| Q | `NanoEmp` (238) | `S/Combat/PlayerCombat.cs:428` | Only when `Armed` |
| X | `NanoOvercharge` (247) | `S/Combat/PlayerCombat.cs:429` | Only when `Armed` |
| Z (hold) | `Inspect` (256) | `S/BurnZones/BurnInspect.cs:49` | Berms only (48) |
| G | `PackDrop` (266) | `S/PackDrop.cs:83` | Berms rules (85) |

`PlayerCombat.cs:426` also calls `input.Pressed("CycleAmmo")`. No such action exists in `IA`, so that half is always false; ammo cycling works only through the hard-coded T key (next table).

### 1.3 UI map (`IA` map at line 686; always enabled)

| Input | Action (`IA` line) | Handler | Blocked when |
|---|---|---|---|
| Esc | `Cancel` (690) | `GameInput.Cancel` (`S/GameInput.cs:43`) read at `S/GameSession.cs:154`: Play to Paused, anything else `Close()` | Photo map enabled, the frame after photo mode closed, or `MenuPopupOpen()` true (a Settings dropdown, `S/CityHud.cs:89,291`; the developer time menu, `S/DeveloperTimeMenu.cs:62`). Not read at all during photo mode or `LatticeBoot` (`GameSession.cs:146-152`) |
| M | `Map` (700) | `GameInput.MapPressed` (`S/GameInput.cs:46`) read at `S/GameSession.cs:746` | As Cancel, plus the rules of `HandleDeviceShortcut` (section 2.4) |
| F1 | `DeviceHome` (710) | `GameInput.DeviceHomePressed` (`S/GameInput.cs:47`) read at `S/GameSession.cs:736` | Photo map enabled; `HandleDeviceShortcut` rules |

### 1.4 Keys hard-coded outside the asset (global)

| Input | What it does | Where | Blocked when |
|---|---|---|---|
| Tab (without Shift) | Toggle Inventory | `S/GameSession.cs:743-744` (`Keyboard.current.tabKey`) | Only from Play or Inventory. In other windows Tab is UI Toolkit focus cycling (`S/CityHud.cs:200-211`). `HandleDeviceShortcut` rules |
| J | Toggle / switch to Journal | `S/GameSession.cs:745` | `HandleDeviceShortcut` rules |
| L | Toggle / switch to Slate (Assistant) | `S/GameSession.cs:747` | `LockKeyOwned()`: in Inventory with a focused element named `inv-*`, L locks the item instead (`S/CityHud.cs:125-126`, `S/PackPanel.cs:477`) |
| Ctrl + Left / Right | Previous / next personal app | `S/GameSession.cs:737-742`, order from `LatticeShell.Adjacent` (`S/LatticeShell.cs:11,36-40`) | Only inside a personal app |
| T | Cycle rifle ammunition | `S/Combat/PlayerCombat.cs:426` | Play, `Armed`, weapon uses ammo |
| Any key or left mouse | Skip the first-boot sequence | `S/GameSession.cs:676-685` | First 0.18 s; waits for the key to be released |
| F8 | Developer time menu (Editor and development builds only) | `S/DeveloperTimeMenu.cs:73`; Esc closes it (74) | Opens only from Play or Paused (85) |
| K | Pin the recipe at the bench | `S/Assembly/AssemblySession.cs:124` | Bench working phase only |

### 1.5 Keys and mouse inside windows (UI Toolkit events or direct `Keyboard.current` reads)

| Window (state) | Input | Effect | Where |
|---|---|---|---|
| Any modal | Tab / Shift+Tab | Cycle the modal's tab stops | `S/CityHud.cs:200-211`, `S/UiNavigation.cs:47-71` |
| Any modal | Arrows / WASD | `NavigationMoveEvent`; lists and grids consume it | `S/UiNavigation.cs:21-45` and each panel |
| Any modal | Enter (Space also counts as submit, see `S/Home/StashPanel.cs:200`) | Press the focused control | UI Toolkit |
| Inventory | 1–0, keypad 1–0 | Assign selected item to that hotbar slot, or move a focused strip cell | `S/PackPanel.cs:140-150` (not while a `TextField` has focus) |
| Inventory | L on a tile; right-click a tile | Lock / unlock the item kind | `S/PackPanel.cs:477`, `:463` |
| Inventory | Enter on a tile; double-click | Inspect / details | `S/PackPanel.cs:478`, `:454` |
| Inventory | Delete, Backspace, right-click on a strip cell | Clear that hotbar slot | `S/PackPanel.cs:134`, `:133` |
| Inventory | Enter in search | Focus the grid | `S/PackPanel.cs:92` |
| Inventory | Drag (left button); Esc during a drag | Equip / assign; cancel the drag | `S/CharacterLoadoutPanel.cs:84-98`, `:86`, `:677-689` |
| Inventory | Double-click preview | Reset the colonist preview yaw | `S/PackPanel.cs:99`, `S/CharacterLoadoutPanel.cs:361` |
| Journal | T; double-click a mission | Track the mission | `S/Journal/JournalPanel.cs:51`, `:153` |
| Map | WASD / arrows (Shift = fast) | Pan | `S/Map/WorldMapPanel.cs:185-189` |
| Map | `=`, keypad `+`, `-`, keypad `-`; wheel; double-click | Zoom | `S/Map/WorldMapPanel.cs:191-192`, `:168-172`, `:65` |
| Map | C / T / F | Centre on player / centre on tracked mission / show all | `S/Map/WorldMapPanel.cs:193-195` |
| Map | Left drag | Pan (the sheet has class `no-window-drag`) | `S/Map/WorldMapPanel.cs:160-167`, `S/HudWindowLayout.cs:18` |
| Slate | Enter in address or question; Alt+Left / Alt+Right | Go / ask; back / forward | `S/Slate/SlatePanel.cs:52`, `:64`, `:74` |
| Loot | R (pad north) / I / pad west | Take all / close and open the pack / lock | `S/Loot/LootPanel.cs:84-87` |
| Loot | Enter, Shift+Enter, L, right-click, Shift/Ctrl-click | Take one / take stack / lock / lock / move | `S/Loot/LootPanel.cs:232-239` |
| Stash | Enter, Shift+Enter, L, right-click, Shift/Ctrl/double-click | Move one / stack / lock | `S/Home/StashPanel.cs:186-194` |
| Shop | Tab inside the search field | Kept from leaving the modal's cycle | `S/MerchantPanel.cs:250-254` |
| Main menu | Esc on the New Game confirmation | Cancel it | `S/CityHud.cs:141` |
| HUD in play | Left click with Left Alt held | Hotbar slots (`S/HotbarView.cs:25`), pack / journal / pause / credits buttons and the interaction prompt (`S/CityHud.cs:132-133`) | HUD is disabled in every modal except the bench (`S/CityHud.cs:336`) |
| Any HUD window | Drag the frame or grip; Ctrl-drag anywhere | Move the window; saved in PlayerPrefs `AthenHill.HudLayout.v1.<id>` | `S/HudWindowLayout.cs:26,124-142,184-196` |

Note the three separate uses of T (ammo in play, track in Journal, centre in Map). They do not collide today because each is gated by state.

### 1.6 Photo map (`IA` line 757) and Bench map (`IA` line 1221)

Photo (only `PhotoMode` reads it, `S/Camera/PhotoMode.cs:116-128,252-262`): P or Esc exit; WASD move; Space/E rise; C/Q fall; Left Shift fast; Left Ctrl slow; mouse look; wheel field of view; F12 or left click capture (the click only with the cursor locked, 126); arrows and Enter drive the panel; H hides the panel; R resets the view; Left Alt frees the cursor.

Bench (only `AssemblyInput` reads it, `S/Assembly/AssemblyInput.cs:46-55`, plus `S/Assembly/Tutor/BenchTutor.cs:137`): mouse position and delta; W/S and arrows `Navigate`; Tab `Next`; left mouse `Primary`; Space/Enter `PrimaryKey`; wheel `Scroll`; Q `Rotate` (only a negative binding exists, `IA:1583-1596`); middle mouse or R `Flip`; X `PutBack`; right mouse `Look`; Left Shift `LookKey`; Z/C `Zoom`; H `Hint`; Backspace `Abandon`; A (negative), E and D (positive) `Shimmy`; V `Swivel`; G or Home `ResetView`. Esc leaves through the UI map's `Cancel`.

---

## 2. The window state machine

### 2.1 One enum, one current value

```
enum CityState { Boot,Play,Dialogue,Shop,Grid,Paused,Inventory,Journal,Credits,Error,Settings,
                 MainMenu,Fabricator,Stash,Rest,Map,Assembly,Loot,Slate,Lattice,LatticeBoot }
```
(`S/GameSession.cs:13`). `GameSession.State` is a single value with a private setter (`:49`). There is **no stack**. "A window is open" means `State != CityState.Play`; that is exactly how the HUD decides (`bool isModal=session.State!=CityState.Play`, `S/CityHud.cs:329`).

All transitions go through the private `SetState` (`S/GameSession.cs:806`), which in one call:

1. stops the NPC voice when leaving Dialogue;
2. `input.SetGameplay(state==Play)` (enables or disables the Gameplay map, unlocks the cursor when disabling, `S/GameInput.cs:85`);
3. `player.Blocked = state!=Play`;
4. `player.Talking = state==Dialogue`;
5. `Time.timeScale = 0` for MainMenu, Paused and Settings, else `1`;
6. `AudioListener.pause = state==Paused`;
7. raises `Changed`.

### 2.2 Who may enter which state

| State | Entered by | Guard |
|---|---|---|
| MainMenu | `Start()` (`:135`) | — |
| LatticeBoot | `StartGame()` when the device has not booted before and not a QA run (`:658-674`) | From MainMenu only |
| Play | `StartGame()`, `Close()`, end of boot (`:684`) | — |
| Paused | Esc in Play (`:154`); `Open(Paused)` (`:786`) | From Play |
| Settings | `Open(Settings)` from MainMenu, Play or Paused; remembers `settingsReturn` (MainMenu or Paused) (`:55,785-786`) | — |
| Inventory, Journal, Map, Slate, Lattice | `SwitchPersonalApp` (`:722-729`); `Open(state)` from Play or Paused (`:786`) | `SwitchPersonalApp`: from Play or another personal app only |
| Dialogue | `Interact()` with an NPC in range (`:182`) | Play |
| Shop | Dialogue choice `action=="shop"` (`:203`) | Dialogue |
| Fabricator | `OpenFabricator(station)` (`:769-773`); dialogue choice `"fabricator"` (`:210-216`) | Play, or Dialogue through the choice. `Open()` refuses it (`:784`) |
| Assembly | `OpenAssembly(station,recipeId)` (`:777-781`) | Play, Fabricator or Dialogue. `Open()` refuses it |
| Grid | `Interact()` near the Lattice Jack (`:183`) | Play |
| Stash, Rest | `OpenStash(home)`, `OpenRest(home)` (`:387-398`) | Play and leased |
| Loot | `OpenLoot(cache)` (`:413-417`) | Play |
| Credits | `Open(Credits)` (`S/CityHud.cs:132`) | Play or Paused |
| Boot, Error | Never set by this code (`Boot` is the initial value, `:49`) | — |

Caution: `Open(state)` accepts **any** state except Fabricator and Assembly when called from Play or Paused (`:786`). The test at `T/InventoryTests.cs:58` uses `Open(CityState.Shop)` from Play.

### 2.3 Exclusivity and "stacking"

- Exactly one state at a time. Leaving a window always lands on Play, with two exceptions: Settings returns to `settingsReturn` (`:788`), and Inventory with an inspected item first clears `DetailItemId` and stays (`:788`, pinned by `T/InventoryTests.cs:55-56`).
- Dialogue to Shop to Esc ends in Play, not back in Dialogue. Dialogue to Fabricator clears `ActiveNpc` first (`:213`).
- Sub-state lives on `GameSession` beside the enum: `DetailItemId` (`:51`), `ActiveStation`/`ActiveStationId` (`:52-54`), `ActiveAssemblyRecipe` (`:776`), `ActiveNpc`/`dialogueNode` (`:57-58`), `ActiveHome` (`:364`), `ActiveLoot` (`:411`), `GridProgress` (`:59`). `Close()` clears all of them (`:788`).
- Personal apps can switch among themselves without passing through Play (`SwitchPersonalApp`, `:722-729`); `DetailItemId` is cleared on every switch.
- All windows are drawn inside the single `modal` element: panels are shown and hidden by state (`S/CityHud.cs:355-360`), with CSS classes per state (`:345-350`; `S/LatticeShell.cs:293-294`). Map and Slate replace the modal's scroll view with their own sheet (`S/CityHud.cs:405-406`, `S/Map/WorldMapPanel.cs:101-105`).

### 2.4 `HandleDeviceShortcut` (the device keys)

`S/GameSession.cs:731-751`, called every frame before Esc (`:153`). It returns false (does nothing) when: no keyboard; state is neither Play nor a personal app; `input.MenuPopupOpen()` is true; or `AppKeyboardBusy()` is true. `AppKeyboardBusy` is installed by the HUD (`S/CityHud.cs:124,274-279`): a HUD window is being dragged, something holds mouse capture, or a `TextField` has focus (so typing "m", "j" or "l" into the pack search or the Slate does not switch apps).

Toggle rule (`TogglePersonalApp`, `:753-757`): the same app's key closes it; another app's key switches to it. When a shortcut is handled, `Update` returns at once, so Esc, the notice timer and the radio tick are skipped for that frame (`:153`).

### 2.5 The order Escape closes things

Esc is read once per frame by `GameSession.Update` (`S/GameSession.cs:143-171`). In order of precedence:

1. **Photo mode open**: `Update` returns at `:146`. Photo mode closes on its own `Exit` action (P or Esc, `S/Camera/PhotoMode.cs:116`). `Cancel` is also withheld for the frame after (`S/GameInput.cs:43,63`), so Esc never pauses on the way out.
2. **LatticeBoot**: `Update` returns at `:148-152`. Esc counts as "any key" and skips the boot.
3. **Developer time menu open** (dev builds): it closes itself (`S/DeveloperTimeMenu.cs:74`), and its `MenuPopupOpen` guard hides `Cancel` while open and for one frame after (`:62`).
4. **A Settings dropdown open**: `Cancel` is withheld (`S/CityHud.cs:89,291`); UI Toolkit closes the dropdown.
5. **Play**: goes to Paused (`:154`).
6. **Settings**: if a video preview is pending, revert it and stay; else `EndEdit` and return to Paused or MainMenu (`:788`).
7. **MainMenu, Boot, LatticeBoot**: `Close()` does nothing (`:788`). The New Game confirmation handles Esc itself (`S/CityHud.cs:141`).
8. **Inventory with an item's details open**: closes the details only; a second Esc closes the pack.
9. **Every other window** (Dialogue, Shop, Grid, Journal, Map, Slate, Lattice, Fabricator, Stash, Rest, Loot, Credits, Assembly): clears the sub-state and goes to Play.

Two paths can fire on the same key press because they are different input routes: the pack's drag-cancel on Esc is a UI Toolkit `KeyDownEvent` (`S/CharacterLoadoutPanel.cs:86`) and does not stop `GameSession` reading `Cancel`. By reading the code, Esc during a drag both cancels the drag and closes the pack (or its details). Not checked in the running game.

### 2.6 Focus handling

- In Play nothing in the HUD can take keyboard focus: `HudUnfocusable` (`S/CityHud.cs:193-198`) runs at start, on every state change (`:437`) and when a HUD scroll view re-lays out (`:103`). Navigation and submit events are swallowed and focus is blurred in Play and at the bench (`GuardPlay`, `:227-233`).
- On every state change (`:428-469`): any window drag is cancelled (`:332`), the modal scroll resets (`:438`), then focus goes to: the pack's selected cell (`pack.Opened()`, `:444`); nothing at the bench (`:445`); the panel's own `Opened()` for Shop, Journal, Map, Slate, Stash, Loot, Rest, Fabricator (`:448-455`); otherwise `continue-game`/`start-game` on the main menu, `choice0` in dialogue, or `close` (`:461-463`).
- While any modal is open, `EnsureModalFocus` runs after each refresh and puts focus back on a usable control if the focused one vanished (`:237-257,470`). It skips Play, MainMenu, Boot, Settings and Inventory.
- Tab cycles only inside `ModalScope()` (`:214-225`): the modal, or the start-up content, or the New Game confirmation. Null in Play, Boot, Settings and while the developer overlay shows.
- The session never changes state on application focus loss, on purpose (`S/GameSession.cs:139-142`). `runInBackground: 0` in `unity/AthenHill/ProjectSettings/ProjectSettings.asset:90`.

---

## 3. Cursor lock and unlock, and Left Alt

`GameInput` is the only code that writes `Cursor.lockState` or `Cursor.visible` (`S/GameInput.cs:73-79`; a search of `S/` finds no other writer).

Rule, evaluated every `Update` (`:66-72`):

```
want = (GameplayEnabled || PhotoEnabled) && !CursorFreed && Application.isFocused
```

| Situation | Cursor |
|---|---|
| Play, window focused, Left Alt up | Locked and hidden; mouse turns the camera |
| Play, Left Alt held | Free and visible; `Look` is zero (camera holds still); `Fire` is suppressed; movement, jump, sprint and keys still work; wheel still zooms unless the pointer is over a HUD control |
| Any window (Gameplay map off) | Free and visible. `SetGameplay(false)` unlocks immediately (`:85`) |
| Bench (Assembly) | Free and visible: neither Gameplay nor Photo is enabled (`:21-25`) |
| Photo mode | Locked for the free camera; Left Alt frees it for the panel (`:29`) |
| Window not focused | Released; re-locked when focus returns (`:69-71`) |
| MainMenu, LatticeBoot | Free (Gameplay map off) |

Details that matter to a rebuild:

- Left Alt is hold-only (`IsPressed`, `:29`), not a toggle. Test `T/HomeJournalHotbarTests.cs:63` pins the single binding `<Keyboard>/leftAlt`.
- After a lock, `Look` returns zero for two frames (`settleFrames`, `:34,68,75`) to drop the recentring jump.
- While locked, UI Toolkit gets no hover or click: the scene's input module has `m_CursorLockBehavior: 0` (`SCENE:67737`).
- Other readers of `CursorFreed`: the adaptive HUD wakes every panel while Alt is held (`S/CityHud.cs:587`); the minimap (`S/Map/MinimapView.cs:98`).
- `GameInput.PointerOverUi` and `GameInput.MenuPopupOpen` are `Func<bool>` slots owned by `CityHud` (`S/CityHud.cs:88-89`, cleared at `:280`) and wrapped by `DeveloperTimeMenu` (`S/DeveloperTimeMenu.cs:61-64`). A new HUD must keep supplying both, or wheel zoom fights scrolling and Esc pauses under dropdowns.
- The native QA harness makes no synthetic pointer moves while the cursor is locked (AGENTS.md, container home row); a design that needs pointer motion in a locked state is hard to test there.

---

## 4. Pausing, being attacked, and what closes windows

### 4.1 Time scale by state (`S/GameSession.cs:806`)

| States | `Time.timeScale` | `AudioListener.pause` |
|---|---|---|
| MainMenu, Paused, Settings | 0 | true in Paused only |
| Everything else, including Inventory, Journal, Map, Slate, Lattice, Dialogue, Shop, Fabricator, Stash, Rest, Loot, Grid, Credits, Assembly, LatticeBoot | 1 | false |
| Photo mode (state stays Play) | 0, restored on close (`S/Camera/PhotoMode.cs:149-151`) | false |

So opening the pack, journal, map or device **does not pause or slow time**. There is no slow-motion anywhere.

### 4.2 But most hostile and survival systems stop while any window is open

Each of these checks `State == CityState.Play` itself:

| System | Gate | Effect with a window open |
|---|---|---|
| Droid behaviour | `S/Combat/FeralDroid.cs:360` | AI, movement and attacks stop. Glow, pose and audio keep running "so the droids never freeze visually" (`:835-848`) |
| Droid bolts in flight | `S/Combat/DroidBolt.cs:83` | Hang in the air and resume |
| Burn-zone hazards, salvage, claims | `S/BurnZones/BurnZone.cs:176` | Stop |
| Expedition heat and dose | `S/BurnZones/Expedition.cs:113-115,159` | Stop; health regeneration is paused outside Ward (`:114`) |
| Food and water | `S/Survival/PlayerSurvival.cs:30-38` | Stop draining |
| Player weapon input | `S/Combat/PlayerCombat.cs:402,418` | No aim, fire, dodge, verbs |
| Warden radio lines | `S/GameSession.cs:170` | Countdown holds |
| Barks | `S/Npc/BarkDirector.cs:110,120-128` | Cancelled by a window; frozen by pause and Settings |
| Photo mode, pack set-down, inspect, footsteps, camera impulses | `PhotoMode.cs:114`, `PackDrop.cs:83`, `BurnInspect.cs:48`, `FootstepAudio.cs:84`, `Combat/CameraImpulse.cs:220` | Stop |

What keeps running with a window open: nano regeneration (`S/Combat/PlayerCombat.cs:400-401`, before the Play gate); health regeneration inside Ward (`S/Combat/Health.cs:30-36`, comment "Menus keep time running"); ambient walkers (no state gate in `AmbientWalker.cs`); weather, lighting, particles, physics; notices (unscaled timer, `S/GameSession.cs:169`); a timed craft in the Fabricator window (cancelled on leaving, `S/Crafting/CraftingSession.cs:64,78`); anything timed against `Time.time`.

**Answer to "can the player be attacked with a window open":** by design no. Every damage source found is either behind a Play gate (`DroidBolt.cs:129` after the gate at `:83`; `BurnHazard.cs:132-144` through `BurnZone.cs:183` after the gate at `:176`; the droid hits at `FeralDroid.cs:646,677,694`, where the file has no coroutine or `Invoke` and the only behaviour entry is the gated `Update` at `:357-360`, though the call chain to those three lines was not traced line by line) or is a QA command (`S/NativeQa.cs:80`). Opening Tab in the middle of a Berms fight freezes the enemies while nano recharges. Items cannot be used from a window (`UseItem` needs Play, `S/GameSession.cs:301`; `UseHotbar`, `:591`). The loot window still carries a guard that closes it on damage (`S/Loot/LootPanel.cs:81-83`).

This is the existing behaviour the brief asks to decide on explicitly ("Make an explicit decision about whether opening the Anchor pauses the game"). Today it is: time runs, enemies and hazards hold, the player cannot move, look or act.

### 4.3 What closes windows automatically

| Trigger | Where |
|---|---|
| Damage taken while the loot window is open | `S/Loot/LootPanel.cs:83` |
| Loot cache gone, expired or emptied | `S/Loot/LootPanel.cs:80,105,138` |
| Resting at the bunk | `S/GameSession.cs:450` |
| Fast travel chosen at the Lattice Jack | `S/GameSession.cs:529` |
| Dialogue choice `close`, `shop`, `fabricator` | `S/GameSession.cs:203-216` |
| `ResetPlayer()` (hold R, pause menu button, bridge) | `S/GameSession.cs:790` |
| Bench cannot start, waits for parts, or finishes | `S/Assembly/AssemblySession.cs:180,193,318,706,1429` |
| Photo mode when the state leaves Play | `S/Camera/PhotoMode.cs:114` |
| Developer time menu closing after it paused from Play | `S/DeveloperTimeMenu.cs:98` |

Not automatic today: player death does not call `Close()` (`S/Combat/PlayerCombat.cs:848-862`); nothing closes a window on distance, on focus loss or when combat starts. The wrist check cancels itself if the player is dead, has no wrist implant, Reduced Motion is on or photo mode is active (`S/Combat/LatticeWristVisuals.cs:107-111`).

---

## 5. The interaction system

### 5.1 How the target is chosen

There is **no ray and no cone** for E. It is nearest-in-radius from the player's feet, in a fixed precedence (`S/GameSession.cs:172-186`):

1. **NPC**: `Nearest` (`:173`). From the serialized `npcs[]` (12 entries, `SCENE:553013-553025`): 3D distance between roots `<= interactionRange` (2.4 m, `SCENE:553026`), passing `CanBeTalkedTo`, nearest first. `CanBeTalkedTo` (`S/NpcAgent.cs:16-29`) is always true unless `talkNeedsSight` is set (one occurrence in the scene file, `SCENE:192124`; prefabs were not searched); then a ray from feet + 1.6 m to the NPC + 1.55 m must hit nothing but the two of them, against `TalkSightMask` = `follow.worldMask` (everything except layer 8, `:172`).
2. **Lattice Jack**: within `latticeRange` (3.15 m) of `latticePoint` (`:174`).
3. **Ring Gate**: inside a box round `ringPoint` (`:175`). `ringPoint` is unassigned in the scene (`SCENE:553031`), so this branch is dead in the shipped scene.
4. **`WorldInteractable`**: `WorldInteractable.Nearest(playerPosition)` (`S/Combat/WorldInteractable.cs:18-28`). Every enabled component is in a static list; each has its own `range` (default 2.4 m, minimum 0.5); the highest `priority` in range wins, then the nearest. No line of sight, no facing.

Facing never matters: an NPC behind the player is a valid target.

`Interact()` (`:178-186`) acts on the same precedence. With nothing in range it shows "Move closer to a colonist or terminal." and plays the Unavailable cue (`:185`).

### 5.2 Where the prompt text comes from

`GameSession.Prompt` (`S/GameSession.cs:177`), a plain string:

- `""` when not in Play;
- `"E · Talk to {displayName}"` for an NPC;
- `"E · Use Lattice Jack"`, `"E · Check Ring Gate"`;
- otherwise the `WorldInteractable.prompt` field of the chosen object, **as written by whichever component owns it**.

The HUD polls it every `LateUpdate` and puts it on the `interaction` button, which is also clickable (`S/CityHud.cs:484`, bound at `:132`). The same frame it asks `session.Nearest` again to hide that NPC's nametag (`:487`). Both are LINQ queries run per frame.

Prompt owners (each sets the whole string, key glyph included): `BurnSalvage.cs:156-157` (also sets `priority`), `BurnPiece.cs:22`, `PackDrop.cs:98`, `Berms/BermsActivities.cs:611-613`, `Berms/FieldDataSlate.cs:245`, `Berms/SurveyCairn.cs:140`, `Berms/LockedSalvageCache.cs:224-228`, `Berms/FreightLoadingJob.cs:51,92`, `Berms/FreightPoint.cs:41`, `Loot/SalvageNode.cs:70,79`, `Loot/SalvageCache.cs:109`, `Combat/LatticeTerminal.cs:205`, and serialized prompts on `CraftingStationMarker`, `WardHome` locker and bunk, `HomeDoor`, `CheckpointNotice`, `RangeResetStation`, `BermsTutorial.locker`. Some prompts carry no "E · " at all (for example "… (empty)", "… · stripped"), and some carry live numbers (kilograms, countdowns, stack counts).

Consequence for the ocular HUD: there is no structured data (verb, target name, kind, key) behind a prompt. A redesigned prompt that wants a separate key cap, verb and object name must either parse these strings or add fields on `WorldInteractable` and fill them at every owner.

### 5.3 Other targeting that already exists

- **Hold Z "inspect" (Berms only)** is the one look-based system: `S/BurnZones/BurnInspect.cs:44-111`. It scores hazards and salvage by angle off the camera forward (slack 4° plus the target's angular size, `:13,95`), range 16 m (`S/BurnZones/BurnRules.cs:42`), with an occlusion ray (`:98-108`), and fills in 0.7 s. It exposes `HazardTarget`, `SalvageTarget`, `Progress`, `Holding`, `CardTitle/State/Read`, `Known`. This is the nearest thing to "contextual ocular scanning".
- **NPC nametags**: one per NPC in `session.npcs`, projected each frame, shown within 34 m (80 m with a "!" for a colonist still to meet), hidden behind walls (`S/CityHud.cs:148-157,488-500,644-654`).
- `Device.Discover("npc:"+id)` is recorded the first time the player talks to someone (`S/GameSession.cs:182`): an existing "legitimately discovered" record.

---

## 6. Entry points: opening and closing the device; blocking movement, look and fire

### 6.1 Open and close

| Call | Line | Behaviour |
|---|---|---|
| `GameSession.SwitchPersonalApp(CityState app)` | `S/GameSession.cs:722-729` | Opens a personal app from Play, or switches from another personal app. No-op from any other state or to the same app. Clears `DetailItemId`. Plays `CitySoundCue.LatticeOpen` only when entering from Play |
| `ToggleInventory()`, `ToggleJournal()`, `ToggleMap()`, `ToggleSlate()` | `:758-761` | Same app open: `Close()`. Otherwise `SwitchPersonalApp` |
| (no public toggle for the device home) | `:736,749` | Use `SwitchPersonalApp(CityState.Lattice)`; F1 goes through the private `TogglePersonalApp` |
| `GameSession.Open(CityState state)` | `:782-787` | From Play or Paused only (Settings also from MainMenu). No cue. Used by the HUD buttons (`S/CityHud.cs:132-135`) and `LootPanel.OpenInventory` (`S/Loot/LootPanel.cs:64`) |
| `GameSession.Close()` | `:788` | See 2.5 |
| `GameSession.IsPersonalApp(state)` (static) | `:716-718` | Lattice, Inventory, Journal, Map, Slate |
| `LatticeShell.Adjacent(state, step)` (static) | `S/LatticeShell.cs:36-40` | Next or previous app, wrapping |
| `GameSession.OpenItemDetails(id)` / `CloseItemDetails()` | `:762-767` | Inventory only |

Notification: `GameSession.Changed` (`:73`) fires on every `SetState` and on many other things (notices, log lines, flags). There is **no event carrying (from, to)**. `CityHud` keeps its own `previous` (`S/CityHud.cs:33`) and does the transition work at `:428-437`, including the wrist calls:

- Play to a personal app: `latticeWrist.BeginCheck()` (`:430`);
- personal app to personal app: `FinishShellReveal()` (`:433`);
- personal app to anything else: `CancelCheck()` (`:434`).

Wrist presentation API (`S/Combat/LatticeWristVisuals.cs`): `Bind(session, Action<float> setShellOpacity)` (54; the HUD passes a setter for the modal's opacity, `S/CityHud.cs:119`), `BeginCheck()` (62), `CancelCheck()` (71), `FinishShellReveal()` (80), `CheckActive` (35), `FirstPersonCheckVisible` (36), `NativeSnapshot()` (38), static curves `CheckWeight` (311) and `ThirdPersonRevealOpacity` (305). It runs at execution order 620, poses the body's left arm in `LateUpdate` and puts it back in the next `Update` (93, 266-286); in first person it clones the pistol arms rig onto the weapon overlay camera (212-264). It needs `implant_wrist` equipped (101), and it gives up if a weapon is in hand for more than 0.45 s (113-119).

Timing fact: `SetState` is instantaneous. The modal is shown, input is cut and the cursor is freed in the same call; the wrist motion plays over a window that is already open (in third person the modal fades in from 8 % between 0.22 s and 0.42 s, `:305-309`).

### 6.2 Blocking movement, look and fire

There is no public "block input" call and no reference counting. The three are blocked together, as a side effect of leaving Play:

| What | The switch | Notes |
|---|---|---|
| Everything at once | `GameSession.SetState` (private, `S/GameSession.cs:806`), reached through the calls in 6.1 | The only supported route today |
| Gameplay map | `GameInput.SetGameplay(bool)` (public, `S/GameInput.cs:85`) | Only `SetState` calls it. Enabling it also disables Photo and Bench. Clears queued jump and dodge |
| Movement | `PlayerMotor.Blocked` (public field, `S/PlayerMotor.cs:19`) | Zeroes move (65), blocks jump (74), sprint flag (76) and `TryDodge` (40). Gravity and ground snap still run. **Rewritten on every state change**, so an outside write does not survive the next `SetState` |
| Look | No dedicated switch | `GameInput.Look` is zero unless `Looking` (`S/GameInput.cs:31-34`). `FollowCamera.FixedView=true` stops FollowCamera writing the camera at all (`S/FollowCamera.cs:92`) and `ResetPlayer` clears it (`S/GameSession.cs:790`). `CinematicCamera.BenchActive` / photo mode hand the camera to another owner (`S/FollowCamera.cs:88-90`) |
| Fire | No dedicated switch | `GameInput.FirePressed/FireHeld` (`S/GameInput.cs:40-41`); `PlayerCombat.Update` returns when not Play (`S/Combat/PlayerCombat.cs:418`); `ToggleDraw` refuses outside Play (`:358`) |
| Speed | `PlayerMotor.SpeedScale`, `LoadScale`, `SprintBlocked` (`S/PlayerMotor.cs:21-25`) | Written every frame by PlayerCombat (`:409`), Expedition and PlayerSurvival: not free for other writers |
| Facing | `PlayerMotor.TalkYaw`, `TalkYawSnap` (`:31-32`); `FaceView`, `FaceYaw` (`:28,34`) | `TalkYaw` is written every frame by ConversationCamera (`S/Camera/ConversationCamera.cs:96-97`); `FaceView/FaceYaw` by PlayerCombat (`:410-411`) |

If the rebuilt device should let the player walk, or look around, with the hologram up, that is new behaviour: today a personal app means `Blocked=true`, Gameplay map off, cursor free.

---

## 7. First and third person

- One camera rig, `FollowCamera`. First person is simply boom length zero: `public bool FirstPerson => boom<=.01f && !FixedView` (`S/FollowCamera.cs:32`).
- The player switches with the **mouse wheel**: `boom = Clamp(boom - scroll*zoomStep, 0, maxBoom)`, and below 0.05 it snaps to 0 (`:106-107`). Scene values: `boom 4.2`, `maxBoom 10`, `zoomStep 0.7`, `firstPersonHeight 1.65`, `targetHeight 1.5` (`SCENE:621972-621977`). No key toggles it.
- The player's renderers switch to shadows-only when the lens is within 0.65 m (`:140,144-150`), or when the conversation camera asks. The renderer list is captured once in `Awake` (`:80`): **renderers added to the player later are not hidden**. `LatticeWristVisuals` copes by switching its own body-mounted processor off in first person (`S/Combat/LatticeWristVisuals.cs:100-102`). Any new model hung on the body must do the same.

Reading it:

| Member | Line | Meaning |
|---|---|---|
| `FollowCamera.FirstPerson` | 32 | The mode |
| `FollowCamera.Distance` | 36 | Current swept boom length |
| `FollowCamera.PlayerHidden` | 38 | Body drawn as shadow only |
| `FollowCamera.Confined` | 34 | A confine zone holds first person |
| `FollowCamera.FixedView` | 14 | A review camera owns the view |
| `GameSession.follow` | `S/GameSession.cs:42` | How other code reaches it |

Forcing it:

- `follow.boom = 0` (public field, `:9`; the QA command `cameraBoom` does exactly this, `S/NativeQa.cs:78`). The player's previous zoom is lost unless the caller saves it.
- `follow.Confined = true/false` (`:34,105`): holds first person, ignores the wheel, and restores the saved boom on release. Owned by `CameraConfineZone` (`S/Home/CameraConfineZone.cs:24-27`), which rewrites it on every crossing, so a second owner would conflict.
- Third person cannot be forced except by writing `boom`.

There is no change event. The mode is not saved: no camera field appears in `S/Save/`. Current readers: `S/CityHud.cs:518`, `S/FootstepAudio.cs:133`, `S/Combat/PlayerCombat.cs:782,797`, `S/Combat/FirstPersonViewModel.cs:102`, `S/Combat/LatticeWristVisuals.cs:68,100`, `S/Camera/PhotoMode.cs:172`, `S/Camera/ConversationCamera.cs:134` (decided once per conversation).

First-person weapon view models draw on an overlay camera only while armed, alive and in Play (`S/Combat/FirstPersonViewModel.cs:102-108`); the overlay is also kept on for the wrist check (`:66`).

---

## 8. Conversation entry and exit

### 8.1 Entry: `GameSession.Interact()` (`S/GameSession.cs:178-182`)

In order, for the nearest talkable NPC `n`:

1. `Device.Discover("npc:"+n.definition.id)`
2. `ActiveNpc = n`; `dialogueNode = StartNode(n.definition)` (first `DialogueEntry` whose condition holds, else `"greeting"`, `:86`, `S/NpcDefinition.cs:11,47`)
3. `n.talking = true` (drives the talk clip and the turn to face the player, `S/NpcAgent.cs:69-89`; a walking resident holds its place)
4. first-visit gift (`:182,189-196`)
5. `SetState(CityState.Dialogue)` (so `player.Talking = true`, `PlayerMotor` plays the talk state, `S/PlayerMotor.cs:90`)
6. log line, then `SpeakDialogue()` (`:795-804`): teaches schematics, hands over a node gift, plays the node's voice through `NpcAgent.Speak` (`S/NpcAgent.cs:35-56`)
7. `Talked?.Invoke(n)` (`:88`). Subscribers: save game (`S/Save/WardSaveGame.cs:67`), field orders (`S/Orders/FieldOrders.cs:53`), barks (`S/Npc/BarkDirector.cs:83`).

### 8.2 During

- `GameSession.Dialogue` (current node, `:81`), `Choices` (at most `MaxChoices = 4`, conditions applied, `:82-84`), `Choose(index)` (`:197-219`). Choices are four buttons `choice0`…`choice3` (`S/CityHud.cs:144,373-378`); there are no number-key shortcuts for them.
- Choice actions: `""` next node; `"close"`; `"shop"` (state Shop, `ActiveNpc` kept, `talking` stays true); `"lease_home"`; `"fabricator"` (clears the NPC, opens the bench or the fabricator) (`S/NpcDefinition.cs:5-8`, `S/GameSession.cs:203-218`). `setFlag` is recorded through `SetFlag` (`:106-112`).
- Data on an NPC: `id`, `displayName`, `role`, `entries`, `nodes[] {id,title,text,voice,choices}`, `shop`, `firstVisitGift` (`S/NpcDefinition.cs:8-54`). `role` is the only "occupation" field; there is no faction or disposition field.

### 8.3 Exit

`Close()` (`:788`): `ActiveNpc.StopSpeaking()`, `ActiveNpc.talking=false`, `ActiveNpc=null`, `SetState(Play)`. `SetState` also stops the voice whenever the state leaves Dialogue (`:806`). **There is no "conversation ended" event**; everything polls `State` and `ActiveNpc`.

### 8.4 Camera

- `FollowCamera.LateUpdate` hands its finished pose to `ConversationCamera.Compose(playerFeet, firstPerson, ref position, ref rotation, ref fov)` every frame (`S/FollowCamera.cs:132`). It engages when `Wanted` (`S/Camera/ConversationCamera.cs:83`): static `ConversationCamera.Enabled` (driven by the setting, `S/GameSettings.cs:172`), serialized `framingEnabled`, state Dialogue, an `ActiveNpc`, photo mode closed.
- It never changes FollowCamera's yaw, pitch or boom; it overlays the pose and blends back (`:5-10`). Blend 0.6 s in the scene (`SCENE:622140`), cut under Reduced Motion (`:90,99`). First person gets depth of field only (`:105,134`).
- It turns the player to face the NPC through `PlayerMotor.TalkYaw` (`:96-97`) and sets `CinematicCamera.ConversationEngaged` (`:101,125`), which stops camera shake and sway (`S/Camera/CinematicCamera.cs:11-13`).
- Readable state: `Weight`, `Engaged`, `Framing`, `EyeLine`, `Subject`, `Side`, `HidesPlayer`, `FocusDistance`, `ShotFraction` (`:55-66`). `Suspend()` drops it at once (`:121-127`).
- The framing math is pure and tested: `ConversationFraming.Solve`, `Aim`, `ShoulderOffset`, `ChooseSide`, `FaceYaw`, `PullIn`, `TooClose`, `TooTight`, `StepWeight`, `Ease`, `FocalLength`, `Shot.Default` (`S/Camera/ConversationFraming.cs:28-142`).

### 8.5 HUD side

`CityHud.UpdateDialogueLayout` (`S/CityHud.cs:511-524`) picks Centred or LowerThird through `DialogueLayoutRule.Choose` (`S/HudPresentation.cs:27-33`): lower third only while the conversation camera frames in third person; first person and review cameras get the centred window over the shade. In lower third the modal is held at its authored place (`windowLayout.Hold`, `:522`) and every HUD panel gives way (`HudFrame.lowerThird`, `:586`).

---

## 9. The time-of-day clock

`CityTimeOfDay` (`S/CityTimeOfDay.cs`), one per scene, execution order −50. Reached by `FindAnyObjectByType<CityTimeOfDay>()`; `GameSession` holds no reference.

| Member | Line | Notes |
|---|---|---|
| `float Hour` | 22 | 0–24, from a double |
| `bool Paused {get;set;}` | 24 | |
| `float Speed {get; private set;}` | 25 | Set with `SetSpeed(float)` (119-123), clamped 0.1–120 |
| `void SetHour(float)` | 114-118 | Wraps to 0–24, applies at once, throws on a non-finite value |
| `void ResetToAuthoredDefault()` | 124-128 | `Paused = profile.startPaused; Speed = 1; SetHour(profile.defaultHour)` |
| `bool PreviewWhilePaused {get;set;}` | 26, 97 | Uses unscaled time, so the clock runs at `timeScale 0` (developer menu) |
| `event Action TimeChanged` | 32, 154 | Raised on every `Apply`: on an hour change **and** on a Berms blend change (105). Not a pure "time moved" signal |
| `void Refresh()` | 36 | Re-applies the current hour |
| `Func<DayNightFrame,DayNightFrame> FrameModifier` | 34 | Owned by the weather (`S/Weather/WeatherDirector.cs:89,101`) |
| `LampStrength`, `ReflectionStrength`, `SunVisibility`, `CurrentFrame`, `BermsWeight`, `ReducedMotionSpeedLimited` | 23, 27-31 | Read-only outputs |

Behaviour:

- Advance: `ClockMath.Advance(hour, dt, profile.realMinutesPerCycle, Speed, Paused, reducedMotion)` (`:98`, `S/DayNightLightingProfile.cs:102-107`). `dt` is `Time.deltaTime`, so the clock also stops whenever `timeScale` is 0. Under Reduced Motion the speed is capped at 1.
- A full day is `realMinutesPerCycle` = 40 real minutes at speed 1.
- **Start state: paused at 17:00.** Profile `WardDustbowl` has `defaultHour: 17`, `startPaused: 1`. A search of `S/` for writes to `.Paused` finds only the developer menu (`S/DeveloperTimeMenu.cs:55,68`), the dev bridge (`S/DevBridgeCommands.cs:160`) and native QA (`S/NativeQa.cs:122`). So in a normal game the hour changes only when: the player rests at the bunk (`S/GameSession.cs:443-444`; 06:30 or 18:30, `S/Home/RestPanel.cs:20-21`), photo mode previews an hour and restores it (`S/Camera/PhotoMode.cs:184,296`), or a developer moves it.
- The hour is not saved: no clock field in `S/Save/`. After Continue it is 17:00 again.
- Display code that already formats the hour as HH:MM: `S/LatticeShell.cs:328-329` (the device rail, refreshed when the minute changes, `:346`), `S/PackPanel.cs:824`, `S/Home/RestPanel.cs:27`, `S/DeveloperTimeMenu.cs:104-105`.

---

## 10. Tests and QA that pin this behaviour

Edit Mode (`T/`):

| Test | What it fixes |
|---|---|
| `InventoryTests.cs:41-65` | `ToggleInventory` from Play opens Inventory and sets `player.Blocked`; `Close()` with details open stays in Inventory; `ToggleInventory` is a no-op from Shop, MainMenu and Settings. It calls `GameInput.OnEnable` by reflection, so the map and action names in 1.1 must exist |
| `HomeJournalHotbarTests.cs:57-64` | No `Orbit` action; `Fire` includes left mouse and F; `Slot0` is exactly `<Keyboard>/0`; `FreeCursor` is exactly `<Keyboard>/leftAlt`; `Slot1`…`Slot0` all exist |
| `WorldMapTests.cs:171-179` | M is bound to `UI/Map` and nothing else, in any map; action ids are unique across the asset |
| `BurnZonesTests.cs:321-324` | `Inspect` is exactly Z; Z appears once in the Gameplay map |
| `BenchPlaytestTests.cs:298-306` | In the Bench map A, E, D are only `Shimmy`; V only `Swivel`; G only `ResetView` |
| `LatticeWristVisualTests.cs:9-36` | The wrist prefab at `Resources/Lattice/WristProcessor` with "Wrist strap" and "Controller housing"; the `CheckWeight` and `ThirdPersonRevealOpacity` curves |
| `ShowcaseCameraTests.cs`, `InterfacePresentationTests.cs`, `HudPanelsTests.cs` | `ConversationFraming`, `DialogueLayoutRule`, `AdaptiveHudModel` |
| `DayNightTests.cs`, `WastelandAtmosphereTests.cs`, `WorldAtmospherePolishTests.cs` | `ClockMath`, `WastelandAtmosphere`, `FollowCameraFeel` |
| Eight fixtures load `IA` into a `GameInput` beside a `GameSession` | `LatticeTerminalTests.cs:46`, `PlaytestUiTests.cs:32`, `InventoryTests.cs:47`, `ShopSellTests.cs:69`, `HomeJournalHotbarTests.cs:31`, `SurvivalTests.cs:122`, `SaveGameTests.cs:31`, `FieldSupplyTests.cs:37`. Fixtures reset `Time.timeScale` in teardown (for example `InventoryTests.cs:64`, `SaveGameTests.cs:22`) because `SetState` writes it |

Native checks (`unity/tools/*.py`) press real keys (Tab, Escape, E, M, Alt_L: for example `native_client.py:61`, `check_showcase_world_map.py:142`, `check_home_journal_native.py:181`) and compare the state as a string: `session.State.ToString()` is published in `snapshot.json` (`S/DevBridgeCommands.cs:248`) and `ui-layout.json` (`S/NativeQa.cs:217`). `check_lattice_device_native.py` has 15 lines that name a state. The HUD's QA state (`S/CityHud.cs:605-643`) and the wrist snapshot (`S/NativeQa.cs:204`) are also read by checks.

---

## 11. Hooks worth building on

| Hook | Where | Use |
|---|---|---|
| `GameSession.Changed` + `State` | `S/GameSession.cs:49,73` | Drive presentation from state, as CityHud does at `S/CityHud.cs:326-471` |
| `GameSession.IsPersonalApp`, `SwitchPersonalApp`, `Toggle*` | `S/GameSession.cs:716-761` | The device's open, switch and close |
| `AppKeyboardBusy`, `LockKeyOwned` | `S/GameSession.cs:720-721` | Let the presentation veto device shortcuts |
| `GameInput.PointerOverUi`, `MenuPopupOpen` | `S/GameInput.cs:17-18` | Tell input when the pointer or a popup owns the wheel and Esc |
| `LatticeWristVisuals` | `S/Combat/LatticeWristVisuals.cs:54-91` | Existing arm raise, first-person arm clone and shell opacity callback |
| `LatticeShell` | `S/LatticeShell.cs:11-13,36-40` | App list, labels, keys, dock |
| `BurnInspect` | `S/BurnZones/BurnInspect.cs:14-25,67-111` | A working look-at scanner with scoring and occlusion |
| `WorldInteractable.active` list, `priority`, `range`, `prompt` | `S/Combat/WorldInteractable.cs:9-14` | Everything usable near the player |
| `Device.Discover`, `Device.Has(LatticeCapability)` | `S/GameSession.cs:182`, `S/LatticeModel.cs:60,166` | What the implants know and can do |
| `ConversationCamera` state, `CinematicCamera.UnderControl` | `S/Camera/ConversationCamera.cs:55-66`, `S/Camera/CinematicCamera.cs:11` | Know when a framed shot owns the camera |
| `FollowCamera.FirstPerson`, `Confined`, `PlayerHidden` | `S/FollowCamera.cs:32-38` | Camera mode |
| `HudWindowLayout.Hold` | `S/HudWindowLayout.cs:56-60` | Pin a window at its authored place without losing the player's placement |
| `CityTimeOfDay.Hour`, `TimeChanged` | `S/CityTimeOfDay.cs:22,32` | Clock readout |

---

## 12. What must not break

1. **`SetState` side effects stay together** (`S/GameSession.cs:806`): Gameplay map, `player.Blocked`, `player.Talking`, time scale, audio pause, `Changed`. Dozens of systems read `State == Play` to decide whether to run (4.2). A presentation that opens "over" Play without changing state would let droids, hazards and survival keep running against a player who cannot act; a presentation that changes state earlier or later than today shifts all of those.
2. **Do not change the pause semantics silently.** Today: time runs, enemies and hazards hold, nano recharges, the player is immobile. The brief requires an explicit, documented decision.
3. **`CityState` member names and order.** Names are QA strings (`DevBridgeCommands.cs:248`, `NativeQa.cs:217`); the enum is append-only by its own comments (`GameSession.cs:9-12`).
4. **`IA` contracts**: maps `Gameplay`, `UI`, `Photo`, `Bench`; actions `Jump`, `Cancel` (indexers throw); M only on `UI/Map`; Z once in Gameplay; `FreeCursor` only Left Alt; `Slot0`…`Slot9` names (`"Slot"+HotbarModel.Key(i)`, `GameSession.cs:162`); unique action ids; the Bench key exclusivity. `Cancel`, `Map` and `DeviceHome` must stay in the always-enabled UI map so the same key closes the window it opened.
5. **Existing shortcuts** (brief: "Preserve … keyboard shortcuts"): Tab, J, M, L, F1, Ctrl+arrows, Esc order (2.5), E, hold-R, 1–0, P, C, V, Q, X, Z, G, T, Left Alt, wheel zoom, and the per-window keys in 1.5 (R and I in loot, L to lock, T to track, C/T/F on the map).
6. **Text entry must keep suppressing device shortcuts** (`AppKeyboardBusy`, `S/CityHud.cs:274-279`), and L must keep locking in the pack grid (`LockKeyOwned`, `:125-126`). Both rely on the focused element being a `TextField` or named `inv-*`.
7. **`GameInput` is the single owner of the cursor** (`S/GameInput.cs:73-79`). A second writer of `Cursor.lockState` will be overwritten every frame (`:71`).
8. **`PointerOverUi` and `MenuPopupOpen` must stay supplied** when CityHud is replaced or split, and `DeveloperTimeMenu` wraps whatever is there one frame after start (`S/DeveloperTimeMenu.cs:31-37,61-64`).
9. **Photo mode and the bench swap maps** (`SetPhoto`, `SetBench`, `S/GameInput.cs:25,58-64`). `SetGameplay(true)` disables both. The bench relies on `SetState(Assembly)` then `SetBench(true)` (`S/Assembly/AssemblySession.cs:206`).
10. **Focus rules in Play**: nothing in the HUD may hold keyboard focus, or WASD, Enter and Tab start pressing HUD buttons (`S/CityHud.cs:94-103,193-233`). A rebuilt ocular HUD in UI Toolkit needs the same guard.
11. **Interaction precedence and ranges** (NPC, Lattice Jack, world object; 2.4 m, 3.15 m, per-object range and priority) and the fact that `Prompt` is empty outside Play. `BurnSalvage` uses hold-E and `priority` to keep its target (`S/BurnZones/BurnSalvage.cs:90,156`).
12. **Conversation sequence** in `Interact()` (8.1): discovery, gift, state, log, voice, `Talked`. Save, field orders and barks hang on `Talked`. The brief's "dialogue stays separate from the device" matches the code: Dialogue is not a personal app.
13. **ConversationCamera never edits FollowCamera's yaw, pitch or boom.** Anything new that frames the player for the device (the brief suggests an over-the-shoulder shot in third person) should follow the same overlay contract, and must coexist with `TalkYaw`, `FixedView`, `Confined`, photo mode and the bench camera.
14. **First-person hiding uses a renderer list taken at `Awake`** (`S/FollowCamera.cs:80`). New renderers on the player (a device model, a projector) are not hidden unless they handle it themselves.
15. **The wrist check's body pose is applied in `LateUpdate` and undone in `Update`** (`S/Combat/LatticeWristVisuals.cs:93,266-286`), after the arm corrector and hand-grip passes. A longer, held raise has to work with `ArmPoseCorrector`, `PlayerHandGrip`, `SupportHandIK` and the weapon poses (not mapped here).
16. **Clock**: `SetHour` is used by rest and photo mode; `Paused`, `SetSpeed`, `ResetToAuthoredDefault` by dev tools and QA; `FrameModifier` belongs to the weather. A HUD clock should read `Hour` only.
17. **Reduced Motion** is `GameSession.reducedMotion` (`S/GameSession.cs:45,792`); the wrist check, conversation blend, boot sequence and clock speed already honour it.
18. **`Time.timeScale` is restored to 1 in `OnDestroy`** (`S/GameSession.cs:138`) and by every test fixture. New code that sets it must restore it the same way.

---

## 13. Not established

- Whether Esc during a pack drag really closes the pack as well as cancelling the drag (2.5): read from code, not run.
- Whether Space raises `NavigationSubmitEvent` in this project: inferred from `StashPanel.KeyboardSubmit` (`S/Home/StashPanel.cs:200`); the embedded `DefaultInputActions` bindings were not read line by line.
- Which droid timers use `Time.time` and so run on while a window is open (wind-ups, cooldowns, dodge i-frames). Only the top-level gates were read.
- How the mouse wheel value is scaled on this Linux player (how many notches from boom 4.2 to first person).
- Whether `CityState` is stored as an integer anywhere outside code (a scene, a prefab, a save). No such use was found in the files read, but `Data/`, prefabs and `Save/` were not searched for it exhaustively.
- `S/CityHud.cs:118` uses `GetComponent<LatticeWristVisuals>() ?? AddComponent`; with Unity objects `??` skips Unity's own null check. Whether that ever matters here was not tested.
- The arm, hand-grip and weapon-pose passes that share the left arm with the wrist check are outside this map.
- `CityAudio` changes its mix by state (`S/CityAudio.cs:141-201`); not mapped here.
