# Shared rules for the five board families

24 November 2026. The rules that **apps, conversation, trade, benches and system** share, settled after the first
round's final check (`VERIFY-1.json`) found the same control drawn differently from family to family. A family SPEC
that disagrees with a rule here follows this file; where a rule changes what a board shows, the board is redrawn in the
family's next round (no board was changed for this file). `A` = `unity/AthenHill/Assets/AthenHill`.

Sources read: `ARCHITECTURE.md`, `design/KIT.md`, the five `SPEC.md` files and their `sheet-1.png` / `sheet-2.png`
(enlarged crops in `boards/rules-work/crops/`), the accepted start menu as built (`A/UI/StartupMenu.uss`,
`StartupMenu.uxml`, `menu/README.md`), `A/Resources/Interface/Ocular.uss`, `Anchor.uss`, `Kit.uss` (read only),
`evidence/match-reference/SHOT-v2.md` section 4, `anchor/APPS.md` section 11, `CONTENT-v2.md` W10, concepts 1 and 2.

Units: px at 1920 x 1080 for every screen-space family (Lattice overlays, Conversation, Stations, System); **panel
units** for the Anchor workspace (one unit is 0.87-1.10 px at 1080p, SHOT-v2 section 4). Where a value is given once
it holds in both. Token names are the kit's (`design/tokens.css`, `Tokens.uss`).

The three focus looks, in one line each:

| Where | Look |
| --- | --- |
| System screens | the start menu's: a 3 px `cyan-bright` bar beside the lettering, the lettering brightens to `white` with `glow-text-white` |
| The world and stations (conversation, counters, recipe window, Lattice Jack, loot, locker, bunk) | the conversation reply's: a 2.5 px `cyan-bright` bar, `Bracket` corners, a raised band, `white` lettering |
| The Anchor workspace | the Map and Journal drafts': the element's outline turns `white` at 2.5 |

---

## 1. Key hints

**Reason:** the accepted start menu already draws hints this way in the game, and at the Anchor's fixed 870 x 563
panel the same 16-unit word matches concept 1's footer (cap 0.0186 H against the concept's 0.0183 H; the label step
would be 0.0209 H).

### 1.1 One hint

| Part | Normal | Larger Text and `small-window` | Source |
| --- | --- | --- | --- |
| KeyCap box | 22 high, min 22 wide, 5 side padding, 1.5 line `white-dim`, radius 2, no fill | 28 high, min 28 wide (`--af-size-icon-l`) | `StartupMenu.uss:102-103, 125-126` |
| KeyCap glyph | caps face 600 at the **caption step 14**, `white`, centred; single letters in capitals, named keys in title case (`Tab`, `Enter`, `Esc`, `Shift`, `Backspace`), arrows as `↑ ↓ ← →`; **one key per cap** | 18 (14 x 1.25, whole px) | `StartupMenu.uss:54, 104, 126` |
| Cap to word | 8 (`--af-space-4`) | 8 | `StartupMenu.uss:102` |
| Word | text face **400** (Regular) at the **count size 16** (`--af-type-count-size`), sentence case as the game writes it ("Select", "Move stack", "Back / forward", "Return to East Gate"), single line, never cut | 20 | `StartupMenu.uss:55, 108, 129` |
| Word colour | `white-dim` on any backing (System shade, station frame, Anchor panel, a bench plate); **`white`** where the row stands over the scene with only a falloff behind it (conversation, loot, locker, bunk) | same | `StartupMenu.uss:108`; conversation SPEC 1.4 (`cv-hints`, measured 7.09:1 at the brightest pixel) |
| Halo | the lettering halo (`0 0 3px` halo colour) on cap glyph and word | same | `StartupMenu.uss:108` |
| Between hints | 24 (`--af-space-8`), measured from the end of one word to the next cap | 24 | `StartupMenu.uss:101` |
| Row height | 22 (the cap); a row that holds a focusable hint (`close`) is 32 so the focus shape has room | 28 / 40 | conversation SPEC 1.4 |

Several keys in one hint:

- **Alternatives** (either key does it): caps separated by `/` in the word's face and colour, 4 either side
  (`M / Esc Close`, `R / Middle mouse`). The apps boards' `[M][Esc] Close` gains the `/`.
