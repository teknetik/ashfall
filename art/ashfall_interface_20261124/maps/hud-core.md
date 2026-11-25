# hud-core: the current play HUD, mapped

Read-only map of the HUD as it stands on branch `claude/ashfall-interface` (commit `bca667dff`). Nothing was run.
`A` = `unity/AthenHill/Assets/AthenHill`. Line numbers are 1-based in the files as read on 24 Nov 2026.

Files read in full: `A/Scripts/CityHud.cs` (670), `HudPresentation.cs` (138), `HudWindowLayout.cs` (200), `HotbarModel.cs` (106),
`HotbarView.cs` (122), `RadioQueue.cs` (94), `UiNavigation.cs` (83), `Npc/BarkCaptionView.cs` (40), `Combat/CheckpointNotice.cs` (15),
`BurnZones/BurnHud.cs` (217), `Survival/PlayerSurvival.cs` (64), `Survival/SurvivalModel.cs` (90), `A/UI/CityHUD.uxml` (187),
`A/UI/CityHUD.uss` (975), `A/UI/CityPanel.asset` (54), and the three tests. Read out of scope because the HUD cannot be
described without them: `A/Scripts/Combat/CombatHud.cs` (535, full), `A/UI/LatticeTerminal.uss` (350, full),
`A/Scripts/Map/MinimapView.cs` (151, full), `A/Scripts/GameInput.cs` (88, full), parts of `GameSession.cs`, `LatticeShell.cs`,
`NativeQa.cs`, `GameSettings.cs`, `Resources/WorldMap/WorldMap.uss`, `Data/Assembly/AssemblyHud.uss`, `unity/DESIGN.md`.

## 0. Where this brief is wrong or incomplete

1. **`CityHud.cs` does not draw most of the "HUD core".** The vitality and nano meters, food/water, the level bar, the crosshair,
   hit markers, enemy health bars, the in-world guidance label, compass site markers, the tracked-mission compass marker, loot and
   XP toasts, the search bar, damage flash, low-vitality vignette and damage-direction arcs are all driven by
   `A/Scripts/Combat/CombatHud.cs`, a second MonoBehaviour on the same `City HUD` GameObject and the same `UIDocument`
   (`A/Scenes/AthenHill.unity:254478`). It was not in my scope list; I mapped it anyway because questions 1, 2, 5 need it.
2. **Bark captions are not world-anchored.** `#bark-caption` is a fixed low-centre strip (`A/UI/CityHUD.uss:802`); `BarkCaptionView`
   only sets text and `display` (`A/Scripts/Npc/BarkCaptionView.cs:33-38`). No world-to-panel conversion is involved.
3. **`CheckpointNotice.cs` is not a HUD element.** It is a world sign that calls `session.Notify(message,speaker)`
   (`A/Scripts/Combat/CheckpointNotice.cs:13`); it shows through the ordinary notice banner and event log. The `.checkpoint-guidance`
   USS class (`CityHUD.uss:600`) is unrelated to it: it styles CombatHud's tracked-mission guidance label (`CombatHud.cs:131`).
4. **`CityHUD.uss` is not the effective style of the HUD.** `CityHUD.uxml:3-7` loads five sheets in order: `CityHUD.uss`,
   `MerchantPanel.uss`, `EquipmentIcons.uss`, `LatticeTerminal.uss`, `LatticePack.uss`. `LatticeTerminal.uss` (the 24 Nov "phosphor"
   pass; `CityHUD.uss:1` says so) overrides the size, padding, chrome and font size of every HUD group. Sizes below are the
   **effective** ones, with both line references. Four more sheets are added at runtime to the same root (section 3.6).
5. **Naming collision with the new scheme.** In today's code "Lattice" already means the *wrist processor and its app shell*
   (`LatticeShell`, `LatticeWristVisuals`, `CityState.Lattice`, `CityState.LatticeBoot`, root class `lattice-large-text`, USS file
   `LatticeTerminal.uss`, labels "LATTICE OS"). In the new scheme Lattice is the ocular HUD and the wrist device is Anchor. Identifiers
   named `lattice-*` are bound by code, tests and QA scripts; rename player-facing text, not ids.
6. `unity/DESIGN.md:75` says the identity panel, compass and Field Notes stay during the lower-third dialogue. The code hides all
   six groups (`HudPresentation.cs:112`, comment at `:50-51`, test `InterfacePresentationTests.cs:78-89`). The code is the truth.

## 1. Document, panel and component wiring

| Fact | Value | Where |
|---|---|---|
| GameObject | `City HUD` with `UIDocument`, `CityHud`, `CombatHud`, `BurnHud`, `BurnInspect` | `A/Scenes/AthenHill.unity:254395-254401`, `:254478`, `:254509`, `:254527` |
| Source asset | `A/UI/CityHUD.uxml` (guid `77b8571506703e3fbb499a7aa9b8ae50`) | `AthenHill.unity:254442` |
| Panel settings | `A/UI/CityPanel.asset` (guid `4bc1f1accefee0d7cbcde3f9f654e033`) | `AthenHill.unity:254440` |
| UIDocument sort order | 0; world-space fields present but unused (`m_WorldSpaceSizeMode: 1`, 1920 x 1080) | `AthenHill.unity:254443-254447` |
| CityHud scene values | `tunnelSpeed 2`, `adaptive.quietSeconds 6`, `fadeIn .2`, `fadeOut .6`, `hurtHoldSeconds 6` | `AthenHill.unity:254419-254427` |
| One document for everything | HUD, start menu, pause, settings, dialogue, shop, pack, journal, map, slate, bench overlays, photo panel, developer clock all live in this one visual tree | `CityHUD.uxml:9-186`; `PhotoMode.cs:333-365`; `DeveloperTimeMenu.cs:44-47`; `AssemblySession.cs:209`; `BenchTutor.cs:101` |
| Script order | `CityHud`, `CombatHud`, `BurnHud` have no `DefaultExecutionOrder` and no `.meta` override (all 0); `FollowCamera.LateUpdate` is also order 0 (`FollowCamera.cs:86`). `LatticeWristVisuals` is 620, `PhotoMode` 1000. Relative order of the HUD's `LateUpdate` and the camera's is therefore not fixed by the project | grep of `DefaultExecutionOrder`; no `executionOrder:` other than 0 in `A/Scripts/**/*.meta` |

Root children in tree order (later draws on top):

1. `.low-vitality` (added to root, `SendToBack`) `CombatHud.cs:96`
2. `.damage-flash` (added to root, `SendToBack` first, so it ends above `.low-vitality`) `CombatHud.cs:94`
3. `#hud` `CityHUD.uxml:9`
4. `#startup-instance` → `#startup-screen` (template `StartupMenu.uxml`) `CityHUD.uxml:45`
5. `#shade` → `#modal` `CityHUD.uxml:46-47`
6. `#lattice-boot-overlay` `LatticeShell.cs:135-136`
7. developer clock tree (dev builds) `DeveloperTimeMenu.cs:45-47`; `photo-mode` panel `PhotoMode.cs:350-365`; bench overlays (not mapped).

`CombatHud.cs:94-96` order note: `flash` is sent to back, then `lowVitality` is sent to back, so `lowVitality` is first.

## 2. Visual tree of the HUD, by group

Conventions: **UXML** = `A/UI/CityHUD.uxml` line; **uss** = `A/UI/CityHUD.uss` line; **LT** = `A/UI/LatticeTerminal.uss` line.
Almost every UXML element carries `usage-hints="DynamicColor"` and decorative ones `picking-mode="Ignore"`.
`.panel` chrome is effectively: no image, `#0c1511` fill, 1 px `#77644a` border, padding 8/12 (uss:6 overridden by LT:27-33). The
nine-slice `Art/frame.png` and `Art/button.png` are no longer shown on HUD groups.

