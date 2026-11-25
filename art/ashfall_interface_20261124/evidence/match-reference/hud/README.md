# The ocular HUD beside concept 2 (24 November 2026, evening)

The play HUD in the game, every state, against Carl's concept 2 (top half, `concepts/concept-2a-ocular-hud.png`) and
the measured list `../CONTENT-v2.md` part 1. What changed is in [hud/README.md](../../../hud/README.md) ("Matched to
concept 2").

## Files

| File | What |
| --- | --- |
| `side-by-side-day.jpg` | Concept 2's HUD strip at x1.148 (one pixel per 1080p pixel) over our 13:00 frame, third person, Interface Full, exploring at the market gate |
| `side-by-side-night.jpg` | The same at 20:30 |
| `regions-day.jpg` | Mark and mission, status, scan card place, vitals, compass: concept left, ours right, x2 |
| `contact-states.jpg` | Every state, 25 frames (capture run `hud4` on build `inv4b`) |
| `captures/*.jpg` | Twenty frames at 1920 x 1080 (720p frames at 1280 x 720), JPEG 90; `report-hud4.json` has each frame's `hud.ocular` (state, shown groups, scan card) |
| `make_sheets.py` | Rebuilds the sheets: `uv run --with pillow python make_sheets.py <capture output folder> [out]` |

Captures come from `unity/tools/capture_hud_native.py` (output `~/.local/state/ward-programme/ashfall-interface-20261124/native/hud4`),
the check from `unity/tools/check_hud_native.py` (`native/hudcheck1` to `hudcheck3`).

## States captured (each reported its state as specified)

Exploring (Full and Adaptive, third and first person, 13:00 and 20:30), navigating (walking at the tracked target),
looking at a merchant (Mira: name, role, services) and a colonist (Linn), pistol (first person) and rifle (third person)
in the Outer Berms, hurt, low vitality (Medical), food and water low and empty (Medical), dust front, the Anchor open in
first and third person (Device), a droid without the Tactical Sensor (Unresolved contact) and with it (name, level,
threat, status; THREATS tally; survey disc), a burn zone, Reduced Motion with low vitality, Larger Text at 1080 and 720,
1280 x 720 exploring and with the Anchor.

## Results

- Edit Mode, the programme filter: 416 / 417; the one failure is `PackPanelTests.PagesOfTheAnchorBarSwitchThePackViews`
  (`inv-scrap_alloy` expected, `inv-scrap_coil` found: the inventory builder's file). `OcularHudTests` (not in that
  filter): 45 / 45 after two stale assertions were corrected (UXML inline styles reach `style` only on a panel; an unset
  inline value reads Null).
- `check_hud_native.py` on hud3: 27 / 31. The four failures were one defect: no HUD button answered a click with Left
  Alt held (the pointer picked `slot2` with the cursor free, `pointer.json`), because UI Toolkit's Clickable matches
  modifiers exactly. Fixed in `CityHud` (each HUD button also accepts the click with Alt). On the next build in the
  tree (`inv4b`, 22:19, which carries every HUD edit): **31 / 31** (`native/hudcheck3`), and the captures here were
  retaken on it (`native/hud4`): the right-hand vignette goes with the Anchor up, and the burn card sits beside the
  vitals when it would reach the survey disc (`1300-30`).

## Not verified

- Salvage under the gaze with the Tactical Sensor (no heap settled at `east_wreck`; droids engaged there).
- Contrast numbers over sand (judged by eye only); frame cost of the side bands and the added fills.
- Seen and not fixed: two droids' enemy bars overlap when the droids stand close (`1300-30`, top centre).
