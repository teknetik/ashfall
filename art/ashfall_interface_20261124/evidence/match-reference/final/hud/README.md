# The play HUD after review-2 (25 November 2026, about 02:00)

The 29 HUD findings of `../../review-2/hud-review.md` (1-26) and `../../review-2/code-review.md` (H1-H3, here 27-29)
applied in the game. What changed in the code is in [hud/README.md](../../../../hud/README.md) ("Review-2 refine").

## Files

| File | What |
| --- | --- |
| `side-by-side-day.jpg` | Concept 2 (2a) at x1.148, one pixel per 1080p pixel, over our 13:00 frame: third person, Interface Full, exploring at the market gate |
| `side-by-side-night.jpg` | The same at 20:30 |
| `side-by-side-combat.jpg` | 13:00 in the Outer Berms with the Tactical Sensor, three droids engaged (two gunners side by side), the survey disc |
| `regions-day.jpg` | Mark and mission, status, scan card, vitals, compass, the left lens, and the weapon block (rifle drawn): concept left, ours right, x2 |
| `contact-states.jpg` | 25 states from the final capture run |
| `captures/*.jpg` | 20 frames (1920 x 1080; the 720p one 1280 x 720), JPEG 90; `captures/manifest.json` has each frame's `hud.ocular` (state, shown groups, scan card, enemy bars, plates) |
| `make_sheets.py`, `copy_captures.py` | Rebuild the sheets and the frame set: `uv run --with pillow python make_sheets.py <capture output folder> .` |

