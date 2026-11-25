# Workspace review against concept 1 (review-2, 24 November 2026, about 23:50)

Reviewer: art director for the Anchor's workspace (built none of it; no game files edited, no Unity jobs run).
Target: concept 1's workspace (`concepts/concept-1-first-person-anchor.png`, spec `maps/concept-1-spec.md` 3.2) and
concept 2's weapon card (`concepts/concept-2-ocular-hud-and-device.png`, B26-B37). Punch list: `CONTENT-v2.md` part 2.

## Verdict

The Items page now has concept 1's structure: nine whole bar labels, the figure with worn kit on the left, a 5 x 3
backpack grid under its header, the card across the right column with a name, five weapon rows and two bars, the
footer clear of the beam's cut. Most of CONTENT-v2's layout defects are gone. It is still visibly unlike the concept
in three places: the figure is an opaque cyan statue in the colonist's live raised-wrist pose, not a translucent
hologram on a lit grid; the item pictures (grid cells and the weapon's turning view) are small and dark; and text is
cut at the workspace's edge (the footer's "Close" by the corner chamfer, the card's last row, "21 KIN…"). Outside the
Items page the workspace is not finished: the pack column on Equipment and Implants is broken, the Equipment preview
is a hole onto the world, the Implants page shows every Lattice core unit as a sheet of six armour pictures,
Diagnostics lists programs without names, and Journal, Map and Assistant are still the old green terminal with
lettering under 12 px.

## Frames used and method

| Frame | Build | What |
| --- | --- | --- |
| `native/shot-check3/run/1300-02-tab-first.png`, `2030-02-tab-first.png`, `1300-18-tab-720-bare.png` | **shot5 (23:12, latest, contains every edit up to then)** | Items page, consumable selected (Water Flask, Medkit), day, night, 720p |
| `native/shot-check3/run/1300-07-lattice.png`, `-08-journal`, `-09-map`, `-10-slate` | shot5 | Diagnostics, Journal, Map, Assistant |
| `inventory/captures/1300-inv-weapon.png`, `2030-inv-weapon`, `1300-large-inv-weapon`, `1300-720-inv-weapon`, `1300-inv-consumable`, `1300-app-*` | inv4b (22:19) | weapon selected (the only weapon frames), Larger Text, Equipment, Implants, Stats, Craft |

The workspace quad is the same on both builds (snapshot corners (913, 140) (1765, 110) (1766, 674) (899, 645) at
1080p). `CharacterLoadoutPanel.cs` (21:05) and `AnatomyLayout.cs` (21:08) were last changed before inv4b, so the
inv4b page frames show the pages after their review fixes. `ItemDetailsView.cs` and `Anchor.uss` changed at 22:29
(straight inspector leaders, narrower weight meter): those are in shot5, but no shot5 frame has a weapon selected.

- Rectified with ImageMagick `-distort Perspective` (`review-2/workspace/tools/rectify_review.py`): ours at its **true
  aspect** (870 x 563 units to 1000 x 647, `rect/rect-*.png`) and at concept 1's aspect (1000 x 759,
  `rect/rect759-*.png`); concept 1 from the spec's 3.1 corners at its own aspect (1000 x 759). Side by side at the same
  panel width: `rect/pair-true-*.png`. Note: the builder's `pair-*.png` stretch our panel 17 % vertically to concept 1's
  aspect, which makes our cells and boxes look taller than they are; the true-aspect pairs show the real shapes.
- Region crops at the same scale per panel width: `regions/<frame>/01-header … 10-worn-right.png`.
- Defect crops from the captured frames (not rectified), enlarged: `1080-*.png`, `720-*-1to1.png`, and one labelled
  sheet `defects-sheet.png`.
- Lettering on screen: `tools/measure.py` maps panel units to 1080p pixels through the homography of the four corners
  and gives each visible label's font size in screen pixels at its centre; it also flags labels a corner chamfer or the
  beam cut would clip. Backing colours: `tools/sample.py` (median of a box on the rectified frame).

## Region by region (ours shot5 / inv4b against concept 1)

