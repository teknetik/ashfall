TASK apps: the Map, Journal and Assistant, and the first start, are rebuilt to the apps boards and running in the game. All checks and tests pass. One problem is still open: pressing T straight after J, before any click, did not track the mission (details below).

**Builds and results**
- **Builds:** 3 of the 4 allowed. All final frames and checks are on `apps-b3`.
- **Native check:** `check_anchor_apps_native.py` passed 73/73 at both 1920x1080 and 1280x720 (`apps-chk3`). It uses real input through the angled surface:
  - **Map:** M, the bar, drag, wheel, Centre on me, Whole sheet, a place in the list, Show on the sheet, no overlapping labels, Esc.
  - **Journal:** J, the bar, clicking a mission, T tracks it, the Track button, T refused on a pinned mission, the Ward notes tab, Esc.
  - **Assistant:** L, the bar, address search with the caption path, result links, back button, Alt+Left/Right, a search with no results, Ask, Esc.
  - **First start:** the skip passed 4/4 in `apps-chk2`.
- **Edit Mode** with the full filter: 496 of 496 passed. New tests: four label/edge-arrow tests in WorldMap, one each for the Journal panel and the Assistant panel, and `LatticeFirstStartTests`.

**What the frames show beside the boards**
- **Map:** the survey picture in the boards' teal (a new shader, `Resources/Interface/Shaders/AnchorMapSurvey.shader`), plates, focus brackets and the re-coloured marks. Labels follow SPEC 1.4 and stay off trails, rings, marks and plates. The right column scrolls as one, with key-cap buttons.
- **Journal:** list and detail scroll on their own, with status chip, step boxes, NOW, reward and Track. A pinned mission's Track is unavailable (pin, no key cap); a completed mission has no Track. Ward notes match the board.
- **Assistant:** history key caps, caption path, pages in the kit's lettering, search rows with their kind, sealed pages and "no pages match".
- **First start:** ring, lines, modules and skip are almost identical to the board, including Reduced Motion with Larger Text.
- All applications now sit on the panel's own backing, so the street no longer shows through.

**Departures from the boards**
- The game's data wins over the boards' save: different missions, schematic and answer.
- No journal icon before each evidence source: `journal-notes-text` stays one label because `check_freight_native.py` reads it whole.
- A label refused in all eight positions stays hidden, as the rule says. In the Berms frame that hides the Scavenger's camp label; the PLACES list still names it.
- The question field cuts long text without an ellipsis.

**Still different or not mine to change**
- **T straight after J:** with focus set by code and no click yet, T did not track (`apps-cap4`). After a click it works. This is likely whether keys reach the workspace before its first click, which is the rig's area.
- **Journal footer:** the per-page footer (SPEC 2.1) is written by `CityHud.cs`, so it is unchanged.
- **Notice band:** it shows "Tracking …" in amber, not the info colours. That is the shell's styling.
- **Sounds:** no interface sounds are wired, because `CityAudio` has no cues for them yet.
- **Not verified:** frame time with these applications open, Larger Text at 720p, and 20:30 for the secondary states.

APPS.md has a new section 12. Evidence (24 captures, board pairs, README) is in `art/ashfall_interface_20261124/evidence/match-reference/final/a3-apps/`.

Sheets:
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-apps/sheet-map.png
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-apps/sheet-journal.png
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3-apps/sheet-assistant-first-start.png
