# System screens: target boards and specification (revision 4)

24 November 2026. Area **system** of `ashfall-target-boards`. **Revision 3** (the family's second round) applies the
shared rules in [`boards/RULES.md`](../RULES.md) (section 12, "Shared rules applied", says rule by rule what the boards
now do and where they read a rule), answers this area's entry in `boards/VERIFY-1.json`, and moves the knock-down boards
onto native captures of the built Lattice HUD. Every finding and what became of it is in `CHANGES-2.md`. **Revision 4**
(the third round) answers the two reviewers of the round-two boards: a KeyCap inside a button is the plain 22 cap with
no tracking, the bottom hint rows are the built menu's 22 high (only the pause row, which holds a focusable hint, is 32,
on the same centre line), the notice plate's day contrast is question 8 for the owner, and the boards the reviewers saw
only at sheet scale were enlarged and the contrast re-measured; see `CHANGES-3.md`. The game's own screens, outside the fiction (brief
section 8): pause, Settings (one panel from the start menu and from pause), Credits, the new-game confirmation, the
Continue summary and the photo-mode panel; plus the knock-down card, which is a **Lattice notice** drawn here for its
owner (section 7). Language: the accepted start menu (`menu/README.md`, `UI/StartupMenu.uss`): plain, calm, quick to
read, no holographic effects, no HUD lines. Nothing here was built or run in Unity. `A` = `unity/AthenHill/Assets/AthenHill`.

Revision 2 answers the independent review (`boards/review-system/`): section 11 lists each finding and what was done.
Line numbers move while other teams edit; every reference below names its element, method or string too, and the
moving ones (`CityHUD.uxml`, `CityHud.cs`, `OcularHud.cs`, `BurnHud.cs`) were re-checked at the end of this pass.

## 0. Files and boards

| Path (under `boards/system/`) | What |
| --- | --- |
| `system.css` | Area stylesheet (stands for `Resources/Interface/System.uss`); imports `design/tokens.css`. No sibling combinators or structural pseudo-classes. |
| `kit.js` | Board stand-ins drawn after layout: CutFrame (`.cf`), Bracket (`.brk`, no longer used on these boards), the ScrollView offset and thumb (`.s-body[data-scroll]`), the DropdownField popup position (`.pop[data-for]`). |
| `html/*.html` | One board per screen and state, written by `tools/build.py` (every string is in that file). |
| `png/*.png` | 1920 x 1080 renders (`tools/render.sh` through `boards/tools/shoot.sh`). |
| `png720/s720-*.png` | Pause, Settings, Credits and photo mode drawn with the small-window rules, scaled to 1280 x 720. `png720/19c-knockdown-larger-720.png`: the knock-down card at 720 (board 19c scaled: Ocular.uss gives `.small-window` the Larger Text layout, `Ocular.uss:460-476`). `png720/16-continue-summary-720.png`: Continue scaled. `work/crops720-sheet.png`: 300 % crops of the smallest lettering at 720 (`tools/check720.sh`). |
| `sheet-1.png`, `sheet-2.png` | Contact sheets, 3824 px wide, 8-bit RGB, 5.1 MB and 10.6 MB (`tools/sheets.sh`). |
| `tools/fitcheck.sh` | DOM dump: single-line lettering wider than its box, the smallest font, measured boxes (round 3 adds every bottom hint row, `hints`, and the button KeyCap, `keycap-revert-video`). Last run (round 3): **0 overflows on all 37 boards**; smallest lettering 14 px (18 px with Larger Text and small window). Text boxes no longer clip (`overflow: hidden` is gone from every text box), so an overflow would also show in the picture. |
| `tools/hintrow.py` | Round 3: the first KeyCap's top, bottom and centre in the bottom hint row, measured on the pictures and on the accepted menu's `menu/board.png` (all System rows: caps y 1010-1031, centre 1021, as the menu; Larger Text 1004-1031, centre 1018). |
| `tools/crops3.sh`, `work/crops3/`, `work/crops3-sheet.png` | Round 3: enlarged crops of what changed (the REVERT KeyCap, the bottom rows beside the built menu's, the 720 rows, the owner's note on 18) and of boards 15-17 and 20-22, which the round-two reviewer saw only at sheet scale. |
| `tools/contrast.py`, `work/contrast.json` | Pause lettering against the brightest pixel under it, composited three ways (board sRGB; game linear with board alphas; game linear with Unity alphas). |
| `tools/contrast_frames.py`, `work/contrast-frames.json` | Round 2: the same measure for Settings, Credits, the photo panel, the knock-down card and the notice plate (VERIFY-1 item 1), board and game. Round 3 adds the bottom hint row of Settings (from pause and from the menu), Credits and the start menu, at its new place. |
| `tools/crops2.sh`, `work/crops2/` | Round 2: enlarged crops of what changed (focus bars, locks, reason lines, hints, the notice plate). |
| `tools/unity_alpha.py` | The linear-light alpha for a board alpha, as `design/tools/gen_tokens.py` computes it. |
| `assets/*.jpg` | Backdrops (section 10). `assets/hud-*.jpg`: native captures of the built Lattice HUD for the knock-down boards (copied from `evidence/match-reference/hud/captures/`, run `hud4`, build `inv4b`, 24 Nov 22:32). |

| Board | State |
| --- | --- |
| 01-pause | Pause, Ward, 13:00, **opening focus on `close`** (the Esc Resume hint), as today |
| 02-pause-toggle | Pause, 20:30, Reduced motion switched on with Enter |
| 03-pause-berms | Pause outside the walls (OUTER BERMS), 13:00, focus on the step-back command |
| 04-pause-larger | Pause, Larger Text |
| P1-proposal-quit-confirm | **Proposal, needs the owner's approval** (stamped): a quit confirmation. Not the target |
| 05-settings-sound-menu | Settings › Sound from the start menu, opening focus on `close` (main) |
| 06-settings-sound-slider | Sound from pause, Music 50 → 55 with the arrow keys |
| 06b-settings-sound-muted | Sound muted (status line), track label "Music unavailable" |
| 07-settings-video | Video, nothing to apply: Discard and Apply disabled, the reason in the status with the lock |
| 08-settings-video-list | Video, the Anti-aliasing list open |
| 09-settings-video-changed | Video, unapplied changes, focus on Apply |
| 10-settings-video-preview | The 15-second preview, Keep focused, tabs and page locked |
| 11-settings-video-vsync | VSync switched on with Enter: Frame limit disabled, its reason directly under it |
| 12-settings-controls-scale | Controls, the new Interface scale list open |
| 13-settings-controls-keys | Controls scrolled to the end: key reference (read only), Reset focused |
| 14-settings-controls-larger | Controls, Larger Text, Invert on |
| 15-confirm-new-game | New game over a save (start menu) |
| 16-continue-summary | Continue, the longest real line: "Delivery record · Field order 10/13 · Warden Kit: Leg Plates · 1240 cr" + "Saved 24 Nov 20:24" |
| 16b-continue-summary-order | Continue, a field-order line split from the save time |
| 16c-continue-summary-lead | Continue, a freight lead (no save time) |
| 17-continue-unreadable | Continue when the save cannot be read |
| 18-knockdown-day | Knock-down card (Lattice notice), 13:00, four losses, over a **native capture of the built HUD** (first person, sunlit paving); an amber board note (furniture) points the owner to question 8, the notice plate's day contrast |
| 19-knockdown-dusk | 20:30, the longest list: 6 lines (incl. "Neural Targeting Implant Mk II") + "and 5 more", "Can be found again"; native 20:30 HUD frame |
| 19b-knockdown-empty | "You carried nothing they could take." and no station found ("…back to the post."); native 13:00 HUD frame |
| 19c-knockdown-larger | Larger Text: one column, 3 lines + "and 8 more"; native Larger Text HUD frame (also the 720 check); the same board note as 18 |
| 20-photo-mode | Photo mode, 20:30, depth of field on, Focus distance selected, saved |
| 21-photo-mode-dof-off | 13:00, depth of field off (two rows unavailable: lock, 0.45), Exposure selected, capturing |
| 21b-photo-capture-selected | The Capture row selected (Capture and Exit are rows 10 and 11) |
| 21c-photo-failed | "Capture failed: …", Time of day "n/a" without a day clock, the selection resting on that unavailable row |
| 21d-photo-larger | Photo mode, Larger Text, Exposure selected |
| 22-credits | Credits and licences from pause, focus on `close` |
| 22b-credits-unavailable | Credits when the text asset is missing: "Credits unavailable." |
| s720-01-pause, s720-07-settings-video, s720-11-settings-video-end, s720-20-photo-mode, s720-22-credits | 1280 x 720 with the small-window rules |

**Key rebinding is not drawn**: the game has none (`SettingsPanel.cs:86` is one fixed `Note`). Controls shows a
read-only key reference. **The panel hidden with H** (photo mode) is not drawn: it is the frame with no panel.

**Stand-ins** (HTML for kit elements or UI Toolkit features):

