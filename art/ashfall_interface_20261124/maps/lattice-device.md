# Map: lattice-device (the current Lattice device, shell, progression and wrist visuals)

Mapped read-only on 24 November 2026 from the worktree `ashfall-interface` (branch `claude/ashfall-interface`, HEAD `bca667dff`).
Paths are repo-relative. `A` = `unity/AthenHill/Assets/AthenHill`.

Files read in full: `A/Scripts/LatticeShell.cs` (356 lines), `LatticeModel.cs` (210), `LatticeCatalog.cs` (27),
`LatticePanelLayout.cs` (30), `Combat/LatticeTerminal.cs` (353), `Combat/LatticeWristVisuals.cs` (370),
`Slate/LatticeRequirementAdvisor.cs` (72), `A/Resources/LatticeShell.uss` (38), `A/UI/LatticePack.uss` (123),
`A/UI/LatticeTerminal.uss` (350), `A/Resources/LatticeCatalog.asset` (99), `A/Resources/Lattice/WristProcessor.glb`
(JSON chunk parsed) and its `.meta`, the three plan documents, the three test files and
`unity/tools/check_lattice_device_native.py` (487). Followed out of scope only where needed: `GameSession.cs`,
`CityHud.cs`, `GameInput.cs`, `HotbarModel.cs`, `HotbarView.cs`, `Save/WardSaveData.cs`, `Save/WardSaveGame.cs`,
`CharacterModel.cs`, `Resources/CharacterCatalog.asset`, `Data/CityCatalog.asset`, `Combat/PlayerCombat.cs`,
`Combat/FirstPersonViewModel.cs`, `Map/LatticeSensors.cs`, `Map/MinimapView.cs`, `Combat/CombatHud.cs`, `NativeQa.cs`,
`Tests/Editor/SaveGameTests.cs`, `art/lattice_wrist_20261124/`, `unity/evidence/lattice/20261124/README.md`, `lore.md`.

## 0. Where the brief is wrong or misleading

1. **There is no "Anchor" anywhere in the code, the data or `lore.md`.** Today the whole augmentation is "the Lattice"
   (`lore.md:76-136`: wrist device + neural implant + ocular implant are three parts of one Lattice). The wrist unit is
   called "Processor" (window title, `A/Scripts/CityHud.cs:425`), "Salvaged Lattice Processor" (item,
   `A/Data/CityCatalog.asset:2192`) and "Lattice wrist processor" (GameObject, `A/Scripts/Combat/LatticeWristVisuals.cs:180`).
   Both concept images still label the wrist projection "LATTICE INVENTORY" / "Lattice Device (Wrist Projection)". Renaming
   the wrist device to Anchor is a new naming decision that touches lore, item names and about 60 strings (section 6).
2. **Tab does not open "the device".** Tab opens the Loadout app (`CityState.Inventory`); **F1** opens the device home
   (`CityState.Lattice`). J, M and L open Journal, Map and Assistant. All five share one shell (section 1).
3. **The arm is not held up while the device is open.** The current wrist animation is a one-shot 0.65 s glance
   (rise 0.17 s, hold to 0.42 s, lower by 0.65 s) that ends while the window is still open
   (`LatticeWristVisuals.cs:14`, `:311-316`). The window itself is an ordinary screen-space UI Toolkit modal (`#modal`),
   not a world-space projection.
4. **`A/UI/LatticeTerminal.uss` is not the stylesheet of the Lattice Terminal object.** It is the global green
   "phosphor terminal" theme for the whole HUD, dialogue, merchant, settings, journal, stash and loot
   (`LatticeTerminal.uss:1-16` defines `--terminal-*` on `:root`). `A/Scripts/Combat/LatticeTerminal.cs` is an
   unrelated world object: the key-gated fast-travel relay in the Outer Berms. `A/UI/LatticePack.uss` is the pack and
   stats layout. Only `A/Resources/LatticeShell.uss` styles the device shell.
5. **`A/Resources/Lattice/` holds one file**: `WristProcessor.glb` (99,732 bytes) plus its `.meta`. No prefab, no
   textures, no icons, no audio.
6. **`lore.md:134-136` is stale**: it says the boot, capacity, modules and nano programs "are not implemented". They are
   (this map). `AGENTS.md` (top of the guide) records the Lattice player at `5b22eccb2` as the one playable build.
7. **"Lattice" means three different things in the code**; a blind rename breaks things: (a) the implant system and its
   shell; (b) transit: Lattice Jack, "Sector lattice", Field Lattice Terminals, `lattice:` map ids; (c) items: Quantum
   Lattice Shard (`lattice_shard`), Lattice-Focused Barrel. Plus CSS classes `.lattice-large-text`, `.lattice-minimap`,
   `.lattice-threat` that are not about the shell.
8. Carl's direction recorded in the three documents (green old-school terminal, compact windows, bronze rail) is from
   the morning of 24 Nov; the brief (pale cyan, no rectangular panels, no desktop windows) is later the same day and
   contradicts it. The tests and the native check still encode the green direction (section 8).

## 1. What the player experiences today

### 1.1 Keys

| Key | From Play | From a personal app | Source |
| --- | --- | --- | --- |
| F1 (`DeviceHome` action, UI map) | opens Lattice home (`CityState.Lattice`) | switches to home; in home, closes to Play | `A/Data/Controls.inputactions:710,746-750`; `A/Scripts/GameInput.cs:47`; `A/Scripts/GameSession.cs:736,753-757` |
| Tab (no Shift) | opens Loadout (`Inventory`) | only acts in Loadout (closes it). In other apps Tab is focus traversal | `GameSession.cs:743-744` |
| J | Journal | switch / toggle closed | `GameSession.cs:745` |
| M (`Map` action) | Map | switch / toggle closed | `GameInput.cs:46`; `GameSession.cs:746` |
| L | Assistant (`Slate`) | switch / toggle closed, unless `LockKeyOwned` (an `inv-*` pack tile has focus, where L locks the item) | `GameSession.cs:747`; `A/Scripts/CityHud.cs:125-126` |
| Ctrl+Left / Ctrl+Right | — | previous / next app in the order Lattice, Inventory, Journal, Map, Slate, wrapping | `GameSession.cs:737-741`; `A/Scripts/LatticeShell.cs:11,36-40` |
| Esc (`Cancel`) | pauses | `Close()`: in Loadout with an item detail open it closes the detail first, otherwise back to Play | `GameSession.cs:154,788` |
| Q / X | EMP Disruptor / Nano Overcharge (direct verbs, also the two starter programs) | — | `Controls.inputactions:642-657`; `A/Scripts/Combat/PlayerCombat.cs:428-429` |
| 3–9, 0 | use the hotbar slot: item or bound program | — | `GameSession.cs:162,589-615` |

Shortcut gating (`GameSession.cs:731-751`): shortcuts run only in Play or a personal app; never while a settings
drop-down is open (`input.MenuPopupOpen`) or while `AppKeyboardBusy` is true (`CityHud.cs:274-279`: a HUD window drag,
any captured mouse pointer, or focus in a `TextField`). They are skipped entirely in photo mode (`GameSession.cs:146`)
and during the boot (`:148-152`). `HandleDeviceShortcut` runs before `input.Cancel` each frame (`:153-154`).

### 1.2 State model

- `CityState` (`GameSession.cs:13`) is append-only: `... Loot, Slate, Lattice, LatticeBoot`. `Lattice` and `LatticeBoot`
  were appended last. Native QA reads the names as strings (`NativeQa.cs:204`, `state=session.State.ToString()`), so the
  member **names** are part of the test contract (`wait_state("Lattice")`, `"LatticeBoot"`, `"Inventory"`).
- Personal apps = `Lattice | Inventory | Journal | Map | Slate` (`GameSession.IsPersonalApp`, `GameSession.cs:716-718`).
- `SwitchPersonalApp(app)` (`GameSession.cs:722-729`): allowed from Play or another personal app; clears `DetailItemId`;
  `SetState(app)`; plays `CitySoundCue.LatticeOpen` **only when entering from Play**. Switching between apps never
  passes through Play.
- `SetState` (`GameSession.cs:806`): any non-Play state sets `player.Blocked=true` and disables the gameplay input map.
  **`Time.timeScale` is 0 only for MainMenu, Paused and Settings.** The device does **not** pause the game: the world,
  droids, survival drain and the day clock keep running while any personal app is open. (This is the existing behaviour
  the brief asks to be decided explicitly.)
- The HUD root gets `SetEnabled(false)` while any modal is up (`CityHud.cs:336`); `#shade` is shown for every modal
  except MainMenu, the bench and the boot (`CityHud.cs:340`).

### 1.3 The shell (`LatticeShell`, created once in `CityHud`, `CityHud.cs:120-123`)

Built entirely in C# at construction and injected into the existing visual tree:

| Part | Element name | Where it is inserted | Content |
| --- | --- | --- | --- |
| Status rail | `lattice-status` | `#modal`, index 0 (`LatticeShell.cs:51-56`) | "LATTICE OS" · telemetry · "NCU used / max" |
| Dock | `lattice-dock` | appended to `#modal` (`:57-64`) | five buttons `lattice-app-lattice`, `-inventory`, `-journal`, `-map`, `-slate`, labelled Lattice, Loadout, Journal, Map, Assistant (`:12`) |
| Home app | `lattice-home` | appended to the `modal-scroll` ScrollView (`:66-68`) | tabs + hardware column + software column |
| Boot overlay | `lattice-boot-overlay` | appended to the document root, full-screen absolute (`:135-138`, `LatticeShell.uss:22`) | boot log label + "Any key · Skip" |
| Field NCU readout | `lattice-field-ncu` | appended to the HUD `#identity` panel (`:139-141`) | "NCU used / max" on the walking HUD |

The constructor **requires** `#modal`, the `modal-scroll` ScrollView and `#identity` to exist: each is dereferenced
without a null check (`LatticeShell.cs:50-52,67-68,139`). The stylesheet is loaded at runtime with
`Resources.Load<StyleSheet>("LatticeShell")` (`:48-49`), not from the UXML.

