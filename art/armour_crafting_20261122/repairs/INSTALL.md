# Walk-in Repairs: install (phase 1)

Written 22 November 2026. **Nothing here has been run in Unity.** The Editor pass compiles against a copy of the C#.

| File | What |
|---|---|
| `unity/WardArmouryPass20261122.cs.txt` | Editor pass: `models`, `install`, `verify`, `rollback`. Kept out of `Assets` until installed |
| `unity/install.sh` | guard, Unity lock, backups, capped run, rollback |
| `unity/patch_street_layout.py` | the source side of the handcart move (`--check`, `--reverse`) |
| `unity/state.json` | written by the first run: what it found. **Commit it**, rollback depends on it |
| `unity/rollback/` | backups (local, ignored by git) |

## Run order

1. `apply.py` (talk rule, test, label, QA references). `phase1.sh` runs every step here in order.
2. Make sure `staged/` is current: `blender.sh art/armour_crafting_20261122/repairs/author_staged.py`.
3. `bash art/armour_crafting_20261122/repairs/unity/install.sh install`
   - It waits for Carl's game, other Editors and the Unity lock.
   - It copies the pass into `Assets/AthenHill/Editor` and takes it out again if that does not compile.
   - It patches `layout.py` once the scene has saved.
   - If `verify` fails, the scene is already saved. Read
     `unity/evidence/armour_crafting/20261122/repairs/verify.json`, then fix and re-run, or roll back.
4. Make the QA edits below. **The range primer and the city loop both fail without them.**
5. Run Edit Mode, then build.
6. Native: city loop, range primer (it runs `city_loop_check.py`), NPC life, conversation camera, the north avenue
   route, a lookbook of `cam_armoury_*` at 13:00 and 20:30, and an A/B at hill, avenue and gate against
   `batch-sh-armoury22` (armour22 was deleted on 22 Nov; run `phase1.sh` with `ARMOURY_BASE=sh-armoury22`). The plan allows 1 ms at the avenue. The avenue already measured 56-59 fps on 22 November.
7. Add the rows to `AGENTS.md` and `unity/EDITING.md`.

Rollback: `bash art/armour_crafting_20261122/repairs/unity/install.sh rollback`. It restores the files and prefab, then
undoes only this pass's scene edits, so later work in the scene survives. Undo the QA edits by hand. The Editor script
and `WS_Ember.mat` stay (both harmless). The last resort is `unity/rollback/first/AthenHill.before.unity`, which loses
every later scene change.

## What changes in the scene

- `Ward shops (north avenue)/Repairs`: open model, walk-in colliders, same GUIDs.
- New root `Repairs armoury interior`: InteriorLighting, four lamps, probe, inactive station, six cameras.
- `Colonists/npc_torr`: (9, 0.25, -12) facing +Z becomes **(24.25, 0.5, 8.4) facing -X**, out of the bay. The agent,
  definition, barker, prefab and child colliders are untouched. Talk range and bark radii are measured from this root,
  and the look-at, voice and conversation camera work from the agent's transforms, so all follow it.
- Seven review cameras framed on Torr move rigidly with the root: `cam_arms_torr`, `cam_arms_talk_torr`,
  `cam_npcs_torr_face`, `cam_npcs_torr_body`, `cam_night_torr_talk`, `cam_motion_npc_torr_close`,
  `cam_motion_npc_torr_full`.
- The cart group moves to the south end of the porch (z 5.2-5.9, clear of the bay at z 5.95-9.35). The layout's own
  validator gives 0 problems with the new lines.
- New landmarks: `armoury` (15.9, 0.5, 7.65) and `armoury_bench` (22.45, 0.5, 8.4). `mission_slab` stays.

## Risks

1. **Talking through the back wall: decided 22 Nov.** `GameSession.Nearest` was distance only, and the yard is 1.25 m
   behind Torr. `apply.py` adds an opt-in `NpcAgent.talkNeedsSight`; the pass sets it on Torr alone, so no other
   colonist's counter talk changes. `verify` fails if Torr answers from outside or is out of sight at the bench.
2. **The station can't have its own E prompt in phase 2.** Talking wins over world prompts, and all of the bench front
   is inside Torr's talk range. Use the `fabricator` dialogue action with `NpcAgent.workbench`, as Brann's dialogue
   does, or move Torr's standing point.
3. **The city visit now needs a walk indoors.** Torr still counts as one of the four. The journal's pointer follows
   the transform, but a new player has to find the bay.
4. **Light count.** Four more real lights while the room is in view. Interior lamps are only counted by
   `LightBudget`, never faded, and the OpenGL player draws 32 per camera. Check the avenue at 20:30 for lamps
   dropping out. There is no bay spill and no bounce fill, unlike Salvage, to keep the count down.
5. **Reflection.** The probe reuses Salvage's baked cubemap, since a bake needs a graphics run. Bake the room's own
   one if the steel reads wrong.
6. **Older commands would undo this.**
   - `author_north_shops.py -- repairs` writes the closed shop. Use `author_staged.py`.
   - *Ward shops: Refresh models and materials* does not know `WS_Ember` or the `SS_*` materials. Run this pass's
     `models` after it.
   - Don't re-run `NightFacadePass`.
   - `WardShopsPass`'s north avenue verify may still expect `COL_Body`. Not checked.
