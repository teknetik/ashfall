# journal-map-assistant: journal, world map, minimap, sensors, Field Slate and Archivist

Mapped 24 Nov 2026 from the worktree `ashfall-interface` (branch `claude/ashfall-interface`, HEAD `bca667dff`).
Read-only: nothing was run. `A` = `unity/AthenHill/Assets/AthenHill`. Every `file:line` is in that tree unless it starts with `art/` or `unity/tools/`.

## 0. Where the brief is wrong or out of date

| Brief or guide says | What the code says |
| --- | --- |
| `QuestConditions.cs` is listed with the Orders files | It is `A/Scripts/QuestConditions.cs`, not in `Scripts/Orders/`. |
| LATTICE = ocular HUD, ANCHOR = wrist device | There is no "Anchor" anywhere in the code. Today the whole personal device is called the Lattice: the dock rail reads "LATTICE OS" (`A/Scripts/LatticeShell.cs:53`), its home app is `CityState.Lattice` titled "Processor" (`A/Scripts/CityHud.cs:423-426`), and the three core implants are `lattice_wrist_processor`, `lattice_neural_link`, `lattice_ocular_display` (`A/Resources/CharacterCatalog.asset:695-720`). A wrist-raise presentation already exists (`LatticeWristVisuals`, hooked at `A/Scripts/CityHud.cs:118-119, 430-434`). Renaming the wrist half to Anchor touches player-facing strings, save field names (`lattice`), stat ids (`latticeCapacity`, `latticeSignalRange`) and discovery ids; the ids must stay. |
| AGENTS.md: the Field Slate has 128 pages | `A/Resources/Slate/index.json` lists 135 pages (73 parts, 41 schematics, 9 places, 7 records, 4 guides, 1 index). |
| "World and local maps" as two things | One sheet, two zoom ranges. The "local map" is the minimap instrument, which uses the same renderer and survey textures. |
| "Waypoints", "travel routes", "known hazards", "resource locations" on the map | None of these exists on the full map. See section 2.6. |
| "Three-dimensional terrain" | No height data ships in the player. See section 7. |

## 1. Journal

### 1.1 Files

| File | Lines | Role |
| --- | --- | --- |
| `A/Scripts/Journal/QuestJournal.cs` | 319 | Model. MonoBehaviour on the `GameSession` object. Rebuilds the mission list from live story state. |
| `A/Scripts/Journal/JournalPanel.cs` | 187 | The J window, built in code into the UXML host `journal-panel`. |
| `A/Scripts/Journal/FreightFieldNotes.cs` | 66 | Evidence entries for the Ward Notes tab, the stamp answer, and the Continue summary line. Pure. |
| `A/Scripts/Journal/FreightSketch.cs` | 58 | A `VisualElement` that draws the scavenger's sketch with `Painter2D`. |

### 1.2 Data model

- `MissionStatus { Active, Complete }` (`QuestJournal.cs:7`).
- `MissionStep { text, done, current }` (`:8`).
- `Mission` (`:10-21`): `id, title, giver, area, summary, objective, reward, targetLabel`, `status`, `steps`, `Transform target` (where the marker points, may be null), `FeralDroid droid` (a tracked machine), `StepsDone`, `Active`.
- `JournalState { string tracked; bool chosen; }` (`:24`). This is the only journal data in a save. Missions are never saved; they are rebuilt.
- Mission ids are constants (`:33`): `arrival`, `primer`, `home`, prefix `order:` + field order id, prefix `errand:` + errand id. Two more come from `FreightInvestigation`: `freight` and `freight:second` (`A/Scripts/Berms/FreightInvestigation.cs:10`).

### 1.3 How the list is built

`Rebuild()` (`QuestJournal.cs:89-112`) clears the list and adds, in this order: `Arrival()` (`:130`), `Primer()` (`:156`), `Orders()` (`:198`), `Errands()` (`:176`), `Home()` (`:295`), then `FreightInvestigation.BuildMission` and `BuildFollowupMission` (`:95-98`).

| Mission | Source of truth | Target logic |
| --- | --- | --- |
| Arrival in Ward | `GameSession` fields `visitedHill`, `Spoken`, `boughtFlask`, `soldScrap`, `linked`, `Objective` (`A/Scripts/GameSession.cs:79-80`) | hill point, then the nearest unspoken city-visit NPC, then Mira, then the Lattice Jack (`:141-152`) |
| Warden's Primer | `BermsTutorial.Step`, `.Objective`, `.GuidanceTarget`, `.GuidanceLabel` | `:171` |
| Field orders | `FieldOrders` and `FieldOrderProgress` (section 1.6) | `orders.GuidanceTarget/Label/Droid` (`:282`); the parallel Foreman hunt follows the live leader or its wreck cache (`:274-281`) |
| Side errands | `progress.AllErrands`, `ErrandStage`, `ErrandObjective` | `orders.GuidancePoint(progress.ErrandGuidanceKey(e), out label)` (`:193`) |
| A Roof in Ward | flags `WardHome.LeasedFlag/StoredFlag/AskedFlag`, `home.leasePrice` | Linn, then `home.lockerPoint` (`:311-315`) |
| Freight missions | story flags | built in `FreightInvestigation.cs:116-150` |

Rules an implementer must keep:

