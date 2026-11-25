## Integration report

**Player.** I built `integrate-final` once; it finished at 05:00:58. The newest file in `Builds/LinuxDevelopment` is `boot.config`, written at 05:00:44. The data files keep their 04:49 times because the incremental build rewrote only `boot.config`: no game file had changed since `rig-b4r`, so this player has the same game content as `rig-b4r`. After the last job, the only game files newer than the player are `ProjectSettings.asset` and the four `Assets/Resources/PerformanceTestRun*` files. The wrapper put those back, and they match the commit. `git status --short` shows 100 entries (49 modified, 51 untracked), the same before and after the run. No other build ran in between.

**Totals, all on this one player:**
- `check_anchor_foundation_native.py`: 223/223
- `check_hud_native.py`: 57/57. One step could not be done: no nametag was in view at 1920x1080.
- `check_anchor_inventory_native.py`: 74/74
- `check_anchor_pages_native.py`: **66/68**
- `check_anchor_apps_native.py`: 77/77
- Edit Mode, programme filter: 496/496
- Edit Mode, every test: **1030/1031**
- No runtime exceptions in any of the 9 player logs, and no `Dev:` line in any capture.

**Failures:**
1. Pages check: `1080: Ctrl+Left from the Assistant returns to Diagnostics :: "Slate"`. The next assertion, `1080: F1 in Diagnostics closes it :: "Slate"`, then fails as a consequence. These are the same two failures as `workspace-pchk3`/`pchk4`. I did not trace the cause; it is in the applications writer's Assistant (`SlatePanel`).
2. Edit Mode: `AthenHill.Tests.AnchorShellTests.FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd`, "the third would cross the edge, Expected: 2 But was: 3".
   - `FitCount` in `InventoryView.cs:163` (`if(used>available+.5f)return i;`) treats a hint that ends exactly at the edge as fitting. The test at `PackPanelTests.cs:556` expects it dropped.
   - The class is not covered by the programme filter, so none of the writers' runs included it.

**Recorded by the checks but not asserted:** at 1080p the bare arm covers 3,634 px of hotbar slot 1 and 53,489 px of the level block. At 720p the smallest lettering is 8.6 px.

**Five most useful pictures:**
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3/shot/pair-c3-1300-tab-first.png
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3/hud/pair-c2-1300-explore-third.jpg
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3/hud/contact-states.jpg
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3/workspace/pair-c1-1300-items.png
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3/workspace/contact-pages.png

The Map, Journal, Assistant and first-start pictures beside their boards are `apps/sheet-*.png` in the same folder. The README lists every picture: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/a3/README.md

**Noticed in the frames but not checked by any script:**
- The Map's right column cuts the "Hill Tree" row in half at its foot.
- The Archivist's answer runs to the panel's right edge.
- The third-person-opened frame's footer shows "Lock" twice.

**Not run:**
- The game's older native checks: city loop, range tutorial, rifle quest, home/journal, Field Supply, Berms, gunner separation, next-level enemies, NPC life, camera, world map, interface, gate names, loadout, freight, burn zones, Linn's voice, music mix and the main menu.
- The four modified older tools: `check_draggable_ui.py`, `check_settings.py`, `check_settings_options.py`, `check_ui_reference.py`.
- Frame time, motion, 4K, Reduced Motion outside the first start, and nametags at 1080p.
- The post-processing probe, which is a separate task. Nobody has played this build or listened to its sounds.

I changed no game file. The only files I added are evidence and scripts under `final/a3/`.
