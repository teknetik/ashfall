# Integration: the four writers' work on one player (25 November 2026, task `integrate`)

The rig, HUD, workspace and applications writers' edits, built once and checked on that one player. No game file was
changed by this task. Every picture and every native result below is from the same player.

## The player

| | |
| --- | --- |
| Build | `integrate-final`, queued 04:59:52, finished **05:00:58** (`Build Finished, Result: Success`), revision `bca667dff` plus the working tree (`runs/build-integrate-final.revision`, `.dirty`) |
| Written | Newest file under `unity/AthenHill/Builds/LinuxDevelopment`: `AthenHill_Data/boot.config`, **05:00:44**. The data files keep the times of the build before (`globalgamemanagers` 04:49:08, `level0` 04:49:09, `sharedassets0.assets` 04:49:14, `Managed/AthenHill.Runtime.dll` 04:49:17): Unity's incremental player build rewrote only what changed, and no game file had changed since `rig-b4r` started (its revision record 04:46:53; no file under `Assets`, `ProjectSettings` or `Packages` newer than 04:45 apart from the files the wrappers put back). So this player holds the same game content as `rig-b4r`, which is the tree all four writers reported as final. |
| Nothing newer | After the last job (05:35), the only game files newer than 05:00:44 are `ProjectSettings/ProjectSettings.asset` and the four `Assets/Resources/PerformanceTestRun*` files, rewritten by the Edit Mode wrapper's put-back at 05:35:10 and identical to the commit (`git status` lists none of them). No other game file is newer than the player. |
| Changed files | `git status --short`: **100 entries**, 49 modified and 51 untracked (an untracked folder counts once). With every untracked file listed: 49 modified and 857 new. Under `unity/AthenHill/Assets`: 43 modified, 158 new (about half `.meta`); under `unity/tools`: 4 modified, 18 new. The same counts before the build and after the last job. |
| Compile | `python3 unity/tools/compile_check.py`: runtime 264, Editor 225, tests 101 sources, all OK |
| Other builds | None between 05:00:58 and the last native run (05:27:21), checked in `progress.log` before each job |

## Checks and tests

| Run | Result | Failures |
| --- | --- | --- |
| `check_anchor_foundation_native.py` (`integrate-foundation`, 05:05) | **223 / 223** | none |
| `check_hud_native.py` (`integrate-hud`, 05:08) | **57 / 57** | none. One step not done: "no nametag drawn to test (1920x1080 Full)" |
| `check_anchor_inventory_native.py` (`integrate-inventory`, 05:11) | **74 / 74** | none |
| `check_anchor_pages_native.py` (`integrate-pages`, 05:14) | **66 / 68** | `1080: Ctrl+Left from the Assistant returns to Diagnostics` and `1080: F1 in Diagnostics closes it` (below) |
| `check_anchor_apps_native.py` (`integrate-apps`, 05:16) | **77 / 77** | none |
| Edit Mode, programme filter (`editmode-integrate-prog`, 05:29) | **496 / 496** | none |
| Edit Mode, every test (`editmode-integrate-all`, 05:35) | **1030 / 1031** | `AthenHill.Tests.AnchorShellTests.FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd` (below) |

No runtime exception in the player log of any of the nine native runs (checks and captures). No `Dev:` line in any
capture's layout dump (the dumps carry the feed's text: "Welcome back to Ward" is found in them).

### The pages check's two failures

From `runs/integrate-pages.out`:

```
PASS 1080: F1 switches to Diagnostics :: "Lattice"
PASS 1080: Tab inside Diagnostics moves focus and stays in Diagnostics :: {"state": "Lattice", "focused": "lattice-port-implant_wrist"}
PASS 1080: Ctrl+Right from Diagnostics opens the Assistant :: "Slate"
FAIL 1080: Ctrl+Left from the Assistant returns to Diagnostics :: "Slate"
FAIL 1080: F1 in Diagnostics closes it :: "Slate"
```

