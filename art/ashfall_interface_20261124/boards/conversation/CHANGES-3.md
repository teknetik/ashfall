# Conversation boards: third round (24 Nov 2026, about 23:45)

What this round was asked to settle: the two items the independent reviewers of the second round still raised, then a
fresh render of every changed board, the 1280 x 720 checks, the sheets, and `SPEC.md` (section 8, "Shared rules
applied", cites `boards/RULES.md`). Each item is **done**, **partly done** or **rejected**, with the reason. Nothing in
the game was changed, built or run; only Python, ImageMagick and the shared headless browser were used, one render at a
time.

## A. The reviewers' items

| # | Item | Outcome |
| --- | --- | --- |
| 1 | Checked against code: the dialogue's actions are the choice Buttons (`CityHud.cs:157`, `:396`) and close / Tab / Enter (`:380-382`); no number keys, so nothing the screen offers is missing. c05 enlarged: focus bar, brackets, band, amber tag and notice all readable over the day frame | **Confirmed, no change needed.** Re-checked at 23:30 against the current `CityHud.cs` (unchanged since 22:00): the Buttons are bound at :157 (`Bind("choice"+i, () => session.Choose(index))`) and their text is set in the loop at **:395** (the item's :396 is one line off); `closeBtn.text` :380, footer :382; `maps/input-modality.md` :411 also says there are no number-key shortcuts. SPEC 1.5 now cites these lines |
| 2 | Not checked by the reviewer: only c05 enlarged (the other boards, the b and d boards and the 720 checks seen only on the contact sheets); `contrast_check.py` not re-run | **Done.** Every board enlarged and looked at (`tools/review3_crops.py` → `check/review3/`: the 17 c-boards at 1.4-1.5x, b01-b03 at 1.6x, b04 strip by strip, d01-d04 in quarters at 1.9x, and the 720 checks at 2.2-2.3x). Two defects found and fixed (B below). `contrast_check.py` re-run over all 20 boards after the fixes (`check/contrast.json`, summary `check/contrast-run3.txt`), compared with round 2's results kept in `work/contrast-round2.json` by `tools/contrast_compare.py`: all 250 lines measured in round 2 give the same numbers; the one new line ("CONTAINER HOME" on c04) is 7.82:1 board / 7.67:1 game estimate. Weakest overall unchanged: 5.87:1 board (c09 "WARDEN OSSA"), 5.41:1 game estimate (c10 "DARO"), both against the single brightest pixel; p95 at least 6.94 / 6.64 |

## B. Found while doing item 2

| # | Finding | Outcome |
| --- | --- | --- |
| B1 | **The lease tag did not read.** The kit's `home` icon spans 18 x 12.5 of its 24-unit box, so at 16 px it draws 12 x 8 px; enlarged it is a small box (`check/review3/zoom-home-tag.png`). The tag was the only one carried by an icon alone | **Done.** The tag is now `home` + **"CONTAINER HOME"**, the home's own name in the game: `WardHome.displayName` (`Scripts/Home/WardHome.cs:11`, serialized "Container home" in `Prefabs/WardBuildings/WallHomeP.prefab:1164`, not overridden in the scene), read through `GameSession.Home` (`GameSession.cs:369`); the same form as the counter tag (`ShopProfile.title`) and the bench tag (`workbench.title`). The price stays out (it is in the label). No home in the scene: the icon alone. Row widths measured (`tools/measure_rows.py`): 430 px at 1920 x 1080, 512 px in `small-window` (cap 640 / 760). The short form (`warning` + "NEED 15 MORE", amber) is unchanged. Boards c04, d02 (tags strip and its label), d04 strips 1-2 |
| B2 | **c03's pointer covered real lettering**: the board's mouse pointer (furniture standing for the cursor over `choice1`) lay across "SALVAGE" in the bench tag at 1920 x 1080 | **Done.** The pointer now rests in the hovered row's free right end: tip (1144, 930) at 1920 x 1080 (row 750-1170, tag ends 1133) and (1186, 912) in the `small-window` variant (row 721-1199, tag ends 1182), set per variant by `SMALL_SUBS` in `tools/build_boards.py`. Looked at enlarged in both |
| B3 | The SPEC said `OcularHud.cs` was unchanged since 21:42; it changed at 22:01 | **Done.** Re-read: the cited lines (:214, :228, :249, :259-260) are unchanged; SPEC header corrected |
| B4 | The 1280 x 720 checks covered seven states; the refusal (amber notice and short tag, the tallest reachable state) had none | **Done.** c05 added to the main states; all eight 720 checks rendered again (c01, c03, c05, c07, c12, c17, b01, b02) and looked at enlarged. The six whose boards did not change (c01, c07, c12, c17, b01, b02) came out byte-identical to round 2's files; c03's changed with its pointer |
| B5 | RULES 5's line for the benches SPEC was given in this SPEC but "not written there" | **Done by the benches family**: `boards/benches/SPEC.md:340`, row "Brann's captions", carries it word for word (read at 23:45). SPEC 2.2 and 8 now say so |

