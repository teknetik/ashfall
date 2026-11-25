# Conversation: target boards and specification

24 November 2026. First round revised the same evening after the independent review (section 9 answers each finding);
**second round (about 23:00) brings the boards into line with the shared rules in [`boards/RULES.md`](../RULES.md)**
(section 8 says rule by rule what was applied; `CHANGES-2.md` lists every finding of that round). **Third round (about
23:45)** answers the two reviewers of the second round: every board was looked at enlarged (not only c05), the contrast
check was run again over the current renders, and what that turned up was fixed (the lease tag now names the home, the
c03 pointer no longer covers a tag, c05 gets a 1280 x 720 check); `CHANGES-3.md` lists each item. Area: talking to
colonists (the subtitle line, who is speaking, the replies, what a reply opens) and bark captions in play. Brief section
7: "Dialogue should remain separate from the Anchor interface. Design an unobtrusive dialogue presentation using
readable subtitles, contextual speaker identification and clearly presented response options." The colonist does not
raise the wrist and the conversation is not a window.

`A` = `unity/AthenHill/Assets/AthenHill`. **Source state of every citation:** the working tree of branch
`claude/ashfall-interface` at HEAD `bca667dff`, plus uncommitted edits. `Scripts/CityHud.cs` changed again at 22:00
and was re-read at 23:00 and again at 23:30 (unchanged since 22:00; the lines cited below still hold: choice bindings
:157, notice :360, radio :362, `closeBtn.text` :380, footer :381-382, dialogue block :393-395, focus start :475,
`UpdateDialogueLayout` :533, `DialogueHeading` :548). `Scripts/Interface/Lattice/OcularHud.cs` changed at 22:01, not
21:42 as round 2 wrote; re-read at 23:30, its cited lines (:214, :228, :249, :259-260) are unchanged. `UI/CityHUD.uxml`
and `Resources/Interface/Ocular.uss` (21:42), `Scripts/GameSession.cs`, `HudPresentation.cs` and `BarkDirector.cs`
(15:02) and `Npc/BarkCaptionView.cs` (19:15) are as the first round read them. These files are under active edit: the
symbol or selector named beside each line number is the reference; the numbers will drift. Nothing in the game was
changed, built or run.

## 0. Files and boards

| Path (this folder) | What |
| --- | --- |
| `png/*.png` | 25 boards at 1920 x 1080 |
| `check/*-720.png` | 1280 x 720 checks of the eight main states (c01, c03, c05, c07, c12, c17, b01, b02; rendered with the `small-window` rules, then scaled 2/3 as the panel scaler does). c05 added in round 3 |
| `check/contrast.json`, `check/contrast-run3.txt`, `check/_bare-*.png` | contrast of every line on 20 boards against the frame under it, on the board and as the game would blend it (section 7), re-run in round 3 over the current renders; the printed summary of that run; the bare renders (frame, falloff, band, hint fill, bench plate) it measured |
| `check/review/hints-*.png` | review crops: the replies, notice and hint row of every c-board stacked (`tools/review_crops.py`) |
| `check/review3/*.png` | round 3: every board's lettering enlarged (c-boards 1.4-1.5x, b-boards 1.6x, b04 1x per strip, d-boards in quarters at 1.9x, the 720 checks 2.2-2.3x; `tools/review3_crops.py`), plus `zoom-home-tag.png` (the lease tag's icon at 6x) |
| `sheet-1.png`, `sheet-2.png` | labelled contact sheets, 3840 wide, 8-bit RGB, each under 25 MB (sizes in `CHANGES-3.md`) |
| `html/*.html`, `conversation.css` | the boards; one sheet on `design/tokens.css` |
| `tools/build_boards.py` | writes and renders every board (every string in it is copied from the data cited below) |
| `tools/prep_backdrops.py`, `tools/prep_realframe.py`, `tools/prep_firstperson.py`, `work/backdrops.json` | the backdrops (section 7) |
| `tools/contrast_check.py`, `tools/measure_dom.py`, `tools/measure_rows.py`, `tools/list_layout.py` | contrast, laid-out rectangles, each reply row's and tag's rectangle at both sizes (round 3, to keep the pointer off lettering), the old interface's rectangles in a native layout file |
| `tools/extract_dialogue.py`, `data/dialogue.json`, `tools/show_nodes.py` | every node, reply and bark with its asset line |
| `tools/make_sheets.py` | the contact sheets |
| `CHANGES-2.md`, `CHANGES-3.md` | the second and third rounds' findings, each done, partly done or rejected |

| Board | State |
| --- | --- |
| c01 | 13:00: short exchange (Linn `again`), keyboard focus on `choice0`, voiced take playing |
| c02 | 13:00: the longest line in the data (Warden Ossa `long_arm`, 335 characters) |
| c03 | 20:30: three replies (Brann `greeting`), counter and bench tags, focus on `choice0`, pointer over `choice1` (resting in the row's free right end, clear of its tag) |
| c04 | The housing lease offer (Linn `housing`): lease tag `home` + "CONTAINER HOME" (`WardHome.displayName`) |
| c05 | The lease refused with 25 cr: shortfall tag and the game's own reason, amber with a warning mark |
| c06 | An errand handed in (Word from the Karaveen): reward notice; the radio line held back (section 1.6) |
| c07 | LowerThird eye-line shot (Mira): first-visit gift notice |
| c08 | Layout check: four replies (`GameSession.MaxChoices`). **Not a reachable story state** (section 1.9) |
| c09 | Larger Text, the longest line |
| c10, c11 | Conversation camera off (Centred over the follow view): the longest reply, unvoiced; c11 at Larger Text |
| c12 | 20:30: keyboard focus on `close`, the last hint (Tab past the last reply); RULES 2.2 brackets |
| c13, c14 | The widest name plate (Warden Ossa, `range` "Safe range practice"); c14 at Larger Text |
| c15 | The real 1:1 conversation framing at 13:00 (legibility worst case, section 7) |
| **c16** | The longest notice found in a conversation (the lease taken, `GameSession.cs:383`) at Larger Text: it fits on one line; the notice wraps when a sentence does not (RULES 4) |
| **c17** | **First person (Centred) at the real 1:1 framing**: Vex at the gate, from the native capture of 22 Nov (section 7) |
| b01 | Bark caption in play beside the quiet Lattice HUD, 13:00 |
| b02 | Bark caption at night, speaker off screen to the left, the longest bark |
| b03 | Bark caption, Larger Text, 13:00 |
| **b04** | **The shared `#bark-caption`, one element with two looks** (RULES 5): in play; at Brann's bench; at Torr's armour bench with Larger Text. The board the benches family cites |
| d01 | Speaker identification before and after meeting (four strips of real frames) |
| d02 | Reply rows: idle, keyboard focus, pointer hover, pressed, **refused (60 ms)**, by day and at 20:30; the four action tags; **the `close` hint idle, hovered, focused, pressed** |
| d03 | Redline at 1920 x 1080 (its falloff numbers are read from `conversation.css` by the build script) |
| d04 | Name plate: take playing, take finished (the plate does not move), unvoiced node, 20:30 |

The empty state does not occur in conversation: every node in the 12 `NpcDefinition` assets has at least one reply with
no condition (checked over `data/dialogue.json`). Replies are never disabled: a reply whose condition fails is not
offered (`DialogueFlow.Choices`, via `GameSession.Choices`, `A/Scripts/GameSession.cs:84`). The only refused action is
the lease (c05, d02). The bark caption's empty state is "not shown" (captions off in Settings, or no bark).

---

## 1. Conversation (CityState.Dialogue)

### 1.1 State, opening and closing

- State `CityState.Dialogue` (`A/Scripts/GameSession.cs:13`). Opened by E on the nearest colonist: `GameSession.Interact`
  (`:178-183`): `Device.Discover("npc:"+id)`, `ActiveNpc`, `dialogueNode = StartNode`, first-visit gift,
  `SetState(Dialogue)`, log, `SpeakDialogue()` (voice, schematic, node gift), `Talked` (field orders, barks).
- Closed by a reply with action `close` (`GameSession.Choose`, `:197-219`, close at `:204`), Esc (`GameSession.Close`),
  or the `close` Button. A `shop` reply goes to `CityState.Shop` (`:203`, Stations area); `fabricator` to the
  colonist's bench or fabricator (`:210-217`); `lease_home` pays and moves on, or stays with a notice (`:205-209`,
  `GameSession.LeaseHome` `:376-386`); any other reply moves to its `next` node (`:218`).
- Layout: `DialogueLayoutRule.Choose` (`A/Scripts/HudPresentation.cs:27-33`) gives `LowerThird` while the conversation
  camera frames in third person (shoulder or eye-line shot, `:31`), else `Centred` (first person `:31-32`, camera off
  in Settings or a fixed review view `:30`). Applied in `CityHud.UpdateDialogueLayout` (`A/Scripts/CityHud.cs:533-546`).
  **Both layouts draw the same block in the same place.** The rule, its ids `lowerThird`/`centred`/`none`
  (`HudPresentation.cs:34`) and the 0.25 s grace (`:20`) are unchanged.

### 1.2 The tree, the code changes and the names that keep their names

