# Combined Ward delivery, 30 November 2026

Carl authorized integrating the recent work into the normal Linux game, retaining
the resident repairs, committing, building, testing and removing verified redundant
files. Work is local to Dawn; no push or Day deployment is included.

The integration starts from `b47db9ddd9bec2d5cbb01d3d77662e9a41d6f9c3`.
The prior normal player and source were copied and verified before shared writes.
The existing resident walking clips, supported vehicle detours, stable yielding,
50-person roster, city layers and both drivable vehicles remain the baseline.

Included additions:

- Pip R4: field maintenance, physical transport and repair, voluntary companion
  link, animated walking and durable Continue state. The weathered robot and the
  localized collidable West Gate gravel grade are included.
- The Mule winding workshop: salvageable stator, graded winding at Brann's bench,
  first fitting and better-winding refits, journal and Slate guidance, saved torque
  quality. The Hauler retains its existing service behavior.
- Ten finished civilian/guard appearances replace existing adult resident slots.
  Population, identities and routes stay fixed. Each imported appearance has its
  own rig, idle/rest/walk clips and 50,000/7,000-triangle LODs. Old arm-pose
  components bound to a replaced template's bones retire with that template.

Source handoffs are frozen outside the checkout in
`~/.local/state/ward-programme/first-robot/handoff-main-b47db9ddd-r4-v1`
and `~/.local/state/ward-programme/mule-workshop/integration-handoff-20261130`.
The exact Pip patch is applied first, then the workshop's **after-Pip** patch.
Both mission registrations and both sets of vehicle/save fields are retained.
People import inputs are bound by `art/ward_people_20261130/integration-freeze.json`.

`unity/evidence/combined_delivery/20261130` contains the new integration results.
Historical private qualification is retained under the original programme evidence;
it does not certify this combined player. The fresh full EditMode suite passes 1,127/1,127, with no skips and Editor exit 0.
The first two runs retain the original catalogue-count and icon-canvas failures.
The new stator has a native 164px illustration; the older 22 illustrations keep
their 192px checks. Both original sell-rule checks and all icon uniqueness checks
remain. The proper build and normal-path installation are complete; the extended
functional cases and reviewed cleanup are being finalized below.

The Editor job wrapper holds both shared locks inside one recognized capped scope,
stops for a user player, restores Unity's incidental settings and retains failed
attempts. Native checks use a private Mesa display. They establish the recorded
functional scope, not default-quality GPU performance.

The proper combined build of `33719de9c` succeeded with zero errors and Editor exit
0. Its complete 346-file package (13,949,357,714 bytes) was exchanged into
`unity/AthenHill/Builds/batch-final-20261127` at 09:51 UTC. All entries, modes and
links were checked before and after; the previous resident player remains in the
verified recovery checkpoint. The exchanged `LinuxDevelopment` was retired after final acceptance.

The new candidate resident case passes 9/9 with clean exit/logs. All 29 gaits were
observed; eight opposing residents all passed the parked Mule, across 48 observed
traffic snapshots, with minimum separation 0.6415 m and zero vehicle penetration.
The installed smoke passes 6/6, verifying live NPC walking, independent vehicle IDs,
Pip's measured 124-degree folded knees and the winding journal. All ten appearances
are visible in the actual frame set; two clear installed freight-watch retakes
supplement the original occluded camera. These are bounded functional/visual
checks. The extended functional results and cleanup record follow below.

The installed Hauler regression passes 29/29 with clean exit and logs. All six
tyres remained supported in 77 observed samples, with minimum underbody clearance
0.43584 m and no body overlaps. This covers the surveyed eight-metre departure and
return, rather than a new full-route or continuous-roundtrip certificate.

