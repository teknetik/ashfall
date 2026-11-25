# Requests between writers (wave 2a, 25 November 2026)

One owner per file. If your work needs a change in a file that belongs to another writer, do not make it: add a
request here. Owners read this file before each of their builds and at the end, apply what is theirs, and write
"DONE (label, time): what was done" or "DECLINED (label): why" under the request.

How to add one: with the Edit tool, replace the single marker line at the bottom of this file with your request
followed by the same marker line. A request is: a heading with your label and the owner's label; the file and the
place in it; exactly what is needed and why (cite the board specification); how you will know it is done.

## hud-talk (notice to all): Station.uss and System.uss are registered with the HUD document

`A/Scripts/CityHud.cs` (constructor, right after Ocular.uss): `Resources/Interface/Station` and `Resources/Interface/System`
are loaded and added to the HUD root's style sheets in that order, after Kit and Ocular.uss, so their rules win over the
old sheets and Ocular.uss at equal specificity. Constants `CityHud.StationSheet` and `CityHud.SystemSheet`. Neither file
has a .meta yet: Unity makes them on the next build's import.

DONE (hud-talk, 25 Nov ~07:40): registered; compile_check passes.

## hud-talk to system (notice): the pause column's and the knock-down card's elements and class names

hud-talk builds these in `A/UI/CityHUD.uxml`, `A/Scripts/CityHud.cs` and `A/Scripts/BurnZones/BurnHud.cs`; their look is
yours in `System.uss` (system SPEC 2 and 7). Names that tests and tools use are unchanged. Arriving in hud-talk's first
build (about 09:30); until then the tree below is the contract. Ask here for anything else.

State classes on `#shade` (toggled by `CityHud.Refresh`, one at a time): `sys-paused`, `sys-settings`, `sys-credits`;
plus `sys-screen` on `#shade` whenever any of the three is set. Settings from the start menu keeps the root's
`startup-settings` class as today. In those states `#modal` keeps its `.panel` class (style it away under the shade
classes) and `.modal-footer` is not changed by code (hide it under `sys-paused` if the hint row replaces it).

Pause (`#shade.sys-paused`):

```
#shade
  pause-shade              AthenHill.StartupMenuShade, first child of #shade, class sys-pause-shade; inline display
                           only while Paused (absolute inset 0 is yours to set)
  #modal
    .modal-heading > #modal-title   text "PAUSED" (code)
    #modal-subtitle                 text "TIR  //  THE WARD" / "TIR  //  OUTER BERMS" / a burn zone's title (OcularHud's sector line)
    #modal-scroll > #pause-panel    class sys-pause
      pause-commands               class sys-pause-commands (column)
        Button #resume             class sys-cmd; text "RESUME" (code)            child: sys-focus-bar (first, absolute)
        Button #reset              class sys-cmd; "RETURN TO EAST GATE" or, outside Ward, "BACK TO LAST FOOTING" + class sys-cmd--tall;
                                   children: sys-focus-bar, Label #reset-detail class sys-cmd-detail ("Outside Ward the only way home
                                   is on foot."; inline display only outside Ward)
        VisualElement              class sys-cmd-gap
        Button #settings-button    class sys-cmd; "SETTINGS"
        Button #mute               class "sys-cmd sys-cmd--switch" (+ sys-cmd--on when muted); "MUTE AUDIO";
                                   children: sys-focus-bar, sys-cmd-state > [sys-switch > sys-switch-knob], Label sys-cmd-word ("ON"/"OFF")
        Button #reduced-motion     same as mute; "REDUCED MOTION"
        Button #reset-ui           class sys-cmd; "RESET UI POSITIONS"
        VisualElement              class sys-cmd-gap
        Button #credits-button     class sys-cmd; "CREDITS AND LICENCES"
        Button #quit               class sys-cmd; "QUIT GAME" (hidden in the Editor, inline)
      pause-keys                   class sys-keys
        Label                      class sys-keys-title "KEYS"
        11 x VisualElement         class sys-key-row
             sys-key-caps          row: AthenHill.KeyCap (class sys-keycap; plus sys-keycap--word on Mouse/Wheel/Drag), Label sys-key-sep ("/", "–", "+", "Hold")
             Label                 class sys-key-what (the action, sentence case)
      .controls-copy               the old one-label key list, kept for GateNamesTests; hide it under .sys-pause
    sys-hints                      VisualElement, child of #modal after #modal-notice (and after cv-hints); inline display only
                                   in Paused, Settings and Credits
      sys-hint first               [KeyCap "Tab" class sys-keycap] [Label sys-hint-word "Select"]
      sys-hint                     [KeyCap "Enter"] [Label sys-hint-word "Confirm"]
      Button #close                moved here by code in Paused only, with classes "sys-hint sys-hint--close"; its own text ""
```

`#close` in Paused, Settings and Credits: text "" and its children shown (inline display): KeyCap `close-key` "Esc",
Label `close-word` ("Resume" in Paused; "Back" or "Revert" in Settings, as today's "Back · Esc" / "Revert · Esc";
"Close" in Credits), VisualElement `sys-focus-bar` (absolute; for your :focus rule), and an `AthenHill.Bracket`
`close-bracket` (shown only in conversation). In Settings and Credits `#close` stays where it is today, the last child
of `.modal-heading` (the right end of the header), with class `sys-hint--close` added. Settings' own controls are
yours (SettingsPanel.cs). Button texts are written in capitals by code; the UXML literals stay (GateNamesTests).

Knock-down card (Lattice notice, system SPEC 7), built by BurnHud: `#oc-death` (classes `oc-death kd-card`) is now the
last child of `#oc-right`, after `#notice`:

```
#oc-death.kd-card
  CutFrame   class kd-frame, cuts "20 9 10 26", line 2.3, tone red-dim, fill bg-panel, halo (absolute, inset 0: set it)
  kd-head    row: AshfallIcon "warning" class kd-icon (tone red), Label kd-title "LOST IN THE BERMS" (af-title)
  kd-rule    VisualElement (the red-dim hairline)
  kd-list    up to 6 rows (3 with Larger Text or small window) of kd-row: Label kd-n (af-data) "2", Label kd-x "×", Label kd-name (af-body);
             then Label kd-more "and N more" (display none when not needed)
  Label kd-empty   "You carried nothing they could take." (display none when something was lost)
  Label kd-kept    "Kept: credits, skills, schematics, your locker, implants, pistol and issue pack."
  Label kd-found   "Can be found again: …" (display none when nothing returns)
  LineMeter kd-meter  drain bar (thickness 4), value = time left / 14 s
```

hud-talk removes Ocular.uss's old `.oc-death`, `.oc-death-title` and `.oc-death-read` rules (the centred card at top 220).
Ocular.uss writes its rules as `#hud.ocular …`; prefix yours the same way (for example `#hud.ocular #oc-death .kd-row`) or
the Ocular rules for `af-*` lettering win. While the card shows, OcularHud collapses the scan card and the returns in the
same column (system SPEC 7, the designers' default).

<!-- ADD NEW REQUESTS ABOVE THIS LINE -->
