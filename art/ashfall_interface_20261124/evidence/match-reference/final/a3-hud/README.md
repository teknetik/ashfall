# The play HUD, finishing pass a3-hud (25 November 2026, 02:30 to 04:15)

The fifteen REMAINING items of `../reports/verify-1.md`, the HUD items of `../reports/other.json` and the lead's eight.
What changed in the code: [hud/README.md](../../../../hud/README.md), section "Finishing pass a3-hud".

## Files

| File | What |
| --- | --- |
| `side-by-side-day.jpg` | Concept 2 (2a) at x1.148, one pixel per 1080p pixel, over our 13:00 frame (third person, Interface Full, exploring at the market gate) |
| `side-by-side-night.jpg` | The same at 20:30 |
| `side-by-side-scan.jpg` | 13:00 in the Outer Berms with the Tactical Sensor and Threat Analysis: scan card with the droid's still, RESOURCES (NEARBY), notice, threats, survey disc |
| `contact-states.jpg` | The 20 frames below |
| `captures/*.jpg`, `captures/manifest.json` | 20 frames (1920 x 1080; the 720p ones 1280 x 720), each with its `hud.ocular` block |
| `contrast.py`, `contrast-1300.json`, `contrast-1300-review2-method.json` | Contrast of the lettering over the scene against the brightest ground behind it (method in the script; the second file uses review-2's rule) |
| `make_sheets.py` | Rebuilds the sheets and the frame set: `uv run --with pillow python make_sheets.py <capture output folder> .` |

Frames: `capture_hud_native.py`, run `native/hud-cap2` (03:48) on the player built at 03:38 (`hud-b3`, every edit of this
pass). Stills: `native/hud-stills1` (droids, on `workspace-b1r`) and `native/hud-stills2` (colonists, on `hud-b2`).
`native/` = `~/.local/state/ward-programme/ashfall-interface-20261124/native/`.

## Results

- `check_hud_native.py` on `hud-b3`: **57 / 57** (`native/hud-chk3`, 04:02). The run before (`hud-chk2`) was 55 / 56: the
  Adaptive-quiet assertion read the shown groups and the quiet times from two different snapshots; it now judges one
  snapshot after waiting for the rule itself (see item 15). 17 assertions are new (listed under each item); none was
  relaxed. One step could not be done: no nametag was in view at 1920 x 1080 in the check's street view (8 were tested
  at 1280 x 720 and 8 with Larger Text).
