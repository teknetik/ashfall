# Courtyard households — 27 November 2026

Carl accepted household-r3 after the successful rebooted installed check: “nice, good job” (27 November 2026). The subsequent sand/growth/litter request is a separate pass.

Adds two balconies, nine static window/rail/line textiles, twenty-five household
props and four Rodin residents to the accepted south residential block. Two adults
and two children have distinct meshes and their own animations. The grower walks
between plants; the children walk separate loops and pause for jumping play.
The terrace, four-metre streets, both connections and real sample room retain
their tested dimensions. Upper floors remain closed massing.

Source/provenance/recovery:
`art/ward_residential_dressing_20261127/README.md` and
`art/courtyard_residents_20261127/README.md`. The wider replacement of existing
Meshy assets is explicitly a later round. The new four use Rodin generation and
rigging through fal; no comparison Meshy models are installed.

## Identity

Dawn, `codex/ward-residential-greybox`, working tree based on
`29539c3edde2531f903a53822dea12da501db4ff`. No commit, push or deployment.
Existing uncommitted interface/bench work is retained. Final candidate **household-r3** was built, natively reviewed and qualified,
then installed at `unity/AthenHill/Builds/batch-final-20261127` by same-filesystem
directory renames. The previous installed art-v5 player remains outside Builds
under the programme's `installed-before-households-20261127` folder. Packaged
file SHA-256 hashes and inode-preservation proof are in `build/installed-build.json`.
**Installed-path smoke passes 29/29 after Dawn's reboot**, using the original
private 3,072 MB test streaming budget. The earlier GPU allocation failure and
common OpenGL startup crashes in both builds remain documented in
`installed-startup-notes.md`; the reboot cleared the observed failure, with no
binary, asset, graphics-API or shipping-preset change. The exact root cause is
unproven. Installed normal-HUD courtyard and overview captures were reviewed.
`build/installed-smoke-identity.json` links the successful run to the promoted
package and records binary hashes and unchanged packaged-file inodes.
Runtime DLL matches the copied art-v5 baseline exactly:
`b4849d7ca715cb03828b906fd203440b026aa5fdedb5f0f86b20f172432b6920`.
Changes are saved scene/assets and Editor authoring helpers, with no new runtime
logic, dialogue, quests or save fields.

## Checks

- Runtime, Editor and test source compilation passes (269 / 229 / 102 sources).
  This asset pass uses focused Blender, saved-scene and native checks. The
  earlier unpopulated block's 1,051 Edit Mode test result is historical evidence.
- Reopened scene: four distinct two-LOD residents, intended idle heights, 52
  joints each, valid weights, all animation paths bound; 147 dressing clearance
  samples and the original block's 868 route/ground samples pass. Maximum room
  threshold offset remains 0.025 m. Renderer material order matches the revised
  architecture source and submesh counts, including closed teal balcony doors.
- Blender: both combined architecture/dressing LOD gates pass with zero errors;
  all eight resident LOD gates pass. Render sheets and close-ups were inspected.
  Construction-joint warnings and the architecture connectivity-check limit are
  retained in the raw audits. Original full models and 4K face maps are retained;
  runtime colour is 2K with 1K normal/ORM, BC7 in Unity.
- Boy reduction regression: source has 42,411 fully protected triangles.
  The builder now rejects the old impossible 36K target before export; 65K passes
  the budget-only check. The installed boy remains 65K / 7K. Failed geometry and
  Carl's screenshot are retained in the resident source record.
- Native `household-r1` passed 83/83 movement/animation checks. Close-up review
  then caught see-through balcony doors from a stale material array and sky
  strips where whole stone courses were removed around openings. The revised
  source cuts courses at exact sill/lintel heights and refreshes renderer
  material arrays in both scene and prefab. R1 is superseded for presentation.
- R2 native: 83/83 passed, including walking under the balcony, first/third-person
  room entry, jumping, modal input blocking, all four resident animations and
  child walk/play changes. Sampled walking skin-foot height relative to the route root stays below 14 mm
  (the route roots are placed 14 mm above the ground datum).
  Day/night review confirmed opaque doors and closed window-course gaps, then
  caught the two hairline rear-wing corner joints addressed in R3.
