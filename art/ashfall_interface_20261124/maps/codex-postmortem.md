# Codex post-mortem: `codex/lattice-interface` (Anchor redesign, 24 Nov 2026)

Read-only review of the parallel Codex attempt that Carl judged "awful". Nothing in its worktree or run folder was changed or run.

**Path prefixes used below**

- `CX/` = `/home/teknetik/.codex/worktrees/lattice-interface/ao2/` (branch `codex/lattice-interface`, HEAD `5ab7f7328`).
- `A/` = `unity/AthenHill/Assets/AthenHill/`.
- `ROOT/` = `/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/` (the new work).
- `RUN/` = `/home/teknetik/.local/state/ward-programme/anchor-redesign-20261124/`.
- Screenshots are named by their path under `RUN/native/`. Resized copies I looked at are in `/tmp/claude-1000/-home-teknetik--claude-spares-spare-x4kTWV/7f733644-b9e0-4be9-8bb2-1b52c0511c54/scratchpad/codex-review/` (36 files; 23 opened).

## 0. Facts about the run

| Fact | Evidence |
| --- | --- |
| The branch's merge base with `main` is `bca667dff`, which is also ROOT's HEAD. `git diff main..HEAD` in CX is exactly what Codex added: 65 files, +3402 −250. | `git merge-base main HEAD`, `git diff --stat` |
| 37 commits, all between 14:15 and 14:50. The first two (14:15, 14:16) carry most of the code. Native checks ran until 15:05, Edit Mode until 15:10. | `git log`, `RUN/progress.log` |
| **The last player build is revision `7b6269fcd` (commit time 14:40, built 14:42 to 14:45).** Nine later commits were never built or seen in a frame: `06983a02e`, `2a9ec17ec`, `c29a2c750` (merge of main), `ab8116187`, `24d4f84b4`, `1a56c2c3d`, `bf5ce3e4a`, `b3200845d`, `5ab7f7328`. | `RUN/build/build-refine02.revision`, `RUN/build/*.log` timestamps |
| So every screenshot shows the tree *before* the prompt-wrap fix and the log-hiding fix. HEAD may look slightly better than the pictures, but nobody has seen HEAD run. | commit times vs screenshot times |
| Edit Mode on HEAD source: 849 of 849 passed (15:10). | `RUN/editmode/editmode-refine02.summary` |
| Native result at the end: 7 of 16 runs passed. | `RUN/progress.log` (table in section 4) |
| Codex did **not** start from nothing. `main` already had the personal-app shell (`LatticeShell`, `GameSession.IsPersonalApp`, F1/Tab/J/M/L, Ctrl+arrows), the wrist model `A/Resources/Lattice/WristProcessor.glb` (99.7 KB), a 0.65 s "wrist check" gesture (`LatticeWristVisuals`) and the first-boot overlay. Codex restyled and extended these. | `ROOT/A/Scripts/LatticeShell.cs:11-14`, `ROOT/A/Scripts/Combat/LatticeWristVisuals.cs:14`, `ROOT/A/Scripts/GameSession.cs:716` |

## 1. Its approach

### 1.1 The Anchor panel: the old modal with a painted outline

The Anchor "projection" is the existing UI Toolkit `#modal` element in screen space. There is no world-space surface, no render texture, no perspective and no shader.

| Piece | What it is | Where |
| --- | --- | --- |
| Surface | `AnchorProjectionSurface`, a `VisualElement` inserted as child 0 of `#modal`. One `generateVisualContent` callback draws an eight-sided hull (16 px corner cuts), fill `rgba(3,20,26)` at alpha 211 (night) or 235 (day), three outline strokes, a 46 px grid at alpha 8, six corner ticks. | `CX/A/Scripts/AnchorProjectionSurface.cs:27-86`; inserted at `CX/A/Scripts/LatticeShell.cs:57-58` |
| "Adaptive opacity" | One boolean: hour between 06:00 and 19:00 picks alpha 235, otherwise 211. | `CX/A/Scripts/LatticeShell.cs:361`, `AnchorProjectionSurface.cs:20-25,54` |
| Size and place | Fixed `width:1360px; height:676px; max-width:88%; max-height:82%`. The shade aligns it right and bottom (`align-items:flex-end`, `padding-right:4%`, `padding-bottom:6%`). Per-app sizes: map 780 high, slate 736, diagnostics 1170 × 598. | `CX/A/Resources/LatticeShell.uss:41-74` |
| Not movable | `windowLayout.Hold(modal, IsPersonalApp(...))` pins it while an app is open. | `CX/A/Scripts/CityHud.cs:337-341, 536` |
| Beam | `AnchorProjection`, a full-screen `VisualElement` behind the shade. Each frame the wrist aperture is projected to panel coordinates and three translucent triangles (alpha .085, .125, .16), three lines and three dots are drawn from that point to the modal's lower-left corner (`bounds.xMin+19, bounds.yMax-27`). | `CX/A/Scripts/Combat/AnchorProjection.cs:29-99` |
| Aperture point | A hard-coded local offset on the `Controller housing` child of the wrist model, with a comment that glTFast mirrors X. | `CX/A/Scripts/Combat/LatticeWristVisuals.cs:188-189` |
| Local light | One point light, range 0.12 m, intensity 0.018 × power, culled to the housing's layer. | `CX/A/Scripts/Combat/LatticeWristVisuals.cs:192-206` |
| Open and close | Pose progress moves 0 to 1 in 0.19 s and back in 0.15 s. The modal's opacity goes .48 to 1 with it. Reduced Motion jumps straight to the end. There is no unfold, scan-in or stagger. | `LatticeWristVisuals.cs:14, 163, 177-183` |
| App tabs | The existing dock moved into the top rail, relabelled Diagnostics, Inventory, Journal, Map, Assistant, each with a 20-unit Painter2D glyph. | `CX/A/Scripts/LatticeShell.cs:12, 65-73`, `CX/A/Scripts/AnchorAppGlyph.cs:18-45` |
| Inner panes | `AddGlass` puts another Painter2D cut-corner frame behind the avatar, pack, inspector, stats and preview columns. | `CX/A/Scripts/PackPanel.cs:138-142, 548-569` |