`Refresh()` (`:280-324`, called from `CityHud.Refresh`, `CityHud.cs:422`): shows rail and dock for every personal app,
`lattice-home` only in `Lattice`, the boot overlay only in `LatticeBoot`; toggles `lattice-personal` and
`lattice-home-modal` on `#modal`; marks the current dock button `lattice-selected`; writes both NCU labels. In
`CityState.Lattice` `CityHud` sets the window title to **"Processor"**, an empty subtitle and the footer
"Ctrl + arrows · Switch app     Esc · Close" (`CityHud.cs:423-427`).

Status rail telemetry (`LatticeShell.cs:326-332`): `NOMINAL` when the device has the Minimap capability, else
`DEGRADED`; `OUTER BERMS` or `WARD` (from `session.Expedition.Outside`); the city clock `HH:MM`; credits `N cr`.
`Tick()` (`:334-347`, from `CityHud.LateUpdate`, `CityHud.cs:475`) refreshes it once per game minute.

The other four apps are not owned by the shell. Each keeps its own panel and sizing; the shell only adds the rail and
dock around them. Inventory: `PackPanel` (`#modal.pack-modal`). Journal: `JournalPanel`. Map: `WorldMapPanel` (swaps the
modal's scroll view for its sheet, `CityHud.cs:405`). Assistant: `SlatePanel` (title "Field Slate", `SlatePanel.cs:118`).

### 1.4 The home app (`CityState.Lattice`)

Size: `#modal.lattice-home-modal` 970 × 462 (max 95 % × 88 %); small-window 1130 × 565 (`LatticeShell.uss:11,24`).

**Hardware column** (`lattice-hardware`, 28 % width, `LatticeShell.cs:76-104`):
- heading "HARDWARE LINK";
- `lattice-scan`: the static body image `Resources/UI/ImplantBody` tinted `#A6E8B6`, 135 px tall, with a painted
  filament (`lattice-filament`, `DrawLink`, `:175-193`: a 1.5 px polyline wrist → head → eye plus three 2.5 px dots,
  colour (.55,.93,.69)). Anchor points come from `AnatomyLayout.TryAnchor` (`:167-173`). A click within 16 px of a dot
  inspects that slot;
- three buttons `lattice-port-implant_wrist`, `-implant_head`, `-implant_eye` (order from `CoreSlots`, `:18`), each
  labelled with the fitted item's name (or "Inspect wrist/head/eye", `:304-308`).
- Inspecting a port calls the `inspect` callback, which is `SwitchPersonalApp(Inventory)` then
  `pack.InspectImplant(slot)` (`CityHud.cs:120-123`): hardware is fitted, upgraded and socketed in the existing Loadout
  implants page, not in the home app.

**Software column** (`lattice-software`, `:105-132`):
- header row SOFTWARE / NCU / STATE;
- `lattice-module-list`: one row `lattice-row-<id>` per catalog entry with label (tooltip = description), NCU cost,
  state, and actions `lattice-action-<id>` (+ `lattice-bind-<id>` for programs). Built once per `LatticeModel` instance
  in `Bind()` (`:195-232`);
- `lattice-feedback`: one amber line with the result of the last action;
- `lattice-program-slots`: eight buttons `lattice-hotbar-3` … `lattice-hotbar-10` showing keys 3–9 and 0 (`:118-125`);
- a collapsed Foldout `lattice-capabilities` "Expansion ports" with three inert labels: "Scanner · Module not
  installed", "Network · Module not installed", "Companions · Module not installed" (`:126-132`). These are
  placeholders with no behaviour.

Row states and actions (`:309-320`):

| Model condition | STATE text | Action button | Tooltip |
| --- | --- | --- | --- |
| not installed | "Not installed" | "Install" | description |
| installed, not requested | "Offline" | "Load" | `Status(id)` |
| requested and within capacity | "Online" | "Unload" | "Online." |
| requested but over capacity | "Suspended" | "Unload" | "Needs N more capacity." |

A row whose module has `requiredDiscovery` is hidden until installed or discovered (`:313-314`); today that hides
Legacy Signal Mk III until the story signal fires.

Action flow (`Toggle`, `:262-269`): not installed → `TryInstall`; installed → `TrySetEnabled(!Enabled)`. The reason
string goes to `lattice-feedback`. If the module is a program and is now online, the program is auto-selected for
binding and the feedback becomes "Choose a hotbar key for X.".

Binding a program to the hotbar (`:221-261`): click **Bind** then a key button, or press on Bind and release over a
key button (drag: `PointerDown` on Bind stores `dragging`, a root-level trickle-down `PointerUp` hit-tests the key
buttons). Key buttons are enabled only while a selected program is online. `Assign` → `GameSession.AssignProgram`
(`GameSession.cs:626-636`) → `HotbarModel.AssignProgram`.

Narrow layout: under `.small-window` (physical width < 1500 or height < 900, `CityHud.cs:324`) the home shows two tab
buttons `lattice-tab-software` / `lattice-tab-hardware` and one column at a time (`LatticeShell.uss:28,33-36`;
`SetHardwareView`, `LatticeShell.cs:160-165`). At 1080p the tabs are `display:none` and both columns show.

### 1.5 Boot sequence (`CityState.LatticeBoot`)

- Start: `GameSession.StartGame()` (`GameSession.cs:658-674`) enters `LatticeBoot` when the device has not booted
  (`!Device.BootSeen`), the game is playing, and it is not a QA run. A development build launched with `--athen-qa`
  skips the boot and marks it seen **unless** `--athen-lattice-boot` is also passed. In Edit Mode tests
  (`Application.isPlaying` false) `StartGame` goes straight to Play.
- Text (`LatticeShell.cs:14-17`, canonical in `lore.md:99-106`): `OPTICAL INTERFACE DETECTED`, `NEURAL LINK: DEGRADED`,
  `EXTERNAL PROCESSOR: SEARCHING`, `LATTICE INTERFACE DETECTED`, `LINKING...`, `LATTICE ONLINE`. One more line every
  0.48 s (`:338`); when all six are shown two more are appended unconditionally:
  `CARTOGRAPHY · MODULE NOT INSTALLED` and `THREAT ANALYSIS · MODULE NOT INSTALLED` (`:343`). Under Reduced Motion all
  lines appear at once.
- HUD comes online in stages while booting (`CityHud.cs:540-557`): stage = `floor((elapsed − 1.35) / 0.48) + 1`,
  clamped 0–4 (Reduced Motion: 4 at once). Identity at stage 1, Compass 2, Field Notes 3, Hotbar 4; `top-actions` stays
  hidden for the whole boot. Panels are switched by `style.visibility`. On leaving the boot `adaptive.WakeAll` runs
  (`:558-563`).
- End (`UpdateLatticeBoot`, `GameSession.cs:676-685`): input is ignored for the first 0.18 s. Any key or the left mouse
  button requests a skip; the boot ends automatically at 3.8 s (1.0 s under Reduced Motion). **It will not end while a
  key or the left button is still held**, so the skip key's release, not its press, returns to Play; the same key
  cannot also fire, interact or open the device (`Update` returns straight after the boot handler, `:148-152`).
  Then `Device.MarkBootSeen()` and `SetState(Play)`.
- `Close()` does nothing in `LatticeBoot` (`GameSession.cs:788`), so Esc cannot leave it other than as "any key".
- No shade, no window: the overlay is a centred label on `rgba(8,16,10,.63)` (`LatticeShell.uss:22-23`).
- Continue never shows the boot: `LatticeModel.Restore(state, continuing:true)` forces `BootSeen=true`
  (`LatticeModel.cs:181`; called at `WardSaveGame.cs:164`).

### 1.6 Suspension and resumption

"Suspended" is a capacity state, not a UI state. Every module has four independent facts
(`LatticeModel.cs:56-59`): **installed** (owned), **enabled/requested** (the player wants it running), **online**
(requested and fits the budget), and suspended = requested but not online. `Reconcile()` (`:143-157`) recomputes
online from scratch whenever capacity or requests change: it walks the catalog in descending `priority` (ties by id,
ordinal, `:50`) and admits each requested module while it fits. So when hardware is removed the lowest-priority
requests drop out, and when it returns they come back by themselves; the request is never lost.

- A manual Load that does not fit is refused and leaves the allocation unchanged: "Needs N more capacity."
  (`TrySetEnabled`, `:101-118`).
- Capacity is `floor(Character.Stat("latticeCapacity"))` (`:37`). `OnHardwareChanged` (`:133-140`) listens to
  `CharacterModel.Changed` and only reconciles when the capacity number actually changed.
- A suspended program keeps its hotbar binding; pressing its key gives the notice "Needs N more capacity." with the
  speaker "Lattice" and the Unavailable cue (`GameSession.cs:595-604`; `PlayerCombat.cs:524`).
- The wrist "check" has its own interruption rules (section 3.5).

## 2. Progression model

### 2.1 Data shapes

`A/Scripts/LatticeCatalog.cs`:

```csharp
public enum LatticeCapability { None, Minimap, ThreatAnalysis, LegacySignal }   // :6  (serialized as int 0..3)
public enum LatticeModuleKind { Module, Program }                               // :7  (serialized as int 0..1)
[Serializable] public sealed class LatticeModule {                              // :10-20
  public string id,label,description,chipItemId;
  public LatticeModuleKind kind; public LatticeCapability capability;
  [Min(0)] public int capacityCost; [Min(0)] public int tier;
  public int priority; public bool starter;
  public string requiredModule,requiredDiscovery; }
public sealed class LatticeCatalog:ScriptableObject { public LatticeModule[] modules; }  // :22-26, menu "Athen Hill/Lattice Catalog"
```

The asset is `A/Resources/LatticeCatalog.asset` (guid `3f29abe358344f39bc8dd82276803c81`), loaded by name at
`GameSession.cs:134`. `GameSession.Device` (`:25`) is the one `LatticeModel`, built in `Start()` after `Shop` and
`Character`.

`LatticeModel` public surface (`A/Scripts/LatticeModel.cs`): `Modules`, `BootSeen`, `CapacityUsed`, `CapacityMax`,
`SensorRange` (= 36 + floor(`latticeSignalRange`), `:33`), `event Changed`, `Definition(id)`, `Installed`, `Enabled`,
`Online`, `Has(capability)`, `Tier(capability)`, `TryInstall`, `TrySetEnabled`, `Status`, `MarkBootSeen`,
`HasDiscovery`, `Discover`, `Capture`, `Restore`. Program-id constants: `EmpPulse="emp_pulse"`,
`NanoOvercharge="nano_overcharge"`, `FieldScan="field_scan_ping"`, `NanoRepair="nano_repair"` (`:17`).

`Tier(capability)` (`:62-74`) is the highest `tier` among online modules with that capability. Special case: a
ThreatAnalysis module also counts toward `Minimap`, so Tactical Sensor Mk II alone gives Minimap tier 2.

`TryInstall` checks, in order (`:76-99`): unknown id → already installed → `requiredDiscovery` not discovered ("No
compatible signal on file.") → chip required but not carried (message names Tamsin if the chip has the
`field_supply_only` tag) → no chip and no discovery ("No installation source available.") → `requiredModule` not
installed → consume exactly one chip through `ShopModel.TryApply` → add to installed, fire `Changed` once. Installing
does not enable ("Installed. Enable it to reserve capacity.").

### 2.2 Catalog entries (complete: 7)

Source: `A/Resources/LatticeCatalog.asset:15-99`.

| id | Label | Kind | Capability / tier | NCU | Priority | Starter | Source | Requires | Description |
| --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `cartography_mk1` | Cartography Mk I | Module | Minimap / 1 | 2 | 110 | no | chip `cartography_chip_mk1` | — | Field survey, known places and the tracked objective. |
| `tactical_sensor_mk2` | Tactical Sensor Mk II | Module | ThreatAnalysis / 2 | 3 | 120 | no | chip `tactical_sensor_chip_mk2` | module `cartography_mk1` installed | Survey plus nearby machine, hazard and salvage returns. |
| `legacy_signal_mk3` | Legacy Signal Mk III | Module | LegacySignal / 3 | 2 | 80 | no | free once discovered | discovery `signal:identity_conflict` | Resolves anomalous returns from legacy transit equipment. |
| `emp_pulse` | EMP Disruptor | Program | — | 1 | 100 | **yes** | starter | — | Disrupts nearby droids and temporarily strips armour. |
| `nano_overcharge` | Nano Overcharge | Program | — | 1 | 90 | **yes** | starter | — | Boosts weapon output briefly when armed in the Berms. |
| `field_scan_ping` | Field Scan Ping | Program | — | 3 | 70 | no | chip `field_scan_chip` | — | Records nearby machines and surveyed wreckage in the archive. |
| `nano_repair` | Nano Repair | Program | — | 2 | 60 | no | chip `nano_repair_chip` | — | Uses nano charge to restore lost vitality. |

Admission order under pressure (priority descending): Tactical 120, Cartography 110, EMP 100, Overcharge 90, Legacy 80,
Scan 70, Repair 60. A new game runs EMP + Overcharge = 2 / 6 NCU.

### 2.3 Capacity (NCU) and hardware

Derived stats in `A/Resources/CharacterCatalog.asset`:

| Stat id | Label | Unit | Initial | Min–Max | Line |
| --- | --- | --- | ---: | --- | --- |
| `latticeCapacity` | Lattice Capacity | NCU | 0 | 0–96 | 642-648 |
| `latticeCpuSpeed` | Lattice CPU Speed | x | 1 | 0–4 | 649-655 |
| `nanoCostReduction` | Nano Cost Reduction | — | 0 | 0–0.75 | 656-662 |
| `latticeSignalRange` | Lattice Signal Range | m | 0 | 0–120 | 663-669 |

Core slots (`CharacterCatalog.asset:695-722`): a slot with `coreEquipment` is a core slot and contributes
`coreModifiers` **whenever the slot is occupied by anything** (`CharacterModel.cs:433`).

| Slot | `coreEquipment` (item name) | Core NCU |
| --- | --- | ---: |
| `implant_head` | `lattice_neural_link` (Karaveen Neural Link) | +2 |
| `implant_eye` | `lattice_ocular_display` (Salvaged Ocular Display) | +1 |
| `implant_wrist` | `lattice_wrist_processor` (Salvaged Lattice Processor) | +3 |

Base budget = **6 NCU**. Core rules (`A/Scripts/CharacterModel.cs`): empty core slots are filled with the starter
item on reset and after restore (`FillMissingCoreSlots`, `:75-80`, called `:69` and `:490`); a core slot can never be
emptied ("The Lattice core must stay fitted. Equip a compatible replacement instead.", `:249`; move refusal `:262`);
core slots survive a knock-down (`LoseEquipment`, `:327-329`) with their fitted modules. Every implant host has three
augmentation sockets (`:88-91`). The three starter items are equipment entries at tier 0, 0.05 kg
(`CharacterCatalog.asset:1516-1530`) and untradeable catalog items described "Permanent baseline Lattice hardware."
(`CityCatalog.asset:2159-2206`).

Socketed hardware (`CharacterCatalog.asset:1792-1831`, items `CityCatalog.asset:2207-2274`, all tagged `implant_mod`,
`field_supply`, `field_supply_only`, icon `equipment-neural-icon`):

| Item id | Name | Fits | Effect | Buy / sell |
| --- | --- | --- | --- | --- |
| `lattice_buffer` | Neural Buffer | head, wrist | `latticeCapacity` +2 | 34 / 11 |
| `lattice_accelerator` | Processor Accelerator | wrist | `latticeCpuSpeed` +0.25 | 40 / 13 |
| `lattice_regulator` | Nano Regulator | head, wrist | `nanoCostReduction` +0.15 | 38 / 12 |
| `lattice_amplifier` | Signal Amplifier | eye, wrist | `latticeSignalRange` +24 m | 42 / 14 |

### 2.4 Purchases (chips)

`CityCatalog.asset:2275-2338`, all tagged `field_supply` + `field_supply_only`, max stack 1, icon `sentinel-optic-icon`,
0.05 kg:

| Item id | Name | Buy / sell | Description (player-facing) |
| --- | --- | --- | --- |
| `cartography_chip_mk1` | Cartography Mk I Chip | 16 / 5 | After purchase, open Lattice (F1) to install and enable Cartography. |
| `tactical_sensor_chip_mk2` | Tactical Sensor Mk II Chip | 54 / 18 | Requires Cartography Mk I installed. Open Lattice (F1) to install the sensor. |
| `field_scan_chip` | Field Scan Ping Chip | 25 / 8 | Open Lattice (F1) to install the program and load it for hotbar use. |
| `nano_repair_chip` | Nano Repair Chip | 32 / 10 | Open Lattice (F1) to install the program and load it for hotbar use. |

Buying any item that is some module's `chipItemId` appends " Open Lattice (F1) after leaving the counter to install
it." to the purchase notice (`GameSession.cs:234-235`). `SaveGameTests.cs:361-365` asserts Tamsin sells the Cartography
chip and Mira does not. The path is: buy chip (physical pack item) → F1 → Install (chip consumed) → Load (NCU reserved).

### 2.5 Programs on the hotbar

- `HotbarEntry { int slot; HotbarBindingKind kind; string itemId, programId; }`, `enum HotbarBindingKind { Item, Program }`
  (`A/Scripts/HotbarModel.cs:7-13`). Slots 1–2 are weapons; 3–10 hold an item **or** a program (`:27-36`).
- `AssignProgram` requires `knownProgram(id)`: a Program-kind module that is installed (`GameSession.cs:569-571`).
  Refusals: "Hotbar 1 and 2 are reserved for weapons." / "Install the program before assigning it to hotbar 3–0."
  (`GameSession.cs:630`). A program sits in at most one slot (re-assigning moves it); item and program ids are separate
  namespaces (`HotbarModel.cs:40-65`).
- Programs bypass carry mounts: `Carry` is evaluated from `Quickbar.Item(s)` only (`GameSession.cs:581`).
- Provisions auto-placed on purchase use `Quickbar.Occupied`, so they never overwrite a program (`GameSession.cs:622-623`).
- Use: `UseHotbar` (`GameSession.cs:589-604`) → `PlayerCombat.TryRunLatticeProgram` (`PlayerCombat.cs:547-564`), which
  runs only when `LatticeProgramStatus(id) == "Ready."` (exact string compare at `:550`; `HotbarView.cs:85` compares the
  same string to dim the slot).
- Hotbar cell for a program: icon class `sentinel-optic-icon`, label = module label, tooltip
  "`label · key · status`" (`A/Scripts/HotbarView.cs:68-75`).

Program behaviour (`PlayerCombat.cs`):

| Program | Base nano cost | Cooldown | Conditions | Effect | Lines |
| --- | ---: | ---: | --- | --- | --- |
| EMP Disruptor | 30 | 9 s | weapon drawn, in the Berms | stun + armour strip in radius | 466-491; `CombatVerbs.cs:27-28` |
| Nano Overcharge | 25 | 12 s | weapon drawn, in the Berms | timed weapon boost (longer with an optic-link eye implant) | 492-510; `CombatVerbs.cs:35-36` |
| Field Scan Ping | 12 | 10 s | a live non-organic droid, or the discovered north-dunes wreck, within `SensorRange` | `Device.Discover("scan:<kind>")` / `"scan:north_dunes_wreck"`; no charge spent when nothing is in range | 181, 566-591 |
| Nano Repair | 22 | 28 s | vitality below max | heal 26 | 181, 556-561 |

Cost × (1 − `nanoCostReduction`, clamped 0–0.75); cooldown ÷ max(1, `latticeCpuSpeed`) (`:512-513`). Q and X call
`TryNanoEmp` / `TryNanoOvercharge` directly and both require `ProgramOnline(id)` (`:468,494,511`): **unloading EMP or
Overcharge in the home app silently disables Q or X.** The combat hint line still prints "Q EMP · X Overcharge"
(`CombatHud.cs:196-198`).

Status strings a program can report (`PlayerCombat.cs:520-545`): "Program unavailable.", the model's `Status(id)`,
"Vitality link unavailable.", "Draw a weapon in the Outer Berms.", "Vitality full.", "Cooling down · N s.",
"Needs N nano charge.", "Ready.".

### 2.6 Sensor tiers and discoveries

| What | Gate | Where |
| --- | --- | --- |
| HUD minimap (`#minimap.lattice-minimap`, title "SURVEY") | `Tier(Minimap) > 0`, state Play, not photo mode | `A/Scripts/Map/MinimapView.cs:56-66` |
| Droid, burn-zone and salvage contacts on the minimap | `Tier(Minimap) >= 2` (Tactical Sensor), within `SensorRange` | `A/Scripts/Map/LatticeSensors.cs:85-108` |
| Threat word under enemy bars ("LOW / MODERATE / HIGH THREAT", class `lattice-threat`) | `Has(ThreatAnalysis)` | `A/Scripts/Combat/CombatHud.cs:480,511-522` |
| Signal contact near an engaged droid / the charted depot | `Has(LegacySignal)` | `LatticeSensors.cs:109-126` |
| Story beat: first engaged droid within range in the Berms | once; `Device.Discover("signal:identity_conflict")`; 7.5 s diagnostic `REMOTE NODE DETECTED` → `LEGACY NETWORK RESPONSE` → `IDENTITY CONFLICT` in `#lattice-signal-diagnostic`; log line with speaker "Lattice" | `LatticeSensors.cs:28-43,52-75`; `CombatHud.cs:129-130,223-224` |
| The full map (M), compass, vitals, journal, archive | **never gated** | README "Hardware, software and capacity" |

Discovery ids written through `LatticeModel.Discover` (`LatticeModel.cs:166-170`): `signal:identity_conflict`,
`scan:<droidkind>`, `scan:north_dunes_wreck`, and `terminal:<terminalId>` (every non-combat-blocked use of a Field
Lattice Terminal, `Combat/LatticeTerminal.cs:241-242`). They are saved as `lattice.scannedIds`.

### 2.7 Requirement advisor (Assistant)

`LatticeRequirementAdvisor.Answer(question, character, pack, crafting)` (`A/Scripts/Slate/LatticeRequirementAdvisor.cs:9`)
is the deterministic, offline answer path wired into the Assistant at `A/Scripts/Slate/SlatePanel.cs:43`. It answers
only when the question contains one of `equip, fit, wear, wield, requirement` (`:13`), matches item names among carried
items, equipped items and outputs of known recipes (`:14-24`), and returns plain lines: where the item is fitted, or
each requirement as `Label current / minimum. Need N more.` / `Met.`, how to train or raise it "in Stats", dependency
contributions, and which carried or known gear lists a bonus. It never invents a source it does not know. Covered by
`SlateTests.cs:158` (outside this scope).

## 3. LatticeWristVisuals in detail

`A/Scripts/Combat/LatticeWristVisuals.cs`; `[DefaultExecutionOrder(620)]`, `[DisallowMultipleComponent]` (`:9-10`).
Not in the scene: `CityHud` adds it to the `GameSession` GameObject at runtime if missing and binds it
(`CityHud.cs:118-119`): `Bind(session, opacity => modal.style.opacity = opacity)`.

### 3.1 The model

- Asset: `Resources/Lattice/WristProcessor` (`:13`), a glTFast import of `WristProcessor.glb` (meta guid
  `7e1befc32c2048b194bc7221534b6662`, ScriptedImporter). **Generated procedurally** by
  `art/lattice_wrist_20261124/build_processor.py` (143 lines, pure Python, no Blender); regenerate with
  `python3 art/lattice_wrist_20261124/build_processor.py`. Record: `art/lattice_wrist_20261124/README.md`.
- Two nodes, names load-bearing: **"Wrist strap"** (mesh 0) and **"Controller housing"** (mesh 1).
- Model axes: +Y dorsal, +Z elbow → fingers, metres (generator docstring).
- Geometry: flat-shaded, non-indexed, POSITION + NORMAL only. **No UVs, no textures, no tangents.** 3,960 vertices =
  1,320 triangles. Strap extents ±0.052 × ±0.043 × ±0.0205 m; housing about 0.087 × 0.09 m in plan, rising to
  y = 0.073 m.
- Eight flat PBR materials by factor only: Oxidised case, Bronze edge, Blackened steel, River canvas webbing, Green
  lens (emissive 0.013, 0.040, 0.024), Phosphor (emissive 0.10, 0.51, 0.19), Link emitter (emissive 0.16, 0.55, 0.48),
  Stitching. The screen is static emissive geometry ("static phosphor traces"), not a rendered display; it casts no
  light. No colliders (asserted by a test).
- It looks nothing like the concepts' device (a black angular unit with a large lit screen showing an "A" mark, on a
  gloved, armoured forearm).

