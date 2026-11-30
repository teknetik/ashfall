# First companion rescue

## Playable rescue verified on Dawn, 30 November 2026

The private R4 Linux player passed all 38 focused tests. In a fresh rescue with the first Mule freight job paid, Pip called near the bent reel in the Outer Berms. The player answered, fitted the contact brush, picked up Pip and secured the tray in the bed. The stock Mule made all eight stops each way and crossed West Gate with Pip as its only cargo, 22 kg. The player parked at Second Shift Robot Repair and stepped out. [Build and mesh identity](private-player-r4.json) · [Drive, pickup and parking](native-044648942214617/report.json).

The successful shop continuation used a byte-identical copy of the autosave the game wrote at that stop. The player walked from the East Gate to the parked Mule, lifted Pip out, lowered it onto the stand and recovered the twin-marked spindle at the Tool Exchange. The spindle was consumed, the repaired left knee straightened and Pip accepted the player's reply to its link request. On the subsequent walk Pip moved 9.34 m east, alternated its knees and finished 1.16 m from the player. A second real Continue restored Pip 1.16 m beside the player at the East Gate with an empty Mule bed. The shop run passed 43/43 checks and both Linux player logs were clean. [Shop and companion results](native-061139049549943/report.json) · [Walking screenshot](native-061139049549943/run/05-pip-walking-in-ward.png) · [Gameplay measurements](verified-rescue.json).

The native coverage spans linked sessions. The first whole case ended at a walking waypoint inside a parked truck after the drive. An earlier shop continuation detected a genuine slipped contact from too far away. The successful placement used the authored 0.70 m actor-to-stand distance. The test renderer used private Mesa settings and muted audio. The first call was observed through the radio and mission state.

## Earlier checks

Local source branch `codex/berms-first-companion` starts at `87c34fd33`. The encounter is assembled in the AthenHill scene on Dawn.

- The [source compile](source-compile.txt) covers the runtime, Editor and test assemblies.
- All three [mission receipt tests](mission-receipts.txt) ran against the production progression classes. They cover meeting Pip on an older save, completing the freight and field repairs in either order, and resuming at each durable mission receipt.
- Five [Lattice assertions](lattice-check.txt) use the project’s compiled Lattice model with the discovery and cost loaded from the new catalog entry. They cover consent, occupancy, installation, enablement and Continue.
- The [shin linkage check](linkage-check.json) verifies the eight mounting pieces against all sixteen specified end planes in the finished Unity export.
- The [installed GLB check](model-check.json) measures the exported assemblies, embedded finishes, articulated parents and sole clearance across nine steps of the first stand.
- The [serialized prefab check](serialized-check.json) resolves the rescue's component references, reciprocal scene binding to the primary freight mission, shop and field seats, spatial call and Lattice capacity requirement.
- [Placement samples](placement-samples.txt) use the terrain triangles assigned to the current scene’s Berms MeshCollider and the scene’s directly authored box colliders. Pip’s pickup and the donor reel sit within 6 mm of the Berms surface. This source check covers the sampled route and excludes geometry inside nested prefabs. Driving the route and reaching the handoff prompts require native verification.

The design record and art source are in [Pip and Second Shift Robot Repair](../../../../art/pip_recovery_20261129/README.md). Project memory was unavailable due to its credit balance. This session had no Ashfall Kanban tool.

Blender 5.2.2 LTS produced the model and review stills on Dawn. The native gameplay and Unity EditMode runs are pending an agreed shared-machine slot. Heavy jobs are held.

At 18:03 London time on 29 November, Ward integration had tentatively reserved 19:15–19:45 for the focused tests and isolated Linux build. The native player needs a separate booking. [The playtest](../../../tools/check_pip_rescue.py) starts with the first freight delivery already paid and all of Pip’s tasks available from their normal starting state. It checks that the bed is empty outbound, contains only Pip at 22 kg throughout the return drive, and is empty after unloading. It also requires the repaired knee to straighten, both knees to bend in turn as Pip accompanies the player, and the companion link to survive Continue. Native results are pending.

The [scrap-heap art check](scrap-pass.json) identifies the revised Blender/GLB pair and verifies the 14 joint transforms, nine fold-to-stand poses, 16 shin-mount end planes and three packed PBR maps. The earlier model-check, linkage preview and art fingerprints above describe the pre-weathering export. The new renders show the revised GLB after reimport into Blender.

