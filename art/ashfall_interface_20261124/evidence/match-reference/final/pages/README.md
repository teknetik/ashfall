# The Anchor's character pages and Diagnostics in the game (24-25 November 2026)

Owner: the pages task (`CharacterLoadoutPanel.cs`, `AnatomyLayout.cs`, the Diagnostics part of `LatticeShell.cs`, the
marked pages section of `Resources/Interface/Anchor.uss`, their tests). What changed, item by item: `anchor/APPS.md`
section 10.2. Target: concept 1's workspace language (sections, cut frames, lettering, leader lines, boxes) as the
Inventory page has it, and concept 2's weapon card for the Equipment weapon pages.

## Files

| File | What |
| --- | --- |
| `contact.png` | The twenty final frames, each workspace rectified to 1305 x 845 (1.5 pixels per panel unit), labelled |
| `captures/` | The twenty whole game frames (1920 x 1080, or 1280 x 720 where named 720) from build pages4b, run `pages-cap5` |
| `tools/rectify.py` | Rectifies the workspace out of a capture from its `-anchor.json` corners (ImageMagick perspective) |
| `tools/make_final.py` | Copies the chosen frames and writes the contact sheet |

Scripts: `unity/tools/capture_anchor_pages_native.py` (every page at 13:00, 20:30, 1280 x 720 and Larger Text, plus a
selected weapon socket, chest box, implant socket and the three Stats groups at 13:00) and
`unity/tools/check_anchor_pages_native.py` (real input through the angled surface).

## Builds and runs

