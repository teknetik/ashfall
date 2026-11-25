# Start menu: key art, design boards and the Unity build

24 November 2026. Carl: "bring the main menu inline with our new art direction. ask codex for images if you need new
ones as fal is very low on credits now". Part 1 made the art and the boards; a review asked for revisions (contrast of
the confirmation, lettering inside the dark zone, grade, hero proportions, Ward technology, resolution, Settings frame
size, tokens, focus states, UI Toolkit notes, wording). Part 2 (this revision) applied them and built the menu in
Unity. `CityHud.cs` was not touched: it still owns every binding, visibility and focus decision of the menu.

## Files

| File | What it is |
| --- | --- |
| `keyart-v2-2560.png` | **The shipping key art, v2.** 2560 x 1440, from `gen/ref4-tech-hero.png` through `tools/grade_art.py`. In Unity as `UI/MenuArt/AshfallWardDusk-v2.png`. |
| `keyart-v2-1920.png` | The same graded art at 1920 x 1080, for 100 % checks at the quality target. |
| `keyart-2560.png` | v1 (part 1, from `gen/ref3-hero-calmer.png`), superseded, kept for comparison. |
| `overlay-left.png`, `overlay-bottom.png` | The shade for the board only (`tools/make_overlays.py`). In the game the same curves are drawn as vertex gradients by `StartupMenuShade`; no overlay texture ships. |
| `board.html` | Board v2, mirroring `UI/StartupMenu.uss` value for value. `?state=main` (save, Continue focused), `nosave`, `disabled` (Continue before the save is ready), `confirm`, `settings` (VIDEO tab); `&size=small` = 1280 x 720 with the small-window rules; `&bare=1` hides the lettering. |
| `board.png`, `board-720.png`, `board-nosave.png`, `board-nosave-720.png`, `board-disabled.png`, `board-confirm.png`, `board-confirm-720.png`, `board-settings.png` | The board states (`tools/shoot.sh`). |
| `check/contrast-v2.json` | Contrast of every line of lettering against the art under it (`tools/contrast_check.py`). |
| `gen/` | Every generation, prompt (`prompt-<name>.txt`), Codex event log (`log-<name>.jsonl`) and `generations.log`. |
| `ref/` | Reference pictures given to Codex (`ref-hero-back.png` is the hero base's back view, `art/hero_base_20261120/concept/panel_back.png`). |
| `tools/` | `grade_art.py`, `tone_stats.py`, `crops.py`, `measure_text.py`, `contrast_check.py`, `make_overlays.py`, `shoot.sh`, and part 1's `make_refs.py`, `build_prompts.py`, `run_codex.sh`, `prepare_art.py`. |
| Native captures | `art/ashfall_interface_20261124/evidence/main-menu/` (see "Seen in the game"). |

## The art, v2

One new generation (8 of the workflow's 16), started from `gen/ref1-colonist-teal.png` (the sharper part 1 base,
not from ref3, which was an edit of an edit) with the hero base's back view as a second reference. The prompt
(`gen/prompt-ref4-tech-hero.txt`) kept the composition and asked for:

- **The hero** (review fix 4): the game's hero base, heavily built but with realistic proportions (head in proportion,
  natural torso, arms no thicker than a real strong man's), olive undershirt, dark trousers, boots, canvas pack, pistol
  on the right thigh, the only cyan near him a small light on his left wrist. The result reads as a big, strong man,
  not a comic figure; he is still very muscular, like the hero model itself. No separate figure edit was needed.
- **Ward technology** (fix 5), small and restrained: caged electric bulkhead lamps instead of oil lanterns at the stalls,
  a Warden watchtower with a searchlight beam on the right skyline, the goods conduit on stone pylons behind the tree
  with two tiny cyan status lights, a dish and solar panels on a rooftop, a salvage-yard module with a thin cyan status
  strip by the hoist. The ring, the moon, the tree, the market and the arch are as before.
- The lit wall and banner above the wordmark in deeper shadow (as part 1's ref3 did).

Then a local grade, no further generation (`tools/grade_art.py`, fixes 3 and 15): arch face cleaned with a feathered
median (the cellular texture and streaks are gone), saturation down (the generation measured 0.65 mean saturation
against 0.21-0.33 in the concepts; now 0.51, keeping the warm pools), black point at p2 = 6/255 (the generation was
crushed at 3; part 1's v1 was lifted at 15.6), a highlight shoulder for the lamp pools and the tree uplight (p98 129 to
163, p99.5 168 to 201), large-radius local contrast for the middle distance, and the moon's maria softened (at 100 %
they read as a face). Edge energy (`tools/tone_stats.py`, mean Laplacian at 1670 px): v2 12.5, v1 10.1, ref1 11.2.

Resolution (fix 6): no free local upscaler was installed and none was downloaded (it would need model weights from
the web), so **1920 x 1080 is the quality target**. The shipped 2560 x 1440 is a Lanczos upscale of the ~1670 px
generation (1.53x); at 1440p and 4K the art is soft and the small figures at the stalls and on the steps are mush at
100 %.

Not fixed: the shell holes in the wall left of the banner still read as round portholes; the broken ring's silhouette
still differs from concept 1 (no canonical ring yet).

## Layout (1920 x 1080 panel units; CityPanel scales with the screen, match 0.5)

Layers, back to front: `startup-backdrop` (StartupMenuArt: the art, scale-and-crop, slow drift), `startup-shade`
(StartupMenuShade: halo `#020809`, left alpha 0.86 easing (smoothstep 10 % to 68 % of the width) so about 0.70 at
x 480 and 0.52 at 35 %; bottom band 22 % high, 0.55 at the edge), then `startup-content`. No panel behind the list.

| Element | Position and size | Type and colour |
| --- | --- | --- |
| `startup-column` | left 128, top 320 (300 small), width 440 | |
| `startup-wordmark` (AshfallWordmark) | 440 x 48.8 (cap height 48.8, accents kept) | letters `#E9ECEA`, accents `#A9DCE0` (from the vector) |
| `startup-location` "TIR  //  THE WARD" | 16 below; 352 x 17 | caption 14 (small: label 18), Medium, tracking `menu-caps-tracking-wide` 4 px, `white-dim` (fix 9: not cyan) |
| `startup-actions` | 48 below; width 352, so lettering ends by x 480, inside the dark arch (fix 2) | |
| Command (Button `.menu-command`) | padding 8 top and bottom, 12 apart; label 352 x 29 (small 41) | heading 24 (small display 34), SemiBold, tracking `menu-caps-tracking` 2 px |
| idle | | `grey` at 0.7, halo shadow: 4.8:1 against the art at worst |
| focused (keyboard; mouse movement moves focus) | | `white` at 1, `glow-text-white`; focused against idle 3.7:1 (fix 10; was 2.2) |
| pressed | | 0.8 |
| disabled (Continue before the save is ready) | | whole command at `alpha-disabled` 0.45; see `board-disabled.png` |
| Focus bar | 3 x 20 (cap height + 4; small 3 x 26), 24 left of the lettering, top 12 (small 14) | `cyan-bright`, a child element of each Button, fades in over 140 ms |
| `continue-summary` | 4 below the label, 352 wide, up to two lines then clipped (max-height 39, small 48) | count 16 (small title 20), Regular, `grey`, `white-dim` when focused |
| `startup-hints` | left 128, bottom 48, 22 high (small 28) | keycaps (`size-keycap-*`, fixed widths), labels 16 (small 20) `white-dim` |
| `startup-build` | right 64, bottom 48, 480 x 22, right-aligned | caption 14 (small 18), Medium, tracking wide, `grey` 0.8; text "BUILD <Application.version> · DEVELOPMENT" set by StartupMenuArt |

New-game confirmation (`new-game-confirm`, fix 1): stacked like the actions in the same 352 column, all on the dark
arch: a 28 x 2 `amber` mark, "START A NEW GAME?" (heading 24, `amber-text`), the sentence (body 18, `white-dim`, wraps
at 352), then KEEP MY SAVE (focused, as before) and START NEW GAME as commands, then an `Esc` Keep hint. Worst contrast
now 4.8:1 (was 2.90:1 at 720p).

Contrast (`check/contrast-v2.json`, brightest pixel under each line, 1080p and 720p): location 14.1, focused commands
17.7, summary 13.5, confirmation title 13.0, confirmation sentence 13.5, idle commands 4.8, hints 14.1, build label 5.1.

Settings from the menu (`board-settings.png`, fix 7): the board now shows the VIDEO tab (the longest) in a frame that
hugs its content, 720 wide, no empty space under the rows, a flex spacer instead of `margin-left: auto`. **This is a
design target only**: in the game Settings is the HUD's `#modal` built by `SettingsPanel.cs` and styled by
`CityHUD.uss`, outside the start menu's template (a template's style sheet cannot reach it), so the start menu build
does not change it. It belongs to the System package.

