# Neural Lattice Interface (Lattice Device) — Implementation Plan

**Date:** 24 November 2026  
**Scope:** Native Linux Unity game (`unity/AthenHill`)  
**Authority & References:**
- Setting canon: [lore.md](../../lore.md) (`## The Lattice (Neural Lattice Interface)`)
- Fuller design vision: `~/Documents/teknetik/AI/Ashfall/Ashfall - Core Narrative and Gameplay Vision.md`
- UI & visual standard: [unity/DESIGN.md](../../unity/DESIGN.md)
- Production rules: [AGENTS.md](../../AGENTS.md)

---

## 1. Guiding Direction & User Decisions

1. **The device IS the UI (Star Citizen mobiGlas concept):** The wrist-mounted Lattice (linked to the neural and ocular implants) acts as a unified in-world OS shell hosting the player's personal apps rather than separate, disconnected menus.
2. **Compass stays available from minute one:** Early-game navigation depends on the heading compass and tracked markers to find NPCs and objectives in Ward and the Outer Berms.
3. **Minimap is an earnable Lattice upgrade:** At game start the HUD has no minimap (`CARTOGRAPHY: MODULE NOT INSTALLED`). Acquiring and slotting a Cartography module unlocks the HUD minimap, with higher-tier sensor modules adding tactical threat and signal overlays.
4. **Preserve canon mystery & visual chrome:** Do not settle the true origin of Tir's isolation or the AI's identity in player-facing text. Retain Ward's worn bronze rails, charcoal enamel, ivory lettering, restrained cyan focus/lattice illumination, `Reduced Motion`, keyboard accessibility, and `Adaptive` HUD behavior.

---

## 2. Existing Codebase Foundations

The project already contains most of the structural scaffolding required, so the Lattice should integrate directly rather than creating parallel systems:

| Existing System | Location | How Lattice Integrates |
| --- | --- | --- |
| 2D Implant Body Map | `Scripts/AnatomyLayout.cs`, `Scripts/CharacterLoadoutPanel.cs` | Already anchors `implant_head`, `implant_eye`, and `implant_wrist` with 3 augmentation sockets per implant. |
| Character Stats & Upgrades | `Scripts/CharacterCatalog.cs`, `Scripts/CharacterModel.cs`, `Resources/CharacterCatalog.asset` | Already supports derived stats, `SlotLocked`, `TryUpgradeImplant`, tiers (`Improvised`–`Experimental`), and implant retention on death (`LoseEquipment`). |
| Personal Modal Host | `Scripts/CityHud.cs`, `UI/CityHUD.uxml` | `Inventory` (`Tab`), `Journal` (`J`), `Map` (`M`), and `Slate` (`L`) already share the single `#modal` container. |
| World Map & Survey | `Scripts/Map/WorldMap.cs`, `WorldMapPanel.cs`, `WorldMapSurvey.cs`, `WorldMapMath.cs` | Already owns discovered sites, survey textures, schematic `Painter2D` drawing, and tracked mission markers. |
| Field Slate & Archivist | `Scripts/Slate/SlatePanel.cs`, `SlateArchive.cs`, `SlateAssistant.cs` | Already implements a discovery-gated archive (`recipe:`, `place:`) and offline/online Q&A assistant. |
| Journal Lattice Hook | `Scripts/Journal/JournalPanel.cs` | Already includes a diegetic `"Lattice · Where have I seen this stamp?"` query button for the freight investigation. |
| Movable & Adaptive HUD | `Scripts/HudWindowLayout.cs`, `Scripts/HudPresentation.cs` | Already persists dragged HUD panel positions and fades quiet panels in `Adaptive` mode. |
| Character Gear & Hotbar | `Scripts/PlayerGearVisuals.cs`, `Scripts/HotbarView.cs`, `Scripts/CarryMounts.cs` | Supports bone-mounted visible gear prefabs and configurable hotbar slots `3–0`. |
| Save System | `Scripts/Save/WardSaveData.cs` | Uses additive fields on `CurrentVersion = 4` so older saves remain loadable. |

---

## 3. Architecture & System Design

### 3.1 Core Data & Capacity Model (`LatticeModel`)

Separate **physical hardware** (handled by `CharacterModel`) from **software/capacity state** (handled by a new `LatticeModel` attached to `GameSession`):

