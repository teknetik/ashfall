# System boards: round 3 changes

24 November 2026, night. The family's third round: the four items the two independent reviewers of the round-two
boards still found. Round 2's findings (`VERIFY-1.json`, `RULES.md`) and what became of them stay in `CHANGES-2.md`;
`REVIEW-1.json` is answered in `SPEC.md` section 11. Every board was rebuilt (`tools/build.py`), all 37 re-rendered
(`tools/render.sh`), fit-checked (0 overflows on all 37), and the changed ones looked at enlarged (`tools/crops3.sh`,
`work/crops3/`, `work/crops3-sheet.png`). Nothing under `unity/` was touched; nothing was run in Unity.

Status: **done**, **partly done** (what is left and why), **rejected** (why).

## The reviewers' items

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| 1 | For the owner: the notice plate as built (`CityHUD.uxml:120-123`, `bg-panel/0.75`) measures 3.6:1 for white text and 2.1:1 for the NOTICE caption over the sunlit paving of 18; the red title is 3.5:1 (large text); the boards keep the plate because it is not System's | **Done** as a question for the owner; **a board change is rejected** (the plate is the Ocular HUD's element, ARCHITECTURE 8, and the boards show it as built) | Now **question 8** in `SPEC.md` section 9 with the numbers, the default (full `bg-panel`, on which the card measures 10.3:1, or a falloff) and the method; SPEC 1 and 7 point to it. Boards 18 and 19c carry a one-line amber **board note** (furniture, not design) on open paving: "OWNER, QUESTION 8 · NOTICE PLATE AS BUILT: TEXT 3.6:1, NOTICE 2.1:1 OVER THIS PAVING (OCULAR HUD ELEMENT)" (19c: 3.9:1, 2.2:1). Re-measured: unchanged (`work/contrast-frames.json`) |
| 2 | The reviewer enlarged only 01, 07 and the knock-down card; 15-17 and 20-22 were seen at sheet scale only; contrast was not re-measured | **Done** | Enlarged and looked at: 15, 16, 16b, 16c, 17 (left column, 150 %), 20, 21, 21b, 21c (photo panel, 130 %), 21d, 22 (100 %), 22b (150 %), the 720 Settings and Credits rows (300 %). No defect found in them. Their strings re-checked in the source: "The saved game cannot be read; Continue starts a new game." (`WardSaveGame.cs:235`), "Capturing…" (`PhotoMode.cs:438`), "Capture failed: " + the authored "The render pipeline cannot render the supersampled copy." (`:464`, `:478`), "Saved … \nand …" (`:518-519`), "GAME PAUSED" (`PhotoMode.uxml:10`, `PhotoMode.cs:345`), "Credits unavailable." (`CityHud.cs:439`). Contrast re-measured with both scripts after the rows moved; `contrast_frames.py` now also measures the bottom hint row of Settings (06b, 11, 07), Credits (22) and the start menu (15): words 13.98-14.16:1, KeyCap glyphs 17.56-17.80:1 in the game; pause rows 13.83 / 14.04 / 13.92. Nothing on a System screen moved by more than 0.05 |
| 3 | 10: the KeyCap inside REVERT is 20 high (`system.css:222`) and inherits the button's 2 px tracking (`:215`), reading "E s c"; every other KeyCap is 22 with an untracked glyph (trade's button caps 22, `trade.css:125`) | **Done** | `.btn .keycap` no longer overrides the height: the plain cap, 22 (28 Larger Text). `letter-spacing: 0` on `.keycap` itself (and on the hint word and the "/" sign), because USS inherits `letter-spacing`. Cap to label 8 (was a 10 margin plus a 10 px spacer element in `build.py`, both gone), as RULES 1.1 and trade. Measured on 10: the cap is 32 x 22 at (651, 850); crop `work/crops3/a-revert-keycap.png` reads "Esc" |
| 4 | 15, 16, 16b, 16c and the Settings and Credits bottom rows: `.hints` is 32 high at bottom 48 (`system.css:82`), so Tab and Enter sit at y 1016, 5 px above the built menu's 22-high row (y 1021, `StartupMenu.uss:100-101`); RULES 1.1 allows 32 only for a row with a focusable hint | **Done** | `.hints` is **22 high at bottom 48** (28 with Larger Text and small window, `StartupMenu.uss:125`) on every bottom row: Settings, Credits, the start-menu boards 15-17, P1. Only the pause row (`hints--close`) keeps **32** (40), because it holds the focusable [Esc] Resume. One step further than asked: the pause row sits at **bottom 43** (42) so its caps share the same centre line; otherwise it would have kept the 5 px jump between pause and Settings. Measured with the new `tools/hintrow.py` on the pictures and on `menu/board.png`: caps y 1010-1031, centre 1021 on the menu board and on 01, 02, 05, 08, 15, 16, 17, 22, 22b, P1; Larger Text 1004-1031, centre 1018 (04, 14). Side by side in `work/crops3/b-rows-stacked.png` |

## Found in this round

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| N1 | `SPEC.md` 4.1 item 4 derived the Settings frame's maximum height at 125 % from a 32-high bottom row (640) | **Done** | Recomputed for the 22-high row: `root height - 120 - 94` = **650** at 125 % (644 with Larger Text); the pause column and keys still clear the pause row (top at root height - 75) |
| N2 | Nothing in the Interface-scale checklist said the menu's and these screens' hint rows must stay on one line at other scales | **Done** | Added to 4.1 item 4 (capture menu and Settings at 90 % and 125 %, compare with `hintrow.py`), and item 9: confirm in Unity that `letter-spacing: 0` on the cap wins over the button's inherited em/100 tracking |
| N3 | `contrast.py`'s bottom-hint region (y 1002-1032) was drawn for the old row | **Done** | Moved to y 1004-1038 to cover the caps at 1010-1031 |
| N4 | The fit check measured no hint row or button cap | **Done** | Every bottom row reports a `hints` box and the REVERT cap a `keycap-revert-video` box (`fitcheck.sh`); all as above |

## Re-rendered and checked

- All 37 boards re-rendered; the changed pictures are 01-17, 22, 22b, P1 and the five `s720-*` (rows and the cap), 18
  and 19c (the owner's note). The knock-down card and the photo panel are otherwise unchanged.
- 1280 x 720 redone for the main states (`tools/check720.sh`, `work/crops720-sheet.png`): s720-01 pause (row 40, the
  focus bar beside [Esc] Resume), s720-07 and s720-11 Settings and s720-22 Credits (rows 28), s720-20 photo, 19c and 16
  scaled. Smallest lettering 18 panel units (12 px at 720); 0 overflows.
- Contact sheets rebuilt: `sheet-1.png` 3824 x 2304, 5.1 MB; `sheet-2.png` 3824 x 3456, 10.6 MB; both 8-bit RGB.

## Not checked

- Nothing was built, run or captured in Unity: the untracked cap inside a tracked button, the hint rows' centre line
  against a native capture of the built menu (only against the menu's board picture), and the pause row at bottom 43.
- Contrast is a composite (one brightest pixel, 1 px blur, halo not counted), not a capture of a System screen.
- The owner's note on 18 and 19c crosses the scene and, on 19c, a colonist's legs: it is furniture and was placed clear
  of the HUD's own elements, not judged as design.
- 16:10, 21:9 and 4K were not drawn; no sound was listened to.
