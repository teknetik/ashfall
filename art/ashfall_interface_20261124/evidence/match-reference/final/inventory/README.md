# Workspace with Inventory: review-2 refinements (25 November 2026, 00:00-02:00)

Owner: the inventory writer (`LatticeShell.cs` outside Diagnostics, `PackPanel.cs`, `InventoryView.cs`,
`ItemDetailsView.cs`, `CharacterPreview.cs`, `Anchor.uss` outside the pages section, the new shader
`Resources/Interface/Shaders/AnchorFigureHologram.shader`, `PackPanelTests.cs`, the inventory check and capture scripts).
Worked from `../../review-2/workspace-review.md` and `../../review-2/code-review.md`. What changed in the code:
`anchor/APPS.md` section 11.1.

## Files

| File | What |
| --- | --- |
| `side-by-side-day.png` | **Day**: concept 1's workspace and ours (13:00, worn rifle picked) rectified at their own aspects, same panel width |
| `side-by-side-night.png` | Night (20:30), same |
| `rect/pair-true-*.png` | The other pairs: consumable, More pressed, Larger Text (weapon, consumable), 1280 x 720, Equipment, Implants, Craft |
| `captures/` | 18 frames: 14 from capture run `refine-inventory-cap3`, 4 from check run `refine-inventory-chk3` (prefix `check-`), with layout and anchor JSON |
| `contact.png` | Every frame of the capture run, the other applications included |
| `tools/rectify.sh`, `tools/collect.sh` | Rectifier (the review's `rectify_review.py`) and the copier |

## Builds and runs

| Build | Runs | What it showed |
| --- | --- | --- |
| refine-inventory-b1 (00:19) | capture cap1 | Hologram, leaders, chips, card all in; **no grid at all**: an older sheet gives `#inventory-scroll` flex-basis 0, so its height was ignored, and the card (basis auto) took the column |
| b2 killed by the memory watchdog (137), b2r (00:51) | check chk1 56/59, capture cap2 | grid back; the drag onto the chest box reached the model, which refused it ("Requires Strength 12."); Larger Text cut the card's foot |
| refine-inventory-b3 (01:19) | check chk2 62/64, **chk3 64/64**, capture **cap3** (final frames) | the two failures of chk2 were the check's own row rule (the free cells are unnamed and not in the layout); fixed in the script, not in the product |

Check `refine-inventory-chk3` (`unity/tools/check_anchor_inventory_native.py`, real input through the tilted surface,
1920 x 1080 then 1280 x 720): **64 of 64**. New this round: dragging the plate carrier onto the chest box wears it again
(both sizes), a click and a drag on the grip socket reached inside `character-scroll` (Remove returns the grip, the drag
fits it again), the corner clearances (close box, Close hint, hints, status, header), the header counts end before the
weight, the card's facts end at least 6 units above its foot, grid pictures 44 units tall, three whole grid rows, More
and Back, the narrow column's filter button and its grid directly under the tools, a notice raised in the Anchor shows
and the development echo does not.

Edit Mode, the programme filter (`em-refine-inventory`): **481 of 481**.

## Findings

| # | State | What was done, what was seen |
| --- | --- | --- |
| 1 | Done | Header 52-774, close box 786-816 x 8-38, footer content ends at 812 (the rig also cut its chamfers to 9 / 24 / 12 units this round). The card's last row is whole at 1080p and 720p (`captures/1300-inv-consumable.png`, `1300-720-inv-consumable.png`) |
| 2 | Done (one case not seen) | `anchor-notice-foreign` on a notice already on show when the application opened and on the `Dev` echo. Checked: a hotbar notice raised inside shows, `dev.survival.set`'s echo is hidden. The weapon-drawn case was not captured: the capture's pistol draw did not take |
| 3 | Done | A still copy in the idle clip's first frame, facing the camera, with the new hologram shader (#7FC3D2 at 0.52, fresnel to #CFFBFF, lines 4 cm apart); lit floor grid. Rectified, the body spans v 0.26-0.72 of our panel (target 0.22-0.74); the grid ends at the hotbar strip (v 0.80) and spans u 0.08-0.30 |
| 4 | Done | Narrow column: search, one filter button (`pack-cycle-filter`), order, list on one line; the grid directly under it, whole rows (`check-1080-equipment-column.png`) |
| 5 | Done, no change needed | The Equipment preview column is on a dark fill in every frame of this round (the pages section's `#preview-col` fill) |
| 6 | Done | As 1; "[Esc] Close" whole in all frames, Larger Text included |
| 7 | Done | The facts list ends at the foot of its last whole row (`FitStats`, measured rows), card foot 8 units; it fades its last 8 units when it scrolls |
| 8 | Done (requirement line not seen) | More shows SLOT, REQUIRES, ITEM and the description in place of the numbers; Back returns (`1300-inv-weapon-more.png`). An unmet requirement reads `NEEDS … · HAVE …` under the bars: no weapon in the fixture is unmet, so it was not seen |
| 9 | Done | The item texture takes the view's shape; the rifle fills about 90 % of the view's width in a cool light at 1.5 times. MOD SLOTS over the sockets, rarity right under the view. The rifle's own materials are still partly warm brown |
| 10 | Done | `15 KINDS` / `8 KINDS` / `11 KNOWN · 1 READY` whole; hidden whole when the header has no room |
| 11 | Done | Pictures 44 units tall, up to 70 wide, count over their bottom right |
| 12 | Partly | Larger Text: chips as glyphs (one row), two whole grid rows, the kind on its own line, socket names whole on one line, the bars move to More when they do not fit. In b3 the MOD SLOTS count ran into the rarity line; fixed in Anchor.uss **after the last build, not seen in a frame** |
| 13 | Done | Horizontal from the box, then 45 degrees into a dot on the posed copy's part |
| 14 | Done | From the top centre of its own box up, then 45 degrees; end clamped into the model's projected bounds |
| 15 | Done | Craft: cells at the Items page's size (eight a row), large pictures, names in tooltips; short parts amber; part name lines whole with the bar under; the description no longer repeats the parts |
| 16 | Done | Selected cell bright outline with a faint outer glow; focus stays white |
| 17 | Done | Strip pictures 24 units beside the key number, two rows, no heading |
| 18 | Done | Pictures 75 % of the box with a light cool tint; empty pips hollow |
| 19 | Done | `[Esc] Close` only; glyph-and-word hints; footer from 30.5 % (clear of the beam's cut): two verbs fit at 1080p and 720p; the stray line was the band's own outline (removed, a top rule instead) |
| 20 | Done | Row dividers, `46%`, price white-dim, the count line without the rarity |
| 21 | Done | Header rule cyan-dim; the weight a short bar |
| 22 | Done | Icons 26 units; active entry filled cyan-dim at 0.55 |
| 23 | Done | Tile release handlers before `BindInventory`; root handlers removed; watchdog path through the pages owner's `DropElsewhere` hook (`WearOnFigure`). Drag to wear passes at both sizes. The watchdog path itself was not exercised |
| 24 | Done | `scroll='character-scroll'` for the click and the drag target |
| 25 | Done | The test compares with the carried list; passes in the Edit Mode run |

## What still differs from concept 1 (day pair)

- The backing is lighter and greener than the concept's blue-slate, and the rim brighter (the rig's shader, not these files).
- The concept's figure is a detailed armoured suit; ours is the colonist in what he wears. Our worn kit is eleven boxes
  (48 units) where the concept has seven (63).
- Grid cells are 50 units tall against the concept's 71: our tools row (search, chips, order, list) takes the
  difference. The card is smaller (about 0.31 of the height against 0.29 of a taller panel) and shows two bars and More
  that the concept does not have.
- The footer shows two verbs: the game has no Compare, Mod or Drop for a pack item.
- The bar has nine entries (the concept seven); the concept's header ends with a large X box at the corner, ours is set
  in to keep clear of the chamfer.

## Not verified

- The Larger Text fix for the MOD SLOTS / rarity line (USS only, after the last build).
- The notice line with a weapon drawn before opening (the capture's draw did not take); the requirement line.
- The release watchdog's drop path (`DropElsewhere`).
- Frame cost: the still figure is baked once per worn-kit change and drawn by the existing figure camera; not measured.
- Reduced Motion: nothing here animates; not run.