The first [focused Unity run](tests-195435939168633.xml) passed 35 of 36 tests. The full-scene Pip wiring test took 284.43 seconds and exceeded NUnit’s 180-second deadline. The Editor exited with code 2. The model fingerprint matched the published scrap-heap GLB. A rerun of the same assertions has a 600-second deadline for the full-scene test.

The [second focused Unity run](tests-200514794362952.xml) passed all 36 tests in 53.89 seconds. The private Editor exited 0 and closed at 20:07:51 UTC. Both runs used the same published model and the same assertions. The [rerun build input](model-tests-200514794362952.sha256) records the original Unity GUID’s model and importer metadata.

The [private Linux build](linux-build.json) succeeded in 201 seconds with zero errors and 461 warnings. The Editor exited 0 and its scope closed at 20:12:47 UTC. The [player identity](private-player.json) records the level, runtime assembly, packaged Resources files, imported model source and a confirmed Pip lookup in the built resource manager. The whole-rescue native playtest has its own Dawn booking.

### First native rescue attempt and revised parking bay

The [first player run](native-205157475748377/report.json) loaded the paid freight save and recorded Pip’s distress-call flag near the checkpoint. The test player ran with private sound muted. Walking straight towards the sound stopped at (−76.63, −6.35). The [player-window capture](native-205157475748377/run/error-state.png) shows the player beside the boulder, the road barrier on the right and Pip’s weak-signal marker beyond them. The [console](native-205157475748377/console.log) records the approach timeout and a clean runtime exception check. Pickup, transport and repair were still ahead.

The [scene survey](route-r2.json) includes the checkpoint boulder's prefab collider and the concrete barrier on the original driving line. It also identified a 0.209 m overlap between the old shop staging volume and the parked market truck. Moving the Mule’s lay-by 1.50 m gives it 1.279 m of separation. The revised playtest walks in along the road, drives west of the barrier and uses the market aisle on foot. The static survey sampled both driving directions and 636 tyre positions. The native run is needed to check steering, handoffs and the companion gait.

The R2 [first test run](tests-211746640171995.xml) passed 36/36, including the new parking regression. Its Editor [faulted while polling HID devices on shutdown](r2-first-editor-exit.json) and exited 255. The [focused rerun](tests-213505159835178.xml) passed 36/36 in 32.71 seconds and exited 0 with a private device namespace. The [corrected Linux player](private-player-r2.json) then built in 164.96 seconds with zero errors and 350 warnings using the regular serial development build. The packed scene contains the corrected bay position.

The [second native run](native-214316397326834/report.json) reached Pip using the new road from West Gate. The [player window](native-214316397326834/run/error-state.png) and [walking observations](native-214316397326834/walk-observations.jsonl) record the actual “Answer the maintenance walker” prompt. Both knees reported 56.00° with the folded state active. The pose writes a 124° rotation about the hinge, whose Unity Euler X component resolves to 56°. R3 measures the angle of the shin around the hinge axis. The 124° folded pose and the acceptance checks for pickup, repair and walking are unchanged.

The [first R3 focused run](tests-215335825891265.xml) identified an EditMode dispatch error in the new knee test. Calling the same real rig initializer directly in the test fixed it. The [corrected run](tests-215854775915287.xml) passed all 37 checks in 32.34 seconds with a clean Editor exit. The first build preflight compiled the sources, then stopped before starting Unity when available RAM fell below the 20 GiB build threshold.

### Native field repair on the R2 player

In the [functional playtest](native-223513637231778/report.json), Pip called near the depot road before contact. Pressing E at the [walker](native-223513637231778/run/01-pip-at-the-bend.png) started the rescue. The player walked to the donor reel, unclipped its spare contact brush, returned to Pip and fitted it. The pack lost the brush and the stabilised receipt persisted. The [sampled player positions and prompts](native-223513637231778/walk-observations.jsonl) cover the approach. The third-person camera obscures Pip behind the hero in the encounter still.