### 2.1 Identity and vitals (`#identity`, AdaptiveHud panel `Identity`)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#identity` | `panel`, `movable-window` (added in code) | UXML 10 | abs top 20 left 20 (uss:10); 238 wide, auto height, padding 8/10/6 (LT:81). `level-up` class toggled by CombatHud |
| heading row | `identity-heading` | UXML 11 | row, 20 px high (LT:82); inner wrapper is forced to a row (LT:305) |
| insignia | `insignia` | UXML 11 | `display:none` today (LT:85) |
| Label "COLONIST" | `identity-title` | UXML 11 | static text; mono 13 px (LT:17-22, 83) |
| Label "FREE COLUMN" | `muted identity-faction` | UXML 11 | static text |
| `#vitals` | none | UXML 12 | top and bottom rule (uss:15, LT:86) |
| vitality row | `vital-row` > Label `vital-label` "VITALITY" + `.meter` > `.vital-bar` + Label `vital-value` | UXML 13 | **no names**: CombatHud finds `.vital-bar` by class and the value by *index 0* of `.vital-value` (`CombatHud.cs:82-84`) |
| nano row | `vital-row` > Label "NANO" + `.meter` > `.nano-bar` + Label `vital-value` | UXML 14 | value is *index 1* of `.vital-value`; `.nano-bar.overclocked` (uss:22, LT:93) |
| `#survival-row` | `survival-row` > `#food-label` `survival-label`, `.meter.survival-meter` > `#food-bar` `food-bar`, `#water-label`, `.meter.survival-meter` > `#water-bar` `water-bar` | UXML 16 | uss:958-972, LT:307-312. `.low` / `.empty` on bar and label |
| `#xp-row` | `xp-row` > `#xp-level` `xp-label`, `#xp-meter` `meter xp-meter` > `#xp-bar` `xp-bar`, `#xp-value` `xp-value` | UXML 18 | uss:878-891, LT:88-90. `.xp-flash` on the row |
| Label "WARD" | `district-title` | UXML 20 | static |
| Label "Oasis city · Tir" | `muted district-subtitle` | UXML 20 | hidden while `#identity.level-up` (uss:887) |
| `#level-up-badge` | `level-up-badge` | UXML 20 | `display:none` by default (uss:886) |
| `#lattice-field-ncu` Label | none | **C#** `LatticeShell.cs:139-141` (appended to `#identity`) | text "NCU used / max" (`LatticeShell.cs:299-300`); style `Resources/LatticeShell.uss:3,10` |
| `#identity-drag-handle` | not created (identity is added without a grip) | `CityHud.cs:73` | drag by the frame |

### 2.2 Compass (`#compass`, panel `Compass`)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#compass` | `panel`, `movable-window` | UXML 22 | abs top 20, centred: 408 wide, margin-left -204, 34 high (uss:27, LT:94) |
| `#compass-track` | none | UXML 22 | `flex-grow:1; overflow:hidden` (uss:28) |
| pointer | `compass-pointer diamond` | UXML 22 | fixed at centre (uss:33) |
| 24 ticks | `compass-tick` (+ `major` every third) | **C#** `CityHud.cs:163` | `usageHints=DynamicTransform`, `left:0`, moved by `translate` |
| 24 labels | `compass-label` (+ `minor` when `i%6!=0`) | **C#** `CityHud.cs:164` | text set once: N NE E SE S SW W NW on every third, else "" |
| site markers | `compass-poi` + kind class (`waystation`, `gate`, …) + `cleared` | **C#** `CombatHud.cs:240-242`, lazily per `BermsCompassPoint` | uss:554-557 |
| `#compass-tracked` | `compass-tracked diamond`, `edge-left` / `edge-right` | **C#** `CombatHud.cs:152` | uss:741-743 |
| `#compass-poi-label` | `compass-poi-label`, `tracked` | **C#** `CombatHud.cs:150` (child of `#compass`, sits under it at top 49) | uss:558, 744 |

### 2.3 Field notes and utility strip (`#objective-box` + `#top-actions`, panel `FieldNotes`)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#objective-box` | `panel`, `movable-window` | UXML 23 | abs top 20 right 20 (uss:35); 268 wide (LT:98) |
| heading | `section-heading` > Label "FIELD NOTES" `small`, `.signal` | UXML 23 | |
| `#objective-title` | `objective-title` | UXML 23 | tracked mission title, upper case |
| `#objective` | none | UXML 23 | instruction text, wraps |
| progress row | `objective-progress` > `#progress` `muted small`, `#progress-marks` | UXML 23 | |
| `#mark0`…`#mark3` | `progress-mark` (+ `complete`) | UXML 23, then **rebuilt in C#** `CityHud.cs:316` (up to 8) | |
| `#top-actions` | `panel`, `movable-window` | UXML 24 | abs right 20; `top` set inline to `objective-box.yMax+7` (`CityHud.cs:78`); 268 x 29 (LT:102). **Picking is on** (it has buttons) |
| `#inventory-button` | `utility` (Button) | UXML 24 | → `session.Open(Inventory)` (`CityHud.cs:132`) |
| credit readout | `credit-readout` > `.mini-icon.coins-icon`, `#credits` | UXML 24 | |
| `#notes-button` | `utility` | UXML 24 | → `Open(Journal)`; tooltip text "Open journal · J" is asserted by a test |
| `#pause-button` | `utility` | UXML 24 | → `Open(Paused)` |
| `#top-actions-drag-handle` | `window-drag-grip` | **C#** `HudWindowLayout.cs:39-40` via `CityHud.cs:74` | |
| `.berms-objective`, `.berms-heading`, `.berms-objective-text` | | **styles only** (uss:562-564); no element is created in the files I read | unused today as far as I can see |

### 2.4 Notice, radio, toasts, prompt, captions (never fade)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#notice` (Label) | `panel`, `movable-window` | UXML 25 | abs top 65, 460 wide, centred (uss:59, LT:124); `top` inline = `radio.yMax+8` while a radio line is up (`CityHud.cs:268-273`) |
| `#radio` | `panel`, `movable-window` | UXML 26 | `display:none` default; top 65, 520 wide (uss:61, LT:120) |
| `.radio-heading` > `.radio-signal`, `#radio-speaker` `small radio-speaker` | | UXML 26 | speaker text = `SPEAKER · RADIO` |
| `#radio-text` | `radio-text` | UXML 26 | |
| `#interaction` (Button) | `movable-window` | UXML 29 | centred, 380 wide (uss:72), bottom 115 (LT:125); text = prompt; click = `session.Interact` (`CityHud.cs:132`) |
| `#interaction-drag-handle` | `window-drag-grip` | C# via `CityHud.cs:74` | |
| `#bark-caption` > `#bark-speaker` `bark-speaker`, `#bark-text` `bark-text` | | UXML 28 (or built by `BarkCaptionView.cs:17-24` if missing) | `display:none`; centred 760 wide, bottom 252 (uss:802); moved to top 68 at the bench (`AssemblyHud.uss:9`, asserted by `AssemblyBenchTests.cs:375`) |
| loot / XP toast | `panel loot-toast` > Label `small loot-toast-heading`, `.loot-toast-lines` > Labels `loot-toast-line` + `rarity-*` / `loot-toast-muted` / `-warning` / `-schematic` | **C#** `CombatHud.cs:133-135`, lines `:388-393` | right 20, 446 wide (uss:606); `top` inline = `top-actions.yMax+8` (`CombatHud.cs:137`) |
| search bar | `panel search-progress` > Label `search-progress-label`, `.search-progress-track` > `.search-progress-fill` | **C#** `CombatHud.cs:138-140` | centre, top 58 % (uss:614) |
| `#lattice-signal-diagnostic` | `terminal-mono` | **C#** `CombatHud.cs:129-130` | bottom 122, centred (`Resources/WorldMap/WorldMap.uss:104`) |
| exposed badge | `exposed-hit-badge` > Label | **C#** `CombatHud.cs:112-128`, **all inline styles** (top 38 %, 260 wide, red) | no USS at all |

### 2.5 Event log (`#chat`, panel `Log`)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#chat` | `panel`, `movable-window` | UXML 30 | abs bottom 20 left 20 (uss:73); 285 x 80, grows to 142 high on hover (LT:105, 322). Picking on |
| `#chat-heading` | `section-heading` > Label "LOCAL" `channel-title`, Label "EVENT LOG" `small muted` | UXML 30 | |
| `#log-scroll` (ScrollView) > `#log` (Label) | | UXML 30 | one Label holding all lines joined by `\n` |
| `#chat-footer` | `chat-footer` > `.mini-icon.talk-icon`, Label "Local transmissions" | UXML 30 | |

### 2.6 Hotbar (`#quickbar`, panel `Hotbar`)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#quickbar` | `movable-window` | UXML 31 | abs bottom 20, centred; 448 x 53 (uss:80, LT:109) |
| `#hotbar` | `panel` | UXML 31 | row (uss:81, LT:110) |
| `#slot1`…`#slot10` (Button) | `hotbar-slot`, `empty-slot`, `weapon-slot` (1, 2), `selected`, `slot-depleted`, `slot-unmounted` | UXML 32-41; **children rebuilt in C#** `HotbarView.Fill` (`HotbarView.cs:111-120`) | 42 high (LT:111) |
| per slot: Label | `keycap` | `HotbarView.cs:114` | "1"…"9","0" |
| per slot: art | `item-art` + the item's icon class | `HotbarView.cs:117` | 25 x 25 (LT:112) |
| per slot: Label "–" | `empty-slot-marker` | `HotbarView.cs:118` | when no icon |
| per slot: Label | `slot-label` | `HotbarView.cs:119` | short name |
| per slot: Label | `slot-count` (+ `slot-count-empty`) | `HotbarView.cs:43` | carried count, items only |
| `#quickbar-drag-handle` | `window-drag-grip` | C# via `CityHud.cs:74` | |

