# Apps boards, round 2: what changed

24 November 2026, task `fix-apps`. Every finding of the independent review (`REVIEW-1.json`, 17 findings) and every
remaining item for apps in the first round's final check (`VERIFY-1.json`) is listed below as **done**, **partly done**
or **rejected**, with the reason. The boards follow `boards/RULES.md`, which binds all five families; `SPEC.md` has a
section "Shared rules applied". Pictures: `sheet-1.png`, `sheet-2.png`; checks in `png/check/` (`report.txt`: all 29
boards free of cut lines, under-size lettering and lettering under the beam cut or outside the corner cuts).

## Round 2 across every board (RULES and the fixed panel)

- **Re-laid on the 870 x 563 panel** (RULES 6, SHOT-v2 4): body 836 x 407 (389 with Larger Text), the bands as built in
  `Anchor.uss`, the beam cut 244 x 34 and the 45-unit corner cuts drawn and masked. Map sheet 490 wide, side column 330;
  journal list 296; assistant ask column 316. The round-1 rule "left columns end at y 586" is gone (nothing is under
  the cut at this size).
- **Key hints by RULES 1**: 22 caps with the glyph at 14 `white`, words text 400 at 16 `white-dim`, 8 and 24 gaps,
  `M / Esc Close` with the `/`, pairs `[←] [→]` in separate caps, mouse icons for Drag and Wheel; the way out last at the
  right end; whole hints drop by class (E, D, C, B). What survives on each board is recorded in SPEC 0.4.
- **Focus, selection, disabled, overflow** by RULES 2.3, 3 and 4 (tracks drawn only when content is taller, measured on
  the rendered board).
- **Found while re-laying, proposed to the shell owner** (SPEC 6): the 45-unit `cornerCut` masks the close box's corner
  and the footer's "Close" (the first-pass game frame shows it cut); the boards move the close box to `right: 40`
  (header `right: 76`) and give the footer `padding-right: 28` and a 33 corner on its band.

## REVIEW-1.json