This private R2 run records the original folded-angle assertion as failed. It can continue at the two folded-pose observations only when the folded state is active and both raw angles match the previously observed 56° within 0.02°. The later hand-contact, cargo, driving, repair and companion checks retain their original criteria. The source fix for the angle measurement passed 37 focused tests. Its native build has a separate booking.

The player returned through West Gate on foot. The [shop window](native-223513637231778/run/error-state.png) shows the call prompt. The driver continued towards its chosen approach point at (−52.78, −2.61), overshot and stopped at (−51.67, −3.31). It timed out before pressing E. The run finished with 14 of 16 checks passing and a clean runtime exception check. The Mule was still empty at Freight. The native scope closed at 22:51 UTC. [Earned field-repair save](native-223513637231778/earned-saves/01-stable.json) · [Final player report](native-223513637231778/report.json).

A [post-run scan of every player log](native-223513637231778/all-player-logs.json) found no runtime errors in the single launch. For the next shop approach, the driver targets (−53.05, −2.51). Frame 455 records the player standing still on the public side, 0.036 m from that point, with the call prompt visible. The 0.15 m positioning tolerance still puts the entire approach within the 1.05 m tray handoff range.

On the corrected knee source, the stock compiler processed 291 runtime, 251 Editor and 108 test source files. All 12 outputs were recorded and the complete input manifests matched before and after compilation. The subsequent Unity build window reached 20,936,932 KiB available across 739 samples. It expired at 23:20:56 UTC before the required 20 GiB was available. The R2 player therefore remains the tested binary.

### First native drive to collect Pip

The [earned-save continuation](native-232730206136585/report.json) resumed at Pip with the field repair complete. The player walked to Second Shift, stopped on the public side of its stand, called the empty Mule and entered the cab with E. [The dispatch save](native-232730206136585/earned-saves/dispatch-receipt.json) places the Mule in its new lay-by.

The driver reached and stopped at six targets on the outbound road. All 221 [road samples](native-232730206136585/pip-road.json) recorded four grounded wheels, no body overlaps, zero bed mass and Pip at the field seat. The minimum measured underbody clearance was 0.368 m. On the turn past the barrier the seventh target required a 69.24° heading correction, beyond the 65° limit. The driver stopped before collecting Pip. Both the original folded-angle reading and this steering failure remain in the 26/28 result. The [complete player-log scan](native-232730206136585/all-player-logs.json) found no errors in the sole launch.

The [revised depot bend](drive-bend-survey.json) passes the protected field-fabricator cart on its south side. On the return trip the steering inputs follow the rear wheels’ observed outbound path. The prior course reproduced the turn failure in eight steering simulations. The revised course cleared the body and its wider clearance allowance through 36 modeled round trips, including the final shop stops. Across 44,288 positions, 177,152 tyre positions had supporting ground. The actual player still has to collect Pip, deliver it, repair the knee and walk alongside it.

### Private Linux build for the full rescue

At 00:42 UTC on 30 November, Unity finished building the private player with the corrected knee-angle measurement. The Editor exited cleanly and the build report recorded zero errors and 150 warnings. The package check found the updated runtime, the revised shop bay and the weathered Pip resource. The full rescue on this build is queued behind the resident repair on Dawn. [Build and player fingerprints](private-player-r3.json) · [37 focused tests](tests-215854775915287.xml).

### First strict run with Pip in the bed

In the R3 player, the call triggered before contact. Both damaged knees measured 124°. The player answered Pip, replaced its burnt brush, walked back to Second Shift and called the empty Mule. All eight outbound stops passed. The two verified hand contacts lifted Pip and latched the tray into the rear socket. The bed held 22 kg with all three freight crates delivered and zero aboard. [Live test](native-023645422404051/report.json) · [Loaded Mule screenshot](native-023645422404051/run/02-pip-in-the-mule.png) · [Earned pickup save and contact receipt](native-023645422404051/earned-saves/loaded-field-receipt.json).

The loaded Mule rounded the depot bend and made six of eight return stops. Near x = −67 it stalled while climbing towards West Gate. The 40-second progress check ended the run at 84/85. All 739 empty and 482 loaded road samples had four grounded tyres and zero body overlaps. Minimum clearance was 0.369 m empty and 0.449 m loaded. The single player log was clean. The shop handoff, spindle, gait and Continue still need live verification. [Road trace](native-023645422404051/pip-road.json) · [All player logs](native-023645422404051/all-player-logs.json).