### 2.7 Key hints (`#key-hints`, panel `KeyHints`)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#key-hints` | `movable-window` | UXML 43 | abs right 20 bottom 24, row (uss:120; the compact `bottom:181` at uss:462 is cancelled by LT:317) |
| hint "E Interact", hint "J Journal" | `hint panel` > Label `hint-key` + Label | UXML 43 | static |
| `#hint-pause` (Button) | `hint` | UXML 43 | → `Open(Paused)` (`CityHud.cs:133`) |
| aim hint "RMB / Aim · LMB Fire" | `hint panel aim-hint` | **C#** `CombatHud.cs:101-103` (`SendToBack`) | |
| verbs hint "C Dodge · V Shove · Q EMP · X Overcharge" | `hint panel aim-hint` | **C#** `CombatHud.cs:104-106` | text rebuilt each frame while armed |
| ammo hint "T Ammo · STD" | `hint panel aim-hint` | **C#** `CombatHud.cs:107-110` | |
| `#key-hints-drag-handle` | `window-drag-grip` | C# via `CityHud.cs:74` | |

`aim-hint` has no USS rule in any sheet I searched; it only tags the element.

### 2.8 Crosshair, hit feedback, hurt feedback (CombatHud, never fade)

| Element | Classes | Created | Notes |
|---|---|---|---|
| crosshair | `crosshair` (+ `aiming`) > four `crosshair-tick up/down/left/right`, `crosshair-dot` | `CombatHud.cs:89-91` (child of `#hud`) | 36 x 36 at screen centre (uss:514-525) |
| hit marker | `hit-marker` (+ `critical` / `kill`) > four `hit-marker-arm ne/se/sw/nw` > `hit-marker-bar` | `CombatHud.cs:92-93` | 30 x 30 centre; `DynamicTransform` (uss:526-543) |
| damage flash | `damage-flash` | `CombatHud.cs:94` (child of **root**, behind `#hud`) | 46 px red border (uss:549) |
| low vitality | `low-vitality` > `low-vitality-mid` > `low-vitality-inner` | `CombatHud.cs:96` (child of root) | three nested border bands in place of a gradient (uss:544-548) |
| damage direction x4 | `damage-dir` > `damage-dir-arc` | `CombatHud.cs:146` | zero-size pivot at centre, rotated; arc 178 px out (uss:552, 560) |

### 2.9 World-anchored labels

| Element | Classes | Created | Parent |
|---|---|---|---|
| `#nametags` | none | UXML 27 | full-screen abs layer in `#hud` (uss:68) |
| one tag per `session.npcs` entry with a definition | `nametag`, `movable-window`, `nametag--quest` | `CityHud.cs:149-157` | `#nametags`; `DynamicTransform` |
| tag children | `diamond nametag-marker`; Label "!" `nametag-quest-mark`; Label `nametag-copy` ("Name\nRole") | `CityHud.cs:153-155` | |
| enemy bar per `FeralDroid.Active` | `enemy-bar` + `tier-easy/normal/danger` > `enemy-bar-fill`, Label `enemy-bar-name`, Label `lattice-threat` | `CombatHud.cs:476-482` | `#hud` |
| guidance label | `checkpoint-guidance` (+ `guidance--edge`) | `CombatHud.cs:131` | `#hud` |
| burn hazard tags | `burn-tag` (Label), one per known hazard | `BurnHud.cs:188` | `#hud` |

### 2.10 Burn-zone layer (`BurnHud`, never fades)

| Element | Classes | Created | Notes |
|---|---|---|---|
| `#burn-departure` | `panel burn-status` > Label `burn-zone` "WEST GATE · EXPEDITION", Label `burn-card-read` | `BurnHud.cs:57-60` | left 20; `top` inline = `identity.yMax+8` (`BurnHud.cs:78-83`); 264 wide (uss:851, LT:280) |
| `#burn-risk` | `panel burn-status` > Labels `burn-zone`, `burn-line` x2; `burn-gauge` (HEAT) > `burn-gauge-name`, `burn-track` > `burn-fill heat`; `burn-gauge` (NANITE DOSE) > … `burn-fill dose` | `BurnHud.cs:61-70` | same place as the departure card |
| inspection card | `panel burn-card` > `burn-card-title`, `burn-card-state`, `burn-card-read` | `BurnHud.cs:71` | centre, bottom 270 (uss:864) |
| work bar | `panel burn-work` > `burn-line`, `burn-track` > `burn-fill work` | `BurnHud.cs:72` | centre, bottom 208 |
| reticle read-out | `burn-reticle` > `burn-reticle-text`, `burn-track` > `burn-fill work` | `BurnHud.cs:73` | centre, 30 px below centre |
| death card | `panel burn-death` > `burn-death-title` "LOST IN THE BERMS", `burn-card-read` | `BurnHud.cs:74` | centre, top 22 % |

### 2.11 Minimap (`MinimapView`, own fade rule)

`#minimap` `.lattice-minimap` `.movable-window` > `#minimap-title` `terminal-mono` "SURVEY", `#minimap-viewport` (> canvas layers,
`#minimap-bearing`), `#minimap-status`; plus `#minimap-drag-handle`. Created `A/Scripts/Map/MinimapView.cs:31-46`, child of `#hud`,
right 16 bottom 75, 218 wide (`Resources/WorldMap/WorldMap.uss:48-58`). Built from `CityHud.cs:116`
(`worldMap.AttachMinimap(windowLayout)`), ticked from `A/Scripts/Map/WorldMap.cs:83`.

### 2.12 Things in the same tree that are not HUD (for orientation)

`#startup-screen` (SYSTEM), `#shade` > `#modal` with `#settings-panel`, `#modal-scroll` > `#dialogue-panel`, `#shop-panel`,
`#fabricator-panel`, `#inventory-panel`, `#grid-panel` (+ `#tunnel`), `#pause-panel`, `#text-panel`, `#journal-panel`, `#stash-panel`,
`#loot-panel`, `#rest-panel`; `#modal-notice`; modal footer (`CityHUD.uxml:46-186`). `LatticeShell` inserts `#lattice-status` at the top
of `#modal` and `#lattice-dock` at its bottom (`LatticeShell.cs:51-62`). `#modal` is itself a movable window (`CityHud.cs:73`).

## 3. Who updates what, how often, and what shows or hides it

Two update paths exist and they are not interchangeable:

- **`CityHud.Refresh()`** (`CityHud.cs:326-471`) is **event-driven**: it is subscribed to `session.Changed` (`:166`) and
  `journal.Changed` (`:130`), and called directly by `DeveloperTimeMenu.cs:99` and `PhotoMode.cs:217,321`. `session.Changed` fires on
  state changes, every log line, notices appearing and expiring, radio line changes, character changes, settings changes
  (`GameSession.cs:39,137,169,170,806-813`).
- **`LateUpdate`** in `CityHud` (`:472-501`), `CombatHud` (`:175-227`) and `BurnHud` (`:88-140`) runs **every frame**.

