# Play HUD review against concept 2 (review-2, 24 November 2026, about 23:50)

Art-direction review of the play HUD by an agent that built none of it. Nothing in the game was edited and no Unity
job was run. Judged on frames from the game beside the concepts at the same scale (one concept pixel x 1.148 = one
1080p pixel), with crops, enlargements and sampled pixels.

## Frames used

| Set | Build | What |
| --- | --- | --- |
| `native/hud4/run/*.png` (+ `run-tactical/`) | `inv4b` (22:19), carries every HUD edit | the builder's 28 states, 1920 x 1080 and 1280 x 720 |
| `native/shot-check3/run/*.png` | `shot5` (23:12), latest player | Device state with the final Anchor pose, 1080p and 720p, 13:00 and 20:30; Play before and after the Anchor |
| `concepts/concept-2a-ocular-hud.png`, `concept-1-first-person-anchor.png` | | scaled to 1920 wide: `review-2/hud/c2a-1080.png`, `c1-1080.png` |

`native/` = `~/.local/state/ward-programme/ashfall-interface-20261124/native/`. The Device frames in `hud4` show the
older Anchor pose; Device findings below use `shot-check3`.

## Verdict

The layout now reads as concept 2's: mark, mission with bracket and rule, compass, status box, vitals block with
figure, scan card, needs, hotbar and level plate all sit where the concepts put them, at the right sizes (table
below), and Device state leaves the workspace clear at 1080p and 720p. What still breaks the picture: two droids'
enemy bars print on top of each other; the tracked world mark is pinned on the opposite side to the compass; a target
on screen beyond 60 m loses its world mark (so Navigation shows nothing); the screen edge has no lens (corner arcs, a
straight gauge and side boxes that cross it); the weapon block shows a small colour photo (the rifle is a sliver);
at 13:00 the small lettering in the vitals, mission, level, key hints, threats and the interaction prompt sits at
1.5-2.3:1 over sand; an empty block outline stays at the bottom right in Adaptive; Larger Text and 720p strike lines
through the needs rows.

## Measured against concept 2 (1080p, uniform scale)

| Region | Concept 2 / concept 1 | Ours (layout bounds) | Reads |
| --- | --- | --- | --- |
| Wordmark | 84,20, 294 x 24, thin strokes, tracking about 1.75 x cap | 84,20, 214 x 24, bold, tight | size right, weight and spacing not |
| Sector line | right-aligned under the mark, x 186-366, cap 8, warm grey `#9a948f` | left at 84, cap 10, cool grey | minor |
| Mission | 63,161, 288 x 95 | 64,150, 340 x 250 (three-line instruction, checklist, two errands, progress) | structure matches; height is the real text |
| Threats | 63, about 557-642, 156 x 85 | 64,414, 340 x 84 (Tactical Sensor) | matches |
| Vitals | 512 x 108 (bottom left; ARCHITECTURE moved it) | 64,414 (512 with threats), 436 x 112 | matches |
| Compass | 702-1216, labels cap 12.6 `#d6f6f9`, baseline `#93dbde` 2 px | 640-1280, cap 13 `#ecefea`, baseline `#8ce6ec` 3 px | close (labels a little whiter) |
| Status | 1600-1864 x 11-66 (264 x 55), solid signal bars 23 x 20 | 1523-1864 x 12-74 (341 x 62; 385 wide with SIGNAL UNRESOLVED), outline bars 16 px | close |
| Scan card | 1557-1876 x 372-508 (319 x 136), portrait 106 x 93 | 1506-1876 x 300-455 (370 x 155), icon in the portrait frame | close; no portrait |
| Weapon | 1447-1861 x 958-1051, cyan line drawing 172 x 49 | 1388-1868 x 748-852 (above the needs, ARCHITECTURE); colour picture about 70 x 45 (pistol), 60 x 20 (rifle) | picture unlike |
| Reticle | ring 54, brackets +/-44 | ring 46, brackets +/-42 | close |
| Hotbar (c1) | 599-1293 x 970-1050 | 612-1308 x 980-1050 | matches |
| Needs (c1) | about 1530-1880 x 880-1060, icons about 22 px | 1532-1862 x 904-1056, icons 12 px | matches, icons small |
| Level (c1) | 72-458 x 989-1048 | 64-455 x 985-1045 | matches |

