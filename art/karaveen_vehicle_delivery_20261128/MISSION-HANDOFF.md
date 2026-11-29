# Cargo mission / worker runtime handoff

Historical authoring handoff. The [delivered programme](README.md) supersedes implementation/test-status statements below; yard-mule-r12 is integrated and installed. Vehicle pose/wear/upgrade use optional version 4 save data alongside durable mission flags.

Owner: subagent `cargo_mission`, 28 November 2026. No Unity/Blender/native player, scene mutation, shared Save/Journal/Player edit or GPU job was performed. Hindsight recall failed for insufficient credits. No Kanban tool is exposed; any later card must explicitly use `board="Ashfall"`.

## New code

Under `unity/AthenHill/Assets/AthenHill/Scripts/KaraveenVehicles/`:

- `KaraveenCargoProgress`: three-crate, once-only-reward state machine backed by ordinary `GameSession.Flags`. A new save schema is unnecessary for mission progress.
- `KaraveenCargoMission`: physical pick → seat → drive → lift → receive flow, journal builder, recovery/cancellation, and native snapshot.
- `CargoCrateInteractable`: separate world crate, normal E interaction, noncolliding on the vehicle/in hand.
- `CargoCarryPose`: two-bone wrist contact and optional calibrated palm orientation after animation.
- `CargoPlayerAnimation`: phased full-body pickup/place clip playback, contact-time parenting, physical lift/lower, upper-body carry overlay and recoverable transient state.
- `CargoCarrySocket`: follows owner position and visual heading without inheriting skeleton scale.
- `CargoWorkerLoop`: actual reach/lift/carry/lower/release shuttle, using a separate crate and authored foot route; no prop teleport/reset is hidden in the cycle.
- `YardMuleService`: separate repair, torque-motor upgrade and recovery E hotspots. Costs/persistence live inside the root-owned vehicle controller.

`Tests/Editor/KaraveenCargoTests.cs` contains nine tests for receipt/save idempotence, partial cargo restore/failed pay retry, cancellation isolation, malformed indices/receipts, physical cargo/modal/destination guards, vehicle-following/recovery, two-bone reach/bone lengths, timed pickup/contact/cancel and modal-safe once-only release.

## Root integration required

1. Implement `YardMuleVehicle` with public `IsOccupied`, `SpeedMps`, `Parked`, `Condition`, `MotorUpgraded`, `TryRepair(out string)`, `TryUpgradeMotor(out string)` and `ResetToDepot()` as agreed. Mission and service reference these APIs.
2. Author `KaraveenCargoMission` references: session, vehicle/vehicleRoot/vehicleBody, dispatch/loadingPoint/receiver/cancelPost, receiverBay, three crates and source/cargo/receiver slots. Crate roots are their bases; default grip points are local `(±.27,.26,0)`. Cargo root meshes should be centred at Y .24, size approximately `.50,.48,.45`.
3. Create the player's carry socket under an unscaled owner, with `CargoCarrySocket.owner=player.transform`, heading=player.visual, suggested offset `(0,.88,.46)` (validate against actual hero contacts). Set `CargoCarryPose.rigRoot` to the actual hero rig, not the first-person arms; assign it to the mission. The component auto-binds raw hero/Rodin `LeftArm/LeftForeArm/LeftHand` etc. Set its bodyFrame to player.visual and gripsFollowActorFacing=true; explicit grip rotations require authored calibration.
4. Gate vehicle entry while `mission.CarryingCrate`; feed `mission.LoadedMassKg` into vehicle mass. Call `mission.RecoverRun()` before resetting the Mule. It retains loaded/delivered/paid state and safely returns any hand-held crate to its durable source/socket.
5. Add the narrow journal hook: cache the mission in `QuestJournal.Bind`; add nonnull `BuildJournalMission()` during `Rebuild`; prefer its active `MissionId` in automatic tracking. Mission acceptance also calls `Track`. No extra HUD window is needed.
6. Include `mission.NativeSnapshot()` in the debug snapshot. It exposes counts/receipt/carried index/objective, vehicle bay/parked state, every crate position/state, station positions/prompts, per-slot approach positions and animation {clip,phase,progress,contacts,hand errors}. Include worker snapshots for actual wrist contact/phase/placement review. `HandlingCargo` gates further interactions; `CarryingCrate` gates entry/hotbar. Wait until HandlingCargo=false between handoffs.
7. During the sole Editor integration pass call `KaraveenCargoAnimationAuthor.BuildAll(player,mission,"Assets/.../CargoAnimations")`. It creates/wires five new real skeletal clips: pickup_low, carry_box, place_low, load_bed, unload_bed. The helper samples the current hero idle/current skin bones at30fps, adds actual hips/knee crouch and wrist contact, saves .anim assets and resamples them to validate low pickup/place bends and carry leg isolation. It restores all source transforms in finally and records measurements in motion-authoring.json. Delivered native snapshot must report authoredClips=true.
8. Driver authoring API is `BuildDriverClips(player,driver.animationRoot,directory,driver.PreviewPose)` returning enter,seated,exit order. Caller first SetVehicleForPreview, temporarily places player near driver.SeatedRootPosition and restores that root afterward. Helper restores sampled rig locals. Wire the returned clips to driver.enterClip/seatedClip/exitClip; route_qa owns driver runtime and contact validation.