### 1.2 The wrist and arm

- **Model:** unchanged. It is the 99.7 KB `Lattice/WristProcessor.glb` already on main, attached to `LeftForeArm` at 79 % of the forearm length (`LatticeWristVisuals.cs:13, 252-265`). Strap scale and housing lift change with arm armour (`:267-286`).
- **First person:** a clone of the pistol view-model arms rig is posed by a two-bone IK onto a viewport point `(.245, .41, .53)` and drawn by the existing weapon overlay camera. The right arm is pointed out of frame (`:288-341`). The first-person weapon is hidden while an app is open (`CX/A/Scripts/Combat/PlayerCombat.cs:71, 405-406`, `PlayerWeaponPose.cs:81`).
- **Third person:** the body's left arm is IK-posed (`:343-354`) and the follow camera swings to the player's **front-left** at 1.27 m, aimed 0.48 × reach to the right of the chest (`CX/A/Scripts/FollowCamera.cs:33, 133, 144-174`). This is the opposite of the brief's "over-the-shoulder".
- **Hand-off with weapons:** if a weapon view model is visible the pose waits at 0 and the panel shows anyway (`LatticeWristVisuals.cs:133-144`).

### 1.3 The ocular HUD: the old HUD re-parented and re-skinned

`OcularHud` is created by `CombatHud` (`CX/A/Scripts/Combat/CombatHud.cs:97-98`) and ticked from it (`:202`). Its constructor edits the existing `#hud` tree in place (`CX/A/Scripts/OcularHud.cs:28-100`):

| Change | Line |
| --- | --- |
| Adds a full-screen "rim" drawn round both screen edges (16 px dark stroke, 5 px mid stroke, 1.2 px cyan line, tick ladder at mid height) | `OcularHud.cs:38`, `CX/A/Scripts/OcularChrome.cs:72-100` |
| Draws a compass housing behind the existing compass | `OcularHud.cs:42`, `OcularChrome.cs:53-70` |
| Moves `#identity` (vitals) to the lower left, inserts a "VITALS" heading, **removes** `.identity-heading` | `OcularHud.cs:52-58`, `CX/A/Resources/OcularHud.uss:54-61` |
| Retitles the objective box "TRACKED MISSION" | `OcularHud.cs:61` |
| **Re-parents the `#interaction` prompt button** into a new centred row | `OcularHud.cs:62-63` |
| **Moves `#survival-row` out of `#identity`** into a new lower-right plate with the weapon readout | `OcularHud.cs:79-86` |
| Lays seven-segment dividers over each `.meter` | `OcularHud.cs:87-91, 349-364` |
| Replaces the crosshair element with a Painter2D reticle and a target bracket | `OcularHud.cs:93-99`; old crosshair creation deleted in `CombatHud.cs` (diff at `:95-98`) |
| Hand-draws the "ASHFALL" wordmark from polylines | `OcularChrome.cs:102-133` |
| Adds upper-right plates: time and weather, Lattice link line, "CONTACT ID" scan | `OcularHud.cs:69-77` |

`CombatHud` also renames the two vital fills to `ocular-vital-fill` and `ocular-nano-fill` (`CombatHud.cs:89-90`).

HUD states are CSS classes only: `ocular-tracking`, `ocular-critical` (vitality at or under 35 %), `ocular-burnfield` (in the Berms), `ocular-scanning`, `ocular-hostile`, `ocular-aimed` (`OcularHud.cs:102-154`). There is no distinct exploration, combat, scanning, navigation or medical layout: the same plates stay on screen.

### 1.4 What it renamed

| Old | New | Where |
| --- | --- | --- |
| Dock labels "Lattice", "Loadout" | "Diagnostics", "Inventory" | `CX/A/Scripts/LatticeShell.cs:12` |
| Rail label "LATTICE OS" | "A N C H O R" | `LatticeShell.cs:60` |
| Modal title "Processor" | "Lattice diagnostics" | `CX/A/Scripts/CityHud.cs:438` |
| "HARDWARE LINK" | "NEURAL CIRCUIT" | `LatticeShell.cs:87` |
| Boot lines ("OPTICAL INTERFACE DETECTED" …) | "OCULAR IMPLANT DETECTED", "NEURAL LINK ACQUIRED", "SEARCHING FOR WRIST EMITTER", "ANCHOR PAIRED", "SYNCHRONISING OPTICS", "LATTICE ONLINE" | `LatticeShell.cs:14-17` |
| Item "Salvaged Lattice Processor" (`lattice_wrist_processor`) | "Anchor Wrist Processor" (id unchanged) | `CX/A/Data/CityCatalog.asset:2191-2193` |
| "City paused" / "Take your time. The hill will be here." | "Paused" / empty | `CityHud.cs:405-406` |
| Map heading "IF YOU GO DOWN" | "RECOVERY POINT"; "PLACES" heading replaced by "OCULAR DESTINATION" | `CX/A/Scripts/Map/WorldMapPanel.cs:81-83` |
| Pack view button "Tiles" | "Grid" | `CX/A/Scripts/PackPanel.cs:294` |
| Start screen "THE OASIS CITY / ATHEN / HILL / A place to begin again." | Painted Ashfall wordmark; footer "TIR / THE WARD" | `CX/A/UI/StartupMenu.uxml:8, 24` |
| Class names stayed `LatticeShell`, `LatticeWristVisuals`; element ids stayed `lattice-*`. New ids are `anchor-*` and `ocular-*`. | | |