| On the boards | In the game |
| --- | --- |
| `.cf` + `data-cuts/line/tone/fill` drawn by `kit.js` | `CutFrame` (`cuts`, `line-weight`, `tone`, `fill`) |
| `.fbar` (absolute 3 px `cyan-bright` box) | the System focus bar (RULES 2.1): a child `VisualElement` with class `sys-focus-bar`, opacity 0 → 1 on `:focus` of its parent (the menu's bar, `StartupMenu.uss:76, 84-85`); for the photo rows, on `photo-row--selected` |
| `.lk` (inline SVG lock) | `AshfallIcon icon="lock"` 16, inserted before the label of an unavailable control (RULES 3) |
| `.mouse-ic` (inline SVG) | `AshfallIcon` `mouse-left` / `mouse-wheel` at 20 (25 with Larger Text), `white-dim`, in place of a KeyCap (RULES 1.1) |
| ↑ ↓ ← → in a `.keycap` | the KeyCap text; the caps face (Sofia Sans Semi Condensed) holds U+2190-2193 (`fc-query`) |
| `.board-tag`, `.hudtag` | board furniture only (the state label), not part of the design |
| `.s-body[data-scroll]` + `.s-bar` / `.s-thumb` | `ScrollView` and its vertical scroller (`settings-scroll`, `modal-scroll`) |
| `.pop[data-for]` placed under the field | the `DropdownField` popup UI Toolkit attaches at the panel root |
| inline SVG icons from `icons.json` | `AshfallIcon` |
| CSS-bordered `.keycap` | `KeyCap` |
| `.sw` (two `.cf`) | a `Toggle` restyled: `.unity-toggle__checkmark` as the track (a `CutFrame` child), a knob child moved by class `sw--on`. Built from two CutFrames |
| `div` track, fill, dragger | `SliderInt` tracker and dragger classes; the fill as a `LineMeter` behind the tracker bound to the value (BaseSlider.fill not verified in this Unity) |
| `.kd-meter`, countdown bar | `LineMeter` (`thickness` 4 / 3) |
| `menu/overlay-left.png`, `overlay-bottom.png` | `StartupMenuShade` (vertex gradients); for pause with the linear-light mapping (section 1) |
| `line-height` on single-line text | an explicit label height |
| `text-align: right` | `-unity-text-align: middle-right` |
| px `letter-spacing` | USS em/100: value x 100 / size (2 px at 24 = `8.3px`, 2 px at 16 = `12.5px`, 2 px at 14 = `14.3px`, 4 px at 14 = `28.6px`, 3 px at 34 = `8.8px`) |
| `.keycap--next`, `.grp--first`, `.btn--first`, `.hint-gap` | explicit classes set by the builder code (USS has no `+` or `:first-child`) |
| `.lt` on `#frame` | the USS selector list `.af-larger-text, .lattice-large-text, .small-window` |
| `z-index` on the popup and SVG layers | none: tree order (UI Toolkit draws children after their parent's own drawing) |
| `&nbsp;` in "TIR  //  THE WARD" | plain spaces in the string |
| `assets/hud-*.jpg` (knock-down boards) | the Lattice HUD itself, owned by the Ocular HUD package: native captures, so the card is judged among its real neighbours (round 1 drew them in HTML as `.ctx-*`; withdrawn) |

## 1. Shared System language (`Resources/Interface/System.uss`)

One sheet on the HUD document root after `Tokens.uss` and `Kit.uss` (`AshfallKit.Attach(root)`, `CityHud.cs:169`). It
replaces the System part of `CityHUD.uss` and `LatticeTerminal.uss` (ARCHITECTURE 5) and styles the dropdown popup at
the panel root.

**One control language** for the menu target and these boards (review finding 4), with revision 3's focus, hint and
unavailable looks from `boards/RULES.md` (rules 1, 2.1, 3; section 12 below). "Focus" is keyboard focus; System screens
have no separate hover look, a real pointer movement over a control moves focus to it (`StartupMenuArt`).

| Control | Drawing | Focus (RULES 2.1) / selection | Unavailable (RULES 3) |
| --- | --- | --- | --- |
| Frame (Settings, Credits, photo) | `CutFrame cuts="12 0 12 0" line-weight="1.5" tone="cyan-dim" fill="bg-panel-deep"`, a 120 x 2 cyan accent on the top edge from x 12. **No corner marks**: System frames are quieter than station and Anchor frames by design (RULES "Also missing from KIT": record it in KIT.md) | | |
| Tab | label 18 caps tracking 2, grey; active (selected) `white` + a 2 px `cyan` underline on the header rule | bar 3 x 16 `cyan-bright`, 2 from the tab's left edge inside its 0 10 padding, centred on the label; label `white` + `glow-text-white` | 0.45 and a 16 `lock` before the label (the preview disables all three tabs, `SettingsPanel.cs:201`) |
| Row (Settings row) | 40 high, hairline `--sys-rule` under it, label body 18 **`white-dim`**, value data 18 `white-dim` | bar 3 x 16 (cap height + 4 for 18 px; 19 for 23 px) 4 from the row's left edge, centred; label and value `white`, label with `glow-text-white`; the row's own control: field or switch outline `cyan-dim` → `cyan`, slider dragger 6 x 20 `white-dim` → 8 x 22 `cyan-bright`. **No fill, no outline round the row** | label, control, value 0.45; a 16 `lock` before the label; the reason line under the row when the game holds one |
| Dropdown field | `CutFrame cuts="4 0 4 0" line 1.5 cyan-dim fill bg-cell`, 320 x 32, value body 18 white, `down` icon 16 cyan | outline `cyan` while its row has focus; **list open**: outline `cyan-bright` + `up` icon, the row keeps a `white` label but **no bar** (focus is in the list: one highlight at a time) | as rows (the chevron stays, dimmed) |
| Open list | `CutFrame cuts="6 0 6 0" line 1.5 cyan-dim fill backing-raised` (solid), items 34 high | the focused item: bar 3 x 16, 4 from the item's left edge, label `white` + glow; selection: the current value `white` with `check` 16 | |
| Toggle | a switch: track `CutFrame cuts="4 0 4 0"` 44 x 22, outline **`cyan-dim`** (off: fill bg-cell, knob grey at left; on: fill bg-raised, knob `cyan-bright` at right), knob 14 x 12 `cuts="3 0 3 0"`; the word On / Off (Shown / Hidden) in the value column. The state is the knob's side, fill and tone and the word, never the outline | outline `cyan` | as rows |
| Slider | LineMeter track 4 cyan-faint, fill cyan, dragger 6 x 20 white-dim; value data 18 num | dragger 8 x 22 cyan-bright | as rows |
| Button | `CutFrame cuts="6 0 6 0" line 1.5 cyan-dim`, 36 high, padding 0 14, caps 16 tracking 2 white-dim. A button that shows its key ([Esc] REVERT, board 10) carries **the plain KeyCap**: 22 high (28 Larger Text), glyph caption 14 (18) with **`letter-spacing: 0`**, 8 before the label. USS inherits `letter-spacing`, so without the 0 the cap's glyph takes the button's 2 px tracking and reads "E s c" (round 3) | bar 3 x 14, 5 from the left edge inside the 14 padding; label `white` + glow; **the outline stays** (no 2.5 outline) | 0.45, a 16 `lock` before the label, its KeyCap removed; the reason at the start of the footer status line |
| Primary button | `line 1.5 cyan fill bg-raised`, white | as Button | as Button |
| Command (pause, menu: no frame) | heading 24 caps tracking 2 grey at 0.7 | the menu's 3 x 20 `cyan-bright` bar 24 left of the lettering, top 12; lettering `white` + glow | none on these screens |
| `close` drawn as a hint ([Esc] Back / Revert / Resume / Close) | KeyCap + word, at the right end of a frame's header (Settings, Credits) or last in the bottom row (pause) | bar 3 x 14 (16 Larger Text), 10 left of the KeyCap; KeyCap outline `white-dim` → `white`; word `white` + glow. **No Bracket** | |
| Key hint (RULES 1.1) | KeyCap 22 high, min 22 wide, 5 side padding, 1.5 `white-dim` outline, radius 2; glyph caps 600 at caption 14, `white`, halo, `letter-spacing: 0` (on the cap, the word and the "/" too: they must never inherit a parent's tracking); 8 to the word; word text 400 count 16 `white-dim`, halo, sentence case; 24 between hints; **one key per cap** (`W` `A` `S` `D`), arrows as ↑ ↓ ← →; alternatives "/" and ranges "–" and chords "+" 4 either side in the word's face; pairs (↑ ↓, ← →, Home End) adjacent 4 apart, no sign; mouse input as `AshfallIcon` `mouse-wheel` / `mouse-left` 20 `white-dim` in place of a cap. Larger Text and small window: caps 28, glyph 18, word 20, icon 25 | the `close` row above | a key that does nothing is not offered |
| Bottom hint row (round 3) | left 128, **22 high at bottom 48**, the built menu's row (`StartupMenu.uss:100-101`): caps at y 1010-1031, centre **1021** on every System screen, so Tab and Enter do not move between the menu and Settings, Credits, the confirmations and the Continue screens. Larger Text and small window: 28 high at bottom 48 (`StartupMenu.uss:125`), centre 1018. **Only the pause row**, which holds the focusable `close` ([Esc] Resume), is **32 high** (40), so the focus bar has room (RULES 1.1); it sits at **bottom 43** (42) so its caps keep the same centre line | | |
| KEYS reference (pause `controls-copy`, Settings › Controls › KEYS) | as Key hint, but the input's name is the content: mouse buttons and gestures spelled out in a cap ("Right mouse", "Left mouse", "Wheel", "Mouse", "Drag"), "Hold" written before the cap; labels count 16 `white-dim` as the game writes them | not focusable | |

**Unavailable, refused, information** (RULES 3; finding 14). Unavailable: the control at 0.45, a 16 `lock` before its
label, its KeyCap removed, no focus. **The reason** only when the game holds a string: one line directly under the
control (Frame limit) or at the start of the footer status (Apply / Discard): `lock` 16, 6 gap, the game's sentence in
the text face **500** at count 16 (20 Larger Text), icon and text **`amber-text`**, wrapping, never dimmed. Where the game
has no string (photo mode's unavailable rows) none is written (question 4). A failure the game reports ("Capture failed:
…", the unreadable save): `warning` 16 **`amber`** + the sentence in `amber-text` 500. Information ("All audio is muted.
…", "Capturing…", "Saved …"): its icon (`info` 16 `cyan`; photo mode keeps `clock` and `check`) + the sentence in
`white`. The icon, not the colour, says which kind.

**Shared with the other areas**: section 12 lists each shared rule and what these boards do. Button labels stay in
capitals (RULES 7: System screens in capitals, written by code). Hint words are sentence case as the game writes them.

**Type** (tokens): display 34 (pause title), heading 24 (commands, frame titles, confirmation titles, photo title), title
20 (notice titles), label 18 (tabs), body 18 (row labels, values in fields, sentences), data 18 (slider values), count 16
(notes, hints, status, save time, photo rows), caption 14 (group headings, location, small capitals). Notes are count
16 in the text face, grey. **Colour** as revision 1 (white primary, white-dim secondary, grey idle and notes, cyan
group headings and fills, cyan-bright focus, amber-text attention and refusals, red only on the knock-down card).

**Shade tokens** (finding 1), new, for `tokens.json`; the game blends UI in linear light (KIT.md "Linear blending"):

| Token | Board alpha (sRGB) | Unity alpha (linear, same look over reference sand) |
| --- | --- | --- |
| `sys-shade` (`#shade` while Paused, Settings from pause, Credits) | 0.62 | **0.850** |
| `sys-shade-menu` (Settings over the key art) | 0.55 | 0.795 |

The pause also draws the start menu's `StartupMenuShade` curves (left 0.86 easing out, bottom band 22 %); for pause
each vertex alpha goes through the same mapping (`tools/unity_alpha.py`, gen_tokens' `unity_alpha` with the halo over
sand), as an option on `StartupMenuShade` (`linearCompensated`); the start menu keeps its accepted values. Measured
against the brightest pixel under each line after a 1 px blur, halo not counted (`work/contrast.json`):

| Line | 01 day: board / game uncorrected / **game** | 02 dusk | 03 Berms day |
| --- | --- | --- | --- |
| idle commands (grey 0.7, 24 px semibold: large text, 3:1) | 4.51 / 2.96 / **5.86** | 4.50 / 2.84 / **5.81** | 4.52 / 3.57 / **5.98** |
| key labels (white-dim 16 px, x 870-1090) | 5.87 / 2.20 / **5.44** | 5.71 / 2.30 / **5.34** | 6.84 / 3.37 / **6.64** |
| key caps (white glyphs, x 620-870) | 11.52 / 5.45 / **11.59** | 9.64 / 3.83 / **9.34** | 10.55 / 5.07 / **10.54** |
| toggle words (grey 14 px caps) | 7.95 / 5.30 / **8.25** | 8.44 / 7.13 / **8.75** | 7.48 / 4.22 / **7.73** |
| location caption | 13.31 / 9.40 / **13.58** | 12.96 / 7.20 / **13.09** | 13.51 / 11.13 / **13.84** |
| bottom hints (round 3: the row at its new place, caps y 1010-1031) | 13.44 / 10.45 / **13.83** | 13.74 / 12.45 / **14.04** | 13.55 / 11.09 / **13.92** |

The middle column is what copying the board value into USS would give; it fails. With the Unity alphas every line
passes, the key reference stays without a backing. Round 2: one key per cap widened the key cell to 250, and with the
block at its round-1 left (640) the labels moved over a brighter wall: 4.13:1 by day. The block now starts at **620**
(labels from 870), which measures 5.44 / 5.34 / 6.64 (`work/r2/keys_try.py` compared 850, 870 and 890 and shades 0.62 to
0.66; the shade token is unchanged).

**Framed screens and the knock-down card** (VERIFY-1 item 1; `tools/contrast_frames.py`, `work/contrast-frames.json`;
brightest backing pixel inside each backing, 1 px blur, halo not counted; game = linear blend with Unity alphas):

| Backing (board) | Lowest normal-size line in the game | Other lines in the game |
| --- | --- | --- |
| Settings frame over the pause shade, day (06b) and dusk (11) | notes grey 16: **8.23 / 8.24** | labels `white-dim` 12.8; headings `cyan` 12.7; reason `amber-text` 12.3; disabled label `white-dim` at 0.45: 6.3; disabled tab grey 0.45: 4.3 |
| Settings frame over the key art (07) | notes 8.05 | disabled label 6.2; disabled tab 4.2 |
| Credits frame (22) | notes and URLs grey: 8.24 | body `white-dim` 12.8 |
| Photo panel, 13:00 (21) and 20:30 (20) | labels and hint words `white-dim`: **9.92** / 11.75 | failure `amber-text` 9.5; unavailable rows `white-dim` 0.45: 5.0 / 5.8 |
| Knock-down card (`bg-panel`), 13:00 first person (18), Ward 13:00 (19b), Larger Text (19c), 20:30 (19) | kept list grey 16: **5.27** (19b) | names `white` 10.3; title `red` 20 caps (large text, 3:1): **3.49** (19b) to 5.16 (19) |
| **Notice plate as built** (`bg-panel/0.75`), 13:00 first person (18) | notice text `white` 18: **3.58** | NOTICE caption `amber` 14: **2.05**; Larger Text (19c): 3.87 and 2.21; 20:30: 11.13 and 6.37 |
| Bottom hint row, no backing (round 3): Settings from pause by day (06b) and at dusk (11), Settings over the key art (07), Credits (22), the start menu (15) | hint words `white-dim` 16: **13.98 / 14.07 / 14.16 / 14.07 / 14.11** | KeyCap glyphs `white`: 17.56 to 17.80 |

Round 3 re-ran both scripts after the hint rows moved: every value above is from that run (`work/contrast.json`,
`work/contrast-frames.json`); nothing on a System screen changed by more than 0.05.

The notice plate is the Ocular HUD's element, drawn here as built (`CityHUD.uxml:120-123`: CutFrame `fill="bg-panel/0.75"`,
which is 0.714 in linear light). Over sunlit paving its white text measures 3.6:1 and its amber caption 2.1:1 without
the halo: under 4.5:1. For the owner (section 9, **question 8**): give the plate the full `bg-panel` (the card under it
measures 10.3:1 for white on the same ground) or a falloff behind it. The boards keep the plate as built, because it is
the Ocular HUD's element, not System's; boards 18 and 19c carry a one-line board note (furniture) saying so.

**Larger Text** and **small window** (finding 13): every size is a `var(--af-type-…)`; `.af-larger-text` /
`.lattice-large-text` scale the steps x 1.25. System screens also apply those same steps under `.small-window`
(`CityHud.cs:332`: below 1500 x 900), redefining the type custom properties on the System roots, so at 1280 x 720 the
caption is 18 x 0.667 = 12 px, notes and hints 13.3 px, body 15.3 px. The larger box rules (`system.css`, block "Larger
Text and small windows") apply to all three classes; they do not compound. Drawn: `png720/s720-*`, crops in
`work/crops720-sheet.png`. **Interface scale** (section 4) applies to this whole document.

### Sounds (all System cues exist in `audio/out`, `audio/manifest.json`; unchanged from revision 1)

| Event | Cue |
| --- | --- |
| Pause, Settings or Credits opens | `system_open` |
| Closes (to play, or back to pause or menu) | `system_close` |
| Focus moves | `system_move`, rotating `_b` `_c` `_d`, no immediate repeat |
| A button or command activated; a list opens or takes a choice | `system_select` |
| A toggle changes | `system_toggle` |
| A slider step | `system_slider`, rotating `_b` `_c` `_d` |

Today every state change plays `confirmation` (`CityAudio.cs`); for Paused, Settings and Credits it becomes
`system_open` / `system_close`. Paused sets `AudioListener.pause = true` (`GameSession.cs:806`), so the System source
needs `ignoreListenerPause = true`. 2D, interface mixer group, interface volume and QA mute. None was listened to.

## 2. Pause (`CityState.Paused`)

**Opens**: Esc in play (`GameSession.cs:154`), `pause-button` (`CityHUD.uxml:135`), `hint-pause` (`:101`), the developer
time menu. **Closes**: Esc, `close`, `resume` → `session.Close()` → Play (`GameSession.cs:788`). Time scale 0, audio
paused, gameplay input off (`SetState`, `:806`). Unchanged.

**Files**: `UI/CityHUD.uxml:308` (`pause-panel` and its children), `Scripts/CityHud.cs:114` (`close`, `resume`, `reset`
bindings), `:145` (`credits-button`), `:147` (`quit`), `:156` (`reset-ui`), `:373` (`Show("pause-panel", …)`), `:380`
(`close` text), `:382` (footer), `:411` (title, subtitle, mute and motion texts), `:475` (opening focus), new
`System.uss`. **Names kept**: `pause-panel`, `resume`, `reset`, `settings-button`, `mute`, `reduced-motion`, `reset-ui`,
`credits-button`, `quit`, `shade`, `modal`, `close`, `modal-title`, `modal-subtitle`. The literals
`text="Return to East Gate"` and `R · Return to East Gate` stay in the UXML (`GateNamesTests.cs:15`); capitals on
screen are written by code. Every command stays a Button and a Tab stop (native checks press Tab until
`session.focused` names it).

### Content

| Shown | Source |
| --- | --- |
| PAUSED | replaces "City paused" (`CityHud.cs:411`), wrong outside the walls (NEW wording) |
| TIR  //  THE WARD / OUTER BERMS / a burn zone's title | the ocular HUD's sector rule, `OcularHud.cs:489-490` (`region`, `OcularFit.Text(sector, …)`) |
| RESUME | `resume` (was "Return to the city", `CityHUD.uxml:308`); NEW wording |
| RETURN TO EAST GATE | `reset`; `ResetPlayer` (`GameSession.cs:790`). **No keycap** (finding 5): on this screen Enter or a click runs it at once; R is read only in Play (`GameSession.cs:155-160`, `input.Held("Reset")`). The key list says "Hold R" |
| **Outside the walls** (board 03): BACK TO LAST FOOTING, detail "Outside Ward the only way home is on foot." | while `PlayerCombat.InBerms`, `ResetPlayer` calls `Expedition.StepBack()` (`Expedition.cs:235`), which moves the colonist to the last footing and posts "You work your way back to your last footing. Outside Ward the only way home is on foot." (`:246`). Label NEW wording from that notice; detail its second sentence. Written by `CityHud` at runtime (the UXML literal stays). With no footing it posts "No footing to step back to. Press R again to call a Warden patrol…" (`:257`) and a second activation within 6 s calls the patrol (a knock-down); with the cooldown "Find your feet first (n s)…" (`:239`). The command does not change those rules |
| SETTINGS | `settings-button` ("Settings · Sound, video and controls"; the detail is dropped) |
| MUTE AUDIO · switch · ON/OFF | `mute`; `Settings.Sound.muted` (`GameSession.cs:791`); today "Mute audio"/"Unmute audio" (`CityHud.cs:411`) |
| REDUCED MOTION · switch · ON/OFF | `reduced-motion`; `session.reducedMotion` (`:792`); today "Reduced motion: On/Off" |
| RESET UI POSITIONS | `reset-ui` (notice "UI positions reset.", `CityHud.cs:156`) |
| CREDITS AND LICENCES | `credits-button` |
| QUIT GAME | `quit`, hidden in the Editor (`CityHud.cs:147`); **acts at once, as today** |
| KEYS block (11 rows) | `.controls-copy` (`CityHUD.uxml:308`, "WASD / arrows · Move …"), entry by entry, one key per cap: [W][A][S][D] / [↑][↓][←][→] Move; [Shift] Run; [Space] Jump; [Mouse] Look (hold Left Alt for a pointer); [Wheel] Zoom / first person; [E] Interact; [1] / [2] Weapons; [3] – [0] Hotbar items; Hold [R] Return to East Gate; [Drag] Move UI (frames / headers); [Ctrl] + [Drag] Move from any control. A KEYS reference (section 1): mouse input spelled out in its cap |
| [Tab] Select [Enter] Confirm | `modal-footer-right` (`CityHud.cs:382`) |
| [Esc] Resume | the `close` Button (today "Close · Esc", `:380`) drawn as a hint, **last** in the row (RULES 1.2: the way out of a frameless screen) |

Dropped as decoration: "Take your time. The hill will be here." and "WARD  /  TIR".

### Layout (1920 x 1080 panel units; measured on the boards)

- Shade `sys-shade` + pause `StartupMenuShade` (section 1). The Lattice HUD stays drawn, disabled, under it
  (`CityHud.cs:355`), as today; the boards leave it out.
- Column: left 128, top 232, width 440. PAUSED display 34 caps tracking 3, white, 41 high; location 12 below, caption 14
  Medium tracking 4, white-dim, 17 high.
- Commands 40 below: 440 x 44 each, 6 apart, groups (Resume, Return) (Settings, Mute, Reduced motion, Reset UI)
  (Credits, Quit) 18 apart. Label 360 wide heading 24; state cluster 80 wide: switch 36 x 18 + word caption 14 tracking 2
  (grey; cyan-bright when on). With the Berms detail the command is 66 high (label, then count 16 white-dim at top 38).
- Keys: left **620**, top 352, 600 wide; KEYS caption 14 cyan; rows 30 high, key cell **250** (one key per cap: W A S D
  / ↑ ↓ ← → is 227 wide), labels count 16 white-dim with halo, from x 870.
- Hints: left 128, row **32 high at bottom 43** (it holds the focusable `close`; the only System row that does), so its
  caps sit at y 1010-1031, centre 1021, the same line as the menu's 22-high row (round 3). Larger Text and small window
  (04, s720-01): row 40 at bottom 42 (centre 1018); column top 200, width 560, commands 52 high, label 460, keys at x
  760, 720 wide, key cell 300, rows 36, caps 28.

### Interaction

Tab / Shift+Tab cycle the commands and `close` (`GuardNavigation`, `CityHud.cs:221`); Up / Down move between commands;
Enter or a click activates; Esc resumes. **Opening focus stays on `close`** (`CityHud.cs:475`: Paused falls through to
"close"), drawn as the `close` hint's focus (bar 3 x 14 left of [Esc], KeyCap and word `white`; board 01). A focused
command: the menu's bar 24 left of it, lettering `white` + glow; a focused Mute or Reduced motion command also turns its
switch outline `cyan` (board 02). Pointer movement over a command moves focus to it (as `StartupMenuArt`). Proposal
(section 9, question 2): open with focus on `resume`.

### States

Main (01); toggle by keyboard (02); outside the walls (03); Larger Text (04); Quit hidden in the Editor (the list closes
up). Disabled: none. The quit confirmation is a proposal only (P1, section 5.1).

### Motion

| Step | Normal | Reduced Motion |
| --- | --- | --- |
| Open: shade fades in | 160 ms (`panel-fold` length), ease out | 100 ms fade |
| Column fades in with a 6 px rise (as the menu) | 220 ms (`panel-unfold`), keys 60 ms later | 120 ms fade, no rise |
| Focus: lettering colour and bar | 90 ms / 140 ms (`hover`, `select`) | cut |
| Toggle: knob slides, word changes | 140 ms (`select`) | cut |
| Close to play | 160 ms fade; input is back at once (ARCHITECTURE 3.4) | 100 ms |

### Changes and what is kept

Changed: no bronze window (the column sits on the shade); wording above; switch + word for Mute and Reduced motion;
the Berms label and detail; key list as keycaps. Kept: every command, its order, action and name; opening focus; Quit
immediate; the key list's content; Esc, Tab and Enter; time scale and audio pause.

Left out (no data): play time and last-save time on pause (only inside `WardSaveGame.Summary()`, read from disk), a
"return to main menu" command (`HasStarted` never resets).

## 3. Settings (`CityState.Settings`)

**Opens**: `startup-settings` (menu) or `settings-button` (pause) → `session.Open(CityState.Settings)` (`GameSession.cs:782`,
records `settingsReturn`, `Settings.BeginEdit()`). **Closes**: Esc or `close` → `Close()` (`:788`): reverts and stays
during a video preview, else `EndEdit()` and back to the menu or pause. Time scale 0, audio not paused. Unchanged.

**Files**: `Scripts/SettingsPanel.cs` (builds everything into `#settings-panel`, `CityHUD.uxml:157`; builders `Button`
`:122`, `Heading` `:124`, `Note` `:126`, `Slider` `:128`, `Toggle` `:136`, `Choice` `:141` gain the row classes, the
switch knob, the group container and the refusal line; the conversation-camera note moves after its group),
`Scripts/CityHud.cs:373` (`settings-modal` class), `:380` (`close` text), `Scripts/GameSettings.cs` (Interface scale,
section 4), `System.uss`. One panel for both entry points (05/07/08/13 over the key art, the rest over the paused game).

**Names kept**: `settings-panel`, `settings-tabs`, `sound-tab`, `video-tab`, `controls-tab`, `settings-scroll`,
`sound-page`, `video-page`, `controls-page`, every control name below and each slider's `<name>-value` label
(`camera-shake-value` starts with "100": `check_showcase_interface.py`), `current-track`, `next-track`, `test-effect`,
`reset-sound`, `reset-controls`, `settings-status`, `video-actions`, `reset-video`, `discard-video`, `apply-video`,
`video-confirmation`, `video-countdown`, `revert-video`, `keep-video`. Types kept (Toggle, DropdownField with
`interface-mode` choices exactly `Full`, `Adaptive`, SliderInt). Membership kept (`conversation-camera`,
`interface-mode` in `controls-page`; `bark-captions`, `settings-reduced-motion` in `sound-page`:
`InterfacePresentationTests`). `new SettingsPanel(new VisualElement(), settings, session)` still builds detached.

### Content (strings from `SettingsPanel.cs`, values from `GameSettings.cs`)

| Tab › group | Rows (control, default) and note | Source |
| --- | --- | --- |
| Sound › VOLUME | Master 100 %; Mute all audio Off; Music 50 %; Ambience, Effects 100 %; note "Ambience includes wind, market voices and terminal hums. Effects includes footsteps and interface sounds." | `:46-52`; defaults `GameSettings.cs:13` |
| Sound › ACCESSIBILITY | Reduced motion Off; Bark captions On; note "Bark captions subtitle what colonists say as you pass. Conversations always show their text." | `:53-58` |
| Sound › CITY SOUNDTRACK | Now playing · track name (`current-track`, the name only; "Music unavailable" without `CityAudio`, `:213`), note "Tracks play in a shuffled order, and each session opens on a different one.", then NEXT TRACK, TEST EFFECTS, RESET SOUND | `:59-65`; tracks in `Audio/Music` (longest "Cairns of the Outer Berms", "Quiet of the Old Machines") |
| Sound status | "Volume changes are heard immediately and saved automatically." / muted: "All audio is muted. Uncheck Mute all audio to listen." (an information notice: `info` 16 `cyan` + `white`, board 06b; the string is the game's, see the proposed rewording below) | `:204` |
| Video › DISPLAY | Resolution "1920 × 1080" (`Resolutions()`); Window mode Windowed / Fullscreen (borderless); note per window mode or "Display changes take effect in the Linux player." in the Editor | `:90-93`, `:199` |
| Video › GRAPHICS QUALITY | Preset Low/Medium/High/Custom; Render scale 50–100; Shadows Off–High; Anti-aliasing Off, SMAA, Temporal (TAA), 2× / 4× / 8× MSAA; Textures Full / Half / Quarter resolution; Post-processing; note "Lower render scale improves performance while keeping the interface sharp. Post-processing controls the city’s bloom and colour grading." | `:95-102`; `GameSettings.cs:50-57` |
| Video › FRAME RATE | VSync; Frame limit Unlimited, 30 … 240 fps (disabled while VSync is on in the draft, `:198`); note "VSync follows your monitor’s refresh rate and takes priority over the frame limit." — **the note is the refusal reason**: with VSync on it gets the lock and amber-text (board 11) | `:103-106`; `GameSettings.cs:86` |
| Video status and actions | "Video settings are up to date." (while Discard and Apply are disabled it is their reason: `lock` 16 + text 500 `amber-text` at the start of the footer, and each button shows 0.45 with a 16 `lock` before its label, boards 07, 08) / "Unapplied changes · Apply to try them for 15 seconds." / the `VideoMessage` lines; RESET VIDEO, DISCARD, APPLY VIDEO (primary) | `:109-112`, `:203-204` |
| Video preview | `clock` 18 + "Keep these video settings? Reverting in N seconds." body 18 amber-text, a 412 x 3 bar (amber on cyan-faint) at `SecondsRemaining / 15`; [Esc] REVERT (the plain 22 KeyCap, untracked glyph, 8 before the label; round 3), KEEP CHANGES (primary, focused) | `:113-117`, `:212` |
| Controls › MOUSE | Look sensitivity 25–300, 100 %; Invert look up/down; note | `:67-70` |
| Controls › COMBAT FEEDBACK | Camera shake 100 %; Hit markers and ticks On; note | `:71-74` |
| Controls › CAMERA AND INTERFACE | Conversation camera On; Brann's guidance On; Interface Adaptive; Interface text Compact / Larger; **Interface scale 100 % (NEW, section 4)**; the conversation-camera note (`:84`, moved here from after Field survey); NEW note "Interface scale sizes the HUD, menus and station screens. The Anchor’s workspace keeps its size." | `:75-79`, `:84` |
| Controls › FIELD SURVEY | Map orientation North-up / Heading-up; Map zoom Close · 48 m / Standard · 86 m / Wide · 144 m; note | `:80-83` |
| Controls › KEYS (read only) | the authored list (`:86`) plus the bindings it omits (`Data/Controls.inputactions`, `maps/input-modality.md` 1.2–1.4), one per row; mouse buttons spelled out ([Right mouse] aim, [Left mouse] / [F] fire, [Wheel] zoom); Tab, J, M, L, F1 labelled with the Anchor's application names; then RESET CONTROLS AND INTERFACE (NEW wording: it resets `ControlOptions` and `InterfaceOptions`, `:88`) | `:86-88` |
| Controls status | "Control changes take effect at once and are saved automatically." | `:204` |

**Two authored strings that now read wrongly** (VERIFY-1 item 3). The boards show both exactly as the game has them
(06b, 12, 14). Proposed rewordings for the owner (NEW wording; not on any board; the element names and the tests that
read the status are unaffected, no test pins either sentence):

| Game's string (`SettingsPanel.cs`) | Why it reads wrongly now | Proposed |
| --- | --- | --- |
| "All audio is muted. Uncheck Mute all audio to listen." (`:204`, `settings-status` when `Sound.muted`) | "Mute all audio" is drawn as a switch, not a check box | "All audio is muted. Switch off Mute all audio to listen." |
| "… Adaptive fades the colonist panel, Field Notes, event log and key hints after a few quiet seconds; each returns when it changes, in combat, while a window is open and while Left Alt is held." (`:84`, the second half of the conversation-camera note) | the Lattice HUD replaced the colonist panel, Field Notes and event log (`hud/README.md`, "States": Adaptive keeps the frame, compass, hotbar and the one-line mission; the vitals, mission detail, feed and key hints keep their quiet timing; other groups wake for 6 s when they change) | "Adaptive keeps the compass, hotbar and current mission on screen and lets the other readouts fade after a few quiet seconds; each returns when it changes, in combat, while a window is open and while Left Alt is held." |

The second must be re-read against the HUD as finally built before it ships: it describes `OcularContext` behaviour
that is still being tuned.

### Layout (1920 x 1080; measured, `tools/fitcheck.sh`)

- Frame: left 128, top 120, **840 wide, height from its content up to 776**, then the page scrolls (finding 3). Sound
  840 x 725, Video 840 x 773 (fits), Controls 840 x 776 with 1334 of content in a 647 view. The top stays at 120 when the
  tab changes, so the header does not jump. Not draggable (`windowLayout.Hold`, as for the hosted Anchor, `CityHud.cs:342`).
- Header 64 high, margin 0 32, hairline under it (cyan-faint): SETTINGS heading 24 tracking 2; a 1 x 22 rule 18 each side;
  tabs (34 high, padding 0 10, 6 apart); spacer; `close` as [Esc] Back / [Esc] Revert at the right end (RULES 1.2: a
  framed screen's way out is in its header and is not repeated in the bottom row).
- Body: padding 4 32 12 32; the ScrollView's vertical Scroller restyled (RULES 4): 8 wide hit area, arrow buttons hidden,
  tracker 3 `cyan-faint` at its right edge, dragger 3 `cyan-dim` at least 40 long (`cyan` hovered or dragged), shown only
  when the page is taller than the view; on the boards the track sits 12 in from the frame's edge, clear of the content's
  32 right padding. Only the view's top and bottom edge may cut a line, and only while the track shows (13, 14, s720-07).
- Group: margin-top 14 (first 12). Heading caption 14 cyan tracking 2, 26 high, inset 12. Rows 40 high, padding 0 12:
  label 300 (body 18 **white-dim**, `white` when focused), control 320, value 72 right-aligned 16 after (data 18 num
  white-dim). Note under the rows, padding 8 12 0, count 16 text face grey, 6 between paragraphs.
- In-page buttons (Sound, Controls): a row after the group's note, padding 12 12 4.
- Footer: min 64 high, padding 14 0, hairline above, **wraps**: the status (count 16 white-dim; with `lock` + `amber-text`
  500 when it is the disabled buttons' reason; with `info` + `white` when it is information) then the actions pushed
  right; when both do not fit (Larger Text, small window) the actions wrap under the status, right-aligned.
- Hints under the frame: left 128, **22 high at bottom 48** (28 with Larger Text and small window), the built menu's row,
  so the row does not move between the menu and Settings (round 3; the way out is in the header, so the row holds no
  focusable hint): [Tab] Select [Enter] Confirm, the Enter word following the focused control
  (Open list, Toggle), plus [←] [→] Adjust and [Home] [End] Lowest / highest for sliders (pairs: no sign, RULES 1.1),
  [↑] [↓] Choose and [Esc] Close list (no Tab; the list's way out last) for open lists. Presentation only; no new keys.
- Larger Text and small window: frame 940 wide, header 72, rows 50, label 320, control 340, value 92, fields 40, buttons
  44, switch 54 x 28.

### Interaction

Unchanged: Tab moves through tabs, rows and buttons in tree order (`ModalScope` is null in Settings); Left / Right on a
focused tab switch tabs and Down enters the page (`NavigateTabs`, `SettingsPanel.cs:152`); arrows step a focused slider,
Home / End go to its ends; Enter or Space toggles a Toggle and opens a list; in an open list the arrows choose, Enter
takes, Esc closes it (`MenuPopupOpen`, `CityHud.cs:92`, `PopupOpen` `:313`); Esc otherwise reverts a preview or goes
back. The page keeps focus in view (`UiNavigation.KeepFocusVisible`, `SettingsPanel.cs:40`). Pointer: click tabs, rows,
fields, buttons; drag sliders; wheel scrolls. **Opening focus stays on `close`** (`CityHud.cs:475`; board 05); after a
preview focus goes to `video-tab` (`SettingsPanel.cs:206`). The DropdownField keeps its list behaviour: the menu target's
‹ value › look was not adopted because it promises Left / Right cycling, which a DropdownField does not do.

### States

Main per tab (05, 07, 12/13); slider by keyboard (06); muted and "Music unavailable" (06b); a refused action with its
reason (07); list open (08, 12); unapplied changes (09); preview (10); toggle by keyboard with a dependent control
disabled and its reason (11); scrolled (13); Larger Text (14); small window (s720-07, s720-11). Empty: none.

### Motion

| Step | Normal | Reduced Motion |
| --- | --- | --- |
| Open from pause: column fades out, frame fades in with an 8 px rise | 100 ms out, 220 ms in (`panel-unfold`) | 120 ms fade, no rise |
| Open from the menu | the menu column fades 100 ms; frame as above | as above |
| Tab switch: page cross-fade; the frame height eases to the new content | 160 ms (`app-switch`) | 100 ms fade, height cut |
| Focus: lettering colour (`hover`), bar opacity and control outline (`select`) | 90 / 140 ms | cut (RULES 2.1) |
| Slider value and fill; switch knob | 240 ms (`value-change`); 140 ms | cut |
| List opens / closes | 140 ms fade (`select`) | cut |
| Preview countdown bar | drains continuously over 15 s | steps once a second with the number |
| Close | 160 ms fade (`panel-fold`) | 100 ms |

### Changes and what is kept

Changed: a System frame that hugs its content; kit fields, switches and buttons; the menu's focus bar (revision 3,
replacing revision 2's cut outline, Bracket and 2.5 outline); notes under their group;
On/Off words; the refusal pattern; capitals for tabs and buttons; "Now playing" as a row; key reference as keycaps with
the missing bindings; "Reset controls and interface"; the Interface scale row. The "ghost" tick on sliders is gone
(finding 17). Kept: every control, its range, default, element name, type and tab; draft → 15 s preview → keep or
revert; every status line; Esc priority; opening focus.

Left out (no data or no feature): key rebinding, colour-vision mode, caption size or background, an Accessibility tab
(would move `bark-captions` and `settings-reduced-motion` out of `sound-page`, against `InterfacePresentationTests`), a
graphics preview picture, the applied-versus-draft value on the render-scale slider (the data exists:
`GameSettings.Video` against `Draft`; an idea, not drawn).

## 4. Interface scale (new control, ARCHITECTURE 5)

Unchanged from revision 1, re-checked: `InterfaceOptions.scale` (int percent, default 100), additive JSON in the
existing `…Interface` key (`GameSettings.cs:36-45`), clamped on load, reset by `ResetInterface`. `DropdownField
interface-scale`, "Interface scale", choices `90%`, `100%`, `110%`, `125%`, after "Interface text" (board 12). A list,
not a slider: the panel rescales on each change. Applies to the HUD document's `PanelSettings` (`UI/CityPanel.asset`:
Scale With Screen Size, 1920 x 1080, match 0.5): every Lattice, System, Conversation and Station screen; not the Anchor
workspace (`evidence/match-reference/SHOT-v2.md`, RULES 6). Apply in `GameSettings.ApplyInterface()`: `PanelSettings.scale`
first; if it has no effect in Scale With Screen Size mode in this Unity (not verified), divide `referenceResolution`.
Knock-on: `compact` is set under 1780 units (`CityHud.cs:331`); at 110 % on 16:9 the root is 1745 units: compare against
`1780 / scale`. Saved HUD offsets are re-clamped on resize (`HudWindowLayout.cs`). Larger Text multiplies on top. Add
a test beside `InterfaceSettingsRoundTripAndDriveTheConversationCamera` (`InterfacePresentationTests.cs`).

### 4.1 To check in Unity before Interface scale is built (VERIFY-1 item 4)

Nothing below was run; each is a question the builder answers in this Unity (6000.6, URP 17.6) before writing the
setting, in this order, because the later ones depend on the first:

1. **Does `PanelSettings.scale` take effect in Scale With Screen Size mode?** In an Editor play session at 1920 x 1080,
   set `CityPanel.asset`'s `scale` to 1.25 from code and read `hud.resolvedStyle.width` (expect 1536) and a known
   element's `worldBound`. If the root stays 1920 wide, the fallback is `referenceResolution` divided by the scale
   (1536 x 864 for 125 %); repeat the read. Record which one works in `GameSettings.ApplyInterface()`.
2. **Only the HUD document scales.** The Anchor's render-texture panel has its own `PanelSettings` (RULES 6, SHOT-v2
   4): confirm it is a separate asset and that its 870 x 563 units and the pointer mapping (`SetScreenToPanelSpaceFunction`)
   are unchanged at 90 % and 125 %. The start menu (`StartupMenu.uxml`) is in the HUD document: confirm it scales with it.
3. **The DropdownField popup** is attached at the panel root: open `interface-scale` itself at 125 % and check the list
   lines up under the field and fits the screen (it rescales while open, because choosing a value applies it).
4. **System screens that are positioned in panel units** must still fit the root at 125 %: the root is 1536 x 864 on
   16:9. The Settings frame (top 120, up to 776 high) would reach y 896 > 864, so its `max-height` must follow the root:
   `root height - 120 - 94` (round 3: the bottom hints are 22 high at bottom 48, plus 24) = **650** at 125 % (with
   Larger Text the row is 28: `root height - 120 - 100` = 644), then the page scrolls (RULES 4). The pause column (top
   232, 546 high: ends at 778) and the key block (to y 709) fit above the pause row (32 high at bottom 43: top at root
   height - 75 = 789). The photo panel (top 84, up to 883 with Larger Text) does not fit: cap it the same way. At 125 %
   on a 1280 x 720 window the root is still 1536 x 864 units (the scaler maps 1080 to 720), so the same numbers hold.
   **Also check the hint rows stay on the menu's line**: the menu and these screens are in the same HUD document, so
   their 22-high rows at bottom 48 should keep one centre line at every scale; capture the start menu and Settings
   from the menu at 90 % and 125 % and compare the first KeyCap's rows (`tools/hintrow.py` does this on pictures).
5. **`compact` and `.small-window`** (`CityHud.cs:331-332`): read which classes the root carries at 110 % and 125 % on
   1920 x 1080, and at 100 % on 1280 x 720, and check they compare against the scaled root (1780 / scale), not the
   screen.
6. **Text sharpness at 90 % and 110 %**: non-integer scales resample the SDF text; capture the 14 px captions (KeyCap
   glyphs, group headings, the location caption) at 1920 x 1080 and 1280 x 720 and look at them enlarged. Arithmetic
   to confirm: at 90 % on 1920 x 1080 the caption is 14 x 0.9 = 12.6 px (passes); on 1280 x 720 with the small-window
   steps it is 18 x 0.667 x 0.9 = **10.8 px, under 12**. So either 90 % is not offered (or is clamped to 100 %) while
   `.small-window` applies, or the small-window steps grow by 1 / 0.9 at 90 %. The owner's call; the boards draw 100 %.
7. **Saved HUD offsets** (`HudWindowLayout.cs`): change the scale with a moved window saved, and confirm the offset is
   re-clamped inside the scaled root and that Reset UI positions still restores it.
8. **The 1.25 x Larger Text multiplied on top**: Larger Text at 125 % makes a caption 18 x 1.25 = 22.5 px and the
   Settings frame 940 x 1.25 = 1175 screen px wide; confirm nothing reaches past the root (the knock-down column, the
   photo panel and the Settings frame are the widest).
9. **KeyCap tracking** (round 3, not scale-specific but seen in the same captures): with `letter-spacing: 0` on
   `.af-keycap`, the [Esc] cap inside the tracked REVERT button must read "Esc", not "E s c", at 100 % and 125 % (USS
   inherits `letter-spacing`; whether an explicit 0 on the child wins over the em/100 value on the button was not seen
   in a frame).

## 5. Confirmations

### 5.1 Quit: proposal only (board P1, stamped "needs the owner's approval")

The target keeps **Quit immediate** (`CityHud.cs:147`, `Application.Quit()`), boards 01–04. P1 shows what a
confirmation would look like if the owner wants one (question 1): `quit` would show `quit-confirm` in place of the
commands (as `new-game-confirm`), focus on `cancel-quit`; BACK and Esc return to the commands, QUIT GAME quits; while
shown, `MenuPopupOpen` withholds Esc from `GameSession`. New names it would add: `quit-confirm`, `quit-confirm-text`,
`cancel-quit`, `confirm-quit`, `quit-confirm-saved`. The sentence (NEW): "Your progress is saved when you quit.
Continue wakes you at East Gate, or at your bunk or the last Lattice Terminal you used; outside the walls, where you
stood." (`WardSaveGame.cs:105` saves on quit; `:195-203` where Continue wakes). Test impact: a new Edit Mode test for
the names and order; no existing test or native check presses Quit.

### 5.2 New game over a save (board 15)

The accepted start-menu confirmation (`menu/README.md`), unchanged in behaviour and names (`new-game-confirm`,
`new-game-confirm-text`, `confirm-new-game`, `cancel-new-game`; KEEP MY SAVE focused first; Esc keeps). One addition:
the save it would replace, as the split save line (`RefreshStartupSave`, `CityHud.cs:203`). Field-order titles as the
asset writes them ("The Scavenger's Camp", `WardFieldOrders.asset:59`).

## 6. Continue summary (start menu; boards 16, 16b, 16c, 17) — corrected (finding 16)

`continue-summary` under CONTINUE, filled by `RefreshStartupSave` (`CityHud.cs:203`) from `WardSaveGame.Summary()`
(`Save/WardSaveGame.cs:232-243`). It builds `progress · <credits> cr · saved d MMM HH:mm` (`:238-241`; progress
`Field order i/13 · <title>`, "Free hunting in the Outer Berms", "Outer Berms primer" or "Arrived at East Gate"), then
returns `FreightFieldNotes.Resume(data, thatLine)` (`:242`). `Resume` (`Journal/FreightFieldNotes.cs:40-61`) returns
`<latest discovery source> · <lead>`, and **when the lead is empty it keeps the whole fallback line, save time
included** (`:61`). After the second delivery `ContinueLead` returns "" (`Berms/FreightInvestigation.cs:98`), so the
line is "Delivery record · Field order … · <n> cr · saved …". Revision 1's "a freight lead replacing the whole line" was
wrong for that case.

Longest real lines: "Delivery record · Field order 10/13 · Warden Kit: Leg Plates · 1240 cr · saved 24 Nov 20:24" (board
16; "Delivery record" `FreightFieldNotes.cs:23`, the longest order title `WardFieldOrders.asset:242`; the credits value
is an example of `data.credits`) and, without a save time, "Scavenger’s last page · Compare the notebook sketch at the
freight survey cairn." (80 characters, board 16c; `FreightFieldNotes.cs:13`, `FreightInvestigation.cs:106`).

Design: when the line contains " · saved ", draw the part before it (count 16, wrapping in 352; the longest real line
takes two lines, measured) and "Saved <time>" on its own line (num 16 grey); otherwise the line alone. Revision 3: no
`max-height` and no clipping (RULES 4: a box that does not scroll never clips; it grows). Unreadable: `warning` 16
`amber` + the game's sentence in text 500 `amber-text` (RULES 3, a failure the game reports). The detail grows from two
lines to three. Pinned wording kept (`SaveGameTests.cs:190`, `:241`); the split is presentation.

Left out: play time, location, level, a screenshot (none is saved).

## 7. Knock-down card: a Lattice notice (boards 18, 19, 19b, 19c) — settled (finding 2)

**Decision, from ARCHITECTURE**: notices belong to the Lattice (section 1) and `BurnZones/BurnHud.cs` belongs to the
Ocular HUD package (section 8). The card is therefore drawn as a Lattice notice in the HUD's right column, not as a
System dialog, and these boards are the target for that package. Revision 1's question is withdrawn.

**When**: `PlayerCombat.OnDied` (`Combat/PlayerCombat.cs:848`) moves the colonist to the nearest found waystation or
the post, heals, and posts the notice (`:858`); outside Ward `Expedition.OnDowned` (`BurnZones/Expedition.cs:263`)
records `LastDeath` and logs the full list ("Lost in the Berms: …", `:304`). `BurnHud` shows `oc-death` while Play and
`unscaledTime - LastDeathAt < deathSeconds` (14 s, `BurnHud.cs:19`, `:188`). Play is never interrupted; no state, no key.

**Files**: `BurnZones/BurnHud.cs:97-99` (`oc-death`, `Frame(death, …)`, `deathBody`), `:251-266` (`Describe`),
`Resources/Interface/Ocular.uss:340-342` (today a centred card at top 220, 520 wide: it sits over the reticle),
`:253-258` (`oc-right`, `#notice`). **Names kept**: `oc-death`; `BurnHud.DeathShown` (read by `BurnQa.cs`, used by
`check_burn_zones.py`).

### Content

| Shown | Source |
| --- | --- |
| The amber notice plate above it, **as built** (revision 3 redrew it to match the HUD in the game: `af-icon--s` warning `amber` in a 24 x 22 box, `af-caption` NOTICE `amber`, an `amber-dim` hairline, `af-body` text `white`, CutFrame `20 9 10 26`, 2.3, `amber-dim`, fill `bg-panel/0.75`, halo; `CityHUD.uxml:120-123`, `Ocular.uss:258-263`): "You go down in the dust. A Warden patrol drags you back to the warden waystation." (+ " What you carried stays in the Berms."); without a found station "…back to the post." (board 19b) | `#notice`, `session.notice`, `PlayerCombat.cs:857-858`. The game lower-cases the station name; **the boards show the game's string** (finding 19: fix both or neither; neither here) |
| warning 20 red + LOST IN THE BERMS (title 20 caps, red, tracking 2) | `BurnHud.cs:99` |
| `n × Item`, at most **6** lines (3 with Larger Text or small window), then "and N more" | `Describe` (`:256-262`, today 9 lines); names from `Data/CityCatalog.asset` (Medkit `:34`, Scrap Alloy `:190`, Copper Filament `:225`, Field Rifle `:628`, Field Vest `:644`, **Neural Targeting Implant Mk II `:725`, the longest name that can be lost**: a loose implant is not kept, `BurnRules.KeepFromPack`, `BurnRules.cs:137-145`; installed ones are, `KeepEquipped` `:146-147`; Nanite Bloom Crust `:2021`). The full list stays in the event log (`Expedition.cs:304`) |
| "You carried nothing they could take." | `:256` (board 19b) |
| Kept: credits, skills, schematics, your locker, implants, pistol and issue pack. | `:263` |
| Can be found again: Warden Rifle Receiver. | `:264`; `rifle_receiver` `CityCatalog.asset:444`, re-armed when the rifle is lost (`BurnRules.Rearm`) |
| drain bar | time left of `deathSeconds` |

Dropped from revision 1: the "[M] Map · the red cross…" hint (NEW wording combining two sources; it made the card
taller). Idea in section 9.

### Layout (measured)

**Over the built HUD** (revision 3, VERIFY-1 item 2). The four boards now sit on native 1920 x 1080 captures of the
Lattice HUD as built (`assets/hud-*.jpg`, run `hud4`, build `inv4b`, 24 Nov 22:32): 18 on first person at 13:00 over
sunlit paving, 19 on third person at 20:30, 19b on third person at 13:00, 19c on the Larger Text HUD at 13:00. All four
are Ward frames, so the HUD's place line reads "TIR // THE WARD": every Outer Berms capture shows its own notice plate
in the right column, and a translucent plate drawn over it would let its text show through. The column's real neighbours
are measured on these frames: the comms feed above (to y about 240), the key-hint row (`Tab Anchor · J Journal · Esc
Pause`) from **y 864** (Larger Text: y 815) and the needs block below it; the right-hand side gauge from x 1880. The
weapon block takes the column's foot only while armed (`Ocular.uss:254`, `.oc-armed .oc-right { bottom: 340px }`), and
`OnDied` sets `Armed = false` before the notice (`PlayerCombat.cs:850`), so it is not up while the card shows.

In `oc-right` (right 44, top 300, bottom 228: 552 tall, `Ocular.uss:253`), **after `#notice`**, right-aligned: the
notice 330 x 147, 12 apart, then the card **380 wide** (inner 344, so "1 × Neural Targeting Implant Mk II" fits on one line), padding 12 16
14 20, `CutFrame cuts="20 9 10 26" line-weight="2.3" tone="red-dim" fill="bg-panel" halo="true"` (the notice plate's
measured cuts, red). Head 28 high with a red-dim hairline; list rows 24 (count data 18 num white, 30 wide right-aligned;
"×" 16; name body 18 white); Kept and Found count 16 text face (label white-dim, rest grey); LineMeter 4 (grey on
cyan-faint). Heights: 220 for four losses, 316 for the longest (board 19: x 1496–1876, y 459–775, **89 px above the
key-hint row**). **Maximum card height 330** at 1080 (6 lines + more + three text lines + bar), so notice + card stay
inside the column (≤ 552). Larger Text / small window: column top 290, bottom 280 (510); notice 410 x 172, card 470
wide, one column, 3 lines + more: 289 high (board 19c, y 474–763, 52 px above the Larger Text hint row). The card never
reaches the centre: the reticle (960, 540) is 580 px to its left. While the card is shown, the scan card and sensor
returns in the same column collapse for its 14 s (question for the Ocular owner, section 9): the built column puts the
scan card first (`oc-right` order: scan, returns, notice), and with a scan card up (122 high plus 12) the longest card
would end at y 909, past the hint row.

Contrast over these frames (section 1, `work/contrast-frames.json`): the card passes everywhere (white names 10.3:1 at
the lowest, grey 5.3:1, the red 20 px title 3.5:1 as large text); the notice plate as built does not by day (white text
3.6:1, NOTICE caption 2.1:1, halo not counted): question 8, section 9. Re-measured in round 3 with the same result.

### Motion and sound

In: `notice-in` 200 ms fade with a 6 px drop (Reduced: 120 ms fade); the bar drains linearly over 14 s (Reduced: steps
each second); out: `panel-fold` 160 ms (100 ms). No cue of its own: the hurt clip has just played
(`PlayerCombat.cs`), and the notice plate keeps the Lattice's notice cue (Ocular package).

### Changes and kept

Changed: from a centred card to the right column under the notice; 6-line cap (3 larger); one-column list; the map hint
dropped. Kept: 14 s timing, the list rule's "and N more", the notice line and log entry, no interruption.

## 8. Photo mode panel (boards 20, 21, 21b, 21c, 21d)

**Opens / closes**: P in play (`Camera/PhotoMode.cs:110`, `CanOpen` `:102-103`); P or Esc exits; H hides the panel
(`:123`); state stays Play, time scale 0, the Photo input map drives everything. Rows are not focusable (`:382`, `:393`,
`:400`): selection is `PhotoControls.Selected`, moved by ↑ ↓ through **all 11 rows**, wrapping
(`PhotoModeModel.cs:8` enum, `MoveSelection` `:21`; `PhotoMode.cs:118-119`); Enter calls `Activate` on the selected
row (`:122`). Unchanged.

**Files**: `UI/PhotoMode.uxml`, `UI/PhotoMode.uss` (replaced by System.uss rules), `Scripts/Camera/PhotoMode.cs:330-425`
(`EnsurePanel`, `BuildRows`, `RefreshPanel`). **Names kept**: `photo-mode`, `photo-panel`, `photo-rows`,
`photo-row-<Row>` (including `photo-row-Capture` and `photo-row-Exit`), `photo-status`, `photo-hints`, classes
`photo-row--selected`, `photo-row--dim` (`ShowcaseCameraTests.cs`, `check_showcase_camera.py`).

### Content

| Shown | Source |
| --- | --- |
| PHOTO MODE · GAME PAUSED | `PhotoMode.uxml` header; `PhotoMode.cs:344-345` |
| Field of view 50°, Roll 0°, Depth of field On/Off, Focus distance 5.0 m, Aperture f/4.0, Exposure 0.0 EV (+0.5 EV), Time of day 20:30 / "n/a" without a clock, Colonist Shown, Interface Hidden | labels `PhotoModeModel.cs:49-62`, values `:64-76`, defaults `:16-17`; "n/a" `PhotoMode.cs:421` |
| CAPTURE [F12] / `mouse-left`; EXIT [P] / [Esc] — **rows 10 and 11, stacked, with the same selection treatment** (finding 6) | `PhotoControls.Label` "Capture · F12 / click", "Exit · P / Esc" (`PhotoModeModel.cs:60-61`) split at " · " for display; "click" drawn as the kit's `mouse-left` icon (RULES 1.1); the model string is unchanged |
| unavailable rows (Focus distance and Aperture without depth of field; Time of day without the day clock): 0.45 and a 16 `lock` before the label, **no reason line** | the rule `PhotoMode.cs:418-419` adds only the class `photo-row--dim`; the game holds no reason string, so none is written (RULES 3). Revision 2's "Needs depth of field" / "Needs the day clock" were NEW wording and are withdrawn to question 4 |
| "Capturing…" (`clock` 16 `cyan` + `white`) / "Saved <path>" + "and <file>_2x.png" (`check` 16 `mint` + `white`, the second line `white-dim`) / "Capture failed: The render pipeline cannot render the supersampled copy." (`warning` 16 `amber` + text 500 `amber-text`, board 21c) | `:438`, `:518-519`, `:464`, `:525`; the authored failure `:478`; file names `PhotoModeModel.cs:139-160`. The home folder shown as `~`. The status wraps at spaces (a path never cuts) |
| hints, one key per cap and sentence case (RULES 1.1): [W][A][S][D] Move · [Space] / [E] Rise · [C] / [Q] Fall · [Shift] Fast · [Ctrl] Slow · Mouse look · `mouse-wheel` Zoom · [↑][↓] Choose · [←][→] Adjust (Shift ×5) · [Enter] Toggle · [R] Reset view · [H] Hide panel · [Alt] Hold for the cursor | `photo-hints` (`PhotoMode.uxml:14`, `PhotoMode.cs:362`), entry by entry; "/" between alternatives (finding 10), pairs without a sign. "Mouse look" has no button and the kit has no plain mouse icon, so it is the word alone (ask the kit owner for a `mouse` icon). "Hold Alt for the cursor" is drawn cap first ([Alt] Hold for the cursor), as rule 1.1 orders cap then word; the game's Label text is unchanged. The row wraps (the game's `photo-hints` is a wrapping paragraph), so no hint drops at either text size or at 720 |

### Layout (measured)

Right 24, top 84, 480 wide; height from content: 727 (boards 20, 21; the hints now take five rows at the 24 gap).
Frame as System (section 1), padding 16 20 18. Header 36, hairline. Rows 36 high, padding 0 12: label 150 (count 16
**white-dim**, `white` + glow when selected; CAPTURE and EXIT count 16 caps tracking 2), control 170 (slider, or the
switch), value 96 right (num 16); action rows put their keycaps right-aligned in a 266 box. Groups 8 apart: (FOV, Roll)
(DOF, Focus, Aperture) (Exposure, Time) (Colonist, Interface) (Capture, Exit). **Selected row** = the System focus look
(RULES 2.1: the photo panel's arrow-key selection is drawn as focus): bar 3 x 14, 4 from the row's left edge; label
`white` + glow; value `white`; slider dragger 8 x 22 `cyan-bright`; switch outline `cyan`. Unavailable rows stay 36 high
(no reason line). Hints wrap in rows of 30, 24 between hints. Larger Text and small window: 600 wide, rows 44, label
190, control 210, value 120, bar 17 (21d; s720-20).

**The selection can rest on an unavailable row** (board 21c): `MoveSelection` (`PhotoModeModel.cs:21`) steps through all
11 rows and does not skip `photo-row--dim` ones, so ↑ ↓ lands on Focus distance, Aperture or Time of day while they do
nothing. RULES 3 says a disabled element takes no focus; the mechanics stay (ARCHITECTURE 2), so the board draws what the
game does: the bar shows, the row stays at 0.45 with its lock. Whether `MoveSelection` should skip them is question 5.

### Interaction, states, motion, sound

Keys unchanged: ↑ ↓ choose (wrapping through Capture and Exit), ← → adjust (Shift x5; nothing on action rows), Enter
toggles or activates, R resets the view, H hides the panel, hold Alt for the pointer (rows then take clicks and drags).
States: selection (20), unavailable rows (21), Capture selected (21b), capturing (21), saved (20), failed and no
clock with the selection on an unavailable row (21c), Larger Text (21d), hidden (H, not drawn). The panel is hidden for one frame during a capture
(`PhotoMode.cs:436-453`). Motion: open 220 ms fade with a 6 px slide from the right (Reduced: 120 ms fade); H 160 ms
(100 ms); selection 90 ms (cut). Sound: `system_open` / `system_close`, `system_move` on selection, `system_slider` per
step, `system_toggle`, `system_select` on capture.

Left out: a shutter sound (none exists), a capture thumbnail (no data path to the saved image in the panel).

## 8b. Credits (`CityState.Credits`; boards 22, 22b) — new (finding 8)

**Opens**: `credits-button` on pause (`CityHud.cs:145`). **Closes**: Esc or `close` → `GameSession.Close()` → **Play**,
not pause (`GameSession.cs:788`); time runs while it is open (time scale 1, `SetState` `:806`). Unchanged; the review
asked for "Esc back to pause", which would change the state machine (question 3).

**Files**: `UI/CityHUD.uxml:309` (`text-panel`, `panel-text`), `CityHud.cs:439` (title, subtitle, text), `:452`
(scroll reset on state change). **Names kept**: `text-panel`, `panel-text`, `modal-scroll`, `close`, `modal-title`.

**Content**: CREDITS AND LICENCES (`CityHud.cs:439`, "Credits and licences" in capitals); the subtitle "Athen Hill · An
original colony city homage" is dropped (decoration; the start menu dropped the Athen Hill title). The text is
`CityCatalog.credits` = `Art/THIRD_PARTY_LICENSES.txt` (`CityCatalog.asset:2451`, 398 lines), shown with a
presentation parse (NEW): `# ` the document title (title 20 white), `## ` section headings (caption 14 cyan), `- ` list
items, blank-line paragraphs (body 18 white-dim, line 1.3), `**` and backticks dropped, `[label](url)` as the label then
the url in grey. Fallback "Credits unavailable." (`:439`, board 22b).

**Layout**: the System frame (section 3), 840 wide (940 with Larger Text or small window, s720-22), header with [Esc]
Close at its right end (focused on opening, the `close` default, drawn with the `close` focus look), the text scrolling
in the body (776 max) with the rule-4 track; the view opens at the top. Hints (the bottom row, 22 high at bottom 48, the menu's; round 3): `mouse-wheel` Scroll (NEW word; the
kit's icon in place of a cap, RULES 1.1), [Enter] Confirm; the way out is in the header and not repeated (RULES 1.2).

**Interaction**: Tab reaches only `close`; Enter or Esc closes; wheel and the scroller scroll. Keyboard scrolling does not
exist today (the label is not focusable); not added. Motion and sound as pause (open 220 ms fade, Reduced 120 ms).

## 9. Questions for the owner, and ideas left out

Questions (each with the recommended default):

1. **Add a quit confirmation?** (P1) Default: **no change for now**: Quit stays immediate; the confirmation is ready if
   you want it (Continue does not keep your place in Ward).
2. **Open pause on Resume and Settings on its active tab, instead of on the Esc / Back hint?** Default: **yes, as a small
   follow-up**: both do the same as today's `close`; no test depends on the opening focus (`check_settings.py` and the
   other native checks press Tab until the named control is focused).
3. **Should Credits close back to pause instead of to play?** Default: **yes, later**: it is a one-line state change in
   `GameSession.Close` (and time would stop while reading); this pass keeps today's behaviour.
4. **Photo mode's unavailable rows have no reason string.** Add one? (RULES 3: where the game has no reason string, none
   is written.) Proposed (NEW wording): "Needs depth of field" under Focus distance and Aperture, "Needs the day clock"
   under Time of day, written by `PhotoMode.RefreshPanel` beside the `photo-row--dim` class (`PhotoMode.cs:418-419`).
   Default: **add them**; the boards draw the rows without them until the strings exist.
5. **Should ↑ ↓ in photo mode skip unavailable rows?** `MoveSelection` (`PhotoModeModel.cs:21`) does not; RULES 3 says a
   disabled element takes no focus. Default: **skip them** (a mechanics change: `MoveSelection` would need to know the
   usable rows; `ShowcaseCameraTests` and `check_showcase_camera.py` would need a look); the boards show today's
   behaviour (21c).
6. **Reword the two Settings strings** in section 3 ("Uncheck Mute all audio", the Adaptive note)? Default: **yes**, as
   proposed there.
7. **Interface scale at 90 % on a small window** drops captions to 10.8 px (section 4.1, item 6). Default: **offer 90 %
   only when `.small-window` does not apply**.
8. **The Lattice notice plate is hard to read by day** (the Ocular HUD's element; raised by both round-two reviewers
   for you). As built (`CityHUD.uxml:120-123`, CutFrame `fill="bg-panel/0.75"`, 0.714 in linear light) it measures, over
   the sunlit paving of board 18, **3.6:1 for its white text** and **2.1:1 for the amber NOTICE caption** (19c, Larger
   Text: 3.9:1 and 2.2:1); 4.5:1 is the bar for normal text. The knock-down card's red "LOST IN THE BERMS" title is
   3.5:1, which passes as large text (20 px caps, 3:1). At 20:30 the plate passes (11.1:1 and 6.4:1). Default: **give
   the plate the full `bg-panel`** (the card under it measures 10.3:1 for white on the same ground), or a falloff behind
   it. The System boards keep the plate as built, because it is not System's element; boards 18 and 19c say so in a
   board note. `work/contrast-frames.json` has the numbers; the method is section 1's (one brightest pixel, halo not
   counted, composited, not captured).

For the Ocular HUD owner (not owner questions): collapse the scan card and returns while the knock-down card is up (with
a scan card up the longest card would end at y 909, past the hint row at 864); the card's cap (6 / 3 lines);
`Ocular.uss:340-342` becomes the column rule; the notice plate's fill (question 8).

Ideas (the game lacks the data, or it would be a mechanics or wording change):

- Key rebinding; one source for the two key lists (`CityHUD.uxml:308`, `SettingsPanel.cs:86`) from `Controls.inputactions`.
- "Warden waystation" with its capital in both `PlayerCombat.cs:858` and `WorldMapPanel.cs:284` (tell the apps area).
- A map hint on the knock-down card ("[M] Map" with the map's own red-cross line).
- The applied render scale marked on the slider while a draft differs (`GameSettings.Video` against `Draft`).
- Play time, place or a picture in the Continue summary; a "return to main menu" command.
- Colour-vision, caption-size and caption-background options; keyboard scrolling in Credits.

## 10. Backdrops and what was not checked

Backdrops: the worktree's `unity/evidence` holds no HUD-free November frames, so the game frames come from the main
checkout's lookbook of 20 Nov 2026 (`unity/evidence/showcase_phase2/20261120/qa/final/lookbook-*`, build
`batch-p2-final`, 13:00 and 20:30), cropped to their HUD-free middle and scaled 1.78x (`tools/make_backdrops.sh`): softer
than the game, the pre-hero-base colonist. Settings from the menu uses `menu/keyart-v2-1920.png`. Revision 3: the
knock-down boards sit on native captures of the built Lattice HUD (`assets/hud-*.jpg`, section 7), all four in the Ward
(no Outer Berms capture has a free right column), so the HUD's place line reads THE WARD under a LOST IN THE BERMS card.

Not checked:

- Nothing was built or seen in Unity: em/100 letter-spacing, the slider fill element, the popup styling at the panel
  root, the switch built on Toggle's checkmark, `PanelSettings.scale` in Scale With Screen Size mode (section 4.1 lists
  what to check), `flex-wrap` in the footer, halo softness, the focus bar as a child of rows, tabs and buttons, the
  Scroller restyle (tracker and dragger `left` / `width`), the arrow glyphs in the caps face's SDF asset.
- The Unity alphas are computed over reference sand (`tokens.json` `blending`) and measured by composite in
  `tools/contrast.py` and `tools/contrast_frames.py`; no native capture of a System screen confirms them. The
  StartupMenuShade mapping for pause is a proposal. The knock-down measures use native HUD frames as the ground, but the
  card and the plate over them are composited by the script, not captured.
- Contrast is measured against one brightest pixel per backing without the halo; it does not say how the lettering
  reads over a whole moving scene. The notice plate fails by day (section 1); that plate is the Ocular HUD's.
- The knock-down boards' HUD frames are Ward frames; no Outer Berms frame with a free right column exists, and none at
  20:30 in the Berms.
- 1280 x 720 was checked with the small-window rules for pause, Settings, Credits and photo (s720-*) and for the
  knock-down card through the Larger Text HUD frame (19c-720); Continue only by scaling the 1080 render (the start menu
  has its own small-window rules, not drawn here). 16:10, 21:9 and 4K were not checked.
- Interface scale: the 125 % ceiling, the `compact` knock-on and the 90 % caption size are arithmetic, not layouts.
- The knock-down card's column with a scan card or sensor returns already up was not drawn (its end, y 909, is
  arithmetic).
- The hint drop order (RULES 1.3) was not exercised: no System hint row is short enough to drop at either text size or at
  720 (fit check 0 overflows); the photo hints wrap instead.
- Sounds were chosen by their manifest descriptions; none was listened to.
- Round 3: the hint rows' centre line was matched to `menu/board.png`, the accepted menu's **board**, not to a native
  capture of the built menu; `letter-spacing: 0` overriding a button's inherited tracking on its KeyCap was not seen in
  Unity (section 4.1, item 9). The pause row's move from bottom 48 to 43 was not compared with a native pause capture
  (none exists of the new System screens). The owner's note on boards 18 and 19c is board furniture, not design.

## 11. Review findings: what was done

Revision 2's answers to the independent review (`REVIEW-1.json`). Revision 3 changed four of them under the shared
rules: 4 (focus is now the menu's bar, not a Bracket), 11 (mouse buttons spelled out only in the KEYS references; hint
rows use the kit's mouse icons), 14 (photo mode's invented reasons withdrawn; reason text in the 500 face), 15 (the
cross-area agreement is RULES.md). `CHANGES-2.md` lists every round-2 finding, `CHANGES-3.md` every round-3 one.

| # | Finding | Done |
| --- | --- | --- |
| 1 | Pause shade blended in sRGB only | `sys-shade` token, board 0.62 → Unity 0.850; pause StartupMenuShade curves mapped the same way; `contrast.py` composites in linear light (three ways); every pause line passes in the game column (section 1) |
| 2 | Knock-down card over the reticle, System or Lattice | Settled as a Lattice notice in the right column under the notice plate, 6-line cap (3 larger), max height 330, drawn over the new HUD at 13:00 and 20:30 (section 7) |
| 3 | Settings frame too large | 840 wide, height follows content (Sound 725, Video 773), notes under their group, no empty band |
| 4 | Reads as an OS dialog | CutFrame fields, buttons and switches, Bracket focus on tabs and hints, one control table (section 1); ‹ › not adopted (reason in section 3) |
| 5 | HOLD [R] on Return to East Gate; Berms case | Keycap removed; board 03 with the step-back label and Expedition's own sentence |
| 6 | Photo Capture / Exit as side-by-side buttons | Rows 10 and 11, stacked, same selection; board 21b |
| 7 | Quit confirmation and focus changes as targets | Quit immediate in the target; P1 stamped proposal; opening focus kept on `close` (01, 05, 22); the change is question 2 |
| 8 | Credits missing | Boards 22, 22b; section 8b. "Esc back to pause" **rejected**: Credits closes to Play today (`GameSession.cs:788`); question 3 |
| 9 | Missing states | 19b (empty, "back to the post"), 21c (failed, n/a), 06b (muted, Music unavailable); H-hidden not drawn (an empty frame) |
| 10 | Photo hints | "Mouse look" added; "/" between alternatives everywhere |
| 11 | Mouse glyphs | Mouse buttons spelled out in the keycap (Right mouse, Left mouse, Wheel, Mouse); checked at 720 |
| 12 | Larger Text for knock-down and photo | 19c (one column, 3 lines) and 21d |
| 13 | 720 with the small-window rules | s720-01, s720-07, s720-11, s720-20; footer wraps, page scrolls, no clipping (fit check 0) |
| 14 | Three refusal treatments | One pattern: lock / warning 16 + amber-text reason under the control or in the status |
| 15 | Controls differ across areas | System aligned to fill + outline rows and the kit frame line; remaining differences and a proposed rule in section 1 |
| 16 | Continue "longest" claims | SPEC 6 corrected; Delivery-record line drawn (16). **Rejected**: the 83-character "Freight box · Hear Oren and the Karaveen carrier…" line is unreachable: with the seals and no first delivery, `Resume` replaces that lead (`FreightFieldNotes.cs:50-56`); the longest lead line is the 80-character Scavenger's one (16c). Mk II implant used on the knock-down |
| 17 | Ghost tick | Removed |
| 18 | CSS not buildable | `+` and `:first-child` replaced by `.keycap--next`, `.grp--first`, `.btn--first`; listed as stand-ins |
| 19 | Waystation capital | Neither string changed; boards show the game's text; idea in section 9 |
| 20 | Stale line numbers | Re-checked; element names cited beside every UXML and HUD line |

## 12. Shared rules applied

[`boards/RULES.md`](../RULES.md) (24 November 2026) is binding for every family; where this SPEC disagreed it now
follows that file. Rule by rule, what these boards do, and where a rule had to be read. Round 3 brought two more points
into line with rule 1.1, both found by the round-two reviewers against the other families and the built menu: the
KeyCap inside a button (22 high, untracked glyph) and the row height (22; 32 only for a row with a focusable hint).

| Rule | Applied on these boards | Reading or exception |
| --- | --- | --- |
| **1.1 One hint** | KeyCap 22 / 28, min 22 / 28 wide, 5 side padding, 1.5 `white-dim` outline, radius 2, glyph caps 600 caption 14 / 18 `white` with the halo, `letter-spacing: 0`; **every** cap is this one, including the [Esc] inside the REVERT button (round 3: it was 20 high and inherited the button's 2 px tracking, "E s c"; now 22, untracked, 8 before the label, as trade's button caps, `trade.css:125`); **row height 22 / 28** at bottom 48, the built menu's (`StartupMenu.uss:100-101, 125`), on Settings, Credits, the confirmations, Continue and P1; **32 / 40 only on the pause row**, which holds the focusable [Esc] Resume, placed at bottom 43 / 42 so every row's caps share the menu's centre line (y 1021 / 1018, measured by `tools/hintrow.py`); 8 to the word; word text **400** count 16 / 20 `white-dim` (every System hint sits on a backing: the shade or a frame), halo; 24 between hints; "/" "–" "+" 4 either side; pairs 4 apart with no sign ([↑][↓] Choose, [←][→] Adjust, [Home][End]); **one key per cap** ([W][A][S][D]); arrows as glyphs; mouse input in hint rows as `mouse-wheel` / `mouse-left` at 20 `white-dim` (Credits "Scroll", photo "Zoom", Capture's "click") | (a) The pause `controls-copy` is read as a **KEYS reference** like Settings' (rule 1.1 names only Settings', but its reason, "the input's name is the content", is the same and the two lists show the same bindings): it keeps "Mouse", "Wheel", "Drag" spelled out in caps. (b) Photo mode's "Mouse look" has no button and the kit has no plain `mouse` icon: drawn as the word alone; ask the kit owner for one. (c) "Hold Alt for the cursor" is drawn cap first, [Alt] Hold for the cursor; the KEYS references keep "Hold [R]" as the game writes it. (d) Words are sentence case as the game writes them; photo mode's lower-case words get a capital first letter |
| **1.2 Order, way out** | Pause: [Esc] Resume last in the bottom row. Settings and Credits: `close` at the right end of the header, not repeated below. Open list: [Esc] Close list last. Photo mode: the way out is the EXIT row; `photo-hints` has no Esc entry in the game and none is added | |
| **1.3 Drop order** | No System row is short enough to drop at either text size or at 720 (fit check: 0 overflows on 37 boards). Classes if one ever must: pause and Settings [Esc] (A), the focused control's verbs Adjust / Lowest-highest / Choose / Open list / Toggle (B), [Enter] Confirm (D), [Tab] Select (E); photo mode wraps its hints instead (the game's `photo-hints` is a wrapping paragraph) | photo mode wraps rather than drops: every hint stays |
| **2.1 Focus on System screens** | The start menu's bar everywhere: commands 3 x 20, 24 left; Settings rows 3 x 16 (19 Larger Text) 4 from the left edge; tabs 2 from the left edge; buttons 5 from the left edge, outline kept; open-list items; `close` hints 3 x 14, 10 left of the KeyCap, KeyCap outline `white`; lettering `white` + `glow-text-white`; the row's own control shows it (field / switch outline `cyan`, dragger 8 x 22 `cyan-bright`). Idle row labels `white-dim`. Selection never uses the bar: active tab `white` + 2 px `cyan` underline, current list value `white` + `check`, switches say On / Off. No hover look (pointer moves focus). Photo mode's selection drawn as focus | (a) While a list is open its row shows the open field but **no bar**: focus is in the list, and the rule allows one highlight at a time. (b) Photo mode's selection can rest on an unavailable row (`MoveSelection` does not skip it); the bar is drawn there (21c), question 5. (c) The switch's outline now means focus only, so its on / off state moved wholly to the knob's side, fill and tone and the word |
| **2.2, 2.3** | Not System: the knock-down card is a Lattice notice and is not focusable | |
| **3 Unavailable, refused, information** | Unavailable: 0.45, a 16 `lock` before the label (Frame limit, Discard, Apply video, photo rows, the three tabs during the preview), KeyCaps removed, no focus. Reason line: `lock` 16, 6 gap, text 500 count 16 `amber-text`, never dimmed, under the control (Frame limit: the game's VSync note) or at the start of the footer (Discard / Apply: "Video settings are up to date."). Failures the game reports ("Capture failed: …", the unreadable save): `warning` 16 `amber` + `amber-text` 500. Information ("All audio is muted. …"): `info` 16 `cyan` + `white`; photo "Capturing…" `clock` and "Saved …" `check` + `white` | (a) Photo mode's reason lines were NEW wording: **withdrawn** (the game has no string; question 4). (b) During the video preview the whole page (one disabled `ScrollView`, `SettingsPanel.cs:201`) is drawn at 0.45 without a lock on every row; the three disabled tabs each get their lock; the countdown line, with its own `clock` icon, is the reason |
| **4 Overflow** | Settings, Credits: vertical ScrollView with the restyled Scroller (8 hit area, tracker 3 `cyan-faint`, dragger 3 `cyan-dim` ≥ 40), shown only when needed; only the view's edges cut a line, with the track shown (13, 14, s720-07, s720-22); views open at the top. No text box clips (`overflow: hidden` removed from every text box on the boards; the Continue summary's `max-height: 40` removed, it wraps and grows). Single-line lettering is measured: fit check 0 overflows | the photo panel does not scroll: it grows (727 high, 883 with Larger Text); section 4.1 caps it under Interface scale |
| **5 Bark caption** | n/a (not a System element) | |
| **6 Anchor panel** | n/a; Interface scale does not apply to the workspace (section 4) | |
| **7 Drawn two ways** | No lettering in `cyan-dim` or `cyan-faint` (checked in `system.css`: those tones are only lines, tracks and fills); headings caption 14 `cyan`, quiet captions `grey`. Selected tab `white` + 2 px `cyan` underline. Button labels in capitals. Disabled 0.45 only. KeyCap glyph `white`, outline `white-dim`. Letter-spacing written as tracking x 100 / size (section 0). Hint rows over the scene: none on System screens | |
| **KIT.md to reconcile** | The boards follow the built menu on all eight points (glyph 14 `white`, 28 at Larger Text, the hint word, the focus bar, the 0.85 halo over the shade) | KIT.md was not edited (not this area's file) |