- **Starter Physical Hardware (`CharacterCatalog.initialEquipment`):**
  - `implant_wrist` — Salvaged Lattice Processor (base Lattice Capacity + 3 hardware sockets).
  - `implant_head` — Karaveen Neural Link (neural stability, link capacity + 3 sockets).
  - `implant_eye` — Salvaged Ocular Display (HUD projection + 3 sockets).
  - All three core slots are protected via `CharacterModel.SlotLocked` so they cannot be unequipped into the pack—only upgraded (`TryUpgradeImplant`) or socketed with hardware modules.
- **Derived Lattice Stats (`CharacterCatalog.asset`):**
  - `latticeCapacity` (NCU-style budget): driven by wrist/neural hardware + upgrades + optional Intellect/Resolve trickle.
  - `latticeCpuSpeed`: affects nano program execution/cooldowns.
  - `nanoCostReduction`: lowers nano expenditure on active programs.
  - Hardware upgrades (processors, RAM units, neural buffers, signal amplifiers, nano regulators) socket into the Lattice implants—**never** into belt slots (belts carry physical holsters, ammo, and med pouches).
- **Software & Capacity Budget (`LatticeModel`):**
  - Tracks unlocked software modules, active toggles, loaded nano programs, and future companion links.
  - Every active module/program reserves `capacityCost` against `CharacterModel.Stat("latticeCapacity")`. If hardware capacity ever drops below active usage, lowest-priority modules suspend gracefully rather than corrupting state.
  - Exposes fast capability queries (`Lattice.Has(LatticeCapability.Minimap)`, `Lattice.Tier(LatticeCapability.ThreatAnalysis)`) and a `Changed` event subscribed to by HUD and gameplay systems.
- **Additive Save Persistence (`WardSaveData.cs`):**
  - Add `public LatticeState lattice;` to `WardSaveData` (retaining `CurrentVersion = 4`):
    - `bool bootSeen`
    - `string[] unlockedModules`
    - `string[] activeModules`
    - `string[] loadedPrograms`
    - `string[] scannedIds` (for discovery-gated assistant/archive entries)
  - Older saves without `lattice` auto-populate the starter locked hardware and baseline state (`bootSeen = true`) so existing playthroughs keep working seamlessly.

---

### 3.2 Lattice OS Shell ("The Device IS the UI")

Wrap the player's personal screens (`CityState.Lattice`, `Inventory`, `Journal`, `Map`, `Slate`) in a shared **Lattice OS shell** inside `#modal`, keeping world interactions (`Dialogue`, `Shop`, `Fabricator`, `Stash`, `Loot`, `Rest`, `Grid`, `Paused`, `Settings`) unchanged:

- **Top OS Status Bar** (persistent across all Lattice apps):
  - `LATTICE OS` · Link status (`DEGRADED` → `NOMINAL`) · live `NCU used / max` meter · in-world time (`CityTimeOfDay`) · district · credits.
- **Bottom App Dock (mobiGlas-style launcher):**
  - Clickable / keyboard-accessible app switcher so the player can jump between apps without closing and reopening:
    1. **LATTICE** (`K` / `F1`) — System Overview, Hardware link diagnostics, System Modules list (showing active NCU costs and `MODULE NOT INSTALLED` stubs), and Nano Programs manager.
    2. **LOADOUT** (`Tab`) — Existing Field Pack, Primary/Secondary, Stats, Implants, Armour.
    3. **JOURNAL** (`J`) — Existing Missions & Ward Notes.
    4. **MAP** (`M`) — Existing Warden Survey Sheet.
    5. **ASSISTANT** (`L`) — Existing Field Slate reframed as the Lattice Archive & AI Assistant.
    6. **Locked Future Apps** (dimmed slots with `MODULE NOT INSTALLED` tooltips): **SCANNER**, **NETWORK**, **COMPANIONS**.
- **Existing Hotkeys Preserved:**
  - `Tab`, `J`, `M`, `L` continue to open straight to their respective apps inside the Lattice OS; `Esc` (or repeating the app hotkey) closes the device.
- **2D Implant Body Map Visual Link (`AnatomyLayout.cs`):**
  - Render subtle cyan filament lines connecting `implant_wrist` → `implant_head` → `implant_eye` on the 2D scan so the three-part Lattice hardware reads immediately as one integrated system.