Sampled colours (20:30, ours / concept): vitals meter fill `#cffbff` / `#67f7f7` (ours paler), status outline
`#427379` / `#476163`, mission bracket `#7ac2c2` / `#8fdddc`.

## Legibility over sand at 13:00 (and 20:30)

WCAG ratio of the glyph core against the background inside the text box (`review-2/hud/contrast_batch.py`,
`huecontrast.py`); "darkening" is luma inside a backing against bare sand beside it (`fills.py`).

| Lettering (size at 1080p) | Frame | Contrast | Backing darkening |
| --- | --- | --- | --- |
| `HOSTILE` (18, red) | 1300-30 | 1.45:1 | none |
| `[E] Talk to Vex` prompt (18) and key cap | 1300-03 | 1.78:1, 1.66:1 | none |
| `0 / 1 · J journal` (14) | 1300-03 | 1.77:1 | mission 27 % |
| key hints `Aim`, `Fire`, `Dodge` (14) | 1300-07 | 1.8-2.3:1 | none |
| `VITALITY`, `NANO`, `/ 102` (14) | 1300-03 | 1.9-2.3:1 | vitals 28 % |
| `XP` (14) | 1300-03 / 2030-01 | 2.0:1 / 2.6:1 | level 41 % |
| `LEGACY NETWORK RESPONSE`, `IDENTITY CONFLICT` (18, amber) | 1300-16, 1300-17 | 1.8:1 | none |
| burn card `Load 27 / 30 kg`, `THE CINDERLINE · HOSTILE` (14) | 1300-30, 1300-17 | 2.1:1, 1.7:1 | none |
| for comparison: scan card, needs, hotbar cells, weapon block | | 4:1 and up | 72 %, 67 %, 60 %, 57 % |

At 20:30 every caption reads at 4:1 or better except `XP` (2.6:1). Concept 2's card fills are about 85-90 %, and
its left and right edges fall about 80 % in luminance; ours fall 48 % at the far left edge at 13:00 (y 700-860).

## CONTENT-v2 part 1, item by item, from the frames

| Item | State seen | Notes |
| --- | --- | --- |
| H1 feed over mission | done | feed 1400-1860 x 96-242, clear of the mission and the right column |
| H2 mission cut off | done | instruction whole (three lines), header at the label step, rows at the body step, top 150; backing weak (H3) |
| H3 dark under readouts | partly | scan card, needs, hotbar, weapon have fills; vitals, mission, level too faint; key hints, threats, burn cards, prompt none |
| H4 hotbar pictures | mostly | pistol, medkit, nano cell about 70 % of the cell; the field rifle about 35 x 10 px in slot 1; names gone, count bottom right |
| H5 level row | half | cyan, one right-aligned string, plate, amber chip done; the empty track is still hatched with the Low marker at its start |
| H6 edge arcs, compass baseline | half | baseline bright (done); sides are corner arcs plus a straight gauge plus side boxes, not the lens |
| H7 weapon block | partly | fill and numeral done; colour photo, not a line drawing; rifle tiny |
| H8 status box | done | signal glyph smaller and hollow |
| H9 wordmark | size only | 214 x 24 done; weight, tracking, sector line alignment and colour not |
| H10 compass lettering | done | |
| H11 vitals block | done | meter paler than concept; figure is the Implants page's X-ray skeleton, concept's is a line figure |
| H12 right column | partly | scan card and notice done; threats moved left; the RESOURCES (returns) card was never on a frame |
| H13 Device gauges | half | left kept, right removed although the workspace ends at x 1765 |
| H14 reticle | done | |
| H15 needs | done | |
| HD3 world mark over burn card | replaced by a new defect | the mark now avoids the columns but is pushed across the screen (finding hud-2) |
| HD7 place label over workspace | done | heading and place hidden in Device |

## The builder's "still different" list: what harms the likeness most

1. **Edge arcs** (hud-7): always on screen and the HUD's silhouette; the misplaced side boxes also read as stray
   lines. Most harm.
