# Ashfall interface: architecture and decisions

Written 24 November 2026 from the code maps in [maps/](maps) and Carl's [brief](BRIEF.md). It is the working
reference for everyone who changes interface code in this programme. Where a map and this document disagree about a
fact, check the code and fix this document. Where they disagree about a decision, this document wins.

The target is Carl's two original pictures in [concepts/](concepts), concept 1 and concept 2: "match the concept art as
close as possible". Two later paint-overs of our own frame, concept 3 and concept 4, correct the proportions and angles
of the Anchor shot and nothing else (section 3.2).

## 1. The three systems

| System | What it is in the fiction | How it is drawn | What belongs to it |
| --- | --- | --- | --- |
| **Lattice** | The neural and ocular implants. Information appears in the colonist's sight. | UI Toolkit, screen space, the existing HUD document. Fine lines, lettering and vector marks with no window chrome. | Everything seen in play: compass, mission, vitals, survival, hotbar, weapon, scan results, threat and resource returns, notices, radio captions, interaction prompt, world brackets and distance marks. |
| **Anchor** | The wrist unit: processor, storage, projector. The colonist raises the forearm and it throws a workspace into the air. | A second UI Toolkit panel rendered to a texture and shown on a surface in the world, with the arm, the device model, a beam and a local light. | The personal applications: Inventory, Equipment, Implants, Stats, Craft, Map, Journal, Diagnostics, Assistant. |
| **System** | Nothing. These are the game's own controls. | UI Toolkit, screen space, plain. | Start menu, pause, settings, credits, photo mode panel, developer menu. |

Two more kinds of screen are neither Lattice nor Anchor and keep their own presentation:

- **Conversation**: subtitles and replies low on the screen. The colonist does not raise the wrist to talk.
- **Stations**: counters, benches, lockers, loot, terminals, the transit relay. Drawn on the screen as the station's
  own display, in the shared design language, without the Anchor frame.

### 1.1 Naming (decision)

Carl's brief names the wrist device the **Anchor** and keeps **Lattice** for the implants. Canon (`lore.md`) calls the
whole augmentation the Lattice with three parts (wrist device, neural implant, ocular implant); that still holds: the
Anchor is the wrist part's name.

- Player-facing text changes. Identifiers do not: `CityState.Lattice`, `CityState.LatticeBoot`, `LatticeModel`,
  `LatticeCatalog`, element names `lattice-*`, the save block, item id `lattice_wrist_processor`, slot `implant_wrist`,
  the `--athen-lattice-boot` flag, snapshot keys. They are in saves, tests and native checks.
- "Lattice Jack", "Field Lattice Terminal", "Quantum Lattice Shard" and "Lattice-Focused Barrel" are other things and
  keep their names.
- The wrist item's display name becomes "Anchor" wording (for example "Salvaged Anchor"); its description says it is
  the Lattice's wrist unit. Chips still say they are installed "in Diagnostics (F1)".