| Region | Concept 1 | Ours | Read |
| --- | --- | --- | --- |
| Backing | blue-slate, rich: bar band #193c43, empty section #1d2e34-#16323c, header #2a454f, footer #243e46 (luma 43-64), a thin inner glow at the rim | sections #071c1e-#082628 (luma 22-32: darker, and green-teal rather than blue-slate); header gap #166467 and footer gap #1a5f5f (luma 80-84), rim luma 92-102: the inner edge light washes the header and footer bands. Day and night sample the same. Nothing shows through the Items page's sections by day | sand-through fixed; rim and bands too bright and too green; flat |
| Header | dark plate with slanted end, filled TAB chip, `// LATTICE INVENTORY`, big X box, header rule | A mark, `Tab` chip before `//`, ANCHOR (cyan) INVENTORY (white), telemetry `LINK DEGRADED · WARD · 13:00`, `NCU 2 / 6`; close box's top-right corner cut by the chamfer, X about 13 px and thin; no header rule seen | close; close box clipped |
| Application bar | 7 tabs, icons ~0.033 W, active filled #235B68 with inner glow, dividers | 9 whole labels, dividers, icons 22 units (0.025 W), active entry outlined but its fill barely differs from the band | close |
| Figure | translucent cyan body with bright edges and line detail, front-facing A-pose, 0.52 H (343 units at 870 W), on an ellipse and a lit perspective grid that runs into the beam | solid, evenly lit cyan statue; the live colonist's current pose (left forearm raised across the chest, as when reading the device), three-quarter turned; 272 units tall (79 % of the concept's); two thin rings under the feet; no grid | **unlike the target** |
| Worn-kit boxes | 7 boxes 63 units, item pictures ~75 % of the box, drawn in the hologram's grey-cyan | 11 boxes ~56 units, gaps ~8 units (fixed), colour pictures ~50 % of the box, empty slots show a readable glyph (fixed), socket pips as grey squares | acceptable |
| Leaders | orthogonal runs and 45° bends, ending on the body part | straight diagonals; the sling, belt and boot leaders cross the torso and legs; the gloves leader ends in empty air beside the figure | not done (W7) |
| Pack header | BACKPACK, 24 / 40 SLOTS, bag icon, KG, underline | BACKPACK, 21 / 40 SLOTS, **`21 KIN…`** (both builds), bag icon, `38.7 / 30 kg OVER` amber, an amber line meter with an end triangle; no underline | cut text |
| Search and chips | none in concept 1 | one tools row: search, ALL (active), SUPPLIES, SALVAGE, REFINED, MODS, sort and list icons | done (W6) |
| Cells | 5 x 3, 0.1036 W x 71 units, pictures ~60 units (0.069 W) filling ~75 % | 5 x 3, 0.103 W x 52 units (73 % of the concept's height), pictures ~38 units wide and ~26 tall (64 % linear, ~40 % area); counts good; coloured condition/rarity underlines | pictures too small |
| Selected frame | #B6FCFA 2 px outline, #0E3F3F fill, ~6 px glow | white 2 px outline, cell fill unchanged, no glow | minor |
| Hotbar strip | none (the HUD hotbar shows below the workspace in concept 1) | two rows of five under the figure, cells ~24 px tall at 1080p, pictures 12-17 px (the rifle a speck), 8-10 px at 720p | readable as numbers only |
| Card, consumable (shot5) | (concept shows a weapon) | name, kind, IN PACK chip, Lock; picture box with the item; WATER bar +35 inside the card; `2 carried · Common` repeats RARITY COMMON; the price line in amber; **last row `Weight 0.65 kg each` cut mid-glyph** at the card's bottom (day, night, 720p) | heading fixed; last row cut |
| Card, weapon (inv4b) | name + kind, PRIMARY chip; turning view 0.32 W grey bright metal (concept 2: about 0.55 of the card, bright); five rows with 1 px dividers; three mod boxes | name + kind, WORN · PRIMARY, Unequip; turning view box 243 x 71 units but the rifle drawn ~158 units (0.18 W), warm and dark; `MOD SLOTS (1/2)` and `RARITY UNCOMMON` sit on the rifle; five rows (no dividers, ACC without %), RECOIL and CONDITION bars; BARREL and NANO CELL boxes; the barrel's leader runs along the top of the NANO CELL box and up to a dot past the muzzle, so it reads as the nano cell's; facts scroll 0 units tall | rows right; view small and covered |
| Footer | Equip, Compare, Mod, Drop, Esc Close at the label step, band #243e46 | credits and carry in amber (good), one item verb (`3–0 Hotbar` or `↑↓ Slot`), `Tab Esc Close` with **"Close" cut by the bottom-right chamfer** in every frame and every application; a stray underline under `Tab Esc Close`; band lifted by the edge light | cut text |

Lettering at 1080p (homography, shot5 Items page): smallest 12.5 px (bar captions at the far top-left), every item
label 12.5-21 px: **the 12 px floor holds on the Items page**. At 720p the same captions are 8.3-9.5 px: legible but
soft (SHOT-v2 4 accepts this). Map, Journal and Assistant use 12-unit lettering: 10.9-11.9 px at 1080p (under 12).

## Punch list part 2, judged on the frames

| Item | State on the frames |
| --- | --- |
| W1 grid a sliver | **Done**: 5 x 3 in view, cells 0.103 W. Item pictures still ~64 % of the target size (open) |
| W2 card squeezed, no name, overlapping | **Done** at normal text (spans u 0.39-0.98, name shown, nothing overlaps in the heading, values inside). Open: rarity still over the picture (W2.5), last row cut, Larger Text `Primary …` |
| W3 figure | **Partly**: larger, rings under the feet. Not a hologram (opaque, no edges), live raised-wrist pose, no floor grid |
| W4 backing | **Done for the sections** (no sand through the Items page). Bands and rim too bright (rig edge light). Other applications still show the world through |
| W5 bar labels | **Done** (nine whole labels, dividers, icons for inactive entries under Larger Text). Icons smaller than proposed |
| W6 furniture | **Done**: one tools row, summary line gone, strip under the figure |
| W7 worn boxes | **Partly**: gaps and readable empty glyphs done; leaders still straight, crossing the body, one ending in air |
| W8 header | **Done** (chip before `//`, telemetry separated). Close box clipped by the chamfer |
| W9 weapon inspection | **Partly**: five rows, two bars, mod boxes, a turning view that now shows. The view is small, dark and under two captions; the leader routing misleads; the requirements and description cannot be reached |
| W10 footer | **Partly**: label step and 22-unit caps. One item verb instead of four; "Close" cut |
| W11 pack header | **Partly**: amber over capacity done; no underline |
| WD1 labels cut | Fixed |
| WD2 no item name | Fixed |
| WD3 heading overlap | Fixed at normal text; Larger Text cuts the kind (`Primary …`) |
| WD4 facts label over value | Fixed |
| WD5 value outside the card | Fixed |
| WD6 grid 28 units | Fixed (Larger Text: one row again) |
| WD7 touching boxes | Fixed |
| WD8 telemetry one phrase | Fixed |
| WD9 leading hint cut | Not seen (FitHints keeps whole hints); the trailing "Close" is cut instead |
| WD10 HUD place label over the corner | Not seen on these frames |
| WD11 sand through the lower right | Fixed on the Items page |

## The other eight applications (one capture each)

| Application | Frame | Broken? | Old green terminal? |
| --- | --- | --- | --- |
| Equipment | inv4b | **Yes**: pack column broken (chips stacked down the right of the search, over the column border, grid pushed down and cut); the weapon preview column is a hole onto the world; the skills note under DMG / RPM / RANGE is clipped to a dotted strip | No (kit look) |
| Implants | inv4b | **Yes**: the same pack column; HEAD, EYE and WRIST boxes and the inspector picture show the equipment atlas (six armour pictures) for the Lattice core units; `LATTICE CORE · NEURA` cut | No; the x-ray body reads closer to concept 1's hologram than the Items page figure does |
| Stats | inv4b | Partly: no section fill (the world shows through the whole body), CARRIED meter red, last row cut, RANGE column empty | No |
| Craft | inv4b | Partly: schematic pictures tiny in wide cells, red hatched bars, `11 KNOWN · 1 REA…`, part names cut (`ANY CAPACI…`, `WOUND COP…`, `ANY TIER-O…`), description's last line cut | No |
| Map | shot5 | No | **Yes**: green buttons and rows, green labels; lettering 10.9-11.9 px; the right column has no fill |
| Journal | shot5 | No | **Yes**: green tabs and list rows, green text, orange section labels; lettering 10.9-11.8 px; the world (wall, a person, carts) through the right column |
| Diagnostics | shot5 | **Yes**: software rows have no program or module names (KIND, NCU, STATE only); Install / Unload buttons run past the panel's right edge (`Ins…`, a second cut column); ports overlap a scan figure about 45 units tall in a 300-unit section; `NEURAL LINK+2 NCU` without a space; the world through the left section | No (kit look) |
| Assistant | shot5 | No | **Yes** in part: green field, buttons and question text, its own body face, orange headings; 12-unit lettering at 11.6 px; a large grey scroll thumb |

## Findings by owner

Severity: blocker (broken, or plainly unlike the target), major, minor. Numbers are the overall rank (1 = most
damaging); 28 findings. Ranked order across owners: 1 figure (inventory), 2 Implants atlas (pages), 3 pack column
(inventory), 4 green applications (other), 5 Diagnostics (pages), 6 preview hole, 7 chamfer cuts, 8 card last row,
9 weapon facts, 10 turning view, 11 `KIN…`, 12 grid pictures, 13 Larger Text, 14 figure leaders, 15 mod leaders
(inventory), 16 Stats, 17 Equipment note (pages), 18 Craft (inventory), 19 small lettering (other), 20-21 (rig),
22-28 (inventory).

### inventory (LatticeShell.cs except Diagnostics, PackPanel.cs, InventoryView.cs, ItemDetailsView.cs, CharacterPreview.cs, Anchor.uss outside the pages section)

**1. Blocker. The figure is an opaque statue in the live raised-wrist pose, not concept 1's hologram.**
Where: Items page `pack-figure-image` (u 0.10-0.30, v 0.26-0.75), every frame. Problem: solid, evenly lit cyan clay
with no translucency, no bright edges and no line detail; it copies the colonist's current first-person pose (left
forearm raised across the chest, three-quarter turned), so the paper doll looks like it is checking its wrist; 79 % of
the concept's height; two thin rings and no perspective grid. Change: render a separate copy of the body in a neutral
standing pose facing the camera (idle frame 0 or the bind pose, not the live animator); hologram look: desaturate,
tint toward #7FC3D2 at about 45-60 % alpha, fresnel edge toward #CFFBFF, a faint line or scan pattern so the inside
reads; head at v 0.22 and feet at v 0.74; a perspective floor grid u 0.10-0.37, v 0.67-0.82 under the ellipse. The
look needs a shader: shaders live in `A/Resources/Interface/Shaders` (rig-owned), so ask the rig owner for one (or
for a variant of `AnchorHologram`) and apply it from `CharacterPreview.SetHologram`.