| Group | Method | Reads | Cadence | Visibility rule |
|---|---|---|---|---|
| Whole `#hud` | `CityHud.Refresh` `:336` | `session.State`, `HasStarted` | on event | `display` flex once the game has started; `SetEnabled(false)` whenever state is not Play (except the bench). Disabled HUD is still drawn at full opacity (uss:5). PhotoMode sets every root child to `display:none` (`PhotoMode.cs:303-314`). Root class `assembly-open` hides quickbar, key hints, chat, compass, identity, top actions and nametags (`AssemblyHud.uss:4-5`, toggled `AssemblyHud.cs:122`) |
| Vitality, nano bars and values | `CombatHud.LateUpdate` `:178-183` | `combat.Health.Fraction/Current/max`, `combat.Nano`, `combat.Stats.nanoMax`, `combat.Overclocked` | every frame (text rebuilt every frame) | follows `#identity` |
| Food, water | `CombatHud.UpdateSurvival` `:156-168` | `session.Survival.Enabled`, `Model.Food/Water` (0-100), `FoodLevel/WaterLevel` | every frame | row hidden when `CityCatalog.survival.enabled` is off |
| Level bar, badge | `CombatHud.UpdateExperience` `:343-364` | `CharacterModel.Level`, `Experience`, `Data.experiencePerLevel`, `AttributePoints`, `SkillPoints` | every frame, writes only on change | row hidden when there is no character; `.xp-flash` 4 Hz for `levelFlashSeconds` (steady under Reduced Motion); badge rule `LevelBadge` `:369` |
| NCU label | `LatticeShell.Refresh` `:299-300` | `LatticeModel.CapacityUsed/Max` | on event (called from `CityHud.Refresh` `:422`) | follows `#identity` |
| Compass ticks | `CityHud.UpdateCompass` `:655-668` | `worldCamera.transform.eulerAngles.y` | every frame | panel `Compass` (only hides in lower third and boot) |
| Compass site markers, tracked marker, label | `CombatHud.UpdateCompassPoints` `:228-279` | `BermsCompassPoint.All`, `combat.InBerms`, `session.Journal.Tracked.target/targetLabel/title` | every frame | sites only in play in the Berms, within `maxDistance`, more than 6 m away, within ±92°; tracked marker whenever a target exists in play |
| Field notes text, marks | `CityHud.UpdateObjective` `:306-319` | `journal.Tracked` (`title`, `objective`, `steps`, `StepsDone`) | on event | panel `FieldNotes` |
| Credits | `CityHud.Refresh` `:352` | `session.Shop.Credits` | on event | panel `FieldNotes` |
| Notice | `CityHud.Refresh` `:340` | `session.notice` | on event | shown only in Play and while non-empty; lifetime 4-10 s set in `GameSession.Notify` `:807` (unscaled time) |
| Radio | `CityHud.Refresh` `:341-344` | `session.RadioLine.Showing/Text/Speaker` | on event; the queue ticks in `GameSession.Update` `:170` only during Play | shown when started and a line is showing |
| Event log | `CityHud.Refresh` `:354` | `session.Log` (max 16 lines, `GameSession.cs:813`), `LogRevision` | on event when the revision changes; scrolls to the end on the next schedule tick | panel `Log` |
| Hotbar | `HotbarView.Refresh` `:29-51`, called from `CityHud.Refresh` `:353` | `session.Quickbar`, `session.Character.Equipped`, `session.Shop.Spec/Quantity`, `session.Carry`, `combat.Armed/ActiveSlot`, `session.Device` | **on event only** | panel `Hotbar` (never fades in Adaptive) |
| Interaction prompt | `CityHud.LateUpdate` `:484` | `session.Prompt` (`GameSession.cs:177`: nearest NPC, Lattice Jack, Ring Gate, `WorldInteractable`) | every frame | shown while the prompt is non-empty (Play only) |
| Key hints (static) | none | | | panel `KeyHints` |
| Aim, verbs, ammo hints | `CombatHud.LateUpdate` `:189-206` | `combat.Armed`, cooldowns, `ActiveWeaponUsesAmmo`, `ActiveAmmo`, `ActiveAmmoCount` | every frame | play and armed |
| Crosshair | `CombatHud.LateUpdate` `:187` | `combat.Armed`, `combat.Aiming` | every frame | play and armed |
| Hit marker | `CombatHud.OnHitLanded` `:310-318` (event `combat.HitLanded`) + `UpdateHitFeedback` `:330-335` | `HitMarkerState` | event + every frame | Settings › Controls › Hit markers (`:309`) |
| Low vitality edge | `CombatHud.UpdateHitFeedback` `:336-339` | `Health.Fraction` vs `lowVitalityThreshold` .35 | every frame | play and alive; pulse held steady under Reduced Motion |
| Damage flash | `combat.Hurt` `:144` + `LateUpdate` `:214-215` | hit amount | event + every frame | opacity only |
| Damage direction | `combat.HurtFrom` → `ShowDamageDirection` `:281-289`, `UpdateDamageDirections` `:290-302` | attacker position, camera forward | every frame | opacity |
| Exposed badge | `combat.ExposedHit` `:303-307`, `LateUpdate` `:207-213` | | 1.6 s | play |
| Enemy bars | `CombatHud.UpdateBars` `:474-521` | `FeralDroid.Active`, `Health`, `State`, `BarAnchor`, `DroidThreat.Tier` (every .75 s), `LatticeCapability.ThreatAnalysis` | every frame | play, engaged, on screen, within `enemyBarDistance` 32 m |
| Guidance label | `CombatHud.UpdateGuidance` `:407-446` | `Journal.Tracked.target/droid/targetLabel` | every frame | play; on screen within 60 m, or edge-pinned within 400 m |
| Nametags | `CityHud.LateUpdate` `:487-500` | `session.npcs`, `session.Spoken`, `session.Nearest`, camera | every frame | Play, in view, within 34 m (80 m when still to meet), line of sight, and not the prompted NPC |
| Loot / XP toast | `crafting.Collected` → `ShowPickup` `:395-404`; `combat.ExperienceAwarded` → `ShowExperience` `:371-386` | | event; hidden after `toastSeconds` 4.5 | not gated by state |
| Search bar | `CombatHud.LateUpdate` `:217-219` | `SalvageNode.Searching` | every frame | play |
| Signal diagnostic | `CombatHud.LateUpdate` `:222-224` | `session.Map.Sensors.Diagnostic` | every frame | play, not photo mode |
| Bark caption | `BarkDirector` `Update` (`BarkDirector.cs:118-139`) → `BarkCaptionView.Show/Hide` | bark line, `BarkDirector.CaptionsEnabled` | on bark | play only; Settings › Bark captions |
| Burn panels | `BurnHud.LateUpdate` `:88-140` | `Expedition`, `BurnZone.Current`, `BurnInspect`, `BurnSalvage.Current` | text every .15 s, departure brief every 1 s, rest every frame | play; `#burn-risk` outside in the Berms; `#burn-departure` within 12 m of the gate inside |
| Minimap | `MinimapView.Tick` `:54-131` | `LatticeModel.Tier(Minimap)`, player XZ, camera heading, tracked marker, sensors | redraw every .10 s, contacts .30 s | needs the Minimap capability, Play, not photo mode; own fade (below) |
| Lattice boot reveal | `CityHud.UpdatePanels` `:540-557` | `session.BootElapsed` | per stage | identity at stage 1, compass 2, field notes 3 (`#top-actions` stays hidden), hotbar 4; log and key hints hidden |

### 3.1 Adaptive mode, exactly

- Setting: `GameSettings.Interface.mode` (0 Full, **1 Adaptive is the default**), PlayerPrefs key `AthenHill.Settings.v1.Interface`
  (`GameSettings.cs:33-45,87,107-110,163-170`). `CityHud.Mode` falls back to Adaptive with no session (`CityHud.cs:58`).
- Model: `AdaptiveHudModel` (`HudPresentation.cs:91-137`), pure and unit-tested. Panels: `Identity, FieldNotes, Log, KeyHints, Hotbar,
  Compass` (`:93`). `Hotbar` and `Compass` are not adaptive (`:105`).
- Panel → elements (`CityHud.cs:80-85`): Identity → `#identity`; FieldNotes → `#objective-box` + `#top-actions`; Log → `#chat`;
  KeyHints → `#key-hints`; Hotbar → `#quickbar`; Compass → `#compass`.
- Target (`HudPresentation.cs:110-118`): lower-third dialogue → 0 for **all six** in either mode; else non-adaptive panel or Full
  mode → 1; else window open, combat or Left Alt → 1; KeyHints with a prompt → 1; Identity with `vitalsActive` → 1; else 1 only within
  `quietSeconds` of the panel's last wake.
- Wakes (`CityHud.cs:568-583`): Identity on any change of rounded hp, nano, max hp, max nano; FieldNotes when the text of
  `#objective-title`, `#objective`, `#progress` or `#credits` changes; Log when `LogRevision` changes. **Food, water, XP and NCU
  changes wake nothing.**
- Frame flags (`CityHud.cs:584-589`): `combat` = weapon drawn or overcharge, or hurt in the last `hurtHoldSeconds`; `windowOpen` =
  state not Play; `altHeld` = `GameInput.CursorFreed`; `vitalsActive` = overclock, overcharge or health ≤ 35 %.
- Application (`CityHud.cs:592-602`): alpha ≥ 1 clears the inline `opacity` and `visibility`; below that it sets `opacity`, and
  `visibility:hidden` under .001, so a hidden panel takes no pointer input. Fades .2 s in, .6 s out; Reduced Motion cuts
  (`HudPresentation.cs:130`).
- Never faded: crosshair, hit markers, enemy bars, nametags, guidance, radio, notice, toasts, prompt, captions, burn panels.
- Minimap has its own rule: `MinimapPresentation` (`HudPresentation.cs:68-85`), fixed 6 s quiet time, woken by moving 2 m, turning
  14°, a tracked-marker change, a signal change or a hit; held by Left Alt or a drawn weapon (`MinimapView.cs:83-99`).

### 3.2 Conversation