Mission ID `karaveen:mule:first_run`; flags prefix `karaveen:mule:first:`. Dispatch accepts one job; all three crates delivered pay30 credits once. Failed payment remains claimable at the receiver. Cancelling an unpaid run returns all three crates and removes only that run's flags; paid state cannot be cancelled or paid again. Pickup in hand is transient: it resumes at the last durable source/vehicle slot after reload. Loaded and delivered flags persist through the existing city flags save path.

Root route recommendation is X80, dispatchZ12 → FreightZ48, along the straight corridor. Root owns concrete route/marker/world positioning and clearance removals. Receiver priority is lower than cargo while empty-handed, preventing the receiving post from stealing E from a loaded crate. Vehicle loading/unloading requires unoccupied and <=.35m/s.

## Worker scene contract

Use separate ambient work surfaces/static trailers or a static Mule setpiece, rather than the player's driveable freight sockets. Each worker has an authored route of grounded feet points, sourceSeat and destinationSeat, a carrySocket and a separate noninteractable crate. Stock source crate BASE .60–.70m with worker feet about .45m away keeps grips reachable; a trailer-bed target can be at BASE1.14m. Native wrist errors should be reviewed, not hidden by changing arm lengths. Root/Blender must validate real poses on the fresh worker rigs.

The loop shuttles the same crate in both directions after pauses, demonstrating loading and unloading without a hidden teleport. It is handling ambience, not an economic stock simulation. ActorAnimation should use the worker's own root-motion-stripped walk089 and its measured1.786m/s stride; root speed .75m/s scales playback accordingly. Rodin rig centering/scale offsets are supplied by `dock_workers`; raw joint names remain intact.

For explicit crate `leftGrip/rightGrip` transforms, rotations are treated as authored wrist frames. Leave both null to use bone-derived palm-inward/fingers-down orientation. Solver signature:

`CargoCarryPose.SolveTwoBone(Transform upper, Transform lower, Transform end, Vector3 target, Vector3 pole, float weight=1, Quaternion? endRotation=null)`

Target/pole are world points; endRotation is a world quaternion. Returns actual endpoint error. It does not stretch bones.

## Validation status

Full normal `python3 unity/tools/compile_check.py` now passes against the real YardMuleVehicle and YardMuleDriverPose: runtime280, Editor239, tests104 source files. This includes the new animation author and all nine cargo tests. No Unity Edit Mode tests or native animation sampling have been executed by this agent. Root owns those heavy checks. Earlier `mission-compile/` logs used a temporary agreed API stub OUTSIDE Assets and are superseded by the full compile; the stub must never be copied into Assets or shipped.
