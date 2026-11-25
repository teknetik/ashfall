# The Lattice ocular HUD (play HUD rebuild, 24 November 2026)

The play HUD rebuilt as information in the colonist's sight, after concept 2's top half and the surroundings of
concept 1 ([ARCHITECTURE](../ARCHITECTURE.md) section 4, kit in [design/KIT.md](../design/KIT.md)). Matched to concept 2
in the game on the evening of 24 November 2026 (next section); frames, sheets and what was and was not verified are in
[evidence/match-reference/hud](../evidence/match-reference/hud/README.md).

## Matched to concept 2 (24 November 2026, evening; CONTENT-v2 part 1)

- **Defects fixed.** The communications feed sat across the mission block: the old sheet's `#chat { left: 20px; bottom:
  20px }` won over `right`, so `Ocular.uss` now clears `left` and `bottom`. Nothing in the mission block is cut off: the
  title, the instruction and every row wrap in fixed widths and the block grows down; `OcularHud.KeepClear` pushes what
  lies under a grown block with a top margin (THREATS and the vitals under the mission; the salvage toast and the right
  column under the feed), computed from the last layout without feedback. Scan values and services wrap too.
- **Mission (A03).** No outline; a `[` bracket and a hairline rule under the header `MISSION // TITLE` at the label step
  (cyan); the instruction and the rows at the body step; a soft dark backing without a line; top 150.
- **THREATS (SCAN) (A04).** New block `oc-threats` under the mission (Returns group): the Tactical Sensor's HOSTILE and
  UNAWARE tally moved out of the right card, which keeps the caches and burn zones.
- **Vitals (A05).** Block outline with a slanted right end and the body figure (`Resources/UI/ImplantBody`, tinted cyan)
  in a chamfered frame at its left; meters `cyan-bright`; units `white-dim`.
- **Status (A07).** A chamfered box with corner marks: the sun (36 px), a rule, `ANCHOR LINKED · SIGNAL …` over
  `13:00 │ CALM` (label step; the tick goes when there is no weather word), the signal bars at the right.
- **Compass (A06).** Every letter at the label step in one colour; the tape and ticks `cyan`; the place label at the label
  step, `cyan-bright`. With the Anchor up the heading and place go (they reached the workspace's top edge).
- **Wordmark (A01).** 214 x 24 (cap 24).
- **Level plate.** A plate (fill and line); `XP 0 / 100` as one right-aligned string (the count is measured); the bar has
  no warning colours (an empty bar is not a danger); the LEVEL UP badge is an amber chip on a dark fill.
- **Hotbar.** Pictures about 70 % of the cell (74 x 46 weapons, 50 x 44 items), cells `bg-panel/0.85`; a cell is named
  only when another shows the same picture (`HotbarView.SharesPicture`).
- **Weapon (A12), scan (A10), returns, notice.** Fills at 0.8 to 0.85; the shots numeral 40 px (cap about 28); the weapon
  picture 170 x 76; the notice title has an amber divider. Carry over capacity is amber with the word OVER, not red.
- **Lens.** Corners at 1.36 times the kit's vignette (0.75 by day), side bands 230 and 260 px wide; curved lens arcs at
  the four corners (`OcularFrameLines`); the reticle ring is continuous. With the Anchor up the right-hand corners, side
  band, gauge and side boxes go (nothing of the HUD lies on the workspace); the left ones stay.
- **Smaller things.** Distances under a metre read `< 1 m`; the need-empty edge is fainter (0.28); an empty need keeps its
  word white and its value red; an edge-pinned world mark slides off the readout columns (`CombatHud.AvoidColumns`); a
  burn card that would reach the survey disc sits beside the vitals (`BurnHud`); HUD buttons accept a left click with
  Left Alt held (`CityHud`: UI Toolkit's Clickable matched modifiers exactly, so none of them answered); QA command
  `largeText {on}`; Larger Text also follows the setting each frame.

`A` = `unity/AthenHill/Assets/AthenHill`.

## Review-2 refine (25 November 2026, after midnight)

The independent art and code reviews (`evidence/match-reference/review-2/hud-review.md`, `code-review.md`) applied in
the game; per-finding state and frames in [evidence/match-reference/final/hud](../evidence/match-reference/final/hud/README.md).

- **Enemy bars** are placed nearest first (`CombatHud.PlaceBar`, pure and tested): over the head, off a side block toward
  the middle, under a block that spans the middle (the radio caption, the signal read-out), above a bar met before when
  that place is free, else down past it; always between y 110 and 860. Bars, nametags and the world mark move by
  `style.translate` (their `DynamicTransform` hint), from the panel's top left.
- **World mark**: on screen it stands at the target's projection at any distance the edge pin reaches (400 m), the name
  over the diamond only within 60 m or while navigating; an edge-pinned mark slides off the readout blocks but never
  across the centre line (it lifts above a block instead). `#key-hints` is as wide as its keys. The mark is named
  `oc-world-mark`.
- **Backings**: a generated soft rectangle (`OcularTextures.SoftTexture`, 9-sliced at 20 units so its feather keeps its
  width) tinted `Backing.Panel` behind the mission, vitals, threats, level plate, key hints, needs and the burn cards
  (`OcularTextures.AddBacking`); the CutFrames there keep their lines and lost their fills. The prompt (a child sized to
  the key cap and the words), nametags, the world mark's label and distance and the signal read-out sit on lozenges of
  the same texture tinted with the halo at 0.72 by day, 0.36 at night (`OcularTextures.LozengeAlpha`). The side bands
  run at 1.3 times the corner alpha (0.97 at the far edge by day). Status and weapon blocks fill `bg-panel`; hotbar cells
  `bg-panel` (was `bg-panel/0.85`, weaker in linear blending than the board's 0.85).
- **Lens** (`OcularFrameLines`): one continuous pair of arcs down each side (`LensOuter`/`LensInner`, y 96-912 left,
  196-880 right, anchored `SideLeft`/`SideRight` so they scale with the panel's height), concept-1-spec F07t ticks
  between them, the two lit segments (F05, F08) along the band with a glow, F04's box shaped to the arc and a faint glass
  plate round the lower lit segment; the corner diagonals F01/F17. The kit's `ArcSegments` gauges stay in the tree for
  their names and are not drawn. The level, needs and hotbar plates are drawn round their blocks' real bounds and fade
  with their groups (`SetPlate`); a sleeping group leaves only the outer lens corner. In Device state both sides stay
  (the workspace ends at x 1765); only the right corner falloff and side band go.
- **Needs rows** take their height from their lettering (meter under the descenders), icons 22 px (28/34 with Larger
  Text); the key hints, the weapon block and the right column are pushed up over the plate (`OcularHud.KeepClear`).
- **Mission in Combat**: Full mode keeps one whole line; Adaptive's one line recedes to 0.42 as before.
- **Weapon picture** (`OcularArt.WeaponOutline`): the item's own picture traced once at run time into a cyan line drawing
  (silhouette and inner edges, faint body, dark halo), cropped to its bounds; the field rifle in the hotbar is drawn at
  80 units (about 63 wide).
- **Survey disc** (`OcularArt.SurveyPalette`, `MinimapView`): the survey picture remapped once into the palette (dark teal
  `#041315` to cyan-dim, its strongest edges as cyan lines); a cyan arrow and the tracked target as a gold diamond (or a
  gold caret on the rim) drawn over the map (`OcularSurveyMarks`); `N UP` beside the SURVEY title.
- **Colonists**: the name is public, meeting reveals the role and services: the tag reads `Daro / Not yet met`, the
  card `Pell / Not yet met` with no rows (`OcularKnowledge.NotMet`). ARCHITECTURE 4.4's first bullet still says "name and
  role once met" and needs the architecture owner's amendment.
- **Signal read-out** (`lattice-signal-diagnostic`): under the radio caption (or at y 150), amber on its lozenge.
- **Status**: one fixed width (360; 440 Larger Text or 720p; 540 both), solid signal bars 23 x 20 (`OcularSignalBars`);
  the signal words are short (`QUIET`, `REMOTE NODE`, `LEGACY TRACKED`, `UNRESOLVED`).
- **Smaller**: the XP bar has no Low marker or hatch (`low = critical = 0`, the value floored at 0.00005); compass sites
  are 8 px cyan-dim marks, only within 300 m or once their place is on the map (gold is the tracked target's); the
  wordmark is concept 2's (`OcularWordmark`: the kit's letters spread to 294 x 24 and thinned by a halo stroke), the
  sector line right-aligned under it in warm grey; vitals meters `#64F1F0`; COMMS holds back a line while the radio
  caption or the notice shows the same words and counts repeats (`×4`; `CommsRules`); burn cards in the left column on
  backings, the risk card one line while the survey disc shows, the departure brief's hotbar by short names; THREATS
  amber word and white digit; the progress marks are not drawn; the edge warning keeps to the outer 150 units
  (`OcularTextures.EdgeBandTexture`, 9-sliced); scan brackets on a body are a camera-facing rectangle from feet to head
  (renderer bounds when plausible); `UpdateVignette` rewrites the corners on a device change (code review H1).
- **QA**: `hud.ocular` adds `enemyBars` (placed rectangles), `weaponArtDrawn`, `plates` (needs, level, hotbar opacity).

## Finishing pass a3-hud (25 November 2026, from about 02:30)

The fifteen items of `evidence/match-reference/final/reports/verify-1.md`, the HUD items of `reports/other.json` and the
lead's eight; per-item state and frames in
[evidence/match-reference/final/a3-hud](../evidence/match-reference/final/a3-hud/README.md).

- **Nametags** keep out of every readout block (`OcularHud.PlaceTag`, pure and tested; the block list is
  `OcularHud.ReadoutBlocks`): a tag over a side block slides toward the middle by at most 220 units, one that cannot (or
  lies on a block across the middle such as the radio caption) is not drawn, nor one that meets a tag placed before it.
  The label names the colonist as the prompt does (the display name) and adds the role once met; before that the second
  line shows only while the city visit asks for them (ARCHITECTURE 4.4 as corrected). The scan card still says "Not yet
  met" under the name.
- **RESOURCES (NEARBY)** (concept 2): the Tactical Sensor's returns now include the heaps, carcasses and strongboxes that
  can be searched now, by their own names and distances, beside the caches; the card says RETURNS while a burn zone is
  listed. The tally of machines stays in THREATS.
- **Scan card**: the heading stays cyan; red only for what is critical now (a high-threat machine engaged with the
  colonist); a hostile target's icon and the STATUS value are amber. Its picture: `OcularStills` loads a still made in
  the running game (`Resources/Interface/ScanStills`, how they were made in the README there) for a colonist from the
  first look and for a droid kind once Threat Analysis resolves it; without one the icon stays.
- **Lettering over bright ground**: the communications feed, the bark caption and the radio caption sit on a soft backing
  fitted to their words (`TextBacking`); the enemy bars, the mark block (wordmark, sector, link) and the compass tape
  have block backings; feed lines are white, the sector line a lighter warm grey; the lozenges behind single lines run
  at 0.86 by day (was 0.72); `XP` is at the label step; the feed no longer recedes in Combat (at 0.62 its backing faded
  with it).
- **Scan stills made** (`Resources/Interface/ScanStills`): eleven colonists (all but Oren) and three droid kinds (Feral
  worker droid, Feral gunner droid, Berms scavenger), captured in the running player by `capture_hud_native.py`
  `HUD_PHASE=stills`.
- **Device state**: the HUD is disabled while the Anchor is open and the old sheet's `Button:disabled { opacity: 0.65 }`
  faded the hotbar cells; `Ocular.uss` keeps them solid. In a small window the needs and level blocks keep their 1080p
  footprint (`oc-device`), clear of the raised hand; with Larger Text as well the CARRY row goes there (the workspace's
  footer shows the weight).
- **No developer wording**: the rifle block's rounds read `AP 18` or `STANDARD`, the T hint `Ammo · AP Rounds 18` or
  `Switch ammo` (`CombatHud.AmmoTag`, `AmmoHint`); lines the development bridge writes (`Dev: …`) never reach the feed
  (`CommsRules.Developer`), and the feed holds back a line the signal read-out is showing.
- **Edge pin**: a tracked target behind or more than 30 degrees off the view is pinned at the side edge to turn to, near
  mid-height, with a sideways caret about the diamond's size (`CombatHud.PinSide`).
- **Survey disc**: the remap is near black (ramp to 0.32 of cyan-dim, was 0.85) with brighter edges; the map renderer no
  longer draws its own ivory arrow and green target ring under ours (`WorldMapRenderer` option `ownMarks`).
- **Lens**: the band between the arcs swells from 11 to 24 units toward mid-height and has a dark glass fill, the ticks
  inside it.
- **Smaller**: no accent hairline under the needs meters and the XP track (the kit's LineMeter `accent`); Berms site
  marks only within 150 m (found ones within 260 m).
- **QA**: `hud.ocular` adds `quietFor` (seconds since each self-waking group last woke, and why), `comms`, `returnRows`,
  `nametags`, `still`, `hotbarCellOpacity`; the HUD layout snapshot gives `screen` and `screenFontSize` in window pixels
  beside the panel-unit `bounds`, with `panelWidth`, `panelHeight` and `units`; `{"action":"hudStill"}` frames a
  colonist or a droid for a still.
- **Not done**: the vitals figure is still the X-ray picture (an outline body would be a 129th icon, but the design kit's
  tests pin the set at 128 and the icons are built from `design/vector/icons.py`).

## Files

| File | What |
| --- | --- |
| `A/UI/CityHUD.uxml` (the `#hud` subtree only) | The layout, built with the kit's elements. `#hud` carries class `ocular`. |
| `A/Resources/Interface/Ocular.uss` | Every rule, scoped `#hud.ocular ...` (two ids, so the old sheets' id rules lose). Loaded by `CityHud` after the old sheets, the panels' own sheets and the kit (`AshfallKit.Attach`). |
| `A/Scripts/Interface/Lattice/OcularHud.cs` | The presenter `CityHud` owns: state, group opacity, mark, status, compass lettering, place, communications feed, mission, needs, look-at selector, scan card and brackets, sensor returns, nametags, prompt, corner falloff, layout classes. Also `OcularFit` (measured widths for single-line labels). |
| `.../Lattice/OcularContext.cs` | Pure: `OcularState`, `OcularContext.Decide`, `OcularGroup`, `OcularRules.Target`, `OcularPresentation` (fades), `OcularMissionText` (instruction and checklist rows). |
| `.../Lattice/OcularFocus.cs` | Pure: `OcularFocusMath` (window, score, pick), `OcularFocusSelector` (dwell and hold), `OcularKnowledge` (the knowledge gates), `ScanCard`. |
| `.../Lattice/OcularCompass.cs` | Pure compass arithmetic (2.5 px per degree, marker clamps, labels, distances). |
| `.../Lattice/OcularMarks.cs` | Drawn elements: screen-edge lines, reticle, hit mark, target diamond, damage arc, survey scope ring, compass pointer. |
| `.../Lattice/OcularTextures.cs` | The generated corner falloff, side band, edge band, soft backing and lozenge textures. |
| `.../Lattice/OcularArt.cs` | Pictures derived once at run time: the weapon line drawing, the survey picture in the palette. |
| `A/Scripts/CityHud.cs` | HUD part only: loads the sheets, makes the presenter, feeds `AdaptiveHudModel` then `OcularHud.Tick`, QA, kit switches. Modal hosting, start menu and Anchor calls are as they were. |
| `A/Scripts/Combat/CombatHud.cs` | Vitals, level plate, weapon block, reticle, hit marks, hurt flash and low-vitality edge, damage arcs, enemy bars, compass site and tracked marks, the tracked world mark, toast, heap search, signal diagnostic, combat key hints. |
| `A/Scripts/HotbarView.cs` | `FillOcular`: the HUD's cells (the field pack's strip keeps `Fill`). |
| `A/Scripts/Map/MinimapView.cs` | The survey disc. |
| `A/Scripts/BurnZones/BurnHud.cs` | Heat and dose as vitals rows, expedition cards, the inspection card in the scan card's place, centre read-outs. |
| `A/Scripts/Npc/BarkCaptionView.cs` | Kit lettering on the caption. |
| `A/Tests/Editor/OcularHudTests.cs` | Tests for the pure parts and the subtree. |

## Regions (1920 x 1080 panel units) and their data

| Region | Element | Shows | From |
| --- | --- | --- | --- |
| Top left | `oc-mark` | ASHFALL wordmark; `TIR // THE WARD` (or `OUTER BERMS`, or the burn zone's title); `LATTICE · NCU used / total · DEGRADED / SURVEY / TACTICAL (· LEGACY)` | `BurnZone.Current`, `PlayerCombat.InBerms`; `LatticeModel.CapacityUsed/CapacityMax`, `Tier(Minimap)` (0 degraded, 1 survey, 2+ tactical), `Has(LegacySignal)` |
| Top centre | `compass` | 640 px tape, one tick per 15° (2.5 px/°, `TickRuler.Position = heading / 15`), cardinal letters, pointer; heading `314°` and place label under it (group CompassDetail: they collapse while asleep, and the box is 640 x 40 then, 640 x 84 with them or with the centred label, class `oc-compass--tall`); site marks in three shapes (site open diamond, waystation filled diamond, gate square), the tracked diamond and the label of whatever is centred (`compass-poi-label`) | camera yaw; `BermsCompassPoint.All` (Berms only); `Journal.Tracked.target`; nearest place the map shows within reach (`WorldMap.Places`, `Shown`) |
| Under the compass | `radio` | speaker and line | `session.RadioLine` |
| Top right | `oc-status` | sun or moon, local time, weather word, `ANCHOR LINKED / SYNCING / OFFLINE`, signal state with a bar glyph | `CityTimeOfDay.Hour/SunVisibility`; `WeatherConditions.State` (only while a weather director publishes); `implant_wrist` fitted, `CityState.LatticeBoot`; `Sensors.SignalActive` (REMOTE NODE), `Has(LegacySignal)` (LEGACY SIGNAL TRACKED), discovery `signal:identity_conflict` without the module (SIGNAL UNRESOLVED), else SIGNAL QUIET |
| Right, upper | `chat` | communications feed: the newest log lines, each fading after 9 s (4 at most); the COMMS heading only over lines | `session.Log`, `LogRevision` |
| Right, under the feed | toast | salvage and experience lines | `CraftingSession.Collected`, `PlayerCombat.ExperienceAwarded` |
| Left, upper | `objective-box` | `TRACKED // TITLE`; diamond and the current instruction (its first line); the instruction's further lines as rows (`oc-mission-lines`: a field order's checklist `Any servo 0/1`, ticked when the count is met; at most four rows, the fourth `+ n more in the journal (J)` when there are more); up to three journal steps round the current one, only when there is no checklist; `OPTIONAL` with up to two active side errands (one beside a checklist); `done / steps · J journal` and a mark per step. With nothing tracked, Full mode shows the line `No mission tracked. Press J to open your journal.` | `QuestJournal.Tracked` (`title`, `objective` or the current step, `steps`, `StepsDone`); `Missions` with id `errand:` and `Active`. `OcularHud.ObjectiveText` (the whole instruction) wakes the detail when any line changes |
| Left, middle | `identity` | VITALS: vitality and nano as numbers with four-segment meters; in the Berms heat and nanite dose rows (BurnHud); in Medical the block expands (`oc-medical`: taller rows, longer meters, amber heading) | `Health.Current/max/Fraction`; `PlayerCombat.Nano`, `Stats.nanoMax`, `Overclocked` (bright meter); `Expedition.Heat`, `Dose`, `rules.heatHurtAt` (the heat meter's critical line), `Burning` |
| Under the vitals | `burn-departure`, `burn-risk` | expedition brief at the gate; outside: zone and state, load, treatments | `Expedition`, `BurnZone.Current` (unchanged text) |
| Left, lower | `minimap` | survey disc (round scope, ring, N/E/S/W ticks), bearing (`N UP`), place, position in world metres (`TIR +12, -34 m`), status line; anchored 132 px above the bottom (clear of the level plate and the Left Alt buttons); on a panel under 1000 units tall (`oc-short`, e.g. 1920 x 800) the scope shrinks to 150 px and the coordinates go | `Tier(Minimap) > 0` as before; shown in play and beside an open Anchor application (not over the full map) |
| Bottom left | `xp-row`, `level-up-badge` | `LV n`, `XP x / per`, a line meter; the badge while points wait | `CharacterModel.Level/Experience`, `Data.experiencePerLevel`, `AttributePoints`, `SkillPoints` |
| Bottom centre | `quickbar` > `hotbar` > `slot1`..`slot10` | cut-frame cells (fill `bg-cell`, selected `bg-raised`): key number, the item's own picture (catalog icon class), its name under it in small capitals (weapons by kind, items by `hotbarLabel`, programs by their label: a Bandage and a Medkit, or two programs, share a picture), the carried count top right; selected = bright outline with corner marks; unmounted = amber outline and dimmed art; empty count = red count and dimmed art | `HotbarView.Describe` (unchanged) |
| Bottom right | `oc-needs` | ENERGY (nano %), HYDRATION, NUTRITION, CARRY (`34.2 / 60.0 kg`) with line meters; low rows amber, empty rows red, meters pulse | `PlayerCombat.Nano`; `PlayerSurvival.Model.Water/Food/WaterLevel/FoodLevel` (rows hidden when survival is off); `Expedition.CarriedKg/CapacityKg` |
| Above the needs, armed | `oc-weapon` | the weapon's picture, name, shots left in the shared charge `n / per SHOTS`, a charge meter, `AUTO` or `SEMI`, rifle rounds (`AP 18`, or `STD · none`: it still fires), `COND 65%` or `JAMMED` | `Loadout.WeaponName/ItemId`, `Nano / Stats.nanoPerShot`, `Automatic`, `ActiveWeaponUsesAmmo`, `ActiveAmmo/ActiveAmmoCount`, `Loadout.Durability/MaxDurability/Jammed`. No magazine or reserve: the game has none. |
| Above the needs | `key-hints` | armed: key caps RMB Aim, LMB Fire, C Dodge, V Shove, Q EMP (cooldown), X Overcharge (state), T Ammo; in Full mode or with Left Alt: J Journal, Tab Anchor, Esc Pause (`hint-pause` is the button) | `PlayerCombat` verb timers, `FormatAmmoHud` |
| Right column | `oc-right` | the scan card (or the burn inspection card), the returns and the notice stacked in that order from y 300, so none covers another; the column ends above the key hints (bottom 228), or above the weapon block while armed (`oc-armed`, bottom 340) | |
| Right | `notice` | amber notice plate (warning icon, NOTICE, text) | `session.notice` |
| Right | `oc-scan` | scan card (see Scanning) | the look-at selector |
| Right | `oc-returns` | (collapsed while empty) SENSOR RETURNS: HOSTILE n, UNAWARE n, up to three salvage caches and burn zones with distances | Tactical Sensor only (`Tier(Minimap) >= 2`), within `SensorRange`, measured as `LatticeSensors.InRange` |
| Middle | `oc-reticle`, `oc-hit-mark`, damage arcs, `oc-world` | reticle while armed (tighter when aiming); hit / critical / kill marks (different shapes, not colour alone); damage arcs toward attackers; enemy bars; the tracked world mark (`checkpoint-guidance`: label, gold diamond, distance; edge-pinned with a caret toward the turn); target brackets | as before (`HitMarkerState`, `HurtFrom`, `FeralDroid.Active`, `Journal.Tracked`) |
| Middle | `nametags` | compact tags on a lozenge: a small diamond, the name, and the role once met (`Not yet met` before); the amber `!` for a city-visit colonist still to meet | `npc:` discovery or `Spoken`; `countsForCityVisit` |
| Low centre | `bark-caption`, `interaction` | bark captions; the prompt as a key cap and its words (`E · Talk to Mira` reads [E] Talk to Mira, `Hold E · Cut …` reads [E] Hold · Cut …); a prompt that names no key (`Picked clean · …`, `Pump room · stripped`) is words alone, with no key cap | `BarkDirector`; `session.Prompt` (text unchanged, split for display only) |
| Bottom left, Left Alt | `top-actions` | Field pack, credits, Journal, Pause buttons | drawn only while Left Alt is held in play |
| Screen | `oc-frame`, `oc-vignette`, `oc-edge-*` | screen-edge polylines and side gauges (vector, halo, no band); the hotbar base squeezes toward the centre on panels narrower than 16:9 so it stops short of the corner plates (`OcularFrameLines.BottomSqueeze`); corner falloff (generated texture, 0.55 by day, 0.30 at night from `SunVisibility`; a quarter of that with the Anchor up); red edge for low vitality (heartbeat), for food or water empty (slower, fainter: `CombatHud.NeedWarning`) and the hurt flash | `CityTimeOfDay.SunVisibility`; `VitalityWarning`; `OcularHud.NeedEmptyShown` |

## States (OcularContext; Adaptive mode)

Priority: Device, Medical, Combat, Scan, Navigation, Exploration.

| State | When | What changes |
| --- | --- | --- |
| Exploration | default | frame, compass tape, hotbar, the one-line mission (no padding, `oc-mission--line`); the mark, status, level, needs, returns and the compass's heading and place wake for 6 s when they change (sector or link, hour or weather or signal, XP, a 10-point energy or 5-point food or water step, a level change, half a kilogram, the returns tally, the place); the vitals, mission detail, feed and key hints keep their AdaptiveHudModel timing |
| Navigation | a tracked target within 60° of the view, more than 8 m away, while moving | the world mark grows (`oc-emph`), the heading and place stay up, the compass label holds the target and distance |
| Scan | the selector has settled on a target, or the inspect key (Z) is held | scan card and brackets (or the burn inspection card) |
| Combat | weapon drawn, hurt within 6 s, or a droid engaged within 32 m | weapon block, needs, returns; mission recedes to one line at 0.42; mark, status, level, mission detail and the heading and place go |
| Medical | vitality at or under 35 %, or food or water empty | the vitals expand (`oc-medical`); needs held, mission detail goes; the meters pulse at Low and Critical (a steady highlight with Reduced Motion); the edge warning (vitality heartbeat, or the slower need edge when food or water is empty; the row's word and colour say which) |
| Device | a personal application (the Anchor) is open | the edge groups (mark, status, mission with detail, vitals, survey, level, hotbar, needs, compass) stay; the middle (nametags, marks, reticle, scan, weapon, hints) goes; groups the projected surface lies over are hidden by CityHud's Anchor occlusion; the heading and place under the compass go; the right-hand corners, side band, gauge and side boxes go (`OcularFrameLines.Quiet` drops the middle-right runs), because the HUD panel draws over the workspace; the left ones stay as in play (concept 1) |

Full mode: every group that has something to show is on (weapon only when drawn, scan only with a target, returns
only with returns, the Left Alt buttons only with Left Alt). Windows that are not the Anchor keep the edge groups up
behind the shade, as before. The lower-third conversation hides every group in both modes. At the Steady Hands bench
only the mission's one line stays (top right, as before; no frame, steps or checklist, and the box is capped at 450 x
128 px so it stays inside `AssemblyHud.Covered` "Field Notes", x 1448-1904, y 16-148) with the caption band. The Lattice boot reveals frame, mark and
vitals, then compass and status, then the mission, then hotbar, needs and level.

The six AdaptiveHudModel panels keep their timings and their QA ids; each times the group that took its place
(Identity: vitals; FieldNotes: mission detail; Log: feed; KeyHints: key hints; Hotbar; Compass). Opacity is the
panel's alpha times the state rule's. The HUD still cannot hold keyboard focus in play (`HudUnfocusable`, `GuardPlay`).

## Scanning and knowledge (ARCHITECTURE 4.4)

The selector samples five times a second: colonists, living droids and organics, salvage caches and heaps (Tactical
Sensor only), crafting stations, Field Lattice Terminals, all within `LatticeModel.SensorRange` (colonists 40 m,
stations 25 m, terminals 30 m at most). A candidate must sit within 0.11 of the view height of the centre (wider for
big bodies); the nearest wins; one line-of-sight ray each for up to three; it settles after 0.22 s and lets go 0.7 s
after nothing is under the gaze. The card refreshes four times a second; the brackets follow the target's projected
bounds every frame and close in when it is new (`Bracket.PlayLock`).

| Target | The card says |
| --- | --- |
| Colonist not met | the name (public); Not yet met (or City visit · not yet met); no role or services (review-2) |
| Colonist met (`npc:<id>` discovery or `Spoken`) | name, role; SERVICES only those the dialogue offers now (walks the conversation from its opening through the choices whose conditions hold: `shop` gives the counter's lists, `fabricator` Workbench, `lease_home` Housing) |
| Droid without Threat Analysis | Unresolved contact; Threat Analysis offline; STATUS Hostile or Unaware |
| Droid with Threat Analysis | name; kind (`Walker machine · ranged`, `Organic · melee`); LEVEL; THREAT Low / Moderate / High (relative to the player, `DroidThreat.Tier`); STATUS in words; WEAK POINT only once that kind has a `scan:<kind>` discovery (never for organics) |
| Salvage cache | Salvage cache; Contents unread; SIGNATURE (the glow everyone can see). Nothing about the contents, not even the stack count: contents only after it has been opened (the loot window) |
| Heap, carcass, strongbox | its name; Search with E; STATE Ready or Picked clean · n min |
| Station | its sign (title, subtitle) |
| Field Lattice Terminal | its name; LINK Linked or Locked |
| Hazard | the existing burn inspection card (hold Z), in the scan card's place |

Enemy bars follow the same gate: without Threat Analysis they read CONTACT with a neutral bar (no name, no tier
colour); with it, the name, the tier word and the tier colour.

## Names kept, names removed

Kept on the element that still means the same thing: `hud`, `identity`, `compass`, `compass-track`, `compass-tracked`,
`compass-poi-label`, `objective-box`, `objective-title`, `objective`, `progress`, `progress-marks`, `top-actions`,
`inventory-button`, `notes-button` (tooltip `Open journal · J`), `pause-button`, `credits`, `notice`, `radio`,
`radio-text`, `radio-speaker`, `nametags`, `nametag-<npc id>` (class `nametag`), `bark-caption`, `bark-speaker`,
`bark-text`, `interaction` (Button), `chat`, `chat-heading`, `log` (now the feed's container), `quickbar`, `hotbar`,
`slot1`..`slot10` (Buttons), `key-hints`, `hint-pause`, `survival-row`, `food-bar`, `water-bar`, `food-label`,
`water-label`, `xp-row`, `xp-bar`, `xp-level` (`LV n`), `xp-value` (`x / per`), `level-up-badge`, `minimap`,
`minimap-title`, `minimap-viewport`, `minimap-bearing`, `minimap-status`, `burn-risk`, `burn-departure`,
`lattice-signal-diagnostic`, classes `checkpoint-guidance`, `loot-toast-line` (with the rarity classes),
`search-progress-label`, `nametag`, `nametag--quest`, the hotbar cell classes (`empty-slot`, `weapon-slot`, `selected`,
`slot-depleted`, `slot-unmounted`). New: `oc-right` (the right column holding `oc-scan`, `oc-returns` and `notice`),
`oc-mission-lines`, classes `oc-compass--tall`, `oc-mission--line`, `oc-medical`, `oc-armed`, `oc-short`,
`oc-slot--named`, `oc-step--note`, `oc-mission-more`.

Removed: `vitals`, `xp-meter`, `log-scroll` (no scroll view), `chat-footer`, `mark0`..`mark3` in the UXML (marks are
built in code with the same names), the `.vital-bar`, `.nano-bar` and `.vital-value` classes (vitality and nano are
`oc-vitality-*`, `oc-nano-*`), the `panel` class under `#hud`, the hotbar cells' `keycap`, `item-art`, `slot-label`,
`slot-count` classes (the pack strip keeps them through `HotbarView.Fill`), the static district title and subtitle,
`identity-title`, `insignia`, the old `.enemy-bar*`, `.lattice-threat`, `.crosshair*`, `.hit-marker*`, `.damage-dir*`,
`.loot-toast`, `.search-progress*`, `.burn-*` card classes (replaced by `oc-` classes). `#lattice-field-ncu`
(LatticeShell appends it to `identity`) is hidden: the link line shows the NCU.

QA: `snapshot.json` `hud` keeps every key and adds `hud.ocular` = `{state, focus{kind, heading, title, subtitle,
distance, rows, name}, groups{group: opacity} (with `compassDetail`), shown[], returns, droidEngaged, needEmpty,
objectiveLines}`. `hud.playtest.xp.bounds` is the level plate's bounds, `xp.hud` the HUD's (the plate lies inside it),
`xp.badgeBounds` the LEVEL UP badge's, `xp.identity` the vitals block's.

Saved window offsets: the ids the ocular layout moved (`CityHud.OcularRelocated`: identity, compass, objective-box,
chat, notice, radio, quickbar, top-actions, interaction, key-hints, minimap) have their old `AthenHill.HudLayout.v1.<id>`
offsets deleted once (flag `AthenHill.HudLayout.ocular-20261124`); later drags are kept.

## Capturing each state through the QA bridge

Launch with `--athen-qa <dir>`, a save past the primer (`showcase_qa.kit_save`). Read `snapshot.json` `hud.ocular`.

| State or value | How |
| --- | --- |
| Interface mode | `{"action":"interfaceMode","mode":"full"}` or `"adaptive"` |
| Time of day | `{"action":"timeSet","hour":13}` (or `dev.time.set {hour}`); 20.5 for night |
| Weather | `{"action":"dev.weather.set","state":"front","instant":true}` (states: calm, breezy, gusting, buildup, peak, clearing, front); `dev.weather.reset` |
| Vitals, Medical | `{"action":"damage","amount":70}` (vitality under 35 %); `{"action":"heal"}` |
| Food and water, Medical | `{"action":"dev.survival.set","food":0,"water":20}` |
| XP and the level badge | `{"action":"dev.ui.xp","amount":100}` |
| Combat (weapon block, reticle, hints) | a carry mount fitted (`dev.item.grant` then `dev.carry.equip {itemId, slot}`, as the native checks' kit saves do), then press 2 (pistol) or 1 (rifle) in the Outer Berms (`{"action":"goto","landmark":"..."}`) |
| An enemy encounter | `{"action":"dev.encounter.activate","key":"..."}` (tutorial and field-order encounters) |
| Tracked mission, Navigation | J, pick a mission, T (real keys), then walk toward it; the compass label and the world mark show it |
| Scan | look at a colonist (`goto` a shop counter landmark, `cameraYaw`, `cameraPitch`) and wait 0.3 s; `hud.ocular.focus` |
| Returns and the threat card | grant and install the Tactical Sensor chip (Field Supply, F1), then go to the Berms |
| Device | Tab (Inventory), F1 (Diagnostics), J, L |
| Reduced Motion | the pause menu's `reduced-motion` button |
| A frame | `{"action":"capture",...}` as the other native checks |

## Not verified

Nothing has been drawn in a running game. In particular: every position and size (taken from the concept
specifications and then moved to fit the kit's type sizes), how the corner falloff reads over 13:00 sand, whether the
halo is strong enough on bright ground, the scope ring over the survey picture, the hotbar cells' fill and whether a
14 px name fits under the picture (long program names end in an ellipsis), the reticle and hit mark shapes, the
brackets' fit on droids (bounds are an estimate from feet to the bar anchor), Larger Text and the small-window rules at
1280 x 720 (including the combined small-window Larger Text steps), `OcularFit`'s measured widths (it uses
`TextElement.MeasureTextSize`; off a panel nothing is measured), the right column and the survey disc at 1920 x 800 and
1440 x 1080, the backings' alphas (board alphas converted for linear blending with `1 - (1 - a)^1.66`, fitted to the
kit's three published pairs, not measured), frame cost (the compass ruler repaints while turning; the selector samples
at 5 Hz).

Quiet HUD coverage, as the native check counts it (the visible boxes of `identity`, `compass`, `objective-box`,
`top-actions`, `radio`, `chat`, `hotbar`, `notice`, `interaction`, `key-hints`), estimated for Adaptive Exploration with
a tracked mission. 1920 x 1080: compass 640 x 40 (heading and place asleep), the one-line mission about 340 x 26, hotbar
696 x 70: about 4.0 %. 1280 x 720 (small-window letter sizes): compass 640 x 48, mission about 420 x 32, hotbar: about
4.5 %. While the heading and place are awake the compass box is 640 x 84 (about 2.6 % on its own), so a capture taken
within 6 s of a place change or in Navigation reads about 5.4 % (Full mode shows every region by design and is far
above 5 %). Not measured.

## Known gaps

- Map destination: there is no destination API in this tree (WorldMap has none; Codex's branch had one). The world mark
  shows the journal's tracked target only.
- Native checks that assumed the old layout (files in `unity/tools`, not this task's to change; for their owner):
  - `check_playtest_ui_native.py` lines 100 and 105 assert the XP row lies inside `identity`. The level plate is now its
    own group at the bottom left: check instead that `xp.bounds` lies inside `xp.hud`, and that `xp.badgeBounds` sits
    above the plate.
  - `check_ui_reference.py` line 84 reads `els['log-scroll']` and `els['chat-footer']` (both removed: the feed has no
    scroll view or footer) and line 88 wants the log's font size at 20 or more (`log` is now a container; its lines are
    14 px captions, `oc-comms-line`). Retire those assertions or point them at `oc-comms-line`.
  - `check_hall_district_city_loop.py`'s quiet-coverage sum: see the estimate above; it should pass when the capture is
    quiet (no place change in the last 6 s).
- Sounds for scan lock, warnings and level up are not wired (not this task's files).
- In a burn zone on a short panel (1920 x 800) the burn cards under the vitals may reach the shrunk survey disc.