The saved approach rises by roughly 0.23 m per horizontal metre over part of the climb. The unupgraded Mule produced insufficient progress from the stop at its foot. A proposed driving test moves the parking marks to level ground and holds reverse through the climb. It uses the existing road, stock motor and saved wheel track. Its steering and longitudinal-force model passed 48 variants. [Ramp diagnosis and scope](loaded-ramp-review.json).

### Loaded return from the field save

Continue restored the folded Pip as the only cargo. The first two parking stops passed. At the third bend marker the Mule stopped 0.417 m away and the heading reached 69.89°, beyond the 65° limit. The case ended at 17/18 before the ramp. All 273 samples showed four tyres grounded and zero overlaps. Minimum clearance was 0.449 m. [Native report](native-034423797037173/report.json) · [Player log review](native-034423797037173/all-player-logs.json).

Three revised parking marks follow the centres recorded in both loaded drives. Each measured track enters all three 0.4 m circles. The largest heading error on approach is 13.46° on the recorded lines and 31.86° across the offset checks. These measurements cover the approaches. Stopping on the new marks and completing the climb still require a live drive. [Track and clearance replay](loaded-centres-review.json).

### Loaded Mule climb and West Gate road repair

The stock Mule made all six stops on the approach with only Pip aboard. It reached 3.005 m/s, slowed on the climb, and rolled back from x = −61.542. All 456 samples showed four grounded tyres, zero body overlaps and at least 0.448 m of clearance. The 40-second progress check ended the run at 25/26. The run-up prediction did not hold in the player. [Native report](native-040350561079420/report.json) · [Actual wheel and speed trace](native-040350561079420/pip-road.json) · [Full log review](native-040350561079420/all-player-logs.json).

A local revision to the existing gravel mesh reduces the peak longitudinal grade on the recorded tyre paths from 23.65% to 11.77%. Both directions and lateral offsets were sampled across 5,789 swept poses. The gate-side objects retain their support. These are measurements of the proposed road, pending a new private build and drive. [Road revision](gate-grade-review.json).

The grade repair passed 38/38 focused tests, including raycasts against the imported terrain collider. Unity built the R4 private Linux player in 181.43 seconds, with zero errors and 350 warnings. Both Editor jobs exited cleanly. The built scene references the revised 7,398-vertex terrain mesh. [Focused tests](tests-043555863648114.xml) · [Built package and mesh identity](private-player-r4.json).

### R4 rescue drive from the first call to Second Shift

A fresh run began with the freight job paid and no rescue flags. The call, replacement brush, eight outward stops and both hand contacts passed. The bed held only Pip at 22 kg. All eight loaded return stops passed, including the repaired West Gate approach. The stock Mule stopped in the shop bay at 0.00058 m/s. Every one of the 727 empty and 491 loaded physics samples had four grounded tyres and zero overlaps. Lowest clearance was 0.428 m empty and 0.426 m loaded. Safe cab exit passed. [Full native report](native-044648942214617/report.json) · [Pickup contact and save receipt](native-044648942214617/earned-saves/loaded-field-receipt.json) · [Parked cargo and exit receipt](native-044648942214617/earned-saves/parked-with-pip-receipt.json).

The first unexpected failure was on foot. The generated corner lay inside the stationary Karaveen truck. The player found the lift prompt during the approach but did not complete the unload in this run. Result 92/93, one clean player log. The separate shop continuation uses the game’s own parking autosave and the normal city wake. [Walking clearance survey](shop-foot-clearance.json) · [Log review](native-044648942214617/all-player-logs.json).

The first shop continuation used the actual parked save. Continue woke the player at East Gate and restored the Mule and its cargo at Second Shift. The player walked the city route, lifted Pip out with both hands, and carried the tray to the stand. From 0.982 m away the hands missed by 0.090 and 0.123 m. The game detected the slip and restored the tray to the bed. Tests ended at 22/24, with one clean log. The authored placement pose and the observed arm errors give a 0.700 m approach for the next playtest. [Physical unload and first placement](native-055212315941177/report.json) · [Stand reach geometry](shop-stand-reach.json).
