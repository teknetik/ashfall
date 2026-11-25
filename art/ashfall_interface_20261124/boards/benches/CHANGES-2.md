# Benches: second round (24 November 2026, night)

Every finding of `REVIEW-1.json` (three areas) and the benches entry of `../VERIFY-1.json`, with what became of it. The
shared rules in `../RULES.md` were applied throughout (SPEC.md, "Shared rules applied"). Where a reviewer's proposed
look and RULES.md differ, RULES.md wins and the row says so. All 24 boards were rebuilt and re-rendered (four are new:
r8, r9, r10, r11), the fit check passes on all 24 (`tools/fitcheck.json`), the 1280 x 720 checks were redone for r1, a2
and j2 (`png/720/`), and both contact sheets were rebuilt.

Status: **done**, **partly done**, or **rejected** (with the reason).

## Recipe window (r1-r11)

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| R1 | Focus cannot be told from selection (three bright outlines on r1) | **Done** | RULES.md 2.2: focus is the bar 2.5 x 20, `Bracket` corners (3 px outside an element's own outline) and the band; selection is a `cyan` 1.5 outline with `bg-raised` and no bar. r1 now has one focus mark (Fabricate); the list row and the GRIP card read as selected. The reviewer's "selection = bar + cyan-faint outline" is superseded: in RULES.md the bar means focus |
| R2 | Lock buttons never shown with their longest labels | **Done** | New r8 (and r9 at Larger Text): the Lattice-Focused Barrel pinned, whose "Any optic lens" input gives two named buttons, "Unlock Cracked Optic Lens" and "Lock Optic Visor Lens" (longer than the Ruck's one-button "Lock Nanite Residue" / "Lock Micro Capacitor", so it was chosen over the reviewer's example). A tag input's buttons stand on their own row under the counts, sized to the text, wrapping; an item input's plain Lock / Unlock stays at the row's end (r5 keeps its height) |
| R3 | `fabricator-stat` and `WeaponConditionTests.cs:226` | **Done** | SPEC 1.2: the label keeps the whole string, `display: none`; `fab-weapon-name`, `fab-condition` (+ meter) and `fab-condition-tags` carry the split; the test is listed |
| R4 | ▲ for "better" while the number falls | **Done** | No arrows. The signed value gives the direction; a 16 mark gives the judgement (`check` mint better, `warning` amber worse, `CraftingText.Improves`). r8 shows a worse change (Fire interval +0.02 s) beside better ones. SPEC 1.3, 1.4 |
| R5 | Group headings and kicker in `cyan-dim` (3.97:1) | **Done** | RULES.md 7: headings caption 14 `cyan`, kicker `grey`; hairlines stay `cyan-faint` |
| R6 | Reads as a dark desktop dialog; empty detail space; consider docking | **Partly done** | Done: brighter edge (line 2 `cyan`, `cyan-bright` marks), an inner edge light (a second `CutFrame` 4 px in, `cyan-dim/0.7`) whose `bg-raised` fill makes the backing teal; the reason sits directly under the actions. **Rejected**: sizing the window to each schematic, and docking. The window keeps one size because its drag offset is saved (`HudWindowLayout`) and a height that changed per schematic would move the controls under the pointer; the space below r1's actions is where r5, r6 and r8's rows land. Docking aside would need the three columns narrower than the longest strings allow; it is a layout decision for the owner, not a finding a board can settle |
| R7 | STATS as a ruled web table | **Done** | Row hairlines gone, columns kept, the header keeps its rule. **Rejected**: LineMeters per row, because the stat data has no ranges to scale a bar by |
| R8 | Generic slot icons where the mod has a picture | **Done** | Slot cards show the fitted mod's own picture (`grip-mk1`, `barrel-mk2`, `cell-mk2`); the slot icon only for "Empty" |
| R9 | Same controls look different from trade | **Partly done** | Key hints, focus, selection and the refusal line now follow RULES.md, the same rules the trade boards take. The reviewer's "KeyCap at the label step 18" is **rejected**: RULES.md 1.1 sets the caption step 14 with a `white` glyph (the built start menu). Item cells (framed 56 x 44 here, bare 32 at trade) are not settled by RULES.md: left as they are, SPEC 1.11 question 4 |
| R10 | Missing states: on-bench, longest strings at Larger Text, "Choose a schematic." | **Partly done** | New r10 (On the bench, "All parts are on the bench.", Back to the bench) and r11 (r6 at Larger Text: the detail and weapon columns scroll, tracks shown); both pass the fit check. "Choose a schematic." is specified in SPEC 1.4 but not drawn: `Opened()` always selects a schematic when the data has one (`FabricatorPanel.cs:122-123`) |
| R11 | r3 hides Fabricate and Fit while working | **Done** | Drawn shown and disabled, as the code leaves them (`FabricatorPanel.cs:330, 335`); the progress block follows them |
| R12 | Lock buttons missing from the tab order; none drawn focused | **Done** | SPEC 1.5 lists them after `fab-pin` in input order; r8 and r9 draw "Unlock Cracked Optic Lens" focused |
| R13 | "×N" carried tag has no icon | **Done** | `back-pack` icon before "×N" in the list |
| R14 | Locker mark ~10 px, pips 10 x 6 | **Done** | `home` at 16 (20 Larger Text); segments 12 x 7 (15 x 9) and only when the quantity is 4 or less; the counts line carries larger quantities |
| R15 | Fabricate's `craft` glyph looks like Cancel's X | **Done** | Fabricate's `craft` at 20; Cancel has no glyph (it is amber, labelled, and only shown while a job runs) |
| R16 | Stale `CityHUD.uxml` line references | **Done** | UXML and `CityHud.cs` cited by element or method name, with the 24 Nov line beside it |

## Hand-assembly bench overlay (a1-a9)

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| A1 | The bench and conversation restyle `#bark-caption` incompatibly | **Done** | RULES.md 5 applied: one tree, the plate look under `.assembly-open` (speaker caption 14, tracking 1.5 px, `amber-text` + glow; the line in the text face 500 at 18, `white` + glow; plate as wide as the line + 64). SPEC 2.4 carries RULES.md's line verbatim; the bench rules take the `#hud.ocular` prefix |
| A2 | Legend lost the words; press, roll and hold look alike | **Done** | The game's words kept beside each mouse glyph ("Left button", "Wheel", "Middle button", "Right click", "Hold right", "Drag it"); glyphs at 20; `/` between alternatives, `+` in chords; SPEC 2.3 corrected |
| A3 | "Draw back…" drawn as a warning on every strike | **Done** | Plain look (`mouse-left` cyan, `white`, `cyan-dim` edge) while the gauge is under the band: class `assembly-cue--below` set by `SetGauge`; `CueTone` stays "warn" for QA. Amber and `warning` stay for "Nearly…" and "Off the line…" |
| A4 | a7: red KeyCap on red (3.34:1), fill over the label | **Done** | Fill under the lettering; KeyCap outline and words `white` while held; the outline (red 2) and the LineMeter show the hold |
| A5 | a9: bottom band 4 px from the edge; icons and pips not scaled | **Done** | Larger table: cue (560, 1000, 1020, 34), way out (28, 1038, 920, 34), pin (960, 1038, 192, 34), pack it in (1588, 1000, 308, 72); lowest edge 1072. Icons, segments and KeyCaps x 1.25. Sight-check conditions still hold (SPEC 2.4) |
| A6 | KEYS row's `keycap` pictogram reads as a checkbox | **Done, differently** | The pictogram is gone and the word KEYS carries the row. A KeyCap with a real key was **not** used: the KEYS text changes per action, and a fixed key would name one the row may not mean; icons.json has no keyboard glyph |
| A7 | Field Notes contradict each other (1 / 4 against 3 / 5) | **Done** | One native frame per job: Steady Hands "3 / 5 · J journal" on every board; no stage line (the current `OcularHud.RefreshMission` block has none); source frames in SPEC 2.3 |
| A8 | Waiting notice too long for its 10 s; its look is the Ocular HUD's | **Partly done** | SPEC 2.11 question 3 states the 4-10 s clamp (`GameSession.cs:807`) and the options. The board is unchanged: it shows the text the game writes today, and the notice's look is the Ocular owner's to agree |
| A9 | Wrong bit given the recovery look with no source | **Done** | A separate **refused** state (`warning`, amber bar) from `BitWanted() != null`; recovery has its own icon (`modify`). `SetAction(text, kind)` and the `AssemblySession.UpdateActionLine` change are in SPEC 2.2 |
| A10 | "Pin recipe · K" the only hint not drawn as a KeyCap; arrows as words | **Done** | Drawn [K] Pin recipe. The Button keeps its text "Pin recipe · K" (drawn transparent) because `check_steady_hands_bench.py:728-733` reads it: a listed exception and question 2.11-4. Arrows are KeyCaps in the legend and every footer |
| A11 | The stage line missing from both layout tables | **Done** | SPEC 2.4: (28, 24, 470, 40) in both, its type, tone and backing. Not drawn on a board (it shows only in detached QA jobs) |
| A12 | Amber everywhere at the bench | **Done** | The tutor prompt is cyan. Amber stays for the ring, the refused bit button, faults, recovery and refused action lines. The caption speaker stays `amber-text` by RULES.md 5 (shared with play); Field Notes is the Ocular HUD's |

## Lattice Jack (j1-j4)

| # | Finding | Status | What was done |
| --- | --- | --- | --- |
| J1 | Close's default focus never drawn | **Done** | j1 draws `[Esc] Close` focused (RULES.md 2.2, the hint form); SPEC 1.5 gives the recipe window's `close` the same look |
| J2 | Linked and focused at once: one look hidden | **Done** | j3 draws both: `mint` 2 outline with `link` + `check`, and the bar, brackets and band. SPEC 3.4, 3.6 |
| J3 | Generic modal; 130 px empty | **Done** | The panel fits its content (980 x 598, was 640) and the tunnel takes the rows' own area, so the size never changes; ArcSegments either side light with `GridProgress` (kit element, halo over the scene) |
| J4 | SPEC 3.2: `note('node0')` is safe; `node1` missing | **Done** | The "not verified" item removed; `node1` (`city_loop_check.py:64`) added |

## VERIFY-1, benches entry

| # | Item | Status | What was done |
| --- | --- | --- | --- |
| V1 | No fix round on disk | **Done** | This round |
| V2 | KeyCaps at the label step | **Done** | RULES.md 1.1 on every hint (caption 14 glyph, `white`; words text 400 at 16) |
| V3 | Jack row focus drawn as a glowing outline | **Done** | RULES.md 2.2 (bar, brackets, band) on j2-j4 |
| V4 | `CityHud.cs:401` / `:403` drifted | **Done** | Now :406-408, and cited by method (`Refresh`) because the file is still being edited |
| V5 | Shared bark tree not recorded | **Done** | SPEC 2.4 "Brann's captions" row with RULES.md 5's line |

## Not checked

- Nothing was built or run in Unity. The nested CutFrames, the transparent Button text under `assembly-pin`'s children,
  the ScrollView track styling and `MeasureTextSize` at the bench's 18 px were not seen in UI Toolkit.
- The 1 px `Bracket` is faint at 1280 x 720 on the Jack rows (the bar carries focus): reported in SPEC 5, not changed.
- Contrast was judged by eye, not measured, apart from the shared numbers in RULES.md.
- Only r1, a2 and j2 were checked at 1280 x 720.
- r8's stat preview was worked out by hand from the mod data.