- `lore.md` gets a short note recording the name and its source (Carl's brief, 24 November 2026). The stale sentence
  that says the Lattice is "design vision only" is corrected.

## 2. What does not change

1. **The state machine.** One `CityState` value, no stack, every transition through `GameSession.SetState`
   (`Scripts/GameSession.cs:806`), which switches the gameplay input map, `PlayerMotor.Blocked`, the time scale, audio
   pause and raises `Changed` together. Dozens of systems test `State == CityState.Play`. Presentation follows the
   state; it never opens "over" Play without changing it. Enum members are append-only and their names are QA strings.
2. **Keys.** Tab inventory, F1 diagnostics, J journal, M map, L assistant, Ctrl+Left/Right previous and next
   application, Esc closes (details first), E, 1 to 0, Left Alt frees the cursor, wheel zoom, and every key listed in
   [maps/input-modality.md](maps/input-modality.md) section 1. `GameInput` stays the only owner of the cursor.
3. **Transactions.** Buy, sell, equip, fit, craft, store, assign: panels call the same model methods with the same
   atomic results. Panels still construct and refresh on a detached tree with no document, camera or texture
   ([maps/tests-contract.md](maps/tests-contract.md) section 6).
4. **Saves.** No save field is removed or renamed. New fields are additive.
5. **`Assets/AthenHill/UI/CityHUD.uxml`** keeps its path and the element names tests and tools look up
   (tests-contract section 2.1). `hud` stays a full-panel element, `modal` and `slot1` stay in the HUD document.

### 2.1 Does opening the Anchor pause the game? (decision: no change)

Today a personal application does not stop the clock: time scale stays 1, ambient life, weather, lighting and nano
regeneration carry on. But the colonist cannot move, look or act, and hostile systems hold because each of them tests
for `Play`: droids stop thinking and attacking, bolts hang, burn hazards and exposure stop, food and water stop
draining. The Anchor keeps exactly this. It is the behaviour the game has been balanced with, and making the device
live in combat would be a gameplay change that needs its own design and playtest. It is written here so nobody changes
it by accident.

## 3. The Anchor

### 3.1 Rendering route (decision)

The workspace is an ordinary runtime UI Toolkit panel whose `PanelSettings.targetTexture` is a render texture, shown on
a flat surface mesh on the **ViewModel layer (9)**, drawn by the existing **overlay camera** (`View model camera`).

Why this route:

- Everything on the overlay camera is drawn after the main camera's tonemapping, bloom, grain and exposure, so text
  keeps its exact colours and stays sharp, by day and at night.
- The first-person arm and the device are on the same camera with the same depth buffer, so the forearm passes in
  front of the projection without any masking tricks.
- `targetTexture` and `SetScreenToPanelSpaceFunction` are public in this Unity (verified by compiling,
  [maps/rendering-ui-pipeline.md](maps/rendering-ui-pipeline.md) section 6). A true world-space UI Toolkit panel also
  exists but has no precedent here, needs physics colliders for input and its shaders have never been built for this
  OpenGL player.
- The panel is real UI Toolkit: keyboard navigation, focus, scrolling, drag and drop and every existing panel class
  work unchanged. The pointer is mapped by intersecting the cursor ray with the surface and converting to panel units.

Rules that follow from it:

- **Overlay camera.** `FirstPersonViewModel` switches the overlay camera every frame; the Anchor reports through the
  same "overlay wanted" test (it replaces the old `wristCheck` hook). While the Anchor is shown the overlay camera has
  post-processing off and no anti-aliasing, re-asserted each frame, because `GameSettings` rewrites every camera's
  flags from the video options (rendering map section 1.4). The camera's field of view is copied from the main camera.
- **Texture.** sRGB colour, 24-bit depth and stencil (UI Toolkit masks need stencil), mip maps on, trilinear,
  anisotropic 8. Sized from the surface's size on screen with a supersample factor of about 1.5 and re-made when the
  window size changes. Cleared to transparent black every frame.
- **Shader** `Ashfall/Anchor Hologram` (hand-written HLSL for URP, like the project's other shaders; one pass,
  transparent, no depth write): the panel texture; a dark teal backing whose opacity follows ambient brightness (from
  the day and night clock and the interior flag: no scene copy is needed); cut-corner outline and inner edge light from
  a signed distance in UV space; a soft glow taken from a low mip of the same texture; the unfold reveal; a very faint
  slow shimmer. No scan lines, no chromatic smear, no noise that tires the eye.
- **Depth layers.** Two more quads share the surface's pose: a backdrop a few millimetres behind (perspective grid)
  and a frame layer a few millimetres in front (corner marks). The surface eases after the view with a small lag, so
  the layers shift against each other. Reduced Motion removes the lag.
- **Beam.** A fan mesh from the device's `Emitter` to the near edge of the surface with an additive shader (streaks,
  a soft falloff, a grid that continues the backdrop). It must read as light, not as a pale triangle.
- **Local light.** One small cyan point light at the emitter while projecting (no shadows, range under 1 m). It
  counts against the light budget (`LightBudget` finds unmanaged lights itself); it is switched off, not dimmed to
  zero, when the Anchor closes.
- **Shipping.** Shaders and materials are referenced from an asset under `Resources` so they reach the player. A
  shader that is only found by name does not ship.