Frames: `capture_hud_native.py`, run `native/refine-hud-cap3` (01:37) on the player built at 01:29 (`refine-rig-b3`; it carries
every HUD edit, the last made at 01:17 and built in this task's `refine-hud-b3r`, 01:24). `native/` =
`~/.local/state/ward-programme/ashfall-interface-20261124/native/`.

## Results

- `check_hud_native.py` (extended with nine assertions for these findings): **40 / 40** (`native/refine-hud-chk3`, 01:53).
  The run before it (`refine-hud-chk2`, 01:29) was 39 / 40: "Adaptive quiet lets the mark, status and needs sleep" saw
  the mark awake 7.5 s after placing; the six capture and check runs before and the run after had it asleep. Likely a
  wake from a late change of the link line or the region at the start (`UpdateMark` wakes on any change after the
  first); not fixed (no fourth build), flagged for the next HUD pass.
- Edit Mode, the programme filter: **480 / 481** (`editmode-refine-hud-em1`). `OcularHudTests` 49 / 49, four of them new
  (bar placement, feed, lens and plates, soft textures) and the colonist test rewritten for the new rule. The one failure
  is `LatticeWristVisualTests.ArmWaitsForTheWeaponAndTheWorkspaceWaitsForTheArm` ("the workspace waits for the arm",
  0.936 where 0 was expected): the rig task's file, not touched here.
- No runtime exceptions in any of the runs' Player.log.
- Measured on `1300-03` (13:00, first person, bright sand), luma inside a backing against bare sand beside it: vitals
  76 %, mission 74 %, level plate 72 %, hotbar cell 76 % darkening (were 28, 27, 41, 57). The 14 px captions in the Ward
  frames all read at 3:1 or better (`XP` 3.0:1, `Talk to Vex` 3.5:1 against the brightest sand behind it, 4.5:1 against
  the median) except the compass letters at the tape's faded ends. Method: `../../review-2/hud/contrast_batch.py`, `fills.py`.

## Findings

| # | Finding | State | Notes |
| --- | --- | --- | --- |
| 1 | Enemy bars overlap one another and the HUD | done | nearest first, above or under a bar met before, off side blocks, under the radio caption and the signal read-out, y 110-860; three bars in the check, none overlapping |
| 2 | Edge-pinned world mark thrown to the wrong side | done | key hints as wide as their keys (276 instead of 1100); a mark never crosses the centre line (check asserts the side) |
| 3 | On-screen target beyond 60 m has no world mark | done | drawn at its projection up to 400 m; the name over it within 60 m or in Navigation |
| 4 | Day backings too weak | done (named blocks) | feathered `bg-panel` backings: 72-76 % darkening; side band 0.97 at the far edge by day. Still faint over bright ground: the COMMS feed (1.8-2.5:1 in `1300-30`), enemy bar captions (2.1:1) and the warm-grey sector line over sky (2.3:1): not in this list, no backing given |
| 5 | Interaction prompt faintest at noon | done | lozenge (halo tint, 0.72 day, 0.36 night) behind the prompt, nametags, the world mark's label and distance; the lasting SDF font padding fix is the design kit's |
| 6 | Weapon a colour photo; rifle a sliver | done, by another route | each weapon's own picture traced at run time into a cyan line drawing (`OcularArt.WeaponOutline`), not paths in `icons.json` (the design kit's file); hotbar rifle drawn about 63 wide; block fill `bg-panel`. The Anchor's hotbar strip (Anchor.uss) still shows the small rifle |
| 7 | No lens at the screen edge | done | one arc pair per side with the gauge ticks and lit segments on it, the glass plate round the lower lit segment |
| 8 | Empty needs outline in Adaptive | done | plates fade with their groups (check: needs plate 0.003 while asleep) |
| 9 | Larger Text and 720p strike through the needs | done | row height from the lettering; plate from the block's bounds; icons 22/28/34 px; key hints and weapon pushed up |
| 10 | Colonist name hidden by the tag, shown by the prompt | done | name public, role and services once met. ARCHITECTURE 4.4's first bullet still needs amending (not this task's file) |
| 11 | Signal read-out on the reticle | done | under the radio caption on a lozenge |
| 12 | No portrait on the scan card | not done | needs baked stills per colonist and droid kind (art from the face review cameras); rendering them at run time would add a camera render per scan and fight the light budget. The icon stays |
| 13 | Survey disc shows the raw photo | done | palette remap with cyan edges, cyan arrow, gold target diamond or rim caret, `N UP` beside the title. The renderer's own ivory arrow and green target ring still draw under ours (WorldMapRenderer is not this task's) |
| 14 | XP bar reads as a warning | done | no marker or hatch at 0 XP |
| 15 | Faded multi-line mission in Combat (Full) | done | Full: one whole line; Adaptive: the one line at 0.42 as before |
| 16 | Berms compass crowded with gold | done | sites 8 px cyan-dim, within 300 m or found on the map |
| 17 | Wordmark bold and tight | done, drawn | the kit's letters spread to 294 x 24 and thinned by a halo stroke; sector right-aligned in warm grey. A thin wordmark authored in `wordmark.json` is the design kit's |
| 18 | Vitals meter pale; X-ray figure | partly | meters `#64F1F0`; the figure stays (no outline body vector exists) |
| 19 | COMMS repeats what is on screen | done | held back while the radio caption or notice shows it; repeats counted (`×4`) |
| 20 | Burn cards float in the playfield | done | left column, backing, one line while the disc shows; departure brief by short names, cards 400 wide |
| 21 | Red HOSTILE on sand | done | amber word, white digit, on the threats backing |
| 22 | Status box width follows its words; hollow bars | done | 360 fixed, `bg-panel`, solid bars 23 x 20, short signal words |
| 23 | Right gauge removed in Device state | done | the lens stays on both sides; only the right corner falloff and band go |
| 24 | Medical red reaches mid-frame | done | 9-sliced edge band, outer 150 units; Reduced Motion unchanged |
| 25 | Lone dash after the progress line | done | step marks not drawn (elements kept) |
| 26 | Brackets below the target's feet | done | a camera-facing rectangle from feet to head |
| 27 | Right corner falloff stuck after a device change (H1) | done | `lastVignette` reset with `lastSun`; comment and the unused `DeviceFalloff` removed |
| 28 | Enemy bars overlap (fault 5) | done | as 1 |
| 29 | Nametags and bars moved by left/top (H3) | done | `style.translate`, as the world mark |

## Seen in the frames, beside concept 2

The layout, the lens down both sides, the spaced wordmark, the status box, the dark mission and vitals blocks, the needs
plate and the weapon line drawing now read as concept 2's. Still different: the scan card has an icon where the concept
has a portrait (12); the vitals figure is the X-ray skeleton (18); our blocks are opaque dark plates by day where the
concept's dusk frame shows a lighter glass; the concept's single gold waypoint diamond in the middle of the view shows
only when a tracked target is ahead within 400 m; the radio caption and the COMMS feed have no backing.

## Not verified

- Larger Text at 1280 x 720 with an enemy bar or the burn cards up; 1920 x 800 and 1440 x 1080 panels; a real 4K screen.
- The weapon tracing on any weapon but the scrap pistol and the field rifle (the game has only these two).
- Motion: the bars' and marks' movement while turning, the plates' fades, Reduced Motion as motion (stills only).
- Frame cost: the survey remap (once, on first show) and the weapon tracing (once per weapon) are CPU work on the main
  thread; not timed.