### 3.2 Where it is mounted

`BindHardware()` (`:142-169`) runs lazily from `LateUpdate` until it succeeds; needs `combat` and `session.Device`.
The asset is loaded once (`attemptedAsset`); if it is missing nothing is ever mounted and nothing errors.

| Instance | Parent | Shown when | Lines |
| --- | --- | --- | --- |
| `bodyProcessor` | `LeftForeArm` of the third-person body (root = `player.actor.animationSource.transform`, else `player.visual`) | wrist implant worn **and not first person** | 151-156, 102 |
| `pistolProcessor` | `LeftForeArm` under the pistol view model's `ViewModelArmsRig.arms` | worn (visible only while that view model is) | 158-167, 103 |
| `rifleProcessor` | `LeftForeArm` under the rifle view model's arms | worn | 168, 104 |
| `checkProcessor` | `LeftForeArm` of the cloned first-person check rig | during a first-person check | 212-234 |

"Worn" = `Character.Equipped("implant_wrist") != null` (`:101`), which is always true because the wrist is a core slot.

`Attach(arm, prefab)` (`:176-189`): instantiate under the forearm bone; rename to **"Lattice wrist processor"**;
`axis` = direction forearm → hand in forearm space; `localPosition = axis × (Hand.localPosition.magnitude × 0.79)`
(`WristFraction`, `:17`); `localRotation = LookRotation(axis, Dorsal)` with `Dorsal = (0.864, 0, 0.503)` normalised,
"measured dorsal direction … in the hero rig's left forearm bind frame" (`:15-16`). All children take the forearm's
layer; on the `ViewModel` layer shadow casting is switched off.