- Final R3 courtyard suite: 83/83 passed; both connections: 29/29 passed.
  Twelve day/night captures and an 18-second motion recording were inspected.
- The first city/range regression completed its nine range assertions, four city
  conversations and exact trading deltas, then its legacy Shift+Tab search could
  not focus Stats after resizing Inventory to 720p. The failed report and full
  child-console output are retained. A bounded previous-build probe passed 6/6
  using the supported Ctrl+Right app shortcut. The scoped city driver now uses
  that same real-keyboard route; every original trading, layout, Stats, movement
  and travel assertion remains. The cause of the original focus stall is not
  established; no UI/gameplay change was made to bypass it.
- The complete city/range rerun passes 10/10, including the four conversations,
  exact trading deltas, keyboard Stats at 720p, movement/mouse look after closing
  the window, shop porch/door routes and Lattice linking. Original assertions
  remain in the reused city suite.
- Three alternating baseline/candidate camera pairs pass 8/8 each. Both warmed
  existing-city walk runs pass 51/51; both warmed residential runs pass 45/45.
  Profiling is separate from video capture. No managed runtime exceptions were reported in those qualifying runs.

## Performance result

The warmed residential street loop averages **87.9 -> 81.3 FPS**, over about
41 seconds per run. Median frame time is **10.03 -> 11.79 ms**, p95
**19.93 -> 19.99 ms**, p99 **23.74 -> 23.89 ms**, maximum **41.78 -> 32.57 ms**.
The inhabited candidate records zero frames over 33 ms in this run. This is a
measured addition of household detail and four residents, with a modest cost;
it does not establish performance for a fully populated city.

The matched existing-city walk averages **58.5 -> 59.3 FPS**; median
**14.40 -> 13.84 ms**, p95 **40.06 -> 42.27 ms**, p99 **65.74 -> 66.57 ms**.
The long-frame spikes remain, and the city-wide 60 FPS target is still unmet.

Across three camera pairs, mean median-frame cost is **+0.090 to +0.733 ms**.
Wide hill/avenue views remain below 60 FPS in both builds; see the complete
camera table and p95/p99/max data in `performance-summary.json`. Average FPS
varies more than the medians in this shared-desktop environment.

Qualification telemetry peaks at **11,858 MiB driver-wide VRAM**, including the
desktop; minimum available host RAM is **9,829 MiB**. The two telemetry CSVs cover
the initial qualification attempt and the resumed qualification. Earlier
look-development/diagnostic runs and builds are outside that telemetry span.


## Native measurement conditions

RTX 3060 12GB, OpenGL Core, 1920x1080 High, render scale 100%, mip limit 0,
uncapped, private QA HOME/config/saves on display :5. Desktop shares the GPU.
All qualifying runs apply the existing development-only 3,072 MB streaming budget
and then stop the probe's periodic diagnostics before timing. This is a matched
A/B under that residency override, not unrestricted default-budget High approval.
Shipping graphics defaults remain unchanged. GPU time is unavailable in the
OpenGL recorder; zero GPU cost must not be inferred.

The copied baseline is the accepted *unpopulated art-v5 residential block*,
so the warmed residential route now has an actual before/after comparison.
Three alternating baseline/candidate camera pairs cover hill, avenue and gate
at 13:00 and 20:30. Round two also warms and records the existing-city street
walk. The residential route is warmed and sampled separately from video capture.
Driver-wide VRAM includes the desktop and is not player-only residency.

## Budget

Fal ledger conservatively books **$12.70 of the approved $15**. The authenticated
rig pricing API differs from the public page, so each rig request reserves
$0.40. Actual invoiced spend is unavailable with this inference key's billing
permissions. Meshy reported 22 credits for the explicitly requested adult/child
comparison only. Provider IDs, prompts, originals and hashes are retained.

## Recovery and limits

Rollback residents, household dressing, then the base if needed. Geometry backups
and material-path recovery are scoped to this block. Rollback was authored but
has not been exercised on the live scene. Original source GLBs remain intact.
The prior installed player is retained outside Builds on promotion.

No furnished homes, access to upper floors, resident conversations, leases or
runtime cloth simulation. The world-map survey still depicts the earlier city
boundary. This delivers one inhabited block, not the complete few-thousand-person
city. Whole-city 60 FPS and the wider visual target remain unestablished.