`CityHud.UpdateDialogueLayout` (`:511-524`, run from both `Refresh` and `LateUpdate`) picks `DialogueLayout` with
`DialogueLayoutRule.Choose` (`HudPresentation.cs:27-33`). Lower third toggles class `dialogue-lower-third` on `#shade`, holds `#modal`
at its authored place (`HudWindowLayout.Hold`), and makes every HUD panel fade out. Dialogue itself is `#modal` content, not a HUD
group.

### 3.3 Focus and input guards owned by CityHud

- Everything under `#hud` is made non-focusable with `tabIndex -1`, re-applied whenever a HUD scroll view re-lays out and on every
  state change (`CityHud.cs:101-103,193-198,437`).
- `NavigationMoveEvent` and `NavigationSubmitEvent` are swallowed at the root (trickle-down) in Play and Assembly
  (`CityHud.cs:97-98,200-233`).
- `session.input.PointerOverUi = PointerOverControls` (`:88,292-300`): true while dragging a window or when the element under the
  mouse, or any ancestor, is a `Button`, a `ScrollView` or has class `movable-window`. Used by `GameInput.Zoom` (`GameInput.cs:36`).
- `session.input.MenuPopupOpen` (`:89,291`), `session.AppKeyboardBusy` (`:124,274-279`), `session.LockKeyOwned` (`:125-126`).
  `DeveloperTimeMenu` wraps the first two a frame later (`DeveloperTimeMenu.cs:35-64`).

## 4. Layout system

### 4.1 Panel settings (`A/UI/CityPanel.asset`)

