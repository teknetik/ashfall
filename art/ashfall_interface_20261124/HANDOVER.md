# Ashfall interface rebuild: handover

Written 25 November 2026, 06:40, when work stopped because the week's usage was nearly spent. It says what you can
play, what state the code is in, and what is left, in order. The full history is [PROGRESS.md](PROGRESS.md); the
binding decisions and Carl's words are in [ARCHITECTURE.md](ARCHITECTURE.md); his brief is [BRIEF.md](BRIEF.md).

## 1. The build to play

`~/code/ao2/unity/AthenHill/Builds/batch-interface-20261125/AthenHill.x86_64`

- A development build of this branch as it stood at 05:00 to 06:17 on 25 November (the player the last checks ran
  on, copied unchanged). It uses the normal save. No save field was removed or renamed.
- The previous playable build, `batch-final-20261124` (main), was left in place because nobody has played the new
  one. Delete whichever you do not want: the rule is one build.
- **New in it:** the play HUD (Lattice), the wrist device and its projected workspace (Anchor: Tab, F1, J, M, L, with
  Ctrl+Left and Ctrl+Right between the nine applications), Inventory with weapon inspection, Equipment, Implants,
  Stats, Craft, Diagnostics, Map, Journal, Assistant, the first start, the main menu, three more music tracks.
- **Still the old interface in it:** talking to colonists, shop counters, loot, the home locker and bunk, the
  workbench and fabrication bench, the hand-assembly benches, the Lattice Jack, pause and Settings.
- **Checked on this player** (`evidence/match-reference/final/a3/README.md`): Anchor shot 223/223, HUD 57/57,
  Inventory 74/74, Map/Journal/Assistant 77/77, character pages 66/68, Edit Mode 1030/1031.
- **Known faults in it:** Ctrl+Left out of the Assistant does nothing (Esc and the bar still work). The hand is
  smaller and flatter than Carl's painting. Daytime HUD backings are dark plates. Larger Text breaks Craft, the
  ARMOUR inspector and Diagnostics. Some worn-kit leader lines end at the wrong body part. No anti-aliasing (see 4).
- **Not done:** nobody has played it. The game's older native checks (city loop, range tutorial, rifle quest and the
  rest) were not run on this branch, and `check_showcase_gate_names.py` will fail (the map writes "EAST GATE").
  The new interface sounds are not wired in.

## 2. State of the code

- Worktree `~/code/ao2/.claude/worktrees/ashfall-interface`, branch `claude/ashfall-interface`, cut from main
  `bca667dff`. **Nothing is committed**: about 100 changed entries (49 modified, 51 untracked). Committing it as it
  stands is the first thing to do, when Carl says so.
- The tree is the build above plus three small changes made at 06:23 to 06:26, never built:
  `Resources/Interface/Station.uss` and `System.uss` (empty, with marked sections) and `Scripts/CityHud.cs`
  loading them. `python3 unity/tools/compile_check.py` passes.
- Unity jobs go through the wrappers in `~/.local/state/ward-programme/ashfall-interface-20261124/` (`build.sh`,
  `native.sh`, `editmode.sh`, `run.sh` and `wait.sh` for detached jobs, `wait_file.sh`), one at a time on the shared
  lock. Builds were killed by the memory watchdog about one time in four overnight; retry.
- **What is in git and what is only on disk.** The commit of 25 November holds the code, the game assets (the
  device model, fonts, menu art, scan stills, music), the tools, and from this folder what the repository's rules
  version under `art/`: notes, specifications, scripts and manifests, plus the boards' and the kit's small HTML,
  CSS and SVG sources, added by hand. **All other media here is untracked and exists only in this worktree** (about
  2.4 GB): Carl's concept pictures, every evidence picture and teaser, the board renders and their backdrops, the
  device's Blender files and renders, the interface sounds in `audio/` and `audio_elevenlabs/` (paid generations,
  not yet in the game), menu art sources, and the music masters in `art/music_mix_20261124`. Do not remove the
  worktree before copying what matters. A 34 MB stray file `out` in the repository root is not committed either;
  nobody has looked at what it is.
