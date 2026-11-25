# Anchor workspace with Inventory against concept 1 (match pass, 24 November 2026)

Owner: the inventory builder (shell, Inventory application, weapon inspection). Target: concept 1's workspace
(`concepts/concept-1-first-person-anchor.png`, rectified in `../content/rect-concept1-1000x759.png`), worked through
`../CONTENT-v2.md` part 2 in order, on the fixed 870 x 563 panel of `../SHOT-v2.md` section 4 (it arrived during the
pass; the first two builds laid out for the rig's automatic 901 x 684). What changed, item by item: `anchor/APPS.md`
section 11.

## Files

| File | What |
| --- | --- |
| `pair-1300-inv-weapon.png` | **Day side-by-side**: concept 1's workspace and ours rectified to the same 1000 x 759, gridded in panel fractions; worn rifle picked |
| `pair-2030-inv-weapon.png` | Night side-by-side, same |
| `pair-1300-inv-consumable.png`, `pair-1300-large-inv-weapon.png`, `pair-1300-720-inv-weapon.png` | Consumable, Larger Text, 1280 x 720 |
| `contact.png` | Every capture of the final run, the other eight applications included |
| `captures/` | The final run's frames (1920 x 1080 unless named 720) |
| `tools/rectify_pairs.py` | The rectifier: corners from the snapshot (`<name>-anchor.json`, written by `unity/tools/capture_anchor_inventory_native.py`), ImageMagick `-distort Perspective` |

Scripts: `unity/tools/capture_anchor_inventory_native.py` (frames), `unity/tools/check_anchor_inventory_native.py`
(real input through the angled surface at 1920 x 1080 and 1280 x 720).

Run them:

    ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/capture_anchor_inventory_native.py
    ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/check_anchor_inventory_native.py
    uv run --offline --with pillow python art/.../inventory/tools/rectify_pairs.py RUN_DIR OUT_DIR 1300-inv-weapon ...

## Builds and runs

| Build | Run | What it showed |
| --- | --- | --- |
| inv1 (21:33) | capture inv1 | first frames on the rig's automatic 901 x 684: the bar in icon mode (MeasureTextSize answers in texture pixels), no turning view (the held rifle's copy had no renderers in first person), atlas icons as whole sheets |
| inv2 (21:44) | capture inv2 (all 15) | the turning view still off; the card's action words cut; Larger Text chips over search |
| inv3 (21:58) | check invchk1 19/24 | the pose and panel changed under it (870 x 563 arrived); Remove refused ("Not enough storage capacity": the fixture was over its storage) |
| inv4 killed (137), inv4b (22:19) | capture inv4 (final frames here), checks invchk2 34/37, **invchk3 31/33** | final |

Check `invchk3` (real input, 1920 x 1080 then 1280 x 720), 31 of 33:

- Pass: click select (both sizes), the card names the item, right-click lock and unlock (both), drag onto hotbar strip
  cell 7 (both), "Worn now" comparison, **double-click wears the vest**, number key 8 assigns, typed search, SALVAGE
  chip, order button, list view and back, a click on STATS, Ctrl+Right to Craft, M to Map, J to Journal, a click back
  to INVENTORY, Esc order (both sizes), no runtime exceptions.
- **Fail: dragging the plate carrier onto the chest box on the figure** did not wear it; the loadout panel's notice
  "Drop onto an equipment slot, a compatible socket, or the pack." answered instead, so `PackPanel.DropOnFigure` did
  not take the release on the workspace. Not fixed (no build left). Earlier runs reported it as passed only because
  the step before it had not happened; the script now skips dependent steps.
- **Fail: a click on the pistol's grip socket on the Equipment page does not select the socket** (its pane does not
  show), so mod removal and fitting were not exercised. In invchk1/2 the same click followed by Remove took the
  pistol itself off. Equipment page code (`CharacterLoadoutPanel`) is not this builder's file.
- 720: the vest steps did not run (the vest was already worn after the 1080 pass).
- **Esc order as the game has it:** Esc during a drag ends the drag cleanly and closes the application in the same
  press (GameSession.Close: only the narrow item details, retired in the Anchor, were closed first); then Esc pauses
  and Esc resumes. An Esc that cancels only the drag would need GameSession or GameInput (not these files).

Edit Mode (`em-inv1`, the programme filter): **416 of 417**. Fails: `PackPanelTests.PagesOfTheAnchorBarSwitchThePackViews`
line 335: after visiting Craft, Equipment, Implants and Stats with a character-less rig, the Items page lists four kinds
(`inv-scrap_coil` first) where the rig granted only scrap alloy. Corrected 25 Nov (review-2 code review, fault 1): the
test's expectation was wrong, not the pages. `new ShopModel(City().items)` starts every kind at its catalog
`startingQuantity`, and three kinds start at 1, so four kinds are carried; the test now compares with the carried list
(`../final/inventory/README.md`).

## What still differs from concept 1 (frames inv4, `pair-1300-inv-weapon.png`)

- The figure is a solid cyan statue lit by the studio lights; concept 1's is translucent with bright edges and a
  wireframe feel. A real hologram needs a shader (not in these files).
- Worn boxes: eleven real slots at 44 units, smaller than concept 1's seven at 63; their pictures are small.
- The grid cells are 52 units tall against concept 1's 61 (the tools row takes the difference); 40 cells of capacity
  scroll, with a thin thumb.
- The card: the turning view is lit in colour (concept grey metal), three statistic font faces are the kit's, not the
  concept's condensed face; leader lines are drawn only where the model has the part (the barrel to the muzzle).
- The header's "15 KINDS" label was cut on inv4 ("15 KIN..."); the weight meter was narrowed after the last build
  (not seen). The inspector's leaders were made straight after the last build (not seen).
- Larger Text: icons for the inactive bar entries (by design), chips on two lines, one grid row in view, the rarity
  line over the turning view.
- 720p: the same layout at 0.58-0.73 px per unit: legible, soft.

Not verified: frame time with the hologram pass and the item camera; the leader lines' placement while the weapon
turns; keyboard navigation of the new strip and tools row in a player (written, not exercised); Reduced Motion (nothing
here animates).