| # | Board(s) | Finding | Status | What was done, or why not |
| --- | --- | --- | --- | --- |
| 1 | journal-5 | Shows a save the game cannot hold | **Done** | Rebuilt from a reachable late save: field order 11 *Long Arm* current, orders 1-10 complete, *Med Run* done, *Word from the Karaveen* open, the home leased and used, *A Receiver Unlisted* open and tracked (AutoTrack prefers it). Listed in `QuestJournal.Rebuild`'s order (Arrival, Primer, orders, errands, Home, freight); the longest strings kept. |
| 2 | boot-1, 2, 3 | Lettering fails over a bright frame; grey module and skip lines; halo 0.85 | **Partly done** | Module lines `white-dim`, the skip word `white`, a soft scrim texture behind the log and ring (not a rectangle, clear of the colonist). Measured against the brightest pixel under each line: 10.9:1 or better over the 17:00 spawn, 5.9:1 or better over the bright 13:00 Lattice Jack court (was 1.95:1). **Rejected, halo alpha:** the board's 0.85 is the sRGB-blended equivalent of the game's 0.967 in linear blending (KIT "Linear blending", RULES KIT note 6); drawing 0.967 on the board would flatter it. **Rejected, "not the spawn":** the 17:00 backdrop is `evidence/main-menu/a7-started-new-game.png`, the new game's start at the East Gate in third person (Vex beside the colonist, Hill Tree 44 m ahead); it stays, and the 13:00 frame is the bright check. |
| 3 | map-1, map-2, ctx-map-day, assistant-1, assistant-5 | Captions in `cyan-dim` under 4.5:1 | **Done** | Group captions and table heads `grey`; section heads `cyan`; the header's `//` drawn `cyan` (RULES 7). `cyan-dim` is used only for lines and tracks. |
| 4 | all workspace boards | Type scale only safe at 870; panel size not agreed | **Done** | The panel is now fixed at 870 x 563 (RULES 6, SHOT-v2 4): one unit stays about one px, captions 14 units = 12.2 px at the far corner at 1080p; every board re-laid on it; 720p re-checked (about 8-9 px, as SHOT-v2 predicts). |
| 5 | assistant-1..4 | Reads as a web browser | **Done** | The address is a caption path (`WARD ARCHIVE › SCHEMATICS › …`) that becomes the TextField on focus or typing; back and forward are KeyCap-styled arrow buttons after an `Alt +` cap; the home button an icon; links are `cyan` text with a `›` and no underline (focus `cyan-bright` + `white` 2.5 outline, RULES 2.3, not brackets); search hits are rows like the journal's. Mechanics unchanged (`slate-address`, Enter, Alt+arrows). |
| 6 | assistant-3 | Two identical results | **Done** | Each row shows its kind as the index section it is listed under (SCHEMATICS, PARTS AND SALVAGE, PLACES, GUIDES, FIELD RECORDS, from `SlatePageInfo.kind` and `index.html`). The board now searches `barrel`, which includes a sealed schematic: `lock`, its locked hint in `amber-text`, keyboard focus on it. |
| 7 | map-1, map-4, assistant-1..5 | Footer hints dropped without saying so | **Done** (differently) | RULES 1.3 decides which hints drop and SPEC 0.4 records the survivors on every board. Each verb the footer cannot hold is shown elsewhere on the screen: the map's Pan and Zoom on a new hint plate on the sheet, C, F, T on the buttons, Alt ← → beside the history buttons (and in their tooltips), Enter on Go and Ask. **Rejected, shortening the owners' strings:** RULES 1.2 keeps the footer strings tools read as they are. |
| 8 | ctx-* , sheet-2 | In-context boards misleading (old HUD, wrong place, no arm, odd night frame, two left off the sheet) | **Partly done** | Six in-context boards on sheet-2, on two game frames of the SHOT-v2 pose with the new HUD, the arm, the device and the fan (`shot2` first pass at 13:00; the match pass at 20:30), the workspace at SHOT-v2 3.4's corners; the frames' own workspace blurred under ours; header, footer and journal agree with the frames' HUD. **Not done:** a Berms frame (none exists in the new pose; the Berms map state is shown flat). **Rejected:** the frames the review named (`1300-armoured-arm`, `2030-02-tab-first`) are the old pose with the old HUD, where SHOT-v2's corners would not be honest. |
| 9 | journal-3 | Footer offers ↑↓ and T on Ward notes | **Done** (differently) | A per-page line (`Wheel · Scroll     J / Esc · Close`) written by `JournalPanel`; the same mechanism drops `T · Track` when the selected mission is pinned or complete. **Rejected, `↑↓ · Scroll`:** the arrows do not scroll the notes (`JournalPanel.cs:67` returns and no ScrollView handles keys), so the hint would be false. |
| 10 | map-3, map-1, map-4 | Labels collide with labels, marks and rings; YOU ARE names a hidden label | **Done** | Region labels last at the lowest priority, hidden when they meet any label or mark; place labels keep off other marks and rings and try the right side, then the left; offset ring radius + 4 at the tracked and respawn places; the YOU ARE place gets priority 98. |
| 11 | assistant | No empty state, no refusal board | **Partly done** | `assistant-6-search-nothing` (`SlatePanel.cs:180`). **Not boarded:** the outside-link refusal (`:355`): no page in the shipped archive links outside it (all 135 checked), so the game cannot reach it; its RULES 3 look is specified in SPEC 3.6. |
| 12 | journal-2 | Disabled Track at 70 % against 45 %; no completed-mission board | **Done** | One treatment (RULES 3): 0.45, the `pin` icon, no KeyCap, the T hint not offered. `journal-6-completed`: COMPLETE, no NOW, no Track. |
| 13 | assistant-5, journal-2, map-4 | Columns overflow without a sign | **Done** (by RULES 4) | Every column that can overflow is a ScrollView with the track; the check confirms no line is cut except at a scrolled viewport's edge while its track shows. **Rejected, "4 units, cyan thumb" and "end at a full line or a fade":** RULES 4 fixes the track at 3 `cyan-faint` with a 3 `cyan-dim` dragger and allows the viewport edge to cut. |
| 14 | apps.css, map | CSS not buildable | **Done** | One text-shadow per label (the glow replaces the halo on the panel); the scale bar a drawn line with a dark under-stroke; chips on `bg-raised` with a toned outline (no off-palette fills); the boot's sweep without box-shadow. |
| 15 | apps vs other families | Hints, focus, tabs, money differ | **Partly done** | Hints (RULES 1), focus and selection (RULES 2.3) and tabs (RULES 7: in the Anchor the Journal tabs take the Anchor's selected look) now follow the shared rules. **Rejected, one credit format:** the footer shows what `LatticeShell.UpdateFooter` writes (`200` with the credits icon and tooltip); the format belongs to the shell and trade owners and RULES does not set it. |
| 16 | map-2 | The chosen place not marked on the sheet | **Done** | HOME's label `cyan-bright` and its mark inside a `Bracket` (36 x 36, length 8, 1.5 `cyan-bright`). |
| 17 | SPEC.md | Line numbers drifted; missing paths | **Done** | Member plus line everywhere, `A` given as a full path, `A/Scripts/Berms/FreightInvestigation.cs` and `A/Data/Crafting/WardFieldOrders.asset` named; lines re-read at about 23:00. |

## VERIFY-1.json (apps)

| Item | Status |
| --- | --- |
| Panel the wrong size (870 x 659) | **Done**: every workspace board re-laid on 870 x 563, Larger Text included. |
| No fix round on disk; boot over a daytime frame | **Done**: this round; the boot measured over 17:00 and 13:00 (review 2). |
| Footer hints disappear with no rule | **Done**: RULES 1.3 and the per-board record (review 7). |
| Columns cut mid-line with no track | **Done**: RULES 4 everywhere (review 13); `report.txt` lists no cut line. |
| Hint lettering differs between areas | **Done**: RULES 1.1. |

## New boards

`journal-6-completed`, `assistant-6-search-nothing`, `ctx-journal-night` and `ctx-assistant-day` (both on sheet-2 now),
and the check `png/check/check-boot-2-over-1300.png`.
