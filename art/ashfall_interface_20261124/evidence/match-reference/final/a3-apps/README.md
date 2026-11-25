# Map, Journal, Assistant and the first start in the game (25 Nov 2026, task `apps`)

Built to `boards/apps` (SPEC 1-4, RULES.md). Code and what changed: `anchor/APPS.md` section 12.

## Builds and runs

| | |
| --- | --- |
| Builds | `apps-b1` (03:10), `apps-b2` (03:34), `apps-b3` (04:12); every frame and check below is on `apps-b3` (which also holds the other writers' edits of that moment). Three of the four allowed. |
| Native check | `unity/tools/check_anchor_apps_native.py`: `apps-chk3` 73/73 at 1920 x 1080 and 1280 x 720 (the first start skipped there); `apps-chk2` 73/75 with the first start 4/4 (its two failures were the check reading the footer's `T` key cap as the Track button's; fixed in the check, passed in chk3) |
| Captures | `unity/tools/capture_anchor_apps_native.py`: `apps-cap5` (13:00) and `apps-cap4` (20:30, 1280 x 720, Larger Text, the first start); every step done |
| Edit Mode | `apps-em1`, the programme filter: 496 of 496 passed (on the tree at 04:35) |

## Files here

- `captures/`: the 24 final frames (13:00 twelve states; 20:30, 1280 x 720 and Larger Text three each; the first start
  three).
- `pairs/pair-NAME.png`: the board (left) beside the game (right) at the same size; the workspace is rectified from the
  snapshot's corners to 870 x 563 (`tools/pairs.py`, using `final/pages/tools/rectify.py`).
- `sheet-map.png`, `sheet-journal.png`, `sheet-assistant-first-start.png`: the pairs stacked per application
  (`tools/sheets.py`).

## What was seen, beside the boards

- **Map.** The sheet with the survey through the boards' ramp (teal), the four plates (source, north, scale with its
  bracket bar, the Pan / Zoom hints), focus brackets, re-toned marks on dark discs, the respawn ring, the red cross, the
  amber tracked ring, the white player arrow, Home's bed; labels in capitals off every trail, ring, mark and plate (no
  two overlap, checked); one scrolling column with key-cap buttons and the place list with the chosen place selected.
  Larger Text stacks the two buttons. At 20:30 the same.
- **Journal.** Tabs, the list with the scroll track, rows with glyph, title and giver, the tracked row's amber edge;
  the detail with the chip, the steps' boxes and amber band, NOW with its amber marker line, the reward, Track with its
  key cap; pinned: Track at 0.45 with the pin and no cap; a completed mission without Track; Ward notes with the sketch
  plate, the stamp question, its answer and the evidence. Larger Text fits.
- **Assistant.** The bar with `[Alt] + [←] [→]` (a lock on the unavailable one), home, the caption path, `Go [Enter]`;
  the page as kit lettering (heading in capitals, grey table heads, cyan `›` link rows, the sealed notice with its
  lock); search rows with glyph, title, kind and snippet, sealed in amber; no hits; the Archivist with its answer and
  SEE links.
- **First start.** Ring, glyph rows, module lines, `[Any key] Skip`, scrim and vignette right of centre over the spawn,
  as the board; Reduced Motion with Larger Text shows the whole log at once with 42-unit rows.

## Departures from the boards (and why)

- Data wins: the fixture's missions, places, pages and answers are the game's, not the boards' save (for example
  *A Receiver Unlisted* tracked, *Precision Rifle Barrel* as the open schematic).
- The evidence in Ward notes has no journal icon before each source: `journal-notes-text` stays one label because
  `check_freight_native.py` reads it whole.
- A label whose eight positions are all refused stays hidden (the rule working): in the Berms frame the Scavenger's
  camp sits on its trail beside the tracked ring and has no label; the PLACES list names it.
- The question field cuts its text at its edge without an ellipsis.

## Not this task's, seen on the way

- The journal's footer line is `CityHud.cs`'s (`↑↓ · Mission  T · Track`) on every page; SPEC 2.1's per-page line
  (Ward notes: `Wheel · Scroll`; pinned or complete: no `T · Track`) needs that line moved into `JournalPanel`.
- The notice band shows "Tracking …" in amber (the shell's style); RULES 3 has information notices `info` cyan + white.
- `T` pressed straight after `J` (focus set by code, no click yet) did not track in `apps-cap4`; after a click on the
  workspace it does (chk3, both sizes). Whether keys reach the workspace before its first click is the rig's.
- No interface sounds are wired (`CityAudio` has no cues yet); only a refused press plays `Unavailable`.

## Not verified

- Frame time with these applications open; the survey ramp's cost (one blit per layer on first open).
- The ramp shader on a renderer other than this OpenGL player; Larger Text at 1280 x 720; 20:30 for the pinned, notes,
  search and sealed states (13:00 only).
- Esc order: with the question field focused, Esc closes the Assistant at once (both sizes); the Map and the Journal
  close on the first Esc (no details state).
- Nobody has played it; no sound was listened to.