**3. Blocker. Equipment and Implants: the pack column is broken.**
Where: `pack-col` on the fit pages (u 0.02-0.32), `1300-app-equipment.png`, `1300-app-implants.png`. Problem: the five
filter chips stack in a column down the right side of the search, `SUPPLIES` and `REFINED` over the column's border,
with an empty block to their left; sort and list sit under them; the grid starts halfway down and its fourth row is cut
by the column bottom. Change: on narrow pack columns put the chips on one row of icon chips or a single filter button
(the Items page's one-row toolbar does not fit 270 units); grid directly under the toolbar; whole rows only.

**6. Major. The Equipment page's preview column is a hole onto the world.**
Where: `#preview-col`, u 0.78-0.98, v 0.20-0.92 of `1300-app-equipment.png`. Problem: the street, carts and paving
continue from outside the panel into the column at nearly full brightness behind the 3D pistol; the column has no
backing at all (the rest of the workspace is darkened). Change: give the column a `bg-panel` section fill and frame
like the other sections; if the column's image writes alpha 0 over the panel (render texture drawn with alpha
replace), draw it over a filled box. Check with the rig owner if the hole persists with a fill.

**7. Major. Text cut by the workspace's corner chamfers in every application.**
Where: footer `anchor-close-hint` (units x 806-848, y 531-553) and the close box `close` (x 825-855, y 5-36).
Problem: the rig cuts a 44.7-unit chamfer at the top-left, top-right and bottom-right corners (cornerCut 0.0166 m);
"Close" loses its last letter (1080p, 720p, Larger Text, all nine applications) and the close box's top-right corner is
cut away. Change: keep content out of the chamfers: end the footer at x ≤ 818 (right inset ≥ 52 units at y 553, or
45 + glyph overhang) and move the close box left so its corner stays inside x - y ≤ 825; or have the rig shrink the
chamfers (finding 21) and keep a 10-unit margin either way.