- **Diegetic Wrist Raise & Audio (3D + Crisp UI):**
  - Attach a wrist-mounted Lattice unit to the hero base's left forearm (`PlayerGearVisuals` + mirrored onto `TS_FPArms.glb` via `ViewModelArmourMirror`) with a restrained cyan emitter LED/glow.
  - Opening any Lattice app smoothly blends the left forearm into a wrist-check pose (third-person upper-body arm pose; brief lower-left forearm raise in first-person) accompanied by a short electronic chime, while rendering the actual OS in crisp UI Toolkit (`Reduced Motion` skips the pose/reveal transition).

---

### 3.3 Baseline HUD vs. Upgradeable Minimap

- **Always-On Baseline HUD (from starter degraded Lattice):**
  - **Heading Compass** (always active: cardinal ticks, tracked mission diamond, Ward/Berms POIs).
  - **Vitals & Survival** (`identity`: Vitality, Nano, Food/Water, XP, plus a compact cyan `NCU` line).
  - **Field Notes, Hotbar, Event Log, Interaction Prompt.**
- **Upgradeable HUD Minimap (`MinimapView`):**
  - **Start state:** Hidden on the HUD; listed in the `LATTICE` app as `CARTOGRAPHY · MODULE NOT INSTALLED`.
  - **Shared Renderer (`WorldMapRenderer`):** Extract survey-image placement, schematic `Painter2D` drawing, trails, and marker drawing from `WorldMapPanel` so both the full `M` sheet and the HUD minimap share one renderer with **zero extra cameras or render textures**.
  - **HUD Integration:** Framed in Ward bronze/charcoal enamel with a cyan facing cone, registered with `HudWindowLayout` (draggable, persisted position) and `AdaptiveHudModel` (`HudPanel.Minimap`: respects `Adaptive`/`Full` mode and hides during lower-third dialogue). Settings toggle for North-Up vs. Rotating-with-heading and zoom level.
  - **Tiered Capabilities:**
    - **Mk I — Cartography Module:** Terrain/survey layer, player arrow + view cone, discovered Ward/Berms places, tracked mission marker.
    - **Mk II — Tactical Sensor Module:** Live nearby feral droid blips coloured by `DroidThreat` tier, burn-zone hazard perimeters, and nearby salvage caches within signal-amplifier range.
    - **Mk III — Legacy Signal Module (later story):** Faint anomalous pings (`REMOTE NODE DETECTED`) tied to the Ghost Network mystery.

---

### 3.4 First-Boot Sequence & Discovery-Driven Assistant

- **First-Boot Overlay (`LatticeBootOverlay`):**
  - Runs once on a fresh game (`!lattice.bootSeen`; bypassed on loaded saves and automated QA runs).
  - Displays the canonical boot log over a brief degraded-vision filter:
    ```
    OPTICAL INTERFACE DETECTED
    NEURAL LINK: DEGRADED
    EXTERNAL PROCESSOR: SEARCHING
    LATTICE INTERFACE DETECTED
    LINKING...
    LATTICE ONLINE
    ```
  - Brings baseline HUD panels online in sequence (Vitals → Compass → Field Notes → Hotbar) while briefly flagging `CARTOGRAPHY: MODULE NOT INSTALLED` and `THREAT ANALYSIS: MODULE NOT INSTALLED`.
  - Skippable on keypress; steps cleanly without flicker under `Reduced Motion`.
- **Unifying `SlateAssistant` as the Lattice AI:**
  - Reframe the `L` Field Slate as the **Lattice Assistant / Archive** app inside the dock.
  - Extend `SlateArchive` gates beyond `recipe:` and `place:` to support `scan:` (scanned droids/ruins), `npc:`, and `terminal:` so knowledge grows strictly through player discovery.
  - Add a deterministic **Build & Requirement Advisor** in `SlateAssistant` querying `CharacterModel`, `CraftingModel`, and `ShopModel` to answer practical build questions offline (e.g., *"What would let me equip this rifle?"* → lists exact skill deficit and owned/known implants, mods, or attribute steps) and enrich the optional online prompt.

---

### 3.5 Nano Programs on the Hotbar & Narrative Signal Hooks

- **Nano Programs (`HotbarView` + `CarryMounts`):**
  - Loaded Nano Programs (e.g., EMP Pulse, Nano Overcharge, Field Scan Ping, Nano Repair) reserve NCU in the `LATTICE` app and can be dragged onto Hotbar slots `3–0`.
  - Bypass `CarryMounts` for software programs (they run in Lattice memory, not in belt pouches); unloading a program dims its hotbar slot just like a depleted consumable.