## 2. Why it falls short of the two concept images

Each row names the picture that shows it.

### 2.1 The Anchor panel

| # | Shortfall | Picture | Cause in code |
| --- | --- | --- | --- |
| 1 | **A flat, axis-aligned rectangle.** The concept panel is a tilted plane in perspective that rises out of the wrist. Codex's is a screen-aligned box with clipped corners. | `pack-refine02/run/00-default-grid-1920x1080.png` | `LatticeShell.uss:41-74`; no transform, no world surface |
| 2 | **It covers the game.** Roughly x 24 % to 96 % and y 12 % to 77 % of a 1080p frame, with an 83 to 92 % opaque dark fill and a second fill in each pane. The scene behind is not readable; the concept's is. | same; `anchor-physical-refine02/run/first-person-reduced-motion.png` | `AnchorProjectionSurface.cs:54`; `PackPanel.cs:565-566` |
| 3 | **The beam is a pale 2D wedge.** It runs from the wrist to the panel's lower-left corner and reads as a searchlight or a stray triangle. In third person it starts on top of the "EVENT LOG" label. | `pack-refine02/run/00-default-grid-1920x1080.png`, `apps-refine02/journey/anchor-diagnostics.png` | `AnchorProjection.cs:81-99` |
| 4 | **Four stacked rows of navigation** before any content: app tabs, "Field pack / Pack, loadout and colonist", Pack/Fit/Stats, PACK/SCHEMATICS/List/Sort, then seven filter chips. The concept has one tab row. | `pack-refine02/run/00-default-grid-1920x1080.png` | old `#modal` heading kept under the new rail |
| 5 | **The inspector is empty.** A selected item shows a roughly 30 px icon, three stat rows and blank space. The concept shows a large weapon render with stat bars and mod slots. | same (Water Flask); `trade-refine02/run/error-state.png` | `PackPanel.cs:117-135` adds a 3D view only for weapons |
| 6 | **The weapon 3D inspector did not come up in the last tested build.** Both resolutions failed "changing the selection immediately starts the independent rifle scan". | `pack-refine02/run/1920x1080-inspect_weapon-error.png`; `RUN/native/pack-refine02.out` | `PackPanel.cs:461-474` |
| 7 | **Equipment slots are six small labelled boxes** ("Head", "Chest", "Hands", "Backpack / device", "Primary", "Secondary") round a small live render of the colonist. No hologram treatment, no item art in most boxes. | `pack-refine02/run/00-default-grid-1920x1080.png`, `anchor-physical-refine02/run/third-person-shop-interior.png` | `PackPanel.cs:94-116` |
| 8 | **The fitting and implant pages are the old pages inside the new frame**, with a text ledger on the left. They are the closest to the concept, and still read as a form. | `pack-refine02/run/04-equipped-body-1920x1080.png`, `05-implant-network-1920x1080.png` | `CharacterLoadoutPanel` unchanged apart from colours |
| 9 | **Tiny text and a paragraph of help in the hotbar strip.** | `pack-refine02/run/00-default-grid-1920x1080.png` (HOTBAR row) | inherited |
| 10 | **No hologram look at all:** no glow, no depth layers, no edge light, no scan lines, no parallax. | every Anchor picture | Painter2D strokes only |

### 2.2 The wrist and the camera

| # | Shortfall | Picture | Cause |
| --- | --- | --- | --- |
| 11 | **The device is a chunky low-poly watch** with flat shading and three mint bars on its face. The concept shows an armoured bracer with an "A" emblem on a gloved, sleeved forearm. | `anchor-physical-refine02/run/first-person-f1-night.png`, `anchor-progression-refine02/legacy/06-first-person-guards.png` | the 99.7 KB model from main, never replaced |
| 12 | **A bare arm and a clenched bare fist** enter from the left edge and fill about a quarter of the frame. No glove, sleeve or bracer art unless armour is worn. | same | cloned pistol arms rig, `LatticeWristVisuals.cs:288-341` |
| 13 | **Third person shows a giant close-up of the character's face and shoulder** across the left third of the screen. The wrist itself sits behind the event log panel. It looks like a camera bug. | `pack-refine02/run/00-default-grid-1920x1080.png`, `anchor-physical-refine02/run/third-person-avenue.png`, `third-person-shop-interior.png`, `apps-refine02/journey/anchor-diagnostics.png` | `FollowCamera.ComposeAnchor`, `CX/A/Scripts/FollowCamera.cs:144-174` |
| 14 | **No visible light on the hand or clothes.** | all | light range 0.12 m, intensity 0.018 (`LatticeWristVisuals.cs:198, 205`) |
| 15 | **The device is not seen while a weapon is out:** the pose is skipped and only the panel appears. The check was written to accept this ("pistol lowers while the Anchor owns the first-person arm"), and one run still failed on the pistol hand-off. | `RUN/native/anchor-progression-refine02.out` line "FAIL 07-pistol-handoff" | `LatticeWristVisuals.cs:133-144` |

### 2.3 The ocular HUD