### 3.2 Pose

First person, lens space, vertical field of view 50 degrees.

**Two paint-overs set the shot's proportions and angles, and nothing else.** On 24 November 2026 Carl painted over one
of our own in-game frames ([concepts/concept-3-source-game-frame.png](concepts/concept-3-source-game-frame.png)) and
sent [concepts/concept-3-corrected-reference.png](concepts/concept-3-corrected-reference.png) ("Concept art with slight
correction for reference"), then the same picture with the workspace facing the camera,
[concepts/concept-4-facing-camera-reference.png](concepts/concept-4-facing-camera-reference.png) ("Ui facing for toward
the camera"), then: "Or not, no I like a small angle. More real", "Bare inmind its concept art not finished", and,
asked whether details such as the picture's sleeved forearm should be built, "It was just sowing the proportions and
angles that's all" (showing). So those two pictures give how large the forearm, the hand, the device and the workspace
are in the frame, where they sit, and at what angles they are held. Nothing else in them is an instruction: not the
lettering, the wording, the entries (they show eight applications; the game has nine), the colours, the single row of
cells, the sleeve or the glove. What is drawn in the workspace and in the HUD follows the two original concepts and
their specifications ([maps/concept-1-spec.md](maps/concept-1-spec.md), [maps/concept-2-spec.md](maps/concept-2-spec.md)).
This supersedes any brief or note written before 20:50 that day which takes content, layout or tidiness from the
paint-overs. The character's arms stay bare unless gloves or arm guards are worn. Measured values for the shot are in
[evidence/match-reference/SHOT-v2.md](evidence/match-reference/SHOT-v2.md) and are tuned in the game; concept 1's
numbers for the pose are superseded where the two differ.

- **The arm and hand look natural.** The forearm comes in from the lower left with the back of the wrist toward the
  eye, further from the eye than the first pass had it, so the device is smaller in the frame. The hand is relaxed
  and open and sits lower than the device. A large splayed hand close to the lens is a defect.
- **The workspace sits at a small angle** (Carl, 24 November 2026, after seeing a tilted version and a camera-facing
  one: "Or not, no I like a small angle. More real"). It floats above and to the right of the device, nearly facing
  the camera, with a slight turn and lean that keep it a thing in the world. Start from about 8 to 10 degrees of yaw
  and 2 to 3 degrees of pitch, and tune by eye for what looks real while the smallest lettering stays crisp at 1920
  by 1080 and 1280 by 720. It is neither the strongly tilted plane of the first pass nor a flat rectangle aligned to
  the screen.
- **The projection starts at the device and sits near** (Carl, 24 November 2026, on the corrected frame: "The
  projection needs to start from the device. The ui needs to be brought forward a bit."). A point on the surface's
  lower edge, placed as the two pictures show, is tied to the device's emitter with a gap of a few centimetres in
  three dimensions and follows it every frame; the unfold grows out of the emitter; a soft fan of light rises from the
  device to that edge; the surface is nearer to the viewer than the first pass had it.
- **The workspace is lit from behind** (Carl, same day, with a crop of the hotbar cells under the rays: "Covers the
  icons", then "Think about it this way. It projects from the back not the front"). The surface stands in front of
  the light, nearer to the viewer than the cone: the cone leaves the device and meets the back of the surface, so
  content always covers the rays. The cone is seen clearly only in the gap between the device and the surface's
  lower edge, and through the backing as a soft glow behind the content. This is built into the depth order in three
  dimensions and into the drawing order (beam first, surface over it), not faked by fading rays; the native pixel
  test asserts that no beam pixel lies over content.
- **The arm never covers the projection** (Carl, 24 November 2026, on the first in-game frame: "the arm is in front
  of the projection"). In the open pose no part of the forearm, hand, glove or device overlaps the surface on screen:
  the device sits below the surface's lower edge and only the light meets that edge.
  This is achieved by pose and composition, at 1080p and 720p, bare and with gloves and arm guards, and the native
  check asserts it.

Third person (decision for the first slice): opening the Anchor **pushes the camera in to the first-person view** over
about a quarter of a second and pulls it back on closing, composed over `FollowCamera`'s pose the way
`ConversationCamera.Compose` does. Yaw, pitch and boom are gameplay state and are not edited. The body is hidden by
the same rule as first person. A true over-the-shoulder shot with the body's own arm is a later improvement; the
earlier attempt at one produced a close-up of the colonist's head across a third of the screen.

### 3.3 Arm

`LatticeWristVisuals` already clones the pistol arms rig onto the overlay camera, places the shoulder in lens space,
solves the left arm and rolls the forearm so the back of the wrist faces the eye
([maps/camera-rig-arms.md](maps/camera-rig-arms.md) section 6). It becomes a held pose instead of a 0.65 s glance:

- Raise while a personal application is open, lower when the state leaves the personal applications.
- The clone is reset to its rest pose before each solve (the current code is incremental and drifts).
- Fingers get a relaxed curl written after the solve (nothing else poses the clone's fingers).
- **The held arm has the paint-over's proportions** (lead's decision, 25 November 2026, from Carl's "It was just
  sowing the proportions and angles"). The hero body's forearm measured 1.5 to 1.66 times the device's width in the
  frame where his painting has about 1.0, and its hand about 1.3 times the painted one. The body is not touched.
  The first-person arm is a clone, so the clone alone is scaled, uniformly so nothing is distorted, about the wrist,
  while the device keeps its measured size; one tunable holds the factor. Whether a forearm that widens toward the
  wrist is twist from the roll is checked first. Carl gets both versions side by side and can overrule.
- Glove and arm-guard copies follow worn armour on the clone (today the pistol rig's mirror component is outside the
  cloned subtree, so they do not).
- A drawn weapon lowers first (0.28 s pistol, 0.35 s rifle, existing behaviour); the workspace does not wait for it.
- The new device model replaces `Resources/Lattice/WristProcessor.glb` on the forearm bone using the same mount rule
  (model +Y to the back of the forearm, +Z toward the fingers) and the measured values in `device/attach.json`.
- The mark on the device's screen is worn **inverted**: a V with the small solid triangle in its open top, the point
  toward the bottom of the wearer's view, as in `device/renders/r3_onarm_close.png`. It began as a render seen from
  the wrong side; Carl, 24 November 2026: "I liked the upside down A". The ASHFALL wordmark's letters are unchanged.

### 3.4 Timing

`SetState` is instant, as today: input changes and the cursor is free in the same call. The picture catches up:

| Step | Normal | Reduced Motion |
| --- | --- | --- |
| Arm raise | 0.22 s | cut |
| Projection start and unfold | 0.26 s, starting 0.08 s after the raise begins | 0.08 s fade |
| Pointer accepted | from 0.18 s | at once |
| Application switch | 0.12 s | cut |
| Retract and lower | 0.18 s, does not hold back movement | cut |

### 3.5 Workspace and applications

The shell (`LatticeShell` today) becomes the Anchor operating shell: a header, one application bar, the application
body, and a footer with credits, carry weight and the key hints for what is focused. One row of navigation, not four.

| Bar entry | State | Content today | Key |
| --- | --- | --- | --- |
| Inventory | `Inventory`, pack page | `PackPanel` grid, filters, inspector | Tab |
| Equipment | `Inventory`, fit page | weapons and armour body map (`CharacterLoadoutPanel`) | |
| Implants | `Inventory`, implants page | body scan, implant slots, augmentation sockets | |
| Stats | `Inventory`, stats page | attributes, skills, derived values | |
| Craft | `Inventory`, schematics page | known schematics and the pinned recipe | |
| Map | `Map` | `WorldMapPanel` | M |
| Journal | `Journal` | `JournalPanel` | J |
| Diagnostics | `Lattice` | hardware link, software, capacity, program keys | F1 |
| Assistant | `Slate` | Field Slate archive and the Archivist | L |

No new `CityState` values. Ctrl+Left and Ctrl+Right walk the nine entries in bar order.

**Hosting.** While the state is a personal application, the `modal` element is moved from the HUD document into the
Anchor document, and moved back for every other state. The Anchor root carries the same style sheets. This keeps the
single-modal logic in `CityHud`, every panel class and the `modal` name that tools depend on. The dark `shade` is not
shown for personal applications.

**Inventory layout** follows the concepts: the figure with worn equipment round it on the left, the pack grid with its
header (slots, weight) in the middle, the selected item on the right or below: name, kind, a large picture (a turning
3D view for weapons and for anything with a model), real statistics as rows and bars, modification slots with leader
lines to the real parts, then actions. Search, filters, sort, list and grid views, comparison, locking and the hotbar
strip all stay.

Nothing is shown that the game does not hold. No heart rate, oxygen, body temperature or radiation. Rarity and
condition appear only where the data has them ([maps/character-data.md](maps/character-data.md)).

### 3.6 Native QA through a tilted panel

Native checks click by element name using bounds from `uiSnapshot`, mapped to window pixels through `hud`. Elements in
the Anchor panel do not map linearly. So the snapshot reports, for elements hosted in the Anchor panel, their bounds
**projected to the screen** (the bounding box of the projected quad, plus an exact `screenCenter`), and the pointer
helper in the new checks clicks `screenCenter`. `NativeQa` asks for the HUD document explicitly instead of taking any
document.

## 4. The Lattice (ocular HUD)

Same document, same panel, new tree under `hud` and new style sheets. Element names that code, tests and tools use are
kept on the elements that still mean the same thing.

### 4.1 Layout at 1920 x 1080 (Full mode, exploring)

| Region | Concept | Real content |
| --- | --- | --- |
| Top left | wordmark, sector, version line | ASHFALL mark; "TIR // THE WARD" or "TIR // OUTER BERMS"; a link line: capacity used and total (NCU), sensor mode (degraded, survey, tactical) |
| Top centre | compass tape, heading, place | existing 24-tick tape and markers, heading in degrees, place label, tracked target |
| Top right | link and status | local time, weather state, Anchor link, signal state |
| Left, upper | mission block with check boxes | tracked mission title, current instruction, objective marks; optional lines are the active side errands |
| Left, middle | vitals | vitality and nano as numbers with segmented bars; in a burn zone, heat and nanite dose |
| Left, lower | survey disc with place and coordinates | the minimap, only with Cartography installed (existing rule) |
| Bottom left | level and experience | level, experience toward the next level |
| Bottom centre | hotbar | the ten slots with item pictures and counts |
| Bottom right | energy, hydration, nutrition, carry | nano, water, food, carried weight against capacity; when armed, the weapon block (name, ammunition or charge, fire mode, condition) |
| Right | notice, scan result, nearby resources | Lattice notices (amber); the scan card; nearby returns only with Tactical Sensor (existing rule) |
| Centre | reticle, brackets, distance diamonds | crosshair, hit marks, target brackets, tracked target and destination marks |
| Screen edge | thin frame lines and side arcs | vector lines only: no dark band, no visor |

The event log becomes a short communications feed that shows new lines and fades. The Inventory, Journal and Pause
buttons stay reachable with Left Alt but are not drawn in quiet play.

### 4.2 Legibility without plates

The concepts are dusk scenes; the game at 13:00 is bright sand. The HUD does not sit on dark rectangles. Instead:

- every glyph and line has a soft dark halo (text shadow; lines are drawn twice, a wide dark under-stroke and the
  bright stroke);
- the four corner regions where readouts cluster get a soft dark falloff that reads as lens vignette (one stretched
  texture each, no visible edge), stronger by day than at night;
- sizes come from the tokens: nothing the player must read is under 12 px at 1080p, and Larger Text raises the scale.

### 4.3 States

`OcularContext` decides, each frame, which of these applies, from data that already exists:

| State | When | What changes |
| --- | --- | --- |
| Exploration | default | Adaptive mode shows the frame lines, compass, hotbar and a one-line mission; the rest wakes when it changes |
| Navigation | a tracked target or map destination is ahead and the colonist is moving | bearing, distance and the world mark are emphasised |
| Scan | the gaze rests on something recognisable, or the inspect key is held | brackets on the target, the scan card |
| Combat | weapon drawn, hurt in the last six seconds, or a droid engaged | weapon block, threat tally, enemy bars; quiet groups recede |
| Medical | vitality low, or food or water empty | vitals expand, the relevant meter pulses, the edge warning |
| Device | a personal application is open | the HUD keeps to the edges and shows the complementary readouts as in concept 1 |

Interface mode Full keeps every region on. Adaptive is the default (existing setting) and uses the states above.

### 4.4 Scanning and knowledge

One look-at selector (`OcularFocus`, a few times a second): candidates in the middle of the view, nearest to the
centre wins, one line-of-sight ray. What the card may say is limited by what the game says the colonist knows:

- Colonists: the name is public (the interaction prompt, captions and mission text already name them, and nine
  native checks assert "Talk to <name>"); the role once met (`Device.Discover("npc:…")` already records it);
  services only when their dialogue offers a counter now. (Corrected 25 November 2026: this bullet first gated the
  name too, which put "Colonist · Not yet met" beside a prompt that named the same person.)
- Droids: "Unresolved contact" until Threat Analysis is online; then kind, level, tier and state; the weak point only
  after that kind has been scanned.
- Salvage and caches: a return only with Tactical Sensor in range; contents only after the cache has been opened.
- Hazards: the existing burn-zone inspect card.
- Range is `LatticeModel.SensorRange`.

World marks are UI Toolkit elements placed with `RuntimePanelUtils.CameraTransformWorldToPanel`, as the nametags are.

## 5. Design system

One source: `design/tokens.json` (palette, type scale, line weights, cut-corner sizes, spacing, glow, motion).
`gen_tokens.py` writes `Tokens.uss` (custom properties on `:root`), `tokens.css` for the HTML target boards and
`AshfallTokens.cs` constants for drawing code. Vector art has one source too: `design/vector/icons.json`,
`wordmark.json` and `chrome.json` hold path data that both the HTML boards and Unity draw (`VectorPath` parses the
same strings and draws with `Painter2D`).

New runtime code lives in `Assets/AthenHill/Scripts/Interface/` (`Design`, `Lattice`, `Anchor`), new style sheets and
data in `Assets/AthenHill/Resources/Interface/`, shaders in `Assets/AthenHill/Shaders/Interface/`, the device in
`Assets/AthenHill/Art/Anchor/`, sounds in `Assets/AthenHill/Audio/Interface/`.

Style sheets are replaced, not layered: `Ocular.uss`, `Anchor.uss`, `Station.uss`, `System.uss` on top of
`Tokens.uss`. The bronze `CityHUD.uss` rules and the green `LatticeTerminal.uss` theme are removed area by area as
each area is rebuilt. A fourth theme stacked on three is what made the earlier attempt unreadable.

Fonts are the open-licence faces chosen in `design/FONTS.md`. An interface scale setting is added (there is none
today); Larger Text stays.

Lessons already paid for: a text element with automatic width inside a flex row can collapse to one glyph per line,
so HUD text gets a fixed or measured width and no wrapping; visibility that tests read stays as inline
`style.display`; `usageHints` can only be set before an element joins a panel.

## 6. Sound

Two sources. The full set is synthesised in code (`audio/build_audio.py`): it is the fallback and it stays the source
for the tiny ticks (hover, rotate, slider), where precision matters more than character. The sounds that carry the
identity (the Anchor raising, projecting, collapsing, its hum, items materialising, inspection, module install; the
Lattice synchronising, level up, scan lock, warnings, objective) are generated with ElevenLabs sound effects in
`audio_elevenlabs/`, with several takes each and a credit ledger. Carl lifted the hold on ElevenLabs on 24 November
2026 ("10k credis in elevenlabs now", "use the full 10k if you need to"). Where both exist under the same name the
game uses the generated one. Lattice sounds are soft and internal; Anchor sounds are a small mechanical transient plus
an airy swell from a source on the left wrist; System sounds are plain.
They are played through `CityAudio` with new cues, follow the interface volume and the QA mute, and nobody has heard
them until Carl has.

## 7. Verification

- **Frames first.** A change to the picture is judged by a native capture beside the concept, at 13:00 and 20:30, in
  first and third person, at 1080p and 720p. Element-tree assertions do not accept a picture.
- Edit Mode tests are updated deliberately where structure changes, and new pure logic gets tests (context states,
  focus scoring, pointer mapping, pose curves, path parsing).
- Real-input native checks cover the inventory through the tilted panel: click, double-click, drag to equip, wheel,
  keyboard.
- Frame time is measured with the Anchor closed and open against the baseline build.

## 8. Work packages and who owns which files

Agents work in parallel only on files they own. Shared files have one owner per phase.

| Package | Owns |
| --- | --- |
| Design kit | `Scripts/Interface/Design/*`, `Resources/Interface/*` (tokens, vector data, fonts), `tools/gen_tokens.py` |
| Anchor rig | `Scripts/Interface/Anchor/*`, `Shaders/Interface/*`, `Scripts/Combat/LatticeWristVisuals.cs`, the overlay hook in `Scripts/Combat/FirstPersonViewModel.cs`, the compose call in `Scripts/FollowCamera.cs`, the Anchor part of `Scripts/NativeQa.cs` |
| Ocular HUD | `UI/CityHUD.uxml` (the `hud` subtree), `Resources/Interface/Ocular.uss`, `Scripts/Interface/Lattice/*`, `Scripts/CityHud.cs`, `Scripts/Combat/CombatHud.cs`, `Scripts/HotbarView.cs`, `Scripts/HudPresentation.cs`, `Scripts/Map/MinimapView.cs`, `Scripts/BurnZones/BurnHud.cs` |
| Anchor shell and inventory | `Scripts/LatticeShell.cs`, `Scripts/PackPanel.cs`, `Scripts/InventoryView.cs`, `Scripts/ItemDetailsView.cs`, `Scripts/CharacterLoadoutPanel.cs`, `Scripts/CharacterPreview.cs`, `Resources/Interface/Anchor.uss` |
| Later: applications | `Scripts/Journal/JournalPanel.cs`, `Scripts/Map/WorldMap*.cs`, `Scripts/Slate/SlatePanel.cs` |
| Later: conversation and stations | the dialogue part of `CityHud.cs`, `MerchantPanel.cs`, `Loot/LootPanel.cs`, `Home/*Panel.cs`, `Crafting/FabricatorPanel.cs`, `Resources/Interface/Station.uss` |
| Later: system | `SettingsPanel.cs`, `UI/StartupMenu.*`, pause, `Resources/Interface/System.uss` |
| Installer | `Editor/AshfallInterfaceInstall20261124.cs` (assets, panel settings, scene objects, verify, rollback) |
| QA | `unity/tools/interface_qa.py`, `unity/tools/capture_interface_native.py`, `unity/tools/check_interface_native.py` |

## 9. Things found on the way that are not this programme's to change silently

- **The player runs no post-processing at all** (found by the rig writer on 25 November 2026 and checked by the
  lead in the files). `Assets/Settings/PC_RPAsset.asset` uses `PC_Renderer.asset`, whose `postProcessData` is
  `{fileID: 0}`, and has been since the asset was added (commit `84c50520c`, 7 September 2026; the mobile renderer
  has one). The installed URP sets `postProcessEnabled = data.postProcessData != null`
  (`UniversalRenderer.cs:318`). So on the PC pipeline there is no tone mapping, bloom, colour grade or
  anti-aliasing of any kind in the Editor or the player, whatever the Settings panel and the volume profiles say,
  and the two notes that used to stand here (TAA switched off by the camera stack; the overlay camera being
  post-processed twice) describe code paths that never run. This is the whole game's look and cost, not this
  programme's to change: it is measured (a build with the data assigned beside one without, the asset restored
  afterwards) and put to Carl. Everything judged in this programme, HUD contrast included, was judged without
  post-processing and would need looking at again if it is switched on.
- The day clock starts paused at 17:00 and only moves when the colonist sleeps, so a HUD clock reads 17:00 until then.