Ctrl+Left pressed in the Assistant, straight after Ctrl+Right opened it, leaves the state at `Slate`; the next
assertion (F1 from Diagnostics closes it) then fails because the state never returned to Diagnostics. The check
(`unity/tools/check_anchor_pages_native.py:480-483`) presses Ctrl+Right, then Ctrl+Left, with no click in between.
Same two failures as the workspace writer's `workspace-pchk3` and `workspace-pchk4`; the check's 720p half has no
Ctrl+arrow steps. The same check's Ctrl+arrows between the character pages passed (Equipment to Implants to Stats and
back). The applications check has no Ctrl+arrow step out of the Assistant; its Alt+arrow history and its bar clicks out
of the Assistant passed. Not traced here (SlatePanel is the applications writer's).

### The Edit Mode failure

From `runs/editmode-integrate-all.summary`:

```
editmode Failed(Child) total 1031 passed 1030 failed 1
  FAILED AthenHill.Tests.AnchorShellTests.FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd   the third would cross the edge   Expected: 2   But was:  3
```

The test (`Tests/Editor/PackPanelTests.cs:556`) asks `AnchorInventoryLayout.FitCount({100, 80, 120, 60}, 300, 0)` for 2:
the third hint ends exactly at the edge. `FitCount` (`Scripts/InventoryView.cs:163`, `if(used>available+.5f)return i;`)
counts a hint that ends at the edge, within half a unit, as fitting, and returns 3. Both the test and `FitCount` are
uncommitted work of this programme. The class `AnchorShellTests` lives in `PackPanelTests.cs` but its name is not in the
programme filter (the filter's `PackPanel` matches `PackPanelTests` only), so the writers' 495 and 496 runs never ran it.

### Recorded, not asserted (foundation check)

- T23b / T23c, the whole arm against the HUD blocks: at 1080p bare 3,706 arm pixels in hotbar slots (slot 1 3,634, slot
  2 72) and 53,489 in the level block; armoured 9,390 in slots 1 to 4; at 720p bare 1,639 in slot 1 and 26,148 in the
  level block. The rig writer left this to the HUD writer and Carl.
- T14, smallest lettering: 12.9 px at 1080p (14-unit text); 8.6 px at 1280 x 720 (the rule is for 1080p; reported).
- Opening measured by wall clock with the harness's polling: 0.51 s at 13:00, 0.52 s at 20:30 (the game's own latency
  is asserted by O2 and passed).

## Pictures

All in this folder; `tools/make_a3.py` makes them from the capture runs (one stage at a time) with the writers' own
tools, unchanged: `final/a3-hud/make_sheets.py`, `final/pages/tools/rectify.py`,
`review-2/workspace/tools/rectify_review.py`, `final/a3-apps/tools/pairs.py` and `sheets.py`. Capture runs:
`integrate-hudcap`, `integrate-invcap`, `integrate-pagescap`, `integrate-appscap` (each `1/1`, "could not do 0
step(s)"); the shot frames are the foundation check's own (`integrate-foundation`). Each picture was looked at before it
was kept.

### The shot (Anchor open on Inventory, first person)

| File | What it shows |
| --- | --- |
| `shot/pair-c3-1300-tab-first.png` | 13:00, bare arm, beside concept 3 at the same height (the check's own pair). Forearm from the lower left, device below the surface's lower edge, the fan meets the back of the surface, mark inverted |
| `shot/pair-c3-2030-tab-first.png` | The same at 20:30 |
| `shot/pair-c3-1300-armoured.png` | 13:00 with glove and arm guard, beside concept 3 |
| `shot/1300-02-tab-first.png`, `shot/2030-02-tab-first.png` | The two frames alone, 1920 x 1080 |
| `shot/1300-18-tab-720-bare.png`, `shot/pair-c3-1300-18-tab-720-bare.png` | 1280 x 720, bare, alone and beside concept 3: the HUD blocks take a larger share of the frame; the arm runs under the level block and slot 1 |
| `shot/1300-18-tab-720-armoured.png` | 1280 x 720 armoured |
| `shot/1300-large-tab-first.png` | Larger Text (the inventory capture's whole frame, armoured fixture): bar entries other than Inventory as icons only, the card with two sockets |
| `shot/1300-12-tab-third.png` | Opened from third person: pushed in to the first-person shot |

### The HUD

| File | What it shows |
| --- | --- |
| `hud/pair-c2-1300-explore-third.jpg` | 13:00, third person, Interface Full, exploring at the spawn gate, beside the whole of concept 2 at x1.148 (1920 x 1080 each) |
| `hud/pair-c2-2030-explore-third.jpg` | The same at 20:30 |
| `hud/strip-c2a-1300-explore-third.jpg`, `strip-c2a-2030-...` | The HUD writer's layout: concept 2's HUD strip (2a) at one pixel per 1080p pixel above our frame |
| `hud/contact-states.jpg` | 20 states: Full and Adaptive, first person, scan merchant and colonist, rifle, low vitality, Device first person, droid without sensor, burn zone, Larger Text, 720p, Larger Text at 720p, edge pin, Device at 720p with Larger Text, 20:30, Threat Analysis, Tactical Sensor resources |
| `hud/1300-20-explore-third-720.png` | 1280 x 720 |
| `hud/1300-19-larger-text.png`, `hud/1300-22-larger-text-720.png` | Larger Text at 1080p and at 720p |
| `hud/1300-21-device-first-720.png` | Device state at 720p |
| `hud/1300-30-droid-threat-analysis.png` | Outer Berms: scan card with the droid's still, RESOURCES (NEARBY), threats, survey disc |

### The workspace

| File | What it shows |
| --- | --- |
| `workspace/pair-c1-1300-items.png` | The Items page rectified (true aspect 1.544) beside concept 1's workspace rectified at its own aspect, 13:00, the worn rifle picked |
| `workspace/pair-c1-2030-items.png` | The same at 20:30 (a faint lamp streak of the world shows through the header) |
| `workspace/contact-pages.png` | 25 rectified frames: Items (weapon, More, consumable, night, Larger Text, 720p), Equipment PRIMARY, SECONDARY, socket, ARMOUR & KIT, chest; Implants and socket; Stats derived, attributes, skills; Craft; Diagnostics; night; Larger Text; 720p |
| `workspace/rect/` | Each of those 25 rectified alone (1305 x 845, 1.5 px a unit) |
| `workspace/frame-1300-720-inv-weapon.png` | Whole 1280 x 720 frame of the Items page |
| `workspace/frame-1300-large-inv-weapon.png` | Whole Larger Text frame of the Items page (the same frame as `shot/1300-large-tab-first.png`) |
| `workspace/frame-1300-720-diagnostics.png` | Whole 1280 x 720 frame of Diagnostics |

### Map, Journal, Assistant, first start

| File | What it shows |
| --- | --- |
| `apps/sheet-map.png` | Board beside game: Berms tracked, a place chosen, whole sheet, Larger Text, 20:30, 720p |
| `apps/sheet-journal.png` | Missions, pinned, Ward notes, completed, Larger Text, 20:30, 720p |
| `apps/sheet-assistant.png` | Schematic page with the Archivist's answer, index, search, sealed, no match, Larger Text, 20:30, 720p |
| `apps/sheet-boot.png` | First start: early, complete, Reduced Motion with Larger Text |
| `apps/pairs/pair-*.png` | Each pair alone |

Seen on the way, not judged against anyone's list: in `apps/pairs/pair-1300-map-berms.png` the right column's foot cuts
the "Hill Tree" row in half; in the Assistant the Archivist's answer runs to the panel's right edge ("with her Bore It");
the sealed page's body is an empty framed area below its notice; the footer of `shot/1300-12-tab-third.png` shows
"Lock" twice (key and mouse).

## Not run or not verified

- The game's older native checks were not run on this player: city loop, range tutorial, rifle quest, home and
  journal, Field Supply, Berms expansion, gunner separation, next-level enemies, NPC life, conversation camera, world
  map, interface, gate names, loadout, freight, burn zones, Linn's voice, music mix (`check_music_mix_native.py` is new
  in this tree), the main menu capture. Nor the four changed older tools in this tree (`check_draggable_ui.py`,
  `check_settings.py`, `check_settings_options.py`, `check_ui_reference.py`, the last one retired by the workspace
  writer).
- No frame time measured (Anchor closed or open, applications open); no A/B against an earlier build.
- No motion judged (opening, sway, fades, nametag slide), no 4K, Reduced Motion only in the first-start frame.
- No nametag at 1920 x 1080 (none in view in the HUD check).
- The post-processing probe is a separate task; nothing here has post-processing.
- Nobody has played this build; no sound was listened to.