7. **Tight behind the bench.** Torr stands in a 0.68 m gap. Check the idle and talk clips against the bench and the
   tool board.
8. **Sand.** Drift runs whose bounds reach the opening are set inactive and recorded. Look at what was retired.

## References to Torr at (9, -12), with new values

`apply.py` makes these edits. Paths are under `unity/tools/`.

| File:line | Now | New |
|---|---|---|
| `city_loop_check.py:38` | `('mission_slab','npc_torr')` | `('armoury_bench','npc_torr')` |
| `check_hall_district_city_loop.py:33` | `torr` route ends `torr_approach (10.6, 0, -10.6)` | `('avenue_west_stair', (12, 0, 0)), ('avenue_mid_north', (12.6, 0, 4)), ('repairs_lane', (12.8, 0, 7.65)), ('repairs_step', (15.2, .5, 7.65)), ('repairs_bay', (19.2, .5, 7.65)), ('torr_approach', (22.45, .5, 8.4))` |
| `check_hall_district_city_loop.py:34` | `field_supply_porch` starts at the step | prepend `('repairs_bay_out', (19.2, .5, 7.65)), ('repairs_off', (12.8, 0, 7.65)), ('avenue_cross', (12.6, 0, 0))` |
| `check_north_avenue_native.py:22` | `torr` route as above | the same new route |
| `check_north_avenue_native.py:23` | `linn` starts at the stair | prepend `('repairs_bay_out', (19.2, .5, 7.65)), ('repairs_off', (12.8, 0, 7.65))` |
| `check_npc_voices.py:60` | `('mission_slab', 'npc_torr', 'greeting')` | `('armoury_bench', 'npc_torr', 'greeting')` |
| `check_character_feel.py:26` | `(9.0, 0.3, -12.0, 'mission_slab')` | `(24.25, .5, 8.4, 'armoury_bench')` |
| `check_showcase_npc_life.py:16` | `TORR = (9.0, -12.0)` | `(24.25, 8.4)` |
| `check_showcase_npc_life.py:193` | `qa.goto('mission_slab')` | `qa.goto('armoury_bench')`. Backing off 4 m ends at x 20.25, inside the bay line |
| `check_showcase_camera.py:19` | `('Torr', 'mission_slab', (9.0, -12.0))` | `('Torr', 'armoury_bench', (24.25, 8.4))` |
| `capture_character_arms_native.py:47` | the same | the same |
| `devui/npc_roster.json:5` | area `Ward / Terminal court` | `Ward / Repairs` |
| `showcase_landmarks.json` | no armoury entries | add both landmarks. No loader of this file was found |

Indirect, no edit of their own: `check_checkpoint.py:102`, `check_weathering.py` and `check_salvage.py` run
`city_loop_check.py`; `unity/evidence/hill/20260930/run_cityloop.py` runs `check_hall_district_city_loop.py`.

Left alone on purpose:

- `mission_slab` used as a terminal-court view: `check_day_night.py:111`, `check_weathering.py:44,58`,
  `capture_npc_walkers_native.py:21`.
- QA saves that only list `npc_torr` as spoken.
- `Data/source-content.json:90`, the import record of the old web game.
- Archived drivers under `unity/evidence/` and the retired web game's `tools/`.
- `Editor/ImportMissionTerminal.cs:97`, a comment.

Edit Mode tests: none pins Torr's position. `SalvageShopTests` wants one enabled station, which the disabled marker
respects.

## Lines that assume the terminal court

In `Data/npc_torr.asset` and `Data/Barks/barks_npc_torr.asset`.

| Line | Now | Proposed |
|---|---|---|
| `greeting` | "The city looks quiet from the hill. Down here, every cracked terminal has someone waiting on a spare part." | still true indoors, so keep it for phase 1; phase 3's `torr_first` replaces it |
| choice `terminals` | "What is this slab used for?" | "What is the slab in the court for?" (a label, no voice) |
| `slab` | "It used to match shifts with maintenance crews. ..." | keep: it reads correctly with the new label. `check_npc_voices.py:83` expects it |
| bark | "If the slab says nothing, ask a person." | phase 3: "If the plate rings dead, don't argue with it." |
| bark | "Three terminals, two spare boards. Somebody's waiting." | phase 3: "Three plates, two harnesses. Somebody's waiting." |
| bark | "Screens act up after dark. Always have." | phase 3: "Forge reads truer after dark. Always has." |

All voiced changes wait for credits: after the 36 planned lines about 15 ElevenLabs credits are left until the
end-of-month reset.

## Not verified

- Anything in Unity: import, the prefab patch, GUID and override survival, lighting, the portal, `verify` itself.
- The material-substitution capture against the real imported material names.
- That `sharedMesh.vertices` can be read for every mesh the opening test meets (reported as OPEN if not).
- Colliders added since the 30 September audit. The walk-path sweep in `verify` is the check.
- The proposed QA routes have not been walked.
- Frame cost, and the light count at night.
- The four `Shop retrofits` north avenue meshes were decoded from their asset files and have no triangle in the
  opening. Other merged meshes, such as render chunks, are only tested by `verify`.
- The REPAIRS sign's hand-painted PLATE board from the plan is not built.