- **Chords** (held together): `+` the same way (`Ctrl + click`). **Ranges**: `–` (`3 – 0 Hotbar`).
- **Pairs** (the two directions of one verb, `↑ ↓ Item`, `A E Side-step`): adjacent caps 4 apart, no sign. Never two
  keys in one cap (the apps boards' `[← →]` becomes `[←] [→]`).
- **Mouse input** in a hint row: the kit icon `mouse-left`, `mouse-right` or `mouse-wheel` at 20 (`white-dim`, the
  icon's 1.5 line) in place of a cap, then the word. Only the System Settings **KEYS reference** (a read-only list of
  bindings, system SPEC 3) spells mouse buttons out inside a cap (`Right mouse`), because there the input's name is the
  content.
- A pointer gesture without a key is written as the game writes it (`click · Move stack` becomes the `mouse-left`
  icon + "Move stack"; Shift / Ctrl before it as chord caps).

Not this: the KIT/`Kit.uss` KeyCap at the label step with a `white-dim` glyph (benches, `Anchor.uss:371-375`,
`Ocular.uss:246`), hint words in the caps face (trade caption 14, benches and `Anchor.uss:382-387` label 18), words at
18 units (apps), gaps of 3 / 12 (apps), 6 / 18 (trade), 4 / 16-18 (benches), 5 / 14 (`Anchor.uss`, `Ocular.uss`).
The Ocular HUD's play hints (`#key-hints`, `#interaction`) should follow the same rule; that is its owner's call.

### 1.2 Order and the way out

- Hints read in the order the game writes them (the footer and hint strings tools read stay as they are); **the way
  out is always last**. In a footer that runs to the right edge (the Anchor's, the counter's, the recipe window's) the
  way out is pushed to the right end, the others stand left of it (concepts 1 and 2 set `Esc Close` / `TAB Close` apart
  at the far right).
- **Where the way out sits.** On a framed screen (Settings, Credits, the counter, the recipe window, the Lattice Jack)
  the `close` Button is drawn as a hint at the right end of the frame's header, and the bottom hint row does not repeat
  it. On a frameless screen (pause, conversation, loot, locker, bunk, the bench's way-out plate) it is the last hint of
  the bottom row. The Anchor keeps both, as built: concept 1's close box at the top right and the Close hint at the
  footer's end (`Anchor.uss:156-207, 368`).

### 1.3 Which hints drop when the row is too short

A hint drops **whole** (caps and word together, never shortened, never cut); the rest keep their order. Reserve the
way out's width first, then drop by class, the lowest class first, and inside a class the rightmost first:

| Class | What | Examples | Drops |
| --- | --- | --- | --- |
| A | the way out | `Esc Close`, `Esc Resume`, `Esc Back`, `Esc Step back`, `L / Esc Close` | **never** |
| B | named verbs of what has focus | `Enter Open / search`, `Take one`, the pack's `Equip` / `Lock`, `Pan` and `Zoom` while the map sheet has focus | last |
| C | the screen's other keys that appear nowhere else on screen | `T Track` (Journal), `R Take all` where no button shows R, `K Pin` | third |
| D | generic activation, and keys already shown on a button's KeyCap on screen | `Enter Confirm`, `C You` and `T Tracked` (the map's buttons carry C and T) | second |
| E | navigation | `Tab Select`, `↑ ↓ Item`, `Ctrl ← → Application`, `Alt ← → Back / forward`, `Shift Faster` | first |

This is what the apps boards already did by accident (map-1 kept Pan, Zoom, Close; assistant-1 lost Back / forward),
now as a rule. In the Anchor, `LatticeShell.FitHints` today keeps the leading hints and drops trailing ones
(`APPS.md` 1, `AnchorInventoryLayout.FitCount`): either write each application's hints in class order or fit by class;
presentation only. The `modal-footer-right` text stays whole for tools.

---

## 2. Keyboard focus and selection

**Reason:** one look per kind of place lets the player read focus at once wherever they are, and each look is the
one the owner has already seen and accepted there (the built menu; the conversation, Map and Journal drafts he called
"Looks great").

Shared by all three: focus is always a **shape** (a bar, brackets or a heavier outline), never a colour change alone;
**selection** (the current item, the active tab, the chosen row) never uses the focus shape, so an element can show
both; disabled elements take no focus (rule 3); pressed lettering drops to 0.8 opacity for `press` 60 ms.

### 2.1 System screens: the start menu's look

Applies to: the start menu, pause, Settings (from the menu and from pause), Credits, the new-game and quit
confirmations, the photo-mode panel (its arrow-key selection is drawn as focus).

| Element | Focused | Built from |
| --- | --- | --- |
| Command (menu, pause: lettering with no frame) | bar **3 x 20** `cyan-bright`, 24 left of the lettering, top 12; lettering `grey` 0.7 to `white` 1.0 with `glow-text-white` (`0 0 6px rgba(207, 251, 255, 0.38)`) | `StartupMenu.uss:75-76, 84-85` |
| Row (Settings row, photo row, open-list item) | bar 3 wide, **cap height + 4** high (`round(0.655 x size) + 4`: 16 for 18 px lettering, 20 for 24, 26 for 34), 4 from the row's left edge inside its 12 padding, centred on the label; label `white-dim` to `white` + `glow-text-white`; the row's own control shows that it is the one the arrows move: field or switch outline `cyan-dim` to `cyan`, slider dragger 6 x 20 `white-dim` to 8 x 22 `cyan-bright` | menu bar; system SPEC 1 (control column) |
| Tab | the same bar, 2 from the tab's left edge (inside its 0 10 padding); label to `white` + glow | |
| Button (`CutFrame cuts="6 0 6 0"`, 1.5 `cyan-dim`) | the bar 5 from the left edge inside its 14 padding; label to `white` + glow; the outline stays | |
| `close` drawn as a hint (`[Esc] Resume`, `[Esc] Back`) | the bar 3 x 14, 10 left of the KeyCap; KeyCap outline `white-dim` to `white`; word to `white` + glow | |

Selection on System screens: the active tab is `white` with a 2 px `cyan` underline on the header rule; the current
value in an open list is `white` with the `check` icon 16; a switch shows On / Off in words. **Pointer:** a real pointer
movement over a focusable element moves keyboard focus to it (`StartupMenuArt`, menu README), so System screens have no
separate hover look and never two highlights at once. **Motion:** lettering colour `hover` 90 ms, bar opacity 140 ms;
Reduced Motion 0 (`StartupMenu.uss:115`).

Replaces in system SPEC 1: the `cyan-bright` cut outline round rows, the `Bracket` round tabs and the close hint, the
2.5 outline on buttons.

### 2.2 The world and stations: the conversation reply's look

Applies to: conversation replies and the `close` hint in the conversation, merchant counters, the recipe window, the
Lattice Jack, loot, the home locker, the bunk, and the Lattice HUD's own buttons shown with Left Alt (`#hud .oc-action`,
`hint-pause`; the Ocular owner's call). The bench overlay is not focusable (the bench's in-world focus ring is the
focus there); its three pointer targets use only the hover form.

| Element | Focused |
| --- | --- |
| Row and button (reply, ledger row, recipe-list row, Jack destination, bunk choice, Fabricate, Take, Store, Buy) | **bar 2.5 x 20** `cyan-bright` (`--af-line-focus`; 16 on rows under 30 high), centred on the label, in place of the row's idle mark where it has one (the reply diamond: bar at x 9), else 4 from the left edge (content starts at 12 or more); **`Bracket` length 8, line 1, `cyan`** on the border box; **band**: on a solid backing a flat `bg-raised` fill, over the scene the conversation band texture as the element's `background-image` (`backing-raised` 0.82 at the left, 0.6 at 62 %, 0 at the right); lettering `white` |
| Grid cell (loot, locker), tab (BUY / SELL / MAGAZINES), the `close` hint | no room for a bar, so the brackets carry it: **`Bracket` line 1.5 `cyan-bright`**, length 12 on cells, 6 on tabs and hints (the hint gets padding 0 8); fill `bg-raised`; lettering, count and KeyCap outline `white` |

Pointer hover (a weaker form, never moves keyboard focus): lettering `white`, the idle mark `cyan`, the band at 45 %
(`-unity-background-image-tint-color: rgba(255, 255, 255, 0.45)`, or the flat fill at 0.45 opacity), no bar, no
brackets; a hovered hint's KeyCap outline `cyan`. Pressed: lettering `cyan`, the bar 4 wide `cyan`. Motion:
`Bracket.PlayLock()` (`select` 140 ms), band `hover` 90 ms; Reduced Motion: at once (conversation SPEC 1.7).

Selection at stations: `CutFrame` outline **`cyan` 1.5** in the element's cut and fill `bg-raised`, lettering `white`;
**no bar** (benches SPEC 1.4's selected-row bar goes: the bar is focus). States that are not selection keep their own
mark (the Jack's linked row: `mint` 2 + `link` and `check`; pinned: `pin`).

Replaces: trade's `white` 2.5 outline with 12 px corner marks (trade SPEC 2), benches' `cyan-bright` 2.5 outline with
`glow-focus` (r1, r2, j2), the `cyan-bright` outline round the conversation's `close` hint (c12), trade's `cyan-bright`
selected cell line.

### 2.3 The Anchor workspace: the Map and Journal drafts' look

Applies to: everything inside the workspace (the bar, the close box, Inventory, Equipment, Implants, Stats, Craft,
Map, Journal, Diagnostics, Assistant), as `Anchor.uss` builds it today.

| State | Look | Built from |
| --- | --- | --- |
| Idle | the element's `CutFrame` (or border) at its own tone and weight (1-1.5, `cyan-faint` / `cyan-dim`) | |
| Hover | outline `cyan-dim` | `Anchor.uss:268-270` |
| **Focus** | outline **`white` at 2.5** (`--af-line-focus`), lettering `white`; the map sheet's `Bracket` 16 goes from 1.5 `cyan` to 2.5 `white`; text fields `cyan-dim` 1.5 to `white` 2.5 with the caret; links: `cyan-bright` text and a `white` 2.5 outline round the link button | `Anchor.uss:192-196, 274-276`; apps SPEC 0.4, 1.4, 3.4; journal-2, map-2 |
| Selected / active | outline `cyan` 1.5, fill `cyan-faint`, the icon `cyan-bright`, the label `white` with `af-glow-white` (the bar's active entry, the active Journal tab, the selected journal row and map place) | `Anchor.uss:271-273, 284-301`; APPS 1 |
| Focused and selected | `white` 2.5 over the `cyan-faint` fill | |

Motion: none in the workspace (`Anchor.uss` has no transitions; the rig owns the unfold and the switch pulse).

---

## 3. Refused and unavailable actions, disabled buttons

**Reason:** a player must always be able to tell why something cannot be done, and dimming alone fails on bright
frames and for colour-blind players (VERIFY-1: trade's locker Take buttons differ only by opacity).

- **Unavailable** (a state or setting stands in the way; the control is disabled):
  - the whole control at **`--af-alpha-disabled` 0.45**, and
  - its leading icon replaced by **`lock`** in the same place and size (a control with no icon gets a 16 `lock`
    before its label; an Anchor bar entry, whose icon is its name, keeps it and gets a 14 `lock` at its top right
    corner), unless the state has its own icon (`pin` on Journal's "Tracking this mission"), and
  - **its KeyCap removed**, and its hint in the footer dropped (a key that does nothing is not offered), and
  - no focus and no hover look (`SetEnabled(false)`); after a refusal, focus returns to the row or item, as
    `MerchantPanel` already does.
- **The reason**, when the game holds one: one line **directly under the control** (under a row of buttons, aligned
  with the first; for footer buttons such as Apply / Discard, at the start of the footer status line): `AshfallIcon`
  16 (`lock` for unavailable, `warning` for refused), 6 gap, the game's sentence in the text face 500 at the
  **count size 16** (20 Larger Text), icon and text both **`amber-text`**, wrapping, never dimmed (the 0.45 applies to
  the control only). Same numbers in units in the Anchor. Sources are the game's own strings
  (`MerchantPanel.FriendlyReason`, `CraftingText.Reason`, `SettingsPanel` status, `GameSession` notices). **Where the
  game has no reason string, none is written**: the disabled look carries it, and the missing string is a question for
  the owner (the locker's Take 1 / Take stack today).
- **Refused at the moment** (the player pressed it and the game said no: a notice plus `CitySoundCue.Unavailable`):
  the notice shows `warning` 16 `amber` + the text in `amber-text` in the screen's notice line (`modal-notice` with
  class `refused` in conversation; the Anchor's notice band), and the control's outline turns `amber` for `press`
  60 ms (the same under Reduced Motion: it is a colour, not a movement).
- **Information** notices are `info` 16 `cyan` + the text `white`; the icon, not the colour, says which kind it is.
- Over a limit (pack weight, carry, slots): the figure in `amber-text` **and** the word `OVER`, never red (Anchor W11,
  trade SPEC 2 agree).
- Exception kept: the start menu's Continue before the save is ready is 0.45 alone (`StartupMenu.uss:73`); it lasts a
  moment and is accepted.

Replaces: trade's caption-14 reason; benches' body-18 reason with an 18 px icon; Journal's 70 % Track button (45 %);
trade's dashed disabled chips (`CutFrame` has no dash; the chips get the 0.45 and the `lock`).

Measured (board alphas, worst of black and the brightest sunlit paving under the backing, `rules-work/contrast.py`):
`white` at 0.45 drops to 3.6-4.0:1 on `bg-panel` / `bg-panel-deep`, which is why the reason line is never dimmed.

---

## 4. Overflow

**Reason:** VERIFY-1 found columns cut through a line with no sign there was more (apps assistant-5, map-4; trade
counter-mira-larger-text).

- Every box whose content can be taller than the box (lists, a card's facts, a side column, an answer, the page) is a
  vertical **`ScrollView`**. No text sits in a box with `overflow: hidden`. Nothing scrolls sideways
  (`horizontal-scroller-visibility: hidden`); text wraps.
- **The scroll track** (the ScrollView's vertical `Scroller`, restyled): the `Scroller` 8 wide as the hit area and
  transparent; arrow buttons hidden (`.unity-repeat-button { display: none; }`); the tracker **3 wide `cyan-faint`** at
  the Scroller's right edge (`left: 5px; width: 3px`); the dragger **3 wide `cyan-dim`, at least 40 long**, `cyan`
  while hovered or dragged. Shown whenever the content is taller than the viewport
  (`vertical-scroller-visibility: auto`); the content keeps 11 of right padding so the track never covers text. The
  same numbers in units in the Anchor (today `Anchor.uss:1575-1600` draws a 5-unit thumb with no track: change it).
- **What may be cut:** only a scrolled viewport's top and bottom edge may cut a line, and only while its track is
  shown. On opening, and after a selection or page change, the viewport is at the top. Keyboard focus inside is kept in
  view (`UiNavigation.KeepFocusVisible`, `ScrollView.ScrollTo`).
- **A box that does not scroll never clips:** it grows, or its flexible parts give way first (the card's picture box
  shrinks to its minimum, 112 at the counter), then the text part scrolls; at Larger Text a layout may stack or wrap
  (the map's two buttons, the counter footer).
- **Single-line lettering** has a measured or fixed width at least as wide as the longest real string at both text
  sizes; `.af-clip` (ellipsis) only on an input's own text (search, address, question fields); where a real string
  cannot fit at Larger Text, it wraps (`.af-wrap`, at most two lines) and its row grows. A notice line is never cut with
  an ellipsis (today `Anchor.uss:136-153`, see section 7).

---

## 5. The bark caption: one element, two looks

**Reason:** the same `#bark-caption` shows in play (the Lattice, no plates) and at the Steady Hands and armour
benches (a station plate), so it is one tree whose look follows `.assembly-open` (conversation SPEC 2.2; benches cite
this section for "Brann's captions").

**Tree** (`A/UI/CityHUD.uxml`, names `bark-caption`, `bark-speaker`, `bark-text` kept: `OcularHudTests.cs`,
`check_linn_voice_native.py`, `check_showcase_npc_life.py`):

```
#bark-caption
  bark-falloff   plain image (stretched texture), first child, absolute
  bark-plate     CutFrame, absolute, display none outside .assembly-open
  bark-head      row: AshfallIcon "back" (class bark-chevron), #bark-speaker, AshfallIcon "forward" (bark-chevron)
  #bark-text
```

**Code** (`A/Scripts/Npc/BarkCaptionView.cs`): `Show(who, text, side)`; side -1 / 0 / +1 shows the left chevron, none,
or the right one (`BarkDirector` passes the speaker's side: viewport x, or the bearing's sign behind the camera). Once
per `Show`, measure the line in the size the current look uses (20 in play, 18 at the bench; 25 / 23 with Larger
Text): `MeasureTextSize(text, 760, AtMost, 0, Undefined)` gives `w`; set `bark-falloff` left and right to
`(760 - w) / 2 - 200` (negative reaches past the strip) and `bark-plate` width to `min(w + 64, 760)`, centred. `Bind`'s
fallback builder creates the same children.

| | In play (`Ocular.uss`, Ocular HUD owner) | At a bench (`.assembly-open`, `A/Data/Assembly/AssemblyHud.uss`, benches owner) |
| --- | --- | --- |
| Place | `left: 50%; width: 760px; margin-left: -380px; bottom: 214px` (`Ocular.uss:345`), above the prompt | `.assembly-open #bark-caption { bottom: auto; top: 68px; }` **verbatim** (`AssemblyHud.uss:9`, `AssemblyBenchTests.cs:369-376`); the strip 760 wide in the rectangle (580, 68, 760, 84); Larger Text (580, 68, 760, 92) |
| Backing | `bark-falloff`: 200 beyond the line each side, top -52, bottom -46, elliptical, `--af-color-halo`; board alpha by day 0.72 at the centre, 0.70 at 50 % radius, 0.60 at 72 %, 0 at the edge; at 20:30 0.46, 0.45, 0.38, 0; day / night factor from the HUD's corner falloff source; texture authored for linear blending. `bark-plate` hidden | `bark-plate`: `CutFrame cut="8" line-weight="1" tone="amber-dim/0.7" fill="bg-panel"`, as wide as the line + 32 each side (at most 760), centred on x 960, padding top 8 (6 Larger Text), 59 high for one line. `bark-falloff` and both chevrons `display: none` |
| Speaker | caption 14 caps 500, tracking 1.5 px (USS `letter-spacing: 10.7px`), `amber-text`, the halo; name upper-cased in code; head row 18 high (23 Larger Text) | the same size, tracking and tone, with `af-glow-amber` instead of the halo |
| Chevron | `back` / `forward` 16 (20 Larger Text) `amber-text`, margin 0 6, only on the side the speaker is off screen | hidden |
| Line | `bark-text`: margin-top 2, width 760, centred, at most two lines, text face 500 at the **title size 20** (25 Larger Text, 24 `small-window`), `white`, the halo | text face 500 at the **body size 18** (23 Larger Text), `white` with `af-glow-white`, wraps at 720, margin-top 3 |
| In / out | `notice-in` 200 ms fade (Reduced Motion 120 ms); out `panel-fold` 160 ms (100 ms); the chevron switches sides without movement; no UI sound | the same |

**Specificity:** `Ocular.uss` writes the in-play rules as `#hud.ocular #bark-caption …` (two ids). A bench rule must
carry the same prefix to win: `.assembly-open #hud.ocular #bark-caption .bark-plate { display: flex; }`,
`.assembly-open #hud.ocular #bark-caption .bark-falloff, .assembly-open #hud.ocular #bark-caption .bark-chevron
{ display: none; }`, and the `bark-text` size, as `Ocular.uss:350` already does for the position.

Line to add to benches SPEC 2.4, row "Brann's captions" (outside this task's files): "One element with two looks,
`boards/RULES.md` section 5: in play it has the falloff and chevrons and no plate; under `.assembly-open` the plate
shows and the falloff and chevrons are hidden."

---

## 6. The Anchor workspace's panel

**Reason:** builders of the rig, the shell and every application must lay out on the same fixed panel, which is
`SHOT-v2.md` section 4 (PANEL) and `anchor/APPS.md` section 11 as built in `Anchor.uss`; the first-round apps boards
were drawn on the earlier 870 x 659 and must be re-laid on this one.

| | Value | Source |
| --- | --- | --- |
| Logical size | **870 x 563 units**, aspect 1.5442, fixed (`AnchorTuning.panelWidth` 870; `AnchorSurface.PanelSize()` fallback (870, 563)) | SHOT-v2 4 |
| Render texture | 1292 x 837 at 1920 x 1080, 861 x 558 at 1280 x 720 (supersample 1.5) | SHOT-v2 4 |
| Units to px | 1080p: vertical 0.874 (far top-left) to 1.007 (bottom-right), horizontal 0.871 to 1.096; 720p: two thirds of that | SHOT-v2 4 |
| **Beam cut** | the bottom-left triangle **244 units along the bottom** (u 0.28) and **34 units up the left edge** (y 529 to 563); `beamCut` (0.28, 0.06). Nothing the player reads goes under it; anything along the bottom starts right of u 0.30 (261 units) | SHOT-v2 4 |
| **Smallest lettering** | **14 units** (the caption step) anywhere on the panel: 12.2 px at the far top-left at 1080p (13.1 centre, 14.1 bottom-right), 8.2-9.4 px at 720p. 13 units would be 11.4 px: nothing under 14 units | SHOT-v2 4 |
| Interface scale | does not apply to the workspace; Larger Text does (`af-larger-text` / `lattice-large-text` on `#anchor-host`) | system SPEC 4 |

The bands (units; x from the panel's left edge, y from its top):

| Band | Normal text | Larger Text | `Anchor.uss` |
| --- | --- | --- | --- |
| Header (plate, telemetry, close box) | y 5-35 | y 5-41 | `:60-73`, `:3255-3258` |
| Application bar | y 41-97, x 2.5 %-97.5 % (21.75-848.25) | y 44-106 | `:210-219`, `:3267-3271` |
| Notice line | y 98-113 | y 108-127 | `:136-141`, `:3272-3276` |
| **Application body** | **x 17-853, y 114-521** (836 x 407) | **x 17-853, y 128-517** (836 x 389) | padding 114 / 17 / 42 / 17 (`:20-22`); 128 / 17 / 46 / 17 (`:3250-3254`) |
| Footer (credits, carry, hints, Close) | y 526-559, x 35.6 %-99 % (310-861) | y 521-559 | `:315-324`, `:3277-3280` |

- The body's bottom (521, or 517) is above the cut's top (529), so at this size **no body column is shortened by the
  cut**: left columns run to the body's bottom. (The first-round boards' rule "every left column ends at y 586" belonged
  to the old 0.352 x 0.112 cut on the 659-unit panel and is withdrawn.)
- Re-laying the apps boards: body height 469 becomes 407 at normal text (-13 %), 427 becomes 389 with Larger Text.
  Fractions of the width hold; fractions of the height measured on 659 multiply by 563 / 659 = 0.854 or are re-fitted.
  Where a column no longer fits, rule 4 applies (it scrolls with the track).
- The comment at `Anchor.uss:3246-3249` ("Header 6-48, bar 52-128, … sections from 152") is stale; the rules below it
  are the values above.

---

## 7. Other things drawn two ways

| Thing | Rule | Reason |
| --- | --- | --- |
| Lettering in `cyan-dim` or `cyan-faint` (benches group headings and kicker, apps map group captions) | never: they are line and fill tones. Section headings are caption 14 caps `cyan`; kickers and quiet captions `grey` | `cyan-dim` reaches only 3.39:1 on `bg-panel-deep` and 2.72:1 on `bg-panel` (`rules-work/contrast.py`) |
| Selected tab in screen space (counter, Settings) | label `white` + a 2 px `cyan` underline at the label's foot; not `cyan-bright` with a glow (trade) | System and the menu's colours; selection must not look like the cyan glow focus used elsewhere |
| Selected tab in the Anchor (Journal MISSIONS / WARD NOTES) | the Anchor's selected look (rule 2.3) | it is the same control as the bar's active entry |
| Button label case | System screens in capitals (written by code; UXML literals stay, `GateNamesTests`); stations and the Anchor exactly as the game writes them ("Buy one · 4 cr", "Pin recipe · K", "Fabricate"), because tests and native checks read those texts | the menu's capitals; the station strings are pinned |
| Bar labels in the Anchor (apps boards 15 units) | caption step 14, as built | `Anchor.uss:287-298`; 15 is off the type scale |
| Disabled opacity (Journal Track 70 %, the rest 45 %) | 0.45 everywhere (`--af-alpha-disabled`) | one token |
| KeyCap glyph colour (benches `white-dim`) | `white`, outline `white-dim` | the menu |
| Letter-spacing in USS | write `tracking px x 100 / font size` (UI Toolkit applies em/100): 1.5 px at 14 = `10.7px`, 2 px at 24 = `8.3px`. The menu's accepted `8px` and `28px` stay as built | KIT pitfalls; menu README |
| Notice line in the Anchor (one line with an ellipsis, `amber-text` for every notice) | icon + tone pair from rule 3 (info `cyan` / `white`; refusal `warning` `amber` / `amber-text`); no ellipsis: measure the longest notice the personal applications can raise, and if one passes 836 units at 14 the band takes a second line and the body moves down by it | rule 3 and rule 4; the band today is 15 units high for a 16.8-unit caption line box (not checked in a frame) |
| Hint rows over the scene (trade locker and loot rows, conversation) | a falloff texture behind the row reaching at least 24 beyond it, words `white`; judged at 4.5:1 or better against the brightest pixel under the word on a 13:00 and a 20:30 frame | the locker's caption-14 `white-dim` hints over the locker door and crates (VERIFY-1) |

---

## KIT.md to reconcile (the built start menu wins; KIT.md was not edited)

1. **KeyCap glyph size.** KIT.md and `Kit.uss:43` (`.af-keycap`): the label step 18. The menu: the **caption step 14**
   in the caps 600 face (`StartupMenu.uss:54, 104`); 18 only at the larger size (`:126`).
2. **KeyCap glyph colour.** KIT/`Kit.uss:43`: `white-dim` for both glyph and outline. The menu: glyph **`white`**,
   outline `white-dim` (`StartupMenu.uss:103-104`).
3. **KeyCap at Larger Text.** KIT: "at least 22 px high (it grows with Larger Text)", no value. The menu: **28 x 28**
   (`--af-size-icon-l`, `StartupMenu.uss:126`). Suggest a token `size.keycap-height-larger` 28.
4. **Hint word.** KIT has no class for it, and its count step's face is the Num face (`.af-count`). The menu: the
   count size 16 in the **Text Regular (400)** face, `white-dim`, 8 after the cap, 24 between hints
   (`StartupMenu.uss:55, 101-102, 108`). Suggest `.af-hint` (size count, face text-400, `white-dim`, halo).
5. **Focus marker.** KIT has no focus element or class. The menu: a 3 px `cyan-bright` bar, cap height + 4 high, 24
   left of the lettering, opacity 0 to 1 over 140 ms, with the label going to `white` + `glow-text-white`
   (`StartupMenu.uss:76, 84-85, 115`).
6. **Text halo alpha.** KIT/`Kit.uss` write the halo at the linear-light 0.967; the menu, accepted in the game, at
   **0.85** (`StartupMenu.uss:60, 75, 108`) over its own shade. KIT should record where each applies (0.85 on screens
   with their own shade; 0.967 over the scene), not change the HUD.
7. **Menu tracking tokens.** The menu proposes `--af-type-menu-caps-tracking` 2 px and `-wide` 4 px
   (`StartupMenu.uss:42-43`, written as `8px` / `28px` em/100); they are not in `tokens.json` or KIT.
8. **Font reference.** The menu sets faces with `-unity-font: url("…ttf")` and `-unity-font-definition: initial`
   (`StartupMenu.uss:52-55`), seen working in a build; KIT's lettering classes use
   `-unity-font-definition: var(--af-type-*-font)`, not yet seen in a build.

Also missing from KIT (not disagreements): the scroll track of rule 4; the station focus look (bar + brackets + band)
of rule 2.2; System frames without corner marks (system SPEC 1 asks for it).

---

## Not checked

- Nothing was built or run in Unity. Whether the Scroller's tracker and dragger take `left` and `width` as written,
  `MeasureTextSize` in the bench's 18 px size, the bracket's 1 px line over a busy scene, the focus bar inside rows
  and buttons, and the stretched band texture's 45 % tint were not seen in a frame.
- No board was redrawn to these rules, so no picture shows them together; the families' next round has to draw them
  and check the hint drop order on each footer at both text sizes and at 1280 x 720.
- Contrast numbers here are board (sRGB) alphas over one bright sand pixel (255, 211, 145) and over black; not the
  game's linear blending, not a 13:00 or 20:30 native frame.
- Concept 1's footer spacing (24 between hints, the way out set apart) was judged by eye; only its cap heights come
  from `CONTENT-v2.md` W10.
- The Anchor notice band's height against a 14-unit caption line box (15 against 16.8), and the longest notice an
  application can raise, were not measured.
- The scroll crops in `rules-work/crops/scroll.png` were too small to compare the families' tracks by eye; their values
  come from the SPEC and CSS files.