- **Threat Analysis & Scanning (`CombatHud`):**
  - Allow basic droid health bars by default, while a **Threat Analysis** module unlocks detailed threat tier colours, armour/resistance indicators, and weak-point callouts.
- **First Ghost Network Signal Beat (later milestone):**
  - During a feral droid encounter in the Outer Berms, trigger a brief HUD glitch/diagnostic (`REMOTE NODE DETECTED` → `LEGACY NETWORK RESPONSE` → `IDENTITY CONFLICT`) while keeping the deeper explanation unanswered.

---

## 4. Phased Implementation Roadmap

| Phase | Scope | Primary Files | Verification |
| --- | --- | --- | --- |
| **Phase 1: Data & Capacity** | `LatticeModel`, `latticeCapacity`/`latticeCpuSpeed`/`nanoCostReduction` derived stats, starter locked `wrist`/`head`/`eye` implants, hardware socket mods, additive `WardSaveData.lattice`. | `CharacterCatalog.cs`, `CharacterModel.cs`, `CharacterCatalog.asset`, `LatticeModel.cs` (new), `WardSaveData.cs`, `GameSession.cs` | `compile_check.py`; Edit Mode unit tests for NCU budgeting, core slot locks, auto-suspend on capacity drop, and v4 save migration. |
| **Phase 2: Lattice OS Shell & App** | Unified top telemetry strip + bottom app dock across `Lattice`/`Inventory`/`Journal`/`Map`/`Slate`; `LatticePanel` (modules, NCU bar, `MODULE NOT INSTALLED` states); cyan filament links on 2D `IMPLANTS` scan; compact `NCU` row in `identity`. | `CityHud.cs`, `CityHUD.uxml`, `CityHUD.uss`, `LatticePanel.cs` (new), `CharacterLoadoutPanel.cs`, `AnatomyLayout.cs` | Edit Mode UI tests + native check confirming all existing `Tab`/`J`/`M`/`L` shortcuts, keyboard navigation, and `DESIGN.md` chrome still pass. |
| **Phase 3: Upgradeable Minimap** | Extract `WorldMapRenderer`; build `MinimapView` gated by Cartography module (Mk I terrain/POIs, Mk II droid/hazard blips); wire `HudWindowLayout`, `AdaptiveHudModel`, `SettingsPanel`; add Cartography & Sensor chips to catalog/shop/recipes. | `WorldMapPanel.cs`, `WorldMapRenderer.cs` (new), `MinimapView.cs` (new), `HudPresentation.cs`, `CityCatalog.asset` | Edit Mode capability gating tests; native check in Ward & Outer Berms (minimap absent before chip, active after, hides in lower-third dialogue, zero FPS regression). |
| **Phase 4: Boot, Assistant & Wrist Visuals** | `LatticeBootOverlay`; `SlateAssistant` build-requirement solver & `scan:` gates; 3D wrist device prop + subtle wrist-raise pose/audio when opening Lattice OS. | `LatticeBootOverlay.cs` (new), `SlateAssistant.cs`, `SlateArchive.cs`, `PlayerGearVisuals.cs`, `ArmPose/` | Native check for new-game boot (normal + `Reduced Motion`), loaded-save bypass, assistant queries, and 3rd/1st-person wrist visuals. |
| **Phase 5: Nano Programs & Signal Hooks** | NCU-budgeted Nano Programs draggable to Hotbar `3–0` without `CarryMounts`; Threat Analysis HUD upgrade; first feral-machine `IDENTITY CONFLICT` signal beat. | `HotbarView.cs`, `HotbarModel.cs`, `CarryMounts.cs`, `PlayerCombat.cs`, `CombatHud.cs` | Edit Mode hotbar/NCU tests; native combat & Outer Berms regression checks. |

---

## 5. Open Decisions Before Phase 1 Starts

1. **First Cartography (Minimap) module acquisition:** Should it be bought from Tamsin at Field Supply, crafted at Brann's bench, awarded from an early Berms salvage/waystation beat, or available through both purchase and crafting?
2. **Minimap HUD placement & default orientation:** Upper-right (above Field Notes) or bottom-right (above Key Hints), and rotating-with-camera or North-up by default?
3. **Lattice OS direct hotkey:** `K`, `F1`, or another key to open directly to the `LATTICE` home app (in addition to `Tab` / `J` / `M` / `L` opening the OS to their respective apps)?