Looked at and left as they are: the plates, lines, replies, focus bars, brackets, bands, notices and hint rows of every
c-board at both text sizes; the bark captions in play and both bench plates on b04; the d01 strips (prompt and bark name
the colonist, as SPEC 3 records); the redline's labels (d03); the four `close` hint states and the refused amber row
(d02). No other lettering is under 12 px at 1920 x 1080, cut, wrapped where it should not be, or crossed by a line.

## C. What changed on disk

- `tools/build_boards.py`: `HOME_NAME` and the lease tag's word; c03 pointer position and `SMALL_SUBS` for the 720
  variant; d02 strip label; c05 in `MAIN_STATES`.
- `tools/make_sheets.py`: c04 label; c05's 720 check on sheet 2.
- New: `tools/review3_crops.py`, `tools/measure_rows.py`, `tools/contrast_compare.py`; `check/review3/`;
  `check/contrast-run3.txt`; `check/c05-lease-refused-day-720.png`; `work/contrast-round2.json` (round 2's results).
- Re-rendered: c03, c04, d02, d04 (changed); c01, c05, c07, c12, c17, b01, b02 with their 720 checks (unchanged except
  c03's 720 check and the new c05 one). `check/contrast.json` and `check/_bare-*.png` rewritten by the contrast run.
- `sheet-1.png` (3840 x 4566, 8-bit RGB, 17.1 MB) and `sheet-2.png` (3840 x 4566, 8-bit RGB, 20.0 MB; now 16 tiles).
- `SPEC.md`: header (round 3, source state), section 0 (files, c03, c04), 1.2 (choice bindings, lease tag source),
  1.3 (lease tag), 1.5 (actions re-checked), 2.2 (benches line written), 6 (question 3), 7 (contrast re-run), 8 (round 3
  under "Shared rules applied"), 9 (lease tag row), pointer to this file.
- `CHANGES-2.md` is left as the record of round 2.

## D. Not checked

Anything in Unity. Specifically (as before): `--af-tone` per state on a KeyCap or Bracket through USS; the Bracket's 1 px
line over a moving scene; the wrapped `modal-notice` Label with an absolute icon child; `MeasureTextSize` at the bench's
18 px; the bench plate drawn by UI Toolkit inside the shared bark tree. New this round: that `session.Home` is set when
Linn's housing node opens (the lease code reads it the same way, `GameSession.cs:378`); the "CONTAINER HOME" tag at
Larger Text was measured only through the `small-window` sizes (24 / 18, against Larger Text's 25 / 18), not drawn on a
Larger Text board. The contrast run covers the 20 c- and b-boards, not c08 or the d-boards (looked at enlarged only);
its game estimate is still not a native 13:00 or 20:30 frame. The top halves of d03 (backdrop only) were seen on the
sheet, not enlarged.