2. **Weapon line drawing** (hud-6): concept 2's biggest drawn element; ours is a small photo and the rifle a sliver.
3. **Scan card portrait** (hud-12): a placeholder look whenever something is scanned.
4. **Wordmark** (hud-17): same letter shapes; weight and spacing differ. Least harm of the four.
5. **Enemy bars overlapping** (hud-1): not a likeness question; it is broken lettering and comes first.

Two gaps not on the builder's list harm the likeness as much: the survey disc (hud-13) and the weak day backings
(hud-4).

## Findings, grouped by owner (most damaging first within the whole list: numbers give the order)

### hud

1. **Blocker: enemy bars overlap one another and the HUD.** 1300-30: two gunners' bars print over each other at
   x 375-555, y 47-85 (`MODERATEMODERATE THREAT`, `Feral gunnerFeral gunner droid`), beside the wordmark and under the
   compass. 1300-17: a `CONTACT` bar on hotbar slots 9 and 0 (x 1205-1260, y 978-990). 1300-16: a `CONTACT` bar on the
   compass detail beside `259°` (x 800-915, y 52-75). `CombatHud.cs:601` places each bar at `p.x-64, p.y-44` with no
   collision or column test. Change: after placing, sort visible bars by distance and lift a later bar above an
   earlier one when their rectangles overlap (or merge same-named bars within about 64 px into `2 x Feral gunner
   droid` with the lower health); keep bars out of the HUD groups' boxes (reuse `AvoidColumns` and clamp y to
   110-860 so they never reach the compass box, mark, hotbar or needs).
2. **Blocker: the tracked world mark is pinned on the wrong side.** 1300-16 and 1300-30: the compass marks the camp
   behind-right (`compass-tracked` class `edge-right`, x 1252, caret right) while `SCAVENGER'S CAMP ◇ 145 m` sits at
   the bottom left, x 540-760, y 868-940, caret down. Cause: `AvoidColumns` (`CombatHud.cs:524`) slides the pinned
   mark past `key-hints`, whose box is 1100 px wide (`Ocular.uss:244`, x 768-1868) though its visible keys span about
   500 px at the right; `marker.x = r.xMin - width - 8` puts it at x 540. Change: let `#key-hints` shrink to its
   content (right-aligned, width auto) or test the children's bounds; in `AvoidColumns` never move a pinned mark across
   the centre line: lift it above the blocking box instead.
3. **Major: an on-screen target beyond 60 m has no world mark, so Navigation shows nothing.** 1300-04 (Navigation,
   target straight ahead at 200 m per the compass): the world-mark labels are not visible. `CombatHud.cs:494`: on
   screen the mark shows only under `guidanceRange` (60 m), off screen it is pinned up to `edgeGuidanceRange` (400 m),
   so turning toward the target makes its mark vanish. Concept 2's A09 (gold diamond, `42 m`) is the centre of the
   frame. Change: show the mark at its projection whenever it is on screen and within `edgeGuidanceRange`, emphasised
   in Navigation.
4. **Major: day backings too weak; small lettering at 1.5-2.3:1 over sand** (table above). Vitals and mission
   backings darken sand 27-28 %, level 41 %; key hints, threats and burn cards have none. Change: give the vitals,
   mission, threats, level, key-hint row and burn cards the scan card's strength (`bg-panel`, at least 70 %
   darkening over 13:00 sand) with a feathered edge rather than a hard rectangle (at night the mission backing's
   rectangle edge is visible); raise the day side band toward concept 2's 80 % at the far edge; re-measure to 3:1 or
   better for the 14 px captions. `Ocular.uss`, `OcularHud.cs`, `OcularTextures.cs`, `CombatHud.cs`, `BurnHud.cs`.
5. **Major: the interaction prompt is the faintest line at noon.** 1300-03: `[E] Talk to Vex` `#eef2ec` on sand
   `#cca378`-`#daaf80`, 1.78:1; key cap 1.66:1. The 3 px halo is clipped by the fonts' SDF padding (KIT pitfalls), so
   it does nothing on sand. Change: a soft dark lozenge behind the prompt (a generated falloff, about 1.6 x the text
   box, alpha about 0.6 by day and 0.3 at night), the same behind nametags and the world-mark label. The lasting fix
   (SDF font assets with padding 18) is the design kit's, listed under other.