Bones are found by exact name, first match in the hierarchy: `LeftArm`, `LeftForeArm`, `LeftHand`, `RightArm`,
`RightForeArm`, `RightHand`, `Head` (`ArmChain`, `:326-337`; `Find`, `:318-324`). `NativeSnapshot` reports "mounted"
by checking the parent's name is `LeftForeArm` (`:41`).

### 3.3 Armour fit

`ApplyFit()` (`:191-200`) each frame, applied on change: fit 2 when `armour_arms` is equipped, else 1 when
`armour_hands` is, else 0. `Fit()` (`:202-210`): "Wrist strap" `localScale = (s, s, 1)` with s = 1.31 / 1.08 / 1.0;
"Controller housing" `localPosition = up × 0.018 / 0.003 / 0` m. The body, both weapon rigs and the check rig get the
same fit.

### 3.4 The "wrist check" pose

Trigger: `CityHud.Refresh` on a state change (`CityHud.cs:428-435`):

| Transition | Call |
| --- | --- |
| Play → any personal app | `BeginCheck()` |
| personal app → personal app | `FinishShellReveal()` |
| personal app → anything else | `CancelCheck()` |

`BeginCheck` (`:62-69`) does nothing under Reduced Motion or in photo mode. Otherwise it sets `pending`, stamps
`Time.unscaledTime`, and sets `revealComplete` = first person.

Timeline constants (`:14`): `PeakTime=0.17`, `HoldUntil=0.42`, `EndTime=0.65`, `MaxWeaponWait=0.45` seconds, unscaled
time. `CheckWeight(elapsed)` (`:311-316`): smoothstep 0→1 over 0–0.17 s, 1 until 0.42 s, smoothstep back to 0 at
0.65 s. At 0.65 s `CancelCheck()` runs and the arm is back in its normal pose, whether or not the window is still open.

**First person** (`PoseFirstPerson`, `:236-264`):
- `BuildCheckRig` (`:212-234`) once: a GameObject "First-person Lattice check" under the `LatticeWristVisuals`
  transform (inactive), holding a clone of the pistol arms rig (rifle arms if no pistol rig) at the source's lossy
  scale. Every `Behaviour` on the clone is disabled except `ViewModelArmourMirror`, so gloves and bracers still mirror.
  Because the pistol arms already carry a processor, the clone's copy is reused as `checkProcessor` (`:231-232`).
- Each frame: root placed at the view camera's pose; the rig shifted so the left shoulder (`LeftArm`) sits at lens
  space (−0.255, −0.32, 0.06); the right arm is pointed down and back out of frame (`PointAway`, `:252`); the left
  wrist target is `Lerp(low, high, blend)` with low = lens (−0.25, −0.42, 0.41) and high =
  `ViewportToWorldPoint(0.26, 0.39, 0.44)`; elbow pole `−right × 0.88 − up × 0.47`; the forearm is rolled so the dorsal
  side faces the eye. The overlay camera is enabled and its FOV matched to the view camera.
- The shell is at full opacity immediately.

**Third person** (`PoseBody`, `:266-277`): saves the local rotations of `LeftArm`, `LeftForeArm`, `LeftHand`, then IKs
the wrist toward `shoulder + right × 0.22 + forward × 0.31 − up × 0.11` (player axes) with pole
`−right × 0.65 − up × 0.75`, rolling the dorsal side toward the `Head` bone, weighted by `CheckWeight`. `Update()`
restores the saved rotations at the start of the next frame (`RestoreBody`, `:93,279-286`), so the pose is re-applied
on top of the animation every `LateUpdate` and never accumulates. Only the left arm is touched. No camera change is
made by this component.
- The shell fades in during the hold: `ThirdPersonRevealOpacity(elapsed)` (`:305-309`) = 0.08 until 0.22 s, smoothstep
  to 1 at 0.42 s; applied through the bound callback to `#modal`'s `style.opacity` (`:86-91,134-138`).

`ArmChain.Pose` (`:345-367`) is a self-contained analytic two-bone IK: clamps reach, projects the pole, rotates upper
arm and forearm, rolls the forearm by up to ±90° × weight, and slerps the hand's local rotation 75 % × weight toward
identity.

### 3.5 Hand-off with a drawn weapon

