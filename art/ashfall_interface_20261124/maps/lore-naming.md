# lore-naming: canon, names and vocabulary for the interface rebuild

Read-only map of the worktree `ashfall-interface` at `bca667dff`. Nothing was run or changed.

Paths are repo-relative. `A/` stands for `unity/AthenHill/Assets/AthenHill/`.

Files read in full: `lore.md`, `unity/DESIGN.md`, `unity/README.md`, `docs/plans/lattice-ui-20261124/README.md`,
`docs/plans/lattice-ui-20261124/IMPLEMENTATION.md`, `docs/plans/lattice-device-20261124-plan.md`,
`A/Scripts/LatticeShell.cs`, `LatticeModel.cs`, `LatticeCatalog.cs`, `LatticePanelLayout.cs`,
`A/Resources/LatticeCatalog.asset`, `A/UI/CityHUD.uxml`, `A/UI/StartupMenu.uxml`, `A/Scripts/Map/LatticeSensors.cs`,
`A/Scripts/Map/MinimapView.cs`, `A/Scripts/Slate/SlateAssistant.cs`, `A/Scripts/Slate/LatticeRequirementAdvisor.cs`,
`A/Scripts/Journal/FreightFieldNotes.cs`. Everything else was searched by term and read around the hits.

## 0. Where the task brief or the documents are wrong

| Claim | What the code says |
| --- | --- |
| `lore.md:134-135`: "In the current Unity build, the Lattice is design vision only. The diegetic boot, Lattice Capacity, modules and nano programs are not implemented." | Stale. All four exist: boot overlay (`A/Scripts/LatticeShell.cs:14-17`, `A/Scripts/GameSession.cs:659-684`), capacity (`A/Scripts/LatticeModel.cs:31-32`, `A/Resources/CharacterCatalog.asset:642-647`), seven modules and programs (`A/Resources/LatticeCatalog.asset:16-99`), programs on the hotbar (`A/Scripts/GameSession.cs:596-603`, `626-636`). `AGENTS.md` (24 Nov row "One build only") agrees with the code. |
| Task brief: the wrist device "is raised on Tab". | Tab opens only the Loadout app. The wrist check plays on entering any of five personal apps from play (`A/Scripts/CityHud.cs:430`): F1 device home, Tab loadout, J journal, M map, L assistant (`A/Scripts/LatticeShell.cs:11-13`, `A/Scripts/GameSession.cs:731-750`). |
| `unity/EDITING.md` "interface sections" | EDITING.md never mentions the wrist device, the shell, NCU, the boot or the minimap. Every "Lattice" in it means the Lattice Jack travel landmark (`unity/EDITING.md:78`, `87`, `324`, `349`, `488`, `795`, `1206-1230`, `1341`, `1448`). Its interface sections (`:61-81`, `:344-390`, `:1109-1146`, `:1504-1526`) describe the pre-Lattice bronze HUD. |
| `unity/DESIGN.md:28` and `docs/plans/lattice-ui-20261124/README.md:5` | Describe a green terminal look with bronze rails. Carl's 24 Nov brief replaces that look (pale cyan, fine lines, no rectangles). They remain accurate about behaviour and layout rules, not about the target look. |
| `unity/README.md:5` | Says Start Game enters "at West Gate". The spawn is the East Gate since 19 Nov (`A/UI/StartupMenu.uxml:15`, `A/UI/CityHUD.uxml:175`). |

## 1. What canon says about the Lattice

Source: `lore.md:76-135` (added 22 Nov 2026 at Carl's request, summarised from a fuller document outside the repository,
`lore.md:78-82`).

### 1.1 Stated facts