- Rebuild runs when dirty and at least once a second, because targets move (`:62-74`). Dirty is set by `session.Changed`, `orders.Changed`, `orders.ErrandsChanged`, `tutorial.Changed` (`:56-58`).
- `Changed` and the "new mission" notices are raised from `Update()`, never from inside a getter (`:63-74`). The HUD reads `Tracked` while it refreshes and must not be re-entered.
- `Changed` fires only when the signature changes: tracked id plus every mission's id, status, objective, target label and step flags (`:110-111`). Distance changes do not fire it.
- Auto-tracking priority (`AutoTrack`, `:114-124`): freight missions, the Foreman order while it is a parallel hunt, any `order:` mission, the primer once past Approach, home, arrival, any other active one.
- A player-chosen mission stays tracked until it completes; then tracking follows again (`:100-105`).
- `Track(id)` (`:76-82`) returns false for an unknown or completed mission, raises `Changed` at once and posts the notice "Tracking {title}." under speaker "Journal".
- New-mission notice text: "New in your journal: {title} · {giver}. Press J to read it." (`:107`). It names the J key in a string and is not sent for `order:` missions (Ossa's radio line covers those).

### 1.4 The tracked-mission API the HUD reads

All through `session.Journal` (`A/Scripts/GameSession.cs:22`, created in `Awake` at `:28`).

| Member | Line | Meaning |
| --- | --- | --- |
| `Mission Tracked` | `QuestJournal.cs:47` | The tracked mission object (rebuilds if dirty). Null when nothing is active. |
| `string TrackedId` | `:44` | Id only, no rebuild. |
| `bool TrackedChosen` | `:46` | The player pinned it. |
| `IReadOnlyList<Mission> Missions` | `:41` | All missions, active and complete. |
| `Mission Find(string id)` | `:48` | |
| `bool Track(string id)` | `:76` | |
| `event Action Changed` | `:42` | Signature changed, or Track was called. |
| `Capture()` / `Restore(JournalState)` | `:83`, `:86` | Save. Restore also silences "new mission" notices for what is already active. |

Readers today:

| Reader | Where | What it shows |
| --- | --- | --- |
| Field Notes box | `A/Scripts/CityHud.cs:306-319` | `objective-title` = title in capitals; `objective` = `m.objective`, else the current step's text, else "No mission tracked. Press J to open your journal."; `progress` = "{done} / {steps} · J journal"; up to 8 `progress-mark` elements. |
| Compass tracked marker | `A/Scripts/Combat/CombatHud.cs:253-278` | A diamond on `compass-track` at the bearing of `tracked.target`, clamped to ±88° with `edge-left`/`edge-right` classes; a label "{targetLabel or TITLE} · {n} m" when within 10° or 6 m. |
| In-world guidance label | `A/Scripts/Combat/CombatHud.cs:405-446` | A 170 px label at the target (+1.8 m) within `guidanceRange` 60 m when on screen; pinned to the screen edge with an arrow glyph within `edgeGuidanceRange` 400 m when off screen. Hidden when the tracked droid's own health bar is up. Moves out of the way of nametags and of the minimap (`AvoidMinimap`, `:447-457`). |
| World map and minimap marker | `A/Scripts/Map/WorldMap.cs:188-196` | A point, or an area when the target is a machine (section 2.5). |
| Save | `A/Scripts/Save/WardSaveGame.cs:76, 81, 118, 167` | Autosave is marked dirty when `TrackedId` or `TrackedChosen` changes. |
| QA | `A/Scripts/Home/HomeQa.cs:9-13` | Snapshot key with tracked id, title, objective, target name and label. |

There is no "set a marker anywhere" API. A mission's `target` is always a scene `Transform` chosen by the mission builder.

### 1.5 Panel anatomy (`JournalPanel`)

Host: `<ui:VisualElement name="journal-panel">` inside the shared modal's scroll view (`A/UI/CityHUD.uxml:177`). Constructed at `A/Scripts/CityHud.cs:114`. Shown when `CityState.Journal` (`CityHud.cs:356`); the modal gets `wide-modal` (`:345`), title "Journal", subtitle "Missions · Ward notes", footer "↑↓ · Mission     T · Track     J / Esc · Close" (`:400-404`). `Opened()` is called on the state change (`:449`).

```
journal-panel
├─ journal-tabs
│   ├─ Button journal-tab-missions  "MISSIONS"
│   └─ Button journal-tab-notes     "WARD NOTES"
├─ journal-missions (.journal-columns)
│   ├─ journal-list                 headings ACTIVE / COMPLETED, Button journal-mission-<id> per mission
│   └─ journal-detail
│       ├─ journal-title, journal-meta ("giver · area"), journal-status (ACTIVE / TRACKED / COMPLETE)
│       ├─ BRIEFING   journal-summary
│       ├─ OBJECTIVES journal-steps  (.journal-step.done / .current)
│       ├─ NOW        journal-now    objective + "{label} · {n} m · on your compass[ once tracked]"
│       ├─ REWARD     journal-reward
│       ├─ Button journal-track
│       └─ journal-empty
└─ ScrollView journal-notes
    ├─ freight-sketch (FreightSketch)          shown with flag FreightInvestigation.Notebook
    ├─ Button journal-freight-stamp            "Lattice · Where have I seen this stamp?", shown with flag Sketch
    ├─ journal-freight-answer
    └─ journal-notes-text                      FreightFieldNotes.Entries(flags) + session.catalog.notes
```

- Built at `JournalPanel.cs:21-53`. Row construction `:142-155`. Detail `:156-185`. Notes page `:110-121`.
- Keys: `T` on the panel tracks the selected mission (`:51`, a trickle-down `KeyDownEvent`, not an input action). Arrow navigation is hand-written (`:54-89`): Left/Right between tabs, Down from a tab into the list, Up/Down through rows, Right from a row to Track, Left back. Double-click on a row tracks (`:153`). Focusing a row selects it (`:151`).
- `Opened()` selects and focuses the tracked mission (`:93-100`).
- The list is rebuilt only when its signature changes (ids, status, title, tracked id) and keeps focus (`:124-138`).
- Track button text: "Track this mission · T", "Keep tracking this mission · T" (auto-tracked), "Tracking this mission" (pinned, disabled) (`:181-184`).
- Public surface used by tests and QA: `Selected`, `NotesShown`, `Opened()`, `ShowNotes(bool)`, `Select(id)`, `Track()`, `Refresh()` (`:19-20, 93-105`).
- Styles: `A/UI/CityHUD.uss:747-787`.
- Story text refers to this structure: "compare the sketch (J → Ward Notes)" (`A/Scripts/Berms/FreightInvestigation.cs:122`). The Ward Notes page, the sketch and the stamp question are gameplay content, not decoration.

`FreightFieldNotes` (`FreightFieldNotes.cs`): `Entries(flags)` (`:27`), `StampAnswer(flags)` (`:30-36`), `IsDiscovery(flag)` (`:38`, used by `GameSession.cs:108` to record `lastDiscovery`), `Resume(save, fallback)` (`:40-62`, the Continue summary on the start screen).

### 1.6 Field orders: what the HUD and journal read

`FieldOrders` (`A/Scripts/Orders/FieldOrders.cs`), a component beside `GameSession`:

| Member | Line | Read by |
| --- | --- | --- |
| `Ready` | `:26` | journal `:178, 200` |
| `Progress` (`FieldOrderProgress`) | `:25` | journal, dialogue conditions |
| `Objective` (string, may contain newlines and a `<color>` tag) | `:31`, set in `Refresh()` `:327` | journal `:213`, so Field Notes through `Mission.objective` |
| `Heading` ("FIELD ORDER 2/9 · TITLE") | `:32`, `:329` | Nothing reads it. Available for the HUD. |
| `Stage` (`OrderStage`) | `:33` | journal `:214` |
| `GuidanceTarget`, `GuidanceLabel`, `GuidanceDroid` | `:34-37`, resolved at `:358-374` | journal `:282` |
| `GuidancePoint(key, out label)` | `:181-186` | journal `:193, 278` |
| `FreightHunt`, `EncounterFor(order)` | `:236-241` | journal `:118, 208, 276` |
| `Changed`, `ErrandsChanged` | `:30`, `:176` | journal `:57` |
| `tutorial` | `:18` | journal `:54`, map `WorldMap.cs:45` |

`FieldOrderProgress` (`A/Scripts/Orders/FieldOrderProgress.cs`), pure state machine:

- `OrderStage` enum (`:14`): `NotStarted, Gather, Fabricate, Fit, TestFire, Hunt, Craft, FreePlay, Report, Identify, Prove, Repair, Pickup, Deliver`. Values are appended, never reordered (comment `:7-8`).
- Read by the journal: `Index`, `Started`, `Data`, `Current`, `Completed(id)`, `Reported(id)`, `PickedUp(id)`, `AllErrands`, `ErrandStage(e)`, `ErrandObjective(e, model)`, `ErrandGuidanceKey(e)`, `RecipeFor(model, o)`, static `Fill(template, ...)`.
- `Objective(model, pack)` (`:307-337`) builds the Field Notes text from `FieldOrderSet` templates. An ingredient already in hand is wrapped in `<color=#8C877A>…</color>` (`InputLine`, `:347`). Any label that shows the objective needs rich text on.
- `NotesLine(text)` (`:340-345`) cuts a briefing to its first sentence for Field Notes (Carl, 24 Nov 2026: "a list of things to collect and very limited info"). The journal keeps the whole briefing as `summary`.
- Save: `FieldOrderState` (`:412`).

`FieldOrderSet` (`A/Scripts/Orders/FieldOrderSet.cs`): the data asset. The journal reads `orders[]`, `errands[]`, and the step formats `benchStepFormat`, `proveStepFormat`, `BenchStepFormatFor(stationId)` (`:118, 142, 155`). Objective templates are at `:113-127, 152-154`. Per-order fields the journal shows: `title, speaker, brief, pickupBrief, reportTo, pickupFrom, targetItemId, goal, requireTestFire, testFireStep, testFireRadius, identifyBrief, reportFirst, rewardCredits, rewardItems, rewardRecipes`.

### 1.7 `QuestConditions.cs` (`A/Scripts/QuestConditions.cs`)

Dialogue only; the journal and HUD do not call it.

- `IQuestState` (`:7-35`), implemented by `GameSession` (`A/Scripts/GameSession.cs:89-104`).
- `QuestConditions.Evaluate(expression, state)` (`:53-63`): comma-separated terms, `!` negates. Keys (`:52`): `primer, pistol, order, stage, reported, freeplay, flag, carry, recipe, bench, handmade, errand`.
- `QuestConditions.Problems(expression)` (`:98-109`) is used by tests to validate data (`A/Tests/Editor/HomeJournalHotbarTests.cs:181`).
- `DialogueFlow.StartNode` and `DialogueFlow.Choices(node, state, max)` (`:112-127`); the HUD has one button per choice and `GameSession.MaxChoices` is 4 (`A/Scripts/GameSession.cs:82-84`).

## 2. World map

### 2.1 Files

| File | Role |
| --- | --- |
| `A/Scripts/Map/WorldMap.cs` | Live state on the session object: places, discovery, respawn, knock-down, tracked marker, save. Owns `LatticeSensors`. Ticks the panel and the minimap. |
| `A/Scripts/Map/WorldMapData.cs` | `MapState` (save), `MapPlace`, `MapPlaceKind`, `WorldMapDiscovery` (pure), `WorldMapSchematic` (hard-coded vector data). |
| `A/Scripts/Map/WorldMapMath.cs` | `MapView` (the coordinate transform), `MapMarker`, `WorldMapMath` (bounds, label declutter, scale bar, slug, tracked marker rule, wheel zoom). Pure. |
| `A/Scripts/Map/WorldMapRenderer.cs` | The painter, shared by the full map and the minimap (`compact`). |
| `A/Scripts/Map/WorldMapPanel.cs` | The M window. Owns the `MinimapView`. |
| `A/Scripts/Map/WorldMapSurvey.cs` | ScriptableObject holding the survey pictures and scene anchors. |
| `A/Scripts/Map/WorldMapQa.cs` | QA snapshot key `map`, commands `mapOpen`, `mapDiscover` (`A/Scripts/NativeQa.cs:129`). |
| `A/Resources/WorldMap/WorldMapSurvey.asset` | Two layers, nine anchors. |
| `A/Resources/WorldMap/WorldMap.uss` | Styles for the map window, the minimap, `#lattice-signal-diagnostic` and `.lattice-threat`. |
| `A/Art/WorldMap/WorldMap_berms.png`, `WorldMap_city.png`, `WorldMapSurvey.json` | The survey pictures and their record. |
| `A/Editor/WorldMapInstall20261119.cs` | Editor installer: `anchors`, `survey` (needs graphics), `verify`, `rollback`. |

### 2.2 How the picture is produced

It is UI Toolkit only. No mesh, no camera and no render texture exist at runtime. `WorldMapRenderer` stacks five absolutely positioned layers inside the viewport (`WorldMapRenderer.cs:28-41`):

| Layer (full / compact name) | How it draws | Content |
| --- | --- | --- |
| `map-canvas` / `minimap-canvas` | container | In compact mode it is a square the size of the viewport diagonal and is rotated with `style.rotate` for heading-up (`:82-97`). |
| `map-schematic` | `generateVisualContent` → `DrawFallback` (`:136-142`) | The vector schematic. Drawn only when no survey layer covers the whole sheet (`hasOverview`, `:70-71`, `:138`). With the shipped survey it never draws. |
| `map-survey` | one child `VisualElement` per survey layer with `backgroundImage` and a tint `#b4cfaa` (`:59-69`); positioned by `left/top/width/height` from `MapView.WorldRectToPanel` (`:99-108`) | The orthographic survey pictures, stretched. |
| `map-ink` | `DrawBase` (`:145-152`) | The Warden trails as dashed bronze lines, over the survey. |
| `map-marks` | `DrawMarks` (`:193-247`) | Place marks, respawn ring, knock-down cross, tracked marker, player arrow, sensors (compact only). |

Labels are real `Label` elements in a sixth layer `map-labels` added by the panel (`WorldMapPanel.cs:52`, placed in `PlaceLabels`, `:212-247`).

Survey pictures (`A/Resources/WorldMap/WorldMapSurvey.asset`):

| Layer | World rectangle (x, z) | Pixels | px/m | Order |
| --- | --- | --- | --- | --- |
| `berms` | x −600…80, z −260…240 | 2720 × 2000 | 4 | 0 |
| `city` | x −64…64, z −48…48 | 2048 × 1536 | 16 | 1 (on top) |

- Rendered by `WorldMapInstall20261119.Survey()` (`A/Editor/WorldMapInstall20261119.cs:120-168`): an orthographic camera at y 800 looking straight down, north at the top (`:171-208`), rendered at twice the size and halved, fog and post-processing off, LOD bias 40, sun at elevation 55° bearing 135° with soft shadows (`SurveyLighting`, `:212-244`). Layers excluded: 5, 9, 10 (`:183`).
- Import: BC7, max 4096, mipmaps, trilinear, clamp, not readable (`:143-151`).
- The asset's `renderedUtc` is `2026-11-19T14:39:37Z`. Everything built after that is missing from the picture: Berms variety (20 Nov), Berms density (21 Nov), burn zones, cables, the wash crane, sandbag rework and the armoury (22 Nov), opening-pacing camp (23 Nov). AGENTS.md records this as open ("needs `WorldMapInstall20261119 --steps survey` (graphics)"). The sheet's bottom-right label shows the date: "SURVEY · 2026-11-19" (`WorldMapPanel.cs:116`).
- The survey step needs a graphics Editor run, which the machine rules restrict (one Unity job, about six cameras, not while Carl plays).

The schematic fallback (`WorldMapSchematic`, `WorldMapData.cs:85-171`) is hand-entered data: `Walls` (`:91-96`), `Gates` (`:98`), `Blocks` (26 building footprints, `:100-113`), `HillCentre`/`HillRadius` (`:115-116`), `Conduit` (`:118`), `Bowl` (26-point polygon of the mountain foot, `:121-127`), `OldBerms` rect (`:129`), `Trails` (5 polylines, `:131-138`). `DrawSchematic` (`WorldMapRenderer.cs:153-191`) draws fake "contour-like rings" by shrinking the bowl polygon to 86, 72, 58 and 44 % (`:157-160`). They are decoration, not elevation.

Palette is hard-coded in C# as `Color32` constants (`WorldMapRenderer.cs:11-14`) and again in `WorldMap.uss`.

### 2.3 Coordinate system

`MapView` (`WorldMapMath.cs:11-47`): `centre` (world x, z in metres), `scale` (panel pixels per metre), `size` (viewport pixels).

- North-up. World +X is right, world +Z is up. `WorldToPanel(w) = (size.x/2 + (w.x − centre.x)·scale, size.y/2 − (w.y − centre.y)·scale)` (`:18`). Height is ignored (`:19`).
- `PanelToWorld` (`:20`), `WorldRectToPanel` (`:22-26`), `Pan` (`:28`), `ZoomAt` (`:30-38`), `Clamp` (`:40`), `FitScale` (`:42-46`).
- `WorldMapMath.DefaultBounds = Rect.MinMaxRect(−600, −260, 80, 240)` (`:63`), the whole sheet. `CityBounds = (−60, −45, 60, 45)` (`:65`). `MaxScale = 14` (`:67`). `CityLabelScale = 3.2` (`:69`): below it the city's shop names give way to one "WARD" label.
- Opening scale: 6 px/m in the city, 1.3 in the Berms, centred on the player (`WorldMapPanel.cs:125-133`). `MinScale` fits the whole sheet, capped at 2 (`:136`).
- Player heading for the arrow is the follow camera's yaw (`WorldMapRenderer.CameraHeading`, `:128-132`), the same heading the compass uses. `HeadingToPanel` (`WorldMapMath.cs:157-161`), `RotatePanel` (`:99-104`), `Cardinal` (`:105-108`).
- Texture mapping: `u = (x − xMin)/width, v = (z − zMin)/height`, row 0 is the south edge (`WorldMapSurvey.cs:5-9`; installer record `WorldMapInstall20261119.cs:160`).
- Gate naming: `city:barred_gates` is the +X spawn arches and reads "East Gate"; `berms:west_gate` is the −X portal (`WorldMapData.cs:162, 167`; test `A/Tests/Editor/WorldMapTests.cs:160-169`).

### 2.4 Places and discovery

`MapPlace { id, name, kind, position, radius, anchor }` (`WorldMapData.cs:14-26`). `Position` follows `anchor` when one is set. `MapPlaceKind { Gate, Landmark, Shop, Service, Home, BermsPlace, Site, Waystation }` (`:11`).

`WorldMap.Places` is rebuilt when the counts of compass points, waystations or terminals change (`WorldMap.cs:88-139`):

| Source | Id | Kind | Shown when |
| --- | --- | --- | --- |
| `WorldMapSchematic.CityPlaces()` (19 places, `WorldMapData.cs:142-163`), positions replaced by the survey asset's anchors (`WorldMap.cs:101-107`); hill and Lattice Jack follow live points (`:108-111`) | `city:*` | Landmark, Shop, Service, Gate | always |
| The home | `city:home` (`WorldMap.cs:140`), anchored to the bunk (`HomeAnchor`, `:143-149`) | Home | flag `WardHome.LeasedFlag` (`:156`) |
| `WorldMapSchematic.BermsPlaces()` (`WorldMapData.cs:165-170`) | `berms:west_gate`, `berms:warden_post`, `berms:range` | Gate, BermsPlace | always |
| `BermsCompassPoint.All` of kind Site (`WorldMap.cs:115-124`) | `site:` + `WorldMapMath.Slug(displayName)` | Site, radius `siteRadius` 55 m | discovered |
| `WardenWaystation.All` (`:125-130`) | the station's `Flag` ("waystation:ID", also its story flag) | Waystation | discovered or `Found` |
| `LatticeTerminal.All` with a `MapId` (`:131-136`) | `lattice:<terminalId>` (`WorldMapData.cs:32-33`) | Waystation | `Unlocked` or discovered |
| The primer depot (`:137-138`) | `site:machine_depot` | Site | discovered |

Discovery:

- Every frame in `CityState.Play`, `WorldMapDiscovery.Visit` marks sites within their radius on the ground plane (`WorldMap.cs:57-69`, `WorldMapData.cs:43-55`, `WorldMapMath.WithinRadius` `:126-130`).
- The depot is held back until the primer reaches its Depot step (`PrimerAllows`, `WorldMapData.cs:59`).
- A discovery posts "{names} marked on your map · M" under speaker "Map" (`WorldMap.cs:72-74`; waystations announce themselves) and raises `WorldMap.Changed` (`:33`, the autosave hook).
- Other writers: `SurveyCairn.Use()` marks sites in its radius (`A/Scripts/Berms/SurveyCairn.cs:100-120`); `WorldMap.Discover(id)` for QA (`WorldMap.cs:168-173`).
- A site id is derived from the scene object's display name. Renaming a `BermsCompassPoint` changes its id and orphans the saved discovery.
- `Cleared(place)` (`WorldMap.cs:165`) dims a site whose encounter is cleared.

Save: `MapState { string[] discovered; bool downed; float downedX, downedZ; }` (`WorldMapData.cs:9`), additive to save version 4 (`A/Scripts/Save/WardSaveData.cs:17, 37`). `Capture()` and `Restore(state)` at `WorldMap.cs:199-210`. Older saves load with what progress implies: every `waystation:` flag, the depot once the primer is complete, and unlocked terminals (`WorldMapData.cs:34-37, 62-66`). `Restore` also clears the sensors.

### 2.5 Markers drawn (`DrawMarks`, `WorldMapRenderer.cs:193-247`)

| Mark | Drawn as | Full map | Minimap |
| --- | --- | --- | --- |
| Site | amber diamond, 45 % alpha when cleared (`:204`) | yes | yes |
| Waystation or Lattice terminal | green diamond (`:205`) | yes | yes |
| Gate | ivory diamond (`:206`) | yes | yes |
| Berms place | bronze diamond (`:207`) | yes | yes |
| Home | a bed icon on a dark disc (`Bed`, `:312-321`) | yes | small ivory square (`:208`) |
| City shop, service, landmark | diamond, only at city zoom (`:209`) | at scale ≥ 3.2 | always |
| Respawn | green ring radius 14 px at `map.RespawnStation` or `map.GatePost` (`:213-217`) | yes | no |
| Last knock-down | red cross at `map.LastDowned` (`:218`) | yes | no |
| Tracked mission, fixed target | green ring and diamond (`:228`) | yes | yes |
| Tracked mission, machine target | dashed green circle of 35 m with a faint fill (`:227`) | yes | yes |
| Tracked mission off the sheet | green edge arrow (`:230`, `EdgeArrow` `:342-351`) | yes | yes |
| Player | ivory arrow along the camera heading (`:233-246`); off-sheet edge arrow | yes | yes, plus a faint view cone (`:237-241`) |
| Sensor contacts | `DrawSensors` (`:254-280`) | no | yes (section 4) |

The tracked marker rule is `WorldMapMath.TrackedMarker` (`WorldMapMath.cs:135-145`), called by `WorldMap.Tracked(out mission)` (`WorldMap.cs:188-196`). A machine target is never drawn at its live position: it snaps to the nearest known site within 120 m, else to a 25 m grid, and is shown as an area. This is a deliberate rule ("a navigator's sheet, not a radar") and is tested (`A/Tests/Editor/WorldMapTests.cs:136-147`).

Respawn: `WorldMap.RespawnStation` (`WorldMap.cs:177-185`) = the nearest found waystation, else null and the gate post (`GatePost`, `:186`). Knock-down: `PlayerCombat.Downed` fires after the player was already moved, so the spot is the position recorded at the end of the previous frame (`:49-51, 80-83`).

### 2.6 What does not exist

| Brief item | State |
| --- | --- |
| Player-set waypoint | None. No click-to-mark, no custom pin, no destination API. A click drags the sheet; a double-click zooms ×2 (`WorldMapPanel.cs:65`). The only destination is the journal's tracked mission. Choosing a place in the PLACES list only centres the sheet and makes its label win a declutter clash (`:297`). |
| Travel routes | Only the five static Warden trail polylines (`WorldMapData.cs:131-138`). No pathfinding, no route to the target, no nav mesh use. |
| Known hazards | Not on the full map. Burn zones appear only on the minimap, as live sensor returns at tier 2 (`LatticeSensors.cs:94-100`). Weather fronts are not drawn anywhere. |
| Resource locations | Not on the full map. Non-empty salvage caches appear on the minimap at tier 2 (`LatticeSensors.cs:101-107`). |
| Settlement layout | The city survey picture (16 px/m) and the unused schematic blocks. |
| Fast travel from the map | None here. Lattice Jack and terminal travel live in `GameSession` (`A/Scripts/GameSession.cs:502-564`). |
| "Anchor tells the Lattice where to navigate" | Already true in data terms: the map, the compass and the in-world label all read `session.Journal.Tracked`. A player waypoint would be a new piece of state; nothing reads one today. |

### 2.7 Panel anatomy and input (`WorldMapPanel`)

The panel is inserted into the shared modal right after `modal-scroll` (`WorldMapPanel.cs:42-44`). While open it hides `modal-scroll`, adds class `map-modal` to `#modal` and overwrites `modal-title`, `modal-subtitle` and `modal-footer-right` (`:96-110`). `CityHud.Refresh` re-shows `modal-scroll` on every refresh (`A/Scripts/CityHud.cs:360`) before `worldMap.Refresh()` hides it again (`:405`); the two calls depend on that order.

```
map-panel
├─ map-viewport (focusable, class no-window-drag)
│   ├─ map-canvas → map-schematic, map-survey (map-survey-berms, map-survey-city), map-ink, map-marks
│   ├─ map-labels      Label map-label-<placeId> (class = kind), region labels WARD / OUTER BERMS
│   ├─ map-scale       bar + text ("50 m")
│   ├─ map-north       "N"
│   └─ map-source      "SURVEY · <date>" or "SCHEMATIC"
└─ map-side
    ├─ YOU ARE         map-where   "{region} · {n} m from {nearest place}"
    ├─ Button map-centre "Centre on me · C", Button map-whole "Whole sheet · F"
    ├─ TRACKED         map-tracked-title, map-tracked, Button map-centre-tracked "Show on the sheet · T"
    ├─ IF YOU GO DOWN  map-respawn
    └─ PLACES          ScrollView map-places-scroll, Button map-place-<placeId>, groups WARD / OUTER BERMS
```

- Input is polled from `Keyboard.current` in `Tick` (`:174-199`), called by `WorldMap.Update` while `CityState.Map` (`WorldMap.cs:78`): arrows or WASD pan when the sheet (or nothing) has focus, Shift pans faster, `=`/`-` and numpad zoom, `C` centre on player, `T` centre on tracked, `F` whole sheet. These are not input actions.
- Pointer: left-drag pans with pointer capture (`:153-167`), wheel zooms about the pointer (`:168-172`, `WheelZoomFactor`).
- Label declutter: `WorldMapMath.Declutter` with `LabelPriority` and an estimated label size (`WorldMapMath.cs:74-87`; used at `WorldMapPanel.cs:216-226`).
- While open the marks layer repaints every frame (`RefreshMarks`, `:197`); the side column refreshes every 0.25 s (`:198, 263`).
- Public surface for QA: `Shown`, `MinimapShown`, `View`, `SurveyShown`, `Viewport`, `CentreOn`, `CentreOnPlayer`, `CentreOnTracked`, `ShowAll` (`:31-35, 146-149`).
- The native check asserts element names and focus: `map-viewport` focused, `map-label-city:lattice_jack`, `map-label-city:goods_dock`, `map-centre-tracked` (`unity/tools/check_showcase_world_map.py:63-88`).

## 3. Minimap (`MinimapView`, `A/Scripts/Map/MinimapView.cs`)

What it is: a small "SURVEY" instrument in the HUD, built in code, using a second `WorldMapRenderer` in compact mode with its own `MapView`.

- Elements (`:31-46`): `#minimap.lattice-minimap` → `minimap-title` ("SURVEY"), `minimap-viewport` (with the renderer's layers and `minimap-bearing`), `minimap-status`. Added to `root.Q("hud")`.
- Default place and size (`A/Resources/WorldMap/WorldMap.uss:48-72`): bottom-right, `right: 16px; bottom: 75px; width: 218px`, viewport 126 px high, opaque dark panel with a bronze border. Small-window and large-text variants at `:91-102`.
- Shown only when `session.Device.Tier(LatticeCapability.Minimap) > 0`, the state is `Play` and photo mode is off (`:57-58`). Without the Cartography module there is no minimap at all.
- View: centred on the player, scale = viewport width / `Settings.Interface.MinimapWidthMetres` (`:108`). Width is 48, 86 or 144 m from `minimapZoom` 0/1/2 (`A/Scripts/GameSettings.cs:39-41`). North-up or heading-up from `minimapHeadingUp` (`:125`; settings rows `minimap-orientation`, `minimap-zoom` at `A/Scripts/SettingsPanel.cs:81-82`).
- Text: bearing label "N UP" or "{cardinal} UP" (`:127`); status "REMOTE NODE DETECTED", "SENSOR SWEEP" (tier ≥ 2) or "{n} m ACROSS" (`:129`).
- Fade: `MinimapPresentation.Step` (`A/Scripts/HudPresentation.cs:68-85`). In Adaptive mode it stays up for 6 s after navigation activity (moved ≥ 2 m, turned ≥ 14°, tier change, tracked marker change, signal change, being hurt) or while the cursor is freed or a weapon is drawn; Full mode keeps it up. Fade in 0.2 s, out 0.6 s, cut under Reduced Motion (`MinimapView.cs:83-101`).
- Can it be moved: yes. `layout.Add(shell, "minimap", true)` (`:46`) registers it with `HudWindowLayout` with a drag grip. It is draggable only while the cursor is freed (picking mode switches at `:105`); the placement is stored in PlayerPrefs under `AthenHill.HudLayout.v1.minimap` as a 0…1 fraction of the free travel (`A/Scripts/HudWindowLayout.cs:26, 184-196`) and is cleared by the layout reset (`:47-52`). It cannot be resized by the player. The native check drags it and checks it comes back in the same place after the map and after a resize (`unity/tools/check_lattice_navigation.py:144-184, 264-343`).
- Other HUD code knows where it is: `CombatHud.AvoidMinimap` looks up `hud.Q("minimap")` and moves the in-world guidance label off it (`A/Scripts/Combat/CombatHud.cs:447-457`).

Cost:

- `Tick` runs every `LateUpdate` from `WorldMap` (`WorldMap.cs:83`) but redraws at most every 0.10 s (`DrawInterval`, `:9, 110-112`) and re-samples contacts at most every 0.30 s (`ContactInterval`, `:10, 116-124`).
- The tracked marker is re-read every 0.10 s (`:73-80`); for a machine target that allocates a list of site positions (`WorldMap.cs:194`).
- `renderer.Apply` moves the two survey images and repaints the ink and marks layers only when the projection changed, and repaints marks alone when only markers or heading changed (`WorldMapRenderer.cs:98-113`). Heading-up rotates the whole canvas with one `style.rotate` (`:97`), so the survey is not redrawn for a turn.
- The canvas is overdrawn to the viewport diagonal so corners stay covered while rotating (`:82-93`).
- It samples the same two BC7 survey textures as the full map (2720 × 2000 and 2048 × 1536, with mipmaps), stretched by UI Toolkit. No extra camera or render texture.
- Vector marks are tessellated by `Painter2D` on each marks repaint (at most 10 Hz).
- No frame-time measurement of the minimap on its own was found in the scope files.

## 4. `LatticeSensors` (`A/Scripts/Map/LatticeSensors.cs`) and the tiers

The tier comes from installed, enabled and online Lattice modules (`A/Scripts/LatticeModel.cs:62-74`, catalog `A/Resources/LatticeCatalog.asset`). `Tier(Minimap)` also counts a `ThreatAnalysis` module, so the tactical sensor raises the minimap tier (`LatticeModel.cs:69-71`).

| Module | Capability | Tier | NCU | How it is obtained |
| --- | --- | --- | --- | --- |
| `cartography_mk1` Cartography Mk I | `Minimap` | 1 | 2 | chip `cartography_chip_mk1` (asset `:16-27`) |
| `tactical_sensor_mk2` Tactical Sensor Mk II | `ThreatAnalysis` | 2 | 3 | chip `tactical_sensor_chip_mk2`, needs Cartography (`:28-39`) |
| `legacy_signal_mk3` Legacy Signal Mk III | `LegacySignal` | 3 | 2 | no chip; needs discovery `signal:identity_conflict` (`:40-51`) |

Capacity: `latticeCapacity` stat, 6 NCU from the three core implants (wrist 3, head 2, eye 1; `A/Resources/CharacterCatalog.asset:695-720`), +2 from a `lattice_buffer`. Modules go online in priority order while capacity lasts (`LatticeModel.cs:143-157`). Sensor range: `SensorRange = 36 + latticeSignalRange` metres (`LatticeModel.cs:33`); a `lattice_amplifier` adds 24 (`CharacterCatalog.asset:1792-1801`), stat maximum 120.

Exactly what each level gates:

| Condition | Gates | Where |
| --- | --- | --- |
| `Tier(Minimap) == 0` (new game: no modules) | No minimap. The full M map still works with everything in section 2. The dock header reads "DEGRADED" instead of "NOMINAL". | `MinimapView.cs:57-66`; `A/Scripts/LatticeShell.cs:330` |
| `Tier(Minimap) >= 1` | The minimap: survey picture, place marks, tracked marker, player arrow and cone. No live contacts. | `MinimapView.cs:57`, `WorldMapRenderer.cs:198-246` |
| `Tier(Minimap) >= 2` (Tactical Sensor online) | Live contacts on the minimap within `SensorRange`: living droids as rings tinted by threat tier (red danger, grey easy, green normal); burn zones as dashed amber circles of their real radius (range measured to the zone's edge); non-empty salvage caches as amber squares. Status reads "SENSOR SWEEP". | `LatticeSensors.cs:85-108`, `WorldMapRenderer.cs:254-273`, `MinimapView.cs:116-129` |
| `Has(ThreatAnalysis)` | A "LOW / MODERATE / HIGH THREAT" label on each droid's world health bar. | `A/Scripts/Combat/CombatHud.cs:511-518` |
| `Has(LegacySignal)` | A "Signal" contact: for 7.5 s after the identity event it follows the droid that triggered it; afterwards, whenever the already discovered machine depot is within range, a ring-and-diamond at the depot with an edge arrow when off the minimap. Status reads "REMOTE NODE DETECTED". | `LatticeSensors.cs:109-126`, `WorldMapRenderer.cs:274-277`, `MinimapView.cs:81-82, 129` |
| No module at all | The one-time story beat `signal:identity_conflict`: the first time an engaged, living droid is within `SensorRange` in the Berms, the discovery is recorded, a log line "REMOTE NODE DETECTED · LEGACY NETWORK RESPONSE · IDENTITY CONFLICT" is written, and for 7.5 s the HUD shows a three-stage diagnostic line. | `ObserveEncounter`, `LatticeSensors.cs:52-75` (checked every 0.25 s from `WorldMap.cs:59-63`); `Diagnostic`, `:36-43`; shown by `CombatHud.cs:129-130, 222-224` in `#lattice-signal-diagnostic` |

Notes:

- The story beat is deliberately separate from display: fading the minimap or photo mode does not change whether it happens (class comment, `:24-25`), though it does not fire while photo mode is active (`:56`).
- `Sample` runs only from the minimap tick, so contacts exist only while the minimap is visible. The QA snapshot reports `contacts` as null when it is not shown (`WorldMapQa.cs:32-35`).
- Droid positions are shown live on the minimap at tier 2. The full map never shows a droid. Both rules are intended.
- `InRange(player, contact, range, extent)` (`:46-50`) is tested (`A/Tests/Editor/LatticeNavigationTests.cs:49-56`).
- "Discoveries" are a string set on `LatticeModel` (`HasDiscovery`, `Discover`, `LatticeModel.cs:165-170`), saved as `LatticeState.scannedIds` (`:12, 176`). Writers: `npc:<id>` on first talk (`A/Scripts/GameSession.cs:182`), `terminal:<id>` (`A/Scripts/Combat/LatticeTerminal.cs:242`), `scan:<droid kind>` and `scan:north_dunes_wreck` from the Field Scan Ping program (`A/Scripts/Combat/PlayerCombat.cs:566-590`), `signal:identity_conflict` (above). These ids gate Slate records (section 5.2). This set is the existing "what the implants have legitimately detected" store.

## 5. Field Slate and the Archivist

### 5.1 Files

| File | Role |
| --- | --- |
| `A/Scripts/Slate/SlatePanel.cs` | The L window: address bar, page, assistant column; turns parsed HTML into UI Toolkit elements. |
| `A/Scripts/Slate/SlateArchive.cs` | Manifest, page text, gates, search. Pure C# (loader and gate are injected). |
| `A/Scripts/Slate/SlateHtml.cs` | Small forgiving HTML parser (`SlateNode` tree). Pure. |
| `A/Scripts/Slate/SlateAssistant.cs` | Offline answers; optional online answers through the Claude Messages API. |
| `A/Scripts/Slate/LatticeRequirementAdvisor.cs` | Equipment fitting advice. Pure static. |
| `A/Resources/Slate/index.json` | Manifest: `generated`, `home`, `pages[]` of `{path, title, kind, gate, lockedHint, keywords, resource, summary}`. |
| `A/Resources/Slate/pages/*.html` | 135 pages, flat folder, file name = path with `/` → `__` (for example `schematics__bored-alloy-barrel.html`). No images ship. |
| `A/Resources/Slate/Slate.uss` | 56 lines of styles. |

Pages are generated by `art/crafting_depth_20261123/wiki/build_wiki.py` from the game data (not read here). After a catalog or recipe change, `data/apply_data.py` then `build_wiki.py` must be re-run; a test fails otherwise (`A/Tests/Editor/SlateTests.cs:97-115`).

### 5.2 Archive, gates and search

- Addresses: `archive://ward/<path>` (`SlateArchive.Scheme`, `SlateArchive.cs:39`); `Normalise` strips the scheme, a `#fragment`, slashes and `.html` (`:64-73`).
- Page kinds in the manifest: `item` 73, `recipe` 41, `place` 9, `record` 7, `guide` 4, `index` 1.
- Gates in the manifest: none (87 pages), `recipe:<id>` (41), `scan:<id>` (4), `npc:<id>` (1), `signal:<id>` (1), `terminal:<id>` (1).
- `SlatePanel.GateOpen` (`SlatePanel.cs:89-105`) reads the live game: `recipe:` → `CraftingModel.Knows`; `place:` → `WorldMap.Discovered`; `npc:` → `session.Spoken` or the device discovery; `terminal:`, `scan:`, `signal:` → `Device.HasDiscovery(gate)`. Unknown kinds are closed.
- Two visibility levels (`SlateArchive.cs:48-53, 76-87`): a closed `recipe:` or `place:` page is listed and findable by title but shows only "No schematic on file." plus its `lockedHint`. A closed page of any other gate kind is hidden completely: not found by address, not listed, not searched, not given to the assistant. This is tested for five gate kinds (`SlateTests.cs:117-143`).
- `PlainText(page)` (`:97-105`) re-checks the gate before using its cache, so loading another character cannot leak a record (`SlateTests.cs:141-142`).
- Search (`:135-172`): tokenise, drop stop words, light stemming (`:111-131`); title hit 4, keyword hit 2.5, body term frequency; idf weighting; a multi-term match bonus; closed pages ×0.4 and title-only; recipe, place and guide pages ×1.15; the index page is never a result.

### 5.3 How pages render (`SlatePanel`)

Layout: the panel replaces the modal's scroll view the same way the map does (`SlatePanel.cs:45-47, 108-122`), with modal class `slate-modal`, title "Field Slate", subtitle "Ward Archive · schematics, parts and places", footer "Enter · Open / search     Alt ← → · Back / forward     L / Esc · Close".

```
slate-panel
├─ slate-bar: Button ‹, Button ›, Button ⌂, TextField slate-address, Button Go
└─ .slate-columns
    ├─ ScrollView slate-page → .slate-body
    └─ slate-ask: "ASK THE ARCHIVIST", TextField slate-question, Button Ask, Toggle "Online help", status, ScrollView answer → .slate-body
```

- `Render(target, html)` (`:207-212`) parses with `SlateHtml.Parse`, takes `<main>` or `<body>`, and builds one element per block (`Block`, `:214-266`):

| HTML | Becomes |
| --- | --- |
| `h1`–`h4` | `Label` class `slate-h1`…`slate-h4` |
| `p`, `figcaption`, `dt`, `dd` | `Label` class `slate-p`; if it contains links, a wrapping row (`slate-flow`) of one `Label` per word and one `Button.slate-link` per link (`Para`, `:286-300`) |
| `ul`, `ol`, `li` | rows with a bullet or number label; a list item that is only a link becomes a link button (`:225-240`) |
| `table`, `tr`, `td`, `th` | flex rows of labels; `colspan` sets flex-grow (`:241-256`) |
| `a` | `Button.slate-link` calling `Follow(href)` (`:331-336`) |
| `img` | a `VisualElement` whose background is `Resources.Load<Texture2D>("Slate/" + src)`; hidden when missing (`:338-347`) |
| `pre`, `hr` | label, 1 px rule |
| `b/strong`, `i/em`, `code`, `br`, `span.muted/.value/.good/.bad` | rich-text tags inside the label, with hard-coded hex colours (`Runs`, `:302-323`) |
| any `class="x"` | USS class `slate-c-x` on the element (`:273-277`) |
| `script`, `style`, comments | dropped by the parser (`SlateHtml.cs:56, 70-74`) |

- Text is wrapped in `<noparse>` so page text cannot inject rich-text tags (`:296, 327`).
- A paragraph with links costs one element per word. A long "Found at" cell with many links makes hundreds of elements; the page is rebuilt from scratch on every navigation.
- History: `Go`, `Back`, `Forward`, `Submit` (address or search), `Follow` (`:134-153, 349-358`). External `http(s)` links are refused with a status line (`:352-355`). `search?<query>` is a synthetic page (`:175-187`). The index page gets a "Field records" list of open record pages injected before `<h2>Guides</h2>` by string replacement (`:162-168`).
- Keyboard: Enter in the address field submits (`:52`); Enter in the question field asks (`:64`); Alt+Left/Right is back/forward (`:74`).
- Typing guard: `SlatePanel.Typing` is set on text-field focus (`:17, 82-86`) but nothing reads it. The live guard is `CityHud.AppKeyboardBusy`, which blocks the device shortcuts (Tab, J, M, L, F1, Ctrl+arrows) while any `TextField` has focus or a pointer is captured (`A/Scripts/CityHud.cs:274-279`; wired at `:124`; used at `A/Scripts/GameSession.cs:733-734`). Any new text input must sit inside a `TextField` or extend that guard, or typing "m" will open the map.
- Public surface for QA and tests: `Archive`, `Assistant`, `CurrentPath`, `Shown`, `LastAnswer`, `Submit`, `Go`, `Back`, `Forward`, `Ask(q)`, `Follow` (`:26-33`). The native check clicks `slate-question` and `slate-address` (`unity/tools/check_lattice_field_native.py:82-92`).

### 5.4 What the assistant can answer (`SlateAssistant`)

Offline (the default, and the only mode in a release build), `AskOffline(question)` (`SlateAssistant.cs:43-75`):

1. If the fitting advisor returns text (section 5.5), that text is the whole answer.
2. Otherwise it searches the archive (top 5). No hits: "The archive has nothing on that. Try the name of a part, a mod or a place…".
3. If the best hit shares its title with a schematic page, the schematic answers instead (`:59-61`).
4. A sealed best page gives "{title}: no schematic on file. {lockedHint}". An open one gives its manifest `summary` (or the search snippet).
5. A "See:" line links up to four distinct result pages (`AppendSee`, `:77-83`).

So offline it is a search with a one-paragraph summary. It can say what a schematic needs, where a part is found, which bench makes it and what it sells for, only as far as the generated summaries say so. It does not read the save, the journal, the map, vitals or the tracked mission.

Online (`AskOnline`, `:134-173`): available only when `Application.isEditor || Debug.isDebugBuild` and the environment variable `ATHEN_SLATE_API_KEY` is set (`OnlineAvailable`, `:40`), and the player ticked "Online help" (PlayerPrefs `slate.online`, `SlatePanel.cs:15, 68-70`). `BuildRequest` (`:88-115`) sends the question, up to four matching open pages cut to 4,000 characters each, and the fitting report, to `https://api.anthropic.com/v1/messages` with a system prompt that confines the answer to that material and forbids explaining Tir's isolation. Model from `ATHEN_SLATE_MODEL`, default `claude-opus-5-5` (`:19-20`). Any failure falls back to the offline answer (`:157-161`). A sealed or hidden page never goes out (`SlateTests.cs:81-93, 136`). The key is never stored.

The journal's "Lattice · Where have I seen this stamp?" button (`JournalPanel.cs:47`) is a separate, scripted answer (`FreightFieldNotes.StampAnswer`); it does not use the assistant.

### 5.5 Equipment advice (`LatticeRequirementAdvisor.Answer`, `LatticeRequirementAdvisor.cs:9-70`)

Wired as the assistant's `fittingAdvice` delegate with `session.Character`, `session.Shop` and the crafting model (`SlatePanel.cs:43`).

1. Trigger: the stemmed question must contain one of `equip, fit, wear, wield, requirement` (`:12-13`). Otherwise it returns null and the archive search answers.
2. Known items: what is carried, what is equipped, and the outputs of known schematics (`:14-21`). Nothing else is ever named, so advice cannot disclose undiscovered gear (tested, `SlateTests.cs:145-169`).
3. It matches item names against the question words. No match: "Name a piece of equipment in your pack, loadout or known schematics…". A tie: "Which item? a, b." (`:22-27`).
4. Already fitted: "{name} is fitted in {slot}." (`:30-31`).
5. Otherwise it picks the first empty allowed slot, takes `character.StatsBeforeFit(slot)`, and for each requirement prints "{label} {current} / {minimum}. Need {x} more." or "Met." (`:32-41`).
6. For an unmet requirement it adds how to close the gap: train the skill in Stats (step, cost, points available), raise an attribute, which attribute feeds the skill, and each known item or mod that lists a bonus to that stat with "(in pack)" or "(known schematic)" (`:43-65`).
7. Last line: "Ready to fit from your pack." when `character.CanEquip` passes, else the blocking reason when it is not a requirement (`:67-68`).

It never equips anything. The text mentions the "Stats" screen by name (`:45, 48`).

## 6. Which of these are apps in the current device dock

The dock is `LatticeShell` (`A/Scripts/LatticeShell.cs:11-13`):

| # | `CityState` | Dock label | Key | Scope item |
| --- | --- | --- | --- | --- |
| 1 | `Lattice` | Lattice (modal title "Processor") | F1 (input action `UI/DeviceHome`) | Home app: software modules, hardware link scan, program hotbar binding. Not in this scope. |
| 2 | `Inventory` | Loadout | Tab | Not in this scope. |
| 3 | `Journal` | Journal | J | yes |
| 4 | `Map` | Map | M (input action `UI/Map`) | yes |
| 5 | `Slate` | Assistant | L | yes (the Field Slate browser and the Archivist share this one app) |

Not apps: the minimap (a HUD instrument), `LatticeSensors` (data), the Field Notes box, the compass marker and the in-world guidance label (HUD).

How the dock works today:

- `GameSession.IsPersonalApp` (`A/Scripts/GameSession.cs:716-718`) lists the five states. `SwitchPersonalApp` (`:722-729`) changes state and plays `CitySoundCue.LatticeOpen` only when entering from Play. `TogglePersonalApp` (`:753-757`) closes when the same key is pressed again. `ToggleJournal/ToggleMap/ToggleSlate` (`:758-760`).
- `HandleDeviceShortcut` (`:731-750`): F1 and M come from input actions (`A/Scripts/GameInput.cs:46-47`; bindings `A/Data/Controls.inputactions:700-746`). Tab, J and L are read straight from `Keyboard` (`:742-747`) and are not in the actions asset. Ctrl+Left/Right steps through the dock (`LatticeShell.Adjacent`, `LatticeShell.cs:36-40`). L is ignored while a pack cell has focus (L locks an item there; `LockKeyOwned`, `A/Scripts/CityHud.cs:125-126`).
- A test requires that M is bound to exactly `UI/Map` and nothing else (`A/Tests/Editor/WorldMapTests.cs:171-179`; the installer's verify repeats it).
- Opening a personal app does not pause the game. `Time.timeScale` is 0 only for MainMenu, Paused and Settings (`A/Scripts/GameSession.cs:806`). The player is blocked from moving (`player.Blocked`), gameplay input is off, and the world keeps running: droids, weather, survival meters and the journal's 1 s rebuild.
- All five apps draw inside the one shared `#modal` panel. The shell adds a status rail at the top (`lattice-status`: "LATTICE OS", telemetry "NOMINAL/DEGRADED · WARD/OUTER BERMS · hh:mm · credits", "NCU used / max") and the dock at the bottom (`lattice-dock`, buttons `lattice-app-<state>`), and sets modal classes `lattice-personal` and `lattice-home-modal` (`LatticeShell.cs:50-64, 286-302`).
- The wrist presentation hooks the same transitions: `latticeWrist.BeginCheck()` when a personal app opens from Play, `FinishShellReveal()` when switching between apps, `CancelCheck()` on leaving (`A/Scripts/CityHud.cs:430-434`), and it drives the modal's opacity (`:119`).

## 7. Terrain data for a three-dimensional or contour map

Nothing in the player holds elevation as data. There is no Unity `Terrain` in the scene (the only `TerrainData` assets are in the third-party `Assets/TreesBundleB`). The ground is imported glTF meshes. The map code ignores height everywhere (`WorldMapMath.cs:19`).

What exists:

| Data | Path | Form | Use for a relief map |
| --- | --- | --- | --- |
| Expansion ground, 54 tiles × 2 LODs, window 513 × 513 m from (−572, −256), 132k triangles at LOD0 | `A/Art/BermsExpanse/BermsExpanseGround.glb` (6.6 MB); record `art/berms_expanse_20261002/mesh.json` | glTF mesh in Unity space | Best source for the playable Berms. LOD1 (66k triangles, 0.12 m error) is enough for a hologram. |
| Western mountains around the bowl | `A/Art/BermsExpanse/BasinExpanse.glb` (10 MB) | glTF mesh | Relief backdrop. |
| Basin mountain ring, eight sectors, about 185k triangles, heights −1.8…68 m | `A/Art/Terrain/BasinMountains/BasinMountains.glb`; record `art/basin_mountains_20261001/mesh.json` | glTF mesh | Relief around the city. West of x −220 it is replaced by the expansion. |
| Original Berms ground, x −104…−60, z −54…48 | `A/Art/OuterBerms/BermsGround.asset` (Unity mesh, 4,635 vertices on a 1 m grid) | Mesh asset | Small strip by the West Gate. |
| The same strip as numbers | `art/berms_expanse_20261002/survey.json` (633 KB): every vertex as `[x, y, z, …]` | JSON | The only committed height samples. Readable without Unity. |
| Berms variety relief: berm lines, dunes, crater rims, outcrops | `A/Art/BermsVariety/Meshes/BermsVarietyRelief.glb`; `art/berms_variety_20261120/features.json`, `placements.json` | glTF mesh, JSON | Added on top of the expansion ground; not in the expansion heightfield. |
| Berms region masks, 2048 × 2048 RGBA ×2 | `A/Art/BermsVariety/Ground/BermsVarietySplatA.png`, `BermsVarietySplatB.png` | Texture | Surface type (pans, sand, gravel, tracks, scorch), not height. |
| Heightfield generators | `art/berms_expanse_20261002/expanse_heightfield.py` (2049 × 2049 nodes at 1 m from (−1088, −1024)); `art/basin_mountains_20261001/basin_heightfield.py` (1025 × 1025 at 1 m from −512) | Python | They write `work/heightfield.npz` and `work/hillshade.png`. Those outputs are not in the repository (`find` shows no `.npz`, `.npy` or hillshade image); only `heightfield.json` (parameters and statistics) is. Regenerating means running the generators (the basin one took 35 s by its own record). |
| Bowl outline, playable outline, sites, trails | `art/berms_expanse_20261002/footprint.json`, `sites.json` | JSON | Already copied by hand into `WorldMapSchematic`. |
| City | Flat paving at y ≈ 0 with the hill plinth; no height data beyond the scene | — | The city reads as layout, not relief. |
| Top-down colour pictures | `A/Art/WorldMap/WorldMap_berms.png`, `WorldMap_city.png` | PNG, lit and shadowed | Good as a drape texture; stale since 19 Nov; shadows are baked in. |

The survey step (`A/Editor/WorldMapInstall20261119.cs:171-208`) is the obvious place to add a height output: the same orthographic camera, rectangles and import path could write a depth or world-height picture per layer and record it in `WorldMapSurvey` as another texture. That needs the same graphics Editor run as the colour survey. A height picture rendered there would include buildings, props and relief meshes, which a contour map of the ground does not want; rendering only the ground meshes, or sampling the glb vertices offline, avoids that.

For contour lines without new data, nothing exists: the schematic's rings (`WorldMapRenderer.cs:157-160`) are a shrunk polygon.

## 8. Tests in scope and what they pin

| Test file | Pins |
| --- | --- |
| `A/Tests/Editor/WorldMapTests.cs` | `MapView` transform and round trip (`:14-27`); zoom, pan, clamp, `FitScale` (`:29-42`); scale bar lengths and `MetresText` (`:44-54`); `Slug` (`:56-61`); discovery by radius on the ground plane (`:63-76`); label declutter and the selected place winning (`:78-88`); the depot held back until the primer's Depot step (`:90-107`); old saves load with implied discoveries only (`:109-123`); `MapState` save round trip and `CurrentVersion == 4` (`:125-134`); tracked marker point or area, never a droid (`:136-147`); schematic places inside the sheet with unique ids (`:149-156`); gate names by compass (`:160-169`); M bound to exactly `UI/Map`, unique action ids (`:171-179`). |
| `A/Tests/Editor/LatticeNavigationTests.cs` | Heading-up rotation math (`:12-19`); independent projections for full map and minimap (`:21-34`); `MinimapPresentation` fade values in Adaptive, Full and Reduced Motion (`:36-47`); `LatticeSensors.InRange` (`:49-56`). |
| `A/Tests/Editor/SlateTests.cs` | HTML subset (`:27-40`); address normalising (`:42-47`); locked page shows only its hint (`:49-58`); search ranking (`:60-70`); offline answers (`:72-79`); online request body: model `claude-opus-5-5`, effort low, "never invent" in the system prompt, sealed pages excluded; reply parsing (`:81-93`); the generated archive on disk has more than 50 pages, every link resolves, every recipe has a page (`:97-115`); hidden records cannot reach any reader (`:117-143`); fitting advice wording "Need 13 more", "Train Rifle", "(in pack)", "Ready to fit" and never equipping (`:145-169`); made-goods sale rules and prices (`:171-194`). |
| `A/Tests/Editor/HomeJournalHotbarTests.cs` | Journal list for a new game is exactly `arrival` and `primer`; tracking hand-over rules (`:219-250`); the tracked mission survives a save (`:189-216`); `CityHUD.uxml` contains elements named `journal-panel`, `stash-panel`, `rest-panel`, `objective-title`, `slot1`…`slot10` and the text "Open journal · J"; `CityState` has `Journal`, `Stash`, `Rest` and no `Notes` (`:281-289`). Also input, hotbar, locker, lease (other maps). |
| Also touching scope | `A/Tests/Editor/HudPanelsTests.cs:141-147` builds a `JournalPanel` on `root.Q("journal-panel")` with a null player; `A/Tests/Editor/WorldAtmospherePolishTests.cs:145-156` (declutter null, non-finite markers, wheel zoom); `A/Tests/Editor/FreightInvestigationTests.cs`; `A/Tests/Editor/LatticeModelTests.cs` and `SaveGameTests.cs:350-384` (capabilities, discoveries). |

Native checks that assert element names in scope: `unity/tools/check_showcase_world_map.py`, `check_lattice_navigation.py`, `check_home_journal_native.py` (clicks `journal-mission-home`, `:196`), `check_lattice_field_native.py` (`slate-question`, `slate-address`, `lattice-app-lattice`, `map.navigation.contacts`), `check_lattice_device_native.py`, `check_freight_native.py`.

## What must not break

Saves

1. `JournalState { tracked, chosen }`, `MapState { discovered, downed, downedX, downedZ }` and `LatticeState.scannedIds` field names and meanings. Save version stays 4; new fields are additive.
2. Mission ids (`arrival`, `primer`, `home`, `order:<id>`, `errand:<id>`, `freight`, `freight:second`) and place ids (`city:*`, `berms:*`, `site:<slug of display name>`, `waystation:<id>`, `lattice:<id>`, `city:home`, `city:barred_gates`). A saved tracked id or discovery that no longer matches is silently lost.
3. Old saves without map or journal data must still load with implied discoveries and default tracking.

Gameplay rules hidden in presentation code

4. The journal's rebuild-and-notify loop lives in `QuestJournal.Update`; `Changed` must not be raised from a getter. Auto-tracking priority and "chosen stays until complete" stand.
5. Discovery runs in `WorldMap.Update` in Play, independent of any window. The depot stays hidden until the primer's Depot step.
6. The full map never shows a droid's live position; a machine target is an area. The minimap shows contacts only at tier 2.
7. The identity-conflict beat fires once from `LatticeSensors.ObserveEncounter` whether or not any HUD element is visible, writes its log line, and unlocks Legacy Signal Mk III and the `records/identity` page.
8. Without Cartography there is no minimap; this is progression, and the brief's rule "never make fundamental usability depend on progression" is met because the M map, compass and in-world label work without it. Keep those three ungated.
9. Hidden Slate records must stay unreachable by address, list, search and assistant until their discovery exists; sealed schematics show only their hint. The online request must never carry a closed page or anything from the save.
10. Equipment advice names only carried, equipped or known-schematic items and never equips.
11. Personal apps do not pause the game. If the rebuild changes that, it is a mechanic change to decide openly (the brief asks for an explicit decision).
12. The Ward Notes page (catalog notes, freight evidence entries, the sketch, the stamp question) is story content that a mission step sends the player to ("J → Ward Notes").
13. Field Notes shows `Mission.objective` verbatim: it contains newlines and a `<color=#8C877A>` tag for parts already in hand, and is already cut to one sentence by `NotesLine`.

Input

14. M is bound to exactly `UI/Map`; F1 to `UI/DeviceHome`. Tab, J and L are hard-coded keyboard reads in `GameSession.HandleDeviceShortcut`. The map's C, T, F, WASD, arrows and +/− and the journal's T are polled or handled locally, and T is also rifle ammo cycling (`A/Scripts/Combat/PlayerCombat.cs:426`). `AppKeyboardBusy` must keep covering every text field.
15. Player-facing strings name keys: "Press J to read it", "marked on your map · M", "· J journal", "Pick one in your journal (J)", the modal footers and button labels with "· C", "· F", "· T".

Tests and QA

16. `CityHUD.uxml` must keep elements named `journal-panel` and `objective-title` and the text "Open journal · J" (`HomeJournalHotbarTests.cs:281-289`), unless the test is changed with the rebuild.
17. `JournalPanel` must construct on a bare `journal-panel` element with a null player (`HudPanelsTests.cs:141-147`).
18. Element names used by native checks: `map-viewport` (and it holding focus on open), `map-label-<id>`, `map-centre-tracked`, `modal`, `minimap`, `minimap-title`, `minimap-bearing`, `minimap-orientation`, `minimap-zoom`, `journal-mission-<id>`, `slate-question`, `slate-address`, `lattice-app-<state>`, `lattice-boot-overlay`; QA snapshot keys `map` (`WorldMapQa.State`) and the journal key from `HomeQa`.
19. The minimap's saved placement key `AthenHill.HudLayout.v1.minimap` and its move-and-restore behaviour; `CombatHud.AvoidMinimap` finds the element by the name `minimap`.
20. Pure classes stay pure and keep their signatures: `MapView`, `WorldMapMath`, `WorldMapDiscovery`, `WorldMapSchematic`, `MinimapPresentation`, `LatticeSensors.InRange`, `SlateArchive`, `SlateHtml`, `SlateAssistant.BuildRequest/ParseReply/AskOffline`, `LatticeRequirementAdvisor.Answer`, `FieldOrderProgress`, `QuestConditions`.
21. `Resources` paths loaded by string: `WorldMap/WorldMap` (style), `WorldMap/WorldMapSurvey`, `Slate/Slate`, `Slate/index`, `Slate/pages/<name>`, `LatticeShell`, `LatticeCatalog`. The installer's `verify` checks the first two.

Shared-modal coupling

22. Map, Slate, Journal, Loadout and the Lattice home all live in the one `#modal`; map and slate hide `modal-scroll` and rely on `CityHud.Refresh` re-showing it earlier in the same refresh. Each sets `modal-title`, `modal-subtitle` and `modal-footer-right` itself. Moving one app out of the modal without the others needs that ownership untangled first.
23. `WorldMapPanel` owns the `MinimapView` (`AttachMinimap`, `TickMinimap`, `DisposeMinimap`), and `WorldMap.Panel` is how the session ticks both. Replacing the map window without keeping these three calls kills the minimap.
