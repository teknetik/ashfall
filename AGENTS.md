# Ward / Athen Hill — Unity production guide

Updated 28 September 2026; rows and notes added through 1 December 2026. This replaces the historical browser MVP guide.

## Branches, builds and run wrappers (23 November 2026)

**Outer Berms journey and coordinated Pip delivery, 1 December 2026:** The normal launcher at `unity/AthenHill/Builds/batch-final-20261127` now holds complete **R17** (346 files / 13,951,320,253 bytes), atomically exchanged and byte/mode/link verified before, after and after installed gameplay. Source is committed and integrated on `main` as `1bf0ef8f2`; its R17 pre-commit qualification used baseline `368317e5e` and 184-input freeze `ff55dc923a882ad80f240f9ba240bab2406149844290297eabb4404ff25d9f16`; runtime `f887c090281e911e4364c860961315dd598880a4b066868022e3704d310325ea`. Adds automatic range plates, assisted physical cargo, a 147.8 m Growers delivery and local ground repairs, nano-cell Mule charge and three crafted handling/range/speed upgrades, equipment work orders, three Warden survivors/fallen rifle and hand-built barrel, and Pip's late far-western dispatch. Existing saves that already heard Pip retain the nearby rescue. Coordinated companion AI/voice and both run animations are retained. Proper build succeeds with zero errors; fresh full EditMode **1,174/1,174**, zero skips, Editor/wrapper 0. Final native companion **39/39**, HUD **107/107**, installed driving/ground/population smoke **13/13** pass with clean exits/logs; installed drive has 500 samples, four supported tyres, minimum clearance 0.421951681 m and zero body overlap. Earlier cargo46/46, cleared loaded return24/24 and outward acceptance retain their exact bounded scopes; they do **not** certify an uninterrupted live-patrol rescue round trip or defeat-in-Mule behavior. The prior complete combined player/source archive, complete R14/R13 checkpoints and raw failures remain preserved outside Builds. Continue this dirty checkout/current scene; no reset/switch/old-scene restore. Carl subsequently authorized merge, commit and GitHub push on 1 December; this supersedes the earlier no-commit/no-push restriction for this delivery. No Day deployment. [Git source/build verification](art/berms_journey_20261130/PUBLICATION.md). [Delivery, evidence and recovery](art/berms_journey_20261130/README.md).

**Combined Pip/workshop/people delivery, 30 November 2026:** Carl authorized merging, committing, building, testing and reviewing redundant files for cleanup. The normal path now contains the complete combined player, source `33719de9c` (346 files / 13,949,357,714 bytes), atomically exchanged and verified by every path/hash/mode/link before and after. It adds Pip R4's rescue, weathered robot and local West Gate gravel grade, the graded Mule winding workshop, and ten civilian/guard appearances in existing slots. Population remains 50. The accepted walking/vehicle-detour code is byte-identical; scene changes outside the ten visual subtrees are limited to the additive Pip wiring and its serializer normalization. Fresh full EditMode 1,127/1,127 has no skips and Editor exit 0. Proper Linux build succeeds with zero errors. Candidate native residents 9/9 verifies all 29 actual gaits and all eight parked-Mule passers: 48 observed snapshots, minimum personal distance 0.6415 m, zero vehicle penetration. Installed presence/gait smoke 6/6 verifies Pip's 124-degree knees, both vehicles and winding journal, with clean logs. Installed Hauler driving passes29/29. Pip field/brush, physical pickup and all16 driving endpoints pass in the retained92/93 attempt; its distinct genuine-parking continuation passes43/43 through physical shop repair, alternating gait and real Continue, with both closed logs clean. These linked scopes do not certify one uninterrupted rescue. Installed workshop salvage/Fine winding/fitting/real Continue passes57/57; actual manual crate pickup/loading and upgraded-wheel drive/brake passes40/40. All positive cases have clean exits and complete closed-log scans. Reviewed cleanup retires three superseded players and two private Unity caches (generated logs archived), recovering48.3GiB physical space; all346 normal package entries reverified afterwards. Both private source worktrees and their27/21 dirty-path inventories are preserved. Private Mesa settings do not qualify default-quality GPU performance. Preserve the prior resident player, grip1, full ground-r5 and Pip R3 recoveries, source/art and raw evidence. No push or Day deployment. [Combined record](art/combined_delivery_20261130/README.md).

**Resident walking and parked-vehicle repair, 30 November 2026:** The normal launcher now contains the complete resident-repair player (346 files / 13,791,798,160 bytes), source build `506ad1629`, atomically exchanged and byte/mode/link verified before and after. This supersedes the grip1 installed identity below while preserving its city, Mule R2 and Hauler R3 assets. Seventeen of the 29 added rigs had idle aliases or inadequate walking motion; their fitted legacy walks and bounds are repaired. Current vehicle footprints, floor-supported local connectors and stable personal-space yielding prevent the parked-Mule pile-up. Local connectors are compared by length with authored graph alternatives, avoiding an unnecessary city-scale loop. Population remains 50; world geometry, graph assets and vehicle physics are unchanged. Focused tests 60/60 and reopened 29-rig / eight-local-connector checks exit cleanly. Native acceptance 8/8 checks all 29 actual walking rigs and eight opposing passers: all reach their destinations, 40 observed traffic snapshots retain at least 0.651 m personal distance and zero physical vehicle penetration. The normal installed-path smoke passes 3/3 with clean logs. These use private Mesa 640×360/internal50%/mip2 and do not extend historical GPU performance or full-suite claims. The earlier loader empty-return observation remains separate and incomplete. Preserve the complete grip1 checkpoint, full ground-r5 rollback, unique source/art and all qualification evidence. No push or Day deployment. [Repair, evidence and recovery](art/resident_repair_20261130/README.md).


**Local integration,29 November2026:** Carl authorized merge, commit, full Linux build and redundant-file cleanup; older no-commit notes are superseded for this integration only. Local `main` now contains the accepted city layers, ground-r5, Mule R2, Road Hauler R3 and50 ordinary residents. The normal launcher path has been atomically replaced with the complete grip1 player (346files/13,788,074,957bytes), byte/mode/link verified before and after. Source build commit `1cf38d520`; no push or Day deployment. Hauler native driving29/29 and actual media20/20 pass. Installed Mule/gate/modal gameplay82/82 plus an independent replay of the original final log predicate pass; the added population-soak phase hit its software-rendering deadline, so no joint clean-exit certificate is claimed. Its census confirms50 unique people,29/29 additional residents travelled>5m, children6+6 journeys and one placement per loader; final empty returns remain a separate observation. Full1103/1103 EditMode passed before the later R3 data/art revisions. Native evidence uses private Mesa640×360/internal50%/mip2, not NVIDIA/default-quality performance qualification. Follow-up Hauler service/real Continue41/41 and blocked recovery19/19 pass on the normal player. The initial full52m route failed at a protected provision crate from2.395° heading lag; a QA-controller-only correction then passed the complete northbound endpoint (351 moving samples, minimumunderbody.42070m) and an independent fullreverse case27/27 with clean exit0 (343samples/minimum.43019m), all six tyres supported and zero overlaps. The continuous combined attempt retains its15-minute timeout; independent directions do not certify one continuous round trip. No game/world/query/tolerance changes were made. A separate camera-only population case stopped for inadequate software frame throughput; the final loader empty-return observation remains incomplete. Preserve unique source/art/evidence, current grip1 checkpoint and required full ground-r5 rollback. [Current integration, qualification and cleanup record](art/ward_integration_20261129/README.md).


**Earlier storage cleanup,29 November2026:** that cleanup left **yard-mule-r12** at the normal path; the integration row above now supersedes it. Four obsolete swarm worktrees and23 superseded runnable programme players were removed under Carl's explicit cleanup instruction after package/source verification. Source/assets, uncommitted work, source recovery, Git branch/commit refs and qualification evidence remain. Historical `baseline-*`/`installed-before-*` binary recovery paths below are no longer present. The later ground-r5 repair retained one fresh R12 rollback outside Builds; integration cleanup then retired that older binary and retains one complete ground-r5 rollback instead. [Exact cleanup/recovery record](art/storage_cleanup_20261129/README.md).

- **One branch.** On 23 Nov 2026 everything (next-level, armour crafting phases 2–3, the Steady Hands
  benches, back loadout, burn zones) was merged and `main` and `ward/next-level` point at the same commit.
  The side worktrees (`ao2-integrate`, `ao2-packs`, `ao2-burnzones*`) are gone; uncommitted leftovers from
  them are in `~/code/ao2-archive-20261123/`, old snapshots are `archive/*` tags. Start new work on a branch
  from `main` in `~/code/ao2`; nothing is pushed unless Carl asks.
- **Previous local player / Karaveen ground and walls (29 November 2026, ground-r5; retained as full rollback).** The normal player at
  `unity/AthenHill/Builds/batch-final-20261127` retains Yard Mule R12 and repairs the eastern exit Carl identified.
  A graded, collidable perimeter replaces the eastern wall and its 30 box supports, blends to actual paving/roads,
  and seals exposed cut edges. Two strip-wall ends now lose masonry courses and have solid cores and 48 fallen blocks.
  [Source/recovery](art/karaveen_ground_repair_20261129/README.md),
  [native evidence and limits](unity/evidence/karaveen_ground_repair/20261129/README.md),
  [visual review](art/karaveen_ground_repair_20261129/review/NATIVE-REVIEW.md).
  Reopened floor20,480/vehicle-envelope210 and inherited Karaveen1,044/Freight455/Works646/Growers1,484 pass.
  Day/walk36, night6, east drive24, freight services120, city/range10 and normal installed-path83 pass.
  The source-texture east drive has98 samples, four tyres supported, no body overlaps, minimum clearance0.45667m.
  Visual/drive QA uses mipmapLimit0/private3,072MB; later broad logic checks needed private half/quarter textures after
  GPU safety kills. Shipping defaults and the R12 runtime DLL are unchanged;285 protected files verified.
  Private1080p half-texture A/B medians change−0.17/−0.36ms, but candidate tails are worse: B1 has34>50ms,
  22>100ms/max181.93ms; B2 has17>50ms, zero>100ms/max92.38ms. Repeats do not erase B1; cause unproved,
  GPU timings unavailable. No new full suite, steady30/default-budget High/whole-city/GTA6 certification.
  Regular exposed core steps and inherited dim night faces remain art limits; Carl's in-game verdict is pending.
  The older R12 binary was retired during the authorized29 November integration cleanup after complete ground-r5 identity verification. Current full ground-r5 rollback: `~/.local/state/ward-programme/road-hauler-20261129/installed-ground-r5-before-hauler`; source recovery/evidence remain.
  Preserve this dirty checkout/current scene; no reset/switch/old whole-scene restore, commit, push or Day deploy.
- **Yard Mule delivery baseline (28 November 2026 programme, yard-mule-r12; retained by ground-r5).** The normal Linux player at
  `unity/AthenHill/Builds/batch-final-20261127` now retains districts-r3b and adds the first drivable
  Yard Mule, a parked work Mule, two fal Rodin 2.5 dock workers on Rodin human rigs, and the
  three-crate **A Load for Freight** mission (30 credits once). Eight hero handling/cab clips,
  physical handoffs, steering/pedals, four-wheel suspension, repair, one torque upgrade and free
  recovery are integrated. Seven ElevenLabs dispatch lines have matched captions and Effects controls.
  Optional vehicle save data keeps version 4; hand-held cargo restores to its last durable seat.
  [Programme/source/recovery](art/karaveen_vehicle_delivery_20261128/README.md),
  [qualification and limits](unity/evidence/vehicle_delivery/20261128/README.md),
  [visual review](art/karaveen_vehicle_delivery_20261128/review/NATIVE-VISUAL-REVIEW.md).
  Fresh focused tests 31/31; final R12 native service 120, day delivery/media 271, inherited Karaveen 221,
  city/range 10 and installed-path smoke 83 pass. Earlier R11 night/Continue 339 and full 1,071 tests
  retain their earlier scopes; no fresh final full suite is claimed. Expanded apron 1,558 poses/6,232 rays;
  final loaded route 336 samples, all four tyres supported, minimum underbody 0.459 m, no body overlaps.
  One complete planted trough moved to clear the depot turn; no ground/support clusters removed.
  Private 3,072 MB/mipmapLimit0 matched walks 101.1→90.0 FPS day and 77.5→68.6 night. Initial candidate
  night arrival retains 19 frames >100 ms/max 212.21 ms; two focused repeats have zero >50 ms/max 31.29 ms.
  Cause remains unproved; clean repeats do not erase the initial cluster. Night yard lighting, sparse
  receiving dressing, saved-camera obstruction and inherited rigid-armour clipping remain art limits.
  No whole-city steady 30/60 FPS, default-budget High, per-frame full-resolution residency or GTA6 parity
  certification. GPU execution timing unavailable. All 346 installed files/modes/links byte-verified;
  protected inherited source 28,659 unchanged; seven intentional scene/runtime/layer paths changed.
  Previous runnable district players were retired during the29 November storage cleanup; source recovery remains. Continue this dirty
  checkout/current scene; no reset/switch/whole-scene restore, commit, push or Day deployment.
- **Districts baseline (28 November 2026, combined districts; superseded locally by yard-mule-r12).** The delivered Linux player was
  `unity/AthenHill/Builds/batch-final-20261127`, **districts-r3b**, retaining all four Courts and oasis-r5.
  Karaveen is outside housing through the actual+X East Gate; Freight receives/stores goods north,
  Works has a supported graded road and seed-Court dogleg, and Growers opens the core north edge
  with productive beds/channels/nurseries and a Freight link. Walk-in patched work/rest sheds,
  static trailers, reused shade trees, planting and broken low remnants are scene/asset work;
  no new vendors/driving/farming mechanics, residents/dialogue/runtime logic or paid generation.
  [Source/recovery](art/ward_city_expansion_20261128/README.md),
  [native evidence and limits](unity/evidence/districts/20261128/README.md),
  [bounded delivery review](art/ward_city_expansion_20261128/DELIVERY-REVIEW.md).
  Reopened source centre1,044/455/646/1,484; widths693/1,020/2,259 and shared-apron572;
  seven inherited verifiers+oasis120 pass. Compile269/237/102; no fresh full EditMode suite.
  Candidate day/night connections7,999/7,999; bounded shoulder exits/returns4,236/4,236;
  household92/oasis44/Area4 98/city-range10 declared scopes pass. Installed day walkthrough111/111, three-zone167-endpoint smoke506/506 and city/range10/10 pass.
  Byte-verified345-file promotion retains old oasis-r5 outside Builds under the Karaveen programme.
  Source1,286 paths frozen, 2,357 existing protected paths unchanged;
  scene and this current-build documentation row are intentional changes. Runtime DLL unchanged.
  Final84 review has84 valid samples/21 matched comparisons, main70+separate late-uptime14;
  short-c superseded/unrun, sparse Freight2 separate. New fixed views allzero>50ms/slowestmean48.14FPS;
  Karaveen movingzero>50ms. Dense other-zone moving profiles retain maxima455–609ms and50>100ms
  frames; candidate-b citywalk adds six>100ms and repeated city means are lower. Late baseline465ms
  and candidate451ms occur in host windows spanning savedlaunch+600s; exact engine age/timer/cause
  unproved. Sparse night also retains16>100ms/max161.27ms; clean daylight does not erase it.
  Observed memory.high: Works shoulder1,070; dense Freightday2,054/night5,131; Growersnight2,407.
  Observed max/OOM/kill0 with1Hz/final-interval limits; no universal hitch cause. GPU timing unavailable.
  Private3,072MB streaming target with source textures/mipmapLimit0 and scansoffafterapply;
  full-resolution residency everyframe, consistent30FPS/default-budget High/whole-city/GTA6 parity
  are not certified. Shipping defaults unchanged. Original failures/private-display XIO→SIGSEGV
  and unknown cause retained alongside scoped retries; dim nursery/dark corners/paving stitches
  remain art limits. Carl's in-game verdict pending. Continue current dirty checkout/current scene;
  no reset/switch/whole-scene restore. At district delivery the separate Yard Mule source was not integrated; the current player row above supersedes that status. No commit/push/Day deploy.
- **Oasis delivery record (28 November 2026; superseded locally by districts-r3b).** The delivered Linux player was
  `unity/AthenHill/Builds/batch-final-20261127`, **oasis-r5**, retaining all four areas.
  The phase 1 hole behind Vanguard Hall is closed; both skins of the phase 1/2 divider
  are removed with outer perimeter joins retained. Three environmental food stalls,
  108 provision/plant props (78 planted containers), 98 climber placements, two living
  birches, five herb stands and nine facade repairs add oasis use and patchwork.
  No new trading interactions, residents or runtime logic. [Source/recovery](art/ward_oasis_20261128/README.md),
  [native evidence/limits](unity/evidence/oasis/20261128/README.md),
  [coordination ownership](art/ward_city_expansion_20261128/wall-session-status.md).
  Reopened seam clearance 120; all seven legacy verifiers pass. Compile 269/234/102;
  no fresh full Edit Mode suite. Full-texture households 92/92, crossings 44/44,
  city/range 10/10, walkthrough 36/36, installed smoke 44/44. Matched day walk 64.9→64.0 FPS, night
  70.3→70.0; hill 52.3→50.1, avenue 49.0→49.0. Final matched samples have zero
  >100 ms frames; GPU timings unavailable. Private 3,072 MB streaming target
  (`ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072`), shipping defaults and runtime
  DLL unchanged. Earlier full-texture GPU-guard kills remain recorded; the successful
  reruns required freed desktop VRAM. Whole-city/default-budget High is not certified;
  inherited hitch/daylight-hill limits remain. No cloud spend. Carl's in-game verdict
  is pending. Previous seedcourt-r2 is outside Builds under the oasis programme.
  Continue the dirty `codex/ward-residential-greybox` checkout and current saved scene;
  no reset/switch or old whole-scene restoration. Area 5 inherits this pass after explicit release.
