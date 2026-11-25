# Conversation boards: second round (24 Nov 2026, about 23:00)

What this round was asked to settle: the family's entry in `boards/VERIFY-1.json` and the shared rules in
`boards/RULES.md` (key hints, focus, the bark caption, and a record of the bark caption's shared element that the
benches family can cite). Every finding below is **done**, **partly done** or **rejected**, with the reason. Section and
board references are to `SPEC.md` and `png/`. Nothing in the game was changed, built or run.

## A. VERIFY-1, conversation ("ready": true, four items remaining)

| # | Finding | Outcome |
| --- | --- | --- |
| A1 | KeyCap glyph size undecided between areas (caption 14 here, label 18 on benches and in KIT.md) | **Done.** RULES 1.1 settles it as the built start menu draws it: caption 14 in a 22 px cap, 18 in a 28 px cap at Larger Text and `small-window`. The boards already drew that; SPEC 7 now cites RULES 1.1 instead of leaving it open. KIT.md is not this family's file (RULES lists it under "KIT.md to reconcile") |
| A2 | The bark caption's one element with two looks is not recorded in the benches SPEC | **Partly done.** SPEC 2.2 is now the citable record, written to RULES 5 to the letter (tree, code, both looks, specificity, the bench callers `BenchVoice.cs:99` and `BenchTutor.cs:238`), and the new board **b04** draws both looks over real frames, measured: in play (falloff, chevron, no plate), at Brann's bench (plate 477 x 59 inside the covered rect 580, 68, 760, 84) and at Torr's armour bench at Larger Text (plate 390 x 65 inside 580, 68, 760, 92). Not done: the line in `benches/SPEC.md` 2.4 itself, which is outside this folder; SPEC 2.2 repeats RULES 5's wording for it |
| A3 | Only c15 uses the real 1:1 framing; contrast measured in sRGB, not the game's linear blending | **Partly done.** New **c17**, a second real 1:1 frame (first person, below). `contrast_check.py` now also gives a **game estimate**: each pixel's board alpha recovered from a bare and a scene-only render, converted to the game alpha by the token generator's rule (match over reference sand) and blended in linear light. Every line stays above 4.5:1 against the brightest pixel in both: at least 5.87 on the boards and 5.41 in the estimate (c10's name). Not done: the other day boards keep their scaled backdrops (the other 1:1 captures on disk carry the same old panel, SPEC 7); the estimate is not a native frame and treats every backing as the halo colour |
| A4 | c08 is a layout check for an unreachable state; c07 stands in for first person; no board shows a true first-person conversation | **Done for first person; c08 kept.** New **c17**: Vex in first person (Centred) from the native capture of 22 Nov at 1:1, with the old interface's rectangles (read from the capture's own layout file) filled by push-pull smoothing (`tools/prep_firstperson.py`); a 720 check too. c07 is relabelled as what it is (an eye-line LowerThird shot). c08 stays, labelled on the board as not a reachable state: it is the only check that four replies (`GameSession.MaxChoices`) fit |

## B. RULES.md as it applies to this family

