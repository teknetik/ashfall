**Results**
- check_hud_native.py: 57/57 on player hud-b3 (native/hud-chk3, 04:02). The run before was 55/56. The Adaptive-quiet assertion compared two snapshots, so it now waits for the rule and judges a single snapshot. There are 17 new assertions and none was relaxed.
- Edit Mode with the programme filter: 495/495 (editmode-hud-em1, 04:06).
- The first two build attempts were killed at about 20 GB. hud-b2 and hud-b3 built.

**What changed**
- **Nametags:** they now keep out of every readout block (`OcularHud.PlaceTag`). A tag slides toward the middle by at most 220 units, otherwise it is not drawn. It shows the display name, and the role once met.
- **Resources card:** RESOURCES (NEARBY) now lists the heaps, carcasses and strongboxes that can be searched, as well as caches. The check asserts the card is drawn.
- **Scan card:**
  - The heading is always cyan, and the STATUS line and hostile icon are amber. Red is used only for a high-threat machine that is engaged with you.
  - Stills were captured in the running game for 11 colonists and 3 droid kinds. They are in `A/Resources/Interface/ScanStills`, with a README on how they were made. There is a new QA command, `hudStill`.
  - Oren, the Scrap Reaper, the Post Sentinel, the hounds and the Foreman have no still and keep the icon.
- **Backings:** the feed, the bark and radio captions, the enemy bars, the mark block and the compass now sit on backings. Lozenges are 0.86 by day, feed lines are white, and the feed no longer recedes in Combat.
- **Device state:**
  - The hotbar cells stay solid. The old `Button:disabled` rule set them to 0.65 opacity.
  - At 720p the needs and level blocks keep their 1080p screen footprint, clear of the hand. With Larger Text the CARRY row is dropped there, because the workspace footer shows the weight.
- **Wording:** the rifle block reads `STANDARD` or `AP 18`, and the T hint reads `Switch ammo` or `Ammo · AP Rounds 18`. `Dev:` lines never reach the feed, and the feed holds back lines the signal read-out is showing.
- **Edge pin:** a tracked target behind you is pinned at the side edge, near mid-height, with a larger caret.
- **Survey disc:** it is near-black now. I added a `ownMarks` option to `WorldMapRenderer.cs` (a parameter, a field and one early return) so the disc shows one arrow instead of two.
- **Smaller fixes:**
  - The lens band widens to 24 units at mid-height with a dark glass fill.
  - The hairline under the meters is gone.
  - Berms site marks are limited by range.
- **QA:**
  - The layout snapshot now gives `screen` and `screenFontSize` in window pixels, plus `panelWidth`, `panelHeight` and `units`.
  - The `hud.ocular` QA block gains `quietFor`, `comms`, `returnRows`, `nametags`, `still` and `hotbarCellOpacity`.

**What I saw beside concept 2**
The right column now reads as concept 2's: the scan card with a picture, RESOURCES (NEARBY), then the notice. The captions are on backings and the disc is dark.

**Still different or short**
- The edge-pinned world-mark label measures 2.5–3.0:1 in three frames, under the 3:1 target.
- The vitals figure is still the X-ray picture. An outline body would be a 129th icon, but the design kit's tests require exactly 128.
- The lens bows no further, because a deeper bow would cross the mission block.
- The THREATS block has no neutral or civilian rows, and the blocks sit on dark rectangles by day.
- There is no counterpart to concept 2's status strip or its "Ocular HUD" tab.
- In hud-b3 the device's screen mark reads as a slash. That is the rig writer's area.

**Not verified:** motion, nametags at 1080p (none came into view during the check), a 4K screen, and the frame cost of the new backings.

Per-item states are in /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-hud/README.md, and /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/hud/README.md is updated.

Day side-by-side: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-hud/side-by-side-day.jpg
Contact sheet: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-hud/contact-states.jpg