- `check_hud_native.py` on `workspace-b1r` (the first player with this pass's code): 54 / 54 (`native/hud-chk1`).
- Edit Mode with the programme filter: **495 / 495** (`editmode-hud-em1`, 04:06, the tree as built in `hud-b3`; four
  new OcularHudTests: nametag placement, developer wording and ammo words, red only when critical and the still keys,
  the lens band).
- No runtime exceptions in the capture and check players. The stills run `hud-stills2` logged two QA-command errors
  ("No live droid Scrap Reaper", "Post Sentinel": they left the list before the command reached them), which its
  exception check counts; nothing in the game.

## Items

### The lead's list

| # | Item | State | Notes |
| --- | --- | --- | --- |
| 1 | Nametags keep out of the side blocks at 1080p, 720p, Larger Text | done | `OcularHud.PlaceTag` (tested): slide toward the middle by at most 220 units, else not drawn; also off blocks across the middle and off each other. Check: no overlap in 16 sampled tags at 720p and 720p Larger Text (`1300-22`: Daro slid clear of the mission block); none came into view at 1080p in the check |
| 2 | RESOURCES (NEARBY) card when the sensor has returns; the check asserts it is drawn | done | heaps, carcasses and strongboxes that can be searched now join the caches; `1300-30`, `1300-31`: Gunners' ammo crates ~29 m, Relay equipment ~30 m. Check asserts the card is visible with rows |
| 3 | Scan card: cyan heading, red only when critical now, a picture of what is scanned | done | heading always cyan; STATUS and a hostile's icon amber; THREAT red only for a high-threat machine engaged with you. Stills captured in the game (`Resources/Interface/ScanStills`, README there): 11 colonists and 3 droid kinds; check asserts Mira's and the resolved worker droid's. No still: Oren, Scrap Reaper, Post Sentinel, hounds, Foreman (icon) |
| 4 | Colonists named as the prompt names them; role once met | done | tag = display name, role after meeting, "City visit · not yet met" only while the visit wants them; the card still says "Not yet met" |
| 5 | Lettering over bright ground at 3:1 against the brightest pixels behind it at 13:00 | partly | backings for the feed, bark and radio captions (fitted to the words), enemy bars, the mark block, the compass. Measured over eleven 13:00 frames (`contrast-1300.json`; review-2's own rule in `contrast-1300-review2-method.json`, which takes 6 % of the box and so mixes ground into short words in wide boxes): feed lines 4.7-14:1, feed heading 3.1-4.7:1, radio line 14:1, radio speaker 8-10:1, bark line 3.3:1, bark speaker 3.7:1 (2.2:1 by review-2's rule: "MIRA" in a 760-wide box), sector line 7.4-9.9:1, prompt 4.2:1 or more, nametags 5:1 or more. Short of 3:1: the edge-pinned world-mark label "SCAVENGER'S CAMP" 2.5-3.0:1 in three frames (its one-line lozenge never reaches full strength; amber on it). Enemy-bar captions measured 1.1-7.7:1, but the low readings are timing (the layout is read after the frame and the bars move): in the frames themselves (`1300-16`, `1300-31`) they sit on their backings and read |
| 6 | Device: solid hotbar cells; 720p meters and level block clear of the hand | done | the old `Button:disabled { opacity: 0.65 }` faded the cells; `Ocular.uss` keeps them at 1. In a small window in Device state the needs and level blocks keep their 1080p screen footprint (`oc-device`; with Larger Text the CARRY row goes, the workspace footer shows the weight). Check: cells at opacity 1; needs start at 0.795 W / 0.82-0.84 H, level ends at 0.227-0.237 W (`1300-21`, `1300-24`) |
| 7 | No developer wording | done | rifle block `STANDARD` or `AP 18`, T hint `Switch ammo` or `Ammo · AP Rounds 18`; `Dev:` lines never reach the feed. Checked |
| 8 | Adaptive-quiet reliable; feed assertion with a feed; 720p units | done | see item 15 |

### verify-1 REMAINING

| # | Item | State | Notes |
| --- | --- | --- | --- |
| 1 | Nametags over the mission block | done | lead 1 |
| 2 | RESOURCES (NEARBY) never drawn | done | lead 2 |
| 3 | Scan card portrait and red heading | done | lead 3 |
| 4 | Lettering without backing | partly | lead 5 |
| 5 | Device hotbar loses its fill | done | lead 6 |
| 6 | Survey disc light, two arrows | done | ramp to 0.32 of cyan-dim (near black, cyan lines); `WorldMapRenderer` option `ownMarks` (added, nothing else changed) leaves out its ivory arrow and green ring under ours (`1300-30`) |
| 7 | Edge-pinned mark behind the player mid-scene | done | behind or more than 30° off the view: pinned at the side edge to turn to, near mid-height, with a sideways caret about the diamond's size (`1300-08`, `1300-23`); check still asserts it is on the compass's side |
| 8 | Lens thin and flat | partly | the band swells from 11 to 24 units toward mid-height with a dark glass fill and the ticks inside; the bow is unchanged (twice the bow would cross the mission block at y 150-400) |
| 9 | Red outside critical states | done | burn card red only while burning or choking; scan heading cyan; status amber |
| 10 | COMMS repeats the read-out; Dev lines in owner frames | done | the feed holds back a line the signal read-out shows; `Dev:` lines filtered |
| 11 | Developer wording on the rifle block | done | lead 7 |
| 12 | Vitals figure is the X-ray picture | not done | an outline body would be a 129th icon; the design kit's tests pin the set at 128 and the icons are built from `design/vector/icons.py` (not this task's) |
| 13 | Hairline under the needs meters and XP track | done | it was the kit LineMeter's `accent` line; off on the HUD's meters (UXML) |
| 14 | Berms compass marks; faded-end letters; XP 3:1 | done | sites within 150 m (found ones within 260 m); compass backing: letters on the tape 9.5:1 or more (the 1.4-1.9:1 readings, verify-1's and my first ones, came from letters past the tape's ends, which are clipped and not drawn); XP at the label step, 4.2-6.6:1 by review-2's rule (was 3.0) |
| 15 | QA gaps | done | quiet assertion: `hud.ocular.quietFor` gives seconds since each self-waking group's last wake and what woke it; the check waits for the rule and judges one snapshot (status was woken by an hour change 7 s before, recorded). Feed assertion now presses 2 inside the walls and waits for "Ward: Wardens keep weapons holstered inside the walls." on the feed. 720p layout: `width`/`height` window pixels, `panelWidth`/`panelHeight`, `units`, and per HUD element `screen` and `screenFontSize` in window pixels (check asserts them). `captures/manifest.json` here carries each frame's `hud.ocular` |

### other.json (HUD items)

- Stray vertical line across the mission and vitals at the Lattice Jack court: a scene object, not this task's; the
  mission and vitals backings are unchanged by this pass.
- Design kit (SDF padding, thin wordmark, weapon paths, outline body): not this task's files. Scan stills: done here.
  ARCHITECTURE 4.4's first bullet: already corrected today.

## Seen in the frames, beside concept 2

The right column now reads as concept 2's: SCAN // MACHINE with the droid's still, RESOURCES (NEARBY) with two rows,
then the notice. The feed, radio and bark captions sit on soft backings. The survey disc is dark with cyan lines and
one arrow. The lens has a band with a dark glass fill. Still different from concept 2: the vitals figure (X-ray
picture, concept: line figure); no THREATS NEUTRAL/CIVILIAN rows (the game tallies hostile and unaware machines only);
the compass and the blocks sit on dark rectangles by day where the concept's dusk frame needs none; concept 2's
`Ocular HUD (Brain Interface)` tab and the bottom status strip (`LATTICE // OCULAR v3.7.2 · TIR_NET · ANCHOR SYNC`) have
no counterpart; the device's screen mark in the Device frames is the rig writer's (it reads as a slash in `hud-b3`).

## Not verified

- Motion: the nametag slide while turning, the side pin as the target crosses 30°, the fades; Reduced Motion as motion.
- A real 3840 x 2160 screen; 1920 x 800 and 1440 x 1080 panels.
- Nametags at 1920 x 1080 in the check (none in view); the bark caption at 720p.
- Frame cost of the text backings (measured text once per change) and the lens fill (repaint only).