**8. Major. The card's last visible row is cut mid-glyph.**
Where: `details-scroll` (y 414.6-514.9) on the consumable card: `Weight … 0.65 kg each` spans y 503-520, so half of it
shows (shot5 day, night `0.90 kg each`, 720p). On the weapon card the CONDITION row sits on the card's bottom line
(bars y 488-520 against a stats column ending at 514.9). Change: size the scroll's viewport to whole rows (or snap
the scroll to rows) and keep 6-8 units of padding above the card's bottom edge; fade the last 8 units if it scrolls.

**9. Major. Weapon card: requirements, slot and description cannot be reached.**
Where: `details-scroll` on the weapon card: bounds height **0** at y 525; its rows (`SLOT`, `Goes in Primary`, `REQUIRES
Rifle HAVE 30 NEED 20`, weight, stack, description) are laid out at y 558-787, below the panel. Problem: an un-equippable
weapon would not say why; the description never shows. Change: give the weapon's stats column a scroll of at least two
rows under the bars, or move REQUIRES (only when unmet) into one line under the bars and the description behind a
focusable "More" line.

**10. Major. The weapon's turning view is small, dark and covered by captions.**
Where: `details-view` (243 x 71 units) on the weapon card. Problem: the rifle is drawn about 158 units wide (0.18 W;
concept 1 0.32 W, concept 2 about 0.55 of the card), warm and in shadow (concepts: bright grey metal); `MOD SLOTS
(1/2)` and `RARITY UNCOMMON` are drawn on top of the stock and the rail (under Larger Text RARITY strikes through the
rifle). Change: frame the item camera on the model's bounds so it fills about 90 % of the view's width; a neutral cool
key and rim light about 1.5 times brighter; MOD SLOTS title above the socket row, rarity right-aligned under the view
(W2.5, concept 2 B31).