6. **Major: weapon block and hotbar weapon pictures.** Concept 2 A12 draws a cyan line drawing 172 x 49; ours shows
   the colour item picture, about 70 x 45 for the pistol and about 60 x 20 for the field rifle (1300-08), the same
   rifle about 35 x 10 in hotbar slot 1 (1300-07, also in the Anchor's hotbar strip). The game has two weapons. Change:
   draw each weapon as a traced cyan outline at about 170 x 50 with the halo (two paths traced from the items' own
   pictures or models, `weapon-scrap-pistol` and `weapon-field-rifle`, added to `icons.json` by the design kit); in
   the hotbar fit weapon pictures to their alpha bounds so the rifle fills about 70 % of the cell's width; raise the
   block fill from 57 % to `bg-panel`. `CombatHud.cs`, `HotbarView.cs`.
7. **Major: the screen edge has no lens.** Concepts 1 and 2 draw one continuous pair of arcs down each side with the
   gauge's lit segments on the arc and a faint glass side plate enclosing the lower lit segment. Ours: corner arcs
   that leave the frame, a nearly straight gauge band, and a tilted side box (left x 0-75, y 615-675; right
   x 1845-1920) that crosses the gauge above its lit segment, which reads as stray lines (`sidebox-c1-vs-ours.png`).
   Change: one lens arc pair per side from `concept-1-spec.md` 2.1 (F02/F03/F10) with concept 2's weights, the gauge
   band laid along the inner arc, the side box moved down about 45 px to enclose the lower lit segment with a faint
   fill, or removed. `OcularMarks.cs` (`OcularFrameLines`).
8. **Major: an empty block outline stays in Adaptive.** With the needs asleep (1300-02, 1300-04, 2030-02, the default
   mode) the slanted needs/weapon outline is still drawn at x 1455-1835, y 890-1063 around nothing
   (`adaptive-br.png`). Change: fade the block-outline runs of `OcularFrameLines` with their group's opacity; keep only
   the outer lens run when the group sleeps.
9. **Major: Larger Text and 1280 x 720 strike lines through the needs.** 1300-22 (Larger Text, 720p): the meters cut
   through the lower half of ENERGY, HYDRATION, NUTRITION and CARRY; 1300-20 (720p) and 1300-19 (Larger Text, 1080p):
   a frame run crosses the ENERGY row at mid height (y 593 at 720p, y 890 at 1080p) and the plate's slanted edge runs
   through the row icons. Change: row pitch from the label's line height at each scale, the meter under the label's
   descender, and the bottom-right frame run taken from the needs plate's real bounds; scale the row icons with the
   text (12 px now; concept 1 about 22 px).
10. **Major: a colonist's name is hidden by the tag and shown by the prompt.** `Colonist / Not yet met` stands beside
    `[E] Talk to Vex` (1300-01 to 1300-13, 2030-01, 720p); bark captions also print speaker names. Code:
    `OcularHud.cs:259-260` (tag) and `OcularFocus.cs:192-196` (card: `Unidentified colonist`). Nine native checks
    assert the prompt `Talk to <name>`. Consistent rule: **a colonist's name is public** (Ward is small; the prompt,
    captions and journal already use it); **meeting reveals the role and services**. Tag: name plus `Not yet met`
    (or `City visit · not yet met`); scan card: name, `Not yet met`, no role or services. The prompt stays as it is.
    ARCHITECTURE 4.4's first bullet needs the same wording (see other).
11. **Major: the centre sensor read-out floats on the target.** `LEGACY NETWORK RESPONSE` (1300-16, 1300-30) and
    `IDENTITY CONFLICT` (1300-17) in amber at y 360, centred (`Ocular.uss:339`), lying on the droid's bracket, 1.8:1
    over sand; the same words are in COMMS and the status box already says REMOTE NODE. Concept 2's centre holds only
    the reticle and the waypoint. Change: show it as the status box's signal word or as a notice, or under the radio
    caption (about y 180) with a backing; never at the reticle's height.