The first combined Pip run completed the field call/brush, both measured folded
knees, all eight empty stops, physical pickup and placement, all eight loaded
return stops over the revised gravel, and the safe animated cab exit. Its 1,206
road samples have four grounded tyres and no body overlaps. The original result
remains **92/93, failed**: the software input adapter did not reach the final rear
socket foot mark before unloading. Its full closed Player.log is clean. A distinct
continuation uses the unmodified game-produced parking autosave, witnessed at
frame 1869, and real Continue followed by the ordinary city walk. The first
continuation preparation caught a receipt pointing to the earlier field exit and
stopped before launching a player; the next immutable revision binds the actual
shop exit. Precise walking looks down with the ordinary follow camera, without
changing physics, movement speed, landing tolerances or hand-contact predicates.
The installed shop continuation now passes **43/43**, clean exit, both closed
Player.logs clean. Physical unload and low stand placement, spindle retrieval and
repair, voluntary link, alternating knee gait, and the second real Continue all
pass. The hero walks 9.385 m east and Pip advances 10.509 m east; observed signed
knee differences range from -29.36 to +34.13 degrees. The continued save restores
the repaired linked companion beside the ordinary East Gate wake, with empty bed.
These linked runs cover every rescue stage; they do not replace the retained
92/93 failure with an uninterrupted whole-case pass.

The first installed workshop case reached the real winding jig and completed two
loading actions. The 70 ms mouse press for the loose spool was not observed; this
case remains failed with clean closed logs. A separate adapter uses the bench's
existing keyboard controls and waits for observed frames at each key edge.
That adapter passed spool loading and winding, then exposed its old tool-tag
lookup: `tool:solder` names a role, while the selectable object is `tools.iron`.
The frozen correction resolves the one real part at the action's reported tool
position and reaches it through Tab/Space. All original action, grade and cost
checks remain. The installed workshop now passes **57/57**, clean exit and both
closed logs clean: recovered stator, actual Fine winding (score 0.96189, zero
faults), 20-credit fitting, consumed supplies, +20% saved motor, repeated-post
no-charge behavior and real Continue. The accepted freight save remains empty
until the separate manual pickup/drive case.
That installed manual case passes **40/40**, clean exit and closed log. A real
physical pickup and bed placement secure one 18 kg provision crate. Five distinct
full-throttle samples show 150 N·m at each of the four grounded WheelColliders;
the loaded Mule advances 2.42654 m. The final brake sample reaches 0.00660 m/s
with all drive torques zero. Minimum observed loaded underbody clearance is
0.47505 m, with no body overlaps. The fitted save is earned by the preceding
57/57 case; no composed loaded-cargo fixture is used for this acceptance.

`unity/evidence/combined_delivery/20261130/FINAL-ACCEPTANCE.json` binds all positive
installed certificates and the explicitly scoped 92/93 transport evidence. All
required functional stages are complete. The earlier software-input failures
remain as failures, with their original reports and logs. Shipping graphics
defaults and the historical performance/worker-return limits are unchanged.

Cleanup completed at 11:48 UTC. All 346 installed entries were byte/mode/link
verified again after deletion. Three superseded players, two generated private
Unity Libraries and their generated Logs directories were retired; the small
import-worker logs were archived first. Retired apparent size is 108,754,854,754
bytes, while the measured physical free-space increase is 51,818,463,232 bytes
(**48.3 GiB**); reflink sharing explains the difference. Only the combined player
remains under the main Builds directory. The prior resident, grip1, full ground-r5
and Pip R3 recoveries remain protected outside it. Both private source worktrees
retain their original branch/HEAD and all 27/21 dirty status paths. Editable art,
provider originals, raw logs, failed cases and earned saves remain.

Final certificates: `unity/evidence/combined_delivery/20261130/FINAL-ACCEPTANCE.json`.
Exact deletions and retained package identities: `cleanup-result.json` and the
`retired-*-package.json` records alongside it. No Kanban connector was available;
no card was created. No remote push or Day deployment was performed.
Full raw UI hierarchy dumps remain local, unchanged, rather than repeating the
entire interface in Git for every capture. `raw-ui-layout-manifest.json` records
each path, byte count and SHA-256. Reports, gameplay traces, saved-game receipts
and the qualification/cleanup certificates are versioned.
