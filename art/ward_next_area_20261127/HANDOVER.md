# Ward expansion — next area handover

## Assignment and authority

Carl's latest instruction: **“start on the next area, create a handover and start
it in a new session (new context window)”**. This file hands the ongoing Ward
city expansion to that fresh chat. Begin work, rather than returning only a plan.

Ward should become a compact city of a few thousand. Carl approved the first
residential block south of Vanguard Hall and allows existing objects to be moved
or deleted where that improves the expansion. Start the next adjoining area,
connect it coherently to the existing streets, make a playable scale greybox,
then finish its architecture/materials and lived-in detail to the current map's
standard. Read any existing district plan before choosing the site. The first
block's survey is not a surveyed or approved plan for the next site. If no
specific next area is named in current records, survey the adjacent east/west/
south possibilities and choose the strongest contiguous extension; a mixed
residential/work area is a reasonable provisional direction, not an already
approved new district. State the choice and continue without an unnecessary
permission loop. Do not regenerate the city or start unrelated game systems.

## Start here

Work on **Dawn**, `/home/teknetik/code/ao2`, native Linux Unity game only in
`unity/AthenHill`. Read current `AGENTS.md`, `lore.md`, `unity/EDITING.md` and the
linked production records. The existing checkout is
`codex/ward-residential-greybox`, last verified HEAD
`29539c3edde2531f903a53822dea12da501db4ff`. Reuse it and preserve its dirty state;
do not switch to main, reset, clean, recreate or copy over the saved scene.
There is substantial unrelated uncommitted HUD, bench and audio work. No commit,
push, Day/VPS work or deployment was requested.

Hindsight bank is `coding-agent::ao2`; recall/retain calls failed this session
because its balance is −$0.03. Treat that as a dated condition, try the required
recall normally, use the repository records if still unavailable, and do not
top up or delete memory. Kanban tools were unavailable. If available in the new
session, all project cards/lookups/comments must explicitly use **board="Ashfall"**.

## Delivered baseline — use this, not older handovers

The one playable installed player is:

`unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64`

Current tag **accumulation-r3**, delivered in the previous chat. Sources and proof:

- `art/ward_residential_weathering_20261127/README.md` — consolidated reusable
  asset catalogue, exact layouts, four original imagegen posters and prompts,
  authoring/recovery instructions.
- `unity/evidence/residential_weathering/20261127/README.md` — current native
  evidence, measurement conditions, honest performance limits.
- `art/ward_residential_dressing_20261127/README.md` and
  `art/courtyard_residents_20261127/README.md` — household meshes/materials and
  resident provenance, rigs, animation and budget.
- `art/ward_residential_greybox_20261127/README.md`, `ART-NOTES.md`, and
  `survey/south-residential-plan.json`, `survey/south-terrain-survey.json` — base
  block geometry and original terrain survey. Its README's opening household-r3
  label is historical: accumulation-r3 is now installed. The original source
  terrain survey predates the terrace mesh variants; inspect the current scene.

The current scene root is **Ward residential greybox (20261127)**. Separate
child layers hold the Blender finish, **Residential household dressing
(20261127)**, **Courtyard residents (Rodin 20261127)** and **Residential weathering
(20261127)**. Preserve current models, asset GUIDs and active layers. The new
area should have its own editable root, prefabs, source record and rollback.

### Existing block coordinates

Unity coordinates, metres, X/Z on plan:

- Terrace X −30…16, Z −86…−45, top Y 0: 46 × 41 m overall.
- Housing X −24…6, Z −80…−54; two/three storeys (6.4/9.6 m).
- Courtyard X −16…−2, Z −72…−54: 14 × 18 m, open north.
- Four-metre street centres: front Z −51, rear Z −83, west X −27, east X 10.5.
- Connections to original city: west X −22 at Z −45, approach to Z −31;
  east X 10.5 at Z −45, approach to Z −35. Both openings are 4 m wide,
  3.6 m headroom. Existing perimeter walls need deliberate new connections.
- Walk-in room at northeast of east wing, door X −2, Z −58. Other upper homes
  remain closed massing. Keep the present room and district routes usable.
- Development landmarks: `residential_west`, `residential_east`,
  `residential_court`, `residential_room`; review cameras `cam_residential_*`
  and `cam_rw_*`.

The block retains two balconies, nine textiles, 25 household props and four
Rodin residents (grower, mender, boy, girl). Its later wear layer adds 155 sand
pieces, 83 plant clumps, 113 props/litter and 105 projectors, including nine prints
of four new poster designs. The grower has an 18-second work pause; children
walk and stop for play. Do not accidentally reinstall the older Meshy models.

## Art direction and user feedback to carry forward

- This is a post-apocalyptic inhabited city. Include uneven sand accumulation,
  weeds in paving joints, growth through mortar/wall returns, aged posters,
  loose rubbish, saved repair stock and household clutter from the outset.
- **“not everything has to be so close to the walls”**: create convincing uses
  of open space, varied pockets and informal gathering/work spots. Keep doors,
  useful routes and play space walkable; avoid lining every object along a wall.
- Potted plants, textiles draped from some windows and occasional balconies
  are part of the established residential vocabulary. Avoid mechanically
  copying the same U-shaped block or scattering identical props uniformly.
- Carl explicitly requested **imagegen** posters. Four finished designs now
  exist: water conservation, repair, courtyard swap and Karaveen trade. Reuse
  them where appropriate; `poster-prompts.json` records the built-in tool prompts
  and `posters/` retains original RGBA files. Preserve their aspect ratios and
  torn alpha, and place prints on solid masonry between windows/doors.