- **Area 4 delivery record (28 November 2026; superseded locally by oasis-r5).** The normal Linux player is
  `unity/AthenHill/Builds/batch-final-20261127`, **seedcourt-r2**, retaining all three prior areas.
  Area 4 is a connected 24 × 41 m eastern seed/potting court: staggered homes, a walk-in
  potting shelter, two raised propagation beds, off-wall packing/seating, one balcony/six
  textiles, 64 props, 62 sand pieces, 62 plant clumps and 74 decals (five original-alpha papers).
  [Source/recovery](art/ward_area4_20261128/README.md),
  [native evidence](unity/evidence/area4/20261128/README.md),
  [hitch limits](unity/evidence/area4/20261128/HITCH-REVIEW.md).
  Compile 269/233/102; reopened clearance 871. Area 4 and installed traversal 98/98 each;
  Area 3 101/101, Area 2 119/119, households/residents 92/92, original links 29/29,
  city/range 10/10. No fresh full Edit Mode suite. Day route 66.83 FPS, initial night
  60.50 FPS; **initial night has 22 >100 ms frames, max 228.396 ms, cause unproven**.
  Fresh night repeat 65.18 FPS / 41.595 ms max; focused bidirectional turns 60.59 FPS /
  59.471 ms max, both zero >100 ms frames. Repeats do not erase the initial cluster.
  Two camera pairs add 0.035–0.916 ms p50; isolated city/residential 49.8→48.5 / 54.1→53.3 FPS.
  Unchanged cistern-r4 baseline also has a night-gate cluster (24 >100 ms, max 257.595 ms)
  and a 234.784 ms day-gate frame. Area 3's older 276.19/200.92 ms clusters and the inherited
  daylight hill/default-budget High limits remain. Private 3,072 MB QA budget; shipping
  defaults/runtime DLL unchanged. Qualified player scopes recorded 3,468 high-water events
  in candidate-city-2, zero max/OOM/kill events; initial night itself had no pressure events.
  Zero new cloud spend, residents, dialogue or runtime logic. Agent review accepts the
  bounded addition with these limits; Carl's in-game verdict is pending. Previous cistern-r4
  is outside Builds under the Area 4 programme. Continue the existing dirty
  `codex/ward-residential-greybox` checkout; do not switch/reset or restore an old whole scene.
- **Area 3 delivery record (28 November 2026; superseded locally by Area 4).** The normal Linux player is
  `unity/AthenHill/Builds/batch-final-20261127`, **cistern-r4**, retaining both previous areas.
  Area 3 is a connected 26 × 41 m eastern lane with staggered homes, a communal cistern,
  open wash shelter, one balcony/eight textiles, 64 reused props, 68 sand pieces,
  50 plant clumps and 52 decals (five prints of all four existing imagegen papers).
  [Source/recovery](art/ward_area3_20261128/README.md),
  [native evidence and limits](unity/evidence/area3/20261128/README.md).
  Source compile 269/232/102; reopened clearance 842. New-area and installed traversal
  101/101 each; Area 2 119/119, households/residents 92/92, original connections 29/29,
  city/range 10/10. No fresh full Edit Mode suite. Day/night walks 66.7 / 65.8 FPS;
  two camera pairs add 0.425–1.085 ms p50 under the private 3,072 MB budget.
  Isolated city/residential repeats are 51.0 → 49.4 / 55.8 → 54.0 FPS, with no >100 ms
  frames. Initial combined camera/capture/walk sequences had candidate hitch clusters
  up to 276.19 / 200.92 ms; these remain retained and unexplained, not erased by repeats.
  Runtime DLL and shipping defaults unchanged; inherited slower daylight hill and
  whole-city/default-budget High limits remain. No new paid generation/residents/dialogue.
  Agent review accepts the bounded addition with recorded limits; Carl's verdict is pending.
  Previous repaircourt-r3 is outside Builds under the Area 3 programme. Continue from
  the existing dirty `codex/ward-residential-greybox` checkout; do not reset/switch or restore an old scene.
- **Area 2 delivery record (28 November 2026; superseded locally by Area 3).** The delivered Linux player was
  `unity/AthenHill/Builds/batch-final-20261127`, **repaircourt-r3**. This supersedes
  accumulation-r3 while retaining all of its accepted south-block/household/resident
  and wear layers. Area 2 adds a connected 44 × 41 m eastern terrace with two housing
  rows, a walk-in repair bay, one balcony/five textiles and 82 props, 93 sand pieces,
  63 plant clumps and 64 decals (six prints of all four existing imagegen designs).
  [Source/recovery](art/ward_next_area_20261127/README.md),
  [native evidence and limits](unity/evidence/next_area/20261127/README.md).
  Reopened clearance 1,218 samples; final and installed traversal 119/119 each;
  households/residents 92/92, original connections 29/29, city/range 10/10.
  Source compile 269/231/102; no fresh full Edit Mode suite. New-area walk 59.9 FPS
  (p50/p95/p99 14.93/27.70/33.48 ms); matched city 50.2 → 49.5 FPS, old residential
  58.2 → 55.4. Two alternating camera pairs add 0.805–1.640 ms p50 under the private
  3,072 MB budget. Shipping defaults and runtime DLL are unchanged. The prior slower
  daylight hill cost remains unresolved; whole-city/default-budget High is not certified.
  No new fal/Meshy spend, residents or dialogue. Agent review is complete; Carl's
  in-game verdict is pending. Carl requested **Area 3 in a fresh chat** on 28 Nov:
  [handover](art/ward_area3_20261128/HANDOVER.md). Continue from the existing dirty
  `codex/ward-residential-greybox` checkout; do not reset/switch to main or an old scene.
- **Historical accumulation-r3 record (24–27 Nov 2026).** Before Area 2, the playable Linux build was
  `unity/AthenHill/Builds/batch-final-20261127`, **accumulation-r3**. The accepted south block,
  two balconies, nine textiles, 25 household props and four Rodin residents remain. A separate
  wear layer adds windblown sand, joint/wall growth, old notices, four new imagegen poster designs
  at nine placements, rubbish and salvage. Carl corrected the perimeter-heavy first layout:
  the court and lanes now also have off-wall shared seating/stock, litter, weeds and sand tongues.
  [Available assets, source and recovery](art/ward_residential_weathering_20261127/README.md),
  [native evidence and limits](unity/evidence/residential_weathering/20261127/README.md).
  Runtime/Editor/test source compilation passes (269/230/102). Saved/reopened clearance 1,170 samples;
  native detail/table walk 18/18, connections 29/29, households/residents 92/92, city/range 10/10,
  installed-path smoke **29/29**. Three alternating camera pairs, both matched walks and longer
  daylight rechecks are recorded. Runtime DLL and 188 protected existing asset paths are unchanged.
  This is scene/asset authoring. No new fal/Meshy spend; the new papers use built-in imagegen.
  Under the private 3,072 MB QA streaming budget, the residential walk is **50.6 -> 50.7 FPS**
  (p50 16.72 -> 17.90 ms); existing-city walk **41.6 -> 42.5 FPS**. Camera results vary substantially:
  the daylight hill recheck remains **40.1 -> 30.3 FPS**, unresolved; do not claim all city views
  are qualified or all camera cost is noise. Shipping graphics defaults are unchanged. Carl relaxed
  mandatory 60 FPS on 27 Nov; see section 7 for steady-30 / visual-detail direction.
  Previous installed household-r3 is recoverable outside Builds under the weathering programme.
  [Household source/recovery](art/ward_residential_dressing_20261127/README.md),
  [resident provenance and $15 fal ledger](art/courtyard_residents_20261127/README.md).
  The previous household-r3 native and performance evidence, including the resolved post-reboot
  installed startup check and earlier common OpenGL failures, remains under
  `unity/evidence/residential_dressing/20261127`. Carl accepted that layer: “nice, good job”.
  The earlier base block passed 1,051/1,051 Edit Mode tests before its asset finish; that is dated
  evidence, not a fresh full Edit Mode result for either household or wear layers. Base records:
  `art/ward_residential_greybox_20261127`, `unity/evidence/residential_greybox/20261127`.
  The 26 Nov interface baseline had 1,046 Edit Mode tests and 12/12 core native suites (745/745);
  those dated results remain in `art/ashfall_interface_20261124/evidence/final-w4/REVIEW.md`.
  Replace the previous player for each build; keep verification records under `unity/evidence/`.
  [Lattice verification (previous)](unity/evidence/lattice/20261124/README.md)
- **Known issues from earlier checks.** `WardArmouryPass20261122 verify` reports Torr's session wiring changed
  after phase 3 gave him a bench. The next-level enemies' `ironclad_camp` pickup and gunner separation checks are flaky.
- **Run wrappers.** Each programme keeps memory-capped wrappers on the shared Unity lock in
  `~/.local/state/ward-programme/<programme>/`: `pass.sh CLASS STEPS TAG` (an Editor pass's `RunBatch --steps`,
  `-nographics`, scene copied first), `editmode.sh N`, `build_to.sh NAME` (copies the result to
  `Builds/batch-NAME`), `native_check.sh NAME SCRIPT BUILD [ENV=..]` (private display :5). Copy the latest set
  for a new programme. `python3 unity/tools/compile_check.py` compiles runtime, Editor and tests in seconds
  without Unity: use it before every Unity job.
- **After Unity runs** put back what Unity changes on its own: `Assets/Resources/PerformanceTestRun*` (deleted
  by tests and builds), `SENTIS_ANALYTICS_ENABLED` in `ProjectSettings.asset`, and
  `Assets/Settings/UniversalRenderPipelineGlobalSettings.asset` after a full reimport.
- **Kanban:** as of 23 Nov 2026 Claude Code sessions on Dawn have no Kanban tool. Say so instead of
  silently skipping the card (next section).

## Unity MCP connection and manual launch (28 November 2026)

The local MCP for Unity server is version **10.2.0**. Codex's `unityMCP` endpoint is
`http://127.0.0.1:18081/mcp`. Check `http://127.0.0.1:18081/health` before launching;
reuse a healthy server rather than starting a duplicate. If it is stopped, Carl's
manual launch command on Dawn is:

```bash
/home/teknetik/.local/share/mise/shims/uvx --offline --from "mcpforunityserver==10.2.0" mcp-for-unity --transport http --http-url http\://127.0.0.1:18081 --project-scoped-tools
```

In Unity, open **Window > MCP for Unity**, select **HTTP Local**, and set the
**HTTP URL** to `http://127.0.0.1:18081`. **Start Server** launches the server;
use **Connect** if the Editor session remains disconnected. **Advanced >
Auto-Start Server on Editor Load** can start it on future Editor launches.

A healthy server alone does not confirm Editor access. Read
`mcpforunity://custom-tools` and `mcpforunity://instances`, confirm the intended
`AthenHill` instance, then make a read-only scene query before mutations. On
28 November 2026, `manage_scene(action="get_active")` successfully reached the
open AthenHill scene in Unity **6000.6.0f1**. Recheck current state each session.
If native Unity tools are absent from the chat's tool list, the MCP endpoint may
still work: a direct MCP HTTP client was verified in this session.

## Freight investigation review branch (23 November 2026)

On `codex/freight-investigation`, searching the scavenger’s camp opens **A Receiver Unlisted**. The worker and Pell’s manifest lead to a shipment that can restore a ration tap or send a Karaveen cart onto the south road. Tracking the freight case leaves Ossa’s equipment orders available. **The Return Pulse** opens at the Warden waystation after the first delivery and the Foreman’s control core. Preserve the unanswered origin of the acknowledgement. The [chapter record](art/freight_investigation_20261123/README.md) describes both routes, where the scene and dialogue are authored, and how to record a blind playtest. This branch also has the single recipe pin, West Gate departure readout and Brann’s pinched-lead bench repair.

## Kanban board for Ashfall

For all future Kanban tasks concerning this project (the Ashfall game, including
Ward / Athen Hill), use the dedicated **Ashfall** Kanban board. Pass
`board="Ashfall"` explicitly when creating each task, including delegated,
review, QA and follow-up cards; do not rely on the default/current board.
Use the same board for task lookups, comments, links, blockers and completion
so the full task history stays together. Include this board instruction in any
handoff that may create further Ashfall tasks.

## 1. Direction and authority

Build and test **only the native Linux Unity game** in `unity/AthenHill`.
The user wants visual quality on par with **GTA6**. Treat that as an ambitious
reference for believable real-time environments, materials, lighting, characters,
animation and presentation. The immediate deliverable is a polished, playable
Ward district. GTA6-level quality is not established by an engine choice, a Meshy
export, a successful build, a high frame rate or this document. It requires
sustained asset production, art direction and in-game review; do not promise
whole-game parity, production scale or a schedule without evidence and planning.

Authority for future work:

1. The user's latest explicit instructions and accepted reference feedback.
2. This guide for production rules, and [lore.md](lore.md) for setting canon.
3. The actual saved Unity scene, serialized data and current source records for
   implementation status; dated evidence applies only to the build it tested.
4. [unity/EDITING.md](unity/EDITING.md) for editing operations,
   [unity/DESIGN.md](unity/DESIGN.md) for the accepted interface, and the linked
   asset manifests for provenance and recovery instructions.
5. Older handovers, phase reports and numbered concept frames are historical
   references where they conflict with the direction above.

Do not develop, rebuild or browser-test the retired TypeScript/Vite game.
Historical web files and shared art/audio production inputs may be read or reused;
asset-only processing is allowed. Preserve unrelated and uncommitted work.
Do not restart the port, regenerate the city or follow old browser build prompts.

## 2. Setting and product scope

**Tir** is the planet; **Ward** is the surviving oasis city. The Fall, Great Rebuild,
Quantum Tube network, Karaveen, Wardens and Outer Berms come from `lore.md`.
The unknown reason for Tir's isolation remains unknown. Do not invent a definitive
answer, new faction history, or a civil-war origin for the Fall.

Use that setting for new concepts and writing. Athen Hill remains the repository,
scene and current build label. Free Column, Lattice Jack, Ring Gate, Vanguard Hall
and the old NPC dialogue still exist in the implementation. Reconcile player-facing
names in a deliberate content pass; keep stable asset GUIDs, scene identifiers,
dialogue IDs, routes and save/data references. Do not automatically equate the
Free Column with the Wardens or turn goods-only Tube lore into confirmed passenger
transport. Names left in the current build are not additional setting canon.

The long-term game vision includes survival, settlement rebuilding/expansion,
nanotech-and-scrap weapons and FPS combat. These are future production milestones,
not permanently forbidden features and not already implemented. This guide update
does not authorize starting all those systems at once. Establish the district's
visual standard and preserve its working loop before expanding its scope.
Carl explicitly authorised the first Yard Mule vehicle, dock workers and freight mission on
28 November 2026; that bounded slice is now in the current local player. Multiplayer, accounts,
additional vehicle fleets and extra playable regions remain outside this task.

**Gate names (Carl, 19 November 2026).** Two gates had both come to be called West Gate. The **West Gate** is the gate
near the market: the -X portal into the Outer Berms, with Ossa's post beyond it. The +X spawn arches are the
**East Gate** in everything the player reads (name picked by the agent; `art/gate_names_20261119`). Scene objects, QA
landmark ids (`west_gate` is at the spawn), review cameras, Editor passes, asset folders and the older rows of this
guide still say "West Gate" for the spawn arches: read them by position, and do not rename stable identifiers.

The existing city loop must continue to work:

- Spawn at the East Gate (the +X arches; called West Gate until 19 Nov 2026); walk the avenue, hill stairs, porches and gate openings.
- Talk to Mira, Torr, Vex and Linn; retain dialogue branches and objectives. Torr's model
  is a bearded man and Torr is a man (Carl, 23 Nov 2026: "torr is actually a man"); text calls him "he". Since 22–23 Nov Torr is also the armourer at
  Repairs (row **Armour crafting**).
- Trade at Basic General, including flask purchase and scrap sale with atomic
  inventory/credit changes. Prices and starting inventory live in CityCatalog.
- Use the Lattice transition and sector overlay. In the Outer Berms, 2 draws the scrap pistol and 1 the field rifle once one is equipped (hotbar since 5 Oct 2026). The Meshy ring across the hill
  is the single Lattice Jack since 3 Oct 2026 (no offline Ring Gate response any more).
- Preserve movement, jumping, always-on mouse look (cursor locked in play, freed by any open window or Left Alt;
  replaced the left-drag look on 5 Oct 2026), wheel zoom into first person,
  interactions, modal input blocking, inventory, notes, pause, audio, reduced motion
  and keyboard access. [unity/README.md](unity/README.md) records current controls.

## 3. Current Unity and asset baseline

Versions recorded in the project: **Unity 6000.6.0f1**, **URP 17.6.0**,
**glTFast 6.20.0**, Unity MCP **v10.2.0**. Inspect ProjectVersion, package manifest
and lockfile before changing dependencies. Keep Linux x86-64 working; existing
native evidence uses OpenGL. Do not silently change the graphics API or pipeline.