Tokens (fix 8): every size is on the type and space scales; hints and the build label share bottom 48. Two tracking
values are new and proposed for `tokens.json`: `--af-type-menu-caps-tracking: 2px` (commands, confirmation title) and
`--af-type-menu-caps-tracking-wide: 4px` (location, build label). They are declared in the token block at the top of
`StartupMenu.uss` with the other tokens it uses (same names as `tokens.css`), for a shared `Tokens.uss` to replace.

## How it is built in UI Toolkit (fix 11)

- No `line-height` in USS: every single-line label has an explicit height and width and `white-space: nowrap`, text
  centred in it; the board's line-heights stand in for those heights. Widths were measured with the real faces
  (`tools/measure_text.py`); the commands' longest, START NEW GAME at 34 px, is 280 of 352.
- Weights are separate font files through `-unity-font` (with `-unity-font-definition: initial`), copied to
  `UI/Fonts` (Sofia Sans Semi Condensed Regular, Medium, SemiBold; `OFL.txt`).
- No `inline-flex` or `box-sizing`: keycaps are fixed-width flex boxes.
- The wordmark is `AshfallWordmark`, filled with Painter2D from the paths of `design/vector/wordmark.json` (copied into
  the class with a small SVG path flattener; to be swapped for the design kit's `VectorPath` when it lands), not an
  image.
- The commands are still `Button`s (CityHud binds them with `Q<Button>`; Tab, Return and the tests rely on it). Their
  plate, border, tint and the shared `Button:hover/:focus/:active` looks are stripped with `#startup-screen
  .menu-command` rules that outrank `CityHUD.uss` and `.unity-button`. Only `:focus` is styled; a real pointer movement
  over a command focuses it (`StartupMenuArt`), so two commands never highlight at once. A pointer resting where a
  command appears does not take focus (no movement, and a 0.4 s quiet time while the menu arrives).
- `confirm-new-game` and `cancel-new-game` keep their text on the Button and gained a child element for the focus bar.
- The shade is not a texture (fix 13): `StartupMenuShade` draws two vertex-colour gradients, so the importer's BC7
  rule never touches it and there is nothing to band from compression. The importer itself is unchanged.

## Motion

On unscaled time (the menu sits at time scale 0), from `StartupMenuArt`:
- The painting drifts: scale 1.013 to 1.037 and a pan of up to 10 x 4 px on slow sines (67, 83, 59 s). This was
  part 1's "could be tried later"; the part 2 task asked for it.
- The column fades in with a 6 px rise over 220 ms the first time the menu appears (160 ms, no rise, when it comes back
  from Settings); the hints and the build label 80 ms later.
- The actions and the confirmation cross-fade in over 160 ms when CityHud swaps them.
- Focus: label colour and opacity over 90 ms, the focus bar over 140 ms (USS transitions).
- Reduced Motion (`GameSession.reducedMotion`, switchable in the menu's Settings): no drift, no rise, 120 ms / 100 ms
  fades, and the USS transitions at 0 (class `reduced-motion` on `startup-screen`).
- Not done: fading to the halo colour before the world appears on Start/Continue (it needs CityHud to wait).

## Element names and wording kept

Names: `startup-screen`, `startup-backdrop`, `startup-content`, `startup-actions`, `continue-game`, `continue-summary`,
`start-game`, `start-game-label`, `startup-settings`, `new-game-confirm`, `new-game-confirm-text`, `confirm-new-game`,
`cancel-new-game` (plus `startup-instance` in `CityHUD.uxml`). New: `startup-shade`, `startup-column`,
`startup-wordmark`, `startup-location`, `startup-hints`, `startup-build`. `new-game-confirm` and `startup-actions`
are still siblings. Tooltips `Resume your saved game`, `Enter the city at East Gate` and `Sound, video and
accessibility` stay; no `West Gate` anywhere.

Wording changes, recorded (fix 12):
- Dropped: "A place to begin again.", "THE OASIS CITY" and the on-screen "ATHEN HILL" title (the window title and
  product name are unchanged; saves live under them). The title on screen is the ASHFALL wordmark.
- "TIR  /  WARD" became "TIR  //  THE WARD"; the footer "WARD  /  ATHEN HILL" became the build label.
- Labels are capitals: CONTINUE, START GAME / NEW GAME (CityHud still writes "New Game" / "Start Game";
  StartupMenuArt sets the label in capitals, since USS has no text-transform), SETTINGS.
- The confirmation's buttons are "KEEP MY SAVE" (was "Keep my save · Esc", the Esc hint is now its own keycap) and
  "START NEW GAME" (was "Start new game"), and their order is swapped: KEEP MY SAVE comes first, so Tab goes Keep ->
  Start new game. CityHud still focuses Keep my save when the confirmation opens. No test reads these strings.

Tests updated (strengthened, none weakened): `GateNamesTests` also asserts the Settings tooltip; the startup part of
`GameplayV2FixesTests` also asserts the five commands are Buttons, the three labels CityHud writes are Labels, the
confirmation order, and that `startup-backdrop` resolves to `StartupMenuArt` from UXML. Edit Mode run filtered to
those two classes: 18/18 passed (24 Nov, after the second build). The full suite was not run.

## Generations: 8 of the workflow's 16

All through `codex exec` on Carl's ChatGPT plan, no fal, no paid service, no 401.

| # | Output | References (`-i`, in order) | Prompt |
| --- | --- | --- | --- |
| 1 | `gen/cand-a-wallwalk.png` | `ref/ref-concept1-world.png`, `ref/ref-concept2-world.png`, `ref/ref-game-hill-dusk.png` | common + wall-walk variant |
| 2 | `gen/cand-b-colonist.png` | same three | common + street level with a colonist |
| 3 | `gen/cand-c-berms.png` | same three | common + outside the walls |
| 4 | `gen/cand-d-rooftop.png` | same three | common + rooftop |
| 5 | `gen/ref1-colonist-teal.png` | `gen/cand-b-colonist.png`, `gen/cand-d-rooftop.png` | edit B to D's teal dusk, ring fully in frame |
| 6 | `gen/ref2-rooftop-colonist.png` | `gen/cand-d-rooftop.png` | edit D: calmer left, add a colonist |
| 7 | `gen/ref3-hero-calmer.png` (v1) | `gen/ref1-colonist-teal.png` | edit: burly hero, shadow above the wordmark, less saturation |
| 8 | `gen/ref4-tech-hero.png` (**v2, shipped**) | `gen/ref1-colonist-teal.png`, `ref/ref-hero-back.png` | `gen/prompt-ref4-tech-hero.txt`: hero proportions, Ward technology, shadow above the wordmark |

Codex returns about 1670 x 942.

## Licence and provenance

- Key art: generated by OpenAI's image model through the Codex CLI on Carl's ChatGPT plan, 24 November 2026, from the
  prompts above. Inputs were Ashfall's own concept pictures, a capture of the game and the hero base's concept back
  view. No third-party artwork, photographs or trademarks were supplied. Use is subject to OpenAI's terms for that plan
  (which assign output rights to the user; confirm before a commercial release). Concept-derived art, not a render.
- Shade and wordmark: drawn by code from this programme's own curves and vector.
- Fonts: Sofia Sans Semi Condensed, SIL Open Font Licence (`design/fonts/OFL.txt`, `UI/Fonts/OFL.txt`).

## Seen in the game

Two development builds of the worktree (HEAD bca667dff plus this work), the second at 17:15; native run
`unity/tools/capture_main_menu_native.py` on the QA display: **52/52 checks passed**, no exceptions or UXML errors in
Player.log. Captures, layout snapshots, contact sheet and report in `art/ashfall_interface_20261124/evidence/main-menu/`.

Checked with real keys and pointer: no save, Start Game focused and Return starts a new game; with the fixture save,
Return on the freshly opened menu continues (what every native check does first); Continue focused with its summary
(two lines); a real pointer move over Settings moves focus there; New Game opens the confirmation with Keep my save
focused, Escape closes it with New Game focused, Tab to Continue and Return continues; Settings opens from the menu,
Reduced Motion switched there stops the drift (sky/ring/tree region identical 3 s apart, 0.0 mean difference, 7.0
with the drift on), Escape returns to the menu with Start Game focused; the custom elements resolve from UXML (the
wordmark element is 440 x 49), the HUD is hidden, the build label reads "BUILD 0.1.0 · DEVELOPMENT".

Looked at beside the boards (1080p and 720p, all states): the art, shade, wordmark (clean, antialiased Painter2D
edges), layout, colours, focus bar, confirmation and corners match `board.png` / `board-720.png` /
`board-confirm-720.png`. One difference: **letter-spacing**. UI Toolkit in Unity 6000.6 applies it in TextCore em/100
units (about value x font-size / 100 px; measured from these captures and the old menu's: 2 px and 4 px gave no visible
tracking at 24 and 14 px, the old 112 px title showed its 12 px). So the capitals in the captures are untracked. After
the last build `StartupMenu.uss` was changed to 8px (2 px at 24 px) and 28px (4 px at 14 px); **that change has not
been seen in the game**. The Unity "Development Build" watermark sits in the bottom-right corner of development players.

Settings opened from the menu is still the old green panel (`a4-settings-1920x1080.png`) over the dimmed new art:
it is the HUD's modal, not part of the start menu's files.

Not verified: aspect ratios other than 16:9 (16:10, 21:9: scale-and-crop moves the arch and the shade edge), 4K, the
disabled Continue state in the player (too brief to catch; board only), banding of the shade on other displays,
whether the hero or tower read well to Carl, and the art at 100 % above 1080p.