- `handsBusy` (`:113-120`): first person = either view model is `Visible`; third person = `combat.Armed` and
  `PlayerWeaponPose.Weight > 0.12`. While busy the shell is forced opaque; if the pose had already started, or 0.45 s
  have passed since the request, the check is **cancelled**; otherwise it waits.
- First person: `FirstPersonViewModel` only wants its weapon up while `session.State == Play`
  (`A/Scripts/Combat/FirstPersonViewModel.cs:102`), so opening the device makes the weapon holster by itself
  (`draw` → 0), `Visible` goes false, and the wrist pose starts if that took less than 0.45 s. On close the state is
  Play again and the weapon draws back up with its own animation.
- Third person: `PlayerWeaponPose.cs` contains no reference to `CityState` or the session state (grep; the file was
  not read in full), so with a weapon drawn its weight most likely stays above 0.12 and the wrist pose is skipped
  (cancelled at 0.45 s) while the window still opens. Not confirmed in a running game: the native check only runs the
  third-person wrist check unarmed.
- Shared overlay camera: both view models and the check rig draw on the weapon overlay camera. `BindHardware` sets
  `viewModel.wristCheck = this` (`:165-166`); `FirstPersonViewModel.OverlayWanted()` =
  `WeaponOverlayWanted(overlayCamera) || wristCheck.FirstPersonCheckVisible` (`FirstPersonViewModel.cs:61-66,108`);
  `ShowCheck(false)` leaves the camera on only if a weapon still wants it (`:288-293`). The overlay must stay off when
  nothing is drawn (it costs a URP camera pass, `FirstPersonViewModel.cs:107`).
- A pending check is cancelled when: the wrist implant is missing, Reduced Motion, photo mode, no `PlayerCombat`, no
  health or the player is dead (`:107-111`); also on `OnDisable` (`:295`).
- Sound: only the generic `CitySoundCue.LatticeOpen` on entry from Play (`GameSession.cs:728`), the same clip the
  Lattice Jack and terminal save use (`CityAudio.cs:177`). There is no wrist-specific or close sound.

### 3.6 QA surface

`NativeSnapshot()` (`:38-52`) → `snapshot.json` `lattice.wrist` (`NativeQa.cs:201-204`): `active`, `firstPerson`,
`overlay`, `body`, `pistol`, `rifle`, `bodyMounted`, `pistolMounted`, `rifleMounted`, `checkMounted`, `armourFit`,
`blend`, `viewport[x,y,z]` of the check processor. The same snapshot carries `lattice.bootSeen`, `used`, `max`,
`minimap`.

## 4. LatticePanelLayout: sizing rules

`A/Scripts/LatticePanelLayout.cs` has one method, `FillModalViewport(hud, app)` (`:10-28`). Callers:
`MerchantPanel.cs:58` and `PackPanel.cs:64`. **The home app does not use it.**

Why it exists (`:8-9`): a vertical ScrollView gives its content unbounded height, so an app that wants its own inner
scroll regions needs an explicit height.

1. Find `hud.Q<ScrollView>("modal-scroll").contentViewport`; if it or `app` is null, do nothing (silently).
2. `app.style.flexShrink = 0`.
3. `Fit()`: read `viewport.layout.height`; ignore NaN or < 1; ignore changes under 0.5 px; otherwise
   `app.style.height = height` (pixels).
4. Re-fit on the viewport's `GeometryChangedEvent` and on the app's `AttachToPanelEvent`, and once immediately.

The window sizes themselves live in USS (all reference pixels on a 1920 × 1080 panel, scale match 0.5):

| Window | Default | `.small-window` | Source |
| --- | --- | --- | --- |
| Lattice home `#modal.lattice-home-modal` | 970 × 462, max 95 % × 88 % | 1130 × 565 | `LatticeShell.uss:11,24` |
| Pack `#modal.pack-modal` | 1000 × 512, max-height 92 % | 1176 × 648 | `LatticePack.uss:2,97` |
| Merchant `#modal.merchant-modal` | 860 × 440, max-height 91 % | 1050 × 575 | `LatticeTerminal.uss:165,217` |
| Settings | 840 × 650 | 1000 × 720 | `LatticeTerminal.uss:240,292` |
| Wide (fabricator, shop, journal, stash) | 1120 | 1280 | `LatticeTerminal.uss:237,290` |
| Transfer / loot | 1120 / 540 | 1310 / 710 | `LatticeTerminal.uss:238-239,291,293` |
| Lower-third dialogue | 860, max 94 % × 42 % | 1130 | `LatticeTerminal.uss:131,150` |

Root classes that switch layouts: `compact` (resolved width < 1780), `small-window` (physical width < 1500 or height
< 900) (`CityHud.cs:323-324`); `lattice-large-text` (Settings → "Interface text: Larger", `CityHud.cs:330`,
`SettingsPanel.cs:79`). The pack and merchant modals also set `#modal-scroll { flex-grow:1; max-height:none }` and
grow the scroll content container (`LatticePack.uss:3-4`; `LatticeTerminal.uss:166-167`).

## 5. Save data

Save version stays **4**; everything here is additive (`A/Scripts/Save/WardSaveData.cs:17,30-31`).

| Field | Type | Meaning | Source |
| --- | --- | --- | --- |
| `lattice.bootSeen` | bool | first boot finished | `LatticeModel.cs:11` |
| `lattice.unlockedModules` | string[] | installed module ids, sorted ordinal | `:12,175` |
| `lattice.activeModules` | string[] | requested Module-kind ids | `:175` |
| `lattice.loadedPrograms` | string[] | requested Program-kind ids | `:176` |
| `lattice.scannedIds` | string[] | discovery ids (`signal:`, `scan:`, `terminal:`) | `:176` |
| `hotbar[]` | `{slot, kind, itemId, programId}` | `kind` is the enum as an int (0 item, 1 program) | `HotbarModel.cs:7-13,88` |
| `character.equipped[]` / `character.modifications[]` | per slot id | holds the three core implants and socketed hardware (`CharacterState` version 2) | `CharacterModel.cs:489-494` |
| `unlockedTerminals`, `lastTerminalId` | string[] / string | Field Lattice Terminals (transit, not the device) | `WardSaveData.cs:42-45` |

Not saved (derived each time): `CapacityMax`, `CapacityUsed`, the online set, the selected program, the home tab,
animation and reveal state, program cooldowns.

Capture: `WardSaveGame.Capture` (`A/Scripts/Save/WardSaveGame.cs:118`). Autosave: `Device.Changed` → `MarkDirty`
(`:69`, unsubscribed `:88`); `Quickbar.Changed` → `MarkDirty` (`:71`).

Restore order in `Apply` (`:136-180`): pack (`:145`) → character (`:146`, which fills empty core slots) → crafting,
primer, orders, city visit → **`Device.Restore(data.lattice, true)` (`:164`) → `Quickbar.Restore(data.hotbar)` (`:165`)**
→ stash, journal, terminals, map, expedition, locks, survival. `applying=true` suppresses dirty marking throughout and
`dirty` is cleared at the end (`:178`).

Migration rules:
- **A v4 save with no `lattice` field** (`LatticeModel.Restore`, `LatticeModel.cs:179-201`): `BootSeen=true` (Continue
  never boots); "legacy" is detected as `unlockedModules` null **or empty** (JsonUtility can materialise an empty nested
  object, comment `:182-183`); in that case every `starter` module is installed **and requested**, so EMP and
  Overcharge keep working on Q/X. Otherwise starters are only guaranteed installed, so an explicit Unload survives a
  reload.
- **Core implants in old saves**: `CharacterModel.Restore` clears the equipment table, re-reads valid rows, then fills
  empty core slots (`CharacterModel.cs:488-490`). An old head or eye implant stays where it is and still earns that
  slot's core NCU; the empty wrist gets `lattice_wrist_processor`. Asserted by `SaveGameTests.cs:331-357` and the
  native check.
- **Hotbar**: `hotbar` null → defaults (medkit 3, nano cell 4); an entry without `kind` reads as an item
  (`HotbarModel.cs:91-104`). Program entries are restored **without** checking the program is known, so a binding to an
  unknown or uninstalled program stays in place and inert (`:100-101`; asserted in `LatticeModelTests.cs:97-101`).
- **Unknown module ids** in the three id arrays are kept in the sets and re-captured, but never come online
  (`Reconcile` walks the catalog only, `LatticeModel.cs:148-156`).
- **Re-applying the same save** is idempotent: no chip, credit or item is minted (`SaveGameTests.cs:379-389`).
- **New game**: `WardSaveGame.NewGame` (`:210-220`) calls `StartGame()` then saves at once, so the first save is written
  during the boot with `bootSeen:false`; finishing the boot fires `Changed` and autosaves `true`.

## 6. Player-facing strings that name the device or its parts

### 6.1 The device, shell and boot