| Area | Current state to preserve |
| --- | --- |
| Player: hero base | 20 Nov 2026 (`art/hero_base_20261120`, `Editor/HeroBasePass20261120.cs` with `files`, `cameras`, `verify`, `restore`; driver `art/hero_base_20261120/unity/install.sh`; root **Hero base review cameras**, 8 `cam_hero_*`): Carl asked for the main character as a "burley sci-fi action hero ... a base character we can add armour etc on later" (the MPFB body looked weak and its rig broken) and said "Yes, go ahead" after the first candidate. The player is now a Rodin 2.5 mesh (fal) made from a new three-view concept with the 3 Oct face, on its own Meshy rig: the same man, heavily built, in a fitted short-sleeved undershirt, fitted trousers and plain boots that are part of the body (one fused dressed mesh, bare forearms and hands, a slim wrist band); armour goes over it. `colonist.glb` keeps its path and GUID and the contract the installers expect: armature `Armature`, mesh `char1`, 80,000 triangles (head and hands protected), one material `PlayerSkin` (4096 colour and normal, 2048 roughness), 54 joints (the 24 game bones as Meshy rigged them plus 30 finger bones with the previous names, rolled so +X closes them; left wrist joint moved 20 mm to the real wrist; hand weights smoothed), legacy clips `idle`, `walk`, `run` from clips made on this rig. 1.88 m in the file, 1.80 m in the game (`MainCharacterInstall.Height`, unchanged). The 12 source clips in `Source/Player` were fetched on this rig, so the retarget is a straight transfer (hip scale 1.000) and no rest-pose matching is involved. The face is a repaint: three flat-colour head views repainted by Meshy image-to-image and projected back, the rest of the skin and hair graded to match, Rodin's normal map flattened on the face (`face/`, `build/finish_textures.py`). All seven `TS_*.glb` armour pieces were re-fitted to this body from the Meshy sources by a subagent (`armour/README.md`: same materials and triangle counts, bind poses identical to the body's; vest and carrier fitted in the idle shoulder pose because every clip holds the collarbones 17-21 degrees off the A-pose rest); `TS_FPArms.glb` is cut from the new body (21.8k triangles). Grip solver finger radii raised to the new hands (`PlayerFace20261003`, `RifleHandsPass20261120.FingerRadius`), the first-person rifle's support elbow candidates narrowed (`LeftPoles`); the arm corrector profile was not re-tuned. Installed by the existing chain (rifle-hands rollback, `MainCharacterInstall`, arms, rifle hands, re-baseline), which ran clean; `ColonistBackPass20261120` install/rollback and `PlayerFace20261003` rollback now refuse to run while the hero base is installed. Cost: about $1.35 on fal at listed prices (fal then ran out of credit) and 71 Meshy credits. Native on `Builds/batch-p2-hero3` (20 Nov 13:08): `HeroBasePass20261120 verify` PASS, `MainCharacterInstall` check PASS (idle height 1.800 m, hold clips bind 24/24), Edit Mode 456/456, [[H3]]; on `batch-p2-hero2` (same body, earlier vest, carrier and glove files): city loop PASS, range tutorial, rifle quest 41/41, Field Supply, Berms expansion, gunner separation 8/8, next-level enemies, home/journal 35/36 then 36/36 on a rerun (the walk through the door did not register once). A/B against `batch-p2-craft13` (previous body, three alternating runs each): within 0.30 ms p50 at cam_hill, cam_avenue and cam_gate at 13:00 and 20:30 (57-87 fps on both). Seen in the game: he reads as a big, strong man from every side by day and at 20:30, walk, run, pistol and conversation shots look natural, the kit fits. **Carl, 20 Nov, on the eleven standing screens (13:00 and 20:30, starting kit): "LGTM".** The movement, weapon, conversation and first-person screens were sent to him afterwards with no verdict yet. Open: the first-person rifle at the hip shows a large forearm in the lower centre; rigid plates sink into bending joints (knee strap into the thigh, bracer into the upper arm past 90 degrees, boot collar into the shin) as the armour README measures; the vest's lower edge and straps overlap the body in weapon poses; a small white fleck under the chin and a dark line at the collar; the inventory's armour-tab preview was not looked at; nobody has played it. Rollback (`install.sh rollback`) never run. The row below describes the previous body and the systems built on it. |
| Player (previous MPFB body, replaced 20 Nov 2026 by the row above; recoverable with `art/hero_base_20261120/unity/install.sh rollback`) | **MPFB2 colonist since 2 Oct 2026 evening** (`art/tutorial_set_20261002`, provenance `meshy/tutorial-set-20261002/README.md`): MPFB 2.0.17 base human (CC0 MakeHuman base mesh/eyes/lashes; since 3 Oct the skin, painted face, hair and beard are a Meshy retexture on the MPFB UVs with alpha-clipped hair/beard shells, see below) on the MPFB `game_engine` rig with fingers, its 22 body bones renamed to the game's Meshy names plus `head_end`/`headfront` (54 bones, so clips, mounts and installers carry over); wearing Carl's `main_char_OK` flight suit refitted to the MPFB body with the Meshy crash-repaired retexture; idle/walk/run retargeted in Blender, library clips by `CharacterFeelPass` (its bind hip height fix: rest positions from fresh model instances). 72k triangles, 5 materials, one skinned mesh; `colonist.glb` same path/GUID, installed through `MainCharacterInstall`. Tutorial set armour as skinned pieces on the same bones via `TutorialSetInstall` (helmet `field_helmet` and the refitted Warden carrier so far; the other five Field pieces wait for Meshy credits). Full tutorial set since 3 Oct (helmet, chest rig = field_vest worn from the start with field_boots, bracers, fingerless gloves as a shell over the hands, knee/shin plates, boot plates; the rest is built from Berms salvage at Brann's bench through Ossa's four Warden Kit orders since 3 Oct, `art/armour_mission_20261003`; the primer grants none), armour decimated to 40 % for runtime; MPFB rest pose matched to the Meshy rig so clips transfer 1:1 (holds were overhead before); grip measured per install from the palm (0.051 m) and `PlayerHandGrip` curls the fingers round drawn weapons. First-person view models for both weapons rebuilt on the MPFB arms (since 3 Oct both on the player's own arms; the pistol's is weapon-driven, see below; the rifle gets its own view model with support-hand IK); `SupportHandIK` puts the left hand on the rifle handguard in third person while aiming. Final overnight batch `on3` (`unity/evidence/overnight/20261003/on3`, all overnight work together): rifle quest 37/37 (incl. first-person pistol/rifle checks), gunner separation 8/8, city loop PASS, range tutorial 10/10, expansion 8/8, enemies 39/42 (intermittent loot-prompt failures at one site per run, follow-up queued); A/B vs ts1 −0.7 ms hill, +1.2 ms avenue noon, +1.5–2.3 ms gate (~88–97 fps). Open: first-person hands still not convincing, gabion bastions read as tiled boxes. Previous `main_char_OK` colonist recoverable from `meshy/tutorial-set-20261002/previous/`. Fingers are at rest (no grip curl yet). 3 Oct posture fix (Carl: "shoulders are too high, back needs to be straighter"): the rest match to the Meshy rig now covers limbs only and the collarbones drop 18° (`finish_body.py`); previous outputs in `art/tutorial_set_20261002/blender/previous_restmatch_20261003/`. **3 Oct face and first-person hands pass** (`art/player_face_20261003`, `meshy/player-face-20261003`, `Editor/PlayerFace20261003.cs`): Meshy multi-view retexture of the MPFB skin mesh from a Codex face concept (4k base/normal, 2k roughness; 30 credits), MakeHuman card hair/beard/brows replaced by four alpha-MASK shell layers on the painted hair (+9k tris), lashes MASK instead of BLEND, red MPFB iris re-tinted; the pistol view model on the player's MPFB arms (17.8k tris instead of the 110k FP hands v2, kept inactive), weapon-driven (`ViewModelArmsRig` camera anchor, both arms IK'd with elbow poles onto grip points, ADS 0.46 m), contact-solved finger grips in `PlayerHandGrip` for the view models and the body, worn gloves/arm guards mirrored onto the view models. Rifle view model still clip-driven (shooting hand on the magazine well, open). Review cameras `cam_player_face_20261003_*` at the spawn. Edit Mode 268/268; not natively tested. Rollback: `--steps rollback` (previous outputs in `art/tutorial_set_20261002/blender/previous_face_20261003/`). Not yet accepted by Carl. 20 Nov 2026: suit texture and armour re-fit, first-person rifle hands and the arm/pistol corrector are in the rows **Colonist seen from behind**, **First-person rifle hands** and **Character arms and pistol hold** below. |
| NPC rebuild, no starting armour, Linn's lore | 22 Nov 2026 (`art/npc_rebuild_20261122`, record in its README; `Editor/NpcRebuildPass20261122.cs` with `build`, `walkers`, `verify`; driver `art/npc_rebuild_20261122/unity/install.sh`, run through `unity/guard.sh`): Carl asked for no starting armour ("it should be crafted or bought"), for the NPCs to be recreated the hero base's way on about $13 of fal credit, and for lore in Linn's dialogue. A new colonist wears only the backpack; existing saves keep their gear. (This row first had Mira selling the Field Vest and Field Boots; the armour crafting row below supersedes that: no shop sells armour, `field_vest` has buy price 0.) The eight talking colonists and the three walkers are Rodin bodies on Meshy finger rigs with repainted faces (36k LOD0, 4096 colour), rebuilt in place in their prefabs (Brann keeps `Prefabs/SalvageDealer.prefab`, art now in `WardNpcs/Brann`). **Supersedes the models in the rows Talking NPCs and Wardens, Three ambient walkers, Salvage dealer (Brann) and Tamsin in Field Supply; do not re-run those installers' import/prefab steps (they copy the October models back).** After a prefab rebuild run the arms install (it saves the scene). Linn's dialogue source is `art/npc_rebuild_20261122/dialogue/linn.py`: 11 voiced nodes from `lore.md` and a returning greeting; the cause of Tir's isolation stays unknown. Not rebuilt: the yard mechanic, Nadje, Pell, Oren. Not yet accepted by Carl. |
| Talking NPCs and Wardens | 3 Oct 2026 (`art/ward_npcs_20261003`, `meshy/ward-npcs-20261003`, `Editor/WardNpcInstall.cs`): the six actors that shared the supplied Ward Guard each have their own Meshy character (concept sheet, multi-image-to-3D, Meshy rig, own library idle/talk): Mira (shop apron), Torr (fixer, tool vest), Vex (Free Column gate guard, padded jacket), Linn (elder, patched quilted vest), Wardens Ossa and Rell (scrap-plate Warden kit). Prefabs `Prefabs/WardNpcs/WardNpc_<Name>`; NpcAgent roots, definitions, dialogue, voices and colliders unchanged; old guard visuals inactive in the scene (`RunBatch --steps rollback` restores them). Weapons: Ossa's scrap pistol in her drop-leg holster (RightUpLeg), Rell's field rifle slung on his back (Spine); Meshy rigs have no finger bones. Performance round 3 Oct 01:00: LOD0 ~20k (head protected) / LOD1 6–9k in a LODGroup, skinning only when visible (fixed pose bounds), Animation culled off-screen; first native batch measured 8.6 ms for the 60k versions at cam_hill, re-measure pending. Not yet accepted by Carl. |
| Three ambient walkers | 3 Oct 2026 (`art/ward_walkers_20261003`, `meshy/ward-walkers-20261003`, `Editor/WardWalkerInstall.cs`): three distinct Meshy residents replace the shared supplied traveler: **Daro**, a Karaveen caravan porter with a pack frame (`npc_walker_01`, east avenue lane from the West Gate), **Sel**, a nanofab technician in a patched work coat (`npc_walker_02`, by the Quantum Tube gate) and **Anso**, a hydroponics grower with a straw hat and a satchel of greens (`npc_walker_03`, hall district). Meshy rigs (24 bones) and library walks (Walking 2 / Quick Walk) made in place, with stride speed measured from the clip so playback is 0.91–1.16× at the unchanged route speeds (no foot sliding); LOD0 20k / LOD1 6k LODGroup, sampled bounds, skinning and animation culled off-screen. Roots, waypoints, speeds, phases and turn settings unchanged (verified against a snapshot); the old `Traveler` children stay inactive (`--steps rollback`). The yard mechanic was inspected and kept. Edit Mode 255/255; face close-ups shade patchy in low sun in editor captures (geometry/skin verified clean), to be judged natively. Not yet natively tested or accepted by Carl. |
| Additional ambient actor | Yard mechanic, Humanoid Animator and its separate four-point service-yard loop. The current roster (20 Nov 2026) is the player; eight colonists you can talk to (Mira, Torr, Vex, Linn, Brann, Tamsin, Wardens Ossa and Rell); three walkers (Daro, Sel, Anso); the yard mechanic; and three residents with work stops (Nadje, Pell, Oren; row **Ward residents**). The saved scene has 19 active `ActorAnimation` components (Ossa and Rell each also have a Berms copy, and the Berms mining droid has one), 7 active `AmbientWalker`s (Daro, Sel, Anso, the mechanic and the three residents) and 8 talking colonists. |
| Lattice Jack (Meshy ring) | Accepted 12,009-triangle Meshy model (formerly the offline South Ring Gate), open aperture, console, approach step and hum. Since 3 Oct 2026 (Carl: "we just need one lattice jack") it is the only Lattice Jack: the Lattice interaction sits at its console and the offline response is gone; the old glb Jack behind Vanguard Hall is retired (`PlaytestFixes20261003`, `art/playtest_fixes_20261003`, `--steps rollback`). If it reads badly as the Jack in play, rebuild it as a dedicated model. The 6,263-triangle remesh was rejected. |
| Mission terminals | Three saved Meshy terminal instances and the MissionTerminal prefab. Preserve the mission slab, nearby interaction access and `cam_terminal`; task records are in `meshy/mission-terminal-v1`. Since 1 Oct 2026 the three renderers use the emissive variant `MissionTerminal_Lit` (night lighting row below); `MissionTerminal.mat` is unchanged for rollback. |
| Shops and salvage | Restored Relay-based shops, Basic General and the community board. The 8 Sep salvage scatter (trash, crates, scrap, generators) is retired and replaced by the street dressing kit (below). |
| South residential block and courtyard households | 27 Nov 2026 (`art/ward_residential_greybox_20261127`, `art/ward_residential_dressing_20261127`, `art/courtyard_residents_20261127`): a 46 x 41 m terrace south of the hall, U-shaped two/three-storey housing around a 14 x 18 m court, four-metre street loop, both south-wall connections and one walk-in room. Carl accepted the first finished block with "Looks good" before requesting household dressing. Now two supported balconies, nine static textiles and 25 existing Ward props, plus a Rodin grower, mender, boy and girl (1.67 / 1.78 / 1.23 / 1.37 m). All four generated and rigged through fal; 52 joints, near 36K (boy 65K) / far 7K, their own clips and LOD culling. Three short ambient routes, two child play stops, no new dialogue or runtime logic. Fal ledger conservatively books $12.70 of $15; 22 Meshy credits were only for Carl's requested rig comparison. Wider Meshy replacement is a later pass. Root **Ward residential greybox (20261127)** contains separate finish, household and resident layers. Preserve derived mesh and prefab GUIDs; rollback residents, dressing, then base. The boy's failed near reduction was rejected before import; impossible protected-head budgets now fail before export. Native material-order/window-course/corner-joint defects were fixed and reviewed in household-r3. Evidence and limits in `unity/evidence/residential_dressing/20261127/README.md`. Carl accepted the household/resident layer on 27 Nov (“nice, good job”); upper homes remain closed massing. Installed-path smoke subsequently passed 29/29 after Dawn's reboot; the earlier startup failures remain documented. |
| Residential accumulated wear and posters | 27 Nov 2026 (`art/ward_residential_weathering_20261127`, `Editor/WardResidentialWeathering20261127.cs`): separate **Residential weathering (20261127)** layer under the base block. Reuses the eight-piece sand kit, finished street/SimReady props and CC0 plant geometry; 155 sand pieces, 83 clumps, 113 props/litter and 105 decals, including nine prints of four built-in imagegen designs. Shared table and stock, loose litter, joint weeds and sand also occupy open court/laneway space after Carl’s correction. No new runtime logic or fal/Meshy spend; original assets/Guids retained. Native and installed checks pass as above; daylight hill performance remains flagged. Roll back this layer before households/residents/base. New layer awaits Carl’s in-game feedback. |
| Seed / potting court — Area 4 | 28 Nov 2026 (`art/ward_area4_20261128`, `Editor/WardAreaFour20261128.cs`): X 86…110 / Z −86…−45, two street links, 6.4/9.6 m homes, 3.2 m open-entry potting room with framed daylight openings, raised beds and packing/seating. Four LOD pairs, 407,526 / 82,268 source triangles, one balcony/six textiles and seven budget-registered lamps. Seedcourt-r2 is installed; initial night cluster and controls are retained above. Own root **Ward seed court (20261128)** and stable derived GUIDs. Scoped rollback restores Area 3 boundary/basin references; roll back Area 4 first. $0 generation; no new residents/dialogue/runtime. |
| Cistern lane / Area 3 | 28 Nov 2026 (`art/ward_area3_20261128`, `Editor/WardAreaThree20261128.cs`): 26 × 41 m terrace X 60…86 / Z −86…−45, two street links, staggered homes, communal cistern and open wash shelter. One balcony/eight textiles, 64 props, sand/growth and five original-alpha imagegen-paper prints. Four independent LOD pairs; source 352,162 / 69,440 triangles. Installed cistern-r4, verification and qualified limits above. Zero new cloud spend, residents or runtime logic. Preserve root **Ward cistern lane (20261128)**, GUIDs and both prior areas. Scoped rollback restores Area 2 mesh/collider references; roll back Area 3 first. Upper homes remain closed; broader old-route hitch clusters and default-budget qualification remain limited. |
| East repair court / Area 2 | 27–28 Nov 2026 (`art/ward_next_area_20261127`, `Editor/WardNextArea20261127.cs`): 44 × 41 m terrace east of the first block, two street-end connections, two/three-storey housing rows and a 3.2 m-wide walk-in repair bay. Separate building/boundary LOD pairs, one balcony, five textiles, off-wall shared table/repair island, 82 existing props, sand/growth and six imagegen-paper prints. Delivered as repaircourt-r3 before Area 3; qualification and limits remain in its linked record. No new residents, runtime logic or paid generation. Upper homes remain closed. Preserve root **Ward east repair court (20261127)**, current derived GUIDs and both prior areas; rollback/ownership in the source record. |
| Vanguard Hall | Rebuilt 30 Sep 2026 from the accepted concept (`art/vanguard_hall_20260930`): authored ashlar hall with LODs, own colliders, lamps on the city light clock, weathering and old battle damage from the shared `art/ward_masonry_kit`. The two facade uplights are Carl's Meshy tripod floodlights (`Prefabs/WardHill/WardFloodlight`, 30 Sep) in place of the modelled boxes. The Meshy hall stays in the scene inactive for rollback. See [EDITING](unity/EDITING.md). |
| Hall district shops | 30 Sep 2026: Relay Works, Air + Water, Tool Exchange (sci-fi display, Meshy props), Finery and Field Supply rebuilt in modelled stone (`art/hall_district_20260930`) with door recesses, clock-driven lamps and a new sign family (incl. Basic General). Old layers inactive; porch colliders, filter bank and routes kept. Not yet accepted by Carl. |
| North avenue shops | 30 Sep 2026: Salvage (hoist, rubble-patched breach), Repairs (braced canopy, flue, roof container), Thread + Hide (balcony with cloth and hides, lit display) and the Basic General booth (stone walls and piers, red lintel carrying its family sign) rebuilt on the same masonry kit, signs and weathering (`art/north_avenue_20260930`). Mira, counter dressing, stock, colliders and routes kept; old layers inactive. Not yet accepted by Carl. Salvage is a walk-in shop since 1 Oct (next row). |
| Salvage shop (walk-in) | 1 Oct 2026 (`art/salvage_shop_20261001`, scene root **Salvage shop interior**): bay shutter rolled up; ground-floor room on the masonry kit (inner skin, flagged floor, steel beams with a hoist monorail, timber deck, salvaged-panel counter, pendants). **Brann** (Meshy salvage hauler, `Prefabs/SalvageDealer.prefab`) trades parts and salvage at the counter and keeps the **workbench** (Meshy `SS_Workbench`), now the only crafting station (station id unchanged; the West Gate tool cart is dressing). Field order 1 has a Report stage: gathered parts send the player to Brann, whose quest-aware dialogue opens the bench. Interior lamps on rendering layer 7 with an `InteriorLighting` ambient probe and a portal test through the bay (the room is not drawn from elsewhere); walk-in colliders from the shop record. Native real-input check 25/25, city loop and range tutorial pass; walk A/B against the batch-2 final build within run-to-run drift, +0.3 ms when facing the bay from 13 m. Not yet accepted by Carl. |
| Rooftops and service lines | 1 Oct 2026 (`art/rooftops_20261001`, scene root **Ward rooftops**): 44 instances that break the shop cornices seen from the avenue: water tanks (Finery, Thread + Hide), dew/condensate nets (Air + Water), PV panels (Tool Exchange), HF whip (Relay Works), dish (Repairs), ridge vents (Field Supply), a shaded terrace (Salvage), guard rails and cowls; service lines on pin-insulator masts across both cross streets and the alleys, conduit drops into junction boxes, two caged ladders. LOD0 67k / LOD1 28k triangles, shadows on the two tanks only, no lights, clear of the night-life smoke columns; nothing retired. Not yet accepted by Carl. |
| District replacements | Two active west-gate arches (closed by gates since 1 Oct; see the next row) and the mechanic remain. Seven rejected shop candidates under `District rebuild` stay inactive until revised and reviewed. |
| West Gate arches | 1 Oct 2026 (`art/west_gate_arches_20261001`, scene root **Ward west gate arches**): the two Meshy `District gate` arches at the +X spawn closed with steel-faced timber gates set 1.6 m back in the passage: braced leaves on strap hinges and jamb pintles, a wicket door (arch A), drop bar in stirrups, transom and head grille, worn steel threshold, guard stones, cart-rut, scuff, sand, grime and KEEP CLEAR decals, a bulkhead lamp per arch on the light clock (retuned by the night facade tune). LOD0–2; one box collider seals each opening. Meshy arches, their render chunks and saved colliders unchanged; nothing retired. Not yet accepted by Carl. |
| Hill and hero tree | 30 Sep 2026 (`art/hill_20260930`, scene root **Ward hill**): the plinth, stairs, tree ring, paving, beds, soil and roots rebuilt on the Ward masonry kit (same stone as the hall and shops), Poly Haven planting on a wind shader, Carl's Meshy "Reclaim & Save Point" kiosks on the three terminal slots (decorative, as before), tree uplights on the light clock. The hero tree mesh itself is unchanged. Saved hill/stair colliders kept; old visuals inactive. Not yet accepted by Carl. |
| Courtyard trees | 30 Sep 2026 (`art/courtyard_trees_20260930`, scene root **Courtyard tree beds**): `birch 3` and `birch 4b` moved north (1.2 m / 1.8 m) into stone beds built like the hero ring (seat coping, litter, roots, drip line, apron, uplights on the light clock). Trees keep their prefab links and trunk capsules. 1 Oct 2026 (`art/birch_canopy_20261001`, `BirchCanopyPass`): both birches on baked canopy mesh copies (crown occlusion, per-card yellow-green season mix and brightness jitter, crown-volume leaf normals; same triangles) and the *Ward Canopy* shader (wind, leaf transmission, no metallic); each bed's two uplights split into a trunk wash and a crown beam, with their own dimmer lens `BC_UplightLens`. LODGroups, draw calls and light count unchanged. Not yet accepted by Carl. |
| Street dressing | 30 Sep 2026 (`art/street_dressing_20260930`, scene root **Ward street dressing**): 145 instances of a 68-prop kit (CC0 Poly Haven scans, four Meshy pieces, Blender sacks/tarp/skip/litter) in 30 purposeful vignettes along walls, porch ends, lanes and yards, grime/scuff decals, NPC sit points on seats; old scatter and cube dressing inactive. Lanes, doors, stairs and routes kept clear (`layout.py`). Not yet accepted by Carl. |
| Shade sails | 1 Oct 2026 (`art/shade_sails_20261001`, scene root **Ward shade sails**): four form-found canvas sails (madder, indigo, natural and natural/indigo cloths with patches, seams and stencils) over the terminal court, the market rest spot, the West Gate apron and the Lattice approach, on raked steel poles with stone footings or guyed sandbag bases (two tied to the retrofit service poles), with festoon strings and 7 unshadowed festoon lights on the light clock (practical + night-only). Canvas shadows come from offset ShadowsOnly proxies; camera-only canvas colliders keep the follow camera under the sails. 98.5k / 28.8k triangles at LOD0 / LOD1; routes, doors, NPC points and the Lattice and terminal sightlines kept clear; nothing retired. Not yet accepted by Carl. |
| Wall-foot sand | 1 Oct 2026 (`art/wall_foot_drifts_20261001`, scene root **Ward wall-foot drifts**): 334 wind-laid sand banks (eight-piece kit, LOD0–2, no shadows or colliders) at the measured feet of the eight shops, Basic General, Vanguard Hall, the hill plinth and stair cheeks, inside corners, step ends, posts and the shop alleys, heavier on faces into the west-south-west wind, plus 320 decals (sand film, wall dust and grime skirt, post collars, alley sheets) on an angle-fading copy of the Ward decal graph. Doors, step middles, props, routes and NPC points kept clear; nothing retired. Not yet accepted by Carl. |
| Perimeter walls | 1 Oct 2026 (`art/perimeter_walls_20261001`, scene root **Ward perimeter walls**): 87 instances of a 32-module kit on the Ward masonry: north/south curtain walls with merlons and piers, the +X rampart with buttresses and wall walk either side of the District gate arches, the strip wall, the −X Berms walls. Weathered, repaired, broken-parapet and shell-damaged bays, collapsed sections in the north and south walls, and the old siege breach by the West Gate portal closed with HESCO and welded sheet. LOD0–2 plus an inset shadow-only massing mesh; saved wall colliders unchanged; old wall visuals inactive. Not yet accepted by Carl. |
| Ward buildings (retrofit replacements) | 3 Oct 2026 (`art/ward_buildings_20261003`, `WardBuildingsPass`): the 26 Sep retrofit boxes rebuilt on the Ward masonry kit with blackened steel and restrained sci-fi: **Nanofab 2** (SE yard: ashlar storey, banded corner piers with banners, composite clean-room module with a cyan status strip, half-raised hazard-framed bay showing a lit fabricator, gas bank, lean-to), **Processing 11** (NE yard: roofless shelled ashlar hall, broken stepped wall tops, barred windows, piers with crane rails and a stranded crane, sagged trusses, rubble), **four Warden corner watchtowers** (ashlar shafts on battered taluses, corbelled armoured cabins with searchlights, ladders up the city face), **AQUIFER 3** (SW: pump hall with clerestory, hoist, strapped corners, well head and rising main, three riveted tanks), the **Quantum Tube** goods nodes and conduit (stone pylons, armoured conduit, "GOODS ONLY"), and five **converted container homes** on the wall feet. Old groups inactive for rollback; 24+ `cam_wb_*` review cameras. Native batch `on2` (`unity/evidence/overnight/20261003/on2`): lookbook of every `cam_wb_*` camera at 13:00/20:30; bisection put the buildings at ~0.6 ms at cam_hill; A/B vs ts1 within drift at hill/avenue, +1 ms at the gate (~100 fps). Round two (3 Oct night): four distinct watchtowers (two armoured-cabin, two open crenellated tops; patched, rebuilt,
breached and timber-shored), Processing 11 turned into a Warden-permitted salvage works, painted tanks/cylinders fixed,
and the **West Gate bastions** (two gabion gun positions with sandbag courses, pintle guns, lamps) replacing the
retrofit `Gate defences` at the spawn. 15 `cam_wb2_*` cameras. Not yet accepted by Carl. |
| Ward life (gate gabions, water ration court, Node 07 dock) | 3 Oct 2026 (`art/ward_life_20261003`, `Editor/WardLifePass.cs`, three scene roots **Ward life: …**): the West Gate bastions rebuilt as welded-mesh stone gabions (`WL_GateBastionS/N`: baked stone fill on Masonry Lit seen through an alpha-clipped weathered 100 mm mesh, 2/1.5/1 m and 0.5 m stepped baskets that bulge and sag, binders, sandbags draped over what is under them; south post's blown basket and spilled scree, north post's re-meshed burst basket with a strapped plate) replacing round two's tiled cells (`Ward building: West Gate bastions` inactive; gun, props, lamps and colliders as before); the court behind Vanguard Hall (old Lattice Jack site) as the Wardens' **water ration point** (`WL_WaterPoint`: AQUIFER 3 header tank, buried main under trench covers, four-tap stand and trough, tally desk, ration board, queue of cans and carts, damp decals); the empty paving east of the Meshy ring as the **Node 07 goods dock** (painted bays, goods canisters on pallets, platform scale, tally desk, dock board, porters' carts). No new lights, no Meshy credits; routes, NPC points, hall loop and the ring approach kept clear (`layout.py` 0 problems, verify 0 conflicts). 12 `cam_wl_*` review cameras. Not yet accepted by Carl. |
| Field Supply (walk-in) | 5 Oct 2026 (`art/field_supply_20261005`, `meshy/field-supply-20261005`, `Editor/FieldSupplyShopPass.cs`, scene root **Field Supply interior**): the hall-district Field Supply's loading shutter is rolled up and its ground floor is **Tamsin**'s outfitter's shop (Meshy keeper from a concept sheet, rig + idle_248, talk reuses Torr's talk_309; `Data/npc_tamsin.asset`, not in the four-colonist visit): counter, med/nano cabinet, pack wall and stand with the five Meshy packs, and the **digital magazine shelf** (slates showing four authored covers, `covers/`). Counter profile: stock tags (`field_supply`) and Basic General's exclude tags (`field_supply_only`); BUY/SELL plus a **MAGAZINES** tab. Packs on the storage slot (Field Backpack +25 kg/+16 slots → Canvas Rucksack, Karaveen Frame Pack, Porter's Load Carrier, Courier Cargo Rig +58/+30/+14 kg carry) with pouch/frame upgrade sockets; magazines download schematics for Brann's bench (packs, four pack upgrades, three armour upgrades; recipe unlock type `magazine`). Medkits and trauma kits heal on hotbar 2 (× Healing efficiency), nano recharge cells/surge packs refill and overclock the weapon charge on hotbar 9 (new Slot9 action). Data patch `apply_data.py` (idempotent). Edit Mode 276/276; verify clean; native (build 5 Oct 01:29, `unity/evidence/field-supply/20261005`): shop check 25/25, city loop PASS, range tutorial 10/10; A/B vs the 4 Oct build within drift (p50 −0.5 to +0.7 ms; Field Supply view +0.4–0.5 ms; avenue noon 58.3 vs 60.7 fps). Tamsin is unvoiced (ElevenLabs payment issue). Rollback in the pass header. Not yet accepted by Carl. |
| Container home (lease, locker, bunk) | 5 Oct 2026 (`art/ward_home_20261005`, `Editor/WardHomePass.cs`, scene root **Ward home**, prefab `WallHomeP`): the rust container `Wall home south 2` (27.5, 0, −41.4) is the player's home (the WallHomeA instance stays inactive): real door opening with a hinged leaf that opens for the tenant and parks flat against the wall (open yaw −176), two steps, glazed window, and a fitted interior (plywood lining with exposed insulation, board floor and rug, steel bunk, olive stash locker "S2", slotted rack of salvage bins, fold-down table, interior lamps on layer 7, baked probe); LOD0/1/2 36.2k/11.3k/24 tris; camera held in first person inside (`CameraConfineZone`). Linn's housing roll (after the primer) leases it for 40 credits (`WardHome.leasePrice`); the locker (`StashModel`, 60 stacks, no weight limit, Store all salvage) feeds Brann's bench once the pack runs short; the bunk rests to 06:30/18:30, heals, saves, and Continue then wakes there; journal mission *A Roof in Ward*; save v4 (hotbar, stash, tracked mission). Native (build 5 Oct ~04:25, `unity/evidence/ward-home/20261005/rerun2`, `rerun`, `batch`): home/journal/hotbar check 36/36, real-mouse check 14/14 (uinput), Field Supply 25/25, rifle quest 38/38, city loop PASS, range tutorial PASS; A/B vs the Field Supply build within drift (hill/avenue/gate −0.07…+0.15 ms p50, at the homes +0.2 ms). QA harness: `qa.py` makes no XTEST pointer moves while the game cursor is locked (they arrive as one large delta under Hyprland's pointer lock). Not yet accepted by Carl. |
| Meshy turret and benches | 4 Oct 2026 (`art/turret_bench_20261004`, `meshy/turret-bench-20261004`, `Editor/TurretBenchPass20261004.cs`): Carl's Meshy **sentinel turret** replaces the pintle gun and shield on both West Gate gabion bastions (bastions re-authored with `GATE_GUN = False` in `author_life.py`, prefabs rebound in place, turret under `Fittings` at ±1.1/0.32, yaw ±50°, clear of the return); his **cybernetic bench** replaces all 7 Poly Haven `SD_bench_painted` placements (old ones inactive) and the four primitive avenue slabs `PROP_bench_00–03` (two benches each, root **Ward Meshy benches**, chunks rebuilt). LODs 29.6k/7.4k/2.2k (turret) and 45k/9k/2.1k (bench), 2k Meshy maps, bench metallic ×0.5; sit points kept. `cam_tb_*` cameras. Verify PASS, owning passes' verifies clean, Edit Mode 268/268; not natively tested; `--steps rollback`. Not yet accepted by Carl. |
| Hydroponics greenhouses | 1 Oct 2026 (`art/hydroponics_20261001`, scene root **Ward hydroponics**): both retrofit quonsets fitted out (racks, NFT channels, feed lines, LED bars on the light clock, vine gutters) and planted in 12 crop sections with LODs (lettuces, chard, herbs, seedlings, tomatoes, runner beans); polycarbonate skin on a filmed copy with no shadow pass; a working yard of 58 props in 12 vignettes (harvest crates, potting bench, nursery shade with drying herbs, rest bench with sit points, market handcart, nutrient totes, dosing trolley, compost); four night-only grow-glow lights. Retrofit Detail (succulents) and Glow inactive; the quonsets are still solid, not enterable. Not yet accepted by Carl. |
| Night lighting and ambient life | 1 Oct 2026 (`art/night_life_20261001`, scene root **Ward night life**): 8 merged-part Ward utility posts and 3 wall brackets in the dark pockets (courtyard and terminals, Lattice court, hall corner, hill benches, gate apron, both wall collapses, south lane, rampart foot) with warm unshadowed night-only spots on the light clock; the three Meshy mission terminals on an emissive material variant with cool night fills; a barrel fire with embers and flicker light, two flue smokes, Air + Water steam puffs and generator haze driven by `AmbientLife` (stopped by Reduced Motion). Not yet accepted by Carl. |
| World | Editable terrain basin, stone/soil detail, cloud/dust atmosphere, landmarks and collision sources. Existing assets are a baseline, not a permanent quality ceiling. 1 Oct 2026: **Basin mountains** (`art/basin_mountains_20261001`, scene root **Basin mountains**) replace the backdrop ring with an eroded heightfield on the original layout (stream-power valleys and gullies, strata benches aligned with the shader's beds, talus, outcrops; 185k triangles in the eight original sectors with shared borders), the Berms ground toe kept exact, on `SandstoneBasinV3` with new haze-shape controls; the old `DesertBasin` chunks are inactive. **Berms road ground** (`art/berms_road_20261001`): `Outer Berms/Berms ground` on *Berms Ground V2* (the basin's scree/sand/rock model plus a repainted road with wheel paths, ruts, crown, gravel windrows and potholes, blending to the basin over 7 m), 24 edge stones and 2 cairns, footstep map rebaked; ground mesh, collider, routes, encounters and range unchanged. **City paving** (`art/city_paving_20261001`): the city floor and the plaza bands round the hill on world-mapped dressed-sandstone flags (*Ward Paving Lit*: 4 m tile, 0.5 m courses shuffled per course, per-flag tone, sanded joints, 2k textures, not streamed); `Paving Joints` and the four `Avenue service band` strips inactive, `COL_Ground` unchanged. Old materials kept for rollback. Not yet accepted by Carl. |
| Interface | Accepted worn bronze/metal UI Toolkit art, open center view, corner HUD. 5 Oct 2026 (`art/ward_home_20261005`, not yet accepted by Carl): the ten-slot hotbar is configurable (1 primary weapon, 2 sidearm, 3–0 items dragged from the field pack's HOTBAR strip or assigned by key, and since 20 Nov 2026 reordered by dragging one strip cell onto another; medkit on 3 and nano cell on 4 by default), the cursor is locked in play with always-on mouse look (Left Alt or any window frees it; left mouse fires), Settings has a Controls tab (sensitivity, invert), and the J journal lists missions (city visit, primer, each field order, the home lease) with one tracked mission shown in Field Notes, on the compass and as the in-world marker. Notes became the journal's Ward notes tab. 20 Nov 2026: body-map leaders, the EYE implant slot and the hotbar reorder are in the row **Loadout body maps, eye implant slot and hotbar reorder** below. |
| Sound | Existing ElevenLabs music, ambience, spatial hums, footsteps and interaction cues; retain mixer, mute and reduced-motion behavior. 20 Nov 2026: Linn re-voiced, see the row **Linn's voice** below. |
| Outer Berms loop | Scrap pistol with grip/barrel/cell mods, refined components, seeded loot with bad-luck protection, salvage caches, scrap heaps, Depot Foreman elite, Ossa's five field orders (the first reports to Brann at Salvage), Basic General Supplies / Buy parts / Sell salvage, Brann's Salvage counter (parts, salvage) and workbench (fabricate and fit), versioned save with Continue. Content lives in `Data/Crafting/WardCrafting.asset`, `CityCatalog.asset` and the field-order set; see [unity/EDITING.md](unity/EDITING.md). Timed crafting since 3 Oct 2026 (`art/timed_crafting_20261003`): each recipe's Craft Seconds (components 4–6 s, mods 8–12 s, armour 15–25 s, rifle 20 s) runs at the bench with progress and Cancel; parts are used only when it completes; Esc, Cancel or damage stop it with nothing used; a craft in progress is not saved. Not yet accepted by Carl. |
| Warden training range | 1 Oct 2026 (`art/training_range_20261001`, scene root **Outer Berms/Warden training range**): the range beyond the West Gate rebuilt as a working Warden range: three timber firing bays at the tutorial's firing line, range officer's table and RANGE ORDERS board, distance posts, a timber-revetted earth backstop with impact scars and a crest flag, a machine lane (tyre run, cover barricades, tethered training drone, stripped worker droid in a target frame) and a drone service apron (charge docks under a shade shelter, repair bench, compressor, welding cart, generator), lights on the light clock. Plates, reset station, Wardens, locker, encounters, respawn and landmarks unchanged; replaced clutter inactive. Range tutorial check 10/10 and city loop passed in the pass's own test and in combined batches 1 and 2. Not yet accepted by Carl. |
| Outer Berms expansion | 2 Oct 2026 (`art/berms_expanse_20261002`, roots **Basin expanse** and **Outer Berms/Berms expanse**): the Berms grew from 44 × 102 m to a ~495 × 425 m bowl west of the West Gate; western mountains rebuilt around it (old **Basin mountains** inactive), 54 walkable LOD ground tiles meeting the untouched old Berms ground, edge walls (old boundary inactive), 835 rock/scrub scatter, Warden trail cairns, twelve sites (props, 39 droids, 21 salvage nodes, three Meshy hero landmarks in `meshy/berms-landmarks-20261002`), a Warden waystation that becomes the respawn point once found, a damage-direction ring on the HUD and a 1,600 m camera far clip. Droids: tougher workers/drones that call their pack and flank; two Meshy ranged droids (`meshy/ranged-enemies-20261002`: FeralGunnerDroid, FeralLancerDrone) firing dodgeable bolts after a laser tell. Primer: the depot nest is five droids; Foreman unchanged (the pass's first contact past the depot rise was reverted on 2 Oct, see the First contact row). Batch native test: expansion check 8/8 (`unity/tools/check_berms_expanse.py`), city loop PASS, range tutorial 10/10; A/B on/off within drift in the city, +1.9–2.6 ms p50 looking into the Berms (85–137 FPS there), relay-knoll gunner fight 90 FPS avg. Not yet accepted by Carl. |
| Pistol carry | 2 Oct 2026 (`unity/evidence/pistol-carry/20261002`): the drawn-but-lowered scrap pistol turns in the hand onto a muzzle-down carry line (`PlayerWeaponPose.carryPitch` 60°) instead of sticking 117° out of the hanging idle hand (since 20 Nov 2026 `carryPitch` is 40° with part of the turn taken by the wrist: row **Character arms and pistol hold**); the aim mount and the raised hold are unchanged. The rig has no finger bones, so the open hand is a known limit. Native (batches `rifle3`/`rifle4`, 2 Oct): real-input quest check 34/34, city loop, range tutorial 10/10, expansion check 8/8, Edit Mode 207/207, A/B within drift; gaps: no first-person rifle view model, pistol sound layers reused, open hands. Not yet accepted by Carl. |
| First contact | 2 Oct 2026: the primer's first contact is back on the service road beside the gate (two scrap drones at (-83,-13) and (-89,-6), 30 m from the gate marker); the expansion's "past the depot rise" placement left nothing in sight after the plates. HUD guidance markers for the FirstContact ("SCRAP DRONE") and Depot ("MACHINE DEPOT") steps. Native (batches `rifle3`/`rifle4`, 2 Oct): two drones 30–32 m from the gate, markers shown, shot with real input, primer completes. |
| Field rifle and plate carrier | 2 Oct 2026 (`unity/evidence/rifle-armour/20261002`, `art/rifle_armour_20261002`): the Meshy field rifle (Codex's inventory model) in the colonist's hands with a two-hand rifle hold and a lowered carry from library clips 573/334 on a fresh Meshy rig (`meshy/character-feel-20260927/player-rifle`); 8 draws it once a primary weapon is equipped, 7 the pistol (since 5 Oct: hotbar 1 the rifle, 2 the pistol; since 22 Nov a draw also needs a sling or holster, row **Back loadout**), hold-to-fire bursts, no first-person rifle view model yet. The Warden plate carrier (Meshy, `meshy/plate-carrier-20261002`) shows on the chest while `warden_plate_carrier` is equipped (`PlayerArmourVisuals`). Two field orders after Steady Hands: *Long Arm* (receiver from the relay-knoll gunners, Brann's bench builds the rifle; engineering 20, rifle skill 20 to equip) and *Plate Carrier* (caravan strongbox). A test-issue rifle in older saves is withdrawn on load. `RifleArmourInstall` (Editor) rebuilds the holders, holds, bindings, QA landmarks and `cam_rifle_*`/`cam_vest_*` cameras; `art/rifle_armour_20261002/apply_data.py` re-applies the catalog/order/dialogue data (re-run after Codex's inventory work lands). Native (batches `rifle3`/`rifle4`, 2 Oct): real-input quest check 34/34, city loop, range tutorial 10/10, expansion check 8/8, Edit Mode 207/207, A/B within drift; gaps: no first-person rifle view model, pistol sound layers reused, open hands. Not yet accepted by Carl. |
| Salvage dealer (Brann) | 2 Oct 2026: the delivered "Ironclad Warden" human (bearded salvager, holstered pistol) is Brann's model (`Prefabs/SalvageDealer.prefab` rebuilt in place, same root/dialogue/counter; walk/run from the delivered rig, procedural breathing idle and counter talk gesture); the Meshy hauler is kept in `Prefabs/Retired/`. The hostile Ironclad Warden droid built first from that file is retired (recoverable under `Prefabs/OuterBerms/Retired`). Native (batches `nl1`–`nl3`, 2 Oct evening, `unity/evidence/next-level/20261002`, programme README `art/next_level_20261002/README.md`): rifle quest regression, city loop, range tutorial 10/10, expansion 8/8, gunner separation 8/8 and the next-level enemies check 42/42 (balance fix round) pass; A/B against the rifle batch within drift except +1.1 ms at the gate view with the 60k colonist in frame. Not yet accepted by Carl. |
| Next-level droids and POIs | 2 Oct 2026 (`art/next_level_20261002/enemies`, scene root **Outer Berms/Next level sites**): two higher-level droids from the delivered models, the **Scrap Reaper** (level 3 melee walker) and the wheeled **Post Sentinel** (new `DroidKind.Wheeled`, rolls on its split wheel, hip-fired bolt bursts), with flat droid armour; four POIs in the outer ring (Post relay, Reaper den, Fans camp, Southern cache) with encounters, 9 loot crates/strongboxes, new rare parts (`reaper_blade`, `sentinel_optic`), `DroidThreat` levels/experience on every droid prefab, QA landmarks `nextlevel_*` and `cam_nextlevel_*` cameras. Tuned so the starter pistol cannot take them but a modded rifle and the basic armour set can. A third droid model was not delivered. Native (batches `nl1`–`nl3`, 2 Oct evening, `unity/evidence/next-level/20261002`, programme README `art/next_level_20261002/README.md`): rifle quest regression, city loop, range tutorial 10/10, expansion 8/8, gunner separation 8/8 and the next-level enemies check 42/42 (balance fix round) pass; A/B against the rifle batch within drift except +1.1 ms at the gate view with the 60k colonist in frame. Not yet accepted by Carl. |
| Combat systems | 2 Oct 2026 (`art/next_level_20261002/combat`): weapon ranges with damage falloff (pistol 30 m / 4° spread, rifle 95 m / 1.8°), accuracy from weapon stats plus the character's accuracy stat and weapon skill (`WeaponBallistics`), enemy threat tiers (`DroidThreat.Tier`: grey easy/no XP, green normal, red danger) tinting the HUD health bars and awarding experience on kills with a toast and level-up notice; the field rifle's muzzle end is an explicit measured setting (it was mounted stock-forward); the gunner and lancer prefabs no longer carry a nested worker/drone droid ("gunners attached to other droids"); trade cue is a quiet digital click (`Audio/UI/trade-click.wav`); "Oasis of Ruins" leads the music playlist. Native (batches `nl1`–`nl3`, 2 Oct evening, `unity/evidence/next-level/20261002`, programme README `art/next_level_20261002/README.md`): rifle quest regression, city loop, range tutorial 10/10, expansion 8/8, gunner separation 8/8 and the next-level enemies check 42/42 (balance fix round) pass; A/B against the rifle batch within drift except +1.1 ms at the gate view with the 60k colonist in frame. Not yet accepted by Carl. |
| Gate names | 19 Nov 2026 (`art/gate_names_20261119`, `Editor/GateNamesPass20261119.cs` with `install`, `verify`, `rollback`; scene roots **Gate name plaques** and **Gate name review cameras**): the +X spawn arches read **East Gate**. The "— WEST GATE —" plaques baked into the Meshy arch texture (both faces of both arches) are covered by four authored iron plates (4.54 × 0.965 × 0.07 m, 12 triangles each, one URP Lit material, no colliders, not chunk sources); the Meshy arch, its render chunks and colliders are untouched. Start menu, pause button and controls list, Settings note, catalog notes, the Continue summary and the map label (`city:barred_gates`, id kept) say East Gate; everything about the Berms portal keeps West Gate, and no voiced line was affected. Native on `Builds/batch-gates` (18:50, the 17:32 showcase tree plus this pass): gate names 12/12, world map 29/29, interface 22/22, city loop PASS, range tutorial 10/10; Edit Mode 393/393. The other package checks were last run on the 17:32 build. The outer-face plates cannot be seen by a player and were checked by placement only. The name and plates are not yet accepted by Carl. |
| Showcase programme | 19 Nov 2026 (`art/showcase_20261119`, native record `unity/evidence/showcase/20261119/qa/README.md`, editing in [EDITING](unity/EDITING.md)): seven packages plus a night pass, each from its own Editor installer with a `verify` step. **Combat feel**: hit, critical and kill markers with ticks, camera shake (off under Reduced Motion), a low-vitality edge, droid optic weak points (critical ×1.5 at levels 1–2, ×1.25 at level 3), enemy bolts with a glow halo, hot core and longer streak (no lights added), at most two FX lights. **Combat audio**: the field rifle's own layers and 35 droid clips with a 10-voice limiter. **Weather** (root **Ward weather**): wind through the day and dust fronts that Ossa announces, held back until the primer is done and for 8 minutes after loading; droid sight shortens in a front. **NPC life**: 80 voiced bark lines (greetings by hour, remarks, reactions to a drawn weapon, walkers' passing lines with a glance) with captions; Tamsin and Ossa's locker/range lines voiced. **Conversation camera and photo mode**: talking frames the colonist over the player's shoulder with depth of field (eye line when too close; first person keeps the old centred window); P opens photo mode (fly camera, lens, time of day, F12 saves 1080p and 2× stills to `~/Pictures/Ashfall`). **Interface**: lower-third dialogue while the camera frames, with the other panels faded; Settings rows for bark captions, conversation camera and Interface Full/Adaptive (default Full). **World map** on M: survey picture, sites discovered within 55 m, respawn ring, knock-down cross, tracked mission; the save gains an additive `map` field (still v4). **Night readability** (`art/night_readability_20261119`): night ambient about doubled, moon shadow strength 0.92 → 0.65 at night, `NightActorLighting` on actors; faces at 20:30 went from 3–17 to 31–54 of 255 and day frames are unchanged. Native on `Builds/batch-showcase-qa`: every package check passes (combat feel 23/23, combat audio 14/14, NPC life 27/27, camera 99/99, weather 13/13, interface 22/22, map 29/29), city loop PASS, range tutorial 10/10, rifle quest 38/38, home/journal 37/37, Field Supply 26/26, Berms expansion 8/8, Edit Mode 390/390. A/B against a build of the last commit (`Builds/batch-baseline-head`, three alternating runs each): within ±0.13 ms p50 at cam_hill, cam_avenue and cam_gate at 13:00 and 20:30 (hill 59 vs 59 fps, avenue 56 vs 56, gate 88 vs 88), so no measurable cost; hill and avenue sit just under 60 fps on both builds on this desktop. Carl's answers, 19 Nov: fronts only after the primer and lamps staying off in a front are confirmed (more interesting, and Ward saves power); the 55 m discovery radius is confirmed; the 6 s Adaptive HUD quiet time is a start to judge in play. Open: nobody has listened to the new audio; the optic may be too small to hit (4 of 12 aimed shots); the weather look, Mira's face against her lit floor, and the colonist's suit seen from behind in every conversation need Carl's eye; Berms ground variety, more residents and first-person rifle hands were not started. Not yet accepted by Carl. |
| Light budget | 19–20 Nov 2026, showcase phase 2 (`art/light_budget_20261120`, programme record `art/showcase_phase2_20261120/README.md`, `Editor/LightBudgetPass20261120.cs` with `survey`, `install`, `mira`, `verify`, `rollback`; scene roots **Ward light budget** and **Light budget review cameras**, 13 `cam_lb_*`): URP's 32-light cap on the OpenGL player is now kept by design. `LightBudget` (execution order 2000, after the light clock) ranks the 184 managed lights (137 clock lamps, 6 static lights, 41 salvage markers) for the rendering camera by the apparent brightness and size of their pools, with a near preference, and keeps at most 28 local lights enabled in view (`hardCap`; interior lamps, fires and combat FX are counted, not touched). Demoted lamps keep their bulbs and get a depth-buffer pool (`Shaders/LampPool.shader`, `poolGain` 0.65; at most 44 pools a frame, none under 6 px, none beyond 120 m or by day) that cross-fades over 0.6 s, with hysteresis ×1.35 and a 1 s hold. The clock's hours, night-only switching, daytime strength, distance fade, shadows and the dust-front rule are unchanged. 8 retrofit rear-door ambers merged into the shops' rear door lamps (×1.25). Basic General's two front pier lamps tilted back onto Mira (face 51 → 98–100 at 20:30; the counter lamps keep their night-facade aim); this overrides `NightFacadePass`: do not re-run it. Values in `lb-tune.json`, originals in `originals.json`. Switch: `ATHEN_LIGHT_BUDGET=0` (development players) or disable **Ward light budget**. Native on the agent's builds `batch-p2-lb3`/`lb4` (`unity/evidence/showcase_phase2/20261120/light_budget`): 21–26 lights in view at every review camera at 20:30 (30–178 without), `check_showcase_light_budget.py` 9/9, 0 of 6,522 check-walk frames over 30 lights, faces unchanged except Mira; frame time neutral at cam_hill, cam_avenue and cam_night_spawn_apron, +1.4 ms at cam_night_avenue_west (109 pools) before the pool cap (lb-9), and still about +1.0 ms there on the final build with it (22.48 ms off, 23.48 ms on; the phase 1 build 21.90 ms): the cost target of +0.5 ms was not met. Seen in the game: at the spawn apron 141 lamps want to be lit and 26 real lights are on; Mira lit; no painted-looking pools. Not judged: pop during fast camera turns. Rollback never run. Edit Mode 421/421. Native on `Builds/batch-p2-final` (20 Nov 01:02, `unity/evidence/showcase_phase2/20261120/qa/final`): `check_showcase_light_budget.py` 9/9, verify clean; night sheets looked at (Basic General lit with Mira, courtyard and hall pools read as light). Not yet accepted by Carl. |
| Colonist seen from behind | **Its suit, hair and armour files were replaced by the hero base on 20 Nov 2026 (row Player: hero base); its `install` and `rollback` refuse to run while that is installed.** 19–20 Nov 2026, showcase phase 2 (`art/colonist_back_20261120`, `Editor/ColonistBackPass20261120.cs` with `install`, `verify`, `rollback`, `capture`; root **Colonist back review cameras**: `cam_cb_conv`, `cam_cb_follow`, `cam_cb_back`, `cam_cb_quarter`, `cam_cb_helmet`, `cam_cb_vest`): the phase 1 conversation camera puts the colonist's back across a third of every dialogue frame, where the suit read as speckled camouflage and the chest rig had holes, torn edges and side flaps. Causes: the Meshy suit albedo was a patchwork of unrelated fragments; the 3 Oct armour fit deleted inner faces (`strip_inner`), decimated meshes still split at UV seams, and gave the vest arm and clavicle weights. `colonist.glb`: only the suit's base colour and normal images swapped (`patch_glb.py`; synthesised olive-brown plain weave with top-stitched seams, sun-fade, wear and the concept's canvas repair patches, `make_suit.py` v2), collar and sleeve rims moved onto smooth rings (`edit_suit_mesh.py`), hair shells denser and matte (`hair_tex.py`); same GUID, 54-joint order, inverse bind matrices and clips (76,043 triangles). `TS_FieldVest` (14.0k), `TS_WardenCarrier` (9.0k) and `TS_Helmet` (12.0k triangles; were 8.1k/5.8k/8.0k) re-fitted from the full Meshy sources (no `strip_inner`, seams merged, texture-aware decimation, torso-only weights, hem cut at the plates, shoulder pad as a cap, helmet texels grouped into shell, bands and straps); texture memory unchanged. Do not re-export the armour with `tutorial_set_20261002/blender/rebuild_armour.sh`. Installed as colonist_back-2, verify PASS (-nographics, bind diffs 0). Seen in the game (`batch-p2-b3`): hair no longer reads as dots, smooth neckline, vest and back plate read as one made object. Open: a small torn dark shape at the vest's right side strap, slivers at the sleeve hems, a crumpled crease under the collar (hidden by the vest), plain cloth in shade; helmet still busy and not seen in the game; carrier texture flat; arm guards, gloves, boots and leg armour not re-fitted. Rollback `--steps rollback` (shipped files in `rollback/` with `sha256.json`). Edit Mode 421/421. Native on `Builds/batch-p2-final` (20 Nov 01:02, `unity/evidence/showcase_phase2/20261120/qa/final`): verify PASS; conversation camera check 99/99 and rifle quest 41/41 with the new assets; `cam_cb_*` looked at by day (b3) and at 20:30 (final). Not yet accepted by Carl. |
| Outer Berms ground variety | 19–20 Nov 2026, showcase phase 2 (`art/berms_variety_20261120`, `Editor/BermsVarietyPass20261120.cs` with `survey`, `material`, `install`, `verify`, `toggle:on`/`toggle:off`, `rollback`, `cost`, `capture`; scene root **Outer Berms/Berms variety**, 14 `cam_bv_*`): additive. The 54 expansion ground tiles (108 LOD renderers) on *Berms Ground V3* (`Art/BermsVariety/Ground/BermsVarietyGround.mat`: V2 plus a bowl-wide region mask at 0.25 m: clay pans, hardpan, lee sand with patchy, turning ripples, gravel fans and varnished lag, wash bars and silt, Warden/Karaveen/haul/sentinel tracks, scorch, glass and painted crater bowls; it fades out before the playable edge and the old Berms ground, which keeps V2). Relief: 364 m of old Warden berm lines and redoubts in 11 segments, 7 dunes and 13 crater rims (walkable, MeshColliders), 23 sandstone outcrops on a recoloured Poly Haven Cliff Side scan (`BermsVarietyRock.mat`, matched to the basin sandstone) with domed tops, patchy sand caps and drifted aprons; 349 kit prefab instances (34 half-buried wrecks, talus, scrub, rockfalls, Karaveen litter). Footsteps: an additive `FootstepAudio` *Berms variety map* (sand, gravel, stone; the tiles always played Stone before). No site, spawn, loot, route or existing collider moved; the ground mesh and its collider are unchanged. Installed as berms_variety-10, verify PASS (0 problems; 9 of 4,194 droid's-eye rays blocked by the pass). Cost estimate (`cost` step, not a GPU measurement): about 200–230 colour draws in the long views, mostly kit prefabs; its frame cost was not measured on its own (no A/B with the root switched off). Seen in the game (`batch-p2-b2`, `b4`): the ground reads as varied desert (gravel sheets, pale pans, washes, berm lines, patchy ripples); outcrops match the basin sandstone. Open: craters are painted, not dug; the world map's survey picture shows the old bowl and needs `WorldMapInstall20261119 --steps survey` (graphics). Edit Mode 421/421. Native on `Builds/batch-p2-final` (20 Nov 01:02, `unity/evidence/showcase_phase2/20261120/qa/final`): verify PASS; Berms expansion 8/8, next-level enemies 42/42, rifle quest 41/41. Gunner separation 7/8 (the relay-knoll gunners 1.42 m apart for a moment against a 1.5 m limit); three more alternating runs gave 1.84, 2.23, 1.34 m on the phase 1 build and 1.83, 1.36, 1.44 m on this one, so the check is marginal on both and the result is not attributable to this pass. Not yet accepted by Carl. |
| Ward residents | 20 Nov 2026, showcase phase 2 (`art/ward_residents_20261120`, `meshy/ward-residents-20261120`, `Editor/WardResidentsInstall20261120.cs` with `barks`, `simulate`, `import`, `prefab`, `install`, `verify`, `rollback`, `capture`; scene roots **Ward residents** and **Ward residents review cameras**, 17 `cam_res_*` of which the nine face/body/beside cameras follow their resident; QA landmarks `res_nadje`, `res_pell`, `res_oren`): three residents in places built to show how Ward lives that had nobody in them. **Nadje**, a Karaveen produce and pottery trader, at the caravan market by the West Gate (stock crates, pottery stall, produce counter); **Pell**, the Node 07 goods dock tally clerk (tally desk, platform scale, bays 1 and 2, handcart); **Oren**, an old water carrier, from his door in the south-wall container homes to the ration taps behind Vanguard Hall and back. Meshy 7.1 multi-image models from gpt-image-2 concept sheets, rigs with finger bones (`SmartRigArmature`, 66–68 bones), LOD0 20k / LOD1 6k, 4k base colour; 123 Meshy credits (paid plan since the evening of 19 Nov). `AmbientWalker` gained work stops (`stops`: waypoint, seconds, facing, talk clip; speed eases in and out; walkers without stops run the old code path, checked against `before.json`); routes in `routes.json`, checked offline and by two simulated laps against the saved colliders. 18 ElevenLabs bark lines (voices Kirsty, Alfie, Bill): Passing lines, and Idle remarks while at work; `BarkDirector` has 14 speakers (re-running `NpcLifeInstall20261119 --steps scene` drops the residents: re-run this `install` after it). Installed as residents-16 (skin de-weave and follow cameras), verify OK. Seen in the game (`batch-p2-b4`): three distinct people at conversation distance, working at their stops at 17:00. A woven crosshatch in the Meshy skin albedo (Pell most, Oren faint, seen on b4) was filtered out of the skin texels (FFT de-weave, `tex/deweave.py`, residents-16; no Meshy credits) and is gone in the final build's frames except a faint grain on Nadje's forehead at 1.0 m. Open: voices unheard; Oren's drink is an empty hand; their frame cost was not measured on its own. Edit Mode 421/421. Native on `Builds/batch-p2-final` (20 Nov 01:02, `unity/evidence/showcase_phase2/20261120/qa/final`): verify OK; `capture_residents_native.py` 6/6 (follow cameras find all three; frames looked at); NPC life 27/27; city loop PASS; runtime actor count 19. Not yet accepted by Carl. |
| First-person rifle hands | **20 Nov 2026 hero base: re-installed on the new arms with finger radii .0145/.0165, `LeftPoles` narrowed to the two outward candidates and the reference values re-baselined; `check_rifle_quest.py` still asserts both hands within 2 cm.** **20 Nov 13:30, Carl ("we show too much of the gun", with a reference shot): hip framing moved lower right and slightly further out, `HipWeapon` (0.17, −0.15, 0.56) → (0.26, −0.24, 0.58), so the rifle sits in the lower-right corner, the muzzle reaches towards the centre and the support forearm is on the handguard; the arm search gained shoulder options (`HipShoulderXs` .12/.17/.22, `HipShoulderYs` to −.34, `HipMidZs` to .14; chosen (0.12, −0.25, 0.10)); ADS unchanged. Verify PASS; native on `Builds/batch-p2-fpframe`: rifle quest 41/41, `capture_rifle_hands_native.py` 12/12 (run through `unity/evidence/showcase_phase2/20261120/rifle_hands/tools/run_capture_patient.py` with a 30 s bridge timeout: the 10 s default timed out on its first goto twice on this build); compare sheet `rifle_hands/fpframe_compare.png`. Carl, 20 Nov, on that sheet: "i think it looks better"; not yet played with real input.** 19–20 Nov 2026, showcase phase 2 (`art/rifle_hands_20261120`, `Editor/RifleHandsPass20261120.cs` with `install`, `verify`, `rollback`, `dump`, `capture`; no scene cameras, native frames by `unity/tools/capture_rifle_hands_native.py` at `rifle_stand`): the rifle view model is weapon-driven like the pistol's (`RH weapon mount`; `ViewModelArmsRig` hip and aim anchors; the arms follow 60 % of the weapon's motion and all of the draw). `RH right arm IK` and the arms' `SupportHandIK` (`twistShare` 0.6) hold `RH shooting grip` (palm on the pistol grip, 0.795 of the length from the muzzle; the old mount at 0.35 from the butt was the magazine well) and `RH support grip` (palm up under the front receiver, 24 cm ahead); fingers and thumbs contact-solved into `PlayerHandGrip.rifleRight/rifleLeft`. Hip re-framed: `hipOffset (0.13, −0.19, 0.40)` → `(0.17, −0.15, 0.56)`, the bore converging on the crosshair; ADS from the sights (`aimOffset (0.011, −0.1723, 0.33)`: front sight on the crosshair, butt behind the eye). Muzzle, flash, tracer, ballistics, recoil and sway unchanged. Also re-skinned the pistol's glove/arm-guard copies onto its arms (they were bound to its weapon mount). `check_rifle_quest.py` asserts both hands within 2 cm of their grips (41/41 on `batch-p2-b1`, first install). Installed as rifle_hands-25, verify PASS. Seen in the game (`batch-p2-b3`): before, no hands in frame; now the rifle points into the view with the support forearm and hand on the handguard at the hip, walking, sprinting and firing; the shooting hand is mostly below the frame. Open: the sleeve at the left elbow can show at the bottom edge; thumb bases overlap the rifle by a few mm. Do not re-run `MainCharacterInstall`/`TutorialSetInstall` with this pass installed (`rollback` first, `install` after). A pass that deliberately changes `PlayerWeaponPose` afterwards needs `--steps rebaseline --keys body.pose` (done once, for the arms pass's pistol carry; it changes no scene data). Edit Mode 421/421. Native on `Builds/batch-p2-final` (20 Nov 01:02, `unity/evidence/showcase_phase2/20261120/qa/final`): verify PASS; rifle quest 41/41 with the hands assertions; `capture_rifle_hands_native.py` 12/12 (frames looked at, HUD on). Not yet accepted by Carl. |
| Character arms and pistol hold | **20 Nov 2026 hero base: re-installed unchanged on the new body (18 correctors, verify PASS); the `player` profile was tuned on the previous body and has not been re-tuned.** 20 Nov 2026, showcase phase 2 (`art/character_arms_20261120`, `Editor/CharacterArmsPass20261120.cs` with `survey`, `dump`, `install`, `verify`, `rollback`; runtime `Scripts/ArmPose/`; root **Character arms review cameras**, 29 `cam_arms_*` plus seven inactive riding review rigs): Carl's playtest notes on `batch-playtest1119` (arms "in-natural and kinda camp", mostly the main character; the pistol hold "a little janky"). Not a regression: the Meshy library clips hold the arms 12–27° out with straight or backward-bent elbows, the player inherited them through the MPFB rest match, and `PlayerHandGrip` held his fingers flat and spread. `ArmPoseCorrector` (order −20, after the clips) on 18 humanoid actors (every `ActorAnimation` except the Berms mining droid) pulls collarbones, arm lean, reach, elbow turn-out and bend, forearm twist and wrist bend into a per-state envelope (idle, walk, run, talk, air); `ArmPoseFingerPass` curls relaxed fingers; walk and run keep their swing (player hand travel 47/41 cm). Player idle arm lean 12° → 6°, wrists 26° → 9°. Pistol: `PlayerWeaponPose.carryPitch` 60 → 40 with `carryWristShare` 0.8 and `carryWristMax` 30 (the wrist takes part of the carry turn), support hand relaxed while lowered, a two-handed extended aim by IK. Values in `characters.json` (profiles `meshy` and `player`, per-character overrides); `install` overwrites Inspector edits and picks up new actors. Installed as character_arms-8, verify PASS. Seen in the game (`batch-p2-b3`, `b4`): conversations natural (Vex, Linn, Brann); the player stands, walks and runs naturally seen from the side; the lowered carry is natural; the aim is an extended two-handed hold. Open: the pistol still turns 30–60° in the hand between carry and aim; the first-person pistol's support fingers stand flat beside the grip; talk gestures keep their character; Tamsin's working idle behind her counter was seen at three instants only. Re-installed over the residents before the final build. Edit Mode 421/421. Native on `Builds/batch-p2-final` (20 Nov 01:02, `unity/evidence/showcase_phase2/20261120/qa/final`): verify PASS; `capture_character_arms_native.py` 10/10 (stance, walk and run from the side, pistol carry, aim and fire, eight conversations: frames looked at); camera check 99/99. Not yet accepted by Carl. |
| Loadout body maps, eye implant slot and hotbar reorder | 20 Nov 2026, playtest fixes (`art/loadout_fix_20261120`, programme record `art/showcase_phase2_20261120/README.md`, `Editor/LoadoutFixPass20261120.cs` with `install`, `verify`, `rollback`; runtime `Scripts/AnatomyLayout.cs`, `CharacterLoadoutPanel.cs`, `PackPanel.cs`, `UI/CityHUD.uss`; no scene change): Carl's notes 1–4 ("Implants need a eye slot", slots "point to the wrong places", hotbar "titles dont go away" and no way to rearrange it, a "Random word "head""). EYE implant slot `implant_eye` after HEAD in `Resources/CharacterCatalog.asset`, empty: no eye implant exists and the Neural Targeting implant stays in HEAD (orchestrator's decision, Carl can overrule); an empty slot says what fits it; old saves load with the eye empty (equipment is saved per slot id). The implant and armour leaders had been drawn at each box's own height a fixed 135 px into the map, never against the letterboxed figure: now each body part has an anchor measured on `Resources/UI/ImplantBody.png` (1024 × 1536; PACK on the shoulder), boxes stand in a column either side as close to their dot's height as they fit, and `AnatomyLayout.Arrange` re-runs on every size change (compact 88 px boxes on narrow pages). The stray "Head" was the selection label, now hidden on the body-map pages. The lingering hotbar names were drag labels left by the HOTBAR strip's own drag code; the strip now uses the pack's drag (one label at most, ended by release, lost capture, a 100 ms watchdog, Escape, a page change or closing the pack) and reorders: drag a cell 3–0 onto another to move or swap, or focus a cell and press a number; 1 and 2 stay fixed to the primary weapon and sidearm; order saved in the v4 `hotbar` field. Edit Mode 428/428 (run loadout-2). Native: loadout and hotbar check (`unity/tools/capture_loadout_native.py`) 72/72, inventory redesign PASS, interface 22/22, home/journal PASS on `batch-p2-notes` (and 72/72, 39/39, 22/22, 36/36 on the agent's `batch-p2-ui3`). Seen in the game: the implants page (EYE beside HEAD, every leader on its part) and the armour page (PACK on the shoulder, no stray label) at 1920x1080 on `batch-p2-notes`; a drag with one label, the medkit moved from 3 to 5 and the order kept after a restart on `ui3`. Not verified: a real 3840x2160 screen; a release outside the window. Open: the Item Lab export `Data/Crafting/Export/ward-crafting.v1.json` is stale and lacks the eye slot. Not yet accepted by Carl. |
| Linn's voice | 20 Nov 2026, playtest fixes (`art/linn_voice_20261120`, `Editor/LinnVoicePass20261120.cs` with `install`, `verify`, `rollback`; no scene change): Carl: "Linns voice does not match, should be more older and rough". Linn spoke in Amelia (`ZF6FPAbjXT4488VcRRnw`, median pitch about 215 Hz). All 13 of her lines (dialogue nodes `greeting`, `hill`, `housing`, `housing_leased`; 9 barks) are now in **Seer Morganna** (`7NsaqHdLuKNFvEfjpUno`, median 123 Hz), Carl's pick from three candidates ("B is the best I think"; Empress and Maria Moody cached for a free switch). Same WAV paths, `.meta` files and GUIDs; `eleven_multilingual_v2`, stability 0.5, similarity 0.8, style 0.1, speed 0.92, mastered to about −20 LUFS; settings in `voice.json`, generator `linn_voice.py`. The housing offer and the reply after the lease had no audio before and are now bound in `Data/npc_linn.asset`. The two older generators (`unity/tools/generate_npc_voices.py`, `art/showcase_20261119/npc_life/generate_voices.py`) skip Linn so they cannot re-make her in Amelia. ElevenLabs: 2,777 credits on this item, 8,318 left. Native on `batch-p2-notes`: `check_linn_voice_native.py` 25/25 (new takes play in conversation, the 28 s housing take plays to its end, leaving early stops her voice), NPC life 27/27. Open for Carl's ear: he has heard 2 of the 13 takes; "Berms" in "You came back from the Berms. I'm glad." transcribes as "bums" or "bombs" after ten tries; "Karaveen" in the housing offer as "Caravene"; the greeting is slow (11.5 s) and the housing offer runs 28.2 s. Rollback to Amelia: `art/linn_voice_20261120/rollback.sh` (not exercised). Voice chosen by Carl from three candidates; the full set not yet accepted. |
| West Gate market barrels | 20 Nov 2026, playtest fixes (`art/gate_barrels_20261120`, `Editor/GateBarrelsPass20261120.cs` with `survey`, `heightmaps`, `lines-before`, `lines-after`, `install`, `verify`, `rollback`; scene roots **Gate barrels colliders** and **Gate barrels review cameras**: `cam_gb_caravan_east`, `cam_gb_caravan_north`, `cam_gb_rations_west`, `cam_gb_rations_north`; landmarks `gb_<line>_a/_b`): Carl: "Barrels on the floor by the waste gate, the broken ones on the floor need to be able to be walked over or need to go", read as the West Gate by the market (orchestrator's reading). The Poly Haven `wooden_barrels_01` set (two whole barrels and a broken one in pieces) is merged into two market `Goods` meshes. At the Karaveen caravan overflow by the truck (−45.5, 6.3; about 14 m inside the West Gate, the spot Carl raised on 3 Oct) the 3 Oct box stood over the broken staves and left the east whole barrel open; at the Rations stall (−36.8, −16.6) one 0.6 m box covered the whole set. Now `Caravan stock/COL_barrels` holds the west barrel, a new `COL_caravan_barrel_east` the east one, and `Stall Rations/COL_goods.010` the two small barrels; staves, lids and barrel halves (at most 0.39 m) have no collider. Nothing moved or removed; market kit untouched (instance overrides and one added collider). Positions measured from the LOD0 vertices (`heightmaps`), not the build script. Verify: five walk lines clear both ways (ten crossings) with a player-copy CharacterController (before: slowed or stopped). Native: `check_gate_barrels.py` 59/59 on `batch-p2-notes` (real W input, no pop, no camera pull-in); seen on `batch-p2-ui2`: the colonist standing among the staves, whole barrels still solid. Not verified: his feet passing through the 0.3 m barrel half in motion. Reported, not changed: two 0.4 m steel "severed foot" wreck slabs inside the West Gate that stop the player (off the gate lane); the Repairs wall drum cluster's box is shorter than its drums. Rollback `--steps rollback` (tested, values restored exactly). Not yet accepted by Carl. |
| Sandbag rework and SimReady clutter | 22 Nov 2026 (`art/simready_props_20261122`, `art/sandbag_rework_20261122`, `Editor/WardClutterPass20261122.cs` with `assets`, `install`, `verify`, `rollback`; scene roots **Ward clutter** and **Ward clutter review cameras**, 15 `cam_clutter_*`): Carl found the sandbags awful. Every sandbag is out (44 modules, the range's sand sacks, bags baked into bastions, walls, towers, range, roof kit and sails): weathered concrete barriers with fitted boxes, plinths, ballast and fill instead; **do not add sandbags in new passes**, and re-run this install after any older installer that places `WG_Sandbag*`. Older rows that mention sandbags describe what was replaced. 21 SimReady Central assets (CC BY 4.0, credited in `THIRD_PARTY_LICENSES.txt`) weathered in Blender and placed at 45 spots. Native on `Builds/batch-sh-clutter22b`: verify PASS, city loop, range tutorial 10/10, expansion 8/8, gunner separation 8/8, rifle quest 41/41, NPC life 27/27; next-level enemies 42/42 in one of three runs (a pickup check race, see the README); p50 cost up to +0.39 ms (avenue 13:00 average 58.7 to 56.4 fps; avenue 20:30 60.6 to 59.5). Not yet accepted by Carl. |
| Steady Hands bench (interactive weapon crafting) | 20–22 Nov 2026 (`art/steady_hands_bench_20261120` with `AGENT-RULES.md`, `DESIGN.md`, `CONTRACT.md`, `PROGRESS.md`; earlier phases `art/crafting_assembly_20261120`, `art/crafting_studio_20261121`; Carl's playtest rounds `art/bench_playtest_20261122`, `art/bench_visibility_20261122`): the pistol is assembled part by part at Brann's bench (grab, seat, fasten, tool verbs, faults). Carl, 23 Nov: interactive crafting stays central to the game; the opening hour's pacing is being reworked around it (`docs/plans/opening-hour-pacing.md`), not the system. Bench art empties work along +Y, stand-ins along +Z: test with the real art. |
| Armour crafting ("Nothing Off the Shelf") | 22–23 Nov 2026 (`art/armour_crafting_20261122/PLAN.md`, accepted by Carl 22 Nov 14:30; state in `PROGRESS.md`): no shop sells armour at any price. Repairs on the north avenue is a walk-in armoury and **Torr** is the armourer with two benches (vest job and repair bench on Brann's Steady Hands fixtures and tools, phase 3). The first vest is a long bench job, then tested on the Warden range. Passes `VestBenchPass20261122` (`selftest`), `WardArmouryPass20261122` (its `verify` fails on purpose-built phase 3 wiring, see the top of this guide). |
| Back loadout (packs, belt, carry mounts) | 22 Nov 2026 (`art/back_loadout_20261122/README.md`, `BackLoadoutPass20261122`): a pack ladder (Field Backpack, Karaveen Frame Pack, Warden Patrol Pack, Warden Assault Ruck) and carry mounts: a hotbar item or a drawn weapon needs a mount (holster, sling/scabbard, belt or MOLLE pouch). Starter webbing belt with holster, med pouch and cell pouch survives death outside Ward. Old saves are not migrated (Carl: "Don't worry about old saves"). Nano programs belong on the Lattice wrist device (`lore.md`), not the belt. |
| Outer Berms burn zones and Berms additions | 22 Nov 2026 (`art/burn_zones_20261122` with `DESIGN.md`, `TABLES.md`, `PORT.md`; `BurnZonesPass20261122`, `toggle:on/off`): the Cinderline (tier 2) and the Bloomworks (tier 4), burnt Fall-era industry with nanotech contamination (never nuclear), hazards, hound packs ("scary wild dogs"), heavy salvage lifted at real weight. Death outside Ward takes the pack, worn armour, rifle and upgrades; recovery stops at 35 % outside Ward. Also 21–22 Nov: `art/berms_density_20261121`, `art/berms_progression_20261122`, `art/berms_cables_20261122`, `art/wash_crane_20261122`. Native `check_burn_zones.py`. |
| Opening-hour pacing | 23 Nov 2026 (`art/opening_pacing_20261123`, plan `docs/plans/opening-hour-pacing.md`, `Editor/OpeningPacingPass20261123.cs` with `residents`, `camp`, `fob`, `primer`, `verify`, `rollback`, `camp-rollback`, `fob-rollback`; data `apply_data.py`): Carl: about 5 minutes of tutorial, then about 20 of upgrading the pistol. **Keep the interactive weapon crafting (central to the game) but pace play as a mix of action, explore, lore and build**; do not remove crafting code or workflow. The primer ends with a dead scavenger's broken pistol for Brann; Steady Hands visits Brann first, and its 81-step bench job is split at "Open the servo" (the job waits on the bench for the servo; `CraftIngredient.stage`, `AssemblyWaitingFor`, `TopUpAssembly`); on the first hand-built grip only, Brann does 16 repetitive steps (50 of 192 actions, captioned, grade-neutral; `steps.json` `firstBuild`); later builds play every step. New order 2, **The Scavenger's Camp** (Explore: map site at (-160, 35), searched for the notebook and two capacitors). Keep the Charge and Bore It True are one craft each; the helm and vest come before the Foreman, and the rest of the kit, the rifle and Mark II come after. **Side errands** run alongside the chain (`FieldOrderSet.errands`, Deliver goal, saved in the order state): Med Run (Tamsin to Ossa), Water for the Dock (Oren to Pell), Node 07 Manifest (Pell to Mira), Word from the Karaveen (Nadje to Linn). Nadje, Pell and Oren can be talked to (their walk pauses). **G sets the pack down** outside the walls as a forward base (`PackDrop`): no pack load, +8 % speed, cone ×0.75, nothing more into the pack until you are back at it, and pack-pouch hotbar items unavailable. Edit Mode 769/770 (the one failure also fails on a clean main checkout). ElevenLabs on hold (Carl, 23 Nov 2026): 22 of 29 lines voiced; what is left is in `docs/plans/audio-to-regenerate-20261123.md`. Not played by anyone; not yet accepted by Carl. |
| Survival: food and water | 23 Nov 2026 (`art/survival_20261123/README.md`, data `apply_data.py`, runtime `Scripts/Survival/`; no scene change): Carl asked for food and water with the market NPC as the only source for now. FOOD and WATER meters (0–100, new game 85/85) on a thin row under NANO; they drain with play time (water 60 min, food 90 min; sprinting and outside the walls faster), by hours slept at the bunk, never in menus. Low (≤25) halves health regeneration; empty stops it, wears health down to 15 % (never kills) and, for water, stops sprinting; going down raises both to 30. Provisions are hotbar consumables (`restoreFood`/`restoreWater`, no carry mount): the Water Flask (Mira and Nadje), Karaveen Water Jug, Date-Well Dates, Karaveen Flatbread, Caravan Trail Ration, sold at **Nadje**'s new counter ("What have you got to eat and drink?"; tag `provisions`; Mira excludes `provisions_only`); a purchase not on the hotbar goes onto the first free slot. Tuning in **CityCatalog → Survival** (untick Enabled to switch it off). Save field `survival` (additive, v4). Dev bridge `dev.survival.set`. Not played by anyone; not yet accepted by Carl. |
| Crafting depth: Field Slate and made goods | 23–24 Nov 2026 (`art/crafting_depth_20261123/PLAN.md`, `PROGRESS.md`): Carl: every upgrade is built by hand at a bench like the Steady Hands grip, made goods are worth about 10x their parts and are how players earn, an in-game HTML wiki with AI help as a prelude to the Lattice wrist device, parts that keep turning up in specific places. Done: **L** opens the **Field Slate** (`Scripts/Slate/`, `CityState.Slate`): a browser on the Ward Archive, 128 pages generated from the game data by `wiki/build_wiki.py` into `Resources/Slate/` (schematics sealed until known, parts with Found at, places, guides), and the offline **Archivist**; online help only in development builds with `ATHEN_SLATE_API_KEY` set. Made goods: `data/apply_data.py` (re-run after catalog changes, then `build_wiki.py`) prices 17 made items at 10x their salvage; `ShopProfile.buysMade` (Brann weapon, component, armour; Tamsin pack); Mira no longer buys made work. Known loophole until per-trader saturation lands: parts bought at Mira's counter can be built and sold to Brann at a profit. Bench jobs for the other upgrades in progress on branch `crafting-depth`. Not played by anyone; not yet accepted by Carl. |
| Ashfall diegetic interface rebuild | 24–25 Nov 2026 (`art/ashfall_interface_20261124/`, branch `claude/ashfall-interface`): Complete rebuild of every player-facing screen on the Ashfall design kit (`Resources/Interface/{Tokens,Kit,Ocular,Anchor,Station,System}.uss`, `icons.json` 129 icons incl. `vitals-figure`, `wordmark.json`). **Lattice ocular HUD:** edge-less corner/side/compass falloffs by day (no rectangular dark plates, per Carl & `ARCHITECTURE.md` §4.2), `vitals-figure` outline silhouette, unified `#bark-caption` (falloff + chevrons in play, amber plate at benches), lens-only station HUD. **Anchor wrist workspace:** 9 personal apps (Inventory, Equipment, Implants, Stats, Craft, Map, Journal, Diagnostics, Assistant) on the 870 × 563 projected wrist panel (`armScale = 0.75`, `strapFit = 0.72`, `backingColor = #102832`, single-smoothstep `AnchorBeam.shader`); `RULES.md` §1.1–1.3 footers, §3/§7 notices, §4 3 px scroll tracks, pan clamping, `Ctrl+Left`/`Ctrl+Right` across all 9 apps. **Stations & System:** lower-third/centred dialogue (conversation camera held into shops), counters (`MerchantPanel`, `TradeStationKit`), Loot, Home Locker, Bunk Rest, Fabricator, Steady Hands & Armour benches (`BenchUiKit`), Lattice Jack sector grid, plus Pause, Settings (working Interface Scale, Larger Text, Adaptive HUD, Reduced Motion), Credits, Photo mode, and Knock-down card unified to the start-menu look (`System.uss`). **Interface audio:** 49 mastered WAVs (synthesised + 17 ElevenLabs hero cues) wired in `CityAudio.cs` (`Resources/Audio/Interface/`). **Retired sheets:** `UI/CityHUD.uss`, `UI/MerchantPanel.uss`, `UI/LatticeTerminal.uss`, `UI/LatticePack.uss`, and `Resources/LatticeShell.uss` deleted; active item artwork and combat/burn-zone defaults extracted to `UI/ItemIcons.uss` and `UI/CombatAndBase.uss`. URP post-processing (`PC_Renderer.asset`) intentionally kept OFF as a separate rendering pass. Verified on `final-w4c` (1,046/1,046 Edit Mode, 745/745 core interface native checks, A/B parity `-0.11` to `+0.33 ms` vs `batch-final-20261124`) and merged to `main` on 26 Nov 2026 (`art/ashfall_interface_20261124/evidence/final-w4/REVIEW.md`). |
| Rendering baseline | Forward+, 150 m / 4-cascade sun shadows, HDR grading, TAA on High, procedural sky v2, interior-mapped windows, terrain v2, combat FX, truck/tree LODs. Measure changes with `unity/tools/lookbook.py` and `profile_scene.py`; the player is GPU-bound on the reference machine. **Light limit** (found by the birch canopy pass, 1 Oct 2026): on the Linux OpenGL Core player URP draws at most 32 lights per camera (sun, fill and the 30 nearest local lights). Courtyard views see 68–85 lights, so lamps beyond about 26–36 m are culled. Carl left this to the agent on 19 Nov 2026 ("your discretion"). **Decision: a light-budget pass on OpenGL; no move to Vulkan now.** Reasons: the installed URP gives OpenGL Core 32 visible lights and other desktop APIs 256 (`UniversalRenderPipeline.maxVisibleAdditionalLights`), so Vulkan would lift the cap, but the Linux player ships OpenGL Core only (every shader variant, every native check and all evidence are on it, and the QA harness forces `-force-glcore`), the game is GPU-bound with hill and avenue views at 56–59 fps, and drawing up to 138 lights instead of 32 would cost frame time where there is none to spare. A budget pass (nearest lamps real, far lamps as emissive bulbs with cheap ground pools that hand over to the real light on approach, redundant lights merged) removes the pop-in and should recover frame time. It also fits Ward saving power. Done 19–20 Nov 2026 (row **Light budget** above): at most 28 local lights in view, 21–26 at every review camera at 20:30 (30–178 without the budget), demoted lamps as pools; it removes the cull by design but did **not** recover frame time (URP already shaded only 30 lights per camera): neutral at cam_hill, cam_avenue and cam_night_spawn_apron, about +1.0 ms at cam_night_avenue_west on the final build even with the pool cap (44.4 → 42.5 fps). Against the phase 1 build the whole of phase 2 is about 0.3 ms slower at the hill, avenue and gate views at 13:00 and 20:30 (inside the run spread; 60–63 fps at hill and avenue on both builds) and 0.9–1.6 ms slower at the two heavy night views (spawn apron 37.3 → 36.0 fps, avenue west 45.5 → 42.5 fps). Pop-in during fast turns is not judged. Revisit Vulkan only as a measured side-by-side experiment if the pass cannot hide the cull. **Texture memory** (1 Oct 2026, `art/texture_memory_20261001`): 434 scene textures compressed with no source downsampled and no reference changed: 414 glTF-embedded images to BC7 by the glTFast import add-on `GltfTextureCompression` (on by default, so every .glb import compresses), 20 non-power-of-two TextureImporter maps to BC7/BC5, scaled up to a power of two and streamed. Native at three views: non-streamed textures 4.0 → 1.6 GB, resident 4.7 → 2.2 GB, player VRAM 8.0 → 4.5 GB. glTF textures are not streamed and glTF meshes keep UV distribution metric 1 (open). Render-chunk meshes record UV distribution metrics since the paving pass. The PC texture streaming budget is 5,632 MB (raised from 4,096 by the paving pass, pending Carl); after compression the texture-memory pass recommends 3,584 MB (Carl decides). **Night facade tune** (1 Oct 2026, `art/night_facade_20261001`, `NightFacadePass`): the 34 caged wall lamps of the nine shops and Vanguard Hall are down-and-out cookie spots with dimmer bulbs and glowing globes, the two West Gate arch bulkheads retuned, shop windows on per-street *Ward Window Interior* materials (less room light, more blinds, a third lamp colour), Ward masonry normal scale 0.65, the orphaned Finery porch decals and the floating jib-hoist remnant (the 13:00 hill-bench shadow) retired; values in `facade-tune.json`, originals recorded for rollback. Not yet accepted by Carl. |

Read the relevant source records before replacing assets:
[character imports](docs/model-import.md),
[animation reference and user-supplied Meshy list](docs/animation-reference.md),
[Ring Gate](meshy/ring-gate-v1/README.md),
[mission terminal manifest](meshy/mission-terminal-v1/model/meshy-manifest.json),
[salvage](meshy/salvage-20260908/README.md),
[district/rejected shops](meshy/district-20260908/README.md),
[audio](unity/AUDIO.md).

## 4. Visual direction: contemporary fidelity on Tir

Keep the desert colony identity: sun-warmed mineral surfaces, salvaged industrial
metal, patched cloth, restrained cyan technology, an oasis tree, layered desert
terrain and a settlement with visible work and history. Early MMO city references
inform atmosphere and social readability. They do **not** prescribe 2001 rendering,
low polygon counts, muddy textures, primitive anatomy or crude animation.

Build visual storytelling from the lore: aquifer infrastructure, hydroponics,
food stalls, nanofabrication workshops, adapted industrial droids, caravan repairs
and defensive works are useful motifs. They should explain how Ward survives.
Art motifs do not imply working simulation systems. Place wear at joints, handles,
drainage paths and repair sites; avoid uniform grunge across every surface.

Use warm sandstone, varied weathered metals, restrained cloth accents, localized
vegetation and cool sky/shade. The old hex palette is reference, not a rule that
all materials must share one tint. Keep distinguishable stone, painted metal,
bare metal, rubber, fabric, soil, bark and skin under the same lighting.

Requirements for the visual target:

- **Architecture:** believable construction and human scale, coherent rooflines,
  doors, recesses, supports, trims and functional thresholds. Build depth where the
  player can see it. Repeated modules need meaningful structural/material variants.
- **Street composition:** intentional foreground/middle/background, readable
  landmarks, shade, working spaces and localized clutter. Preserve clear paths;
  density means purposeful activity and construction, not random prop counts.
- **Hero tree and terrain:** convincing roots, branching, canopy mass, bark scale,
  leaf clusters, ground transitions and layered geology. Judge silhouettes at
  distance and surfaces/foliage at player height, including motion.
- **Characters:** convincing anatomy, face/hair, fabric and armour construction,
  hands/feet, deformation and ground contact. Natural idle, turn and locomotion
  transitions are quality work; source static poses are not final animation.
  Supplied models are a starting point, not a fixed assignment: replace them when a better character serves the role
  (e.g. give Mira, Torr, Vex and Linn distinct faces, clothing and silhouettes instead of one armoured guard).
  Use Meshy (generation, texturing, remeshing, rigging, animation — pre-approved in §5) or other licensed sources,
  keep the gameplay roots, dialogue IDs, routes and save/data references, and keep the previous model recoverable.
- **Materials:** correct scale and UVs; distinct albedo, normals, roughness and
  metallic response; controlled dirt and edge wear. Keep shading readable in shade.
  Do not bake strong directional light or shiny highlights into base color.
- **Lighting:** a coherent sun/sky/exposure relationship, plausible bounce and
  shadow contact, local practical lights and reflections where justified.
  Atmosphere should establish distance without flattening all depth into beige.
- **Presentation:** stable antialiasing, clean contact/shadow edges, readable UI,
  spatial audio and responsive camera/movement. Inspect shimmering, ghosting,
  popping, clipping, sliding feet and animation stiffness in moving gameplay.

Author scale in metres; Unity ground plane is X/Z and +Y is up. Use the existing
1.8 m actor and controller clearance as measuring references. Typical human doors
should read around 2–2.4 m unless an industrial opening is intentionally larger.
Preserve existing layout and routes during asset replacements. Retire the old
hard-coded browser coordinate diagram as an editing authority; inspect the saved
scene. Layout or playable-area expansion is a separate design task.

Preserve accepted concept images and prompts. Save new targets as dated versions
and explicitly record what they supersede. Older low-fidelity frames cannot veto
improvements requested by the user. Use matched reference angles and close-ups;
a concept image or Meshy thumbnail is never evidence of the game's final render.

## 5. Meshy and asset production

**Meshy credit approval, 8 September 2026:** routine Meshy generation, texturing,
remeshing, rigging and exports needed for requested asset work are preapproved.
Proceed without asking again about those costs. Record task IDs, options, usage
and outcomes. This is not blanket approval for unrelated asset purchases.
Free/licensed external resources are allowed with provenance and appropriate
usage rights. Keep original work; do not ship extracted Funcom/Rockstar content,
copied logos, UI chrome, music or game models.

**Rodin preference (Carl, 27 November 2026):** prefer Rodin through fal for new
3D generation and rigging. Carl chose Rodin after the one-adult/one-child rig
comparison (`art/courtyard_residents_20261127/comparison`) and wants anything
previously generated with Meshy replaced with Rodin **in another round**. Keep
that wider replacement as a separate pass; preserve current assets, gameplay
identifiers and working animations until each replacement is reviewed. Meshy
credit approval above remains available for explicitly requested comparisons or
necessary supporting work; it is not the default generation route now.

Use Blender for authoring/cleanup/baking where appropriate, and Unity for assembly
and final verification. There is no Blender-only sourcing
rule. Use the live Blender MCP for Blender authoring and the working Unity MCP
for Editor operations. Inspect connection/instance state before mutations; report
an actual unavailable tool without treating it as a failure of unrelated tools.

For each replacement:

1. **Brief:** choose the accepted reference, real dimensions, closest player view,
   material regions, functional openings and placement. Include consistent
   front/side/back views when helpful. Distinguish source quality from runtime LOD.
2. **Generate/author:** retain detailed source geometry and full source textures.
   Do not default a hero building to a 3,500-triangle job or request low-poly art
   solely because the historical guide had a small scene budget.
3. **Inspect before installation:** compare the whole shape and pedestrian views.
   Check doors, roof thickness, railings, open apertures, fused parts, floaters,
   warped panels, holes, normals and baked text. Repair, split into modules,
   regenerate or reject failures. Extra texture resolution cannot repair geometry.
4. **Fit and shade:** normalize orientation, pivot and scale without changing
   proportions. Use uniform scale for whole buildings/characters; change geometry
   deliberately if a parcel needs another shape. Never stretch axes to fill an old
   bounding box. Give signs separately authored, readable lettering.
5. **Prepare runtime variants:** create materials, collider proxies, LODs and
   texture settings. Preserve originals and task records; no destructive remesh or
   source downsampling. Judge each reduced version against the detailed source.
6. **Audition in Unity:** inspect a saved prefab instance at its intended placement,
   in sun and shade, from orbit and first-person cameras, with a human scale marker.
   Check collision/access, animation and draw/texture cost before broad rollout.
7. **Integrate and verify:** replace only the intended visuals, preserve gameplay
   roots/data and rebuild derived render chunks. Capture native views and test the
   affected real-input route. Keep a recoverable previous version.

The rejected district shops are a recorded failure case: independent X/Y/Z scaling
stretched Field Supply's relative height about 2.6 times; low-detail source meshes
lost roof/facade structure; 2k maps became 1k atlas tiles. The later uniform-scale
fix did not repair those assets. Do not re-enable them on that fix alone. The
rejected Ring Gate remesh similarly lost console/platform detail. Preserve these
records so later work does not repeat the same optimization mistake.

## 6. Geometry, textures and rendering budgets

The **250k visible-triangle limit, 80-draw limit, fixed light count, blanket ban on
real-time GI, one-material-per-family rule and fixed 512/1k/2k texture ceilings are
retired**. They were prototype constraints, not universal measures of efficiency
or requirements for native Unity. Do not replace them with arbitrary giant budgets.

Allocate cost according to screen coverage, viewing distance, material needs and
measured CPU/GPU/memory limits. Spend detail on silhouettes and surfaces the player
can inspect. Use modular architecture, tiling materials, trim sheets and decals
where appropriate, plus dedicated hero materials when sharing would lose quality.
A single atlas for an entire district must not erase its facade detail.

- **Geometry:** retain a detailed near LOD and build lower LODs for distance.
  Inspect transitions, silhouettes, normals and shadows. Use instancing and spatial
  culling for repetitions; retain editable source objects behind render chunks.
- **Textures:** choose texel density from the closest intended view. 2k–4k sets
  are useful starting points for material regions, not guarantees or ceilings.
  Use higher resolution when justified; large facades often need tiling/trim detail
  instead of one stretched unique map. Verify mip selection, anisotropic filtering,
  compression and atlas padding in the native player. Record VRAM/resident texture
  use; use mip streaming when appropriate rather than discarding source detail.
- **Material import:** verify normal-map orientation, color spaces and packed-map
  channels. Convert roughness to smoothness where the Unity shader requires it.
  Confirm metallic masks do not turn stone, dust, rubber or cloth into metal.
- **UVs:** the normal Unity convention is UV0 (`Mesh.uv`) for material textures,
  with separate non-overlapping lightmap UVs in UV1 (`Mesh.uv2`) when needed.
  Check importer behavior and any custom shader assumptions. Do not follow the
  historical guide's reversed lightmap/tiling assignment.
- **Lighting:** use appropriate baked/mixed lighting, probes, local lights, shadows,
  ambient occlusion and reflections. Dynamic GI, volumetrics or ray tracing are
  options to evaluate if supported and beneficial, not required labels for quality.
  Do not use bloom, fog, grading or depth of field to conceal bad source assets.

The current **URP** implementation is the working baseline, not an untouchable
limit. Before a pipeline/API migration, compare the same representative scene,
assets and cameras and document the visual gain, Linux support, shader/material
conversion, performance and maintenance cost. Preserve the working scene during
that experiment. Do not assume HDRP or an upgrade automatically repairs art.

Unity's [2026 pipeline strategy](https://unity.com/topics/render-pipelines-strategy-for-2026)
prioritizes URP development and HDRP maintenance. Roadmap features are not proof of
availability in installed URP 17.6.0. Verify actual package/API support; HDRP's
Linux support uses Vulkan in Unity's
[feature comparison](https://docs.unity3d.com/6000.0/Documentation/Manual/render-pipelines-feature-comparison.html).

Technical references:
[LOD](https://docs.unity3d.com/6000.0/Documentation/Manual/LevelOfDetail.html),
[mipmap streaming](https://docs.unity3d.com/6000.0/Documentation/Manual/TextureStreaming.html),
[lightmap UVs](https://docs.unity3d.com/6000.0/Documentation/Manual/LightingGiUvs.html).
Consult documentation matching installed versions before implementing a feature.

## 7. Performance and visual acceptance

**Carl, 27 November 2026:** “60 frames can be relaxed its an rtx 3060 its old”.
Use a **steady 30 FPS as the working floor**, with 60 FPS a stretch target and
available headroom going toward visual detail, on the reference Linux
**RTX 3060 12 GB / i9-10850K** host at native **1920×1080 High**
(render scale 100 %, no frame generation). Judge smooth traversal, frame pacing
and the measured added cost of each art batch. This supersedes the previous
mandatory 60 FPS average; historical reports retain their original target.
Occasional spikes are reported, not an automatic failure on their own.
Record actual hardware/VRAM, driver, API, quality and render scale for each run.
A vague medium laptop is not a qualified platform. Establish additional named
hardware and quality profiles when that becomes a delivery task.
Optional high-quality screenshots must state their settings and cannot substitute
for the native gameplay target. Do not hide a lower render scale or frame generation.

Measure a warmed, representative standalone traversal with every current actor (the player, eight colonists you can
talk to, three walkers, the yard mechanic and three residents),
shadows, HUD and active effects, including shop/travel states. For new quality
qualification, use the recorded 30 FPS working floor and assess pacing; report duration,
p50/p95/p99/max, hitches, CPU/GPU time when available, memory and loading
separately. Judge cost with alternating before/after runs of the same walk (this
desktop drifts about ±1–1.5 ms between runs), once per batch of passes (below),
and state the change.
A pass that takes sustained play below the working floor, adds repeated hitches
during normal walking or has a substantial before/after cost needs a fix or an
explanation. Record existing baseline hitches separately. Keep uncapped timing samples separate
from VSync-limited play. Report unavailable counters as unavailable, never zero cost.
Distinguish visible geometry from submitted triangles across shadow/depth/color
passes; draw calls, batches and SetPass counts are different measurements.

Historical reports and QA scripts may still assert 250k triangles, 80 draws or a
58 FPS threshold. Those are previous test contracts, not current art constraints.
When updating qualification tooling for a new visual pass, replace obsolete
budget assertions with explicit recorded profiles and the current frame-time
criteria. Keep old evidence intact; do not remove measurements, hide failures or
weaken checks merely to claim success. This documentation revision does not change
those scripts or retrospectively qualify any build.

For every significant visual pass:

1. Capture a baseline of the current saved native build. Use `cam_hill`,
   `cam_avenue`, `cam_gate`, `cam_grid`, `cam_whompah`, `cam_hero` and relevant
   asset cameras; keep position, lens, exposure and resolution matched.
2. Add **player-height close-ups**, character face/full-body views and a moving
   walkthrough. Inspect sun/shade, thresholds, foliage, LOD changes and first-person
   proximity. Wide skyline screenshots alone cannot accept a building.
3. Compare reference, before and after. Score composition/silhouette, scale,
   material detail, lighting/depth, density/storytelling, character/animation,
   temporal stability and UI/readability from 0–5, with specific defects.
   A score of 4 means strong at the intended viewing distance with minor remaining
   issues; 5 means the chosen reference target is met in that view.
4. Aim for at least 4 in every applicable category at hero views and close range.
   Broken anatomy, warped architecture, soft focal textures, clipping and blocked
   traversal are rejection reasons regardless of the average score. Scores support
   review; they do not certify whole-game AAA or GTA6 parity.
5. Exercise affected verbs with real input, inspect runtime logs and record
   performance. An image improvement with a broken route or excessive frame time
   remains unfinished. Preserve the user's rejection/acceptance decisions.

**Batched verification (1 October 2026).** Per-pass builds, native lookbooks, A/B
profiles and city loops were taking most of the working time. When several passes
run, steps 1–5 apply to the batch, not to each pass:

- **Each pass:** authors and reviews with Blender renders and a few small editor
  captures, then installs into the saved scene. It verifies the scene with
  `-nographics` (installed, prefab links, no missing materials, chunk fingerprint,
  retired objects inactive). It validates placements against colliders, routes,
  doors and NPC points, and adds `cam_<pass>_*` review cameras at player height.
  It does not build the player or run native tests of its own.
- **Each batch:** one combined native test, made of a development build, a
  lookbook of every review camera at 13:00 and 20:30, alternating frame-time runs
  against the previous batch's build, the city loop and the range tutorial check.
- **Afterwards:** defects and costs go back to the owning pass for a fix round. If
  a batch is over budget, toggle pass roots to find which pass is responsible.

Iterate a focused family of changes to keep comparisons useful. Coupled fixes
(such as geometry, UVs and its texture bake) may be developed together when they
solve one documented problem. Do not let a rigid one-family rule block necessary
work or turn every small document edit into a full game test run.

## 8. Editing, architecture and verification

The game must remain ordinary editable Unity content: saved scenes, modular
prefabs, materials, animation assets, Inspector controls, serialized gameplay data,
Input Actions and UI Builder assets. No runtime script may reconstruct the whole
city to hide missing authoring. Scene assembly/import helpers are Editor-only;
one-time installers must not overwrite an already edited city.

Use [unity/EDITING.md](unity/EDITING.md) for the source-edit/rebuild workflow.
Show source renderers before editing, then explicitly rebuild render chunks.
Keep source transforms, collider proxies and prefab links. Do not edit disposable
chunk meshes directly or bypass the stale-source build guard. Use narrowly scoped
operations and preserve GUIDs; do not rewrite the entire scene for a visual fix.

At opened district edges, join ground to the actual nearby slabs and terrain rather
than leaving exposed cut faces or gaps. Remaining wall ends should read as damaged
masonry with grounded rubble; collision must follow the visible remaining mass.

Current implementation map:

- `PlayerMotor`, `FollowCamera`, `GameInput`, `ActorAnimation`, `AmbientWalker`:
  movement, camera, controls and actors.
- `GameSession`, `CityCatalog`, `NpcDefinition`, `ShopModel`: interactions, data,
  objectives and trading. Keep tuning and content serialized.
- `CityHud`, `UI/CityHUD.uxml`, `UI/CityHUD.uss`, `unity/DESIGN.md`: interface,
  bindings and shared visual rules. Keep UI labels editable and reserves inactive.
- `CityAudio`, `CityAtmosphere`, materials and scene objects: ambience and atmosphere.
- `AthenDebugBridge`, `NativeQa`, `unity/tools`: named cameras, state, captures,
  native profiling and real keyboard verification. No browser globals are required.

Use relevant existing Edit/Play Mode checks for logic changes and real-input
native checks for traversal, animation and UI changes. Build and launch the Linux
player after meaningful runtime/asset integration; verify the saved/reopened scene
and shipping materials/shaders, not just Editor Play mode. Release builds must
retain the development-bridge restrictions. Documentation-only edits need link,
content and diff review, not a game rebuild.

**Machine limits.** The reference machine has 32 GB of RAM and a 12 GB RTX 3060,
both shared with the user's desktop. Swap is zram, which itself uses RAM, followed
by a btrfs swapfile. Parallel Unity, Blender and player jobs crashed it three times
between 29 September and 1 October 2026: an NVIDIA out-of-memory error took the
desktop down, systemd-oomd killed the whole Claude app, and swap thrashing froze
the machine until it was reset. These rules apply to every session and tool:

- Run one Unity or native-player job at a time.
- Use `-nographics` for player builds and every Unity step that does not render.
  A graphics-mode build alone took about 9 GB of VRAM.
- Run Unity, Blender and the player each in its own memory-capped
  `systemd-run --user --scope` with a small swap allowance, so a runaway job is
  killed alone. A killed Unity can leave its import workers and Unity.DataStore
  behind, so stop the whole scope.
- Keep batch editor captures to about six cameras per run.
- Close the Unity Editor before native runs.
- Keep run state and scripts out of `/tmp`, which a reboot clears.
- Do not build or run GPU jobs while Carl is playing (the wrappers wait for his
  player); a `-nographics` build started while he plays gets killed.
- `pgrep -x Unity` never matches a running Editor (its process name is
  "Unity Main Thre"): find Unity by `/proc/*/exe` ending in `/Editor/Unity`.
- The `ward-watchdog` user unit is transient: after every reboot restart it with
  `systemd-run --user --unit=ward-watchdog --collect bash ~/.local/state/ward-programme/watchdog.sh`.

**Gameplay code facts that have caught agents out (23 Nov 2026).**

- Different items often share one icon (the quilted icon covers Padded Liner,
  Nanoweave Backing and Med Dressing; the metal icons 6–8 items each). The pack
  never splits one item id into two cells, so "unstacked duplicates" are
  different items.
- The T key is hard-coded in three places (rifle ammo cycling in
  `PlayerCombat.cs`, map centring, journal tracking) and is not in
  `Controls.inputactions` (a `CycleAmmo` action is referenced there but does not exist).
- An encounter with `respawnSeconds` 0 never comes back, and one only switched
  on by a primer step never spawns again after the primer.
- `AmbientWalker` slows walkers near stops and at night by slowing the walk clip,
  which reads as slow motion; check playback rate, not only route speed.
- The world map already has a Home place (`city:home`) once the container is leased.

Keep dated evidence under `unity/evidence/`, with the tested revision or working-tree
snapshot/build identity, references, settings, captures, logs and remaining defects.
Do not attribute old performance, route or image acceptance to a newly changed scene.
Keep credentials out of documentation, source and logs; use the configured local
secret mechanism. Retain asset/task provenance and distribution notices.

## 9. Production milestones from the current build

This is the working outline, not authorization to implement every phase at once.
Continue from the existing city instead of restarting historical phases 0–7.

| Milestone | Work and exit evidence |
| --- | --- |
| Quality baseline | Record the current native district, close-ups, moving route and performance; agree on versioned contemporary visual references and document the visible gaps. |
| Representative street | Bring one facade, its threshold/ground/props and lighting to the target together. Preserve source detail, correct proportions, readable materials and traversal; accept at player height before replicating the approach. |
| Hero landmarks | Improve the hill tree, gate, hall and skyline using the established material/detail standard. Preserve existing accepted Meshy gate/terminal work unless it is the subject of the pass. |
| Characters and life | Improve faces, hair, clothing, idle/turn/locomotion and purposeful ambient behavior without breaking current NPC roles/routes. Keep costs measured; density expands through explicit gameplay work. |
| District rollout | Extend accepted modules/material standards through the city; add lore-grounded working spaces and prop clusters. Recheck repetition, paths, first-person detail and performance. |
| Presentation and qualification | Finish light/shadow/reflection quality, temporal stability, audio mix and UI cohesion. Pass native route/verbs and frame-time criteria, with honest remaining art gaps. |
| Future gameplay slice | When requested, design one bounded survival/FPS/settlement loop from the lore, then prototype and qualify it before larger world/system expansion. |

Prioritize the weakest visible part of the actual gameplay frame. The current
[recovery screenshots](unity/evidence/district/20260908/recovery/native) still show
repetitive facades, broad empty paving, limited
tree/canopy structure and uneven close-up surface quality. These are starting
observations, not acceptance of those limitations as the game's style.