| Setting | Value | Line |
|---|---|---|
| `m_RenderMode` | 0 (screen-space overlay; no target texture `:17`) | 18 |
| `m_ScaleMode` | 2 = Scale With Screen Size | 21 |
| `m_ReferenceResolution` | 1920 x 1080 | 27 |
| `m_ScreenMatchMode` | 0 = Match Width Or Height | 28 |
| `m_Match` | 0.5 | 29 |
| `m_SortingOrder` | 0 | 30 |
| `m_VertexBudget` | 20000 | 36 |
| dynamic atlas | 1024 to 4096, max sub-texture 512 | 39-43 |
| `themeUss` | Unity default runtime theme (`Assets/UI Toolkit/UnityThemes/UnityDefaultRuntimeTheme.tss`) | 15 |
| `textSettings` | none (Unity's default panel text settings) | 54 |
| `forceGammaRendering` | 0 | 53 |

Consequences: at any 16:9 size the panel is exactly 1920 x 1080 units (4K is 2x, 720p is 0.667x). At other aspects the panel is
`width / scale` wide with `scale = sqrt((w/1920)*(h/1080))`: 1600 x 1200 gives about 1663 units wide.

### 4.2 How positions are authored

- `#hud` is absolute and full-panel (uss:4). Every HUD group is **absolutely positioned** against a corner or the centre line with
  `left:50%` and a negative `margin-left` (uss:10, 27, 35, 44, 59, 61, 72, 73, 80, 120, 802; LT:81-125). Inside a group, layout is flex.
- Four positions are set **inline from another element's geometry**, so they follow restyling but break if the anchor element is
  removed: `#top-actions.top = objective-box.yMax + 7` (`CityHud.cs:77-78`); `#notice.top = radio.yMax + 8` (`CityHud.cs:268-273`);
  loot toast `top = top-actions.yMax + 8` (`CombatHud.cs:136-137`); burn cards `top = identity.yMax + 8` (`BurnHud.cs:62-66,78-83`).
- The minimap avoidance for the guidance label reads `#minimap` bounds (`CombatHud.cs:447-457`).

### 4.3 Compact and small-window arrangements

Set in `CityHud.UpdateWindowSize` (`:320-325`), run on root geometry change and when `Screen.width/height` change (`:75,478`):

- `compact` on root when `root.resolvedStyle.width < 1780` **panel units**. With the scale rule above this never happens at 16:9; it
  happens on narrower aspects.
- `small-window` on root when `Screen.width < 1500 || Screen.height < 900` **screen pixels**. Its job is to keep text near a fixed
  physical size when the panel is scaled down: e.g. vitals labels 11 → 16 px (LT:154-155), identity 238 → 314 wide (LT:151).
- After the LatticeTerminal pass most `compact` geometry is neutralised by paired selectors (`#identity, .compact #identity`, LT:81,
  94, 98, 102, 105, 109, 120). What `compact` still changes for the HUD: `#objective` 14 px (uss:459), progress-mark spacing (uss:460),
  utility padding (uss:464), `#bark-caption` 640 wide (uss:805), loot toast 380 wide (uss:612), lower-third response column (LT:138).
- `small-window` rules touching the HUD: uss:67, 468-474, 542-543, 559, 561, 598, 613, 618, 806-807, 889-891, 970-972; LT:151-160,
  310-312; `WorldMap.uss:91-98,131-132`.
- `DeveloperTimeMenu.cs:111` applies its own `small-window` to its panel.

### 4.4 Larger Text

`Settings › Controls › Interface text: Compact / Larger` (`SettingsPanel.cs:79`) → `Interface.largeText` → root class
`lattice-large-text`, applied only in `CityHud.Refresh` (`:330`). HUD rules: `#objective`, `#log`, `.radio-text` 21 px (LT:323);
`.hint` 38 high, 19 px (LT:324); minimap labels (`WorldMap.uss:100-101`). Dialogue and modal content have more (LT:161-162, 232-234,
299-300, 338-340, 350; `LatticePack.uss:110-113`; `LatticeShell.uss:27`). **Not enlarged:** identity and vitals, compass, hotbar,
nametags, notice, bark captions, enemy bars, guidance, toasts, burn panels.

### 4.5 Movable groups (`HudWindowLayout`)

Registered in `CityHud.Start`:

| Id | Grip | World-anchored | Line |
|---|---|---|---|
| `identity`, `compass`, `objective-box`, `chat`, `notice`, `radio`, `modal` | no | no | `CityHud.cs:73` |
| `quickbar`, `top-actions`, `interaction`, `key-hints` | yes (`#<id>-drag-handle`, `.window-drag-grip`) | no | `CityHud.cs:74` |
| `nametag-<npc definition id>` | no | **yes** | `CityHud.cs:156` |
| `minimap` | yes | no | `MinimapView.cs:46` |

Behaviour:

- `Add` (`HudWindowLayout.cs:32-45`) adds class `movable-window`, **forces `pickingMode = Position`** on the group (overriding the
  UXML's `picking-mode="Ignore"`), adds a `WindowDrag` manipulator.
- Drag starts on left button unless the pointer is over a Button, ScrollView, Scroller, Slider, `.unity-base-field` or
  `.no-window-drag`; a grip or Ctrl-drag overrides that; `.ctrl-click-control` opts out of Ctrl-drag (`:124-142`). The window is
  brought to front, the pointer captured, class `window-dragging` added.
- Placement is a **`style.translate`** over the authored layout, never a change of `left/top` (`:169-173`, comment `:8-9`).
- **Saved:** PlayerPrefs key `AthenHill.HudLayout.v1.<id>` (`AthenHill.HudLayout.v1.QA.<id>` in a debug build started with
  `--athen-qa`, `:26-28`), value `JsonUtility` of `{x,y}` (`:69,194-195`). For screen groups x and y are **fractions 0..1 of the free
  travel** inside an 8 px edge margin (`:161,181,194`), so a saved place survives a resize and a size change of the group. For
  world-anchored tags x and y are a **pixel offset in panel units** from the computed position (`:103,179,194`).
- Re-applied on root or window geometry change (`:61,158,174-183`); skipped while `display:none`.
- `Hold(window,true)` zeroes the offset and blocks dragging without forgetting the placement (`:56-59,82-89`); used for `#modal` in
  the lower-third dialogue (`CityHud.cs:522`).
- **Reset:** Pause › "Reset UI positions" (`#reset-ui`, `CityHUD.uxml:175`) → `windowLayout.Reset()` + notice (`CityHud.cs:143`):
  deletes every key and zeroes every offset (`HudWindowLayout.cs:47-52,197`).
- Any state change cancels a drag in progress (`CityHud.cs:332`).

### 4.6 Stylesheets on this root

| Sheet | How attached | HUD relevance |
|---|---|---|
| `A/UI/CityHUD.uss` | `CityHUD.uxml:3` | base geometry, item icon classes, combat, burn, survival, XP |
| `A/UI/MerchantPanel.uss` | `:4` | none |
| `A/UI/EquipmentIcons.uss` | `:5` | icon atlas classes |
| `A/UI/LatticeTerminal.uss` | `:6` | **effective HUD chrome, sizes, mono font, colour variables** (`--terminal-*`, LT:2-16) |
| `A/UI/LatticePack.uss` | `:7` | pack only |
| `A/Resources/LatticeShell.uss` | `LatticeShell.cs:48-49` | `#lattice-field-ncu`, boot overlay |
| `A/Resources/WorldMap/WorldMap.uss` | `WorldMapPanel.cs:40-41` | minimap, `#lattice-signal-diagnostic`, `.lattice-threat` |
| `A/Resources/Slate/Slate.uss` | `SlatePanel.cs:38-39` | none found |
| `A/Data/Assembly/AssemblyHud.uss` | `AssemblyHud.cs:46` | `.assembly-open` hides HUD groups, moves captions |
| `A/Scripts/Assembly/Tutor/BenchTutor.uss` | `BenchTutor.cs:331,396` | bench only |

## 5. Fonts

| Font | File | Referenced | Used for |
|---|---|---|---|
| "ColonySans" = **Liberation Sans Narrow** (import `fontNames`, `A/UI/Art/ColonySans.ttf.meta`; licence `A/UI/Art/FONT-LICENSE.txt`) | `A/UI/Art/ColonySans.ttf` (112 KB) | `:root { -unity-font: url("Art/ColonySans.ttf"); -unity-font-definition: initial; }` `CityHUD.uss:2`; again on the pack search input `CityHUD.uss:211` | everything by default |
| Liberation Mono Regular | `A/UI/Art/LiberationMono-Regular.ttf` (320 KB) | `LatticeTerminal.uss:17-22` (selector list), `:268` | `.terminal-mono`, `#modal-title`, `.objective-title`, `.identity-title`, `.compass-label`, `.vital-label`, `.vital-value`, `.xp-label`, `.xp-value`, `.keycap`, `.slot-count`, `.radio-speaker`, merchant numbers |
| Liberation Mono Bold | `A/UI/Art/LiberationMono-Bold.ttf` (308 KB) | `LatticeTerminal.uss:23-26` | `#modal-title`, `.slot-count` |

- All three are plain TTF `Font` assets referenced with `-unity-font`. There is **no `FontAsset`, no SDF asset, no
  `PanelTextSettings`** (`CityPanel.asset:54`), and no font is set from C# (grep for `unityFont`, `FontAsset`, `FontDefinition`
  in `A` finds nothing). `-unity-font-definition: initial` is written beside each `-unity-font` so the theme's font definition does
  not win.
- Base size: `:root` 16 px in `CityHUD.uss:2`, overridden to **13 px** by `LatticeTerminal.uss:15`. `unity/DESIGN.md` records the
  target as 13 physical pixels for table values at 1080p and 720p.
- Recorded gotchas:
  - `CityHud.cs:158-159`: compass lettering is created once and moved with `translate`, because "reassigning labels at every
    15-degree boundary fragmented the UI vertex pages".
  - `CombatHud.cs:437`: the edge-guidance arrows use U+25C4, U+25BA, U+25B2, U+25BC because "the HUD font has these four". A new
    font must contain them or the arrows vanish.
  - Text measurement is used nowhere: no `MeasureTextSize` call exists in `A/Scripts`. Label positions that need a width use fixed
    boxes instead (nametag 200 wide, enemy name 160, guidance 170, `compass-label` 34 with `x-17`).
  - `-unity-font-style: bold` is used on `.slot-count` (uss:85), `.burn-zone` (uss:852) and others with a regular TTF; under
    LatticeTerminal `.slot-count` is switched to the real bold file and its style reset to normal (LT:23-26).
  - Characters in authored HUD text that a replacement font must cover: `·` (U+00B7), `–` (U+2013), `×`, `…`, `›`, `−` (U+2212 in
    the fabricator deltas), `↑↓→` in footers (`CityHud.cs:370,403`).

## 6. World-anchored labels: the exact conversion

All four use the same call, in the HUD's `LateUpdate`, with the scene's gameplay camera (`CityHud.worldCamera` /
`CombatHud.worldCamera`; `BurnHud` falls back to `player.view`, `BurnHud.cs:183`):

```
Vector2 p = RuntimePanelUtils.CameraTransformWorldToPanel(root.panel, world, worldCamera);
element.style.left = p.x - dx;   element.style.top = p.y - dy;
```

`p` is in panel units with the origin at the panel's top-left. It is written straight into `style.left/top`, which is only correct
because the parent (`#hud`, and `#nametags` inside it) is absolute at 0,0 and fills the panel (uss:4, 68). On-screen tests use
`worldCamera.WorldToViewportPoint(world)` first.

| Label | World point | Offset | Visible when | Code |
|---|---|---|---|---|
| NPC nametag | `npc.transform.position + up * 2.15` | `left = x - 28`, `top = y - 30` (the diamond sits on the point; text runs right, 200 wide) | Play; `z>0`, viewport x and y strictly inside 0..1; distance to the player < 34 m (80 m `QuestTagRange` when the NPC is still to meet); not the NPC named by the prompt; `InSight` | `CityHud.cs:488-500`, `:503` |
| ... line of sight | ray from camera to the point, length − 0.1, mask `session.follow.worldMask` (else all but layer 8), triggers ignored, up to 8 hits; any hit not under the player's transform hides the tag | | | `CityHud.cs:644-654` |
| ... player offset | `translate` from `HudWindowLayout`, saved per NPC id (panel units) | | | `HudWindowLayout.cs:103,179` |
| Enemy bar | `droid.BarAnchor` | `left = x - 56`, `top = y - 14` (bar 112 wide; name label 11 px above; threat label 34 px above) | play; engaged (damaged, or state not Idle/Returning) and alive; viewport inside 0..1; within 32 m | `CombatHud.cs:497-503` |
| Guidance label, on screen | `target.position + up * 1.8`, or `droid.BarAnchor + up * .45` when the target is that droid | rect `(x - 85, y - 24, 170, 24)`, then pushed above any overlapping visible nametag (`AvoidNametags` `:459-473`) and off the minimap (`AvoidMinimap` `:447-457`) | play; viewport `z>0`, x in .05 to .95, y in .08 to .92; distance < `guidanceRange` 60; hidden when the tracked droid's own bar is showing | `CombatHud.cs:407-429` |
| Guidance label, edge-pinned | same point | direction `dir = (vp.x-.5, vp.y-.5)`, negated when behind; `k = min(.42/|dir.x|, .38/|dir.y|)`; `at = (.5,.5) + dir*k`; `left = clamp(at.x*W - 85, 8, W-178)`, `top = clamp((1-at.y)*H - 12, 90, H-140)` with `W,H = root.layout` size (fallback 1920 x 1080); text gets an arrow glyph | off screen and distance < `edgeGuidanceRange` 400 | `CombatHud.cs:430-442` |
| Burn hazard tag | `hazard.Focus + up * .8` | `left = x - 40`, `top = y - 10` (80 wide) | play; `z>0`, x in .04 to .96, y in .12 to .90; within `tagRange` 18 m | `BurnHud.cs:185-198` |

Not world-anchored but camera-driven:

- **Compass:** `x = trackWidth*.5 + DeltaAngle(cameraYaw, i*15) * (trackWidth/190)`, i.e. 190° across the track, north = world +Z;
  tick `translate.x = x`, label `translate.x = x - 17` (`CityHud.cs:655-668`). Site markers use the same scale with `- 5`, the tracked
  marker `- 7` and a clamp to ±88° (`CombatHud.cs:244-250,263-269`). Bearings to targets are from the **player**, heading from the
  **camera**.
- **Damage direction:** `rotate = SignedAngle(cameraForwardXZ, attacker - player, up)` on a pivot at screen centre
  (`CombatHud.cs:290-302`).
- **Bark caption:** fixed strip, no conversion (section 0, point 2).

Nametags and enemy bars are found by `CombatHud.AvoidNametags` through `style.left.value.value` / `style.top.value.value`
(`CombatHud.cs:468`): it reads the inline pixel values. A nametag positioned any other way (translate, percentages) breaks that
declutter silently.

## 7. Public API of `CityHud` and its callers

| Member | Kind | Callers outside `CityHud.cs` |
|---|---|---|
| `session` (`:12`) | serialized field | `DeveloperTimeMenu.cs:43,60,85-87,98,116-118`; scene wiring `AthenHill.unity:254419`; `Editor/CreateCityLoop.cs:40` |
| `worldCamera` (`:13`) | serialized field | `Editor/DayNightPass.cs:58,61`; `Editor/CreateCityLoop.cs:40` |
| `tunnelSpeed` (`:14`) | serialized field | none |
| `characterPreview` (`:35`) | serialized field | `Editor/CharacterPreviewInstaller.cs:78` |
| `adaptive` (`:54`), `hurtHoldSeconds` (`:56`) | serialized | scene values only |
| `Slate` (`:45`) | property | none found |
| `Layout` (`:57`) | property | none found (reported through `Qa`) |
| `Mode` (`:58`) | property | none found |
| `InventoryColumns()` (`:191`) | method | none found |
| `Refresh()` (`:326`) | method | `DeveloperTimeMenu.cs:99`; `PhotoMode.cs:217,321`; `session.Changed`, `journal.Changed` |
| `IsDisplayedIn(v,stopAt)` (`:259`) | static | `InterfacePresentationTests.cs:144-145` |
| `QuestTagRange` (`:503`) | const 80 | none found |
| `Qa()` (`:605`) | static | `NativeQa.cs:204` → `snapshot.json` key `hud` |

The component is also used as **the way to find the UI document**: `FindAnyObjectByType<CityHud>().GetComponent<UIDocument>()` in
`BenchTutor.cs:101,234,280`, `BenchVoice.cs:94`, `AssemblySession.cs:209`, `BarkDirector.cs:146-148`, `PhotoMode.cs:99,333-334`,
`DeveloperTimeMenu.cs:44`. `NativeQa.cs:41` instead takes `FindAnyObjectByType<UIDocument>()`.

`Qa()` output shape (`CityHud.cs:606-643`), read by `unity/tools/check_showcase_interface.py`, `check_playtest_ui_native.py`,
`check_showcase_camera.py`, `check_lattice_navigation.py` and others: `dialogueLayout`, `shadeDimmed`, `modalHeld`, `interfaceMode`,
`conversationCamera`, `conversationCameraSetting`, `barkCaptions`, `hidden[]`, `opacity{identity,fieldNotes,log,keyHints,hotbar,compass}`,
`quietSeconds`, `topCentre{radio,notice,depth}`, `playtest{panel,modal,stash{…},loot,locks,xp{shown,bounds,level,value,badgeShown,badge,identity}}`.

Related public surfaces the HUD relies on (not CityHud's, but part of the contract):

- `HotbarView.Describe / MarkCarry / Fill / ProgramUnavailable / ShortName` are static and reused by the pack's HOTBAR strip
  (`PackPanel.cs:185-193`); `HotbarDrop` is the drop-target marker read by `CharacterLoadoutPanel.cs:736,748`.
- `HotbarModel` is the saved state: `WardSaveData.hotbar` (`Save/WardSaveData.cs:29`), captured `WardSaveGame.cs:118`, restored `:165`;
  keys read in `GameSession.cs:162` from input actions `Slot1`…`Slot0`.
- `CombatHud` public: `MarkerShown`, `Markers`, `LowVitality`, `TicksPlayed`, `LevelBadgeShown`, `ExposedIndicatorShown`,
  `FormatAmmoHud`, `ExperienceFraction`, `LevelBadge`, `TierShown` (`CombatHud.cs:36-39,54,58-60,366,369,523`).
- `BurnHud` public: `StatusShown`, `CardShown`, `DeathShown` (`BurnHud.cs:27-29`).
- `GameSession`: `Notify` (130 call sites in 37 files), `Radio` (19 in 7), `Record` (7 in 4), `Prompt`, `RadioLine`, `Log`,
  `LogRevision`, `notice`, `Changed`, `UseHotbar` (`GameSession.cs:72-77,177,589,807-813`).

## 8. Custom drawing today

**Nothing in the HUD uses `generateVisualContent`, `Painter2D` or a custom mesh.** Every HUD shape is a box: bars are nested
elements with a percentage width, the crosshair is five boxes, the hit marker four rotated boxes, the vignette three nested borders,
diamonds are `Art/diamond.png` or a box with `rotate: 45deg`, the tunnel is four bordered boxes resized per frame
(`CityHud.cs:481-483`).

The only uses in the project are inside windows, plus the minimap:

| Where | What |
|---|---|
| `A/Scripts/Map/WorldMapRenderer.cs:35,39,40,136-342` | map schematic, ink, marks, sensors (Painter2D). **The HUD minimap reuses this renderer** (`MinimapView.cs:41`), so it is the one Painter2D surface visible during play |
| `A/Scripts/CharacterLoadoutPanel.cs:331-365` | body-map leader lines |
| `A/Scripts/LatticeShell.cs:99,175-179` | filament on the implant scan |
| `A/Scripts/Journal/FreightSketch.cs:14,30-32` | journal sketch |

There is no UI shader and no render-texture UI in the HUD; `A/Shaders` was not needed to draw any of it.

## 9. Tests in scope and what they pin

| Test | Pins |
|---|---|
| `HudPanelsTests.UxmlKeepsEveryNamedControlTheCodeBinds` (`:33-41`) | names in the cloned `CityHUD.uxml`: `fab-recipe-list`, `fabricator-ingredients`, `fab-slots`, `fab-stats`, `fabricator-recipe`, `fab-description`, `fab-reason`, `fabricator-stat`, `fabricator-craft/fit/remove`, `close`, merchant names |
| `HudPanelsTests` others (`:43-149`) | fabricator, merchant, loadout and journal panels build on a **detached clone** of the UXML with no panel and no CityHud |
| `InterfacePresentationTests.UxmlKeepsTheNamesTheHudBinds` (`:211-218`) | elements `shade, modal, identity, objective-box, top-actions, chat, key-hints, quickbar, dialogue-panel, dialogue-line, dialogue-responses, radio, notice`; Labels `objective-title, objective, progress, credits, dialogue-text, modal-title, modal-subtitle`; Buttons `choice0..3` inside `dialogue-responses`; `dialogue-text` inside `dialogue-line` |
| `InterfacePresentationTests` adaptive block (`:66-154`) | `AdaptiveHudModel` timing and the id list `identity, fieldNotes, log, keyHints, hotbar, compass` in that order |
| `InterfacePresentationTests` layout block (`:26-64`) | `DialogueLayoutRule.Choose`, `Grace`, `NamePlateSubtitle`, ids `lowerThird/centred/none` |
| `InterfacePresentationTests.HeldWindowSitsAtItsAuthoredPlaceUntilReleased` (`:219-235`) | `HudWindowLayout.Add/Hold/Held`, key prefix `AthenHill.HudLayout.v1.` |
| `InterfacePresentationTests` settings (`:156-208`) | `InterfaceOptions` defaults, Settings rows `conversation-camera`, `interface-mode` (choices Full, Adaptive), `bark-captions`, `hit-markers` |
| `PlaytestUiTests.ExperienceRowMathsAndTheLevelBadge` (`:173-181`) | `CombatHud.ExperienceFraction`, `CombatHud.LevelBadge` |
| `PlaytestUiTests` others | item locks, stash, loot, save v4: not presentation |

Other tests that read the HUD markup: `HomeJournalHotbarTests.cs:281-289` (raw text: `name="slot1"`…`name="slot10"`,
`name="journal-panel"`, `stash-panel`, `rest-panel`, `objective-title`, and the string `Open journal · J`); `GateNamesTests.cs:12-17`
(raw text: `text="Return to East Gate"`, `R · Return to East Gate`, and no "West Gate" anywhere in `CityHUD.uxml` or
`StartupMenu.uxml`); `GameplayV2FixesTests.cs:138` (`radio-text`, `radio-speaker` Labels); `GameplayV2FixesTests.cs:290-310` (every
catalogue item's icon class must resolve to a `background-image: url("…")` rule **in a `.uss` that `CityHUD.uxml` depends on**, and the
22 salvage textures must be 192 x 192); `AssemblyBenchTests.cs:375` (exact rule text in `AssemblyHud.uss`); 13 more test files clone
`CityHUD.uxml` for the modal panels (`CharacterLoadoutPanelTests`, `GameplayV2Batch2Tests`, `LoadoutFixTests`, `MerchantPanelTests`,
`PackPanelTests`, `SalvageShopTests`, `SteadyHandsCraftTests`, `TimedCraftingTests`, `WeaponConditionTests`).

## 10. What must not break

**Gameplay and input**

1. Opening the pack, journal, map, slate or processor does **not** pause the game: `Time.timeScale` is 0 only in MainMenu, Paused and
   Settings (`GameSession.cs:806`). Player movement is blocked in every non-Play state (`player.Blocked`, same line). The brief asks
   for an explicit decision; today's behaviour is "world keeps running, player cannot move or shoot".
2. In Play the HUD must never hold keyboard focus or consume navigation: `HudUnfocusable` and `GuardPlay`
   (`CityHud.cs:97-103,193-233`). New HUD elements added later (CombatHud, minimap, anything new) are swept only on state changes
   and scroll re-layouts.
3. `session.input.PointerOverUi`, `MenuPopupOpen`, `session.AppKeyboardBusy`, `session.LockKeyOwned` are installed by `CityHud.Start`
   and cleared in `OnDestroy` (`:88-89,124-126,280`). If CityHud stops installing them, wheel zoom over lists, Esc with a dropdown
   open, Tab/J/M/L while typing in a search box, and L as "lock" in the pack all change behaviour.
4. Hotbar keys are read by `GameSession.Update` (`:162`), not by the HUD; the slot buttons only add a mouse path
   (`HotbarView.cs:25`). Slot numbering 1-10, key "0" for slot 10, weapon slots 1 and 2 fixed (`HotbarModel.cs:19-32`).
5. `#interaction` is a real Button that calls `session.Interact` (`CityHud.cs:132`); `#inventory-button`, `#notes-button`,
   `#pause-button`, `#hint-pause` are the Left-Alt mouse paths.
6. The radio queue's clock runs in `GameSession`, only during Play; the HUD only mirrors `RadioLine.Showing` (`GameSession.cs:170`).
   Notices expire on unscaled time (`:169`). A HUD that hides radio or notices does not stop their clocks.
7. `PlayerSurvival` drains, drains health, blocks sprint and raises notices by itself (`PlayerSurvival.cs:27-62`); the HUD only reads
   `Model.Food/Water` and the levels. Hiding the meters hides nothing from gameplay.
8. Reduced Motion is honoured in six HUD places: adaptive fades, minimap fade, XP flash, low-vitality pulse, damage flash decay, boot
   reveal (`HudPresentation.cs:77,130`; `CombatHud.cs:214-215,337,361`; `CityHud.cs:542`) and the tunnel (`CityHud.cs:481`).

**Saves and preferences**

9. `HotbarEntry` field names (`slot, kind, itemId, programId`) and `HotbarModel.Restore` semantics (null = defaults, empty = empty
   bar) are the save format (`HotbarModel.cs:8-13,91-104`; save version stays 4). `SurvivalState {food,water,saved}`
   (`SurvivalModel.cs:39`).
10. PlayerPrefs keys: `AthenHill.HudLayout.v1.<id>` per movable group and per NPC nametag; `AthenHill.Settings.v1.Interface`
    (`mode`, `largeText`, `conversationCamera`, `minimapHeadingUp`, `minimapZoom`); `AthenHill.Settings.v1.BarkCaptions`
    (`BarkDirector.cs:22`). Changing an id passed to `windowLayout.Add` orphans that player's saved placement; saved fractions are
    relative to the group's **current size**, so a resized group lands somewhere else.

**Names bound by code, tests or QA** (keep the name and, where noted, the element type)

11. Elements: `hud`, `identity`, `compass`, `compass-track`, `objective-box`, `top-actions`, `chat`, `log-scroll`, `log`, `notice`,
    `radio`, `radio-text`, `radio-speaker`, `nametags`, `bark-caption`, `bark-speaker`, `bark-text`, `interaction` (Button),
    `quickbar`, `slot1`…`slot10` (Buttons), `key-hints`, `hint-pause`, `objective-title`, `objective`, `progress`, `progress-marks`,
    `credits`, `inventory-button`, `notes-button`, `pause-button`, `survival-row`, `food-bar`, `water-bar`, `food-label`,
    `water-label`, `xp-row`, `xp-bar`, `xp-level`, `xp-value`, `level-up-badge`, `shade`, `modal`, `modal-title`, `modal-subtitle`,
    `modal-scroll`, `close`, `minimap`.
12. Classes looked up by code: `.vital-bar`, `.nano-bar`, **the first two `.vital-value` Labels in document order**
    (`CombatHud.cs:82-84`; adding a third `.vital-value` before them, or reordering, silently swaps the read-outs), `.nametag`
    (`CombatHud.cs:463`), `.enemy-bar-name`, `.lattice-threat`, `.slot-count`, `.movable-window` (`CityHud.cs:298`),
    `.window-drag-grip`, `.no-window-drag`, `.ctrl-click-control`, `.unity-base-dropdown__container-outer` (`CityHud.cs:291`).
13. Root classes with behaviour: `compact`, `small-window`, `lattice-large-text`, `startup-settings`, `assembly-open`; `#shade`
    class `dialogue-lower-third`; `#modal` classes `wide-modal`, `transfer-modal`, `loot-modal`, `merchant-modal`, `pack-modal`,
    `settings-modal`, `lattice-personal`, `lattice-home-modal`.
14. QA: `NativeQa.cs:198` dereferences `Q<Button>("slot1")` without a null check when writing `pointer.json`; `NativeQa.cs:216-217`
    dumps every named element (`ui-layout.json`) and `TabStops(Q("modal"))`; `unity/tools/check_draggable_ui.py` drags `quickbar`,
    `identity`, `modal`, `notice`, `top-actions`, `objective-box`, `key-hints`, `interaction`, `compass`, `chat`, `nametag-npc_vex`
    and `*-drag-handle`; `check_ui_reference.py` reads `objective-box`, `hotbar`, `compass`, `top-actions`, `slot1`, `key-hints`,
    `identity`, `credits`, `chat`, `notice`, `log`; `check_lattice_navigation.py` reads `minimap`. `CityHud.Qa()` keys as in section 7.
15. `NativeQa.cs:41` and `PhotoMode.cs:334` (fallback) use `FindAnyObjectByType<UIDocument>()`. **A second `UIDocument` in the scene
    (for example a world-space Anchor panel) makes that lookup ambiguous.**

**Structure**

16. One panel, one tree: the bench, photo mode, the developer clock, barks and the minimap all attach to CityHud's document and
    several hide or restyle HUD groups by id (`AssemblyHud.uss:4-9`, `PhotoMode.cs:303-319`). Removing `#hud` or moving groups out of
    it breaks `BarkCaptionView.Bind` (returns null without `#hud`, `BarkCaptionView.cs:19`), `CombatHud.Start` (`hud` is used
    unguarded, `CombatHud.cs:89-146`), `BurnHud.Start` (disables itself, `BurnHud.cs:52`) and `MinimapView` (falls back to root).
17. `CityHud.Refresh` returns early when `session.Shop` is null (`:328`); it is the only place `lattice-large-text`, the modal
    classes and the per-state panel `display` are applied.
18. `GameplayV2FixesTests.EveryItemHasItsOwnIllustration`: item icon classes must stay as `.name-icon { background-image:
    url("…") }` rules in a sheet referenced from `CityHUD.uxml`. `iconClasses` in `CityHud.cs:24,107` is also handed to the pack,
    stash and loot panels.
19. World labels assume the HUD layer's origin is the panel origin (section 6) and that nametags are placed with inline
    `left/top` in pixels.
20. `#top-actions`, the loot toast, `#notice` and the burn cards take their `top` from another element's geometry event
    (section 4.2): hide the anchor with `display:none` and the dependent keeps its last value; remove it and it falls back to its
    USS `top` (143, 200, 65, 188).
21. Compass, nametags and hit marker rely on `UsageHints.DynamicTransform` plus `translate`/`scale` for per-frame motion; the
    compass comment (`CityHud.cs:158-159`) records a real vertex-buffer problem when text was reassigned instead.
22. `GateNamesTests`: the string "West Gate" must not appear in `CityHUD.uxml` or `StartupMenu.uxml`; the two East Gate strings must
    stay in `CityHUD.uxml`. Note `BurnHud.cs:58` writes "WEST GATE · EXPEDITION" from C#, which the test does not see.

## 11. Could not establish

- Whether drawing or holstering a weapon refreshes the hotbar's `selected` frame at once. `HotbarView.Refresh` runs only from
  `CityHud.Refresh`; `PlayerCombat.ToggleDraw` (`PlayerCombat.cs:356-376`) raises `WeaponHandled`, not `session.Changed`, on the
  success path I read. Something else may raise `Changed` in the same frame; I did not trace it.
- The order in which `CityHud.Start`, `CombatHud.Start` and `BurnHud.Start` run (same GameObject, same order value), and so the exact
  sibling order of the C#-created children of `#hud`. `LatticeShell` appends `#lattice-field-ncu` inside `CityHud.Start`.
- Whether the HUD's `LateUpdate` runs before or after `FollowCamera.LateUpdate` in the built player (both order 0); a one-frame lag
  of world labels would come from that.
- Whether Unity 6000.6's world-space UI Toolkit rendering works on the OpenGL Core player. The serialized fields exist
  (`CityPanel.asset:18-20`, `AthenHill.unity:254445-254449`) but nothing uses them and I ran nothing.
- What `aim-hint` and `.berms-objective*` are for today: no rule or no element respectively.
- `Resources/Slate/Slate.uss` and `LatticePack.uss` were only searched for HUD selectors, not read in full.