| String | Where |
| --- | --- |
| Dock: "Lattice", "Loadout", "Journal", "Map", "Assistant" | `A/Scripts/LatticeShell.cs:12` |
| Dock tooltip "F1 · Lattice    Ctrl + arrows · Switch app" (and Tab/J/M/L variants) | `:13,63` |
| Boot: "OPTICAL INTERFACE DETECTED", "NEURAL LINK: DEGRADED", "EXTERNAL PROCESSOR: SEARCHING", "LATTICE INTERFACE DETECTED", "LINKING...", "LATTICE ONLINE" | `:14-17` |
| Boot tail: "CARTOGRAPHY · MODULE NOT INSTALLED", "THREAT ANALYSIS · MODULE NOT INSTALLED" | `:343` |
| "Any key · Skip" | `:138` |
| "LATTICE OS" | `:53` |
| "Software", "Hardware" (tabs) | `:71-72` |
| "HARDWARE LINK" | `:78` |
| "Inspect a linked implant" (tooltip) | `:81` |
| "SOFTWARE", "NCU", "STATE" | `:110-112` |
| "Expansion ports"; "Scanner · Module not installed", "Network · …", "Companions · …" | `:126-131` |
| "Bind"; "Select a hotbar key below, or drag Bind onto a key" | `:223-224` |
| "Choose a hotbar key for {label}." / "{label} assigned to {key}." | `:253,260` |
| "NCU {used} / {max}" (rail and walking HUD) | `:299-301` |
| "Inspect wrist" / "Inspect head" / "Inspect eye" | `:307` |
| "Not installed", "Offline", "Online", "Suspended"; "Install", "Unload", "Load" | `:315,317` |
| "NOMINAL" / "DEGRADED"; "OUTER BERMS" / "WARD"; "{n} cr" | `:330-331` |
| Window title "Processor"; footer "Ctrl + arrows · Switch app     Esc · Close" | `A/Scripts/CityHud.cs:425-426` |
| Footer left "WARD  /  TIR" (all modals) | `CityHud.cs:363` |
| "Field pack" / "Pack, loadout and colonist"; close "Close · Tab / Esc" | `CityHud.cs:396,362` |
| "Field Slate" / "Ward Archive · schematics, parts and places"; "Ask the Archivist" | `A/Scripts/Slate/SlatePanel.cs:118-119,75` |
| " Open Lattice (F1) after leaving the counter to install it." | `A/Scripts/GameSession.cs:235` |
| Notice speaker **"Lattice"** for program messages | `GameSession.cs:601,630,634`; `PlayerCombat.cs:560,589`; `Map/LatticeSensors.cs:74` |
| "Hotbar 1 and 2 are reserved for weapons." / "Install the program before assigning it to hotbar 3–0." / "{label} assigned to hotbar {key}." | `GameSession.cs:630,634` |
| "Lattice · Where have I seen this stamp?" (journal button) | `A/Scripts/Journal/JournalPanel.cs:47` |
| "SURVEY" (minimap title) | `A/Scripts/Map/MinimapView.cs:36` |
| "REMOTE NODE DETECTED", "LEGACY NETWORK RESPONSE", "IDENTITY CONFLICT" | `Map/LatticeSensors.cs:39-41,74` |
| "LOW THREAT", "MODERATE THREAT", "HIGH THREAT" | `Combat/CombatHud.cs:522` |
| "Q EMP", "X Overcharge" (combat hint) | `Combat/CombatHud.cs:196-198` |

### 6.2 Model and program messages

| String | Where |
| --- | --- |
| "Unknown Lattice module." | `A/Scripts/LatticeModel.cs:79` |
| "This software is already installed." | `:80` |
| "No compatible signal on file." | `:82` |
| "Tamsin stocks the {chip} at Field Supply." / "Carry the {chip or 'installation chip'} to install this module." | `:87` |
| "No installation source available." | `:91` |
| "Install {label} first." | `:93` |
| "Installed. Enable it to reserve capacity." | `:96` |
| "Module not installed." / "Software unavailable." / "Program unloaded." / "Module disabled." / "Online." | `:104,122-126` |
| "Needs {n} more capacity." | `:130` |
| "The Lattice core must stay fitted. Equip a compatible replacement instead." / "The Lattice core must stay fitted." | `A/Scripts/CharacterModel.cs:249,262` |
| Program statuses ("Program unavailable.", "Vitality link unavailable.", "Draw a weapon in the Outer Berms.", "Vitality full.", "Cooling down · N s.", "Needs N nano charge.", "Ready.") | `Combat/PlayerCombat.cs:523-544` |
| "Nano Repair restored vitality." / "No machine or surveyed wreck in scan range." / "Field scan recorded in the archive." / "Machine profiles recorded in the archive." | `PlayerCombat.cs:560,583,588` |
| "Need N nano charge for EMP Disruptor." / "EMP Disruptor pulsed …" / "Need N nano charge for Nano Overcharge." / "Nano Overcharge … active …" | `PlayerCombat.cs:472,488,498,507` |
| Hotbar fallback "Program" / "Program unavailable." | `A/Scripts/HotbarView.cs:73,89` |

### 6.3 Data assets

| String | Where |
| --- | --- |
| Module labels and descriptions (7 rows, section 2.2) | `A/Resources/LatticeCatalog.asset:16-99` |
| "Karaveen Neural Link", "Salvaged Ocular Display", "Salvaged Lattice Processor"; each "Permanent baseline Lattice hardware." | `A/Data/CityCatalog.asset:2160-2161,2176-2177,2192-2193` |
| "Neural Buffer" ("Adds two NCU to the core link."), "Processor Accelerator", "Nano Regulator", "Signal Amplifier" | `CityCatalog.asset:2208-2260` |
| Four chip names and their "open Lattice (F1)" descriptions | `CityCatalog.asset:2276-2325` |
| Stat labels "Lattice Capacity" (unit NCU), "Lattice CPU Speed", "Nano Cost Reduction", "Lattice Signal Range" | `A/Resources/CharacterCatalog.asset:642-665` |
| Slot labels "Head", "Eye", "Wrist" (section IMPLANTS) | `CharacterCatalog.asset:695-717` |

### 6.4 Names that say "Lattice" but are **not** the device (do not rename with it)