Names that stay, on the same elements (tests and tools look them up, `maps/tests-contract.md`): `shade`, `modal`,
`modal-heading` (class), `modal-emblem` (class), `modal-title`, `modal-subtitle`, `close`, `modal-scroll`,
`dialogue-panel`, `dialogue-line`, `dialogue-text`, `dialogue-responses`, `response-heading` (class), `choice0`..`choice3`
(Buttons inside `dialogue-responses`), `modal-notice`, `modal-footer-left`, `modal-footer-right`. Checked users:
`InterfacePresentationTests` (`UxmlKeepsTheNamesTheHudBinds`, `:214`), `SalvageShopTests`, `GameplayV2Batch2`,
`check_home_journal_native`, `check_lattice_device_native`, `check_lattice_navigation`, `check_inventory_redesign`,
`check_ui_reference`, `check_playtest_ui_native.py:131` (reads `modal-footer-right` in the locker only).

The tree while in Dialogue (new elements in **bold**, all `picking-mode="Ignore"` except `close` and the choices):

```
#shade.dialogue-lower-third | #shade.dialogue-centred
  #modal                         (the .panel chrome off under both classes)
    **cv-falloff**               plain image, first child: drawn first, behind everything
    .modal-heading               row, centred
      .modal-emblem              restyled; shows its one child **OcularDiamond** (tone cyan), its diamond.png off
      #modal-title               NAME
      **cv-sep**                 Label "//"
      #modal-subtitle            moved here by code while in Dialogue (moved back on exit)
      **cv-voice**               absolute, left 100 %: AshfallIcon "speaker" + LineMeter
    #modal-scroll                sized to its content (rules below)
      #dialogue-panel            column, align-items centre
        #dialogue-line > #dialogue-text
        #dialogue-responses      width set by code from the widest row
          .response-heading      display none
          #choice0..3            Button text = the reply label (unchanged); children: **cv-mark** (OcularDiamond,
                                 inner off), **cv-bar**, **Bracket** (length 8, line 1, cyan, halo), **cv-tag**
                                 (AshfallIcon + Label), all absolute
    #modal-notice                Label, wraps; its AshfallIcon child (info / warning) absolute at the first line
    **cv-hints**                 row, the game's order, the way out last (RULES 1.2):
      **cv-hint first**          [KeyCap "Tab"] [Label "Select"]
      **cv-hint**                [KeyCap "Enter"] [Label "Confirm"]
      #close                     moved here by code while in Dialogue (class cv-hint button); children
                                 **KeyCap "Esc"**, **Label "Close"**, **Bracket** (length 6, line 1.5, cyan-bright,
                                 halo; shown on :focus)
    .modal-footer                display none under both dialogue classes
```