- Where things are, under this folder: `maps/` (code maps), `design/` (the kit: tokens, fonts, icons), `device/`
  (the Blender wrist device), `boards/` (target pictures and `SPEC.md` for every screen the concepts do not show,
  with the shared `RULES.md`), `anchor/README.md` and `anchor/APPS.md`, `hud/README.md`,
  `evidence/match-reference/` (measurements, reviews, the integrated record, every agent's report),
  `evidence/teasers/` (what Carl was sent).

## 3. What is left, in order

1. **Carl's decisions.**
   - The first-person arm: slimmed to 0.75 (set now) or the hero body's own
     (`evidence/match-reference/final/a3-shot/arm-ab-day.png`).
   - Whether the rebuilt main menu is the look for pause and Settings. He was sent it and has not said.
   - Dark backings under the HUD by day: they bring lettering to 3:1 over sand but contradict ARCHITECTURE 4.2 and
     the concept, which has almost none.
   - The board designers' questions, each with a recommended default, at the end of `boards/VERIFY-1.json`.
   - Post-processing (section 4).
2. **Build the remaining screens from their boards.** The run was started and stopped six minutes in. Its script is
   ready to launch again as it is:
   `~/.claude/projects/-home-teknetik-code-ao2--claude-worktrees-ashfall-interface/7f733644-b9e0-4be9-8bb2-1b52c0511c54/workflows/scripts/ashfall-wave-2a-stations-wf_33bfb014-483.js`.
   Five writers with one owner per file and a request file (`evidence/match-reference/final/a4/REQUESTS.md`):
   conversation and the pause column (the owner of `CityHud.cs`), counters and loot and the locker, benches and the
   relay, Settings and photo mode, and fixes to the workspace and applications; then one integrator and five
   verifiers. Expect four to five hours and several million Opus tokens.
3. **The three known failures**, which that run's last writer also has: Ctrl+Left out of the Assistant
   (`Scripts/Slate/SlatePanel.cs:83` made the page focusable); `AnchorShellTests.FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd`
   (`InventoryView.cs:163` allows half a unit); the gate-names check (`WorldMapPanel.cs:360`, and the catalog notes
   moved to `journal-ward-notes`).
4. **The verifiers' lists** for what is built: `evidence/match-reference/final/a3/reports/verify-0.md` (shot),
   `verify-1.md` (HUD), `verify-2.md` (workspace pages), `verify-3.md` (applications). None called its part finished.
5. **Sounds.** `audio/` (synthesised set) and `audio_elevenlabs/` (seventeen hero sounds, ledger) are made and not
   wired into `CityAudio`. Nobody has heard them in the game.
6. **The older native checks.** Run them all on this branch and repair what the new element names broke
   (`maps/tests-contract.md`, `maps/qa-tooling.md`). `check_draggable_ui.py`, `check_ui_reference.py`,
   `check_settings.py` and `check_settings_options.py` were modified and not run.
7. **The device model**: its independent review was lost and is still owed; the strap ring stands proud of the
   wrist, arm guards read as a cast, its lamps cast no light.
8. **Clean-up**: remove the old sheets (`UI/CityHUD.uss`, `UI/LatticeTerminal.uss`, `Resources/LatticeShell.uss` and
   the pack's) once every screen has moved; reconcile `design/KIT.md` with the eight items at the end of
   `boards/RULES.md`; the kit's test fixes the icon count at 128, which blocked an outline body figure for the
   vitals; a stray cyan line in the scene at the Lattice Jack court shows through the HUD's left side.
9. **Documents**: `unity/DESIGN.md`, `unity/README.md` (controls), `unity/EDITING.md`, the rows in `AGENTS.md`.
   `lore.md` already records the Anchor's name.
10. **Then**, when Carl says: commit, merge to main, replace the single playable build, measure frame time against
    main (the Anchor open costs +0.3 to +0.5 ms; nothing else was compared).

## 4. Found on the way: the game has never run post-processing

`Assets/Settings/PC_Renderer.asset` has had no post-processing data since 7 September 2026, and the installed URP
switches post-processing off without it. So no build has had tone mapping, bloom, a colour grade or anti-aliasing,
whatever Settings says. Assigning the data as things stand makes the game look wrong: daytime falls to about a
third of its brightness, night goes mostly black with yellow blotches, and a drawn weapon grades the frame twice
(`evidence/match-reference/probe-post/README.md`, with sheets). The asset was restored and nothing is changed. Making
it right is a rendering job of its own: retune the grade, stop the double grading, pick an anti-aliasing that runs
(TAA is switched off by the camera stack; SMAA works).

## 5. What not to repeat

- Carl's paint-overs (concepts 3 and 4) show proportions and angles only. Design and content follow concepts 1 and 2.
- Never message a running workflow agent: it starts a second copy. Stop the run, change the script, start again.
- Route a reviewer's findings by a name fixed in the result schema, not by a name the reviewer writes.
- Independent verifiers always find fifteen more items. Fix failures and what Carl would see first, then show him.
- The briefs call the start menu "accepted". It is built and verified; Carl has not judged it.
- Other work not part of this branch: the voice backlog on `claude/musing-moser-311106` is unmerged and unheard, and
  "Dust of the Giants" is 5.7 LU quieter than the other music (his file, not changed).