12. **Major: no portrait on the scan card.** Generic line icons (a person, a cross in a diamond) fill the 106 x 93
    frame where concept 2 has a portrait. With the game's own data: bake one still per talking colonist and resident
    (their face review cameras exist) and per droid kind (worker, gunner, lancer, Scrap Reaper, Post Sentinel,
    hounds), tinted into the palette, kept in Resources; show the still darkened and unlabelled for an unresolved
    contact; keep the icon for anything without a still. `OcularFocus.cs`, `OcularHud.cs` (the stills are art, other).
13. **Major: the survey disc shows the raw survey photo.** 1300-30 and 1300-31: an opaque olive-and-sand disc with a
    white arrow; concept 1's disc is dark teal with cyan street lines, a cyan arrow and a gold objective diamond
    (`survey-c1-vs-ours.png`). Change: once at load, remap the survey picture's luminance into the palette (dark
    `#041315` to `cyan-dim`) and add its edges as cyan lines; arrow cyan; the tracked target as a gold diamond on the
    disc; lift `N UP` off the ring's top tick. `MinimapView.cs`.
14. **Major: the XP bar still reads as a warning.** Cyan now, but the whole empty track is hatched (LineMeter's
    Critical hatch) with the Low marker at its start (1300-03, x 76-424, y 1028; also Larger Text). Concept 1 E07: a
    solid fill on a plain dark track. Change: `low = 0` and `critical = 0` on `xp-bar` (or a no-warning flag) so
    neither hatch nor marker draws at 0 XP. `CombatHud.cs`.
15. **Minor: Full mode keeps a ghosted multi-line mission in Combat.** 1300-07, 1300-16, 1300-17, 1300-30: the whole
    mission block (instruction, checklist, OPTIONAL, errands, progress) at 0.42 opacity reads at 1.4-1.9:1 over sand
    and smoke. Change: in Combat either full opacity or the one-line form, never a faded full block.
16. **Minor: the Berms compass is crowded.** 1300-30: twelve gold site diamonds on the tape, nearly the size and
    colour of the tracked one (`compass-berms.png`); concept 2 has one gold diamond. Change: sites as small dim
    `cyan-dim` marks (about 8 px), only discovered or within a few hundred metres; gold only for the tracked target.
17. **Minor: the wordmark is bold and tight.** 214 x 24, heavy strokes; concept 2's is thin with tracking about
    1.75 x cap over 294 px, its sector line right-aligned under it in warm grey. Change: place the letters with that
    tracking at the same cap height and right-align the sector line in warm grey; the thin weight needs a second
    wordmark in `wordmark.json` (design kit, other).
18. **Minor: vitals colour and figure.** Meter fill `#cffbff` against concept 2's `#67f7f7`; the figure is the
    Implants page's X-ray skeleton where concept 2 has a line figure. Change: meter fill nearer `#64f1f0`; an outline
    body vector from the design kit when one exists.
19. **Minor: COMMS repeats what is already on screen.** The radio caption's line appears in full in COMMS at the same
    time (1300-07, 1300-30: three wrapped lines), notices again as `System:` or `Map:` lines, and four identical
    `Dev: Weapon condition restored.` lines stack (1300-01). Change: hold a line back while the same text shows as a
    radio caption or notice; collapse identical lines to one with `x4`. `OcularHud.cs`.
20. **Minor: burn and expedition cards float in the playfield.** With the survey disc shown, BurnHud moves them beside
    the vitals (x 512-852, y 415-563) over the scene with no backing; `... 3 / Medkit` wraps with an orphan (1300-31).
    Change: keep them in the left column with a backing, shortened to one line when the disc is shown. `BurnHud.cs`.
21. **Minor: red on sand in THREATS.** `3 HOSTILE` `#ea594c` at 1.45:1; concept 2 has no red and colours HOSTILE
    cream; the kit keeps red for critical vitality. Change: `amber-text` word, white digit, on the block's backing.
22. **Minor: status box.** At 20:30 a street lamp shows through the fill behind `LINKED · SIGNAL` (2030-01); the box
    width follows the signal words (341-385 px, left edge 1480-1525); the signal glyph is 16 px and hollow against
    concept 2's solid 23 x 20 bars. Change: a fixed width, `bg-panel` fill, solid bars.