| Rule | Finding | Outcome |
| --- | --- | --- |
| 1.1 | Hint word in the text face **400** (the boards used 500) | **Done**: every c-board, d02, d03 |
| 1.1 | 24 from the end of one word to the next cap (round 1: 24 between boxes, so 25.5 before `close` with its border) | **Done**: `.cv-hint` margin-left 24, `.cv-hint.first` 0 (USS has no sibling combinator), `close` margin-left 16 + padding 8 |
| 1.1 | Row 32 when it holds a focusable hint, **40** at Larger Text / `small-window` | **Done** (c09: 372 x 40) |
| 1.1 | KeyCap 22 / 28, glyph caps 600 14 / 18 `white`, outline 1.5 `white-dim`; words `white` over the scene; halo | **Done** (already so); KeyCap also gets its kit halo (`halo="true"`, a box-shadow stand-in on the boards), since it sits over the scene |
| 1.1 | Several keys, mouse icons | **Rejected as not applicable**: each hint is one key, and the game's dialogue hints name no pointer input (`CityHud.cs:382`); a mouse hint would be a new string (SPEC 4) |
| 1.2 | Order as the game writes it, the way out last; on a frameless screen the last hint of the bottom row | **Done** (already so): Tab Select, Enter Confirm, then `close` |
| 1.3 | Drop by class | **Done as a record** (SPEC 1.5: Esc Close A, Enter Confirm D, Tab Select E). The row is at most 372 px in a 1320 / 1360 px block, so it never drops; no board needed |
| 2 | Pressed lettering 0.8 for `press` 60 ms | **Done**: pressed reply label `cyan` at 0.8, bar 4 `cyan`; pressed `close` glyph and word `cyan` at 0.8 (d02) |
| 2 | Selection never uses the focus shape; disabled takes no focus | **Not applicable**: a conversation has no selection and no disabled control (stated in SPEC 1.5, 4) |
| 2.2 | Reply rows: bar 2.5 x 20 for the diamond, Bracket 8 / 1 `cyan`, band, `white` | **Done** (it was this family's look; RULES took it from here). Bracket now carries its halo so its 1 px corners hold where the band has faded |
| 2.2 | The `close` hint's focus: Bracket 1.5 `cyan-bright` length 6, padding 0 8, fill `bg-raised`, lettering and KeyCap outline `white` | **Done**, replacing round 1's 1.5 px `cyan-bright` outline from system.css (c12, d02, c12 at 720) |
| 2.2 | Hover: weaker form, hovered hint's KeyCap `cyan`, the fill at 0.45 | **Done** (d02 bottom right) |
| 2.2 | Motion: `Bracket.PlayLock()` on focus, band 90 ms | **Done** in SPEC 1.2 (FocusInEvent on each choice and on `close`) and 1.7 |
| 3 | Refused at the moment: notice `warning` `amber` + `amber-text`, the control's outline `amber` for 60 ms | **Done**: the notice was already so (c05); the refused reply's brackets and bar now turn `amber` for 60 ms (d02 row 5; SPEC 1.4, 1.7; a `refused` class from the `SoundRequested` handler). The reply's brackets and bar are read as its outline: it has no other |
| 3 | Information notices `info` `cyan` + `white` | **Done** (already so) |
| 3 | Unavailable / disabled look and reason line | **Not applicable**: replies are hidden when their condition fails, never disabled; the game holds no reason string for them (SPEC 4) |
| 4 | Notices never cut, never an ellipsis | **Done**: `modal-notice` (a Label) now wraps, icon absolute at the first line; **c16** shows the longest notice found in a conversation (the lease taken, 108 characters, `GameSession.cs:383`) at Larger Text: it fits on one line (1200 px wide box) |
| 4 | Single lines fit the longest real string at both sizes, else wrap | **Done**: the widest plate (c14, 701 px), reply (c11) and line (c09) fit at Larger Text; a reply wider than the column maximum wraps its label (SPEC 1.2) |
| 4 | ScrollView with the track where content can outgrow its box | **Partly done**: the block never needs it (it grows upward from `bottom: 40`; `modal-scroll` is sized to its content and never cuts). SPEC 8 records the fallback (max-height and RULES 4's track) if a future line ever pushed the block above y 120 |
| 5 | Tree with `bark-falloff`, `bark-plate`, `bark-head` (`bark-chevron` x 2), `#bark-text` | **Done**: boards and SPEC 2.2; chevrons now carry class `bark-chevron` |
| 5 | Measure the line only: falloff `(760 - w) / 2 - 200`; plate `min(w + 64, 760)` | **Done**: round 1 measured the name row too and sized the plate to the line alone; both corrected (b01-b04) |
| 5 | Bench look: CutFrame cut 8, line 1, `amber-dim/0.7`, `bg-panel`, padding top 8 (6), 59 high for one line; speaker with `af-glow-amber`; line body 18 (23) with `af-glow-white`, wraps at 720, margin-top 3; falloff and chevrons hidden | **Done**, drawn on b04 (59 and 65 high measured). Bottom padding 8 (5 Larger) is this family's reading of "59 high for one line" and of the 92 px Larger rect |
| 5 | Specificity: bench rules prefixed `.assembly-open #hud.ocular #bark-caption` | **Done** in SPEC 2.2 |
| 5 | `Show(who, text, side)` | **Done** in SPEC 2.2 as `side = 0` by default, so the two bench callers need no change |
| 7 | Letter-spacing in USS: tracking x 100 / size | **Done**: the name plate's `7px` corrected to `6.8px`; speaker `10.7px`; tag `3px` |
| 7 | Hint rows over the scene: falloff at least 24 beyond the row; `white` words; 4.5:1 against the brightest pixel at 13:00 and 20:30 | **Done**: the falloff reaches 70 below and 300 beside the block; hint words 7.09:1 board / 6.63:1 game estimate at worst by day (c05), 10.03:1 at 20:30 (c12) |
| 7 | No lettering in `cyan-dim` / `cyan-faint`; button labels as the game writes them; KeyCap glyph `white` | **Done** (already so) |

## C. The independent review (REVIEW-1), status after this round

All twenty findings were answered in round 1 (SPEC 9). This round changed four of the answers:

| Finding | Now |
| --- | --- |
| `close` focus unspecified (asked for system.css's outline) | **Superseded by RULES 2.2**: brackets, fill and white KeyCap (B above) |
| Key hints unlike the start menu | **Done to RULES 1.1** (word face 400, gaps, row heights) |
| Bark caption drawn two ways | **Done to RULES 5** and board b04 (A2) |
| Stale line numbers | **Done again**: `CityHud.cs` changed at 22:00 and was re-read at 23:00; its numbers in SPEC 1 are from that read (`closeBtn.text` :380, footer :381-382, dialogue block :391-395, `UpdateDialogueLayout` :533-546, `DialogueHeading` :548-555, radio :362, hosting :342, notice :360, focus start :475) |

The other sixteen stand as answered in round 1; the sheets are 8-bit and 17.1 / 17.7 MB.

## D. What changed on disk

- `conversation.css`: hint word 400, gaps, row heights; `close` focus, hover and pressed looks; Bracket stand-in with
  halo; KeyCap halo stand-in; pressed 0.8; refused class; wrapping notice (no `calc()`); bark chevron class, bench
  plate and bench look; `.scope` for one Larger Text strip.
- `tools/build_boards.py`: the above, boards **c16**, **c17**, **b04**, d02 (refused row, the `close` hint's four
  states), d03 labels; 720 checks now also for c12 and c17.
- `tools/prep_firstperson.py` (new), `work/bg-vex-fp-1to1.png`, `work/backdrops.json` (its record).
- `tools/contrast_check.py`: game estimate, the `close` fill and the bench plate kept in the bare render, 20 boards.
- `tools/measure_dom.py`, `tools/make_sheets.py`, `tools/list_layout.py` (new), `tools/review_crops.py` (new).
- Every board re-rendered; `check/*-720.png` for seven states; `check/contrast.json`; `sheet-1.png`, `sheet-2.png`.
- `SPEC.md`: sections 0-7 updated, section 8 "Shared rules applied" added, round 1's review response is now section 9.

## E. Not checked

Anything in Unity. Specifically: `--af-tone` per state on a KeyCap or Bracket through USS; the Bracket's halo and 1 px
line over a busy scene in motion; the wrapped `modal-notice` Label with an absolute icon child; `MeasureTextSize` at
the bench's 18 px; the bench plate drawn by UI Toolkit inside the shared tree; `PlayLock` on `FocusInEvent` after
`close` moves parent. The game estimate of contrast against a native 13:00 or 20:30 frame. Every notice text a field
order can raise during a conversation (the ones read are listed in SPEC 1.3). The c17 frame's filled areas are
smoothing, not the game: the second reply's lower half and the hint row sit over the filled old hotbar.