| Topic | Canon | Line |
| --- | --- | --- |
| Name | "Neural Lattice Interface", almost always "the Lattice" | `lore.md:84` |
| Three linked parts | Wrist device: computation, storage, communications, external interfaces. Neural implant: ties the system into the nervous system. Ocular implant: shows augmented visual information. | `lore.md:87-89` |
| The Lattice is the HUD | Nothing floats as an abstract game interface. Inventory, health, stamina, nano reserves, weapon condition, target information, navigation, quest markers, environmental readings, crafting information, warnings and communications are all shown "through the implanted visual system". | `lore.md:91-94` |
| How the player got it | "the crash and the emergency implantation" | `lore.md:96` |
| First boot | Vision "incomplete and distorted"; six lines: `OPTICAL INTERFACE DETECTED`, `NEURAL LINK: DEGRADED`, `EXTERNAL PROCESSOR: SEARCHING`, `LATTICE INTERFACE DETECTED`, `LINKING...`, `LATTICE ONLINE` | `lore.md:96-106` |
| Limited at first | "Some functions are damaged, some need more hardware, some need software modules, and several just report `MODULE NOT INSTALLED`. The interface grows as the character does." | `lore.md:108-109` |
| Capacity | Finite computational and neural-link capacity, "much like Anarchy Online's NCU". Every module, function and nano program uses some. Raised by processors, neural buffers, signal amplifiers, memory units, interface hardware. | `lore.md:111-113` |
| Early modules | Mapping, basic crafting help, equipment information | `lore.md:113-114` |
| Later modules | Threat analysis, environmental scanning, machine communication, advanced fabrication help, network intrusion, and eventually direct access to Tir's surviving planetary infrastructure | `lore.md:114-116` |
| Build choice | "A combat analysis suite might use capacity that could otherwise keep a robot companion linked" | `lore.md:116-117` |
| Programs | Nano programs run on the Lattice. Upgrades for processing power, RAM, CPU speed or nano cost are Lattice hardware, not belt equipment. Belts carry a holster, ammunition and medical pouches. | `lore.md:119-121` |
| Embedded intelligence | "seems at first to be an old embedded assistant". Answers practical questions. Knows only what the player has discovered: machines scanned, settlements found, terminals read, databases downloaded, NPCs spoken to, ruins explored. "not an all-knowing quest guide"; "information is a kind of loot". | `lore.md:123-127` |
| Links to machines | The bridge for robot companion links and for communication with Tir's machines; in the long arc the route to consciousness transfer. | `lore.md:129-130` |
| Not the same as | Lattice Jack (Ward's ring transit point) and the Wardens' "reinforced skeletal lattice" | `lore.md:133-134` |

### 1.2 Explicitly unknown, or not to be invented

| Rule | Line |
| --- | --- |
| Why Tir was left alone is "uncertain" (forgotten, quarantined, or other catastrophes). | `lore.md:22` |
| "Do not settle that mystery in new writing" (the deeper mystery behind machine links and consciousness transfer). | `lore.md:130-131` |
| The word "seems" on the embedded assistant is deliberate: its true nature is open. | `lore.md:123` |
| `## Factions` is an empty heading: "no additional faction text was supplied". | `lore.md:137-139` |
| `AGENTS.md` section 2: do not invent a definitive answer for the isolation, new faction history, or a civil-war origin for the Fall; do not equate the Free Column with the Wardens; do not turn goods-only Tube lore into passenger transport. | `AGENTS.md` section 2 |
| The device plan repeats it: do not settle the origin of the isolation "or the AI's identity" in player-facing text. | `docs/plans/lattice-device-20261124-plan.md:18` |
| The game already enforces it in two places: the online assistant prompt ("Nobody in Ward knows why Tir is cut off; do not suggest an answer") and the identity record ("Its source is unresolved"). | `A/Scripts/Slate/SlateAssistant.cs:103`, `art/crafting_depth_20261123/wiki/build_wiki.py:323` |
| The return pulse "carried no station signature"; the worker's "acknowledgement never arrived". These are the story's open threads. | `A/Scripts/Journal/FreightFieldNotes.cs:16`, `:23` |

Canon does not name: the conglomerate, the maker or model of the device, a firmware version, any network name, what
the device was built for, or who implanted the player. The only owner words are in Carl's brief ("emergency
neurological and ocular implants following an accident", `BRIEF.md:16`).

### 1.3 What the current game already built on that canon

| Canon item | Implementation | Where |
| --- | --- | --- |
| Three parts | Three "core" implant slots that auto-fill and cannot be emptied: wrist `lattice_wrist_processor`, head `lattice_neural_link`, eye `lattice_ocular_display` | `A/Resources/CharacterCatalog.asset:695-721`, `A/Scripts/CharacterModel.cs:73-80`, `:249`, `:262` |
| First boot | State `CityState.LatticeBoot`; the six canonical lines one per 0.48 s; then two extra lines; any key skips; shown once per save; Reduced Motion shows all lines at once | `A/Scripts/LatticeShell.cs:14-17`, `:334-345`, `A/Scripts/GameSession.cs:659-684` |
| Capacity | Stat `latticeCapacity`, unit `NCU`, starts 0, max 96. Core slots give wrist 3 + head 2 + eye 1 = 6 NCU. | `A/Resources/CharacterCatalog.asset:642-647`, `:699-701`, `:707-709`, `:718-720` |
| Modules | Cartography Mk I (2 NCU, minimap), Tactical Sensor Mk II (3 NCU, needs Cartography), Legacy Signal Mk III (2 NCU, needs discovery `signal:identity_conflict`) | `A/Resources/LatticeCatalog.asset:16-51` |
| Programs | EMP Disruptor and Nano Overcharge (starter, 1 NCU each), Field Scan Ping (3 NCU, chip), Nano Repair (2 NCU, chip) | `A/Resources/LatticeCatalog.asset:52-99` |
| Hardware upgrades | Neural Buffer +2 NCU, Processor Accelerator +0.25 CPU speed, Nano Regulator 15 % nano cost, Signal Amplifier +24 m range; all sold only at Field Supply | `A/Resources/CharacterCatalog.asset:1792-1830`, `A/Data/CityCatalog.asset:2207-2272` |
| Embedded assistant | The "Archivist" on the "Field Slate", with discovery gates `recipe:`, `place:`, `npc:`, `terminal:`, `scan:`, `signal:` | `A/Scripts/Slate/SlatePanel.cs:89-103`, `A/Scripts/Slate/SlateAssistant.cs:100-104` |
| Machine link | One story beat only: the first engaged droid in sensor range raises `REMOTE NODE DETECTED` → `LEGACY NETWORK RESPONSE` → `IDENTITY CONFLICT` for 7.5 s, once per save | `A/Scripts/Map/LatticeSensors.cs:28-43`, `:52-75` |
| Not built | Robot companions, machine communication, network intrusion, planetary infrastructure access, consciousness transfer. The shell lists "Scanner", "Network", "Companions" as "Module not installed". | `A/Scripts/LatticeShell.cs:126-132` |

## 2. Naming guide: Lattice, Anchor, System

### 2.1 The split, and the conflict it creates

Carl's brief (`BRIEF.md:19-21`): **Lattice** = the internal neurological and ocular augmentation system. **Anchor** =
the physical wrist-mounted holographic computing device. **System interface** = non-diegetic menus.

Canon (`lore.md:84-89`) makes the wrist device one of three parts of the Lattice. The brief narrows "Lattice" to two of
the three and gives the third a new name. By `AGENTS.md` section 1 the owner's latest explicit instruction outranks
`lore.md`, so the brief wins, but `lore.md:76-135` then needs an owner-approved amendment. "Anchor" appears nowhere in
`lore.md`, in any player-facing string, or in game data today.

One further naming conflict inside the supplied material: both concept images still call the wrist panel Lattice
("LATTICE INVENTORY" in concept 1; "Lattice Device (Wrist Projection)" in concept 2), while concept 2's footer reads
"ANCHOR SYNC: 100%". The brief text is the later and clearer statement.

### 2.2 "Lattice" already means five things in the game

Any rename by search-and-replace will damage four of them.

| # | Meaning | Belongs to | Examples (do not rename with the device) |
| --- | --- | --- | --- |
| 1 | The player's augmentation (wrist + neural + ocular) | Lattice / Anchor (the subject of this guide) | `A/Scripts/LatticeShell.cs`, `LatticeModel.cs` |
| 2 | The **Lattice Jack**, "sector lattice", "Lattice Terminal", "Waystation Lattice Relay", "Lattice link", "Lattice jump": Ward's ring transit and Berms fast travel | World technology. Not the player's device (`lore.md:133`). | `A/Scripts/GameSession.cs:80`, `:177`, `:183`, `:502`, `:536-564`; `A/Scripts/CityHud.cs:388`; `A/Scripts/Combat/LatticeTerminal.cs:13`, `:58-71`, `:112`, `:119`, `:276`, `:298`, `:314-315`; `A/Scripts/BurnZones/Expedition.cs:151-152`; `A/Scripts/Journal/QuestJournal.cs:133`, `:139`, `:151`; `A/Scripts/Map/WorldMapData.cs:145`; `A/Data/CityCatalog.asset:1539`, `:2450`; `A/Scripts/CityCatalog.cs:56`; `A/Scripts/Berms/FieldDataSlate.cs:73`; `A/Data/npc_oren.asset:72`; `A/Data/Crafting/WardFieldOrders.asset:394` |
| 3 | **Quantum Lattice Shard**, "Lattice-Focused Barrel": a crafting material | Items | `A/Data/CityCatalog.asset:371-373`, `:573-575`, `:594`, `:1728` |
| 4 | "targeting lattice": flavour in implant descriptions | Items | `A/Data/CityCatalog.asset:693`, `:726` |
| 5 | Warden body augmentation ("more lattice in them than bone") | Lore, voiced dialogue | `lore.md:64`, `A/Data/npc_linn.asset:186` |

Meaning 2 also shares code names with meaning 1: `CityState.Grid` is the travel screen while `CityState.Lattice` is the
device home (`A/Scripts/GameSession.cs:13`); `CitySoundCue.LatticeOpen` is played both by the Lattice Jack
(`GameSession.cs:183`) and by opening any personal app (`GameSession.cs:728`), from one clip
(`A/Scripts/CityAudio.cs:177`); `session.latticePoint` is the Jack's position (`GameSession.cs:46`); the save's
`lattice` field is the device (`A/Scripts/Save/WardSaveData.cs:31`) while map IDs prefixed `lattice:` are travel relays
(`A/Scripts/Map/WorldMapData.cs:32`).

### 2.3 Which existing things belong to which system

| Existing thing | System under the brief | Evidence |
| --- | --- | --- |
| Field HUD: identity/vitals, food/water, XP row, compass, Field Notes, radio, notice, event log, hotbar, key hints, interaction prompt, nametags, bark captions | **Lattice** (ocular) | `A/UI/CityHUD.uxml:9-44` |
| Crosshair, hit markers, enemy bars and threat labels, damage direction, loot toast, guidance marker, signal diagnostic | **Lattice** (ocular) | `A/Scripts/Combat/CombatHud.cs:129`, `:187-224`, `:474-522` |
| HUD minimap ("SURVEY") and its sensor contacts | **Lattice** (ocular), fed by Anchor software | `A/Scripts/Map/MinimapView.cs:31-46`, `A/Scripts/Map/LatticeSensors.cs:77-127` |
| Burn-zone HEAT and NANITE DOSE gauges, hazard cards | **Lattice** (ocular) | `A/Scripts/BurnZones/BurnHud.cs:57-74` |
| First-boot overlay | **Lattice** (ocular). Canon line 3 calls the wrist unit the "EXTERNAL PROCESSOR". | `A/Scripts/LatticeShell.cs:14-17`, `:135-138` |
| Neural link (head core) and ocular display (eye core) | **Lattice** hardware | `A/Data/CityCatalog.asset:2159-2188` |
| Dialogue, including lower-third | Neither device (`BRIEF.md:170-175`): no wrist raise. Already true: `CityState.Dialogue` is not a personal app. | `A/Scripts/GameSession.cs:716-718` |
| Wrist processor (wrist core), its 3D model and wrist-check pose | **Anchor** | `A/Data/CityCatalog.asset:2191-2193`, `A/Scripts/Combat/LatticeWristVisuals.cs:13`, `:180` |
| The shell: status rail, dock, five apps (device home, Loadout, Journal, Map, Assistant) | **Anchor** | `A/Scripts/LatticeShell.cs:11-13`, `:51-64` |
| Device home: software list, NCU costs, hardware link drawing, program binding | **Anchor** app. The brief calls it "Lattice diagnostics" (`BRIEF.md:110`, `:154-169`): an Anchor app about the Lattice. | `A/Scripts/LatticeShell.cs:66-132` |
| Field pack, loadout, stats, implants page, armour page | **Anchor** apps | `A/Scripts/CityHud.cs:394-399` |
| Journal, world map | **Anchor** apps | `A/Scripts/CityHud.cs:400-406` |
| Field Slate / Ward Archive / Archivist | **Anchor** app ("Personal assistant", `BRIEF.md:111`). Today its fiction is a separate Warden-issue slate, see 4.9. | `A/Scripts/Slate/SlatePanel.cs:118-119` |
| Merchant counters, magazine shelf, fabricator, assembly bench, loot, home locker, bunk, Lattice Jack travel screen | World interactions: "contextually appropriate presentation" (`BRIEF.md:175`). Not Anchor apps; no wrist raise today. | `A/Scripts/GameSession.cs:716-718` |
| Start screen, pause, settings, credits, new-game confirm, photo mode | **System** | `A/UI/StartupMenu.uxml:1-30`, `A/UI/CityHUD.uxml:175`, `A/Scripts/CityHud.cs:392-393`, `:421` |

### 2.4 Player-facing strings that would change under the split

"Suggested" is a naming suggestion that follows the brief; the wording is the designers' call. Lines marked **logic**
are compared in code and are covered in section 7.

#### a. Strings that call the wrist unit, the shell or its apps "Lattice" or "Processor" (become Anchor)

| Path:line | Current text | Note |
| --- | --- | --- |
| `A/Scripts/LatticeShell.cs:53` | `LATTICE OS` (status rail) | The shell is the Anchor's operating system (`BRIEF.md:98`). |
| `A/Scripts/LatticeShell.cs:12` | dock labels `Lattice`, `Loadout`, `Journal`, `Map`, `Assistant` | First label names the device-home app. Brief's app list: `BRIEF.md:101-111`. |
| `A/Scripts/LatticeShell.cs:63` | tooltip `{key} · {label}    Ctrl + arrows · Switch app` | Carries the dock label. |
| `A/Scripts/CityHud.cs:425` | modal title `Processor` | Title of the device home. |
| `A/Scripts/CityHud.cs:426` | footer `Ctrl + arrows · Switch app     Esc · Close` | Keep the keys; wording only. |
| `A/Scripts/GameSession.cs:235` | ` Open Lattice (F1) after leaving the counter to install it.` | Appended to a purchase notice at a counter. |
| `A/Data/CityCatalog.asset:2277` | `After purchase, open Lattice (F1) to install and enable Cartography.` | Chip description. |
| `A/Data/CityCatalog.asset:2293` | `Requires Cartography Mk I installed. Open Lattice (F1) to install the sensor.` | Chip description. |
| `A/Data/CityCatalog.asset:2309` | `Open Lattice (F1) to install the program and load it for hotbar use.` | Chip description. |
| `A/Data/CityCatalog.asset:2325` | same text | Chip description. |
| `A/Data/CityCatalog.asset:2192` | item name `Salvaged Lattice Processor` | The wrist unit itself. Asserted nowhere by name; the id `lattice_wrist_processor` is asserted (section 7). |
| `A/Data/CityCatalog.asset:2193` | `Permanent baseline Lattice hardware.` | Wrist unit description. |
| `A/Scripts/CharacterModel.cs:249` | `The Lattice core must stay fitted. Equip a compatible replacement instead.` | Shown for all three core slots; wrist would be Anchor, head and eye Lattice. One string serves both. |
| `A/Scripts/CharacterModel.cs:262` | `The Lattice core must stay fitted.` | Same. |
| `A/Scripts/LatticeShell.cs:78` | `HARDWARE LINK` | Heading over the wrist-head-eye drawing. |
| `A/Scripts/LatticeShell.cs:81` | tooltip `Inspect a linked implant` | The wrist unit is in the IMPLANTS section today (`A/Resources/CharacterCatalog.asset:714-716`); the brief calls it a device, not an implant. |
| `A/Scripts/LatticeShell.cs:307` | fallback `Inspect wrist` / `Inspect head` / `Inspect eye` | Built from the slot id (`"Inspect " + slot.Substring(8)`). |
| `A/Scripts/Journal/FreightFieldNotes.cs:16` | `... The worker read the wrist unit as a possible receiver. ...` | Story text. "wrist unit" is the only in-fiction name a character-side record gives the device. Changing it changes the freight chapter's wording (`AGENTS.md`, freight branch: "Preserve the unanswered origin of the acknowledgement"). |
| `unity/README.md:67` | `F1 | Open or close the wrist processor. ...` | Docs. |
| `unity/README.md:70` | `Ctrl + Left / Right | Switch directly between personal Lattice apps` | Docs. |
| `unity/README.md:72` | `L | Open the Lattice Assistant and Ward Archive.` | Docs. |
| `unity/README.md:89` | `Open the processor, install the chip, then choose **Load**.` | Docs. |
| `unity/DESIGN.md:28` | `The player wears a Lattice wrist processor linked to neural and ocular implants.` | Docs. |

#### b. Strings that say "Lattice" as the speaker of a notice or log line

`Notify(text, speaker)` writes `speaker: text` to the event log (`A/Scripts/GameSession.cs:807`, `:813`). Whether each
is the ocular system or the wrist device speaking is a design decision; today all are "Lattice".

| Path:line | Speaker / text | Nature |
| --- | --- | --- |
| `A/Scripts/GameSession.cs:601` | speaker `Lattice`, text = program status | Program could not run. |
| `A/Scripts/GameSession.cs:630` | speaker `Lattice`: `Hotbar 1 and 2 are reserved for weapons.` / `Install the program before assigning it to hotbar 3–0.` | Program binding. |
| `A/Scripts/GameSession.cs:634` | speaker `Lattice`: `{label} assigned to hotbar {key}.` | Program binding. |
| `A/Scripts/Combat/PlayerCombat.cs:560` | speaker `Lattice`: `Nano Repair restored vitality.` | Program result. |
| `A/Scripts/Combat/PlayerCombat.cs:589` | speaker `Lattice`: `Field scan recorded in the archive.` / `Machine profiles recorded in the archive.` | Program result. |
| `A/Scripts/Map/LatticeSensors.cs:74` | speaker `Lattice`: `REMOTE NODE DETECTED · LEGACY NETWORK RESPONSE · IDENTITY CONFLICT` | Story beat. Ocular/neural by nature. |
| `A/Scripts/Journal/JournalPanel.cs:47` | button `Lattice · Where have I seen this stamp?` | The embedded assistant answering inside the journal. |
| `art/crafting_depth_20261123/wiki/build_wiki.py:323` → `A/Resources/Slate/pages/records__identity.html:4` | `The Lattice recorded a conflicting identity response in the Outer Berms. Its source is unresolved.` | Generated page: edit the generator, then rebuild. `unity/tools/check_lattice_field_native.py:100` checks that this sentence stays hidden until discovered. |

#### c. Strings that belong to the Lattice (neural and ocular) and can stay, or stay with new presentation

| Path:line | Text | Note |
| --- | --- | --- |
| `A/Scripts/LatticeShell.cs:14-17` | the six boot lines | Canon verbatim (`lore.md:99-106`). Line 3 `EXTERNAL PROCESSOR: SEARCHING` is the wrist unit seen from the implants; with the split it is the moment the Lattice finds the Anchor. |
| `A/Scripts/LatticeShell.cs:343` | `CARTOGRAPHY · MODULE NOT INSTALLED` / `THREAT ANALYSIS · MODULE NOT INSTALLED` | Canon phrase (`lore.md:109`). |
| `A/Scripts/LatticeShell.cs:138` | `Any key · Skip` | System-style hint inside a diegetic screen. |
| `A/Scripts/LatticeShell.cs:299` | `NCU {used} / {max}` (HUD line under vitals and the rail) | Unit name from `A/Resources/CharacterCatalog.asset:644`. |
| `A/Scripts/LatticeShell.cs:330` | `NOMINAL` / `DEGRADED` | Link state. DEGRADED until a Minimap-capability module is online: it is tied to Cartography, not to hardware health. |
| `A/Scripts/LatticeShell.cs:331` | `{status}    WARD` or `OUTER BERMS`    `HH:MM`    `{credits} cr` | Rail telemetry. |
| `A/Resources/CharacterCatalog.asset:643`, `:650`, `:657`, `:664` | stat labels `Lattice Capacity`, `Lattice CPU Speed`, `Nano Cost Reduction`, `Lattice Signal Range` | Canon uses "Lattice Capacity" (`lore.md:111`). CPU speed is a property of the wrist processor, so under the split it is an Anchor property carrying a Lattice label. |
| `A/Data/CityCatalog.asset:2160-2161` | `Karaveen Neural Link` · `Permanent baseline Lattice hardware.` | Head core. |
| `A/Data/CityCatalog.asset:2176-2177` | `Salvaged Ocular Display` · `Permanent baseline Lattice hardware.` | Eye core. Name asserted by tests (section 7). |
| `A/Data/CityCatalog.asset:2208-2209` | `Neural Buffer` · `Adds two NCU to the core link.` | Fits head or wrist (`A/Resources/CharacterCatalog.asset:1821-1830`). |
| `A/Data/CityCatalog.asset:2225-2226` | `Processor Accelerator` · `Speeds up nano program recovery by boosting processor throughput.` | Fits wrist only (`CharacterCatalog.asset:1812-1820`): Anchor hardware. |
| `A/Data/CityCatalog.asset:2242`, `:2259-2260` | `Nano Regulator`; `Signal Amplifier` · `Extends sensor coverage by 24 metres.` | Amplifier fits eye or wrist. |
| `A/Scripts/Combat/CombatHud.cs:522` | `LOW THREAT` / `MODERATE THREAT` / `HIGH THREAT` | Shown only with Tactical Sensor Mk II online (`CombatHud.cs:512`). |
| `A/Scripts/Map/MinimapView.cs:36`, `:127`, `:129` | `SURVEY`; `N UP` / `{cardinal} UP`; `REMOTE NODE DETECTED` / `SENSOR SWEEP` / `{n} m ACROSS` | `N UP` is asserted by a native check (section 7). |
| `A/Scripts/Map/LatticeSensors.cs:39-41` | `REMOTE NODE DETECTED`, `LEGACY NETWORK RESPONSE`, `IDENTITY CONFLICT` | Story beat; `IDENTITY CONFLICT` is asserted in a test (section 7). |
| `A/Scripts/Combat/PlayerCombat.cs:525` | `Vitality link unavailable.` | Program status while down. |
| `A/Scripts/SettingsPanel.cs:80-83` | `Field survey`, `Map orientation`, `Map zoom`, `The field survey is available with online Cartography. Hold Left Alt to move it.` | System screen describing a Lattice instrument. |

#### d. Software list and program copy (Anchor app; names of Lattice software)

| Path:line | Text |
| --- | --- |
| `A/Scripts/LatticeShell.cs:71-72` | tabs `Software`, `Hardware` |
| `A/Scripts/LatticeShell.cs:110-112` | column heads `SOFTWARE`, `NCU`, `STATE` |
| `A/Scripts/LatticeShell.cs:126`, `:128-131` | `Expansion ports`; `Scanner · Module not installed`, `Network · Module not installed`, `Companions · Module not installed` |
| `A/Scripts/LatticeShell.cs:223-224` | `Bind`; tooltip `Select a hotbar key below, or drag Bind onto a key` |
| `A/Scripts/LatticeShell.cs:253`, `:260` | `Choose a hotbar key for {label}.`; `{label} assigned to {key}.` |
| `A/Scripts/LatticeShell.cs:315` | states `Not installed`, `Offline`, `Online`, `Suspended` |
| `A/Scripts/LatticeShell.cs:317` | actions `Install`, `Unload`, `Load` |
| `A/Scripts/LatticeModel.cs:79`, `:80`, `:82`, `:87`, `:91`, `:93`, `:96` | `Unknown Lattice module.`; `This software is already installed.`; `No compatible signal on file.`; `Tamsin stocks the {chip} at Field Supply.` / `Carry the {chip} to install this module.`; `No installation source available.`; `Install {label} first.`; `Installed. Enable it to reserve capacity.` |
| `A/Scripts/LatticeModel.cs:104`, `:122`, `:124`, `:125`, `:126`, `:130` | `Module not installed.`; `Software unavailable.`; `Program unloaded.` / `Module disabled.`; `Online.`; `Needs {n} more capacity.` (**asserted**, section 7) |
| `A/Resources/LatticeCatalog.asset:17-18`, `:29-30`, `:41-42`, `:53-54`, `:65-66`, `:77-78`, `:89-90` | module labels and descriptions: `Cartography Mk I`, `Tactical Sensor Mk II`, `Legacy Signal Mk III`, `EMP Disruptor`, `Nano Overcharge`, `Field Scan Ping`, `Nano Repair` |
| `A/Data/CityCatalog.asset:2276`, `:2292`, `:2308`, `:2324` | chip names `Cartography Mk I Chip`, `Tactical Sensor Mk II Chip`, `Field Scan Ping Chip`, `Nano Repair Chip` |
| `A/Scripts/Combat/PlayerCombat.cs:523`, `:529`, `:531`, `:535`, `:542`, `:544`, `:583` | `Program unavailable.`; `Draw a weapon in the Outer Berms.`; `Vitality full.`; `Cooling down · {n} s.`; `Ready.` (**logic**) / `Needs {n} nano charge.`; `No machine or surveyed wreck in scan range.` |
| `A/Scripts/HotbarView.cs:73-74`, `:89` | `Program`; tooltip `{label} · {key} · {status}`; `Program unavailable.` |
| `A/UI/CityHUD.uxml:34-41` | hotbar tooltips `Empty · {n} · assign an item in the field pack (Tab)`: do not mention programs, which also bind to 3–0. |

#### e. The assistant (today "Field Slate" / "Archivist")

| Path:line | Text |
| --- | --- |
| `A/Scripts/Slate/SlatePanel.cs:118` | modal title `Field Slate` |
| `A/Scripts/Slate/SlatePanel.cs:119` | subtitle `Ward Archive · schematics, parts and places` |
| `A/Scripts/Slate/SlatePanel.cs:120` | footer `Enter · Open / search     Alt ← → · Back / forward     L / Esc · Close` |
| `A/Scripts/Slate/SlatePanel.cs:61` | `ASK THE ARCHIVIST` |
| `A/Scripts/Slate/SlatePanel.cs:63`, `:67`, `:68`, `:75` | placeholder `What do I need for a bored barrel?`; `Ask`; `Online help`; `Ask in plain words. The Archivist answers from the pages you hold.` |
| `A/Scripts/Slate/SlateAssistant.cs:55`, `:65` | `The archive has nothing on that. ...`; `no schematic on file.` |
| `A/Scripts/Slate/SlateAssistant.cs:100` | online system prompt: `You are the Archivist, a small reference program on a Warden field slate in Ward ...` |
| `art/crafting_depth_20261123/wiki/guides/field-slate.html:2-7` → `A/Resources/Slate/pages/guides__field-slate.html:5-10` | `The Field Slate` / `A Warden-issue slate with a copy of the Ward Archive ... Press L to open it.` / `The Archivist is a small reference program on the slate.` |
| `art/crafting_depth_20261123/wiki/build_wiki.py:300-301` → `A/Resources/Slate/pages/index.html:4` | `Ward Archive` / `Warden field reference: ...` |
| `A/Scripts/MerchantPanel.cs:127`, `:142`, `:159`, `:172`, `:174`, `:175` | `On your slate`; `{n} on your slate`; `Field slate download`; `Already on your field slate`; `Downloads to your field slate; nothing is carried.` |
| `A/Scripts/GameSession.cs:280-281` | `{name} has nothing your field slate can use yet.`; `{name} is already on your field slate.` |
| `A/Data/npc_tamsin.asset:108` | Tamsin's line: `Download one to your slate and Brann's bench in Salvage can make what's inside.` Tamsin is unvoiced (`AGENTS.md`, Field Supply row), so this line has no audio to re-record. |

"slate" also means physical objects that are not the player's device and should not be renamed with it: `Node 07
Manifest Slate` (`A/Data/CityCatalog.asset:130`), Pell's and Mira's dialogue (`A/Data/npc_pell.asset:28`, `:121`,
`A/Data/npc_mira.asset:26`), field data slates in the Berms (`A/Scripts/Berms/FieldDataSlate.cs:189-190`, `:235`,
`A/Scripts/Berms/LockedSalvageCache.cs:198`).

#### f. System screens (stay System; identity strings to reconcile)

| Path:line | Text | Note |
| --- | --- | --- |
| `A/UI/StartupMenu.uxml:6-12`, `:27` | `TIR  /  WARD`, `THE OASIS CITY`, `ATHEN` `HILL`, `A place to begin again.`, `WARD  /  ATHEN HILL` | The start screen's title is "Athen Hill". Both concepts show an "ASHFALL" wordmark. `AGENTS.md` section 2: Athen Hill "remains the repository, scene and current build label"; reconcile player-facing names "in a deliberate content pass". |
| `A/Scripts/CityHud.cs:393` | `City paused` · `Take your time. The hill will be here.` | System. |
| `A/Scripts/CityHud.cs:392` | `Settings` · `Sound and video · Make the city your own` | System. |
| `A/Scripts/CityHud.cs:421` | `Credits and licences` · `Athen Hill · An original colony city homage` | System. |
| `A/UI/CityHUD.uxml:175` | pause buttons and the controls text | Lists no F1, Tab, J, M or L. |
| `A/UI/CityHUD.uxml:184` | footer `WARD  /  TIR` and `Tab · Select     Enter · Confirm` | Shared modal footer, also under Anchor apps. |

#### g. Strings that must not be renamed (world technology, not the player's device)

Everything under meaning 2-5 in section 2.2. The most exposed, because they sit in the same files as device strings:
`A/Scripts/GameSession.cs:80` (`Use the Lattice Jack in the north court.`), `:177` (`E · Use Lattice Jack`), `:183`
(`Signal acquired. Opening the sector lattice.`), `:502`, `:536-564`; `A/Scripts/CityHud.cs:388-390` (`Sector lattice`,
`Lattice Jack · Athen Hill uplink`); `A/Scripts/BurnZones/Expedition.cs:151-152` (`The Lattice will not disassemble
contamination.` here "the Lattice" is the transit network, which is exactly the confusion `lore.md:133` warns about).
Ossa's radio line at `A/Scripts/Combat/LatticeTerminal.cs:315` and Linn's and Oren's dialogue
(`A/Data/npc_linn.asset:186`, `A/Data/npc_oren.asset:72`) may have recorded voice takes; ElevenLabs is on hold
(`AGENTS.md`, Opening-hour pacing row), so changed lines would be caption-only.

## 3. What the ocular HUD may claim at the start, and what arrives with upgrades

### 3.1 The rule in canon and in the brief

- Canon: at first "very limited"; several functions report `MODULE NOT INSTALLED`; early modules are mapping, basic
  crafting help and equipment information; threat analysis and environmental scanning are later (`lore.md:108-116`).
- Brief: "Do not expose information the player has not legitimately discovered or that their implants are not capable
  of detecting" (`BRIEF.md:57`); the player "begins with emergency implants and potentially degraded technology"
  (`BRIEF.md:228`); "Never make fundamental usability features dependent on character progression" (`BRIEF.md:232`);
  "Do not invent new gameplay dependencies without evaluating the existing architecture" (`BRIEF.md:231`).
- Device plan, a user decision recorded there: the compass is available from minute one; the minimap is an earnable
  upgrade (`docs/plans/lattice-device-20261124-plan.md:16-17`).
- UI plan: the compass, base vitals, objective guidance, full map, archive and app navigation stay available at zero
  free capacity (`docs/plans/lattice-ui-20261124/README.md:118`). Moving today's threat tier colours behind a module
  "would be a gameplay change" (`README.md:51`).

### 3.2 Available from a new game (6 NCU, 2 used by the two starter programs)

| Capability in the brief (`BRIEF.md:30-43`) | Backed today | Where |
| --- | --- | --- |
| Vitality and nano | Yes | `A/UI/CityHUD.uxml:13-14` |
| Nutrition and hydration | Yes: FOOD and WATER | `A/UI/CityHUD.uxml:16` |
| Experience and progression | Yes: `LV n`, `x / 100`, level-up badge | `A/UI/CityHUD.uxml:18`, `:20` |
| Compass and guidance | Yes: heading, tracked-mission diamond, Berms site markers, in-world guidance label | `A/UI/CityHUD.uxml:22`, `A/Scripts/Combat/CombatHud.cs:220-226` |
| Weapon and ammunition | Partly: nano charge is the pistol's ammunition; rifle ammo kind and count (`T Ammo · {kind} ({n})`) | `A/Scripts/Combat/CombatHud.cs:59-60`, `:201-206` |
| Quick-access slots | Yes: ten slots, 1 primary, 2 sidearm, 3–0 items or programs | `A/UI/CityHUD.uxml:31-42`, `A/Scripts/HotbarView.cs:56-80` |
| Mission tracking | Yes: Field Notes | `A/UI/CityHUD.uxml:23` |
| NPC identification | Name and role only, on a nametag | `A/Scripts/CityHud.cs:155` |
| Threat detection | Enemy health bar with name, tinted by threat tier relative to the player's weapon; damage-direction ring; `· EMP` suffix | `A/Scripts/Combat/CombatHud.cs:474-509` |
| Context prompts | Yes | `A/Scripts/GameSession.cs:177` |
| Local communications | Warden radio lines, notices, event log, bark captions | `A/UI/CityHUD.uxml:25-30` |
| Implant diagnostics | `NCU used / max` on the HUD; link state word in the shell | `A/Scripts/LatticeShell.cs:139-140`, `:299`, `:330` |
| Full survey map on M | Yes, with or without Cartography | `unity/README.md:88` |
| Two nano programs | EMP Disruptor (Q) and Nano Overcharge (X) are starter software | `A/Resources/LatticeCatalog.asset:52-75` |
| Assistant with discovery gates | Yes | `A/Scripts/Slate/SlatePanel.cs:89-103` |

### 3.3 Arrives with upgrades in today's code

| Upgrade | Cost and source | What the ocular HUD gains | Where |
| --- | --- | --- | --- |
| Cartography Mk I | Chip 16 cr at Field Supply; 2 NCU | HUD minimap ("SURVEY"); link state changes from DEGRADED to NOMINAL | `A/Data/CityCatalog.asset:2275-2279`, `A/Resources/LatticeCatalog.asset:16-27`, `A/Scripts/Map/MinimapView.cs:57-58`, `A/Scripts/LatticeShell.cs:330` |
| Tactical Sensor Mk II | Chip 54 cr; 3 NCU; requires Cartography Mk I installed | Minimap contacts for droids (threat-tinted), burn zones and non-empty salvage caches within sensor range; `LOW/MODERATE/HIGH THREAT` label on enemy bars | `A/Data/CityCatalog.asset:2291-2295`, `A/Resources/LatticeCatalog.asset:28-39`, `A/Scripts/Map/LatticeSensors.cs:85-108`, `A/Scripts/Combat/CombatHud.cs:512-519` |
| Legacy Signal Mk III | No chip; unlocked by discovery `signal:identity_conflict`; 2 NCU | A signal contact on the minimap, and a trace near the charted machine depot | `A/Resources/LatticeCatalog.asset:40-51`, `A/Scripts/Map/LatticeSensors.cs:109-126` |
| Field Scan Ping | Chip 25 cr; 3 NCU; hotbar program | Records droid kinds (`scan:walker`, `scan:hover`, `scan:wheeled`) and one wreck in sensor range, opening archive records. This is the only "scan" in the game: it writes to the archive and shows nothing in the world. | `A/Scripts/Combat/PlayerCombat.cs:566-592`, `art/crafting_depth_20261123/wiki/build_wiki.py:317-320` |
| Nano Repair | Chip 32 cr; 2 NCU | Heal program | `A/Scripts/Combat/PlayerCombat.cs:556-561` |
| Signal Amplifier | 42 cr; eye or wrist socket | Sensor range 36 m + 24 m | `A/Scripts/LatticeModel.cs:33`, `A/Resources/CharacterCatalog.asset:1792-1801` |
| Neural Buffer / Processor Accelerator / Nano Regulator | 34 / 40 / 38 cr | +2 NCU / program cooldown ÷1.25 / 15 % less nano per program | `A/Resources/CharacterCatalog.asset:1802-1830`, `A/Scripts/Combat/PlayerCombat.cs:512-513` |
| Warden Optic Suite Mk I (replaces the eye core) | Field Supply | Longer Nano Overcharge and a wider weak-point lock (`opticCombatLink`) | `A/Resources/CharacterCatalog.asset:954-955`, `A/Scripts/Combat/PlayerCombat.cs:158`, `:503`, `:676` |
| Neural Targeting Implant Mk I/II (replaces the head core) | Upgradeable | Perception, rifle skill, critical chance | `A/Resources/CharacterCatalog.asset:892-953` |

NCU arithmetic a designer can rely on: start 6 max, 2 used; Cartography on = 4/6; a Neural Buffer makes 8 max. The
native check asserts both numbers (`unity/tools/check_lattice_device_native.py:284`, `:349`).

### 3.4 Reading of the brief's contextual list against this

| Brief example (`BRIEF.md:49-55`) | Can be claimed at start | Needs an upgrade or new data |
| --- | --- | --- |
| NPC: name, occupation | Yes (`displayName`, `role`) | |
| NPC: faction, known disposition | | No such fields exist (`A/Scripts/NpcDefinition.cs:8-11`; no `faction` or `disposition` anywhere in `A/Scripts`). `npc:<id>` is recorded on first talk (`A/Scripts/GameSession.cs:182`), which could gate "known". |
| Robotic enemy: classification | Display name at start (`A/Scripts/Combat/FeralDroid.cs:28`); kind (walker, hover, wheeled) after a Field Scan | |
| Robotic enemy: threat level | Tier tint at start | Text label with Tactical Sensor Mk II |
| Robotic enemy: known vulnerabilities | | Weak points exist as gameplay (`DroidWeakPoint`, `AGENTS.md` Showcase row) but no HUD callout exists; the device plan lists "weak-point callouts" as a future Threat Analysis feature (`docs/plans/lattice-device-20261124-plan.md:140`). |
| Resource: composition, salvage potential | Display name and search progress (`A/Scripts/Combat/CombatHud.cs:218-219`) | No composition data. Salvage caches are "rarity-lit" in the world; items carry `ItemRarity` (`A/Scripts/CityCatalog.cs:10`). |
| Merchant: available services | The shop profile has supplies, parts, salvage, magazines, made goods (`A/Scripts/NpcDefinition.cs:14-25`) | Not shown before opening the counter today. |
| Weapon drawn → combat telemetry | Yes: crosshair, verbs line, ammo line appear when armed (`A/Scripts/Combat/CombatHud.cs:187-206`) | |
| Damage → medical information expands | Adaptive mode already wakes the identity panel on vitals change and keeps panels up for six seconds after a hit (`unity/DESIGN.md:77`) | |
| Low food or water → more prominent | Survival warnings exist (`A/Scripts/Combat/CombatHud.cs:185`) | |

## 4. Conflicts between the brief, canon and the current game

1. **Anchor is not canon.** `lore.md:84-89` makes the wrist device part of the Lattice. The brief (`BRIEF.md:19-20`)
   separates it. No string, id or document in the repository uses "Anchor" for it. The owner's brief wins; `lore.md`
   needs an amendment the owner approves.

2. **"Advanced corporate technology" versus salvaged hardware.** The brief asks for an interface that communicates
   "advanced corporate technology built for colonists, engineers, industrial workers and military personnel"
   (`BRIEF.md:183`) and "exceptional clarity" (`BRIEF.md:84`). The game issues `Salvaged Lattice Processor`,
   `Salvaged Ocular Display` and `Karaveen Neural Link` (`A/Data/CityCatalog.asset:2160`, `:2176`, `:2192`), and canon's
   concept note places the wrist unit "in a Karaveen workshop" (`lore.md:81-82`). The boot says `NEURAL LINK: DEGRADED`
   (`lore.md:101`). The brief also says the player begins with "potentially degraded technology" (`BRIEF.md:228`), so
   the brief is in tension with itself. A reading that fits both: the design is old company-world technology; the
   player's unit is a salvaged, degraded example.

3. **"Corporate".** Canon supports it as history: "mid-rim corporate holding", "company world", "faded corporate
   sigils" (`lore.md:16`, `:66`). Canon names no company. People in Ward say "the company" (`A/Data/npc_linn.asset:83`).
   A named manufacturer, logo or product line on the HUD would be new invention. The concept's "A" emblem on the device
   is a new mark; canon has none.

4. **"TIR // MID-RIM COLONY", "MID-RIM SECTOR", "THE WARD [HUB]", "[OCULAR-HUB]".** "Mid-rim" is canon
   (`lore.md:16`). "Hub" and "sector" are not. The city is "Ward" in the game's own text (`A/UI/CityHUD.uxml:20`
   `WARD` / `Oasis city · Tir`); `lore.md` uses both "Ward" and "The Ward" (heading `lore.md:24`).

5. **Version strings and network names.** "LATTICE v3.7.4", "LATTICE // OCULAR v3.7.2", "TIR_NET: ONLINE", "ANCHOR
   SYNC: 100%" have nothing behind them. Canon says Tir's networks went dark (`lore.md:20`) and that planetary
   infrastructure access is a late-game capability (`lore.md:115-116`); a planet-wide net shown online from the start
   contradicts both. The only link state in code is NOMINAL/DEGRADED (`A/Scripts/LatticeShell.cs:330`).

6. **Readouts with no data.**

   | Concept readout | In the game |
   | --- | --- |
   | HR 72 bpm, O2 98 %, TEMP 36.6 °C | None. No such values in `A/Scripts`. |
   | RAD 0.03 mSv/h | None, and it contradicts the setting: burn zones are nanotech contamination, "never nuclear" (`AGENTS.md`, burn zones row). The real hazard gauges are `HEAT` and `NANITE DOSE` (`A/Scripts/BurnZones/BurnHud.cs:69-70`). |
   | ENERGY 92 % | The nearest real value is NANO (`A/UI/CityHUD.uxml:14`). |
   | STAMINA bar | `stamina` is a catalog stat (`A/Resources/CharacterCatalog.asset:418`) that armour penalties modify (`A/Scripts/CharacterModel.cs:458`), but nothing in `A/Scripts` reads or drains it. Canon lists stamina on the HUD (`lore.md:92`). |
   | NEURAL SYNC 98 %, IMPLANT STATUS STABLE, OCULAR CAL LOCKED, "Ocular calibration drift (2.4 %)" | None. No integrity, calibration or fault model exists. The brief limits diagnostics to "where supported by existing gameplay systems" (`BRIEF.md:156`) and forbids placeholder functionality (`BRIEF.md:113`). |
   | THREATS (SCAN): 0 hostile / 3 neutral / 12 civilian | No disposition classes. Droid contacts need Tactical Sensor Mk II. |
   | SCAN RESULT: Courier Droid, TYPE Logistics, FACTION Neutral, STATUS Idle | No faction field; all droids in the Berms are hostile `FeralDroid`s. No world-space scan exists (3.3). |
   | RESOURCES (NEARBY): Scrap Metal ~18 m, Electronics, Chemicals | Only salvage-cache contacts with Tactical Sensor Mk II; no resource categories of that kind. |
   | Minimap from the start, with "TIR -41.336, 115.772" | The minimap needs Cartography (user decision, 3.1). No latitude/longitude; positions are world metres. |
   | 18:42, 26 °C, signal bars, weather icon | Time of day exists (`A/Scripts/LatticeShell.cs:328-329`). No temperature or signal strength. Weather fronts exist (`AGENTS.md`, Showcase row). |
   | 30 / 270 AUTO, MAG 30, RPM 600, ROF 710 | The pistol runs on nano charge. Rifle ammo is a kind and a count (`A/Scripts/Combat/CombatHud.cs:59-60`). `WeaponStats` has `fireInterval`, `reloadTime`, `damage`, `range`, `accuracy`, `spread` (`A/Scripts/Crafting/WeaponLoadout.cs:10-11`); a magazine/reserve pair was not found (not verified beyond that struct). |
   | KAR-7C, KAR-9 RIFLE | Weapons are the `Scrap Pistol` and `Field Rifle` (`A/UI/CityHUD.uxml:83`, `unity/README.md:58-59`). |
   | 12,480 with a "C" glyph; XP 1,240 / 2,000 | Credits read `{n} cr`, starting at 25 (`A/UI/CityHUD.uxml:24`, `A/Data/CityCatalog.asset:15`). XP is `x / 100` per level (`A/UI/CityHUD.uxml:18`). |
   | "Speak to Ward Officer", "Collect supplies (0/3)" | No such role or objective. Real objectives: `A/Scripts/GameSession.cs:80`. |
   | Tabs EQUIPMENT, CRAFT, OPTIONS in the device | Loadout sections are PRIMARY, SECONDARY, STATS, IMPLANTS, ARMOUR (`A/Scripts/CharacterLoadoutPanel.cs:60`). Crafting is a bench or fabricator in the world, not a personal app. Options are System under the brief (`BRIEF.md:177-178`), so an OPTIONS tab inside the Anchor contradicts the brief. |

7. **Faction names.** The HUD shows `COLONIST` / `FREE COLUMN` (`A/UI/CityHUD.uxml:11`, `:155`), Vex is a "Free
   Column guard" (`A/Data/npc_vex.asset:17-21`), and the product's company name is "Free Column"
   (`unity/AthenHill/ProjectSettings/ProjectSettings.asset:15`, which also fixes the save folder,
   `unity/README.md:12`). The Free Column is not in `lore.md`. `AGENTS.md` section 2: do not equate it with the Wardens,
   and names left in the build "are not additional setting canon". Canon groups are the Wardens and the Karaveen;
   `## Factions` is empty (`lore.md:137-139`). A "faction" line in an ocular scan has no canon list to draw on.

8. **Threat information from the start.** The brief wants threat level revealed by looking (`BRIEF.md:50`) and also
   says better target identification may arrive with upgrades (`BRIEF.md:229`). Today the tier tint is free and the text
   label is gated (3.3). Canon puts "threat analysis" among later modules (`lore.md:114`). Moving the free tint behind
   an upgrade would be a gameplay change (`docs/plans/lattice-ui-20261124/README.md:51`).

9. **The assistant's identity.** Canon: the intelligence is inside the Lattice, "an old embedded assistant"
   (`lore.md:123`). Game: "the Archivist, a small reference program on a Warden field slate"
   (`A/Scripts/Slate/SlateAssistant.cs:100`, guide page line 6 and 10), a different object issued by a different
   group, while the dock calls the same screen `Assistant` (`A/Scripts/LatticeShell.cs:12`) and the journal's button
   says `Lattice · Where have I seen this stamp?` (`A/Scripts/Journal/JournalPanel.cs:47`). Three fictions for one
   function. The brief adds a fourth placement: a "Personal assistant" app on the Anchor (`BRIEF.md:111`). Canon says
   the assistant's nature is part of the mystery, so giving it a personality, a name or an origin is the riskiest copy
   in the rebuild.

10. **"The Lattice is the HUD" versus a System layer.** Canon: "Nothing the player sees floats in front of them as an
    abstract game interface" (`lore.md:91-92`). The brief keeps pause, settings and start screens non-diegetic
    (`BRIEF.md:177-178`). The brief wins, and the current game already works that way.

11. **Inventory through the eyes or on the wrist.** Canon lists inventory and crafting information among things
    "shown through the implanted visual system" (`lore.md:92-94`). The brief projects them from the wrist. The current
    game draws them as a flat modal after a 0.65 s wrist check (`A/Scripts/Combat/LatticeWristVisuals.cs:14`).

12. **The wrist unit is an "implant" in data.** Slot `implant_wrist`, section `IMPLANTS`
    (`A/Resources/CharacterCatalog.asset:714-716`), tags `implant`, `implant:wrist`
    (`A/Data/CityCatalog.asset:2198-2199`), and it shows on the implants body map. The brief calls it a "physical
    wrist-mounted" device, connected to the implants (`BRIEF.md:16`, `:20`). The ids are saved and tested (section 7);
    only the presentation can move.

13. **Opening the device and time.** The brief demands an explicit decision on whether opening the Anchor pauses the
    game (`BRIEF.md:257`). Not established here; see the input and session maps.

14. **Sound.** The brief wants distinct Lattice and Anchor sounds (`BRIEF.md:210-212`). Today opening any personal app
    plays the Lattice Jack's travel-open clip (`A/Scripts/GameSession.cs:728`, `A/Scripts/CityAudio.cs:177`), and
    `TravelOpenCount` counts both.

## 5. Vocabulary

### 5.1 Places

| Term | Notes | Source |
| --- | --- | --- |
| Tir | The planet. "mid-rim corporate holding". | `lore.md:16` |
| Ward | The oasis city. HUD: `WARD` · `Oasis city · Tir`. | `lore.md:28`, `A/UI/CityHUD.uxml:20` |
| Athen Hill | The build, scene and start-screen title; the hill district. | `A/UI/StartupMenu.uxml:9-10` |
| East Gate | The spawn arches (+X). Called West Gate until 19 Nov 2026 in code and ids. | `AGENTS.md` section 2, `A/Scripts/Map/WorldMapData.cs:162` |
| West Gate | The market-side gate into the Outer Berms. | `A/Scripts/Map/WorldMapData.cs:167` |
| Outer Berms / "the Berms" | No-man's-land beyond the walls. Rail text: `OUTER BERMS`. | `lore.md:72`, `A/Scripts/LatticeShell.cs:331` |
| City places | Hill Tree, Lattice Jack, Vanguard Hall, Basic General, Salvage, Tool Exchange, Air + Water, Relay Works, Thread + Hide, Repairs, Field Supply, Finery, Water ration point, Node 07 goods dock, Nanofab 2, Processing 11, Aquifer 3, Hydroponics | `A/Scripts/Map/WorldMapData.cs:144-162` |
| Berms places | Warden post, Warden training range, machine depot, relay knoll, post relay, reaper den, gate road, caravan route, waystation, North dunes wreck, the Cinderline, the Bloomworks | `A/Scripts/Map/WorldMapData.cs:167-169`, `A/Resources/Slate/pages/places__*.html`, `art/crafting_depth_20261123/wiki/build_wiki.py:320` |
| Travel-screen destinations | Crosswind Reach, Drywater Works, Beacon Dunes (names only; "This city slice ends at the uplink.") | `A/Data/CityCatalog.asset:2440-2448`, `A/Scripts/CityHud.cs:390` |
| Home | The container home on the south wall; "Home locker", "Bunk" | `A/Scripts/CityHud.cs:410`, `:420` |

### 5.2 People and groups

| Term | Notes | Source |
| --- | --- | --- |
| Wardens | Ward's standing militia; "the wall that has never been allowed to fall". Heavily augmented. Titles: "Warden Ossa", role "West Gate watch". | `lore.md:56-66`, `A/Data/npc_ossa.asset:16-17` |
| Karaveen | Nomadic caravan traders. | `lore.md:48-54` |
| Free Column | In the build, not in canon (4.7). | `A/UI/CityHUD.uxml:11` |
| "the company" | How Linn refers to the vanished conglomerate. | `A/Data/npc_linn.asset:83` |
| Colonist(s) | The player ("COLONIST") and the people of Ward ("Meet the colonists"). | `A/UI/CityHUD.uxml:11`, `A/Scripts/GameSession.cs:80` |
| Named colonists | Mira (Basic General), Torr (armourer, Repairs), Vex, Linn, Brann (Salvage), Tamsin (Field Supply), Wardens Ossa and Rell, Nadje, Pell, Oren, Daro, Sel, Anso | `AGENTS.md` section 3 |
| Enemies | "feral" droids: Feral worker droid, scrap drones, Depot Foreman, gunner and lancer droids, Scrap Reaper, Post Sentinel; hound packs in the burn zones. Canon words: "rogue AI", "rogue industrial machines", "feral states", "corrupted production loops". | `A/Scripts/Combat/FeralDroid.cs:28`, `lore.md:20`, `:30`, `AGENTS.md` section 3 |

### 5.3 Technology

| Term | Notes | Source |
| --- | --- | --- |
| The Fall, the Great Rebuild | The two eras. | `lore.md:22` |
| Quantum Tube / "the Tube" / Node 07 | Goods-only matter transport; "GOODS ONLY". Never passengers. | `lore.md:40-46`, `A/Data/npc_pell.asset:28` |
| Lattice Jack, sector lattice, Lattice Terminal, relay, uplink, link | Ring transit and Berms fast travel (2.2, meaning 2). Verbs: "establish a link", "Link established", "jump". | `A/Scripts/CityHud.cs:388-390`, `A/Scripts/Combat/LatticeTerminal.cs:315` |
| Nano / nano charge / nanites / nanite residue / nanofab | The energy and material technology. HUD label `NANO`. Hazard: `NANITE DOSE`. | `A/UI/CityHUD.uxml:14`, `A/Scripts/BurnZones/BurnHud.cs:70` |
| Nano program | Software that spends nano charge: load, unload, bind. | `A/Scripts/LatticeShell.cs:317`, `lore.md:119` |
| Module, chip, software, hardware, socket, augmentation | Module = installed software capability; chip = the item that installs it; implants have three augmentation sockets. | `A/Scripts/LatticeModel.cs:79-96`, `A/Scripts/CharacterModel.cs:89-91` |
| Mk I / Mk II / Mk III, Mark I / Mark II | "Mk" on implants and modules; "Mark" spelled out on pistol mods. | `A/Resources/LatticeCatalog.asset:17-41`, `A/Data/Crafting/WardFieldOrders.asset:312` |
| Field pack, field fabricator, schematic, salvage, salvage cache, scrap heap, workbench, made goods | Core loop nouns. | `A/Scripts/CityHud.cs:396`, `A/UI/CityHUD.uxml:58`, `:102` |
| Field Notes, Field Slate, Ward Archive, Archivist, Ward notes, field order, primer | Information nouns. "Field" is the house prefix for issued kit. | `A/UI/CityHUD.uxml:23`, `A/Scripts/Slate/SlatePanel.cs:118-119` |
| Survey / Warden survey / field survey | The map. `SURVEY` on the minimap; `SENSOR SWEEP`. | `A/Scripts/Map/MinimapView.cs:36`, `:129` |
| Vitality | Health is always "Vitality" in player text. | `A/UI/CityHUD.uxml:13` |
| Quality words | Rough, Standard, Fine. Tiers Improvised to Experimental. | `A/Resources/Slate/pages/index.html:6`, `docs/plans/lattice-device-20261124-plan.md:29` |
| Status words already in voice | ONLINE, DEGRADED, NOMINAL, SEARCHING, LINKING, DETECTED, MODULE NOT INSTALLED, Suspended, Offline, "on file", "No schematic on file." | `lore.md:99-109`, `A/Scripts/LatticeShell.cs:315`, `:330`, `A/Scripts/Slate/SlateArchive.cs:86` |

### 5.4 Units and notation

| Quantity | Form | Source |
| --- | --- | --- |
| Lattice capacity | `NCU`, written `NCU 2 / 6` | `A/Resources/CharacterCatalog.asset:644`, `A/Scripts/LatticeShell.cs:299` |
| Money | `cr` after the number (`25 cr`); "credits" in prose | `A/UI/CityHUD.uxml:24`, `A/Scripts/LatticeShell.cs:331` |
| Mass | `kg`; column `KG / UNIT` | `A/UI/CityHUD.uxml:114` |
| Distance | metres: `m`, `{n} m ACROSS`, `Close · 48 m` | `A/Scripts/Map/MinimapView.cs:129`, `A/Scripts/SettingsPanel.cs:82` |
| Time | 24-hour `HH:MM`; seconds as `s` (`Cooling down · 4 s.`) | `A/Scripts/LatticeShell.cs:329`, `A/Scripts/Combat/PlayerCombat.cs:542` |
| Level and XP | `LV 1`, `0 / 100` | `A/UI/CityHUD.uxml:18` |
| Speed multiplier | `x` | `A/Resources/CharacterCatalog.asset:651` |
| Heading | Cardinal letters; `N UP` | `A/Scripts/Map/MinimapView.cs:127` |
| Separators | Middle dot ` · ` between facts and between key and action (`E · Talk`, `Tab · Select`); double space groups in footers; ` / ` between place levels (`WARD  /  TIR`) | `A/UI/CityHUD.uxml:29`, `:184` |
| Spelling | British: armour, colour, metres, licence, programme (but nano "program") | `A/Scripts/CharacterLoadoutPanel.cs:60`, `A/Scripts/CityHud.cs:421` |
| Case | Instrument labels in capitals; sentences in mixed case with a full stop | throughout |

Not in the setting's vocabulary today: radiation, sieverts, oxygen, heart rate, temperature, "hub", "sector" as a place
level, "officer", "civilian", "hostile/neutral", "energy" (as a meter), "assault rifle", "MRE".

## 6. Hooks worth building on

| Hook | Where | Use |
| --- | --- | --- |
| `LatticeModel.Has(capability)` / `Tier(capability)` / `Changed` | `A/Scripts/LatticeModel.cs:60-74`, `:34` | The one place to ask whether an ocular capability exists. Presentation states can gate on it without new rules. |
| `LatticeModule.requiredDiscovery` and `LatticeModel.Discover` / `HasDiscovery` | `A/Scripts/LatticeCatalog.cs:19`, `A/Scripts/LatticeModel.cs:165-170` | Existing "known to the player" store: `npc:`, `scan:`, `signal:`, `terminal:` ids, saved as `lattice.scannedIds`. Fits `BRIEF.md:57`. |
| Catalog-driven labels | `A/Resources/LatticeCatalog.asset`, `A/Resources/CharacterCatalog.asset:642-668`, `A/Data/CityCatalog.asset:2159-2336` | Module names, stat labels and item names are data; renaming needs no code. |
| `GameSession.IsPersonalApp` and `LatticeShell.Apps` | `A/Scripts/GameSession.cs:716-718`, `A/Scripts/LatticeShell.cs:11-13` | The single definition of what is an Anchor app. |
| Wrist-check triggers | `A/Scripts/CityHud.cs:428-435` | The exact points where the device is raised, switched and dismissed. |
| `Notify(text, speaker)` | `A/Scripts/GameSession.cs:807` | Every device message already names its speaker, so Lattice-voiced and Anchor-voiced lines can be told apart by that argument. |
| Boot lines as one array | `A/Scripts/LatticeShell.cs:14-17` | Canon text in one place. |
| Archive generator | `art/crafting_depth_20261123/wiki/build_wiki.py:300-326`, `wiki/guides/field-slate.html` | Source for all archive copy, including the device guide and the identity record. |
| Online prompt guard | `A/Scripts/Slate/SlateAssistant.cs:100-104` | Already carries the "do not explain Tir's isolation" rule; reuse its wording for any new assistant copy. |

## 7. What must not break

1. **Status text that is compared in code.** `PlayerCombat.TryRunLatticeProgram` runs a program only when the status
   string equals `"Ready."` (`A/Scripts/Combat/PlayerCombat.cs:544`, `:550`), and the hotbar dims a program slot when it
   is not `"Ready."` (`A/Scripts/HotbarView.cs:85`). Rewording "Ready." in one place stops every hotbar program.

2. **Strings asserted by tests and native checks.**

   | Assertion | Where |
   | --- | --- |
   | `Needs 1 more capacity` | `A/Tests/Editor/LatticeModelTests.cs:47`, `:51` |
   | `Salvaged Ocular Display`, `EYE`, `AUGMENTATION SLOTS  3` | `A/Tests/Editor/HudPanelsTests.cs:126`, `A/Tests/Editor/LoadoutFixTests.cs:153` |
   | `IDENTITY CONFLICT` in the freight evidence notes | `A/Tests/Editor/FreightInvestigationTests.cs:62` |
   | `Waystation Lattice Relay` | `A/Tests/Editor/LatticeTerminalTests.cs:237` |
   | `Ward Archive`, `nothing on that` | `A/Tests/Editor/SlateTests.cs:14`, `:20`, `:78` |
   | `Quantum Lattice Shard` | `A/Tests/Editor/PackPanelTests.cs:104`, `:202`, `:221`, `A/Tests/Editor/RecipeChainTests.cs:69` |
   | `N UP` | `unity/tools/check_lattice_navigation.py:250` |
   | `Train Rifle`, `Rifle x / 20. Need y more` | `unity/tools/check_lattice_field_native.py:85-89` |
   | `Its source is unresolved` / `conflicting identity response` must stay hidden before discovery | `unity/tools/check_lattice_field_native.py:100` |

3. **Element names used by native checks and style sheets.** `lattice-boot-overlay`, `lattice-action-<id>`,
   `lattice-bind-<id>`, `lattice-hotbar-<n>`, `lattice-tab-hardware`, `lattice-tab-software`,
   `lattice-port-implant_wrist`, `minimap-title` (`unity/tools/check_lattice_device_native.py:94`, `:117`, `:141`,
   `:272-291`, `:352-353`, `unity/tools/check_lattice_navigation.py:150`); `lattice-app-<state>`, `lattice-status`,
   `lattice-dock`, `lattice-home`, `lattice-field-ncu`, `lattice-signal-diagnostic`, class `lattice-threat`
   (`A/Scripts/LatticeShell.cs:51-140`, `A/Scripts/Combat/CombatHud.cs:129`, `:480`, `:511`). Renaming these to
   `anchor-*` breaks the checks and the USS in `A/UI/LatticeTerminal.uss`, `A/UI/LatticePack.uss`,
   `A/Resources/LatticeShell.uss` together.

4. **Saved identifiers.** Save field `lattice` with `bootSeen`, `unlockedModules`, `activeModules`, `loadedPrograms`,
   `scannedIds` (`A/Scripts/LatticeModel.cs:9-13`, `A/Scripts/Save/WardSaveData.cs:31`, save stays version 4 at `:17`).
   Module ids (`cartography_mk1`, `tactical_sensor_mk2`, `legacy_signal_mk3`, `emp_pulse`, `nano_overcharge`,
   `field_scan_ping`, `nano_repair`; four are constants at `A/Scripts/LatticeModel.cs:17`). Item ids
   `lattice_wrist_processor`, `lattice_ocular_display`, `lattice_neural_link`, `lattice_buffer`, `lattice_accelerator`,
   `lattice_regulator`, `lattice_amplifier` and the chip ids (asserted at `A/Tests/Editor/SaveGameTests.cs:313-355`,
   `A/Tests/Editor/LoadoutFixTests.cs:39`, `unity/tools/check_lattice_device_native.py:284`, `:314`). Slot ids
   `implant_wrist`, `implant_head`, `implant_eye` (hard-coded at `A/Scripts/LatticeShell.cs:18`,
   `A/Scripts/Combat/LatticeWristVisuals.cs:101`, `A/Scripts/Combat/PlayerCombat.cs:158`). Stat ids `latticeCapacity`,
   `latticeCpuSpeed`, `nanoCostReduction`, `latticeSignalRange` (read by string at `A/Scripts/LatticeModel.cs:33`, `:37`,
   `A/Scripts/Combat/PlayerCombat.cs:512-513`). Discovery ids `signal:identity_conflict`, `scan:<kind>`,
   `npc:<id>`, `terminal:<id>` (also archive gates, `A/Scripts/Slate/SlatePanel.cs:97-102`). Rename display names, never
   these.

5. **Legacy save handling.** A save with no module list is treated as legacy and gets the starter programs enabled
   (`A/Scripts/LatticeModel.cs:184-198`); Continue always marks the boot as seen (`:181`).

6. **`CityState` order.** `Lattice` and `LatticeBoot` are the last two enum values (`A/Scripts/GameSession.cs:13`);
   the UI plan requires existing numeric values to be preserved (`docs/plans/lattice-ui-20261124/README.md:133`).

7. **Resource paths.** `Resources/Lattice/WristProcessor` (`A/Scripts/Combat/LatticeWristVisuals.cs:13`,
   `A/Tests/Editor/LatticeWristVisualTests.cs:11`), `Resources/LatticeCatalog` (`A/Scripts/GameSession.cs:134`,
   `A/Tests/Editor/SaveGameTests.cs:336`), `Resources/LatticeShell` (`A/Scripts/LatticeShell.cs:48`), the scene-object
   name `Lattice wrist processor` looked up by name (`A/Scripts/Combat/LatticeWristVisuals.cs:180`, `:231`).

8. **The other four meanings of "Lattice".** Lattice Jack travel, Lattice Terminals, the shard material, implant
   flavour text and Warden lore (2.2). `CitySoundCue.LatticeOpen` and `LatticeLink` are shared with travel and counted
   by audio checks (`A/Scripts/CityAudio.cs:177-178`).

9. **The word "Anchor" in code.** `AnatomyLayout.Anchor` is an existing public struct (`A/Scripts/AnatomyLayout.cs:29`)
   and "anchor" is used throughout for layout positions (`TryAnchor`, `BarAnchor`, `aimAnchor`, `HomeAnchor`, survey
   anchors). A new type or namespace called `Anchor` in `AthenHill` will be ambiguous to read, and a nested-name clash
   is possible inside `AnatomyLayout` users.

10. **Canon text.** The six boot lines (`lore.md:99-106`); `MODULE NOT INSTALLED` (`lore.md:109`); the unresolved
    identity signal; no stated reason for Tir's isolation; no named conglomerate; goods-only Tube; no nuclear hazard.

11. **Generated archive pages.** `A/Resources/Slate/pages/*.html` and `A/Resources/Slate/index.json` are build
    output of `art/crafting_depth_20261123/wiki/build_wiki.py` (`A/Scripts/Slate/SlatePanel.cs:41`). Hand edits are
    overwritten on the next rebuild.

12. **Voiced lines.** Dialogue text doubles as the subtitle of a recorded take (`A/Scripts/NpcDefinition.cs:9`).
    ElevenLabs is on hold, so any reworded voiced line (Ossa's relay line, Linn's Warden line) loses its match with the
    audio.

## 8. Not established

- Whether the personal apps pause time: not read here.
- Whether the rifle has a magazine and reserve count behind `ActiveAmmoCount`: only the HUD formatter and `WeaponStats`
  were read.
- The fuller source document for the Lattice (`~/Documents/teknetik/AI/Ashfall/...`, `lore.md:78-80`) is outside the
  repository and was not read. It holds the companion and mystery threads that `lore.md` deliberately omits.
- Which dialogue lines that mention the Lattice Jack have recorded takes: the `voice:` fields were not enumerated.
- Whether Carl wants the product title to read "Ashfall" in the start screen: both concepts show it, the build says
  "Athen Hill".