23. **Minor: the right gauge goes in Device state.** Concept 1 keeps both sides; the workspace ends at x 1765
    (1080p), so the right gauge and arcs at x 1840 and beyond can stay. `OcularMarks.cs`, `CityHud.cs`.
24. **Minor: the Medical red reaches mid-frame.** 1300-10, 1300-12, 1300-18: the red tint spreads across the whole top
    half (at 560,100: `#31291e` hurt only, `#4c2d22` low vitality). Change: confine it to the outer 150 px or so with a
    steeper falloff; Reduced Motion's steady form is right.
25. **Minor: a lone dash after the progress line.** `mark0` (228,380, 14 x 4) follows `0 / 1 · J journal` and reads as
    stray; concept 2's short amber dash belongs to the header. Change: drop it, or a labelled row of step ticks.
26. **Minor: scan brackets reach below the target.** 1300-30: bracket bottom at y 685, the droid's feet at about 585;
    1300-16: 640 against 580. Change: fit to the target's renderer bounds.

### rig, inventory, pages

No HUD finding. Device state was checked on `shot5` frames (1300-02, 1300-12, 2030-02, 1300-18 at 720p): no HUD
group lies under the workspace, the heading and place are hidden, the hotbar and needs sit below the hand.

### other

27. **Minor: the stray vertical line at the Lattice Jack court is not part of the HUD.** It is in Play before the
    Anchor ever opened (`shot-check3` 1300-01, `beamEdge` false), sits at x 228 in first person and x 275 in third
    person (HUD elements do not move between the two), has the same `#cbf7f7` by day and at night with no dark
    under-stroke (HUD lines have one), and appears in none of the market-gate or Berms frames; the layout has no HUD
    element there. Most likely an unlit cyan strip in the scene near the court. Find it with a pick from that camera
    in the Editor; finding 4's stronger vitals backing also stops it cutting through VITALITY.
28. **Minor: design kit and architecture follow-ups.** SDF font assets with padding about 18 (halo and glow are
    clipped today; findings 4 and 5); a thin second wordmark (17); two weapon outline paths in `icons.json` (6); an
    outline body vector (18); scan stills for colonists and droids (12); ARCHITECTURE 4.4's first bullet rewritten to
    "name public, role and services once met" (10).

## Not verified

- The RESOURCES (returns) card with salvage under the gaze; hit, critical and kill marks; damage arcs; the LEVEL UP
  animation; fades, wake timings and Reduced Motion as motion (stills only); 1920 x 800 and 1440 x 1080; a real
  3840 x 2160 screen; frame cost.
- Whether the stray court line is a scene object (finding 27 argues it from pixels, not from the scene).
- Contrast figures are pixel estimates (glyph core = brightest 6 % of the text box; background = the darker half);
  they rank the lettering, they are not a certified measurement.

## Scratch files (`review-2/hud/`)

`c2a-1080.png`, `c1-1080.png` (concepts at 1080p); region crops `tl-1300.png`, `tr-1300.png`, `regions` of the
builder are in `../hud/regions-day.jpg`; `edges-left.png`, `edges-both-c1-vs-2030.png`, `sidebox-c1-vs-ours.png`,
`topleft-arcs.png`, `compass-3.png`, `compass-berms.png`, `wordmark-c2-vs-ours.png`, `status-2030-vs-c2.png`,
`scan-cards.png`, `weapon-blocks.png`, `hotbar-vs-c1.png`, `level-plate-vs-c1.png`, `needs-1080-vs-c1.png`,
`needs-larger-720.png`, `needs-compass-720.png`, `larger-1080-bottom.png`, `adaptive-br.png`, `navigate-br.png`,
`droid-bars-threats-1300.png`, `droid-centre-1300.png`, `survey-c1-vs-ours.png`, `reticle-c2-vs-ours.png`,
`small-captions-1300fp.png`, `hotbar-prompt-1300fp.png`, `medical-pair.png`, `stray-*.png`, `sideband-edge.png`;
scripts `crop.py`, `texts.py`, `at.py`, `lum.py`, `contrast.py`, `contrast_batch.py`, `huecontrast.py`, `fills.py`,
`samples.py`.