| Build | Runs | What it showed |
| --- | --- | --- |
| shot5 (the rig's, 23:12) | `pages-cap1` | First frames: sockets below the fold, the equipment atlas drawn whole in every box, Diagnostics rows without names and buttons off the panel, a tiny scan figure, Stats heads over the wrong columns, the street through the sections |
| pages1b (23:46; pages1 killed by the memory watchdog) | `pages-cap2`, `pages-chk1` 32/39 | Most layout fixed; the plate carrier could not be worn again (the fixture's Strength 10 against 12), Tab from another application does not switch (by design) |
| pages2d (00:12; pages2 failed on two other owners' files mid-edit, 2b refused, 2c killed) | `pages-cap3`, `pages-chk2` 26/35 | Box overlap gone, Diagnostics figure full height; the pack grid on these pages was 0 units tall in that tree (the inventory owner's work in progress), so every drag from the pack failed |
| pages3b (00:46; 3 killed) | `pages-cap4`, **`pages-chk3` 45/45** | Everything passes at 1920 x 1080 and 1280 x 720 |
| pages4b (01:25; 4 killed) | `pages-cap5` (the frames here), **`pages-chk4` 45/45** | Larger Text fixes only (Diagnostics rows stacked, body-box captions); the check passes again on this build |

`pages-chk3` (real X11 pointer and keys at the projected `screenCenter`, 1080p then 720p): a click selects the pistol's
grip socket and its pane shows; the button then reads "Remove mod" and Remove returns the grip to the pack while the
pistol stays worn (pack pistol count 0 before and after); the grip dragged from the pack onto its socket fits it; the
socket pane's Fit button fits it; Take off in the body map's inspector takes the chest piece off; the inspector's
candidate wears the field vest; dragging the chest box onto the pack takes it off; dragging the vest from the pack onto
the chest box wears it; an augmentation socket selects; the socket pane installs an augmentation; "Remove
augmentation" removes it and the implant stays; dragging an augmentation from the pack onto a socket installs it; + on
Strength spends an attribute point (10 → 11); + spends skill points; Diagnostics installs Field Scan Ping from its chip,
Load reserves its 3 NCU (2 → 5 of 6), Bind then key 5 puts it on 5, Unload frees the capacity; Ctrl+Right / Ctrl+Left
walk Equipment → Implants → Stats and back; Right on PRIMARY moves focus to SECONDARY; F1 opens Diagnostics; Tab inside
Diagnostics moves focus and stays; Ctrl+Right opens the Assistant, Ctrl+Left returns, F1 closes; the drag from the body
map starts; **Esc during it leaves no drag label and the piece where it was, and closes the application in the same
press** (GameSession, as on main); then Esc pauses and Esc resumes. No runtime exceptions.

Edit Mode (`em-pages1`, the programme filter, on the tree before build pages4b): **479 of 481**. Failed:
`CharacterSheetTests.LegacyLinesAreHiddenAndTheSummaryShowsOnlyWhatChanges` (mine: it had never run; it expected
"AUGMENTATIONS 0 / 0" where the fixture's fitted core unit offers three sockets: corrected to "0 / 3", the model's
answer) and `LatticeWristVisualTests.ArmWaitsForTheWeaponAndTheWorkspaceWaitsForTheArm` ("the workspace waits for the
arm", expected 0, was 0.936: the rig's file, not changed here). After the correction, `em-pages2b` (CharacterSheet,
AnchorDiagnostics, LoadoutFix, CharacterLoadoutPanel): 29 of 29.

## Page by page (frames from pages4b)

- **Equipment, weapon pages** (`1300-eq-primary`, `1300-eq-secondary-socket`, `2030-eq-secondary`): concept 2's card in
  the first view: the weapon in its slot box and DMG / RPM / RANGE on the left, ACCURACY / RECOIL / CONDITION and MOD
  SLOTS on the right with three sockets (box and name), the skills note under them, the selected socket's pane next,
  statistics below (they scroll). The foot names the selection and says what Remove takes. The preview column has a
  backing now.
- **Equipment, ARMOUR & KIT** (`1300-eq-armour-chest`, `2030-eq-armour`): nine boxes beside the live colonist, none
  overlapping, each with its own picture (no more atlas sheets), leaders to the dots; the inspector beside it.
- **Implants** (`1300-implants-socket`, `2030-implants`): the scan with the Lattice line, core units marked, AUG 1-3
  sockets in one row, the socket pane.
- **Stats** (`1300-stats`, `1300-stats-attributes`, `2030-stats`): heads over their columns, the breakdown as rows in its
  own scroll, CARRIED over capacity in amber.
- **Craft** (`1300-craft`): the inventory section's (see below); it shows eight cells a row and the card's parts on their
  own lines.
- **Diagnostics** (`1300-diagnostics`, `2030-diagnostics`): the figure the height of its section with the three ports
  on the right; every program named over KIND · NCU, state and actions inside the panel.
- 1280 x 720 (`1300-720-*`): the same layout at about 0.6-0.7 pixels a unit: captions are 8-10 px there (SHOT-v2's
  known 720p figure).
- Larger Text (`1300-large-*`): the weapon card stacks, the boxes keep their height (the map scrolls when five cannot
  stand), Diagnostics rows stack name / kind · NCU / state / actions, readouts two a line.

## What still differs or was not verified

- The pages use the kit's faces and tones but not concept 1's hologram figure: the ARMOUR page shows the colonist in
  full colour (concept 2's device does too); the Implants scan is the measured x-ray picture.
- Several lists end on a half-visible row (statistics, the inspector, the software list): they scroll; the review's
  "whole rows only" is not done on these pages.
- Under Larger Text the weapon card's sockets and the Diagnostics actions are below the first view (they scroll).
- The pack column, its tools and grid on these pages, and the Craft page are the inventory section's (review-2 findings
  3 and 18); this section had rules for them for one build and removed them when that owner restyled both.
- `CharacterLoadoutPanel.DropElsewhere` (review-2 I1) is the hook for the Items page's figure drop; PackPanel does not set
  it yet, so a pack item dropped on the Items page figure still gets the loadout's refusal.
- Not seen: the pages with Reduced Motion on (nothing on them animates), a controller, a 4K screen; frame cost with the
  ARMOUR page's live colonist and the preview camera. The check runs Larger Text only in the captures, not with input.
