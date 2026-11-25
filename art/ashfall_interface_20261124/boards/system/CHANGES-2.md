# System boards: round 2 changes

24 November 2026. The family's second round: this area's entry in `boards/VERIFY-1.json` and the shared rules in
`boards/RULES.md`. The independent review (`REVIEW-1.json`) was answered in round 1 (`SPEC.md` section 11). Every
board was rebuilt (`tools/build.py`), rendered (`tools/render.sh`), fit-checked (0 overflows on all 37 boards) and looked
at, with enlarged crops in `work/crops2/` and `work/crops720-sheet.png`. Nothing under `unity/` was touched; nothing was
run in Unity.

Status: **done**, **partly done** (what is left and why), **rejected** (why).

## VERIFY-1.json, area "system"

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| V1 | Linear-light contrast measured only for the pause column; Settings, Credits, photo and knock-down judged by eye | **Done** | New `tools/contrast_frames.py` (same method as `contrast.py`: brightest backing pixel, 1 px blur, board sRGB and game linear with Unity alphas) over 10 boards, `work/contrast-frames.json`, table in SPEC 1. Lowest normal text in the game: Settings notes 8.0:1, photo labels 9.9:1, knock-down card grey 5.3:1, red title 3.5:1 (20 px caps: large text). **New finding:** the notice plate as built (`bg-panel/0.75`) gives 3.6:1 white and 2.1:1 for NOTICE over sunlit paving (see N3) |
| V2 | Knock-down boards are the Ocular HUD's target; HUD neighbours drawn in HTML from a WIP teaser; collapsing the scan card needs that owner | **Partly done** | The four boards now sit on **native captures of the built HUD** (`assets/hud-*.jpg`, run hud4 on build inv4b, 22:32), and the notice plate is redrawn as built (`CityHUD.uxml:120-123`). Clearances measured against the real hint row (89 px under the longest card; 52 px with Larger Text). Left: ownership is the Ocular package's (ARCHITECTURE 8), and the scan-card collapse is still its decision; with a scan card up the longest card would end at y 909, past the hint row (SPEC 7, 9). The captures are Ward frames (every Berms capture shows its own plate in that place) |
| V3 | Two authored strings read wrongly ("Uncheck Mute all audio" beside a switch; the Adaptive note naming replaced panels) | **Done** | Kept on the boards exactly as the game has them (06b, 12, 14). Proposed rewordings for the owner in SPEC 3 (table) and question 6; no test or native check reads either sentence (grep of `Tests/` and `unity/tools/`) |
| V4 | Interface scale depends on `PanelSettings.scale` in Scale With Screen Size mode, unverified; 125 % ceiling arithmetic only | **Done** (as a checklist; nothing could be run) | SPEC 4.1: eight checks to make in Unity before building, in order. Two new findings from the arithmetic: at 125 % the Settings frame (to y 896) and the Larger Text photo panel (to y 967) pass the 864-unit root, so both need a max height from the root; 90 % on a small window puts captions at 10.8 px (question 7) |

## RULES.md

