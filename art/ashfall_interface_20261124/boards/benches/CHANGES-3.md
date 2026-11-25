# Benches: third round (24 November 2026, night)

The five items two independent reviewers raised on the round-two boards, and what became of each. `CHANGES-2.md` (the
round-two record of `REVIEW-1.json` and `VERIFY-1.json`) is unchanged. Rules: `../RULES.md`; this round touches 1.1
(key hints) and 5 (the bark caption).

Status: **done**, **partly done**, **no change needed**, or **rejected** (with the reason).

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| 1 | a1-a9: the bench caption plate is sized by character count (`tools/build_boards.py:659`, len x 8.5 + 64), not by the measured line as RULES.md 5 and SPEC 2.4 say; a2 496 px for a 336 px line, where the rule gives 400 | **Done** | `caption()` no longer computes a width. It writes the 760 strip at (580, 68) with an empty, hidden plate; `tools/check.js` `barkPlates()` measures the rendered `.bark-line` (the widest line box of a Range over its text, as conversation b04 does) once the fonts are in, sets the plate to `min(w + 64, 760)`, centres it on x 960, sizes its height from the content (top padding + 2 below) and draws the `CutFrame` (cut 8, line 1, `amber-dim/0.7`, `bg-panel`). A board rendered without the script shows no plate, so a missed measure cannot pass for a right one. Measured (`tools/platecheck.json`): a1 353 x 59 for a 289 px line, **a2 401 x 59 for 337**, a3 477 x 59 for 413 (conversation b04 draws the same line at 477 for 413), a6 319 x 59 for 255, a9 495 x 66 for 431 at Larger Text. a4, a5, a7 and a8 show no caption. The fit check now also fails a board whose caption line is not 32 inside its plate (20 once the plate is at its 760 cap) |
| 2 | r8 (named Lock / Unlock buttons and focus), j2 (row focus, footer, Esc Close) and the a1 legend pass at 1x; the counts lines are caption 14 | **No change needed** | Kept as they are |
| 3 | Not checked by the reviewer: a3-a9, j1, j3, j4, r2-r7, r10, r11 beyond the contact sheet; FabricatorPanel's actions not compared line by line beyond R11/R12 | **Done** (checked here) | Every one of those boards looked at full size (1920 x 1080), small lettering enlarged where it mattered. Actions compared with `FabricatorPanel.Refresh` (`A/Scripts/Crafting/FabricatorPanel.cs:230-343`) for r2-r6 and r10: Fabricate shown unless the schematic has an assembly (`:324, 329`; Gyro-Braced Grip has none, the Field Vest and Wound Copper Coil do, `WardCrafting.asset:439, 1231`), Build by hand / Back to the bench (`:327-328`), Fit and Remove texts from the selected mod's slot or "Fit to weapon" / "Remove" (`:335, 337`), all four disabled while a job runs and Pin left enabled (`:268, 330, 335, 337`), Pin hidden for an unknown schematic (`:275-276`), "Pin instead" when another is pinned (`:282`), the busy reason (`:338`), list tags in the code's order (`:252`), Cancel focused while busy (`:155`). No mismatch found. Two presentation points seen at 1x are recorded in SPEC 5, not changed: the 14 px `craft` icon before "Ready" reads as an X; the NOW and WITH MOD headers sit 11-14 px apart. The Field Arm Guards' gloves picture is the game's (`CityCatalog.asset:1023`) |
| 4 | a1-a9, Brann's caption: the same as item 1 (a2 497 for 337, about 401 by the rule; a1 437 for about 288, about 352 by the rule) | **Done** | As item 1: a2 401, a1 353 (the reviewer estimated the line at about 288; measured and rounded up it is 289) |
| 5 | a1-a9: "Hold [Backspace] Pack it in" puts a word before the cap; RULES.md 1.1 puts the cap first; system drew the same pattern as "[Alt] Hold for the cursor" | **Done** (cap first, no exception asked) | `[Backspace] Hold · Pack it in`: the game's words in the game's order with its own separator, only the key moved to the front (the same move system made for "Hold Alt for the cursor"). At Larger Text the stacked control reads `[Backspace] Hold` over `Pack it in`. `assembly-abandon-label` keeps its text "Hold Backspace · Pack it in" (`AssemblyHud.cs:79`; read by nothing outside `AssemblyHud`, SPEC 2.2); the hint is drawn by children. `kit.py` keeps `word_first` but no board uses it now. SPEC "Shared rules applied" 1.1, 2.3 and 2.4 updated |

## Rendered and checked

- Rebuilt every board from `tools/build_boards.py`; re-rendered the eight that changed (a1, a2, a3, a4, a5, a6, a7, a9;
  a8 has no caption and no bottom band). The generator changes are in `caption()` and `abandon_control()`, which only
  the bench boards call, and the new `check.js` step acts only on `.bark-bench`, so the r and j renders were kept; r8
  re-rendered as a spot check matches its kept picture pixel for pixel (`magick compare -metric AE`: 0). The pages
  are not under git, so no other r or j page was diffed.
- Fit check on all 24 boards: no problem (`tools/fitcheck.json`).
- Enlarged crops of every changed plate and pack-it-in control (300 %, `work/r3/`), looked at; the a7 held state
  (fill under the lettering, cap and words `white`) and the a9 stacked control included.
- 1280 x 720 redone for r1, a2 (with a new crop of the caption plate), j2, and added for a7 and a9 (`png/720/`).
- `sheet-1.png` and `sheet-2.png` rebuilt: 3792 x 3012, 8-bit, 6.6 MB and 10.5 MB.

## Not checked

- Nothing was built or run in Unity. The plate width comes from Chromium's line measure with the kit's fonts;
  TextCore's `MeasureTextSize` at 18 / 23 px was not run and may differ by a few px.
- The plate measure runs on the page's load and on `document.fonts.ready`; the renders show it applied, but a capture
  tool that shoots before scripts run would show no plate.
- Contrast was judged by eye; the new hint word order was not measured over the brightest pixel under it (it sits on the
  control's own `bg-panel` plate).
- r1, r8, r9 and j2 were not looked at again at full size this round (unchanged; the reviewer passed r8, j2 and the a1
  legend at 1x).
