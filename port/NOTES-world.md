# World port notes (the Outer Berms and everything beyond the city edge)

Area: bringing the rest of the world across after the slice (1 Dec 2026, world wave). Owner files: Unity exporter
(`unity/AthenHill/Assets/AthenHill/Editor/UnrealExport/`, wrapper `~/.local/state/ward-programme/unreal-slice/unity-export/export.sh`),
importer `unreal/Ashfall/Content/Python/ashfall/` (except `import_characters.py` and the people agent's files), the level
`/Game/Ashfall/Maps/L_Ward`, `Tools/qa/check_world.py`, `Tools/qa/measure_world.py`, the `[ConsoleVariables]` VRAM block,
evidence `unreal/evidence/port/20261201/world/`.

## State / next steps (keep current; 2 Dec 2026, 10:20)

Packages: `builds/port1` (10:17, relay collision; check_world 35/35 on it, `native/port1-world6`), `builds/port1.replaced-20261202T101716`, `builds/port1.replaced-20261202T052154`,
`builds/port1.replaced-20261202T061515`, `builds/slice3`. No build folder is deleted without Carl's yes.

Checks on the 06:15 package (native `port1-loop3`, `port1-world5`; people `port1-people2` on 05:21):
- check_slice_loop 48/52. FAIL 42-44 (trade buy/sell/disabled) and 51 (log Error "No session subsystem; dialogue and
  trade screens are inert"): session-core area. Not world.
- check_world 33/35. FAIL 34: same session log error. FAIL 27: one drop point (-110,-10) on a slope steeper than 45
  degrees (footprint band 5.49-6.47 m over 0.8 m): the capsule slides, as in Unity; the steep cut-off is now 0.8 m
  (45 degrees). Walk out of the West Gate, run, 21 landmarks, 72 holes-survey drops, 6 cameras: PASS.
- check_people 36/37: only the session log error. Mira's greeting (new take) voiced: PASS; Rell/Ossa on ground: PASS.
- Cooked log (loop, world, people, measure): 0 "missing usage flag", 0 "Default Material", 0 overflow/oversubscribed.
- measure_world `native/port1-measure3/results.md`: game VRAM ~5.2 GB, process RAM 3.9 GB. 100 %: city 32.6-49.9 fps
  (hill 20:30 worst, p99 37 ms), Berms 39.4-49.0; default 73 %: city 42-68, Berms 54.6-67.7. One level is kept.

Replacements (`replacements.json`, step `replacements` after every `place`/`people`): ON berms_relay (own triangle
collision; the original 7.0 x 9.0 x 8.1 m box is removed from the collider set), mx_scrap_heap_a, roadside_scrap.
OFF but installed: mission_terminal, ring_gate, district_gate, hill_billboard, mx_scrap_heap_b, depot_litter (reasons
in the json `note`s). Sheets: `unreal/evidence/port/20261202/replacements/sheets2/` (nine game cameras, 13:00/20:30)
and `sheets/` (first round, close relay and gate views). Left panel = Unreal with the original model.
Open: VRAM cost of the ON props not measured on its own; the QA bridge has no HUD switch, so frames carry the HUD.

Data for other agents: done (see Log). 

## Log

After the 00:35 reboot (00:50): GPU work on hold (BAR1). `r5` people,replacements (all off) ran clean on a fresh build.
Repackage of port1 failed at 00:47 in the interface agent's `UI/AshfallUiSubsystem.h` (UAshfallSystemWidget missing);
`builds/port1` is still the 21:37 package (no collision fix, no new voices, no current people). A monitor retries
build -> game target -> `ue_package.sh port1` every 3 min. Queued for when the hold lifts:
`~/.local/state/ward-programme/unreal-slice/world_queue.sh A` (loop, world, people checks, measure_world, cooked-log grep)
then `world_queue.sh B` (replacements on, capture, sheets2), then choose defaults, repackage, remove slice3.

Blocked at 00:35 (2 Dec): editor build fails in the interface agent's `UI/AshfallDialogueWidget.cpp` (undeclared
DialogueResponseWidth, Space3); the people step aborts ("AshfallNpc has no property 'variant'") until that build
succeeds. Level state: placed (r3) WITHOUT replacement actors. Captures: originals `game-run/repl-off2`, replacements on
(partial, watchdog NVRM kill) `game-run/repl-on`; first round (bad camera framing) `replacements/sheets`.
Resume: `build_ready.sh` until it passes -> `ue_pass.sh people,replacements TAG` (replacements.json: all off) ->
set chosen ON ids (proposed: mx_scrap_heap_a, roadside_scrap, berms_relay after a look; district_gate OFF = does not
fit, 14.0 x 6.0 m vs 11.5 x 3.4, plaques/banners lost; mission_terminal OFF = 43 % wider, no emissive screen) ->
on-capture with the same 9 cameras -> sheets -> package port1 -> check_slice_loop, check_world, check_people,
measure_world -> remove slice3.

Next: `ue_pass.sh place,verify,people` (collider fallback rebuild) -> package port1 again -> check_slice_loop,
check_world, check_people on it -> remove slice3 if they pass (or the remaining FAILs are others' areas, recorded).

## Log (earlier state)

Done:
- Exporter `--whole-world` (scene step): nothing omitted at the city edge, every renderer/collider/decal/light/probe/audio
  record carries `citySide`; header `wholeWorld`; counts `beyondCityEdge`, `renderersBeyondCityEdge`. export.sh caps now
  env-configurable (`EXPORT_HIGH/MAX/SWAP`); the whole-world scene step needs 20/22 GB + 3G (killed by the watchdog at
  16/18+2G, PSI 69 %). Slice scene.json kept as `port/export/scene-slice-20261201.json`. Unity scene sha256 unchanged
  (ec685c8b...), git status unchanged.
- Export: 9,846 renderers (3,202 beyond the edge), 3,258 meshes (78 empty in source, all "no vertices"), 861 materials,
  1,550 textures, 316 lights, 869 decals, 2,407 colliders; verify clean.
- Unreal import (runs pass-w1, pass-w2): textures 1,560 (+10 derived layers), meshes 3,180, 861 MIs, L_Ward 9,596
  instances in 5,865 ISM components / 80 containers, 1,866 primitive + 512 mesh colliders, 314 lights, 869 decals,
  987 cameras, 177 landmarks; place verify OK. Nanite on 1,151 meshes.
- Nanite rule extension (scene.nanite_decision + mesh_instance_stats): for meshes used only beyond the edge, bounds use
  the largest instance scale (Berms scatter rocks are 0.2 m meshes scaled up) and opaque meshes with >= 300 triangles
  used >= 12 times get Nanite. City meshes keep their slice decisions.
- Ground: `M_WardBermsGround` (look_masters.BERMS + ground.py) re-authors Berms Ground V2/V3 (splats, region masks,
  5 layer arrays cut into per-layer textures by libvips, index bombing, height blend, rock triplanar + strata, ripples,
  grit, relief normals, varnish/scorch/glass, simplified burn pockets with ember emission). Unity in-shader haze not
  ported (Unreal fog). `Hill Ground`, `Desert Terrain` (V1) and `Berms Ground` V1 are used by no active renderer in the
  saved scene, so not re-authored.
- Unity R17 reference frames: `unreal/evidence/port/20261201/world/unity-ref/` (6 Berms cameras x 13:00/20:30).

NOT done (blocked / next):
1. The new master has never been compiled with a real RHI (headless passes save it uncompiled). First game run must be
   checked for shader compile errors on `M_WardBermsGround`.
2. Uncooked game runs world1/world2 failed at start: `libUnrealEditor-Ashfall.so: undefined symbol AAshfallPerson::BeginPlay`
   / then `Npc/AshfallPerson.cpp:404 incompatible operand types` - the people agent's work in progress. Rebuild
   (`ue_build.sh`) once their file compiles, then `ue_game.sh worldN unreal/Ashfall/Tools/qa/check_world.py`.
3. Game lookbook at the same 6 cameras (`LOOK_CAMS=... ue_game.sh TAG .../look/tools/game_lookbook.py`), sheets with
   `look/tools/sheet.py` against unity-ref, fix the master.
4. `ue_package.sh port1`; `ue_native_check.sh` with check_slice_loop.py, check_world.py and measure_world.py; grep the
   packaged log for "missing usage flag", "Default Material", overflow messages; then remove `builds/slice3`.
5. inspect: 1 mesh with a real bounds mismatch (`46a9d6b0..._4300000`, Shop_retrofits_Structure_north_avenue_nf, Nanite);
   the other Nanite bounds differences are now warnings (`boundsNaniteQuantised`).
6. The place step removes every `ashfall.imported` actor and re-places them; the people agent must re-run their
   placement step after any re-place.

Also changed: Tools/tests/test_look.py (Berms ground now has a master) and test_scene.py (Mira's clips may include
more than idle/talk, after the people agent's characters.json) so ue_pass.sh's unit-test gate passes.