- Prefer **Rodin through fal** for new 3D generation/rigging. Replacing older
  Meshy assets across the map is expressly **another round**, not this task.
  The $15 fal approval was for the first resident batch; its conservative ledger
  books $12.70. Do not assume that was an unlimited new-district budget. Follow
  current AGENTS spending authority; existing asset reuse and Blender authoring
  can proceed without new cloud generation. The four current residents use fal
  generation and rigging; 22 Meshy credits were only an explicit comparison.
- Lore is in `lore.md`: Tir, Ward, aquifers, Karaveen, Wardens, goods Tube network.
  Preserve the unknown cause of isolation; do not invent new faction history.

## Performance direction and known limits

Carl just said **“60 frames can be relaxed its an rtx 3060 its old”**, then cited
30 FPS as an acceptable visual-quality trade-off. The working direction stated
in chat and recorded in AGENTS is **steady 30 FPS on this RTX 3060, aiming higher
where practical**, with visual detail, responsiveness and frame pacing. Do not
chase a mandatory 60 by stripping art. Continue measuring added cost and hitches.
This is a target direction, not a frame cap or a graphics-setting change.

Current fresh checks: source compile 269 runtime / 230 Editor / 102 test sources;
reopened clearance 1,170 samples; native detail/table walk 18/18, connections
29/29, households/residents 92/92, city/range 10/10, installed smoke 29/29. All
345 packaged files retain the qualified inodes/sizes/mtimes; critical hashes
match. Runtime assembly remains byte-identical to the previous household build.
188 protected existing asset paths are unchanged; no pre-existing dirty status
entries disappeared. No fresh full Edit Mode run is claimed for this asset pass.

Matched private **3,072 MB streaming budget**, 1920×1080 High, OpenGL Core,
uncapped, RTX 3060 12GB / i9-10850K / driver 615.78.08, shared desktop:

- Residential walking 50.6 → 50.7 FPS; p50 16.72 → 17.90 ms,
  p95 42.07 → 38.37 ms, p99 57.92 → 48.45 ms.
- Existing-city walking 41.6 → 42.5 FPS; p50 19.90 → 20.54 ms.
- Camera runs vary substantially. The longer daylight avenue recheck is
  36.4 → 36.1 FPS, but the hill remains **40.1 → 30.3 FPS**
  (p50 24.67 → 34.83 ms). That cost is unresolved, not proven noise.
  Whole-city High/steady-30 pacing is not certified. Deep courtyard recesses
  also remain dim at 20:30. Keep these limitations visible in future reviews.
- Shipping defaults are unchanged. The QA residency override does not establish
  unrestricted default-budget High approval. GPU timing is unavailable, not zero.
- Telemetry peaked at 11,814 MiB driver-wide VRAM, minimum available RAM 6,803 MiB.

An initial 91/92 household test observed the grower for less than her 18-second
pause. The test now waits for her measured movement as well as both children's
walk/play cycle, within its original deadline. Assertions remain intact; full
rerun 92/92. Use `RESIDENTIAL_SHARED_TABLE=1` for the current household test's
real-input detour around the shared table. Preserve the original failed evidence.

## Safe operations and next steps

1. Read records, snapshot current status/scene/installed baseline, inspect terrain
   and current street ends, choose the next adjoining footprint and explain its
   scale/connections. Start a bounded programme for that area, reusing the latest
   working wrappers rather than old installers.
2. Build a playable connected greybox with editable saved-scene content. Test
   slopes, corners, thresholds, camera clearances and routes with real input.
3. Finish architecture/materials in Blender where appropriate and assemble in
   Unity. Add purposeful lived-in dressing and public papers at the same time.
   Review pedestrian and wider views, day/night, plus moving input. Preserve
   detailed sources, licences, derived GUIDs and recovery records.
4. Qualify the combined area, retain before/after evidence, replace the one normal
   local player only after checks, and finish with installed-path verification.
   Avoid turning each small art adjustment into a full separate test programme.

Latest wrappers and backups:
`~/.local/state/ward-programme/residential-weathering-20261127/`.
It contains `env.sh`, `pass.sh CLASS STEPS TAG`, `build.sh TAG`,
`native.sh NAME SCRIPT [ENV=VALUE...]`, `cleanup_qa.py`, telemetry scripts,
immutable accepted `baseline/`, and `installed-before-accumulation-20261127/`.
Check wrapper paths when copying them. Existing useful QA scripts are
`unity/tools/check_residential_greybox.py` (connections/room/moving/capture/profile),
`check_residential_dressing.py`, `check_residential_weathering.py`,
`check_residential_city_range.py`, `check_residential_weathering_profile.py`.

One Unity/Blender/native GPU job at a time, shared locks and memory-capped
systemd scopes. Compile with `python3 unity/tools/compile_check.py` before Unity.
Use `-nographics` for non-rendering Editor/build jobs. Wait while Carl plays.
Never disable the `ward-watchdog`; it was active at handover. Restore Unity's
incidental settings/resource changes according to AGENTS. No unrestricted GPU
jobs, global desktop resets or concurrent editors/players.

The previous installed/baseline OpenGL startup crashes cleared after Carl
rebooted Dawn; their exact cause remains unproven. Do not ask him to reboot
again based only on historical failures. Blender's live bridge was unavailable
when checked; re-inspect actual tool/instance availability in the fresh session.
Native QA used private display :5, HOME/config/saves. That display was **cleanly
shut down** at completion; no Unity/native jobs remain from this chat. If needed,
the previous `residential-dressing-20261127/keep-private-display.sh` and
`unity/tools/qa_display.sh` record the persistent private display setup. Start
it under a persistent service and shared locks, not a short-lived tool shell.
Never touch Carl's normal saves or desktop input.