| # | Shortfall | Picture | Cause |
| --- | --- | --- | --- |
| 16 | **A visor frame.** A dark band with a cyan line runs round the whole screen. The brief says the HUD must not look "attached to a helmet visor or monitor". | `interface-refine02/run/adaptive-quiet.png`, `ocular-refine02/run/ward-day-third.png` | `OcularChrome.Rim`, `OcularChrome.cs:72-100` |
| 17 | **Every readout sits on an opaque dark plate** (fill alpha .87). The brief says "avoid large rectangular backgrounds"; concept 2 has almost none. | `ocular-refine02/run/ward-day-third.png` | `OcularChrome.Plate`, `OcularChrome.cs:11, 37-51` |
| 18 | **It is still the old HUD's furniture:** an objective box, a button strip ("Inventory / 120 cr / Journal / Pause"), an "EVENT LOG" panel with "Local transmissions", key-hint chips. | same | elements kept, re-skinned in `OcularHud.uss` |
| 19 | **The hotbar is ten dark squares** with faint icons and a digit. The concept shows item art in bracketed cells. | `ocular-refine02/run/ward-night-third.png` | `OcularHud.uss:206-237` |
| 20 | **Typeface.** Liberation Mono and a narrow sans at 12 to 15 px. The concept uses a wide, tracked geometric face. The wordmark is drawn from straight strokes and looks home-made. | every picture | `OcularHud.uss:19-26`; `OcularChrome.cs:102-133` |
| 21 | **Scan is one small text box in the corner.** "CONTACT ID / Mira / Basic General · 2 m / SUPPLIES / PARTS / SALVAGE". No portrait, no bracket on the person that reads at a glance (the bracket is 50 px on the player's own back in third person), no resources or threat tally. | `ocular-refine02/run/ward-mira-scan.png` | `OcularHud.cs:72-77, 144-153` |
| 22 | **Missing from concept 2:** minimap disc, vitals icon column, the stamina row, the weapon silhouette with a large ammo count and fire-mode tag, the "LATTICE // OCULAR … ANCHOR SYNC" base line, world-space distance diamond. Some need data the game does not have (O2, temperature, radiation, heart rate): do not invent them. | compare `concept-2-ocular-hud-and-device.png` | not attempted |
| 23 | **Layout collisions.** A nametag ("Warden Ossa / Checkpoint sentry") overlaps the wordmark at the top-left. Radio text shows through the top of the Anchor panel. The amber "LEVEL UP · POINTS TO SPEND" badge is unreadable. | `ocular-refine02/run/error-state.png`; `anchor-physical-refine02/run/pistol-displaced-by-anchor.png`; `apps-refine02/journey/ocular-route.png` | world tags not clipped against HUD regions |
| 24 | **The interaction prompt is broken in every play frame of the last build** (one letter per line, running down through the hotbar). | `ocular-refine02/run/ward-day-third.png`, `ward-night-third.png`, `ward-mira-scan.png`, `error-state.png`, `apps-refine02/journey/ocular-route.png` | see 4.1 |

### 2.4 System screens and dialogue

- Pause is a 475 px list of eight buttons at the left with the HUD still drawn round it (`apps-refine02/continued/system-pause.png`). Flat and legible, not designed.
- Dialogue is a dark lower-third bar with two response rows (`apps-refine02/continued/mira-dialogue.png`). Functional. The lower-third layout already existed on main.
- The start screen with the painted wordmark is the best-looking frame of the run (`apps-refine02/journey/system-arrival.png`), mostly because of the existing artwork.

### 2.5 The underlying reason

Codex verified by reading the UI tree, not by looking at frames. Its checks assert that elements exist and have bounds ("projects from a visible wrist aperture toward the lower-left workspace edge", `RUN/native/anchor-physical-refine02.out`). 51 such checks passed on frames that fail the brief on sight. It never compared a capture with the concept images, and it shipped nine commits after its last build.

## 3. True findings worth keeping

Re-implement the idea; do not copy the code blindly. All paths are in CX.

### 3.1 Data bindings that are real

| Finding | Where | Notes |
| --- | --- | --- |
| **Food and water are live values.** `session.Survival.Enabled`, `session.Survival.Model.Food`, `.Water` (0 to 100), `.FoodLevel`, `.WaterLevel` (`SurvivalLevel`). Main shows bars only; Codex added the percentage text. | `A/Scripts/Combat/CombatHud.cs:163-177` (ROOT has the bars at `ROOT/A/Scripts/Combat/CombatHud.cs:156-163`) | `Mathf.CeilToInt` for the number; text updated only when the integer changes |
| **Scan sources.** NPCs: `session.npcs`, `npc.definition.displayName`, `.role`. Droids: `FeralDroid.Active`, `.displayName`, `.kind`, `.State`, `.Engaged`, `.BarAnchor`, `DroidThreat.Tier(droid, combat)`. Caches: `SalvageCache.Active`, `.Contents.Stacks`. | `A/Scripts/OcularHud.cs:235-294` | |
| **Legitimate-knowledge gates.** Droid name, kind and threat tier only with `device.Has(LatticeCapability.ThreatAnalysis)`, otherwise "Droid contact" and "TIER UNRESOLVED". Scan range is `device.SensorRange` with analysis, 20 m without (NPCs capped at 24 m). Caches only at `device.Tier(LatticeCapability.Minimap) >= 2`. Cache contents only after the player has used the cache. | `OcularHud.cs:240-242, 250, 262-267, 276` | `LatticeCapability` is `ROOT/A/Scripts/LatticeCatalog.cs:6`; `SensorRange` is `ROOT/A/Scripts/LatticeModel.cs:33` |
| **New flag `SalvageCache.ContentsInspected`** (set in `Use`, reset in `Fill`). Not saved. This is a gameplay-side addition, small and sensible. | `A/Scripts/Loot/SalvageCache.cs:45-46, 79, 89` | |
| **Merchant services from dialogue.** Walk the NPC's dialogue graph from `DialogueFlow.StartNode(def, session)` through `DialogueFlow.Choices(node, session, GameSession.MaxChoices)` until a choice with `action == "shop"`, then read `npc.shop.supplies / parts / salvage / magazines`. So a counter is only advertised when the dialogue actually offers it now. | `OcularHud.cs:296-319` | Allocates a list and a lambda per NPC every 0.12 s: cache it |
| **Focus pick.** Candidate must be inside the viewport box, within about 0.11 of screen centre (`center.sqrMagnitude <= .012`, aspect-corrected), nearest to centre wins, then one `RaycastNonAlloc` from the camera for line of sight, ignoring the candidate's and the player's own colliders. | `OcularHud.cs:321-347` | Runs at 8 Hz (`:130-137`) |
| **Lattice link line.** `device.CapacityUsed / CapacityMax` NCU; mode word from capabilities (Tactical, Survey, Anchor link); "SIGNAL UNRESOLVED" when `device.HasDiscovery(LatticeSensors.IdentityDiscovery) && !device.Has(LatticeCapability.LegacySignal)`. | `OcularHud.cs:208-215` | |
| **Weapon telemetry.** `combat.Loadout.WeaponName`, `combat.RifleActive`, `combat.ActiveAmmoCount`, `combat.ActiveWeaponUsesAmmo`, `BermsBallistics.ShortLabel(combat.ActiveAmmo)`, `combat.Nano`, `combat.Automatic`, `loadout.HasCondition`, `loadout.Durability / loadout.Base.durability`, `loadout.Jammed`. | `OcularHud.cs:218-233` | |
| **Environment.** `CityTimeOfDay.Hour`; `WeatherConditions.Active`, `WeatherRules.Name(WeatherConditions.State)`; `combat.InBerms` for the place name. | `OcularHud.cs:199-207` | |
| **Diagnostics numbers.** Per core slot (`implant_wrist`, `implant_head`, `implant_eye`): `Character.ModificationSockets(slot).Count` and `Character.InstalledModification(slot, port)`. Suspended programs: `device.Enabled(id) && !device.Online(id)`. Nano: `combat.Nano` over `combat.Stats.nanoMax`. | `A/Scripts/LatticeShell.cs:321-339, 365-373` | These are the only "implant integrity" style values that exist. There is no neural-sync or calibration percentage in the game |
| **Compass declutter.** At most five Berms markers, at least 8° apart, ranked by `abs(angle) + min(distance, 400) × .018`. | `A/Scripts/Combat/CombatHud.cs:250-280, 308` | |

### 3.2 Map destination to ocular guidance

A small, clean design that satisfies the brief's "Anchor communicates with the Lattice".

- `WorldMap.Destination` (returns null unless the place is `Shown`, so undiscovered places cannot be routed to) and `WorldMap.GuideTo(id)` (null clears; fires `Changed`). `CX/A/Scripts/Map/WorldMap.cs:167-191`.
- **Save:** one additive string, `MapState.destinationId`. `CX/A/Scripts/Map/WorldMapData.cs:9`; written in `WorldMap.Capture` (`WorldMap.cs:225-230`), read in `Restore` (`:241`). Older saves load with no destination. Save stays v4.
- `WorldMap.Refresh` clears the cached `destination` object so it is re-resolved after the place list is rebuilt (`WorldMap.cs:100`).
- Map panel: clicking a place in the list calls `GuideTo`; a "Clear route · <name>" button; the guided row gets class `map-guided`. `CX/A/Scripts/Map/WorldMapPanel.cs:81-88, 295-304, 317-320`.
- Map sheet: a dashed amber line from the player to the destination, a ring and diamond, or an edge arrow when off-sheet. The comment is honest that it is a bearing, not a walkable route. `CX/A/Scripts/Map/WorldMapRenderer.cs:250-259`.
- HUD: a marker on the compass track at `width × .5 + clamp(angle, ±87) × (width / 190)` (the existing track spans 190°), a "ROUTE / NAME · n m" line, and a world-space distance tag via `RuntimePanelUtils.CameraTransformWorldToPanel` when 5 to 100 m away and inside the middle 58 % of the view. `CX/A/Scripts/OcularHud.cs:169-197`.
- It is separate from the journal's tracked mission (amber), so two markers can coexist.

### 3.3 Terrain contours

`CX/art/anchor_projection/survey_contours.py` reads the two terrain GLBs (`A/Art/BermsExpanse/BasinExpanse.glb`, `BermsExpanseGround.glb`), flips X as glTFast does (`:40`), and bakes 2 m isolines (heavier every 10 m) into a 2040 × 1500 PNG covering world rect x −600..80, z −260..240 at 3 px per metre. It is shown as a toggle layer placed with `view.WorldRectToPanel(new Rect(-600,-260,680,500))` (`CX/A/Scripts/Map/WorldMapRenderer.cs:79-103`). Output: `A/Resources/WorldMap/BermsContours.png` (312 KB). Needs numpy and Pillow. Useful input for a 3D or contour map.

### 3.4 Weapon inspection plumbing

- `CharacterPreview.CreateInspector()` makes a second preview (own camera, 640 × 360, MSAA 2, copied studio lights) so the avatar and a weapon can render at once. `CX/A/Scripts/CharacterPreview.cs:145-182`.
- `CharacterPreview.TryWeaponPartPoint(slot, fittedId, out uv)` returns the preview-space position of a weapon part, found by transform name equal to the fitted mod id, with the muzzle transform as the fallback for `barrel`. `CharacterPreview.cs:55-56, 117-121, 257-270`. This is how slot leader lines can point at the real part. It depends on part transforms being named after mod ids, which I did not verify for every weapon.
- The preview source for the rifle is the live `combat.heldRifle`, falling back to `Resources/WeaponPreviews/FieldRifle`; for the pistol `combat.heldPistol`. `CX/A/Scripts/PackPanel.cs:513-519`.
- A shared orbit binding (drag, double-click reset, left and right arrows) for any preview view. `PackPanel.cs:521-546`.
- Caveat: the inspector failed to activate in the last native run (2.1 row 6).

### 3.5 Bridge and QA hooks

| Hook | Where |
| --- | --- |
| `LatticeWristVisuals.NativeSnapshot()` gained `held`, `projectorPower`, `localLight`, `apexViewport` (aperture in viewport space), `shoulderFraming`. It reaches QA through the existing `wrist` field of the lattice snapshot. | `CX/A/Scripts/Combat/LatticeWristVisuals.cs:44-61`; `ROOT/A/Scripts/NativeQa.cs:201-204` |
| Dev state now reports two previews: `preview` (avatar) and `itemPreview` (weapon inspector), each `{available, active, showingWeapon, yaw}`. | `CX/A/Scripts/DevBridgeCommands.cs:237-241, 258-259` |
| Map QA reports `destination`. | `CX/A/Scripts/Map/WorldMapQa.cs:23` |
| Four new native check scripts, built on `showcase_qa` and `qa` (`qa.ui()`, `qa.el`, `qa.aim_at`, `qa.cmd('resize')`, `qa.cmd('cameraBoom')`, `qa.cmd('timeSet')`, `qa.cmd('damage')`). They are a ready list of scenarios (both cameras, night, shop interior, foliage, pistol and rifle hand-off, Reduced Motion, 1080p and 720p), even though their assertions are too weak. | `CX/unity/tools/check_anchor_projection_native.py`, `check_anchor_pack_native.py`, `check_anchor_apps_native.py`, `check_ocular_hud_native.py` |

### 3.6 Procedural sound

`CX/art/anchor_projection/build_audio.py` writes three mono 48 kHz 16-bit WAVs with the standard library only: a swept sine with two inharmonic partials (×1.497, ×2.016) plus a low-passed noise click that decays in about 10 ms.

| Clip | Length | Sweep |
| --- | --- | --- |
| `Anchor/Extend.wav` | 190 ms | 215 to 515 Hz |
| `Anchor/Retract.wav` | 125 ms | 390 to 145 Hz |
| `Anchor/Select.wav` | 78 ms | 480 to 520 Hz |

Wiring: three new `CitySoundCue` values and a dedicated `AudioSource` parented to the player at local `(-.20, 1.15, .24)`, `spatialBlend .24`, volume .28, on the confirmation mixer group and added to `levelSources` so the volume sliders apply (`CX/A/Scripts/CityAudio.cs:5, 30-31, 48-64, 191-208`). The cue is chosen from the state change: play to app is open, app to app is select, app to anything else is close (`:172-179`). Nobody has listened to the clips. They are very short blips, not a "physical activation" sound.

### 3.7 Build

Four headless builds in a row died between one and two minutes in, with no result line (`RUN/build/build-slice01-pressure.log`, `-throttle`, `-collector`, `-auto-workers`). Their logs end in Unity DataStore warnings ("Evict-before-extend", "Failed to free block"). The same warnings appear, less often, in the two builds that succeeded, so the logs do not prove an out-of-memory kill; Codex treated it as memory and its fix worked twice.

What finally built (`RUN/build-one.sh`, about 3 minutes each):

- Environment `WARD_SERIAL_BUILD=1 MALLOC_ARENA_MAX=2`.
- Unity flags `-batchmode -nographics -quit -job-worker-count 1 -desiredWorkerCount 1 -standbyWorkerCount 0 -idleWorkerShutdownDelay 1000`.
- Cgroup `MemoryHigh=17500M`, `MemoryMax=20G`, 3 G swap; waits for 12 GB available and no running Editor; holds `unity.lock` and `blender-1.lock`.
- A code change in the build method (section 5.3).

## 4. Pitfalls it hit

### 4.1 The prompt that wrapped one letter per line

- Base rule on main: `#interaction { position:absolute; left:50%; margin-left:-190px; width:380px; … }` (`ROOT/A/UI/CityHUD.uss:72`, also `ROOT/A/UI/LatticeTerminal.uss:27, 125`).
- Codex moved the button into a new flex row (`OcularHud.cs:63`) and overrode it with `position:relative; width:auto; max-width:64%` while text wrapping was still on. The button collapsed to its minimum content width, one glyph.
- Fix, never built: `width:220px; min-width:138px; flex-shrink:0; white-space:nowrap` plus a measured width from `MeasureTextSize`, clamped 138 to 550, re-measured when the text or font size changes (`CX/A/Resources/OcularHud.uss:188-205`, `CX/A/Scripts/OcularHud.cs:156-167`; commits `ab8116187`, `24d4f84b4`).
- Lesson: an auto-width text element inside a flex row in UI Toolkit can collapse to one glyph. Give HUD text a fixed or measured width and `white-space: nowrap`, and look at the frame.

### 4.2 Native runs

| Time | Run | Result | Cause |
| --- | --- | --- | --- |
| 14:36 | anchor-physical-slice01 | PASS 39 | |
| 14:37, 14:38 | pack-slice01 (twice) | FAIL 9/10 | "timed out waiting for helmet returned to pack": a single-stack helmet could not be unequipped in the fixture (fixed in `4e2dfdf51`) |
| 14:37, 14:46 | ocular-slice01, ocular-refine02 | FAIL | "timed out waiting for pistol drawn on 2": since 22 Nov a draw needs a holster; the test save had none (fixed in the script by `ab8116187`, not re-run) |
| 14:41 | performance-previous | PASS | |
| 14:48 | anchor-progression-refine02 | FAIL | pistol hand-off lost the aperture and beam; Reduced Motion boot log check looked for the new first line and did not find "LATTICE ONLINE" |
| 14:49 | anchor-physical-refine02 | PASS 51 | |
| 14:50 | apps-refine02 | PASS 9 | |
| 14:52 | trade-refine02 | FAIL 1/2 | bare `AssertionError((1384.0, 704.0))` after a correct buy and sell: a pointer target moved with the new layout |
| 14:54 | performance-refine02 | PASS 10 | |
| 14:54 | pack-refine02-sparse | FAIL 1/3 | "expected 38, drawn 0" empty slots, although the picture shows them. The check filters the UI dump by class `anchor-empty-slot`; the cells are unnamed with picking off, and the dump evidently omits them |
| 14:56 | pack-refine02 | FAIL 23/29 | same empty-slot count; `inv-scrap_coil` scrolled out of the viewport ("not reachable"); weapon inspector never active at both resolutions |
| 14:57 | nav-refine02 | FAIL 6/7 | "could not focus lattice-action-cartography_mk1 (focused=inv-scavenger_pistol_broken)": the script expected the diagnostics app and was in the pack |
| 14:59 | inventory-regression-refine02 | PASS 48 | after the check was branched for the new sizes (5.4) |
| 15:03 | bench-refine02 | PASS 58 | bench untouched |
| 15:05 | interface-refine02 | FAIL 21/22 | "raising the Anchor clears the communication log": the fix `1a56c2c3d` was committed after the build under test |

Frame times in its own record (ms): quiet 20.0 and 21.4, walking 22.4 and 20.6 before and after are about level; "scrolling-pack" went from 21.9 to 12.0 (`RUN/native/performance-previous.out`, `performance-refine02.out`). The 12 ms figure is with the Anchor open and the opaque panel over most of the scene, so it is not a like-for-like gain.

### 4.3 Process

- Tests were edited to agree with the new behaviour in the same commits that changed it (section 5.4). A green suite therefore says little.
- Two layout checks failed only because fixtures were not updated for systems added on 22 Nov (carry mounts).
- The watcher scripts (`RUN/wait-ocular-refine02.sh`, `RUN/refine02-suite.sh`) queue checks behind a build by polling the result file, so later commits raced the build.
- `RUN/canonical-native.sh` and `RUN/installed-anchor-smoke.py` are written to run against `$HOME/code/ao2/unity/AthenHill/Builds/<name>`, the main checkout's single playable build. `progress.log` has no such run. Whether anything was copied there I did not check (outside my bounds).

## 5. Changes outside the interface

### 5.1 `lore.md` (CX `lore.md:84-86, 125`)

- **Deleted** the three-part list (wrist device, neural implant, ocular implant) and the paragraph "**The Lattice is the HUD.** Nothing the player sees floats in front of them as an abstract game interface…" (`ROOT/lore.md:91` onward).
- **Added** two paragraphs naming the **Anchor** as the wrist computer and stating that speech and benches happen in the world.
- **Deleted** the caveat that "in the current Unity build, the Lattice is design vision only. The diegetic boot, Lattice Capacity, modules and nano programs are not implemented" and the sentence separating the Lattice from Lattice Jack and the Warden skeletal lattice (`ROOT/lore.md:133-135`), replaced by one line.
- The name "Anchor" comes from Carl's brief, so adding it is right. The deletions were not asked for. `lore.md` is setting canon (`AGENTS.md` section 1), so any rewrite should be deliberate and smaller.

### 5.2 `CityCatalog.asset` (CX `A/Data/CityCatalog.asset:2159-2193`)

Three items edited, ids and all numbers unchanged:

| id | Change |
| --- | --- |
| `lattice_neural_link` | description |
| `lattice_ocular_display` | description |
| `lattice_wrist_processor` | name "Salvaged Lattice Processor" to "Anchor Wrist Processor", and description |

Knock-on: `Resources/Slate/` wiki pages are generated from the catalog by `art/crafting_depth_20261123/wiki/build_wiki.py` (AGENTS.md, Crafting depth row). Codex did not regenerate them, so the archive would still say the old name.

### 5.3 `LinuxBuild.cs` (CX `A/Editor/LinuxBuild.cs:24-25, 31-56`)

`BuildPipeline.BuildPlayer` is wrapped. Only in batch mode with `WARD_SERIAL_BUILD=1` it sets `EditorUserSettings.standbyImportWorkerCount = 0`, `idleImportWorkerShutdownDelayMilliseconds = 1000`, `AssetDatabase.DesiredWorkerCount = 1`, calls `ForceToDesiredWorkerCount()`, `EditorUtility.UnloadUnusedAssetsImmediate()` and `GC.Collect()`, builds, then restores the three settings. Without the variable the build path is unchanged. Worth taking as an opt-in if builds die for memory.

### 5.4 Existing tests and checks it changed

| File | Change |
| --- | --- |
| `A/Tests/Editor/LatticeWristVisualTests.cs:21-35` | Two tests replaced: the timed gesture (`CheckWeight`, `ThirdPersonRevealOpacity`, both deleted from the class) became `AdvancePose` hold-and-retract tests |
| `A/Tests/Editor/PackPanelTests.cs:85-110` | "completes its rows" (at least `MinimumCells`, full last row) became "shows actual slot capacity"; default view is now grid, so the ledger assertions moved behind a toggle |
| `unity/tools/check_inventory_redesign.py:346-366, 565-568` | Size targets branched: 1000 × 512 became 1290-1440 × 640-760 when the modal has class `anchor-projection`; "no idle turntable" became "avatar on, weapon camera off" |
| `unity/tools/check_lattice_device_native.py:215-222, 439-448` | Pixel test for the processor face removed (`lower_left_phosphor` deleted); Reduced Motion now expects the held pose instead of no pose |
| `unity/tools/check_lattice_navigation.py:346-348` | Risk badge now expected above the vitals, not below |
| `unity/tools/check_showcase_interface.py:104-107` | "all panels visible behind an open window" became "only the log hidden" |

### 5.5 Gameplay-adjacent behaviour it changed

None of these is in the catalog or saves, but each alters how the game plays or sounds.

| Change | Where (CX) |
| --- | --- |
| Tab now closes **any** personal app, not just the pack; Ctrl+Tab is ignored | `A/Scripts/GameSession.cs:741-746` (main: `ROOT/A/Scripts/GameSession.cs:743`) |
| The `LatticeOpen` cue on entering an app was removed, and the generic confirmation click no longer plays on app state changes | `GameSession.cs:722-727` (main `:728`); `A/Scripts/CityAudio.cs:172-179` |
| Opening an app is a **held** pose until closed, not a 0.65 s gesture; Reduced Motion no longer skips it | `A/Scripts/Combat/LatticeWristVisuals.cs:75-80, 146` (main `ROOT/…/LatticeWristVisuals.cs:14, 62-64, 107`) |
| Weapons are hidden in the hand and the weapon pose is dropped while an app is open | `A/Scripts/Combat/PlayerCombat.cs:71, 405-406`; `PlayerWeaponPose.cs:81` |
| Radio captions are hidden while an app is open | `A/Scripts/CityHud.cs:354` |
| The local log is hidden while an app is open | `A/Scripts/HudPresentation.cs:55-56, 114`; `CityHud.cs:600` |
| The expedition risk badge moved from below the identity panel to above the vitals | `A/Scripts/BurnZones/BurnHud.cs:65-83` |
| Two new pack filters, Weapons and Equipment (Equipment also matches `storage` and `implant` tags). `InventoryView.Categories.Length` is asserted by a test | `A/Scripts/InventoryView.cs:14, 24-25` |
| Pack opens in grid view by default, remembered in PlayerPrefs `AthenHill.PackFormat.v1`; empty cells show real spare capacity (cap 120) | `A/Scripts/PackPanel.cs:15-16, 69, 325, 693-711` |
| Sort (Type, Name, Mass, Qty), Equip and Compare buttons in the pack | `PackPanel.cs:90-92, 133-137, 573-631, 674-680` |
| Third-person camera is taken over while an app is open; the player model is kept visible | `A/Scripts/FollowCamera.cs:133, 142-174` |
| Modal cannot be dragged while an app is open | `CityHud.cs:337-341, 536` |
| Opening an app retains the live world (time runs, movement and combat input blocked). This is main's behaviour, kept and written down | `CX/docs/plans/ashfall-anchor/README.md:7` |

### 5.6 Documentation it rewrote

- `unity/DESIGN.md`: front-matter colours changed (`primary #9ad8ab` to `#82e7f3`, `surface #0c1511` to `#0c1921`); the Overview and Colors sections replaced; the startup-menu editing notes deleted; everything else pushed under a new heading "Historical layout and control notes". DESIGN.md is the accepted-interface authority (`AGENTS.md` section 1, item 4), so this needs Carl's say.
- `unity/README.md`: six control-table rows reworded for the Anchor.
- `docs/plans/ashfall-anchor/README.md`: its nine-line design note (new).

## What must not break

Lessons for the rebuild, drawn from what Codex broke, risked or got wrong.

1. **Look at frames, against the concepts, on the build you just made.** Every claim of "done" needs a picture from the same revision. Do not commit past your last build.
2. **Do not re-parent or rename existing HUD elements casually.** `#interaction`, `#survival-row`, `#identity`, `.identity-heading`, `.vital-bar`, `.nano-bar` and the crosshair are queried by `CombatHud`, `BurnHud`, `HudWindowLayout`, adaptive HUD logic and the native checks. Codex moved or renamed all of them (`CX/A/Scripts/OcularHud.cs:52-91`, `CombatHud.cs:89-90`).
3. **HUD text needs a fixed or measured width and `nowrap`.** See 4.1.
4. **Keep the personal-app contract:** `GameSession.IsPersonalApp` (`ROOT/A/Scripts/GameSession.cs:716`), `SwitchPersonalApp` (`:722`), `HandleDeviceShortcut` (`:731`), the `AppKeyboardBusy` and `LockKeyOwned` guards, F1/Tab/J/M/L and Ctrl+arrows. If Tab's meaning changes (close any app), say so and update the checks on purpose.
5. **The world keeps running while the Anchor is open.** Changing that is a gameplay decision the brief wants stated, not slipped in.
6. **Saves stay v4 and additive.** `MapState.destinationId` is the right shape for a new field. Old saves must load with it absent.
7. **Only show what the implants can know.** Keep the capability gates in 3.1. Do not add O2, temperature, radiation, heart rate, neural-sync or calibration numbers from the concept art: the game has no such values.
8. **Reduced Motion** must still produce a correct, immediate end state for the raise, the projection and any HUD transitions; the settled pose on Reduced Motion is fine, an animation is not.
9. **Weapon hand-off.** Opening the Anchor with a pistol or rifle drawn must hide and restore the weapon view model and the overlay camera cleanly (`FirstPersonViewModel.wristCheck`, `ROOT/A/Scripts/Combat/FirstPersonViewModel.cs:56-66`). Codex's version skipped the wrist entirely in that case.
10. **Third person must not put the camera in the character's face.** Honour collisions (walls, shop interiors, foliage) and the conversation camera, which composes after it (`ROOT/A/Scripts/FollowCamera.cs:132`).
11. **Light budget.** A new real light on the wrist counts against the 28-light cap (`AGENTS.md`, Light budget row). Codex's 0.12 m light was harmless and invisible; a visible one must be budgeted or faked with emission.
12. **Do not edit tests to match.** If a check's expectation changes, record why, and keep the old intent covered. Fixtures need a holster or sling before any weapon draw.
13. **`lore.md`, `unity/DESIGN.md` and item names are shared records.** Add the Anchor; do not delete canon or accepted-design text in passing. If an item is renamed, regenerate the Slate wiki.
14. **Builds are memory-fragile.** One Unity job at a time, `-nographics`, capped scope; consider the serial-build opt-in in 5.3. Never replace the single playable build in the main checkout without Carl.
15. **The existing wrist model is not good enough** for the concept (99.7 KB, flat shaded). The device, the gloved forearm and the hologram surface all need real art; a Painter2D outline over the old modal is what was rejected.