| Rule | Finding on these boards | Status | What was done |
| --- | --- | --- | --- |
| 1.1 | Hint word without an explicit 400 weight; "/" 5 px either side; pairs drawn as alternatives with "/" ("↑ / ↓", "← / →", "Home / End") | **Done** | Word text 400 count 16; "/" "–" "+" 4 either side; pairs adjacent 4 apart without a sign |
| 1.1 | Several keys in one cap ([WASD], [Arrows]) | **Done** | One key per cap: [W][A][S][D] and [↑][↓][←][→] in hints and both KEYS references; the pause key cell widened 150 → 250 (Larger 190 → 300) |
| 1.1 | Arrow keys drawn as kit chevron icons inside caps | **Done** | Arrows as glyphs ↑ ↓ ← → (the caps face holds U+2190-2193) |
| 1.1 | Mouse input in hint rows spelled out in caps ("Wheel", "Mouse", "click") | **Done** for hint rows | Credits "Scroll", photo "Zoom" and Capture's "click": `mouse-wheel` / `mouse-left` at 20 (25 Larger) `white-dim` in place of a cap |
| 1.1 | Photo "Mouse look" | **Partly done** | No button and no plain `mouse` icon in the kit: drawn as the word alone; ask the kit owner for a `mouse` icon |
| 1.1 | Pause KEYS block spells mouse input out in caps; the rule names only Settings' KEYS reference for that | **Rejected** (as a literal reading) | The pause `controls-copy` is the same kind of read-only binding list, with the same bindings, and the rule's own reason ("the input's name is the content") applies; drawing one list with icons and the other with words would show one binding two ways. Recorded as a reading in SPEC 12 for the rules owner |
| 1.1 | Photo hint words lower case; "Hold Alt for the cursor" puts a word before the cap | **Done** | Sentence case; [Alt] Hold for the cursor (cap first); the game's Label text unchanged. KEYS references keep "Hold [R]" as the game writes it |
| 1.1 | KeyCap glyph without the halo | **Done** | Halo on glyph and word |
| 1.2 | Way out placement and order | **Done** (already true) | Pause: [Esc] Resume last; Settings and Credits: `close` in the header, not repeated; open lists: [Esc] Close list last. Photo mode's way out is its EXIT row; no Esc hint added to `photo-hints` (the game has none there) |
| 1.3 | Drop order on short rows | **Done** (nothing drops) | No System row overflows at either size or at 720; class assignments written down in SPEC 12 for the day one must; photo hints wrap (the game's Label wraps) |
| 2.1 | Settings rows focused with a `cyan-bright` cut outline and `bg-raised` fill | **Done** | The menu's bar 3 x 16, 4 from the row's edge; label `white-dim` → `white` + glow; field and switch outline `cyan-dim` → `cyan`; dragger 8 x 22 `cyan-bright`; no fill or outline round the row |
| 2.1 | Tabs and the `close` hint focused with a Bracket | **Done** | Tab: bar 2 from its left edge, label `white` + glow. `close`: bar 3 x 14, 10 left of the KeyCap, KeyCap outline `white`, word `white` + glow |
| 2.1 | Buttons focused with a 2.5 `cyan-bright` outline | **Done** | Bar 5 from the left edge, label `white` + glow, the 1.5 outline kept (primary keeps its fill) |
| 2.1 | Open-list items focused with the row outline; photo selection with the row outline | **Done** | Bar on the item / row; the photo panel's selection drawn as focus |
| 2.1 | Switch outline carried the on / off state (grey / cyan), which now means focus | **Done** | Outline `cyan-dim` idle, `cyan` focused; on / off is the knob's side, fill and tone and the word |
| 2.1 | Found while drawing: with a list open both the row and the list item showed focus | **Done** | The open row keeps its open field and a white label, no bar (one highlight at a time) |
| 2.1 | Photo selection can rest on an unavailable row; RULES 3 says such a row takes no focus | **Partly done** | Mechanics kept (ARCHITECTURE 2): `MoveSelection` does not skip `photo-row--dim`; board 21c draws it; question 5 asks the owner whether it should skip them |
| 3 | Disabled controls only dimmed (Discard, Apply, Frame limit's field, preview tabs) | **Done** | 0.45 and a 16 `lock` before the label; KeyCaps removed; Frame limit and the preview tabs each carry the lock |
| 3 | Reason text in the 400 face, icon gap 8 | **Done** | Text 500 count 16 `amber-text`, 6 gap, never dimmed; the footer status in `amber-text` 500 while it is Discard / Apply's reason |
| 3 | Photo mode's reason lines "Needs depth of field" / "Needs the day clock" were NEW wording | **Done** (withdrawn) | The game holds no string, so none is written; the rows show 0.45 and the lock; the strings are question 4 |
| 3 | Video preview: the whole page is one disabled ScrollView | **Partly done** | Page drawn at 0.45 as a whole, no lock on each row (a lock per row would be noise and the page is one control); the three tabs each get a lock; the countdown line with its `clock` is the reason. Recorded as a reading in SPEC 12 |
| 3 | Failure icons in `amber-text`; information without its info icon (muted status with `speaker`) | **Done** | Failures: `warning` 16 `amber` + `amber-text` 500 (Capture failed, unreadable save); information: `info` 16 `cyan` + `white` (muted); photo "Capturing…" and "Saved …" keep `clock` / `check` with `white` text |
| 4 | Text boxes with `overflow: hidden` (commands, row labels, field values, photo labels, `.fit`); the Continue summary clipped at `max-height: 40` | **Done** | Removed from every text box; the summary wraps and grows; fit check still 0 overflows, and an overflow would now show in the picture |
| 4 | Scroll track values | **Done** (already matching) | Tracker 3 `cyan-faint`, dragger 3 `cyan-dim` ≥ 40, 8 hit area written into SPEC 3; viewport edges are the only cut, with the track shown |
| 5, 6 | Bark caption; Anchor panel | n/a | Not System elements; Interface scale still excludes the workspace |
| 7 | `cyan-dim` / `cyan-faint` lettering, tab selection, button case, disabled opacity, KeyCap colours, tracking, hint rows over the scene | **Done** (already true; checked) | No lettering in those tones (grep of `system.css` and `build.py`); the rest already matched |
| KIT | Eight points to reconcile | n/a here | The boards follow the built menu; KIT.md is not this area's file |

## Found in this round

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| N1 | One key per cap widened the pause key cell; with the block at x 640 the labels moved over a brighter wall: 4.13:1 by day in the game | **Done** | Block moved to x 620 (labels from 870): 5.44 / 5.34 / 6.64 (day, dusk, Berms); `work/r2/keys_try.py` compared 850 / 870 / 890 and shades 0.62-0.66. Shade token unchanged |
| N2 | The built notice plate differs from round 1's drawing (icon 16 and caption 14, fill `bg-panel/0.75`, not icon 20 and title 20 on `bg-panel`) | **Done** | Redrawn as built over the native frames |
| N3 | The built notice plate is under 4.5:1 over sunlit paving (3.6:1 text, 2.1:1 caption) | **Partly done** | Measured and reported to the Ocular owner (SPEC 9: full `bg-panel` or a falloff); the boards keep the plate as built, because it is not this area's element |
| N4 | The contact sheets were 16-bit, 26 MB and 33 MB | **Done** | 8-bit RGB, 3824 wide: 5 MB and 10 MB |
| N5 | 720 checks used the normal-text 1080 render for the knock-down card and Credits | **Done** | `s720-22-credits` drawn with the small-window rules; the knock-down at 720 is 19c (the Larger Text layout that Ocular.uss gives `.small-window`) on the native Larger Text HUD frame, scaled |
| N6 | The board tag collided with the HUD's compass on native frames | **Done** | Board furniture moved under the compass on those four boards |

## Not checked

- Nothing was built, run or captured in Unity; the focus bars as children of rows, tabs and buttons, the Scroller
  restyle, the arrow glyphs in the SDF font asset and `PanelSettings.scale` were not seen in a frame.
- Contrast numbers are composites (one brightest pixel, halo not counted), not captures of the System screens.
- The knock-down boards' HUD frames are Ward frames; no Berms frame with a free right column, none at 20:30 in the Berms.
- The hint drop order was not exercised (nothing needs to drop); 16:10, 21:9 and 4K were not drawn.
- No sound was listened to.