- Transit: "E · Use Lattice Jack" (`GameSession.cs:177`), "Sector lattice" / "Lattice Jack · Athen Hill uplink"
  (`CityHud.cs:388`), "Use the Lattice Jack" / "LATTICE JACK" (`Journal/QuestJournal.cs:139,151`), map place
  "Lattice Jack" (`Map/WorldMapData.cs:145`), every string in `Combat/LatticeTerminal.cs` ("Lattice Terminal",
  "Waystation Lattice Relay", "Ward · Lattice Jack", "Field Lattice Terminal · fast travel to the Outer Berms.",
  `:13-17,58-72,112,119,276,298,314-315`), `GameSession.cs:536-564`, `BurnZones/Expedition.cs:151-152` ("The Lattice will
  not disassemble contamination…"), `Berms/FieldDataSlate.cs:73`, the Warden Relay Key description
  (`CityCatalog.asset:1539`).
- Items: "Quantum Lattice Shard" (`lattice_shard`), "Lattice-Focused Barrel" (`barrel_lattice_focused`), and their
  Slate pages.
- Internal names that tests or tools read: GameObject "Lattice wrist processor", "First-person Lattice check"; model
  nodes "Wrist strap", "Controller housing"; all `lattice-*` element names (section 8.4).

## 7. Design intent and Carl's recorded decisions (three documents)

### 7.1 `docs/plans/lattice-device-20261124-plan.md` (the device plan)

"Guiding Direction & User Decisions" (`:13-18`):
1. **The device IS the UI** (Star Citizen mobiGlas): the wrist-mounted Lattice, linked to the neural and ocular
   implants, is one in-world OS shell hosting the personal apps.
2. **The compass is available from minute one.**
3. **The minimap is an earnable upgrade**: no HUD minimap at start (`CARTOGRAPHY: MODULE NOT INSTALLED`); a Cartography
   module unlocks it; higher sensor tiers add threat and signal overlays.
4. **Preserve the canon mystery and the visual chrome**: never settle the cause of Tir's isolation or the AI's identity;
   keep Ward's worn bronze rails, charcoal enamel, ivory lettering, restrained cyan, Reduced Motion, keyboard access and
   Adaptive HUD.

Architecture it set (`:40-142`): physical hardware in `CharacterModel`, software and capacity in a `LatticeModel` on
`GameSession`; three locked starter implants; derived stats `latticeCapacity`, `latticeCpuSpeed`, `nanoCostReduction`;
hardware sockets on implants, **never on the belt**; additive `WardSaveData.lattice` on v4 with the five fields now in
code; shell = status bar + dock across the five personal states, world interactions (dialogue, shop, fabricator, stash,
loot, rest, grid, pause, settings) unchanged; filament lines wrist → head → eye; wrist raise + chime with crisp UI
Toolkit for the OS; boot overlay with the six canonical lines; Slate reframed as the Lattice Assistant with `scan:`,
`npc:`, `terminal:` gates and a deterministic requirement advisor; nano programs on hotbar 3–0 bypassing carry mounts;
Threat Analysis as an upgrade over default health bars; one Ghost Network signal beat that stays unexplained.

Three open decisions it listed (`:158-162`) and how the code settled them: chip source → **Tamsin at Field Supply**;
minimap placement/orientation → outside this scope (`MinimapView`, `Settings.Interface.minimapHeadingUp`); device hotkey
→ **F1** (K is taken by the bench pin).

Differences between that plan and what was built: the plan mounts the wrist unit through `PlayerGearVisuals` and
`ViewModelArmourMirror` (`:90`); the code uses its own `LatticeWristVisuals`. The plan lists three dimmed "future app"
dock slots (`:84`); the code puts them in a collapsed "Expansion ports" list in the home app instead.

### 7.2 `docs/plans/lattice-ui-20261124/README.md` (interface design)

- **Carl's direction** (`:5`): "a green, old-school terminal interface across **every gameplay screen**, including
  trade, dialogue and crafting", driven by the wrist processor and the optical display.
- **Carl's follow-up on size** (`:13`): keep as much of the game visible as possible; small type, aligned tables, a
  selected-row inspector. Measured targets: pack 1000 × 512 at 1080p (from 74 % of the screen to 25 %), 784 × 432
  physical at 720p; quiet Adaptive HUD under 5 % coverage; 13 px table values, 11–12 px headers, 14–16 px titles,
  15–17 px dialogue (`:21-26`).
- Colour roles now in `LatticeTerminal.uss:2-13` (glass `#0C1511`, inset `#14221A`, ink `#9AD8AB`, focus `#C4FFD1`,
  selected `#A6E8B6`, prose `#E7EBDF`, muted `#A8B9AC`, tracked `#F1BB68`, danger `#FF9988`, rail `#77644A`) (`:58-67`);
  each state has a second, non-colour cue.
- Type: Liberation Mono for instruments (prototype; licensed face before shipping), ColonySans for prose (`:69`).
- **Input contract** (`:108`): add a device-home action, F1; keep Tab, J, M, L; dock reachable by mouse and keyboard;
  plain Tab closes Loadout; Ctrl+Left/Right for the dock; Esc closes the innermost detail first; switching apps cancels
  drags and never passes through Play; trade, bench, dialogue and settings own their keys.
- **Presentation rules** (`:110`): the dock belongs to the five personal apps only; a counter, conversation or bench
  uses the same materials with its own actions.
- **Motion and sound** (`:112`): "One short wrist-check pose and quiet click on entering the shell. App changes only
  move selection. No flicker loop or full-screen scanline effect. Reduced Motion presents the final state immediately,
  including the boot text." Explicit pose hand-off is required for: opening during weapon lowering, first person
  unarmed, closing mid-pose, conversations, returning to aim. Also (`:95`): "Trigger the wrist raise only on entry to
  a personal app."
- **Capacity rules** (`:116-125`): permanent degraded baseline link; compass, base vitals, objective guidance, full map,
  archive and app navigation work at zero free capacity; installed / enabled / online / suspended are distinct; a
  program's cost is reserved once when loaded and a hotbar key costs nothing; a refused manual load leaves the
  allocation intact; on hardware loss suspend lowest priority first, ties by id. Worked QA example: budget 6, costs 2 + 3
  → 5/6; remove a 2-NCU buffer → the program suspends, the minimap stays, the hotbar says "Needs 1 more capacity".
- **Engineering invariants** (`:131-140`): append to the state enum; a shell switch never goes through Play; v4
  additive save; restore pack and character first, then Lattice, then hotbar; existing pre-Lattice saves bypass the
  intro; wrist check has lower priority than safety-critical rig transitions; "Reduced Motion uses a static diagnostic
  and never obscures aim"; entering the wrist app never grants fast travel (`:104`); moving today's threat tier colours
  behind a module would be a gameplay change (`:51`).
- Six delivery slices (`:146-153`); the first shippable milestone is the Mira trade journey plus the pack and a stat
  table.

### 7.3 `docs/plans/lattice-ui-20261124/IMPLEMENTATION.md`

- First milestone: walk to Mira, dialogue into the shop, buy a Water Flask, sell a Scrap Coil, inspect in the compact
  pack, walk away; credits **25 → 21 → 22** (`:5,28`).
- Three workers by file group; only the lead runs Unity (`:7,13,18-24`).
- Footprint and type acceptance numbers (`:34-35`); "Review the first native milestone with Carl before propagating
  its density throughout the game" (`:38`).
- Slice 4 exit test (`:48`): fresh, legacy and repeated loads preserve everything; an empty core gains its starter once;
  **"A basic ocular display gives zero Optic Suite combat bonuses."**
- Slice 6 (`:50`): existing EMP/Overcharge keep one shared cost/cooldown path; slot 3–0 program assignments survive
  reload or suspension; provision auto-assignment cannot overwrite a program; a repeated encounter or reload cannot
  replay the first signal.
- "Proposed defaults" (`:65`): F1 for device home, minimap north-up above the bottom-right hints, Tamsin sells the first
  Cartography chip, price set after measuring early earnings. "These decisions can be changed independently."
- One playable build, single Unity job queue, evidence under `unity/evidence` (`:61`).

### 7.4 What actually shipped against these plans

`unity/evidence/lattice/20261124/README.md`: player built from `5b22eccb2`; 849 Edit Mode tests; eight native suites,
264 checks, including "Device progression 51" (this scope's native check, run `lattice-device-r4`). Pack measured
1000 × 512, merchant 860 × 440, stats 784 × 432 at 720p, quiet HUD 2.73 % at 1080p. The wrist's draw-call cost could
not be measured (the counter returned zero). `art/lattice_wrist_20261124/README.md` ends: "The attachment, skin
clearance and pose still need that in-game review." Nothing in these documents records Carl accepting the shell or the
wrist model; the brief of the same afternoon asks for it all to be replaced.

## 8. What the tests and the native check assert

### 8.1 `A/Tests/Editor/LatticeModelTests.cs` (5 tests)

| Test | Asserts |
| --- | --- |
| `ChipInstallationIsAtomicAndNeedsAnExplicitEnable` (`:8-27`) | unknown id fails; install consumes exactly one chip and no credits; second install fails; installed ≠ capability; exactly one `Changed` per successful install and per enable; enabling gives the capability and `CapacityUsed == 2`. |
| `HardwareLossSuspendsAndRestoresByPriorityWithoutLosingRequests` (`:29-57`) | with 6 NCU and costs 2 (prio 100), 3, 3 (both prio 40) the tie is broken by id (`a_scan` before `z_repair`): 5 used; at 4 NCU the chart stays, scan is enabled but not online and reports "Needs 1 more capacity"; a manual re-enable is refused with that text and leaves it disabled; back at 6 NCU a restore brings scan online, not repair. |
| `MissingLegacySoftwareRestoresDefaultVerbsWhileExplicitUnloadSurvives` (`:59-72`) | a v4 JSON without `lattice` parses; `Restore(legacy.lattice, true)` → `BootSeen`, EMP online; after an explicit unload and a capture/restore, EMP is installed but not online. |
| `StorySoftwareRequiresTheDiscoveredSignalAndIsGrantedOnlyOnce` (`:74-85`) | install refused before discovery; `Discover` true once then false; install once; `Tier(LegacySignal) == 3` when enabled. |
| `HotbarSeparatesProgramsFromPhysicalItemsAndKeepsUnknownBindingsInert` (`:87-102`) | no program on slot 1; a program and an item may share an id in different slots; `Swap` moves kinds; a fresh model with no program validator still restores the program binding with `kind == Program`. |

### 8.2 `A/Tests/Editor/LatticeWristVisualTests.cs` (3 tests)

- `WristProcessorImportsWithSeparateHousingAndAdjustableStrap` (`:9-19`): `Resources.Load<GameObject>("Lattice/WristProcessor")`
  is not null; at least two `MeshFilter`s with meshes; transforms named exactly **"Wrist strap"** and
  **"Controller housing"**; no colliders.
- `ThirdPersonShellRevealsDuringWristHold` (`:21-26`): `ThirdPersonRevealOpacity(0.17) < 0.1`; `(0.32)` in 0.4–0.6;
  `(0.42) == 1`.
- `WristCheckRisesHoldsAndReturnsInOneShot` (`:28-36`): `CheckWeight` is 0 at −0.01 and 0; 0.35–0.6 at 0.08; exactly 1
  at 0.25; 0.4–0.7 at 0.52; 0 at 0.65.

These two pin the public static curve functions and the constants 0.17 / 0.42 / 0.65 / 0.22. A held-raise animation
with different timing fails them until the tests are deliberately rewritten.

### 8.3 `A/Tests/Editor/LatticeTerminalTests.cs` (6 tests; the transit relay, not the device)

Key gating, permanent unlock, combat lock (`:114-136`); a live terminal needing the Warden Relay Key, recording the
`terminal_hint:berms_mid` flag, staying online after the key is removed (`:138-163`); an engaged droid blocking unlock,
save and both travel directions (`:165-204`); `WardSaveData.CurrentVersion == 4`, `unlockedTerminals`/`lastTerminalId`
round trip and Continue waking at the terminal with a notice containing "Waystation Lattice Relay" (`:206-239`);
two-way travel through `CityState.Grid` with the exact id `terminal:berms_mid` and label
"Outer Berms · Waystation Relay" (`:241-276`); the world-map relay place `lattice:berms_mid` shown only once unlocked
(`:278-295`). The rig calls `session.StartGame()` in Edit Mode and expects Play, not the boot. A UI rebuild should not
need to touch these, but they fail if `CityState.Grid`, `GridDestinations`, `SelectDestinationById` or the terminal
strings change.

### 8.4 Related assertions just outside the scope

`SaveGameTests.cs:331-390` (`LatticeLoadsLegacySlotsAndRoundTripsDesiredSoftwareAndTypedHotbar`): legacy apply keeps a
Fine targeting implant and its augmentation, fills eye and wrist, `CapacityMax == 6`, keeps the old medkit binding,
`HasEyeImplant` is **false** with only the display; Tamsin sells the chip and Mira does not; buy + install + enable
costs exactly the chip price; two successive applies of the same save change nothing. `LoadoutFixTests.cs:39` and
`SaveGameTests.cs:313-326` expect `lattice_ocular_display` in the eye slot by default and unequip to be refused.
`SlateTests.cs:158` exercises the advisor ("What would let me equip this rifle?"). `LatticeNavigationTests.cs` exists
and references the Lattice (not read; it belongs to the navigation map).

### 8.5 `unity/tools/check_lattice_device_native.py` (native, real input, private display)

Harness: imports `qa` from `unity/evidence/gameplay-v2/20260930-reqa2` (`:16`); output dir from `ATHEN_OUT` (`:19`);
phases chosen with `ATHEN_LATTICE_QA_PHASES` (default `boot,progression,reduced`, `:467-468`). Passing requires every
phase and **every** check, including the ones marked non-fatal (`:481-482`). The last recorded run passed 51 checks.

UI element names it drives or reads: `lattice-boot-overlay`, `lattice-action-<moduleId>`, `lattice-bind-<moduleId>`,
`lattice-hotbar-5`, `lattice-hotbar-7`, `lattice-tab-hardware`, `lattice-tab-software`, `lattice-port-implant_wrist`,
`modification-socket-0`, `install-augmentation-lattice_buffer`, `remove-augmentation`, `equipment-inspector-scroll`,
`character-scroll`, `modal-scroll`, `merchant-search`, `merchant-item-<itemId>`, `merchant-trade`, `choice0`,
`startup-settings`, `settings-reduced-motion`. Clicks are computed from element bounds scaled by layout width / 1920
(`:47-71`). State names read: `MainMenu`, `LatticeBoot`, `Play`, `Lattice`, `Inventory`, `Dialogue`, `Shop`,
`Settings`. Keys sent: Return, F1, Escape, e, g, 1, 2, 5, 7. Other tools use more shell names:
`check_lattice_field_native.py:79,102,118-119` (`lattice-app-lattice`, F1/j/m/l → `Lattice`/`Journal`/`Map`/`Slate`),
`check_lattice_navigation.py:97-98,243-307`.

**Phase `boot`** (`:112-142`), launched with `--athen-lattice-boot`:
- Return on the menu enters `LatticeBoot`; `lattice-boot-overlay` is visible.
- After 2.2 s, pressing F1 returns to Play; the player has moved less than 0.025 m and the device did not open.
- The save has `lattice.bootSeen` true and equipped slots including `implant_head`, `implant_eye`, `implant_wrist`.
- Snapshot `lattice.max == 6` and `minimap` false.
- First person, bare arms: `wrist.armourFit == 0`; a wrist check (below) at the lower left.
- Relaunch and Continue: Play with no boot overlay.

**`wrist_check(name, first_person)`** (`:208-230`): press F1 (60 ms), wait for `Lattice`; within 2 s
`wrist.blend >= 0.97`; then `wrist.active` is true and `wrist.firstPerson == first_person`; capture. In first person
(non-fatal but counted): `wrist.overlay`, `wrist.checkMounted`, and **at least 100 "phosphor" pixels** in the capture's
lower-left strip (x 10–24.5 %, y 59–90 %), a pixel counting when `g >= 65 and g − r >= 24 and g − b >= 8` (`:233-245`).
Then Escape → Play, and `wrist.active` false within 2 s. Frame profile saved per check.

**Phase `progression`** (`:303-441`), from a hand-written legacy v4 save (`fixture`, `:145-171`: 160 credits, rifle and
pistol, `targeting_implant_mk1` in head with `aug_cognition`, `optic_suite_mk1` in eye, arm guards and gloves, no
`lattice` field):
- Continue keeps head and eye implants, fills the wrist with `lattice_wrist_processor`, keeps the augmentation.
- At Tamsin's counter (talk prompt contains "Tamsin", `choice0` opens `Shop`, shop name "Field Supply"): buy by search
  text `cartography` (16 cr), `nano repair` (32), `field scan ping` (25), `neural buffer` (34); each quantity becomes 1
  and credits drop by exactly that price.
- Third person: `bodyMounted`, `pistolMounted`, `rifleMounted` all true; idle profile; a third-person wrist check.
- F1: `used == 2` (EMP + Overcharge, non-fatal); Install Cartography → chip quantity 0 and `minimap` still false; Load →
  `minimap` true and `used == 4`; install and load Nano Repair, Bind, click `lattice-hotbar-5`; install Field Scan and
  try to load it → refused, `used` stays 6.
- Damage 38, tap 5: health rises by more than 20 and nano falls; tap 5 again: notice contains "Cooling down".
- `hardware_capacity` (`:282-300`): from home → (hardware tab if shown) → `lattice-port-implant_wrist` → state
  `Inventory` → socket 0 → install Neural Buffer → `max == 8`, buffer consumed. Unload Overcharge, load Scan, bind to 7,
  `used == 8`. Remove the buffer: `max == 6`, `used == 6`, `minimap` true, buffer back in the pack (Repair, priority 60,
  is the one suspended). Tap 5: notice contains "more capacity". Refit: `max == 8`, `used == 8`.
- Tap 7 with no machine near: nano unchanged, no `scan:` record.
- First person unarmed: `wrist.overlay` false (the overlay camera is not running); `armourFit == 2` with arm guards;
  a first-person wrist check.
- G sets the pack down and `wrist.bodyMounted` stays true.
- For pistol (key 2) and rifle (key 1): the view model shows, `wrist.pistol` / `wrist.rifle` true, a first-person wrist
  check runs from the armed state, and afterwards the weapon view model is visible again, the wearable is on it and
  `wrist.firstPerson` is false.
- Near a live machine (within 28 m): tap 7 spends at least 10 nano; the save has a `scan:` id.
- Save has a hotbar row `slot 5, programId "nano_repair"` and `cartography_mk1` in `lattice.activeModules`.
- Relaunch and Continue: no boot overlay, `minimap` still true.

**Phase `reduced`** (`:444-464`): turn on Reduced Motion from the start-menu settings; Return enters `LatticeBoot` and
the label starting "OPTICAL INTERFACE" already contains "LATTICE ONLINE"; Play follows by itself; in first person F1
opens the device with `wrist.active` false and `wrist.overlay` false.

## What must not break

**Gameplay and state**
1. Opening any personal app blocks movement and gameplay input but does **not** pause time
   (`GameSession.cs:806`). Changing that is a gameplay decision (droids, survival drain, radio queue, day clock) and
   must be explicit.
2. App switching never passes through Play (`GameSession.cs:722-729`); the cursor is never re-locked and the player
   never moves or fires between apps.
3. Key contract: F1 home, Tab Loadout (plain Tab closes it), J, M, L, Ctrl+Left/Right, Esc innermost-first; shortcuts
   suppressed while typing, dragging or with a captured pointer (`CityHud.cs:274-279`), in photo mode and at the bench;
   L stays the item lock while an `inv-*` tile has focus.
4. The boot: once per new game, never on Continue, skippable only on key **release**, 0.18 s input dead time, HUD panels
   staged in, Reduced Motion shows everything at once. `--athen-qa` skips it unless `--athen-lattice-boot` is passed.
5. Capacity semantics: installed / requested / online / suspended; priority order from the catalog; refused manual
   load leaves the allocation intact; automatic resume when capacity returns; exactly one `Changed` per mutation.
6. Chip install is atomic and consumes exactly one chip; installing does not enable.
7. EMP (Q) and Overcharge (X) depend on their programs being online; all four programs share one cost and cooldown
   path (`PlayerCombat.cs:511-518`). The exact status string `"Ready."` gates execution and hotbar dimming.
8. Baseline features are never gated by progression: compass, vitals, objective, full map (M), journal, archive, app
   navigation. Only the minimap, sensor contacts, threat words and the legacy signal are gated.
9. Core implant rules: three core slots always occupied; core NCU follows slot occupancy; an ocular **display** must
   not grant Optic Suite combat bonuses (`PlayerCombat.cs:158`; `SaveGameTests.cs:359`).
10. Hardware is fitted in the Loadout implants page (`lattice-port-*` → `Inventory` + `InspectImplant`); the home app
    only links there.

**Saves**
11. `WardSaveData.CurrentVersion` stays 4; field names `lattice.bootSeen`, `unlockedModules`, `activeModules`,
    `loadedPrograms`, `scannedIds`, and `hotbar[].slot/kind/itemId/programId` are JsonUtility names: renaming a C# field
    silently drops the data.
12. Module ids (`cartography_mk1`, `tactical_sensor_mk2`, `legacy_signal_mk3`, `emp_pulse`, `nano_overcharge`,
    `field_scan_ping`, `nano_repair`), chip and hardware item ids, slot ids (`implant_wrist`, `implant_head`,
    `implant_eye`), stat ids (`latticeCapacity`, …) and discovery prefixes (`signal:`, `scan:`, `terminal:`) are saved
    or looked up by string. Rename display names only.
13. Restore order pack → character → Lattice → hotbar, with dirty marking suppressed; legacy detection (empty
    `unlockedModules` = re-enable starters); re-applying a save is idempotent.
14. `LatticeCapability` and `LatticeModuleKind` are serialized as ints in the catalog asset; `HotbarBindingKind` as an
    int in saves. Append only.

**Presentation plumbing that other code leans on**
15. `LatticeShell`'s constructor needs `#modal`, the `modal-scroll` ScrollView and `#identity`; removing any of them
    from the UXML throws at HUD start. `LatticePanelLayout` silently does nothing without `modal-scroll`, which leaves
    the pack and merchant without a height.
16. The wrist component drives `#modal`'s opacity through the callback bound at `CityHud.cs:119`. If the shell stops
    living in `#modal`, re-point the callback; `CancelCheck`/`FinishShellReveal` must still leave opacity at 1.
17. Third-person posing saves and restores the three left-arm rotations every frame (`LatticeWristVisuals.cs:93,266-286`).
    A held raise must keep that discipline or the pose accumulates on states with no animation keys.
18. The weapon overlay camera is shared: enable it only through `WeaponOverlayWanted` / `FirstPersonCheckVisible`, and
    keep it **off** when nothing is drawn (asserted natively).
19. Weapon hand-off: the first-person weapon lowers by itself because `FirstPersonViewModel` requires
    `State == Play`; the wrist waits at most 0.45 s; after closing, the weapon view model must come back and the wearable
    must still be on it. In third person a drawn weapon most likely suppresses the wrist pose today (section 3.5).
20. Reduced Motion and photo mode: no pose, no overlay, shell opaque at once.
21. Bone names `LeftArm`, `LeftForeArm`, `LeftHand`, `Head`; the mounted object's name "Lattice wrist processor" (it is
    searched for by name at `LatticeWristVisuals.cs:231`) and its parent name `LeftForeArm` (QA "mounted").
22. Model contract: `Resources/Lattice/WristProcessor` loads as a GameObject with nodes "Wrist strap" and
    "Controller housing", at least two meshes, no colliders; +Y dorsal, +Z toward the fingers, metres. `Fit()` scales
    the strap and lifts the housing by name. The file is generated: a hand-edited GLB is overwritten by
    `build_processor.py`.

**Tests and tools**
23. `LatticeWristVisualTests` pin `CheckWeight` and `ThirdPersonRevealOpacity` values at 0.08, 0.17, 0.25, 0.32, 0.42,
    0.52, 0.65 s. Changing the animation means rewriting those tests on purpose.
24. The native check needs: the `lattice.wrist` snapshot fields (`active`, `firstPerson`, `overlay`, `blend` reaching
    ≥ 0.97 within 2 s of F1, `active` false within 2 s of Esc, the three `*Mounted`, `checkMounted`, `armourFit`,
    `pistol`, `rifle`); the element names in 8.5; the state names; the prices 16 / 32 / 25 / 34; notices containing
    "Cooling down" and "more capacity"; and a **green** lower-left device face (≥ 100 pixels with g − r ≥ 24 and
    g − b ≥ 8). A pale-cyan or amber screen, or a wrist held anywhere but the lower left of the frame, fails that last
    check, and one failed non-fatal check fails the suite.
25. `CityState` member names are read as strings by every native script; the enum is append-only by convention
    (`GameSession.cs:10-13`).
26. The QA harness module lives in `unity/evidence/gameplay-v2/20260930-reqa2/qa.py`; do not move or "tidy" that
    evidence folder.
27. Strings other code or tests match literally: "Ready.", "Needs {n} more capacity.", "Cooling down", the boot's first
    line starting "OPTICAL INTERFACE" and containing "LATTICE ONLINE", "Waystation Lattice Relay",
    "Outer Berms · Waystation Relay", "Warden Relay Key", "permanently online".
28. Canon: the six boot lines are in `lore.md:99-106`; the machine identity and the cause of Tir's isolation stay
    unresolved (`IDENTITY CONFLICT` explains nothing).
