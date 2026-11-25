refine-inventory finished. I fixed 24 of the 25 findings and partly fixed one. Three builds: b1, b2r (b2 was killed by the watchdog and retried) and b3.

**Checks**
- `check_anchor_inventory_native.py`: 64 of 64 on b3 (run chk3), at 1080p and 720p.
- Edit Mode with the programme filter: 481 of 481.
- chk2 failed 2 lines, both from my new grid-rows rule: it counted only named cells, and the empty cells have no names. I fixed the rule, not the product.

**What changed**
- **Drag onto a worn-kit box now wears the piece (23).** The tile has its own release handlers, registered before the loadout panel's. The dead root handlers are gone. The release-watchdog path goes through the pages owner's `DropElsewhere` hook.
- **Edit Mode test (25).** The test now compares with the carried list; the old expectation was wrong.
- **Native check (24).** The check reaches the grip socket inside `character-scroll`. The fixture now gets Strength 12: with the drop fixed, the model refused the plate carrier for lack of it.
- **Figure (3).** A still copy of the body in the idle clip's first frame, facing the camera. It is drawn with a new shader, `Resources/Interface/Shaders/AnchorFigureHologram.shader`: translucent #7FC3D2, an edge glow to #CFFBFF, faint lines. The floor grid is lit.
- **Leaders (13, 14).** Worn-kit leaders run horizontally, then at 45 degrees. Mod-socket leaders rise from their own box, then 45 degrees, and end on the model.
- **Shell.** Nothing sits in the corner chamfers (1, 6). Footer reads "[Esc] Close" with two verbs and no stray line (19). Foreign and Dev notices are hidden (2). Bar icons are 26 units with a brighter active entry (22).
- **Backpack (4, 10–12, 16–18, 21).** Three whole rows with 44-unit pictures. The kinds label is whole or hidden. Chips become icons under Larger Text. The narrow pack column uses one filter button. The selected cell has a glow. Hotbar-strip pictures sit beside the key numbers, worn-box pictures are bigger and empty pips are hollow. The weight is a short bar.
- **Card (7–9, 20).** The rifle view fills about 90 % of the width in a cool light. MOD SLOTS and rarity are on one line under it. More/Back shows the facts and description, which sit in whole rows. Rows have dividers and ACC shows %.
- **Craft (15)** is redone at the Items page's cell size.

**What I saw beside concept 1 (b3 frames)**
- **Figure:** a translucent standing hologram with routed leaders on a lit grid, now close to the concept's.
- **Grid:** five by three, pictures about 85 % of the cell height.
- **Card:** the bright rifle is at full width, five rows, nothing cut at the foot at 1080p or 720p.
- **Footer:** the "Close" hint and the close box are whole.
- **Night:** matches the day.

**Still different from concept 1**
- The backing is lighter and greener (that is the rig's shader).
- Cells are 50 units tall against 71, because of our tools row.
- There are eleven worn-kit boxes against seven.
- The footer shows two verbs; the game has no Compare, Mod or Drop for a pack item.
- **Not seen in a frame:**
  - The Larger Text fix for MOD SLOTS running into the rarity (finding 12) is USS only, made after the last build.
  - The weapon-drawn notice case: the capture's pistol draw didn't happen.
  - The "NEEDS … · HAVE …" requirement line.
  - The watchdog drop path.
- Frame cost was not measured.

Files are in /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/inventory/:
- Day side-by-side: side-by-side-day.png
- Best full frame: captures/1300-inv-weapon.png
- README.md, with the status of each finding