| File (symbol, line as read) | Change |
| --- | --- |
| `A/UI/CityHUD.uxml` (`#shade` :153, `#modal` :154, `.modal-heading` :155, `modal-subtitle` :156, `modal-scroll` :158, `dialogue-panel` :160, `modal-notice` :316, `.modal-footer` :317) | Add `cv-falloff` as the first child of `modal`; `cv-sep` and `cv-voice` (with its icon and LineMeter) at the end of `.modal-heading`, after `close`; `cv-hints` (two `cv-hint` rows of KeyCap + Label, the first with class `first`) after `modal-notice`. Existing elements keep their names and their places in the authored tree (stations use the same `modal`). The new elements are `display: none` outside the two dialogue classes (`Station.uss`: `#modal .cv-falloff, .modal-heading .cv-sep, .modal-heading .cv-voice, #modal .cv-hints { display: none; }`, shown again under `#shade.dialogue-lower-third` and `#shade.dialogue-centred`), so stations never see them. |
| `A/Scripts/CityHud.cs`, new `ArrangeDialogueTree(bool on)`, called in `Refresh` right after `UpdateDialogueLayout()` (:390) | Idempotent (a field remembers the last value). **On** (State is Dialogue): move `modal-subtitle` into `.modal-heading` after `cv-sep`; move `close` into `cv-hints` as its last child and add class `cv-hint button`; set `close.text = ""` and show its three children (`KeyCap "Esc"`, Label "Close", `Bracket`, created once in `Start`, `display: none` otherwise); give each `choiceN` its children once (`cv-mark`, `cv-bar`, `Bracket`, `cv-tag`). Register `FocusInEvent` on each choice and on `close` to call its Bracket's `PlayLock()` (RULES 2.2 motion). **Off** (any other state): put `modal-subtitle` back at `modal.IndexOf(heading) + 1`, put `close` back as the last child of `.modal-heading` without the hint classes, hide its children. `Find("close")` and every `root.Q` keep working (same names, same panel). Tab order follows the tree (`UiNavigation.TabStops`), so it becomes `choice0`..`choiceN`, then `close` (today `close` comes first: the native layout file of 22 Nov lists `modalTabStops` `close, choice0, choice1`). |
| `A/Scripts/CityHud.cs:380` (`closeBtn.text = …`) | Add a first case: `session.State == CityState.Dialogue ? ""` (the children carry "Esc" and "Close", the same words as "Close · Esc"). Other states unchanged. No test or tool reads the close Button's text (searched `unity/tools` and `Tests/Editor` for "Close · ", "Back · Esc", "Revert · Esc"). |
| `A/Scripts/CityHud.cs:381-382` (footer text) | Unchanged; `.modal-footer` is hidden under both dialogue classes, so the hint row is the only source of key hints. The hint words are the footer's words ("Tab · Select     Enter · Confirm", :382) in RULES 1.1's form. |
| `A/Scripts/CityHud.cs:391-395` (dialogue block; choice loop :395; the Buttons are bound once at :157, `Bind("choice"+i, () => session.Choose(index))`, unchanged) | Keep `b.text = choices[i].label` (tests and native checks read the Button text). For each shown choice set the tag from `choice.action` (section 1.3; the lease tag reads `session.Home?.displayName`, `GameSession.cs:369`, and shows the icon alone if there is no home), place it at `28 + measured label width + 14` (measure with `TextElement.MeasureTextSize`, as `CharacterLoadoutPanel.cs:366` does; `LatticeShell.cs:752-754` notes it can answer in panel pixels), and set `dialogue-responses` width to the widest row clamped 420..640 (760 with Larger Text or `small-window`). A row wider than that maximum wraps its label (at most two lines, `.af-wrap`) and grows (RULES 4); no reply in the data does (the widest, c11, fits). |
| `A/Scripts/CityHud.cs:533-546` (`UpdateDialogueLayout`; shade class :543, `Hold` :544) and `:342` (hosting) | Toggle class `dialogue-centred` on `#shade` while `Layout == Centred` (today only `dialogue-lower-third` exists). Hold the modal in **both** dialogue layouts: `windowLayout.Hold(modal, Layout != DialogueLayout.None \|\| modalHosted)` at :544 and `hosted \|\| Layout != DialogueLayout.None` at :342. The saved `modal` offset (`HudWindowLayout`, created at :80, key `AthenHill.HudLayout.v1.modal`, shared by every station window) then never moves the conversation, and the block cannot be Ctrl-dragged; stations keep their offset and their drag. |
| `A/Scripts/CityHud.cs:548-555` (`DialogueHeading`) | Use the name plate (name in capitals, `NamePlateSubtitle(role, title)`) in both layouts. Today Centred shows the mixed-case name and the topic only (:552). |
| `A/Scripts/CityHud.cs:362` (radio) | `Show("radio", radioUp && session.State != CityState.Dialogue)`. The line is not lost: `RadioQueue.Tick` runs its clock only in Play (`A/Scripts/RadioQueue.cs:84-86`), so the held line shows for its full time when the conversation closes. No test or tool reads `#radio` visibility during Dialogue (checked: `check_hall_district_city_loop.py:265` reads it in quiet play, `check_showcase_interface.py:47` takes the maximum of `topCentre.depth` over play samples, `check_showcase_weather.py:119` reads the session's radio data, not the element). |
| `A/Scripts/CityHud.cs:602, 615` (`HudFrame` / `OcularFrame` `lowerThird`) | True for any open dialogue (`Layout != None`), so the HUD gives way in Centred too (question 1; c17). The QA read-outs keep their names: `dialogueLayout` (:627); `shadeDimmed` (:628) keeps its formula but no longer means a visible dim (the shade is transparent in both layouts): tell the QA owner. |
| `A/Scripts/CityHud.cs` (new handler) | Subscribe to `GameSession.SoundRequested` (`GameSession.cs:74`): while in Dialogue, an `Unavailable` cue in the same frame as a notice adds class `refused` to `modal-notice` until the notice text changes, and class `refused` to the focused choice for `press` 60 ms (RULES 3, section 1.4). |
| `A/Scripts/NpcAgent.cs` (`Speak` :35-56, `StopSpeaking` :58) | Read-only `Speaking` (`voiceSource && voiceSource.isPlaying`) and `SpeechProgress` (`time / clip.length`) for the voice indicator. No behaviour change. |
| `A/Resources/Interface/Station.uss` (new; ARCHITECTURE 8, the conversation and stations package's sheet) | Every rule in section 1.4 under `#shade.dialogue-lower-third` and `#shade.dialogue-centred`, including: `#modal` loses its `.panel` background, border and padding; `.modal-footer { display: none }`; `#modal-scroll { flex-grow: 0; flex-shrink: 0; max-height: none; }`, its `.unity-scroll-view__content-viewport { flex-shrink: 0; }` and `.unity-scroller { display: none; }` so the ScrollView is as tall as its content and the block grows upward from `bottom: 40`; `#choice0 { margin-top: 0 }`; `.cv-hint { margin-left: 24px }`, `.cv-hint.first { margin-left: 0 }` (USS has no sibling combinator); the band as `background-image` on the choices' `:focus` and `:hover` (below); the emblem: `.modal-emblem > .oc-diamond { display: none; }` everywhere, and under the dialogue classes `.modal-emblem { background-image: none; width: 12px; height: 12px; }` with its `OcularDiamond` child (created once by `CityHud`, tone cyan) shown, so the existing marker is restyled and no second one is added. Remove the old dialogue rules as this lands (ARCHITECTURE 5: replace, do not layer): `A/UI/CityHUD.uss:132-134, 813-831`, `A/UI/LatticeTerminal.uss:128-150, 161`. |

**The reply band is the Button's own background.** UI Toolkit draws a Button's text before its children, so a band
drawn as a child would cover the label. The band is a stretched texture set as `background-image` on the choice
Button itself (`-unity-background-scale-mode: stretch-to-fill`): under `:focus` at full strength, under `:hover`
through `-unity-background-image-tint-color: rgba(255, 255, 255, 0.45)`. The other children (mark, bar, brackets, tag)
never overlap the label: the mark and bar sit in the 28 px left padding, the brackets on the corners, the tag after the
measured label. The `close` hint's focus fill is a flat `background-color` (`--af-bg-raised`) on the Button, at 0.45 of
it while hovered.

**KeyCap and Bracket tones by state.** A drawn element reads its tone from `--af-tone` through `customStyle`, which does
not inherit (KIT pitfalls), so the state rules set `--af-tone` on the KeyCap or Bracket element itself:
`#close:focus > .af-keycap` white, `#close:hover > .af-keycap` cyan, `.cv-reply.refused > .af-bracket` amber.

**Checked in the stations' favour:** `modal-subtitle` and `close` return to their authored places on any other state,
so counters, benches, loot and the locker see the tree as authored. `PackPanelTests.cs:571-575` forbids a descendant
`.modal-heading` rule under `#modal.anchor-app`; the dialogue rules are scoped to `#shade.dialogue-*`, which never
holds the Anchor-hosted modal.

### 1.3 Content

| Shown | Source |
| --- | --- |
| Speaker name, in capitals | `NpcDefinition.displayName` (`A/Scripts/NpcDefinition.cs:45`), e.g. `Data/npc_linn.asset:16` "Linn", `npc_ossa.asset:16` "Warden Ossa" (the longest, 11 characters), `npc_vex.asset:16` "Vex" |
| "//" between name and role | the separator concepts 1 and 2 write ("MISSION // ACTIVE", "TIR // THE WARD"); a fixed Label, not data |
| Role · topic | `DialogueLayoutRule.NamePlateSubtitle(role, node.title)` (`HudPresentation.cs:37-43`; a topic equal to the role is left out, so Vex's plate reads "Free Column guard", `npc_vex.asset:17, :20`); role `npc_*.asset:17`; topic = node `title`. **The widest plate** is Warden Ossa's `range` node: "WARDEN OSSA // West Gate watch · Safe range practice" (`npc_ossa.asset:16-17, :184`), 577 px with the voice indicator at 1920 x 1080 and 701 px at Larger Text (measured, `tools/measure_dom.py`, c13, c14), within the 1200 / 1320 px block. Ossa's "West Gate watch · Industrial machines" (`:167`) is one character shorter. Longest role · topic by characters: "Elder of the hill · Word from the Karaveen" (42, `npc_linn.asset:17, :25`; c06) |
| Emblem | the nametag marker for a met colonist: `OcularDiamond` (`A/Scripts/Interface/Lattice/OcularMarks.cs:207`), tone cyan as the nametag sets it (`OcularHud.cs:214, :249`) |
| Voice indicator (speaker icon + take progress) | shown while `NpcAgent` plays `node.voice` (`NpcAgent.cs:35-56`); progress `voiceSource.time / clip.length`. Absent for an unvoiced node (`voice` empty: Daro `greeting` `npc_freight_daro.asset:23`, Linn `berms` `npc_linn.asset:210`, Pell's freight nodes). Linn's `housing` take runs 28.2 s (AGENTS.md, Linn's voice row) |
| The line | `DialogueNode.text` via `GameSession.Dialogue` (`GameSession.cs:81`), set in `CityHud.cs:393`. Boards: Linn `again` `npc_linn.asset:60`; Ossa `long_arm` `npc_ossa.asset:100`; Ossa `range` `:185`; Brann `greeting` `npc_brann.asset:216`; Linn `housing` `npc_linn.asset:226`; Linn `housing_leased` `:243`; Linn `letter_take` `:26`; Linn `berms` `:209`; Linn `greeting` `:37` (d01); Mira `greeting` `npc_mira.asset:43`; Pell `greeting` `npc_pell.asset:28`; Daro `greeting` `npc_freight_daro.asset:22`; Vex `greeting` `npc_vex.asset:21` |
| Replies | `GameSession.Choices` (`:84`), at most `MaxChoices = 4` (`:82`), filtered by `requires`. Labels: Linn `again` `npc_linn.asset:64,70,76`; Ossa `long_arm` `npc_ossa.asset:104,110`; Ossa `range` `:189,195`; Brann `greeting` `npc_brann.asset:220,226,232` (the bench reply requires `pistol`); Linn `housing` `npc_linn.asset:230,236`; Linn `housing_leased` `:247`; Linn `letter_take` `:30`; Linn `berms` `:213,219`; Mira `greeting` `npc_mira.asset:47,53`; Pell `greeting` `npc_pell.asset:32,38,44,50` (`:56` is the fifth); Daro `greeting` `npc_freight_daro.asset:32,38` ("What would pump seals do for the caravan?" is the longest label, 41 characters); Vex `greeting` `npc_vex.asset:25,29` |
| Tag: counter | `action == "shop"`: `trade` icon + the counter's `ShopProfile.title` (`NpcDefinition.cs:15`): "Salvage" `npc_brann.asset:559`, "Basic General" `npc_mira.asset:76` |
| Tag: bench | `action == "fabricator"`: `bench` icon + `ActiveNpc.workbench.title` (`A/Scripts/Crafting/CraftingStationMarker.cs:11`). **Traced:** Brann's `NpcAgent.workbench` (`A/Scenes/AthenHill.unity:509491`) is fileID 1560715242, title "Salvage workbench" (`:539747`); Torr's (`:192126`, his agent holds `npc_torr`, guid `0ff30bc6…`) is fileID 242023298, title "Armour bench" (`:82033`), the tag his replies "Let's build it." (`npc_torr.asset:145`) and "Show me the plate." (`:173`) show |
| Tag: lease | `action == "lease_home"`: the `home` icon + the home's name in capitals, **"CONTAINER HOME"**: `WardHome.displayName` (`A/Scripts/Home/WardHome.cs:11`; serialized "Container home" in `A/Prefabs/WardBuildings/WallHomeP.prefab:1164`, not overridden in the scene), read through `GameSession.Home` (`GameSession.cs:369`); the same form as the counter and bench tags (icon + the place's title). Round 3: the icon alone drew only 12 x 8 px at 16 (its paths span 18 x 12.5 of the kit's 24-unit box) and did not read (`check/review3/zoom-home-tag.png`); the price is still left out, it is already in the label "I'll take the lease (40 credits).", `npc_linn.asset:230`. When `ShopModel.Credits` (`A/Scripts/ShopModel.cs:10`) is under `WardHome.leasePrice` (`A/Scripts/Home/WardHome.cs:13`, 40): `warning` icon and "Need 15 more" in amber, the shortfall worded and computed as the game's refusal does (`GameSession.cs:380`, `price - Shop.Credits`). The reply is not disabled (the game offers it and refuses it, RULES 3 "refused at the moment"), so it keeps its KeyCap-free row and its focus |
| Tag: close | `action == "close"`: `close` icon + "Close" (the word the `close` Button uses, `CityHud.cs:380`) |
| Notice line | `session.notice` in `modal-notice` (`CityHud.cs:360`). Boards: "Mira gives you 2 × Field Bandage." (`GameSession.FirstVisitGift`, `:194`; gift `npc_mira.asset:86-87`; name `Data/CityCatalog.asset:1609`); "Reward: 20 credits." (`FieldOrders.Reward`, `A/Scripts/Orders/FieldOrders.cs:304-320`; errand `Data/Crafting/WardFieldOrders.asset:401, :423`); "The lease is 40 credits. You need 15 more." (`GameSession.cs:380`; with 25 cr, the starting purse `CityCatalog.asset:15`); **the longest found**, "Lease taken for 40 credits. The rust-red container home on the south wall, behind the Nanofab yard, is yours." (`GameSession.cs:383`, 108 characters; shown with the next node, `housing_leased`, c16). Other notices that can arrive in Dialogue and were read: the node gift (`:802`), a full pack (`:195`), a discovered schematic (`:799`, `CraftingText.Discovered`), field-order notices (`FieldOrders.cs:75, 154, 156, 168, 257, 266, 301`); none is longer than the lease notice in the current data, and any longer one wraps |
| Key hints | [Tab] Select, [Enter] Confirm (`CityHud.cs:382`, the footer's words), [Esc] Close (`:380`; the `close` Button itself, the way out, last) |

### 1.4 Layout at 1920 x 1080 (d03)

One block, bottom-centred, no window chrome, no shade. Tokens from `design/tokens.css`. Rectangles measured on the
boards (`tools/measure_dom.py`). Letter-spacing is written in USS as tracking x 100 / size (RULES 7).

| Element | Size and place | Type / colour / line |
| --- | --- | --- |
| `#modal` | absolute, `left: 50%`, `width: 1200` (`margin-left: -600`), `bottom: 40`; column, centred. Larger Text 1320, `small-window` 1360. c05 (the tallest reachable normal-size state): [360, 739, 1200 x 301] | no background, no border |
| `cv-falloff` | absolute in `#modal`: left/right -300, top -140, bottom -70; elliptical, centre at 52 % height | `--af-color-halo`; board alpha (sRGB) by day 0.72 at the centre, 0.66 at 56 % radius, 0.50 at 78 %, 0 at the edge; at 20:30 0.50, 0.46, 0.35, 0. Day/night factor from the same source as the HUD's corner falloff (ARCHITECTURE 4.2). Author the texture for linear blending (KIT: board 0.84 → game 0.952); the in-game alpha is higher than the board's. It reaches 70 below the block and 300 either side, so the hint row has at least 24 of falloff round it (RULES 7) |
| `.modal-heading` | row, height 29 (36 Larger), centred on name + role; c05 [789, 739, 342 x 29] | emblem 12 x 12 (15 Larger), margin-right 10; `modal-title` `--af-type-value-size` 22, caps 600, tracking 1.5 px (USS `letter-spacing: 6.8px`), `amber-text`; `cv-sep` "//" caps 500 at the body step, `cyan`, margin 0 10; `modal-subtitle` `--af-type-body-size` 18, text 500, `white-dim` |
| `cv-voice` | **absolute**, `left: 100%`, top/bottom 0, margin-left 14: hangs off the plate's right end and never moves it | `speaker` icon 16 (20 Larger) `cyan`; `LineMeter` 56 x 2 (track `cyan-faint`, fill `cyan`), margin-left 6 |
| `dialogue-text` | margin-top 10, width 1100 (Larger 1200, `small-window` 1240), wraps, centred | `--af-type-heading-size` 24, text 500, `white`, halo; line box 1.2 (28.8) |
| `dialogue-responses` | margin-top 18; width = widest row measured by code (min 420, max 640; 760 Larger / `small-window`); centred | — |
| `choiceN` row | height 38 (Larger 46, `small-window` 44), 2 apart (`#choice0` 0); padding 0 16 0 28 | label `--af-type-title-size` 20, text 500, `white-dim`, halo; mark: `OcularDiamond` inner off, 9 x 9 at x 7, `cyan-dim`; tag 14 after the label: icon 16 (`cyan`; `white-dim` for close; `amber-text` when short), 6, caption 14 caps 500, tracking 0.42 px (USS `3px`), `white-dim` (`amber-text` when short) |
| row `:focus` (RULES 2.2) | — | the mark gives way to the bar 2.5 x 20 `cyan-bright` (`--af-line-focus`) at x 9; band texture as the Button's `background-image` (`backing-raised` 0.82 at the left, 0.6 at 62 %, 0 at the right); `Bracket` length 8, line 1, `cyan`, `halo="true"` (the dark under-stroke keeps the 1 px corners legible where the band has faded, over the scene); label `white` |
| row `:hover` (pointer) | — | label `white`, mark `cyan`, band texture tinted to 45 %; no bar, no brackets |
| row `:active` (`press` 60 ms) | — | label `cyan` at opacity 0.8 (RULES 2, 2.2), bar 4 wide `cyan` |
| row `.refused` (`press` 60 ms, the lease refused) | — | brackets and bar `amber` (the row's outline, RULES 3); then back to the focus look. The reason is the notice line |
| `modal-notice` | margin-top 12, a Label with `white-space: normal`, `max-width` 1100 (1200 Larger, 1240 `small-window`), centred in the column, text left-aligned, padding-left 24 (28 Larger and `small-window`) for its icon; wraps, never cut, never an ellipsis (RULES 4); c16 [360, 958, 1200 x 28] at Larger Text, one line | icon 16 (20), absolute left 0, top 2.8 (Larger 3.8, `small-window` 3.2: centred on the first line box), `info` `cyan` or, with class `refused`, `warning` `amber`; text `--af-type-body-size` 18, text 500, `white` (refused `amber-text`), halo, line box 1.2 |
| `cv-hints` (RULES 1.1) | margin-top 14, height 32 (40 Larger and `small-window`: it holds a focusable hint), centred row; c05 [801, 1008, 319 x 32], c09 [774, 1000, 372 x 40] | each hint: `KeyCap` (22 high, min 22 wide, 5 side padding, line 1.5 `white-dim`, radius 2, no fill, `halo="true"`; glyph caps 600 at the caption step 14, `white`; 28 high and glyph 18 at Larger Text and `small-window`) + 8 + the word in the **text face 400** at the count step 16 (20 Larger), as the game writes it, **`white`** (only the falloff is behind it), halo; **24 from the end of one word to the next cap** (`.cv-hint` margin-left 24, `.cv-hint.first` 0) |
| `close` in `cv-hints` (the way out) | class `cv-hint button`: padding 0 8, margin-left 16 (16 + 8 = the 24 between hints), height 32 (40), no border, radius 0; c05 [1027, 1008, 93 x 32] | idle: no fill; `:hover`: KeyCap outline `cyan`, fill `bg-raised` at 0.45 (`rgba(11, 38, 43, 0.315)`), word `white`; **`:focus` (RULES 2.2, c12)**: `Bracket` length 6, line 1.5, `cyan-bright`, halo, on the border box; fill `--af-bg-raised`; KeyCap outline and glyph `white`, word `white`; `:active`: glyph and word `cyan` at 0.8 |

The block grows upward from `bottom: 40`: c05 tops out at y 739 (d03); Ossa's 335 characters at Larger Text at y 684
(c09). The conversation camera puts the colonist's head at viewport (0.667, 0.64)
(`A/Scripts/Camera/ConversationFraming.cs:28`), y 389: clear of the block in every case. In first person (c17) Vex's
face is at y 120-280 and the block starts at y 801.

### 1.5 Interaction

- Keys (unchanged): focus starts on `choice0` (`CityHud.cs:475`); Tab / Shift+Tab cycle the modal's Buttons in tree
  order (`CityHud.GuardNavigation` :221-235, `UiNavigation.TabStops` / `Cycle`): `choice0`, `choice1`, …, then
  `close` (now last in the tree, the last hint, c12), then `choice0` again. Enter (or Space) chooses; Esc closes
  (`GameInput.Cancel` → `GameSession.Close`). Arrow keys: whatever UI Toolkit's focus navigation does today (not
  verified); no number keys (maps/input-modality.md section 8). Checked again in round 3 against the code: the
  screen's actions are the choice Buttons (bound at `CityHud.cs:157`, text set at :395), `close` (:380) and Tab / Enter
  (the footer, :382); every one is on the boards, by the same key and by pointer.
- Pointer (the cursor is free in any window): hover a row, click to choose; click [Esc] Close to leave. Hover does not
  move keyboard focus (c03, d02). A row's whole width is the hit area; the `close` hint's hit area is its padded box.
- Focus is always a shape (RULES 2): on a reply the bar replaces the diamond, plus brackets and band; on `close`, which
  has no room for a bar, the brackets carry it, with the fill and the white KeyCap. Pointer hover is a weaker form
  (no bar, no brackets). There is no selection state in a conversation (no current item), so nothing else uses a
  look of its own.
- Which hints drop when the row is too short (RULES 1.3): `Esc Close` is class A (never drops), `Enter Confirm` class
  D (keys already shown on a button: the reply itself), `Tab Select` class E (navigation, first to drop). The row is at
  most 372 px at Larger Text inside a 1320 px block (`small-window` uses the same hint sizes in a 1360 px block), so
  nothing drops at any size the game runs.

### 1.6 States

Opening node voiced or not; 1 to 4 replies; keyboard focus on any reply or on `close`; pointer hover on another row or
on `close`; pressed; refused (60 ms, the lease); notice (gift, reward, lease taken, schematic learned
`GameSession.cs:799`, refusal); lease short of credits (tag) and refused (notice); Larger Text; `small-window`; day and
night falloff; Centred in first person (c17). A reply never shows disabled.

- **Voice take finished** (d04 strip 2): the indicator fades out (`panel-fold` 160 ms; Reduced Motion 100 ms) and stays
  out until the next voiced node. It is absolute, so the name and role do not move (with it in the flow they would jump
  about 46 px left mid-read, e.g. when Linn's 28.2 s housing take ends).
- **Radio lines and notices that arrive during a conversation.** Field orders react to the conversation in the same
  frame it opens (`Talked`, `GameSession.cs:182`). Handing in the Karaveen letter (c06) calls
  `session.Radio(give.completeLine, "Linn", …)` (`FieldOrders.cs:166`, line `WardFieldOrders.asset:414`), and reporting an
  order to Brann can radio Warden Ossa's completion (`FieldOrders.cs:266`). Today `#radio` would show at the top centre
  (`Ocular.uss:64-68`, `#hud.ocular #radio`, top 108) during the conversation, a second line from someone who may be
  standing in front of you. **New rule: `#radio` is hidden while in Dialogue** (section 1.2); the line waits, unchanged,
  and shows for its full time when play resumes. Notices (`session.notice`) show in `modal-notice` inside the block, as
  today (the HUD's `#notice` is already hidden in any modal state, `CityHud.cs:360`). The errand has no completion voice
  (`WardFieldOrders.asset:401-424` has no `completeVoice`, so `FieldOrders.Voice` returns at `:124`), so nothing plays
  over Linn's node voice there; an order's `completeVoice` (`FieldOrders.cs:266`) would, and is left as it is.

### 1.7 Motion (ARCHITECTURE 3.4 scale; tokens in `tokens.json`)

| Step | Normal | Reduced Motion |
| --- | --- | --- |
| Conversation opens | `#modal` fades in and rises 8 px, `notice-in` 200 ms; the camera's own 0.6 s blend (`ConversationCamera.cs:46`) runs alongside; the block does not wait | fade 120 ms, no rise (the camera cuts already) |
| Next node | old line and replies fade out `press` 60 ms, new ones fade in `select` 140 ms | cut |
| Focus moves (reply or `close`) | `Bracket.PlayLock()` (closes in from 8 px, `select` 140 ms); band or fill fades `hover` 90 ms | lands at once; band cut |
| Pressed | `press` 60 ms | 60 ms |
| Refused (the lease) | brackets and bar `amber` for `press` 60 ms | 60 ms (a colour, not a movement) |
| Notice appears | `notice-in` 200 ms fade | 120 ms fade |
| Voice indicator | progress written 4 times a second, no easing; fades out `panel-fold` 160 ms when the take ends | the same fill; 100 ms fade |
| Close | cut: `SetState` is instant and play resumes in that frame; a held radio line fades in with the HUD's own `notice-in` | cut |
| Layout change within the 0.25 s grace | none: both layouts draw the block in the same place, held in place | none |

### 1.8 Sound (cue names from `audio/out` and `audio_elevenlabs/`)

| Event | Cue |
| --- | --- |
| Keyboard focus moves between replies or onto `close` | `system_move` (round-robin `_b`..`_d`). Pointer hover: silent |
| Reply or `close` chosen | `system_select` |
| Lease refused | the existing `CitySoundCue.Unavailable` (`GameSession.cs:380`), nothing added |
| First-visit gift, lease taken | the existing `CitySoundCue.Trade` (`GameSession.cs:194`, `:384`), nothing added |
| Any other notice appearing in conversation (reward, schematic) | `lattice_notice`, only when no `CitySoundCue` fired in the same frame |
| Open / close | none: the voice and the music duck (`A/Scripts/CityAudio.cs:221`) carry it |

### 1.9 What changes and what is kept

Changes: no window chrome and no dark shade in either layout (the scene and eye contact stay); one bottom-centred block
for both layouts, held in place; subtitle 24 px centred, replies as a compact left-aligned column under it; speaker name
in amber capitals with the met-colonist diamond, "//" and role · topic; a voice indicator that never moves the plate;
tags that say what a reply opens or that it ends the talk; refusals in amber with a warning mark and a 60 ms amber
outline on the reply; key hints in the shared form of RULES 1 with `close` as the last hint and the station focus look
of RULES 2.2; a notice line that wraps; the HUD gives way in Centred too (question 1); radio lines wait until the
conversation closes (question 2); a soft falloff texture instead of a panel.

Kept: every state, key, transaction, element name and the choice Buttons' text; the layout rule and its ids; the
conversation camera; replies hidden when their condition fails; the notice text as the game writes it; stations' tree,
drag and saved offset.

Removed on purpose: Ctrl-dragging the conversation (it used the `modal` offset that every station shares, so a dragged
merchant window moved first-person subtitles, and dragged low it cut the block off).

Data note, not changed: Pell's `greeting` authors five replies (`npc_pell.asset:32-56`). If all three freight conditions
held, `MaxChoices` would drop "Take care.". It cannot happen now: the seals need the conflict flag
(`A/Scripts/Berms/FreightPoint.cs:62`) and only one first delivery is set (`A/Scripts/Berms/FreightInvestigation.cs:209`),
so at most three of Pell's replies show at once. No colonist shows more than three replies in the reachable story; c08
is a layout check.

---

## 2. Bark captions (CityState.Play, and at the benches)

### 2.1 State, showing and hiding

`BarkDirector.Tick` shows `BarkCaptionView.Show(DisplayName, line)` while a bark plays in Play
(`A/Scripts/Npc/BarkDirector.cs:132`) and hides it when the caption time ends (`BarkRules.CaptionSeconds`, `:225`) or
captions are switched off (Settings › Sound › Bark captions, `:46-52`); a window cancels the bark. Speaker name:
`NpcBarker.DisplayName` (`A/Scripts/Npc/NpcBarker.cs:38`), upper-cased by `BarkCaptionView.Show`
(`A/Scripts/Npc/BarkCaptionView.cs:38`). At the benches the same element shows Brann's and Torr's lines:
`BenchVoice.cs:99` (`caption.Show(speaker.definition.displayName or "Brann", text)`) and `BenchTutor.cs:238`
(`caption.Show("Brann", text)`).

### 2.2 The shared element `#bark-caption`: one element, two looks (record for the benches family)

**Cite as: conversation SPEC 2.2 and board b04; the shared numbers are `boards/RULES.md` section 5, which this section
follows exactly.** The same `#bark-caption` shows in play (the Lattice, no plates, ARCHITECTURE 4.2) and at the Steady
Hands and armour benches (a station plate). It is one tree whose look follows `.assembly-open`.

**Tree** (`A/UI/CityHUD.uxml:137`; names `bark-caption`, `bark-speaker`, `bark-text` kept: `OcularHudTests.cs:368, 372`,
`check_linn_voice_native.py:129`, `check_showcase_npc_life.py:53`, all looked up by name, so nesting is safe):

```
#bark-caption
  bark-falloff   plain image (stretched texture), first child, absolute
  bark-plate     CutFrame, absolute, top 0, bottom 0; display none outside .assembly-open
  bark-head      row: AshfallIcon "back" (class bark-chevron), #bark-speaker, AshfallIcon "forward" (bark-chevron)
  #bark-text
```

**Code** (`A/Scripts/Npc/BarkCaptionView.cs`, `Bind` :15-33, `Show` :36-40): `Show(string who, string text, int side =
0)`; side -1 / 0 / +1 shows the left chevron, none, or the right one. `BarkDirector.cs:132` passes the speaker's side
(viewport x from the world camera; behind the camera, the sign of the bearing); the two bench callers keep their
two-argument calls (side 0). Once per `Show`, measure the line in the size the current look uses (20 in play, 18 at the
bench; 25 / 23 with Larger Text): `MeasureTextSize(text, 760, AtMost, 0, Undefined)` gives `w`; set `bark-falloff` left
and right to `(760 - w) / 2 - 200` (negative reaches past the strip) and `bark-plate` width to `min(w + 64, 760)`,
centred (left `(760 - width) / 2`). `Bind`'s fallback builder (:19-26) creates the same children. Visibility stays an
inline `style.display` on the box (`Show` :39, `Hide` :41; tests read it).

| | In play (`Ocular.uss`, Ocular HUD owner; b01-b03, b04 strip 1) | At a bench (`.assembly-open`, `A/Data/Assembly/AssemblyHud.uss`, benches owner; b04 strips 2, 3) |
| --- | --- | --- |
| Place | `left: 50%; width: 760px; margin-left: -380px; bottom: 214px` (`Ocular.uss:345`), above the prompt (`bottom: 150`) | `.assembly-open #bark-caption { bottom: auto; top: 68px; }` **verbatim** (`AssemblyHud.uss:9`, `AssemblyBenchTests.cs:369-376`); the strip 760 wide in the covered rectangle (580, 68, 760, 84); Larger Text (580, 68, 760, 92) |
| Backing | `bark-falloff`: 200 beyond the line each side, top -52, bottom -46, elliptical, `--af-color-halo`; board alpha by day 0.72 at the centre, 0.70 at 50 % radius, 0.60 at 72 %, 0 at the edge; at 20:30 0.46, 0.45, 0.38, 0; day / night factor from the HUD's corner falloff source; texture authored for linear blending. `bark-plate` hidden. b02 [468, 770, 984 x 142]; b03 [447, 759, 1026 x 153] | `bark-plate`: `CutFrame cut="8" line-weight="1" tone="amber-dim/0.7" fill="bg-panel"`, as wide as the line + 32 each side (at most 760), centred on x 960; `#bark-caption` padding top 8 (6 Larger Text) and bottom 8 (5), so one line is 59 high (8 + 18 + 3 + 21.6 + 8) and two lines 80 (Larger: 65 and 92). b04: Brann [722, 428, 477 x 59], Torr at Larger Text [765, 788, 390 x 65]. `bark-falloff` and both chevrons `display: none` |
| Speaker | caption 14 caps 500, tracking 1.5 px (USS `letter-spacing: 10.7px`), `amber-text`, the halo; `flex-shrink: 0; white-space: nowrap` (ARCHITECTURE 5: no collapse in the row); head row 18 high (23 Larger Text) | the same size, tracking and tone, with `af-glow-amber` instead of the halo |
| Chevron | `back` / `forward` 16 (20 Larger Text) `amber-text`, margin 0 6, only on the side the speaker is off screen | hidden |
| Line | `bark-text`: margin-top 2, width 760, centred, at most two lines, text face 500 at the **title size 20** (25 Larger Text, 24 `small-window`), `white`, the halo | text face 500 at the **body size 18** (23 Larger Text), `white` with `af-glow-white`, width 720 (wraps at 720), centred, margin-top 3 |
| In / out | `notice-in` 200 ms fade (Reduced Motion 120 ms); out `panel-fold` 160 ms (100 ms); the chevron switches sides without movement; no UI sound | the same |

**Specificity** (RULES 5): `Ocular.uss` writes the in-play rules as `#hud.ocular #bark-caption …` (two ids). A bench
rule must carry the same prefix to win: `.assembly-open #hud.ocular #bark-caption .bark-plate { display: flex; }`,
`.assembly-open #hud.ocular #bark-caption .bark-falloff, .assembly-open #hud.ocular #bark-caption .bark-chevron
{ display: none; }`, and the `bark-text` size, as `Ocular.uss:350` already does for the position.

**The line for the benches SPEC** (benches SPEC 2.4, row "Brann's captions"; RULES 5 gives the same words; round 3
found it written there by the benches family, `boards/benches/SPEC.md:340`): "One element with two looks,
`boards/RULES.md` section 5: in play it has the falloff and chevrons and no plate; under `.assembly-open` the plate
shows and the falloff and chevrons are hidden."
The benches boards (a1, a2, a9) already draw the bench look; their tracking 1.4 px becomes RULES 5's 1.5 px.

### 2.3 Source files and names

| File (symbol, line as read) | Change |
| --- | --- |
| `A/UI/CityHUD.uxml:137` (`bark-caption`) | Keep `bark-caption`, `bark-speaker`, `bark-text`. Add `bark-falloff` (first child), `bark-plate` (CutFrame), and the `bark-head` row holding two `AshfallIcon`s (`back`, `forward`, class `bark-chevron`) either side of `bark-speaker`. |
| `A/Scripts/Npc/BarkCaptionView.cs` (`Bind` :15-33, `Show` :36-40) | `Show(who, text, side = 0)` and the measuring in section 2.2; `Bind`'s fallback builder creates the same children. |
| `A/Scripts/Npc/BarkDirector.cs:132` | Pass the side. |
| `A/Resources/Interface/Ocular.uss:344-350` (`#hud.ocular #bark-caption`, `#bark-speaker`, `#bark-text`) | The in-play column of section 2.2 (the Ocular HUD package's sheet; its owner applies them). Its `.assembly-open` rule (:350) stays. |
| `A/Data/Assembly/AssemblyHud.uss` | Line 9 verbatim; the bench column of section 2.2 under `.assembly-open #hud.ocular #bark-caption` (the benches owner applies them). |

### 2.4 Content (in play and at the bench)

Content on the boards: Linn `idle_tree` "This tree was old when I was young." (`Data/Barks/barks_npc_linn.asset:44`),
`ack_home` (`:76`), `greet_shade` (`:20`), `idle_market` (`:36`), `idle_pumps` (`:52`); Mira `ack_home`
(`barks_npc_mira.asset:92`, 69 characters, the longest bark). Speaker names from the bark sets' `displayName` (`:16`) or
the talking colonist's definition (`NpcBarker.cs:38`). At the bench (b04): Brann "Lower one's seized. Oil it, tap it,
then turn. Don't force it." (`Data/Assembly/AssemblyAudioTable.asset:863`, trigger `step.fault_first:s1.screw_b`, over
the benches' `bench_vise` backdrop, which is that step); Torr "I saw that. So will the bullet. Again."
(`Data/Assembly/ArmourBenchAudioTable.asset:903`, over `vest_forge`). Backdrops are the benches family's
(`boards/benches/backdrops/`, sources in `boards/benches/tools/backdrops.json`), read, not copied.

HUD neighbours on b01-b03 (compass, one-line mission, hotbar, top frame line) are drawn from teaser 12
(`evidence/teasers/12-status-2000-hud-and-anchor-wip.jpg`) only so the caption can be judged beside them; the Ocular HUD
owns them and its sheet wins.

### 2.5 Changes and kept

Changes: a soft falloff sized to the line (no strip), a larger line, a direction chevron when the speaker is off screen,
the shared tree with the benches' plate sized to the line. Kept: position, element names, timing, the Settings switch,
the bench rule, captions never written to the comms feed, and the speaker's name as the game gives it (section 3).

---

## 3. Speaker identification (d01)

- In play, not yet met: the nametag says "Colonist" / "Not yet met" (`OcularHud.cs:258-260`, met rule `:228`) and the scan
  card "Unidentified colonist" (`A/Scripts/Interface/Lattice/OcularFocus.cs:194`). The prompt names the colonist
  ("E · Talk to Linn", `GameSession.cs:177`), so do mission lines ("Talk to Brann at Salvage.", `OcularHudTests.cs:334`)
  and the bark caption (`NpcBarker.DisplayName`). **No change** (d01 strip 1).
- **The earlier proposal to caption barks "COLONIST" before meeting is withdrawn.** It leaked anyway: the bark and the
  prompt "E · Talk to Linn" show in the same frame. Making the prompt follow the met rule as well would break nine native
  checks that assert "Talk to <name>" on fresh saves (`check_armoury_native.py:42`, `check_hill_native.py:106`,
  `check_field_supply_native.py:105`, `check_north_avenue_native.py:129`, `check_hall_district_city_loop.py:131`,
  `check_rifle_quest.py:300`, `check_salvage_shop_native.py:95`, `check_tool_exchange_traversal.py:45`,
  `check_vanguard_hall_traversal.py:109`) and `OcularHudTests.cs:303`, and mission text would still name people. That is
  a story decision, not presentation.
- Walkers: Daro is one person. `npc_walker_01` carries both the walker's barks (`barks_walker_daro.asset`) and the
  talkable `NpcAgent` with `npc_freight_daro` (`AthenHill.unity:804461-804515`); `NpcBarker` finds that agent in `Awake`
  and captions him from its definition. Sel and Anso have no `NpcAgent` and cannot be talked to; their captions use the
  bark sets' names. All unchanged.
- The conversation opens: `Device.Discover("npc:"+id)` runs before the dialogue is drawn (`GameSession.cs:182`), so the
  name plate always names the speaker; that conversation is the meeting.
- Off screen: the chevron on the side the voice comes from (d01 strip 4, b02).

## 4. Ideas left out (the game does not hold the data)

- Faction, disposition or relationship on the name plate: `NpcDefinition` has `role` only.
- Word-by-word highlighting of the subtitle: no timing data in the voice takes.
- A visible conversation history: the log holds the last 16 lines (`GameSession.cs:813`); a back-scroll in the block
  would need a design of its own.
- Replies the player cannot take yet, shown greyed with a reason: the game hides them and has no reason text; showing
  them would also leak story flags. RULES 3's disabled look therefore has nothing to apply to here.
- Skipping a voiced line: no mechanic (choosing a reply stops the voice, `NpcAgent.cs:37`).
- A "first meeting" mark on the plate: `LatticeModel.Discover` returns whether the colonist was new
  (`A/Scripts/LatticeModel.cs:166-170`) but `Interact` discards it.
- A mouse hint in the hint row (RULES 1.1 allows the `mouse-left` icon): the game's dialogue hints name no pointer input
  (`CityHud.cs:382`), and a row is plainly clickable; adding one would be a new string.

## 5. Stand-ins (HTML boards → what the game uses)

| On the boards | In the game |
| --- | --- |
| inline SVG `svg.icon` (path data from `design/vector/icons.json`) | `AshfallIcon` (`af-icon--s` 16 px; 20 px at Larger Text) |
| inline SVG diamond in `.modal-emblem`; `svg.cv-mark` | `OcularDiamond` (`OcularMarks.cs:207`), inner on for the emblem, off for the reply mark |
| `.keycap` (CSS border) and its `box-shadow` pair | `KeyCap` with `halo="true"` (the box-shadow pair draws its dark under-stroke, 1 px either side of the 1.5 line at the line-halo alpha) |
| `.cv-bracket` with four corner SVGs, each a dark under-stroke and the line | `Bracket` with `halo="true"` (reply: length 8, line 1, cyan; `close` hint: length 6, line 1.5, cyan-bright) |
| `.bark-plate` SVG drawn by the measuring script | `CutFrame` (cut 8, line 1, `amber-dim/0.7`, fill `bg-panel`) sized by `BarkCaptionView` |
| `.cv-voice-track` / `-fill` divs | `LineMeter` (thickness 2, no tick) |
| `radial-gradient` on `.cv-falloff`, `.bark-falloff` | plain images (stretched textures), authored for linear blending |
| `linear-gradient` on `.cv-reply.focused` / `.hover` | the band texture as the choice Button's `background-image`, hover through `-unity-background-image-tint-color` |
| the inline measuring script (reply column width, bark falloff and plate width) | code measuring text with `TextElement.MeasureTextSize` (no `max-content` in USS) |
| `#choice0 { margin-top: 0 }`; `.cv-hint.first` | the same rule and class (USS has no `:first-of-type` and no sibling combinator) |
| `.focused`, `.hover`, `.pressed` classes | `:focus`, `:hover`, `:active` pseudo-classes |
| `.refused` on a reply | a class `CityHud` adds for `press` 60 ms after a refusal (section 1.2) |
| `#modal-notice` as a flex row of icon + span | the `modal-notice` Label with padding-left 24 and its icon child absolute (section 1.4) |
| `.scope` wrapper with `larger` (b04 strip 3) | the panel root's `af-larger-text` / `lattice-large-text` class (board-only: one strip at Larger Text) |
| `position: relative` on the siblings after `cv-falloff` | nothing: UI Toolkit draws children in tree order, so the first child is behind |
| `box-sizing: border-box` | UI Toolkit's own box model (sizes include padding and border) |
| `line-height: 1.2` on the subtitle, notice and bark | TextCore's natural line box (1.2 x size for these faces) |
| CSS `letter-spacing` in px | USS `letter-spacing` in em/100 (RULES 7: 1.5 px at 22 px = `6.8px`, at 14 px = `10.7px`; 0.42 px at 14 = `3px`) |
| `.ctx-*` (compass, hotbar, mission, prompt, frame lines) | the Ocular HUD's own elements; drawn only as neighbours |

No CSS grid, blend mode, backdrop blur, clip-path or `calc()` is used; `box-shadow` only as the KeyCap halo stand-in
above. Board-only furniture (pink notes, strip labels, redline boxes, the dashed guide, the pointer) is not design.

## 6. Questions for the owner

1. **Should the HUD give way in the centred (first-person) conversation too, as it does in the lower third?** Default:
   yes; the colonist cannot move or act while talking, and the face stays clear (c17). Today the edge groups stay.
2. **Should radio lines that arrive during a conversation wait until it closes?** Default: yes (c06). Two lines at once
   from two places (Linn in front of you, "LINN · RADIO" at the top) read as a bug; the radio's own clock already waits
   outside play, so nothing is lost.
3. **Keep the reply tags (counter, bench, lease, Close)?** Default: yes; each comes from the choice's action and tells the
   player what a reply opens, or that they are short of the lease, before they pick it. Round 3: the lease tag now
   names the home ("CONTAINER HOME", `WardHome.displayName`) like the counter and bench tags name theirs.

## 7. Backdrops, legibility evidence and what was not checked

- **No third-person conversation frame without the old dialogue panel exists on disk** (searched the evidence folders
  of both checkouts for conversation and dialogue captures newer than 22 Nov: all carry the old panel). Most boards use
  the clean part of real captures above that panel, cropped to 16:9 and scaled 1.34-1.38x (`work/backdrops.json`): a
  narrower lens than the game's 40 degree shot, so the colonist's back sits under more of the block than in the game.
  The other 1:1 captures in `unity/evidence/npc_rebuild/20261122/camera/run/` (Mira, Ossa, Rell, Tamsin, Torr, Vex at
  13:00) carry the same old panel over the same band (their layout files put `modal` at x 340-1580 from y 809,
  Tamsin's from y 751, read with `tools/list_layout.py`), so they would need the same filling as c15.
- **c15 is the real 1:1 lower-third framing** (`conversation-linn-1300.png`, not scaled; `tools/prep_realframe.py`). The
  real pixels above y 808 put sunlit paving under the right half of the line: the zone x 1100-1500, y 745-805 has mean
  (119, 94, 68) and maximum (251, 198, 137). Below y 808, where the old panel was, the frame is filled from the same
  capture: sunlit paving right of x 1050 (mean (125, 98, 65), maximum (255, 211, 145)), the colonist's back mirrored in
  the centre, the planter mirrored on the left. Brighter than the real frame there, so a worse case. The mirror seams
  are visible; the board is for legibility, not for looks.
- **c17 is the real 1:1 first-person (Centred) framing** (`conversation-vex-first-person.png` of 22 Nov, state
  Dialogue, focus on `choice0`; `tools/prep_firstperson.py`). The capture has no shade (its layout file reports `shade`
  without a background), so the frame is the game's own pixels. The old interface's rectangles, read from the capture's
  own layout file (`identity`, `compass`, `objective-box`, `top-actions`, `modal` 530-1390 x 290-790, `chat`, `hotbar`,
  `key-hints`, each grown 8 px, and the "Development Build" mark) are filled by a push-pull smoothing of their
  surroundings: soft smudges, no invented detail. The plate, the line and the first reply (y 801-954) sit over real
  legs and paving (the filled window ends at y 798); the second reply's lower half and the hint row sit over the
  filled old hotbar (x 608-1312, y 962-1068), which is mid-brown, close to the paving round it.
- **Contrast** (`check/contrast.json`, 251 lines on 20 boards, text halo not counted; **re-run in round 3** over the
  current renders, summary in `check/contrast-run3.txt`, compared with round 2's results by `tools/contrast_compare.py`:
  all 250 lines measured in round 2 came out with the same numbers, and the one new line, c04's "CONTAINER HOME" tag, is
  7.82:1 on the board and 7.67:1 in the game estimate against the brightest pixel). On the boards (sRGB): every line
  is at least **6.94:1** against the 95th-percentile background under it and at least **5.87:1** against the single
  brightest pixel (c09's name at Larger Text). **Game estimate** (new this round): the game blends UI in linear light
  with alphas the token generator converts to match the board over reference sand #A88462 (`design/tokens.json`
  "blending"); `tools/contrast_check.py` recovers each pixel's board alpha from a bare and a scene-only render, converts
  it by that rule and blends the scene's linear luminance. Every line is at least **6.64:1** (p95) and **5.41:1**
  (brightest pixel; c10's name "DARO") in that estimate: over the brightest sand, brighter than the reference, the game
  comes out a little lighter than the board. Weakest by kind (board / game estimate, brightest pixel): hint words
  7.09 / 6.63 (c05 "Close"); KeyCap glyphs 7.55 / 7.16 (c11); tag captions 7.10 / 6.67 (c15 "CLOSE"); refusal notice
  6.20 / 5.76 (c05); bark lines 6.74 / 6.34 (b03); the bench plate 12.20 / 12.54 (b04); first person 9.66 / 9.79 (c17).
  c08 and the d-boards are not in the contrast run (c08 is a layout check; the d-boards are strips of the same frames
  the c- and b-boards measure); they were looked at enlarged in round 3 only. Approximations in the estimate: every
  backing is treated as the halo colour (the focus band and the plate are a little lighter), and the text halo is left
  out; it is not a native frame.
- c10/c11 use a follow-view frame in which Daro does not appear. b01-b03 and d01 use a 1.21x crop of a quiet 13:00 frame
  and a 1.8x scale of a 1090 x 600 dusk frame.
- **KeyCap glyph size: settled by RULES 1.1** (the caption step 14 in a 22 px cap, 18 in 28 at Larger Text, as the
  built start menu draws it). KIT.md and `Kit.uss:43` still say the label step; RULES lists that under "KIT.md to
  reconcile".
- Not checked: anything in Unity; that `modal-scroll` with the rules in 1.2 really sizes to its content in this Unity
  (if it still clips, set its height from code to `dialogue-panel.layout.height` on `GeometryChangedEvent`); UI Toolkit's
  layout of the measured reply column and the tag placement; moving `modal-subtitle` and `close` between parents at
  runtime (focus, the `Clicked` binding and `HudUnfocusable` after a move); the `:hover` tint on a background image;
  `--af-tone` set per state on a KeyCap or Bracket through USS; the Bracket's 1 px line with its halo over a busy scene
  in motion; the wrapped `modal-notice` Label with an absolute icon child; em/100 letter-spacing; the SDF halo softness
  (KIT pitfalls); arrow-key navigation; the bark side calculation; `MeasureTextSize` at the bench's 18 px; the bench
  plate inside the shared bark tree as drawn by UI Toolkit; how the falloffs read in motion; frame cost; whether a player
  can reach Linn's housing roll holding exactly 25 cr; the `small-window` sizes at screens other than 1280 x 720; the HUD
  context art against the Ocular HUD as built; whether hiding `#radio` in Dialogue interacts with the radio's urgent
  lines (none can start in Dialogue: droids hold outside Play, ARCHITECTURE 2.1); every notice text a field order can
  raise during a conversation (the ones read are listed in 1.3); the game estimate against a native frame.

## 8. Shared rules applied (`boards/RULES.md`, 24 Nov 2026)

[`boards/RULES.md`](../RULES.md) (24 Nov 2026, 22:37; not changed since) is binding for this family; where this SPEC
disagreed, round 2 changed the SPEC and the boards. Round 3 checked each row below again on every board enlarged
(`check/review3/`) and on the eight 1280 x 720 checks, and re-ran the contrast measurement; no rule's application
changed, and the round's two board changes (the lease tag's word, the c03 pointer) are listed after the table. Rule by
rule:

| RULES | What it asks | Here |
| --- | --- | --- |
| 1.1 One hint | KeyCap 22 (28), min 22 wide, 5 padding, 1.5 `white-dim`, radius 2; glyph caps 600 at 14 (18), `white`; 8 to the word; word text **400** at count 16 (20), as the game writes it, `white` over the scene; halo; 24 between hints; row 22, 32 when it holds a focusable hint (40 Larger) | Applied (1.4 row `cv-hints`, every c-board, d02, d03). Changed this round: word face 500 → 400; the gap is 24 from word to next cap (was 24 between boxes, 25.5 before `close`); row 40 at Larger Text and `small-window`; KeyCap with its halo |
| 1.1 Several keys, mouse | `/`, `+`, `–`, pairs; mouse icons | Not applicable: each hint is one key; the game's hints name no mouse input (section 4) |
| 1.2 Order, the way out | the game's order, the way out last; on a frameless screen the way out is the last hint of the bottom row | Applied: Tab Select, Enter Confirm (the footer's order, `CityHud.cs:382`), `close` last (c12) |
| 1.3 Dropping | drop whole hints by class, way out never | Classes recorded (1.5); the row never runs short at any size the game uses |
| 2 Shared | focus is a shape; selection never uses it; disabled takes no focus; pressed lettering 0.8 for 60 ms | Applied: pressed label `cyan` at 0.8 (d02); no selection or disabled state exists here |
| 2.2 Rows and buttons | bar 2.5 x 20 in place of the idle mark, `Bracket` 8 / 1 `cyan`, the band over the scene, lettering `white` | Already the reply's look (it is the source of this rule); unchanged except the Bracket's halo |
| 2.2 The `close` hint | `Bracket` 1.5 `cyan-bright`, length 6, padding 0 8, fill `bg-raised`, lettering and KeyCap outline `white` | **Changed** from round 1's 1.5 px `cyan-bright` outline (system.css) to this (c12, d02, 720 check) |
| 2.2 Hover, pressed, motion | hover weaker, never moves focus; a hovered hint's KeyCap `cyan`; pressed `cyan`, bar 4; `PlayLock`, band 90 ms | Applied; the hovered `close` also gets the fill at 0.45 (d02) |
| 3 Refused | notice `warning` `amber` + `amber-text` (class `refused`); the control's outline `amber` for 60 ms; info notices `info` `cyan` + `white` | Notice already so (c05); **added** the 60 ms amber brackets and bar on the refused reply (d02 row 5, 1.4, 1.7) |
| 3 Unavailable | 0.45, `lock`, no KeyCap, reason line | Not applicable: replies are hidden, never disabled (section 4) |
| 4 Overflow | ScrollView with the track where content can outgrow its box; nothing cut; single lines fit their longest real string at both sizes, else wrap; notices never cut | The block grows instead of scrolling (`modal-scroll` sized to its content, never cut); **the notice now wraps** (1.4; c16 shows the longest found fitting at Larger Text); the widest plate (c14), reply (c11) and line (c09) fit at Larger Text; a reply row past the column maximum wraps (1.2). If a future line ever pushed the block's top above y 120, `modal-scroll` would take a max-height and RULES 4's track |
| 5 Bark caption | one tree, two looks; code; numbers; specificity; the benches line | **Recorded in 2.2 to the letter**, drawn on **b04** (both looks over real frames, measured); chevrons carry class `bark-chevron`; the falloff is measured from the line only (round 1 also took the name row); the plate is `min(w + 64, 760)` (round 1: as wide as the line). The benches line is in `benches/SPEC.md:340` (round 3) |
| 7 Letter-spacing | tracking x 100 / size | Name 1.5 px at 22 = `6.8px` (round 1 wrote `7px`), speaker `10.7px`, tag `3px` |
| 7 Hint rows over the scene | a falloff reaching 24 beyond the row; words `white`; 4.5:1 against the brightest pixel at 13:00 and 20:30 | Met, re-measured in round 3 with the same result: the falloff reaches 70 below and 300 beside the block; hint words 7.09:1 (board) / 6.63:1 (game estimate) at worst by day (c05), 10.03 at 20:30 (c12) |
| 7 Other rows | no `cyan-dim` lettering; button labels as the game writes them; disabled 0.45; KeyCap glyph `white` | Met: `cyan-dim` only on the reply mark (a drawn mark); the choices keep the game's text; no disabled control; glyph `white` |
| KIT to reconcile | KeyCap glyph size and colour, hint word class, focus marker | Followed the built menu as RULES says; KIT.md not edited (not this family's file) |

Round 3, against the task's shared legibility rules rather than a numbered RULES section:

- **State is never carried by colour alone; nothing the player must read is too small.** The lease tag was the kit's
  `home` icon alone, which draws 12 x 8 px at the 16 px icon size; enlarged it read as a box. It now carries the home's
  name from the game, "CONTAINER HOME" (`WardHome.displayName`, section 1.3), like the counter and bench tags (c04, d02,
  d04). The short-of-credits form (`warning` + "NEED 15 MORE", amber) is unchanged.
- **Nothing is cut through a line.** On c03 the board's pointer (board furniture standing for the mouse) lay over the
  bench tag's "SALVAGE"; it now rests in the hovered row's free right end at both sizes (measured,
  `tools/measure_rows.py`).
- **1280 x 720.** c05 (the tallest reachable state, with the amber notice and short tag) joins the main states checked at
  1280 x 720; all eight were rendered again and looked at enlarged.
- **RULES 5 record for the benches family**: unchanged; section 2.2 and board b04 remain the citable record. The line
  RULES 5 asked for is now in the benches SPEC, row "Brann's captions" (`boards/benches/SPEC.md:340`, read at 23:45,
  written by that family), word for word.

## 9. Review response, first round (24 Nov 2026, evening)

| Finding | Done |
| --- | --- |
| `close` cannot be placed in the hint row by USS; text and focus unspecified | Option (a): code moves `close` into `cv-hints` in Dialogue and back on exit, text "" with KeyCap + Label children, the `closeBtn.text` change, Tab order (1.2, 1.5); focus board c12 (round 2: RULES 2.2 brackets replace system.css's outline) |
| band drawn as a child would cover the label; subtitle not in the heading; `modal-scroll` left out | band is the Button's `background-image`; `modal-subtitle` moved into the heading by code, back on exit; `modal-scroll` rules (1.2) |
| Centred kept the shared drag offset | held in both layouts; drag removed for the conversation only (1.2, 1.9) |
| c06 left out the radio line | `#radio` hidden in Dialogue, line held (1.2, 1.6, question 2); c06 note. Partly rejected: the errand has no `completeVoice`, so no second voice plays there (1.6) |
| day backdrops kinder than the game | c15 at 1:1 with sunlit paving; falloff raised; contrast re-run (7); round 2 adds c17 and the game estimate |
| hint captions and b03 under 4.5 | hints 16 px white; bark falloff sized to the line and raised; all above 4.5 against the brightest pixel (7) |
| key hints unlike the start menu | the start menu's pattern; round 2: exactly RULES 1.1 (word face 400, gaps) |
| bark caption drawn two ways | one tree, two looks (2.2), round 2: RULES 5 to the letter and board b04; the benches SPEC line was given here (outside this folder); round 3: the benches family has written it (`benches/SPEC.md:340`) |
| lease tag repeated the price in the wrong face | `home` icon only; short: `warning` + "Need 15 more" in amber. Round 3: `home` + "CONTAINER HOME" (`WardHome.displayName`), because the icon alone drew 12 x 8 px and did not read; the price stays out |
| `back` glyph meant two things | close tag uses `close`; `back`/`forward` only for off-screen direction |
| no stand-in table; wrong sheet name | section 5; `Station.uss` everywhere |
| redline disagreed | d03 reads its falloff numbers from `conversation.css` |
| plate jumped when the take ended | `cv-voice` absolute, fades out; "take finished" in 1.6; d04 |
| two sources of key hints | `.modal-footer` hidden under both dialogue classes |
| longest plate wrong | Ossa's "Safe range practice": c13, c14; 1.3 corrected |
| COLONIST bark rule contradicted itself | proposal withdrawn, Daro handled explicitly (3) |
| stale line numbers | source state and symbols recorded at the top; round 2 re-read `CityHud.cs` (changed at 22:00) and updated its numbers |
| second diamond | the existing `modal-emblem` hosts the OcularDiamond |
| generic details | reply mark is an OcularDiamond outline; "//" separator; c07 relabelled |
| 16-bit 47 MB sheets | 8-bit; round 2 sheets 17.1 and 17.7 MB; round 3 sizes in `CHANGES-3.md` |

The second round's findings, each with its outcome, are in [`CHANGES-2.md`](CHANGES-2.md); the third round's in
[`CHANGES-3.md`](CHANGES-3.md).