**15. Major. Mod-slot leader lines point the wrong way.**
Where: weapon card sockets row (inv4b). Problem: the fitted BARREL's leader leaves the barrel box, runs along the top of
the NANO CELL box and rises to a dot in empty air just past the muzzle, so it reads as the nano cell's line. The
straight version written after inv4b has not been seen in any frame. Change: each line starts at the top centre of its
own box, rises vertically, then 45 degrees to a point on the model's silhouette (`TryItemPoint` clamped into the
model's screen bounds); verify with a weapon selected on the next build.

**11. Major. `21 KIN…` in the backpack header.**
Where: `pack-kinds` (54 units wide, text `21 KINDS`, also `15 KINDS` on inv4b). Change: measure the text and give the
label that width, or drop the label (whole) when the header is short of room; never an ellipsis.

**12. Major. Grid item pictures are about 64 % of concept 1's size.**
Where: `.inventory-tile` pictures, every Items frame. Problem: pictures about 38 x 26 units in 89 x 52-unit cells
(concept: about 60 units filling ~75 % of a 90 x 71 cell); they read as small objects in empty boxes. Change: picture
box 44 units tall and up to 70 wide (≈ 85 % of the cell's height), centred slightly up, count over its bottom right.

**14. Major. Figure leader lines are straight, cross the body and one ends in air.**
Where: `pack-figure-leaders`. Problem: straight diagonals; the sling, belt and boot leaders cross the torso and legs;
the gloves leader ends beside the figure (the hand it aims at is raised in the live pose). Change: concept 1's routes
(horizontal from the box's inner edge, then 45 degrees into a dot on the body part), endpoints taken from the posed
copy in finding 1 and clamped onto its silhouette.

**13. Major. Larger Text on the Items page.**
Where: `1300-large-inv-weapon.png`. Problem: the chips wrap onto a second row, leaving one grid row in view with the
next row's pictures cut; the card's kind reads `Primary …` and the socket `NANO …`; RARITY strikes through the rifle;
the CONDITION bar touches `100 / 100` and the row sits on the card's edge. Change: under Larger Text show the chips as
icons with tooltips (or one filter button) so the grid keeps at least two whole rows; let the card's kind take a
second line rather than an ellipsis; socket labels at their measured width or two lines; a fixed value column for bars.

**18. Major. Craft page: empty-looking cells and cut text.**
Where: `1300-app-craft.png` (the pack's Schematics page). Problem: schematic pictures about 10 % of very wide cells;
red hatched bars under each cell and for a short part (the kit has no red: amber); `11 KNOWN · 1 REA…`; part names
`ANY CAPACI…`, `WOUND COP…`, `ANY TIER-O…`; the description's last line cut. Change: cells at the Items page's size
(5 or 6 a row) with pictures as in finding 10; amber for short parts; part names on their own line at full width
with the bar under them; whole lines in the description scroll.

**22. Minor. Selected cell is white without glow.** Where: selected `.inventory-tile`. Concept: #B6FCFA 2 px outline,
#0E3F3F fill, ~6 px outer glow. Change to that (keep the white keyboard-focus outline distinct).

**23. Minor. Hotbar strip pictures unreadable.** Where: `pack-hotbar` cells (about 24 px tall at 1080p). Pictures
12-17 px (the rifle a speck), 8-10 px at 720p. Change: let the picture fill the cell's height (about 22 units) to the
right of the key number, or show the key and count only and rely on the HUD hotbar below for pictures.

**24. Minor. Worn-kit box pictures small and in full colour.** Where: `.pack-worn-*`. Pictures about 50 % of a
56-unit box; concept 1 fills ~75 % and draws them in the hologram's grey-cyan. Change: picture 75 % of the box;
consider a cyan-tinted treatment to match the hologram once finding 1 lands; grey empty socket pips could be outlines.

**25. Minor. Footer shows one item verb; stray underline.** Where: `anchor-hints`. Concept 1 shows Equip, Compare, Mod,
Drop and Close; ours one verb (`3–0 Hotbar`, `↑↓ Slot`) because credits and carry take the left half. A line runs
under `Tab Esc Close`. Change: shorter key caps or icon-only mouse hints so two or three verbs fit; remove the line.

**26. Minor. Card details.** No 1 px dividers between the five weapon rows (concept #1E4A50); `ACC 46` without `%`;
the price line in amber (amber is the kit's attention colour: use white-dim); `2 carried · Common` repeats RARITY.

**27. Minor. Pack header.** No underline under the header (W11); the weight meter (a line with an end triangle) reads
as a slider. Change: the 1 px rule at the header's foot; a short bar meter like concept 2's `WEIGHT` bar.

**28. Minor. Bar.** Icons 22 units against the proposed 26-29; the active entry's fill barely differs from the band
(concept: filled #235B68 with an inner glow). Change: icon 26 units; active fill `cyan-faint` at a visible step.

### pages (CharacterLoadoutPanel.cs, AnatomyLayout.cs, Diagnostics part of LatticeShell.cs, pages section of Anchor.uss)

**2. Blocker. Implants: every Lattice core unit is drawn as six armour pictures.**
Where: HEAD, EYE and WRIST boxes and the inspector picture on the Implants page (`1300-app-implants.png`, crop
`implants-boxes-x1.5.png`). Problem: the equipment atlas (`UI/EquipmentIcons`) is drawn whole in each box, so the
Karaveen Neural Link shows a helmet, vest, gloves, leg armour, boots and helmet; the inspector chip reads `LATTICE CORE
· NEURA` cut at the edge. Change: restate the atlas classes' sampling for the pages' boxes and picture (as the Items
page did) or give the core units their own icons; chip at its measured width or two lines.

**5. Major. Diagnostics: programs without names; buttons off the panel; ports over the figure.**
Where: `#lattice-home` (shot5 `1300-07-lattice.png`). Problem: the software rows show KIND, NCU and STATE but no name;
Install / Unload buttons run past the panel's right edge (`Ins…` and a second cut column); OCULAR, ANCHOR and NEURAL
LINK ports overlap a scan figure about 45 units tall in a 300-unit section; `NEURAL LINK+2 NCU` has no space; the world
shows through the left section. Change: a name column first (flex), KIND as a small tag, one action button inside the
column; figure at about 70 % of the section height with the ports beside it; section fill.

**16. Major. Stats: no section fill, red meter, cut row, empty column.**
Where: `1300-app-stats.png`. Problem: the world (wall blocks, sand) shows through the whole body; CARRIED meter red
(the kit's over-capacity colour is amber, W11); `Storage capacity 30 kg` cut at the list's bottom; the RANGE header has
no values under it. Change: `bg-panel` fills on the sections; amber; whole rows; drop RANGE or fill it.

**17. Major. Equipment: the skills note is clipped to a dotted strip; the stats block shows the world.**
Where: weapon page under DMG / RPM / RANGE (`1080-equipment-note-x3.png`). Problem: `WITH YOUR SKILLS AND FITTED MODS`
shows only the top 2 px of its glyphs; right of RANGE the world shows through. Change: give the note its line height
(or drop it, the Items card says it); section fill.

### rig (Scripts/Interface/Anchor, Resources/Interface/Shaders, AnchorHost.uss, …)

**20. Minor. The inner edge light washes the rim, header and footer.**
Where: `AnchorHologram.shader` inner term (`exp(d / edgeWidth) * 0.35`), `edgeWidth` 0.0083 m (about 22 units).
Problem: header gap #166467 and footer gap #1a5f5f (luma 80-84), rim luma 92-102, against concept 1's header #2a454f
and footer #243e46 (luma 57-64) and an inner glow of about 6 units; with the inventory's dark section fills
(#071c1e, luma 22) the panel reads as dark boxes in a milky teal frame instead of one rich blue-slate plate. Change:
inner glow width about 0.0025 m and gain about 0.2; backing colour toward concept 1's blue-slate (#13292E,
blue above green).

**21. Minor. Corner chamfers are 2-4 times concept 1's.**
Where: `AnchorTuning.cornerCut` 0.0166 m = 44.7 units at the top-left, top-right and bottom-right. Concept 1: top-right
about 24 units, bottom-right about 12, top-left a notch. Change: per-corner values (top-right 0.009 m, bottom-right
0.0045 m); this also relieves finding 7.

### other (later applications: JournalPanel, WorldMap*, SlatePanel)

**4. Blocker. Journal, Map and Assistant are still the old green terminal.**
Where: shot5 `1300-08-journal.png`, `-09-map.png`, `-10-slate.png`. Problem: green-tinted tabs, buttons, inputs and
list rows, green text, orange section labels, the Assistant's own body face and large grey scroll thumb; none of the
kit's section frames or fills, so the world (a crenellated wall, a person, carts, cart wheels) shows through their
columns. Change: rebuild on the kit (`Anchor.uss` tokens, cut-corner sections with `bg-panel` fills, the shell's
lettering steps), as the Items page did.

**19. Major. Lettering under 12 px in Journal, Map and Assistant.**
Where: 12-unit labels: Journal `ACTIVE`, `COMPLETED`, mission givers, `BRIEFING`, `OBJECTIVES`, `NOW`, `REWARD`,
`TRACKED` (10.9-11.8 px at 1080p); Map place labels, `20 m`, `SURVEY · 2026-11-19`, `YOU ARE`, `TRACKED`, `IF YOU GO
DOWN`, `PLACES`, `WARD` (10.9-11.9 px); Assistant `ASK THE ARCHIVIST` and its help line (11.6-11.7 px). Change: the
caption step (14 units) minimum, as SHOT-v2 4 requires.

## Not verified

- No frame of the current build (shot5) has a weapon selected: the straight inspector leaders and the narrower weight
  meter changed at 22:29 have not been seen. The weapon findings (9, 10, 15) are from inv4b.
- Larger Text was captured only for the Items page with a weapon (inv4b); the other applications under Larger Text,
  and Reduced Motion anywhere, were not seen.
- Equipment, Implants, Stats and Craft were captured once each on inv4b; nothing selected on Craft beyond the default.
- Hover, keyboard focus and drag states were not in any frame. The two failing real-input checks (drop onto a worn box;
  the grip socket on Equipment) are functional and outside this review.
- How the Equipment preview column loses its backing (finding 6) was inferred from the picture, not traced in code.
- Colours are medians of small boxes on the rectified frames (`tools/sample.py`), sRGB as stored; the concept is a
  painting at dusk, so absolute values compare loosely.
- Lettering sizes are computed from the snapshot's font sizes and the corner homography, not measured on glyph ink.
