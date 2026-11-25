# Benches and machines: target boards and specification

Area: benches. First round 24 November 2026; **second round the same night** (`CHANGES-2.md` lists every finding of
`REVIEW-1.json` and `VERIFY-1.json` and what became of it); **third round** after two independent checks of the second
(`CHANGES-3.md`: the bench caption plate is measured from the rendered line, the pack-it-in hint is drawn cap first).
Three screens: the **recipe window** at a workbench
(`CityState.Fabricator`), the **hand-assembly bench overlay** (`CityState.Assembly`, Brann's Steady Hands bench and
Torr's two armour benches) and the **Lattice Jack sector overlay** (`CityState.Grid`). They are Stations
(ARCHITECTURE section 1): drawn on the screen as the station's own display, in the shared language of concepts 1 and 2,
without the Anchor frame. Nothing here changes a state, a key, a transaction or a name that tests and tools look up;
only presentation changes.

`A` = `unity/AthenHill/Assets/AthenHill`. Line numbers were re-read in this worktree at about 23:00 on 24 Nov 2026.
`CityHud.cs` and `UI/CityHUD.uxml` are being edited by the Ocular HUD team: **cite them by method or element name**; the
line given beside a name is that snapshot's and will drift.

## Shared rules applied

The family follows [`boards/RULES.md`](../RULES.md) (binding over this file where they differ):

| RULES.md | Applied here |
| --- | --- |
| 1.1 One hint | Every key hint: `KeyCap` 22 high (28 Larger Text), line 1.5 `white-dim`, glyph `white` caps 600 at the caption step 14 (18); 8 to the word; the word in the text face 400 at the count size 16 (20), sentence case, `white-dim` on the station frame and the bench plates; 24 between hints; arrows as `↑ ↓ ← →`, one key per cap; pairs (`[A] [E] Side-step`, `[↑] [↓] Schematic`) 4 apart; alternatives with `/`, chords with `+`; mouse input as the kit's `mouse-left` / `mouse-right` / `mouse-wheel` icon at 20 (25). **The cap comes first, always**: the game's "Hold Backspace · Pack it in" (`AssemblyHud.cs:79`) is drawn `[Backspace] Hold · Pack it in` (the game's words in its order, its own `·`; the Label keeps its text), as system draws "Hold Alt for the cursor" as `[Alt] Hold for the cursor`; no hint in this family puts a word before its cap. `benches.css` `.keycap`, `.hint-word`, `.hint-sep`; `kit.py` `hint`, `hints_row` |
| 1.2 Order and the way out | The recipe window and the Jack are framed: `close` is drawn as `[Esc] Close` at the right end of the header and the footer row does not repeat it. The bench's way-out plate is frameless in this sense: `[Esc] Step back` is the last hint of its row. Footer hints read in the order the game writes them (`CityHud.cs` `Refresh`, footer strings) |
| 1.3 Dropping hints | No footer here runs short at either text size or at 1280 x 720 (checked on r1, r7, r9, r11, a2, a9, j2, j4): nothing drops. If a future string makes one too long, drop by class (E navigation first; `[Esc]` never) |
| 2.2 Focus at stations | Rows and buttons: bar 2.5 x 20 `cyan-bright` (in place of the Jack row's waypoint mark; else 4-6 from the left edge), `Bracket` length 8 line 1 `cyan` (3 px outside where the element draws its own outline, so it shows), band `bg-raised`, lettering `white`. The `close` hint: `Bracket` 1.5 `cyan-bright` length 6, padding 0 8, fill `bg-raised`, KeyCap outline and word `white`. Selection (list row, the slot card of the schematic shown): `CutFrame` outline `cyan` 1.5 + `bg-raised`, lettering `white`, **no bar**. The Jack's linked row keeps its own mark (`mint` 2, `link` + `check`) |
| 2.2 The bench overlay | Not focusable (the in-world focus ring is the focus); its three pointer targets (pin, bit button, pack it in) use only the hover form: lettering `white`, KeyCap outline `cyan` |
| 3 Refused and unavailable | Disabled actions: 0.45, leading icon replaced by `lock` (a 16 `lock` before a label with none), no focus, no hint. The reason line (`fab-reason`) directly under the action row: icon 16 (20), 6, the text face 500 at the count size 16 (20); refused (`blocked`) `warning` + `amber-text`; unavailable (schematic unknown) `lock` + `amber-text`; guidance `info` `cyan` + `white`; fitted `check` `mint` + `white`; the notice (`modal-notice`) `info` `cyan` + `white` |
| 4 Overflow | `fab-recipe-list`, `fab-detail` and `fab-pistol` are vertical ScrollViews: track 3 `cyan-faint`, dragger 3 `cyan-dim` at least 40, shown only while the content is taller, content keeps 14 of right padding. Drawn on r11 (detail and weapon columns scroll at Larger Text) |
| 5 The bark caption | At the bench `#bark-caption` has the plate look: speaker caption 14 caps 500, tracking 1.5 px (`letter-spacing: 10.7px`), `amber-text` + `af-glow-amber`; the line in the text face 500 at the body size 18 (23), `white` + `af-glow-white`, wrapping at 720, margin-top 3; plate `CutFrame cut 8, line 1, amber-dim/0.7, bg-panel`, **`min(w + 64, 760)` wide where `w` is the line as rendered** (RULES.md 5 adds the measure to `BarkCaptionView.Show`, today `Show(string who, string text)` at `A/Scripts/Npc/BarkCaptionView.cs:36` with no measure: `MeasureTextSize(text, 760, AtMost, 0, Undefined)` once per `Show`, in the bench size 18 / 23), centred on x 960, padding top 8 (6). On the boards `tools/check.js` (`barkPlates`) does that measure in the page and draws the plate; `tools/platecheck.json` records it: a1 353 for a 289 px line, a2 401 for 337, a3 477 for 413 (the same as conversation b04's plate for the same line), a6 319 for 255, a9 495 for 431 at Larger Text; every plate 59 high (66 Larger Text). Never sized from a character count |
| 7 Lettering | Group headings `cyan` (were `cyan-dim`), the kicker `grey`; KeyCap glyph `white`; disabled 0.45; button labels exactly as the game writes them |

## Files

| What | Path (all under `art/ashfall_interface_20261124/boards/benches/`) |
| --- | --- |
| Boards (HTML, 1920 x 1080) | `r1-…r11-` recipe window, `a1-…a9-` bench overlay, `j1-…j4-` Lattice Jack (`*.html`) |
| Renders | `png/<board>.png`; 1280 x 720 checks and 300 % crops in `png/720/` |
| Contact sheets | `sheet-1.png` (r1-r11, a1), `sheet-2.png` (a2-a9, j1-j4), 3792 x 3012, 8-bit |
| Area stylesheet | `benches.css` (imports `../../design/tokens.css`) |
| Generator and tools | `tools/build_boards.py` (every board from the data), `tools/kit.py` (stand-ins for the kit elements), `tools/render.py` (render, check, 720, sheets), `tools/check.js` (the caption plate's measure, the ScrollView stand-in and the fit check), `tools/backdrops.py`, `tools/measure.py`, `tools/r3_crops.py` (round 3's enlarged crops, `work/r3/`), `tools/data.json`, `tools/bench_data.json`, `tools/fitcheck.json`, `tools/platecheck.json` |
| Backdrops | `backdrops/*.png`: real native frames with the **old** interface blurred out (`tools/backdrops.json`) |
| Round 2 and 3 records | `CHANGES-2.md`, `CHANGES-3.md` |

Rebuild: `python3 -I tools/build_boards.py; python3 -I tools/render.py all`.

### Boards

| Board | State shown |
| --- | --- |
| r1-recipe-ready | Salvage workbench, Gyro-Braced Grip ready, the home locker feeding one input, **Fabricate focused** |
| r2-recipe-short | Field Arm Guards lacks parts: Fabricate unavailable, the refusal reason; **keyboard focus on the list row** |
| r3-recipe-working | Timed craft running (55 %, 5 s left): the actions **held** (disabled, still shown), **Cancel focused**, the notice |
| r4-recipe-sealed | **Sealed schematic** (Side Pouch Pair, Locked), its reason, and the magazine that holds it |
| r5-recipe-pinned-byhand | Torr's Armour bench, Field Vest **pinned**, plain Lock / Unlock at each row's end, **Build by hand** focused |
| r6-recipe-longest | Longest strings: six inputs, two skill requirements, 12/30 counts, the longest condition; refused by skill; **Pin instead focused** |
| r7-recipe-larger-text | r1 at **Larger Text** |
| r8-recipe-pinned-tags | **New.** Lattice-Focused Barrel pinned: a tag input's **named lock buttons** ("Unlock Cracked Optic Lens", "Lock Optic Visor Lens") on their own row, **one focused**; a "worse" stat (Fire interval) beside three better ones |
| r9-recipe-pinned-tags-larger | **New.** r8 at Larger Text |
| r10-recipe-on-bench | **New.** The job left on the bench: "On the bench" tag, "All parts are on the bench.", **Back to the bench focused**, its reason |
| r11-recipe-longest-larger | **New.** r6 at Larger Text: the detail and weapon columns scroll (tracks shown) |
| a1-bench-first-use | Brann's bench, first sitting: the legend with the input words kept, Brann's tutor prompt (cyan), instruction, caption |
| a2-bench-step | A strike step with one of two taps done; the gauge **under** the green: the cue's plain look |
| a3-bench-fault | A fault on the seized screw: Brann's line; the action line in its **recovery** state (`modify`) |
| a4-bench-target | The ring round a part too small to find (housing pin) |
| a5-bench-bit | Wrong bit: the action line in its **refused** state (`warning`) and the bit button |
| a6-vest-fault | Torr's vest job, a strike past the green: red cue, gauge over the band, Torr's line |
| a7-repair-abandon | Torr's repair bench, pack it in **held** (60 %): fill under the lettering, KeyCap white |
| a8-bench-waiting | The job waiting for a part: the Lattice notice after the bench closes |
| a9-bench-larger-text | a2 at Larger Text, the second rectangle table with the bottom band raised (8 px above the screen's edge) |
| j1-jack-opening | Opening (1.25 s): progress, tunnel, side arcs part lit; **focus on Close** (the default) |
| j2-jack-choose | The relay's sector choice, keyboard focus on the second destination |
| j3-jack-linked | Link established (Crosswind Reach) at dusk: the row is **linked and focused** (both looks), the notice |
| j4-jack-larger-text | j2 at Larger Text |

### Save state shown

r1-r4, r7 and r10 show one save: Steady Hands done, the Stabilised Pistol Grip fitted at Fine; Mark II schematics from
the foreman's control core; the home leased with its locker feeding the bench (`CraftingSession.cs:48`); the scrap
pistol at condition 84 / 100. r5 is the same save at Torr's bench with the Field Vest known and pinned. r8 and r9 are the
same save with the Lattice-Focused Barrel pinned instead, one Cracked Optic Lens locked and one Optic Visor Lens carried.
r10 is the same save with a Wound Copper Coil job left on the bench (stepped back with Esc). r6 and r11 are a later save
(Field Supply magazines bought, the pistol worn to 28 / 62 with three mods). Every string is quoted from the game; row
states, counts and the progress are the values the code would show for that save (not read from a real save file).

---

## 1. The recipe window (`CityState.Fabricator`)

### 1.1 State, opening and closing (unchanged)

- E at a `CraftingStationMarker` (`A/Scripts/Crafting/CraftingStationMarker.cs:17-23`) opens the hands-on bench when a
  job is due or open (`AssemblyHost.cs:148-160`, `133-144`), else `GameSession.OpenFabricator` (`GameSession.cs:769`).
  A dialogue `fabricator` choice does the same. `Open(CityState)` refuses Fabricator.
- `Close()` (`GameSession.cs:788`) by Esc or `close`. Leaving the state cancels a timed craft with nothing used
  (`CraftingSession.cs:62-66,78`); being hit cancels it (`:67`). Build by hand leaves for the bench
  (`FabricatorPanel.cs:175`). The world keeps running (`SetState`, `GameSession.cs:806`).

### 1.2 Source files and names that keep their names

| File | Where | What changes |
| --- | --- | --- |
| `A/UI/CityHUD.uxml` | elements `modal-heading` (with `close`; :155 on 24 Nov), `fabricator-panel` (:162-196: `fab-recipes`, `fab-detail`, `fab-actions` :173, `fab-progress` :178, `fab-reason` :187, `fab-pistol` :189, `fabricator-stat` :190), `modal-notice` (:316), `modal-footer` (:317) | Restructure for the layout below; **move `fabricator-remove` into `fab-pistol` before `fab-slots`** (tab order unchanged: list, `fab-pin`, the `fab-lock-*` buttons, `fabricator-build`, `fabricator-craft`, `fabricator-fit`, `fabricator-remove`, `fabricator-overhaul`, `fab-slot-*`; `GameplayV2FixesTests.cs:85` asserts pin, craft, fit, remove, overhaul after the
list for an unpinned recipe, where no lock buttons exist). `fab-detail` and `fab-pistol` become ScrollViews (or hold one) |
| `A/Scripts/Crafting/FabricatorPanel.cs` | `FabricatorPanel()` 44-68, `Build` 69-100, `BuildSlots` 101-114, `Refresh` 230-343 | Builds: row icon per state (pack icon for "×N"), item picture beside `fab-description`, picture and segments per input row, the weapon heading's children, item pictures in slot cards, the lock buttons' row, a reason class `unknown` (`!knownRecipe`). Texts and enabling are untouched |
| `A/Scripts/CityHud.cs` | `Refresh`: `close` text (:380), footer strings (:381-382, :388), the station title (:387) | `close` gets two children (KeyCap "Esc", Label "Close") and its own text drawn transparent; the footer's key line drawn as hints (the `modal-footer-right` text stays whole for tools) |
| `A/Resources/Interface/Station.uss` (new, ARCHITECTURE 5) | | Replaces the `.fab-*` rules in `A/UI/CityHUD.uss` and `A/UI/LatticeTerminal.uss` |

**`fabricator-stat` keeps the whole upper-case string** that `FabricatorPanel.cs:263` writes ("SCRAP PISTOL ·
CONDITION 65 / 100 · …"), because `WeaponConditionTests.cs:226` asserts `root.Q<Label>("fabricator-stat").text` contains
"CONDITION 65 / 100". It stays in the tree with `display: none`; three new children of `fab-pistol` carry the split, built
in `Refresh` from the same pieces (`loadout.WeaponName`, `CraftingText.Condition`): `fab-weapon-name`, `fab-condition`
(+ `fab-condition-meter`, a `LineMeter`) and `fab-condition-tags` (one tag per part after " · ").

Names kept (tests and tools: `HudPanelsTests.cs:37-86`, `TimedCraftingTests.cs:155-191`, `GameplayV2FixesTests.cs:65-108`,
`WeaponConditionTests.cs:226`, `check_crafting_flow_native.py`, `check_rifle_quest.py`, `check_freight_native.py` (reads
`fab-pin`'s text, :658), `check_steady_hands_bench.py`, `check_field_supply_native.py`): `fabricator-panel, fab-recipe-list,
fab-recipe-<recipeId>, fab-recipe-name, fab-recipe-state, fab-group, fabricator-recipe, fab-pin, fab-description,
fabricator-ingredients, fab-input, fab-input-copy, fab-input-name, fab-input-count, fab-input-locks, fab-lock-<i>-<itemId>,
fabricator-build, fabricator-craft, fabricator-fit, fabricator-remove, fabricator-overhaul, fab-progress, fab-progress-fill,
fab-progress-label, fabricator-cancel, fab-reason, fabricator-stat, fab-slots, fab-slot-<slot>, fab-stats, close,
modal-title, modal-subtitle, modal-notice, modal-footer-right`; classes `fab-recipe, locked, ready, selected, fitted,
working, short, have-short, have-ok, fab-stat-row, fab-stat-header, fab-stat-name, fab-stat-cell, fab-stat-now,
fab-stat-preview, fab-stat-delta, better, worse, blocked, fitted, recipe-pin`. New names: `fab-art`, `fab-input-art`,
`fab-input-segments`, `fab-weapon-name`, `fab-condition`, `fab-condition-meter`, `fab-condition-tags`, `fab-slot-art`,
`fab-magazine`; classes `fab-input-locks--named` (a tag input's lock row), `unknown` (on `fab-reason`).

### 1.3 Content

| Shown | Source |
| --- | --- |
| Station title and subtitle: "Salvage workbench" / "Brann's Salvage · Fabricate parts and fit pistol mods"; "Armour bench" / "Torr's armoury at Repairs" | `CraftingStationMarker.title/subtitle` in `A/Scenes/AthenHill.unity:539747-539748`, `82033-82034`; set in `CityHud.Refresh` (:387) |
| "SCHEMATICS", "PARTS", "STATS" | `CityHUD.uxml` `fab-heading` labels (:165, :171, :192) |
| Group headings (upper case) | `CraftingCatalog.GroupName`, `WardCrafting.asset:2915-2929`; `FabricatorPanel.cs:76` |
| Recipe names in group then data order | `WardCrafting.asset` recipes; `FabricatorPanel.cs:73-85` |
| Row tag: Pinned, Working, On the bench, Locked, Fitted, By hand, Ready, ×N (N **carried**: drawn with the `back-pack` icon) | `FabricatorPanel.cs:252` (`carried`, :245) |
| Kicker over the title (the group) | **new presentation** of `recipe.group` |
| Title (upper case) and "×N" (output quantity) | `FabricatorPanel.cs:284` |
| Pin recipe / Unpin recipe / Pin instead | `FabricatorPanel.cs:282`; hidden for unknown recipes (:275-276) |
| Item picture | the output item's `icon` class (`CityCatalog.asset`, e.g. `grip-mk2-icon`); `A/UI/CityHUD.uss` icon rules |
| Description, mod summary, condition lines (one label) | `FabricatorPanel.cs:285-297`; `ModSummary` :370-377; "Fabrication: 12 / 20" :291; "Bench time: 11 s" :295; "Exercises Robotics · +14 XP" :296 |
| Input rows: "Intact Actuator ×1" (×N = quantity **needed**) and "1 carried · 1 in locker · 0 still needed" | `FabricatorPanel.cs:298-306`; `CraftingModel.Pin.cs:59` |
| Locker mark (`home` 16) where the locker feeds the count | **new presentation** of `RecipePartProgress.Locker` (`CraftingModel.Pin.cs:56`) |
| Segments (one per unit, hollow while needed), **only when the quantity is 4 or less** | **new presentation** of `input.quantity` and `Needed`; above 4 the counts line carries it |
| Lock / Unlock, and "Lock " / "Unlock " + the item's name for a tag input | `FabricatorPanel.cs:307-317` (label :312), `RecipePinView.cs:16-24` (text :21) |
| "All parts are on the bench." | `FabricatorPanel.cs:320` |
| Build by hand / Back to the bench, Fabricate, Fit to grip / Fit to barrel / Fit to weapon, Remove grip mod / Remove, Overhaul weapon | `FabricatorPanel.cs:50-61, 328-337` |
| Progress "Fabricating the Gyro-Braced Grip · 5 s left", the bar, Cancel | `FabricatorPanel.cs:193-205`, `CityHUD.uxml` `fab-progress` (:178-186) |
| Reason line | `FabricatorPanel.cs:338-367`; texts `CraftingText.cs:108-170` ("Missing parts: …", "Schematic not yet known." + `lockedHint`, skill, "built by hand … every time"), "This job is on the bench. …" (:355), working (:338) |
| Magazine block | **new presentation**: `recipe.unlocks` of type `magazine` (`WardCrafting.asset:874`), the magazine item and every recipe it unlocks |
| Weapon name, "CONDITION 84 / 100", "MISFIRES", "NEEDS A BENCH OVERHAUL" | `FabricatorPanel.cs:263` (split at " · "), `WeaponLoadout.cs:235-243` |
| Condition meter | **new presentation** of `Durability / MaxDurability` (`WeaponLoadout.cs:238`) |
| Slot cards "GRIP" / "Stabilised Pistol Grip · Fine" / "Empty"; the fitted mod's **own picture** (`grip-mk1-icon`, `barrel-mk2-icon`, `cell-mk2-icon`; `tools/data.json` items at `CityCatalog.asset:330, 589, 608` as extracted 24 Nov 20:53), the slot icon only for Empty | `FabricatorPanel.cs:110, 259`, `WardCrafting.asset:2884-2890` |
| Stats STAT / NOW / WITH MOD / CHANGE, 14 rows | `FabricatorPanel.cs:88-99, 378-392`; formats `WardCrafting.asset:2940-3010`; deltas `CraftingText.FormatDelta` (:207-213: the sign is the direction) |
| Better / worse | `CraftingText.Improves` (`delta.better` / `delta.worse`, `FabricatorPanel.cs:389-390`): `check` `mint` / `warning` `amber`, 16 (20), beside the signed value |
| Notice | `GameSession.notice` in `modal-notice` (`CityHud.cs` `Refresh`, :376); e.g. `CraftingSession.cs:210` |
| "WARD  /  TIR" | `CityHud.cs` :381 |
| Footer: [↑] [↓] Schematic, [→] Actions, [Tab] Next, [Enter] Confirm | `CityHud.cs` :388 |
| [Esc] Close (header) | `close`, text "Close · Esc" (`CityHud.cs` :380) |

r8: "Any optic lens" (`WardCrafting.asset:2900-2901`), items Cracked Optic Lens and Optic Visor Lens (tag
`component:optic`, `CityCatalog.asset:333`, `:1518` as extracted); the barrel recipe `WardCrafting.asset:630-647`; its mod
`:298-314` (spread −20 %, damage +45 %, range +12, fire interval +8 %), which gives Damage 34 → 49.3, Fire interval
0.28 s → 0.30 s (worse), Range 30 m → 42 m, Spread 4.0° → 3.2°, the same values r6's fitted barrel shows.

### 1.4 Layout at 1920 x 1080 (r1)

- Shade `rgba(4,10,7,0.36)` over the world (kept, `LatticeTerminal.uss:34`).
- **Window** x 248, y 100, 1424 x 880 (one size for every schematic: the drag offset is saved, `HudWindowLayout`, and a
  window that changed height per schematic would move its controls under the pointer). Frame: `CutFrame cuts="28 12 28
  12" line-weight 2 tone cyan fill bg-panel-deep marks mark-length 18 mark-tone cyan-bright notch 520 notch-depth 8`,
  and the **inner edge light**, a second `CutFrame` 4 px inside (`cuts="25 9 25 9" line-weight 1 tone cyan-dim/0.7
  fill bg-raised`, notch 518): a brighter edge and a teal backing from the tokens, two kit elements, no glow filter.
- Header 68: `bench` 28 (Torr: `armour`); title `af-heading` + `af-glow-white`; subtitle `af-caption grey`; **`[Esc]
  Close` at the right end** (100 x 32, padding 0 8). Hairline `cyan-dim` at y 168.
- Columns from y 184, 640 high (pad 24): list 372, detail 572, weapon 384.
- **List** (`fab-recipe-list`, ScrollView): `af-label` "SCHEMATICS"; CutFrame `cut 6, bg-cell, cyan-faint, 1`. Group
  heading 30: `af-caption cyan` + hairline `cyan-faint`. Row 34 (rows end 14 short of the frame's right edge for the
  track): name `af-body` (`white`; locked `grey`), tag `af-caption` with its 16 icon (`pin`, `clock`, `bench`, `lock`,
  `check`, `craft`, `back-pack` for ×N). **Selected**: `CutFrame cut 4, line 1.5 cyan, fill bg-raised`, name `white`, no
  bar. **Focused** (always the selected row: one roving tab stop): + the bar 2.5 x 20 at x 4 and `Bracket` 8 / 1 /
  `cyan` 3 px outside the outline. Track: tracker 3 `cyan-faint`, dragger 3 `cyan-dim` (at least 40).
- **Detail** (`fab-detail`, ScrollView, right padding 14): kicker `af-caption grey`; title row (`af-heading` +
  `af-glow-white`; `Locked` tag with `lock`; Pin button 168 x 34, `cut 4`; pinned `fill cyan-faint/0.8 tone cyan 1.5`;
  focused: bar, brackets, band). Picture 132 x 112 (`cut 6`, `bg-cell`, picture 96; locked 0.45 + `lock`).
  `fab-description` beside it, `af-body af-wrap`: description `white-dim`, mod summary `cyan`, condition lines `grey`.
  Magazine block: strip `bg-cell` with a 2 px `cyan-dim` edge, cover 44, name `af-caption grey`, names `af-body
  white-dim`. **Input row** 50 high: picture cell 56 x 44 (`cut 4`), name `af-body`, counts `af-caption` (`white-dim`;
  `amber-text` when short) after the `home` 16 when the locker feeds it, segments 12 x 7 (only up to 4), `check` mint
  or `warning` amber 18. **Lock buttons** (pinned recipes) sized to their text, 30 high, `cut 4`, `lock` / `unlock` 14 +
  `af-label`, content from 14: for an **item** input (plain "Lock" / "Unlock") at the row's end; for a **tag** input
  (the item's name in the label) on their own row under the counts (`fab-input-locks--named`: left 68, wrapping, 8
  apart, 6 between rows). Locked: `amber-text` lettering and icon, line `amber-dim` 1.5. Focused: bar at x 5, brackets
  outside, band, lettering `white` (r8).
- **Actions** 40 high, `cuts="6 0 6 0"`, 10 apart: primary `fill cyan-faint/0.9`, line `cyan`, text `cyan-bright`
  (Fabricate with `craft` **20**, Build by hand / Back to the bench with `bench`); others `bg-cell`, line `cyan-dim`.
  Focused: bar 2.5 x 20 at x 6, `Bracket` 3 px outside, band `bg-raised` (the primary keeps its fill), text `white`.
  Disabled: 0.45 and `lock` in the icon's place (16 before a bare label). **While a craft runs** Fabricate and Fit stay
  shown and disabled, as the code leaves them (`FabricatorPanel.cs:330, 335`); the progress block follows: strip
  `bg-cell` with a 3 px `cyan-bright` edge, `clock` + label `af-body`, `LineMeter`, Cancel 120 x 40 (`amber-dim` line,
  `amber-text`, **no icon**, so it cannot be mistaken for Fabricate's tools).
- **Reason** (`fab-reason`) 10 under the action row, aligned with the first button: RULES.md 3 (icon 16, 6, text face
  500 at 16, wrapping to the column).
- **Weapon** (`fab-pistol`, ScrollView, right padding 12): `fab-weapon-name` `af-label white`; `fab-condition`
  `af-caption` + `LineMeter` 120 x 4 (`mint`; `amber` and `amber-text` under half); `fab-condition-tags`: `warning` 16
  + `af-caption amber-text`. Remove and Overhaul side by side (53 % / 47 % of 360). Slot cards 370 x 50, `cuts="6 0 6
  0"`: the fitted mod's picture 38 (slot icon 22 `cyan-dim` when Empty), `af-caption` slot, `af-body` mod or `grey`
  "Empty"; the slot of the schematic shown is **selected** (`cyan` 1.5, `bg-raised`). "STATS"; header `af-caption
  grey` 24 with its rule; **rows 23, no hairlines**: name `af-body white-dim` 142, NOW `af-data` 62, WITH MOD `af-data
  cyan` 74, CHANGE 92: the signed value (`mint` better, `amber-text` worse) and its 16 mark.
- Notice row (y 896): RULES.md 3 information line, the window's width less 68, at most two lines. Footer y 928:
  `af-caption grey` "WARD  /  TIR"; hints right-aligned 34 from the edge.
- **Larger Text** (r7, r9, r11): x 96, y 60, 1728 x 960; columns 440 / 650 / 470; rows 40, input rows 58, lock buttons
  34, cards 56, table rows 26, table columns 172 / 76 / 88 / 120; every icon x 1.25.
- **The state the window cannot normally show**: with no schematic selected, `fabricator-recipe` reads "Choose a
  schematic." (`FabricatorPanel.cs:277`), the description and reason are empty and every action is disabled. `Opened()`
  always selects one when the data has any recipe (:122-123), so no board draws it: it uses the title row's look and the
  disabled actions above.

### 1.5 Interaction (unchanged)

List: one tab stop, ↑/↓ one schematic, → to the first action, click or Enter chooses (`FabricatorPanel.cs:136-170`).
Tab order: list, `fab-pin`, **the `fab-lock-*` buttons in input order** (tree order in `fabricator-ingredients`, :309-316),
`fabricator-build`, `fabricator-craft`, `fabricator-fit`, `fabricator-remove`, `fabricator-overhaul`, the slot cards, then
`close`. Default focus on opening: Fabricate if enabled, else Fit, else the selected row (:126-127; `ActionFocus` :155 puts
Back to the bench / Build by hand first). Cancel is a tab stop only while working (:238). A refocused lock keeps focus
across a refresh (:272-273, :321). `close` takes the hint focus look when it has focus (Shift+Tab from the list). Esc
closes and cancels. Pointer: everything clickable as today; the wheel scrolls the column under it.

### 1.6 States

Main (r1), refused for parts (r2, r8) and for skill (r6, r11), working (r3), unknown (r4), pinned with plain locks (r5)
and named locks (r8, r9), on the bench (r10), focus on a row (r2, r4), an action (r1, r3, r5, r10), Pin (r6, r11), a lock
button (r8, r9); Larger Text (r7, r9, r11); scrolling columns (r11).

### 1.7 Motion (Reduced Motion in brackets)

- Open: panel-unfold 220 ms [120 ms fade]. Close: panel-fold 160 ms [100 ms]. `SetState` stays instant.
- Focus: `Bracket.PlayLock()` (select 140 ms), band `hover` 90 ms [at once]. The detail column cross-fades value-change
  240 ms on a new schematic [cut] and scrolls to the top.
- Progress follows the 100 ms poll [steps in tenths, `FabricatorPanel.cs:201`]. A refusal reason: notice-in 200 ms
  [120 ms fade]. No looping animation.

### 1.8 Sound

Kept: `CitySoundCue.Trade` when a craft completes, `Unavailable` on a failed or cancelled craft (`CraftingSession.cs:93,
106`). Proposed (question 1): the plain System set (`system_move`, `system_select`, `system_open` / `system_close`).

### 1.9 What changes and what is kept

Changes: the bronze modal look; a brighter, teal station frame; Remove and Overhaul in the weapon column; the condition
split into reading, meter and tags (with `fabricator-stat` kept whole and hidden); icons on every row state; item
pictures in rows and slot cards; hints and focus as RULES.md; named lock buttons on their own row; segments only up to 4;
stats unruled, with better / worse marks. Kept: every action, text, enable rule, focus rule, the one modal and its drag
offset, small-window and Larger Text variants.

### 1.10 Ideas left out

- Where a missing part is found: the Field Slate's "Found at" pages exist but the window cannot reach them.
- A search or filter for the 42 schematics; the quality a hand-made part would reach (only known after the job).
- LineMeters for NOW / WITH MOD: the stats have no ranges in the data to scale them by.

### 1.11 Questions for the owner

1. Station sounds: plain System cues, or silent except Trade / Unavailable? **Default: plain System cues.**
2. For armour, packs and consumables the weapon column still shows the pistol (as today). **Default: keep.**
3. Keep the magazine block and the kicker (new readings of existing data)? **Default: yes.**
4. Item cells: the recipe window keeps framed 56 x 44 cells for its part rows; trade's rows use bare 32 px pictures.
   RULES.md does not settle it. **Default: keep both** (a part row is a recipe line, a trade row a ledger line); the
   trade and benches designers to agree if one is wanted.

---

## 2. The hand-assembly bench overlay (`CityState.Assembly`)

### 2.1 State, opening and closing (unchanged)

E at the station with a job due or open, Build by hand, or a dialogue `fabricator` choice (`GameSession.cs:777`,
`AssemblyHost.cs:148-160`). `AssemblySession` opens a sitting (`AssemblySession.cs:116-122, 165-224`), enables the
`Bench` map (`GameInput.cs:24-25`), moves the camera (0.8 s, `AssemblySettings.cs:94`) and builds `AssemblyHud`. Esc steps
back with the job kept; holding Backspace (or the on-screen control) 2 s (`AssemblySettings.asset:74`) packs it in; K
toggles the pin (`AssemblySession.cs:124`). No shade, no modal; `#hud` stays enabled. The playtested layout logic, steps,
hit areas and reading order are not changed.

### 2.2 Source files and names

| File | Lines | What changes |
| --- | --- | --- |
| `A/Scripts/Assembly/AssemblyHud.cs` | ctor 43-89, `SetAction` 131, `SetCue` 134-142, `SetGauge` 144-153, `SetPin` 154-158, `SetAbandon` 159-163 | Children of the existing elements: icons, KeyCaps and hint words, the tail row, the gauge band as a kit composite, the action line's state class, the abandon fill **behind** the label. `SetAction(text, kind)`: kind `Normal`, `Recovery` or `Refused` (class `assembly-action--recovery` / `--refused`). `SetGauge` adds class `assembly-cue--below` to the cue while the gauge is shown and `value < lo` (`CueTone` is unchanged for QA). `SetPin` keeps `pin.text` ("Pin recipe · K") and adds two children (KeyCap "K", Label "Pin recipe" / "Unpin recipe"); the Button's own text is drawn transparent |
| `A/Data/Assembly/AssemblyHud.uss` | 1-86 | Restyled on the tokens. **Line 9 stays verbatim**: `.assembly-open #bark-caption { bottom: auto; top: 68px; }` (`AssemblyBenchTests.cs:369-376`); the bark rules of RULES.md 5 carry the `#hud.ocular` prefix |
| `A/Scripts/Assembly/Tutor/BenchTutor.cs`, `BenchTutor.uss` | 325-412, 1-16 | Prompt and note restyled (cyan); `Place` and `Safe*` untouched (`BenchTutorTests.cs:149-167`) |
| `A/Scripts/Assembly/AssemblySession.cs` | `UpdateActionLine` 564-581 | Passes the kind: `Refused` when `BitWanted() != null` (:568-569), `Recovery` when the next action's step has `recovery` set, else `Normal`; also the tail (view or count). No text changes |

Names kept: `assembly-hud, assembly-stage, assembly-guide, assembly-action, assembly-cue-box, assembly-cue,
assembly-gauge, assembly-gauge-band, assembly-gauge-fill, assembly-legend, assembly-leave, assembly-pin,
assembly-abandon, assembly-abandon-fill, assembly-abandon-label, assembly-bit, assembly-bit-state, assembly-bit-do,
assembly-target, assembly-target-label, bench-tutor-prompt` (classes `bench-tutor-mouse`, `bench-tutor-keys`),
`bench-tutor-note`; classes `assembly-open, assembly-cue--good/warn/wrong, assembly-gauge--in/over, assembly-bit--fitted,
assembly-abandon--held`. Tools: `check_bench_visibility_native.py:64-219`, `check_steady_hands_bench.py:560-733`
(`bench-tutor-prompt`; **`assembly-pin`'s text "Pin recipe · K" / "Unpin recipe · K"**, read at :728-733, which is why the
Button keeps it). `BenchTutorNote` finds `assembly-action` by name (`BenchTutor.cs:406`). `assembly-leave` and
`assembly-abandon-label` texts are read by nothing outside `AssemblyHud` (searched `unity/tools`, `Tests`, `Scripts`):
both may be drawn as hint children with their text kept.

### 2.3 Content

| Shown | Source |
| --- | --- |
| Action line | `AssemblySession.UpdateActionLine` :564-581: the step's `line` or the tutor table (`BenchTutorLines.asset:835-1257`); "Wrong bit for this screw: …" :569 |
| Tail: "the view moves to the work mat" | `BenchTutor.LineFor` :173, `BenchTutorLines.asset:1472-1473` (split off at "  ·  " in presentation) |
| Tail: "1 left" with one segment per count | `AssemblySession.cs:573-577` |
| Recovery state (amber bar, `modify`) | **new presentation** of `step.recovery` |
| Refused state (amber bar, `warning`) | **new presentation** of `BitWanted() != null` (:568, :590-605) |
| Tutor note | `BenchTutor.cs:192-214`; `BenchTutorLines.asset:1474-1488` |
| Caption: "BRANN" / "Pistol first. Lay it on the black mat, flat." | `BarkCaptionView.Show`; `BenchTutorLines.asset:32, 158`; `AssemblyAudioTable.asset:863`; `ArmourBenchAudioTable.asset:903` |
| Tutor prompt MOUSE / KEYS | `BenchTutorScript.cs:248-260`, `BenchTutor.cs:325-359` |
| Live cue and gauge | `AssemblySession.UpdateCue` :366-403 (approach "Draw back…" with tone `warn` :390); band from the action |
| Bit button | `AssemblySession.cs:609-612` |
| Ring label | `AssemblySession.cs` target (:675 `SetTarget`) |
| Legend "AT THE BENCH", 13 rows | `AssemblyHud.cs:60-67`: **the game's words are kept** beside the glyphs: "Left button", "Hold, and move", "Wheel", "Middle button", "Right click", "Hold right", "Drag it", "mouse"; keys as KeyCaps; "Arrows" as `[←] [→] [↑] [↓]` |
| Way out: [A] [E] Side-step, [V] Turn vise, [G] Reset view, [H] Hint, [Esc] Step back | `AssemblyHud.cs:74` |
| [K] Pin recipe / Unpin recipe | `AssemblyHud.cs:156` |
| [Backspace] Hold · Pack it in (the Label's text "Hold Backspace · Pack it in" kept; drawn cap first, RULES.md 1.1) | `AssemblyHud.cs:79` |
| Stage line "OPEN THE SERVO  ·  3 / 8" (detached QA jobs only) | `AssemblySession.cs:352` |
| Field Notes (top right) | the Ocular HUD's mission block (`OcularHud.RefreshMission`, `OcularHud.cs:662-674`; count "done / steps  ·  J journal" :674). Drawn only to show the reserved rectangle: title, instruction and count from **one** native frame per job (Steady Hands: `unity/evidence/bench_visibility/20261122/tutor/run/23-s1_screw_b_tap.png`, "3 / 5"; vest jobs: the 23 Nov armour art run). No stage line (the current block has none) |
| Waiting notice (a8) | `AssemblySession.cs:192, 251, 254-275, 315`; `CraftingText.cs:76-77`; `AssemblySettings.cs:37-41`; signed "Workbench" (:346) |

There is **no step list on screen**, on purpose (DESIGN decision 11, `art/steady_hands_bench_20261120/DESIGN.md:37`).

### 2.4 Layout: the covered rectangles (`AssemblyHud.Covered`, `AssemblyHud.cs:17-27`)

Default size: every element stays inside its rectangle; nothing new is drawn over the work (y 160 to 1000) except the
transient legend, prompt, bit button and ring, as today.

| Rectangle | Element (1920 x 1080) |
| --- | --- |
| the stage line (28, 24, 470, 40) (detached QA jobs only) | `af-caption` caps `cyan` with `af-glow-cyan` on a `CutFrame cuts="6 0 6 0" bg-panel cyan-faint` strip 32 high at y 28; Larger Text the same rectangle (the caption step 18 fits 40) |
| the action line (28, 66, 552, 88) | `CutFrame cuts="10 4 10 4" bg-panel`, line 1 (`cyan-dim`; `amber-dim` in the recovery and refused states); 3 px bar `cyan-bright` (`amber` in both); icon 18: `mouse-left` `cyan` / `modify` `amber` (recovery) / `warning` `amber` (refused); `af-body af-wrap white` + `af-glow-white`, width 492, at most two lines (`work/measure.json`); tail `af-caption cyan` with `eye` 14 or segments 16 x 7 |
| tutor note (under it, not covered) | `bg-panel` strip, 2 px `cyan-dim` edge, `info` 16 + `af-body white-dim` |
| Brann's captions (580, 68, 760, 84) | "One element with two looks, `boards/RULES.md` section 5: in play it has the falloff and chevrons and no plate; under `.assembly-open` the plate shows and the falloff and chevrons are hidden." Bench look as in "Shared rules applied": the plate `min(w + 64, 760)` wide from the measured line, 59 high for one line |
| Field Notes (1448, 16, 456, 132) | Ocular HUD |
| the way out (28, 1010, 760, 44) | `CutFrame cuts="6 0 6 0" bg-panel cyan-faint` 40 high at y 1012; hints from x 42 |
| recipe pin (798, 1010, 148, 44) | `CutFrame cuts="6 0 6 0" bg-panel cyan-dim 1.5`; [K] Pin recipe centred |
| the cue line and gauge (1000, 1004, 580, 62) | `CutFrame cuts="6 0 6 0" bg-panel`, edge in the tone; icon 18 (`check` mint good, `warning` amber warn, `critical` red wrong, `mouse-left` cyan plain **and below**) + `af-body` 600 in the tone (`white` plain and below); gauge: `LineMeter` 320 x 6 with the band as a `CutFrame` (`fill mint/0.33`, `tone mint`) over the track; fill white below, mint inside, red over with the empty track hatched |
| the pack-it-in control (1588, 1010, 308, 44) | `CutFrame cuts="6 0 6 0" bg-panel red-dim`; [Backspace] "Hold · Pack it in" (cap first); held: line `red` 2, `assembly-abandon-fill` `red/0.35` **under** the lettering, KeyCap outline and words `white`, `LineMeter` 284 x 3 under the label |
| bit button (centred, bottom 78, transient) | `CutFrame cut 8 bg-panel-deep` 2.5 `amber` (fitted: `mint`); state `af-caption`, action `af-value` + `mouse-wheel` 20; 600 wide |
| ring (transient) | `Bracket` 64, length 16, 2 `amber` with halo, a 6 px diamond; label strip `bg-panel-deep`, 3 px `amber` edge, `af-label amber-text` |
| tutor prompt (transient) | `CutFrame cuts="10 4 10 4" bg-panel-deep cyan-dim 1.5` with `cyan` marks, 460 x 124: guidance, so cyan (amber stays for faults, refusals and the ring); MOUSE row `mouse-left` 20 `cyan` + `af-caption cyan`; KEYS row **no pictogram** (an empty 20 slot keeps the columns) + `af-caption cyan`; texts `af-body` (600 for the bold words) |
| legend (first use, 30 s, bottom left above the way out) | `CutFrame cuts="12 4 12 4" bg-panel-deep cyan-dim` + marks, 600 wide; title `bench` + `af-label cyan`; rows 28: the input column 284 (mouse icon 20, the game's word as a hint word, `/`, KeyCaps), then `af-body white` |

**Larger Text** (a9), a second table `CoveredLarger` chosen by `AshfallKit.LargerText` and checked by
`AssemblySightCheck` for both tables (every rectangle `yMax <= 160` or `yMin >= 1000`; (960, 100) and (1700, 1030) still
resolve to the captions and the pack-it-in control, so `AssemblyBenchTests.cs:371-375` holds); **the lowest edge is 1072,
8 px above the screen's**; icons, segments and KeyCaps x 1.25:

| Rectangle | Larger Text |
| --- | --- |
| the stage line | (28, 24, 470, 40) |
| the action line | (28, 66, 552, 94) |
| Brann's captions | (580, 68, 760, 92) |
| Field Notes | (1360, 16, 544, 144) (Ocular HUD owner) |
| the cue line and gauge | (560, 1000, 1020, 34): one row, the gauge at its right end |
| the way out | (28, 1038, 920, 34) |
| recipe pin | (960, 1038, 192, 34) |
| the pack-it-in control | (1588, 1000, 308, 72): "[Backspace] Hold" over "Pack it in" |

Known exception: "Drag the trigger lead plug to its socket; it hangs upside down, so press R or the middle button to turn
it over, then let go" takes three lines at 23 px and would push the action box 1 px past 160 with no tail. Shortening it
is the tutor table owner's content change.

### 2.5 Interaction (unchanged)

All of DESIGN.md section 5 and the playtest additions (`art/bench_playtest_20261122/README.md`). The overlay is not
focusable (navigation goes to the bench); the only pointer targets are the pin, the bit button and the pack-it-in control
(`AssemblyHud.PointerOnControl` :171-176, `PointerOnBitButton` :100-104), with the hover form only.

### 2.6 States

First use (a1), step with the gauge under the green (a2) and past it (a6), fault and recovery (a3), ring (a4), refused /
wrong bit (a5), pack it in held (a7), waiting (a8), Larger Text (a9). Torr's benches have no tutor; his captions read
"TORR".

### 2.7 Motion

- Entering: hud-wake 300 ms once the camera blend starts [150 ms fade].
- Action line change: notice-in 200 ms, 6 px slide [120 ms fade]. Recovery or refused: the bar turns amber with one
  warning-pulse [steady amber].
- Cue tone change: select 140 ms [cut]; the gauge fill follows every frame (no easing).
- Ring: `Bracket.PlayLock`, then the existing pulse 64 ± 7 px [still]. Prompt and bit button: notice-in [120 ms fade].
- Pack it in: the fill follows the hold over 2 s [same]. Legend: goes on the first action; fades over hud-wake [cut].

### 2.8 Sound

The bench keeps its own sounds and voices; the overlay adds none (`AssemblySession.cs` `asm.ui.*`, fault sounds,
`AssemblyAudioTable.asset`, `ArmourBenchAudioTable.asset`, `ArmourServiceAudioTable.asset`).

### 2.9 What changes and what is kept

Changes: kit plates; keys as KeyCaps with the game's words beside the mouse glyphs; the action line's tail row and its
three states; the cue's icon in every tone and the plain look below the band; the gauge band as a kit composite; the
caption as RULES.md 5; the abandon fill behind the lettering; the cyan tutor prompt. Deliberate exception: `assembly-pin`
keeps "Pin recipe · K" as its text for `check_steady_hands_bench.py`, drawn as [K] Pin recipe by children (question 4).
Kept: every rectangle at the default size, every string, the legend's 30 s rule and its key (`AssemblyHud.cs:12, 123`),
the tutor's placement maths, the `small-window` rules.

### 2.10 Ideas left out

- A step list or stage progress on the overlay (DESIGN decision 11). A word for each fault kind (internal codes).
- The waiting parts as rows on the bench: the sitting closes at once when parts are missing (`AssemblySession.cs:189-194`).

### 2.11 Questions for the owner

1. Larger Text needs the second rectangle table and a sight-check run. **Default: yes.**
2. Mark recovery and refused action lines (amber bar, `modify` / `warning`)? **Default: yes.**
3. The waiting notice (a8) is about 55 words; `Notify` keeps a notice 4-10 s by its word count (`GameSession.cs:807`),
   about 17 s is needed at 200 words a minute, so the part sources go before they are read. Keep "Waiting for: …" in the
   notice and put the sources where they persist (Field Notes or the log), or let this signer's notice stay longer?
   **Default: ask the Ocular HUD owner; the board draws the notice as the game writes it today.** Its look (signer,
   plate) is the Ocular HUD's to agree.
4. May `check_steady_hands_bench.py:728-733` match "Pin recipe" plus a KeyCap K instead of the text "Pin recipe · K"?
   **Default: no change to the check; the Button keeps its text, drawn transparent.**

---

## 3. The Lattice Jack sector overlay (`CityState.Grid`)

### 3.1 State, opening and closing (unchanged)

E within 3.15 m of the console (`GameSession.cs:174, 183`): `GridProgress` 0, "Signal acquired. Opening the sector
lattice." to the log, `LatticeOpen`. `GridProgress` rises to 1 over 1.25 s (`CityCatalog.asset:2449`,
`GameSession.cs:168`). `SelectDestination` (`GameSession.cs:497-508`) sets the link, notifies "Link established to X."
(:502) and plays `LatticeLink`; the player does not move and the window stays open. Esc or `close`: `Close()`.

### 3.2 Source files and names

`A/UI/CityHUD.uxml` element `grid-panel` (:307 on 24 Nov: `grid-status`, `tunnel`, `tunnel-ring0..3`, `grid-progress`,
`grid-nodes`, `node0..2`, `grid-selection`); `A/Scripts/CityHud.cs`: node binding (`Start`, :158), texts (`Refresh`,
:406-408), default focus (`close`, :475-477), tunnel (`LateUpdate`, :494-496). Names kept, including **`node0`**
(`city_loop_check.py:53`, `check_hall_district_city_loop.py:298`, `check_north_avenue_native.py:190`,
`check_elevenlabs_audio.py:154`) and **`node1`** (`city_loop_check.py:64`). The node buttons carry "name\ndescription" as
one text (:407); draw them as two child labels (`node<i>-name`, `node<i>-desc`) and leave the button's text empty. The
scripts act on the nodes by name (`focus_and_press`, `button`, `click`); `note('node0')` only prints state, credits and
position (`check_north_avenue_native.py:76-79`, `check_hall_district_city_loop.py:78`), so emptying the text is safe.

### 3.3 Content

| Shown | Source |
| --- | --- |
| "SECTOR LATTICE", "Lattice Jack · Athen Hill uplink" | `CityHud.cs` :406 |
| "Opening the connection…" / "Select a destination to establish a link." | :406 |
| Progress | `GameSession.GridProgress` (:406) |
| Side arcs, lit share | **new presentation** of `GridProgress` (kit `ArcSegments`, 14 blocks) |
| Tunnel rings | :494-496 (`tunnelSpeed` :14) |
| Destinations | `CityCatalog.asset:2440-2448` via :407 |
| Linked mark (`link` + `check`, mint) | **new presentation** of `selectedDestination == node.id` (`GameSession.cs:502`) |
| "This city slice ends at the uplink." / "Link established. Your position in Athen Hill is unchanged." | :408 |
| Notice "Link established to Crosswind Reach." | `GameSession.cs:502` |
| [Tab] Select, [Enter] Confirm; [Esc] Close | `CityHud.cs` :382, :380 |

### 3.4 Layout (j2)

Shade as 1.4. **The panel fits its content**: 980 x 598, centred (x 470, y 241); the tunnel takes the rows' own area, so
the panel keeps its size when the rows replace it. Frame: the station frame of 1.4 (line 2 `cyan`, inner edge light,
teal). **ArcSegments** either side, 12 px outside the panel, 46 wide, the panel's height less 140: `ring-weights="1 2"
ring-gap="12" blocks="14"`, value `GridProgress`, `tone cyan-dim`, `block-tone cyan`, `empty-tone cyan-faint`,
`halo="true"` (they stand over the scene). Header 76: `terminal` 28, `af-heading` + glow, `af-caption grey` subtitle,
`[Esc] Close` at the right end. Status: `link` 20 + `af-body`; `LineMeter` 900 x 4. Rows 900 x 84, 10 apart, `CutFrame
cuts="8 0 8 0"` (`bg-cell`, line 1 `cyan-dim`): `waypoint` 24, name `af-title white`, description `af-body af-wrap
white-dim`. **Focus**: the bar 2.5 x 20 takes the waypoint's place, `Bracket` 8 / 1 / `cyan` 3 px outside, band
`bg-raised`, lettering `white`. **Linked**: line `mint` 2, `bg-raised`, `link` + `check` 22 `mint` at the right;
**linked and focused** (j3, focus stays on the chosen row): both. Selection line: RULES.md 3 (`info` cyan / `check` mint
+ `white`). Footer hairline, "WARD  /  TIR" or the notice (`info` + `white`), hints right. Larger Text (j4): 1180 wide,
rows 102, the rest x 1.25.

### 3.5 Interaction (unchanged)

Default focus on `close` (`CityHud.cs` :475-477), drawn with the hint focus look (j1); Tab / Shift+Tab walk `close` and
the three nodes; Enter or click chooses; Esc closes. Nodes appear only at `GridProgress >= 1` (:407);
`SelectDestination` refuses before (`GameSession.cs:499`).

### 3.6 States

Opening with focus on Close (j1), choosing with focus on a row (j2), linked and focused at dusk (j3), Larger Text (j4).
Reduced Motion: no tunnel, the bar only (existing, :494).

### 3.7 Motion

Open: panel-unfold 220 ms [120 ms fade]. Tunnel 1.25 s [not shown]. Arcs light block by block with the progress [the
same: it is information]. Rows: notice-in 200 ms, 40 ms stagger [120 ms fade]. Link: mint frame and marks, select 140 ms
[cut]. Close: panel-fold 160 ms [100 ms].

### 3.8 Sound

Kept: `LatticeOpen`, `LatticeLink` (`CityAudio.cs:5`, `GameSession.cs:183, 502`). Focus moves: the plain station cue if
the owner agrees (1.11 question 1).

### 3.9 What changes and what is kept

Changes: the station frame, icons, two-level node text, the linked mark, hints, rings inside the rows' area, a panel
fitted to its content, side arcs. Kept: the three nodes bound to `destinations[0..2]`, every string, focus and the 1.25 s
connection.

### 3.10 Ideas left out

- Fast travel to unlocked Berms relays (a mechanics change). Destination positions or status (not in the catalog).

### 3.11 Questions for the owner

1. The Jack still says "Athen Hill". Leave it for the naming content pass (AGENTS section 2)? **Default: yes.**

---

## 4. Stand-ins on the boards (HTML for the kit's drawn elements)

| On the board | Kit element in Unity |
| --- | --- |
| Inline SVG cut-corner paths (`kit.py:cutframe_svg`), corner marks, the heading notch; two nested for the station frame | `CutFrame` (two, nested) |
| Inline SVG from `design/vector/icons.json` | `AshfallIcon` |
| Bordered span with rounded corners | `KeyCap` |
| Track, fill and end-tick divs (`kit.py:line_meter`) | `LineMeter` |
| Square pips (`kit.py:pips`) | `SegmentMeter` |
| The green band over a gauge (CSS box) | a `CutFrame` (`fill mint/0.33`, `tone mint`) over the `LineMeter` |
| `repeating-linear-gradient` hatch | `LineMeter` Critical hatch |
| SVG corner brackets (`kit.py:brackets`, `focus_marks`) | `Bracket` (inset −3 where the element has an outline) |
| The 2.5 px focus bar (a div) | a plain `VisualElement`, `width: 2.5px`, `background-color` cyan-bright |
| SVG arcs and blocks (`kit.py:arc_segments`) | `ArcSegments` |
| `border-radius: 50%` rings (tunnel) | USS `border-radius` |
| `<img>` item pictures | the item icon classes (`background-image`) |
| CSS shade and `rgba` backings | `--af-bg-*` backings |
| `.scrollv` box with `.vtrack` (shown by `tools/check.js` when the content is taller) | `ScrollView` with its vertical `Scroller` restyled (RULES.md 4) |

## 5. Found on the way (not this area's to change)

- At Torr's vest job the Field Notes line reads "Build and fit the Field Vest at Brann's bench in Salvage, on the north
  avenue." (native frame `unity/evidence/armour_crafting/20261123/art/vest/run/83-vest-v6_rivet_front_strike_1.png`);
  the vest is Torr's. Reproduced on a6.
- `WardCrafting.asset:335` lists only `station_field_fabricator`, so `CraftingText.Reason("wrong_station")` says "Use
  the station specified by this schematic." for Armour bench recipes instead of naming the bench.
- RULES.md 2.2's 1 px `Bracket` on the Jack's 84-high rows is faint at 1280 x 720 (`png/720/j2-jack-choose-1280x720-crop2.png`):
  the bar carries the focus there. A question for the rules owner, not changed here.
- Round 3, seen at full size: the kit's `craft` icon at 14 px before the list tag "Ready" reads as an X at 1x (r4, r6,
  r7, r10), which can look like "not ready"; at 400 % it is the crossed wrench and screwdriver. The word carries the
  state, so nothing is carried by the icon alone. A question for the kit owner (a `craft` drawing that holds up at 14),
  not changed here.
- Round 3, seen at full size: the STATS header's NOW and WITH MOD stand 11-14 px apart (both right-aligned in columns
  already at the width of their longest values), so "NOW WITH MOD" can read as one label, most at Larger Text (r7, r9,
  r11). The four columns fill the weapon column less its scroll track; widening one would cut "Rapid-fire scatter" or a
  CHANGE value such as "+0.02 s" with its mark. Not changed; a header rule per column or a shorter header ("MOD") is the
  owner's call.
- The Field Arm Guards show the gloves picture: that is the game's (`CityCatalog.asset:1023`, `icon:
  equipment-gloves-icon`), not a board error.

## 6. Not verified

- Nothing was built or run in Unity; the boards are HTML. UI Toolkit rendering (glow softness, em/100 tracking, nested
  CutFrames, linear-light backings, the transparent Button text under `assembly-pin`'s children) was not seen.
- Line widths were measured in Chromium with the kit's fonts, not TextCore. The caption plate is now sized from the
  line as Chromium renders it (`tools/platecheck.json`); TextCore's `MeasureTextSize` may differ by a few px. The lock
  buttons' widths are still estimates from character counts (no text ran past its frame in the fit check).
- The fit check (`tools/check.js`, `tools/fitcheck.json`: 24 boards, no problem) catches single-line text past its frame,
  overflowing fixed boxes and scrollers with no track; it does not catch wrapped text overrunning a fixed width.
- The ring (a4) and the tutor prompt (a1) are placed by eye; the real positions come from the bench camera.
- The bench frames are from the 22 Nov visibility build and the 23 Nov armour run; the Jack day frame is from 8 Sep;
  j3 uses the Lattice approach at 20:50 (no Jack frame at dusk exists).
- Contrast was judged by eye on the boards; the arcs (the only new lettering-free marks over the scene) were checked on
  the 13:00 Jack frame and the 20:50 frame, not measured. Bark captions were not drawn in play (the Ocular owner's look).
- 1280 x 720: the three main boards scaled (`png/720/`: r1, a2 with its caption plate, j2) and, in round 3, the
  pack-it-in control held (a7) and stacked at Larger Text with its plate (a9); the others were not re-laid out at 720.
- r8's stat preview was computed from the mod data by hand (it matches r6's fitted values), not by the game.
- Nobody has heard the proposed station sounds.
