# Vehicles and companion port: notes, deviations and open issues

Area: Karaveen vehicles (Yard Mule, Road Hauler), the cargo missions on them, and Pip. Owner files:
`unreal/Ashfall/Source/Ashfall/Vehicles/`, `Source/Ashfall/Companion/`, `Source/Ashfall/Tests/AshfallVehiclesTests.cpp`,
`Tests/AshfallCompanionTests.cpp`, importer step `Content/Python/ashfall/import_vehicles.py` (step `vehicles`, registered
in `run_pass.py`), exporters `port/tools/vehicles/export_vehicles.py` and `export_pip.py`, `port/export/vehicles/`,
`Tools/qa/check_vehicles.py`, `Tools/qa/check_pip.py`, `Content/Ashfall/Data/Json/Pip/lines.json` (copied by the step).
Staging: `~/.local/state/ward-programme/unreal-slice/vehicles/staging/` (mirrors Source; `last-green/` = last compiling
copy, not integrated). C++ reaches Source **only** through `~/.local/state/ward-programme/unreal-slice/ue_integrate.sh
vehicles` (rule from 06:00, 2 Dec): it takes the job lock, copies staging in, builds editor and game, keeps or restores.
The staged `Game/AshfallSessionCore.*` carry only additive hook edits on top of the 05:04 green file.

## State / next steps

**3 Dec 2026, 01:45.**

In the tree: integrated green (`Ashfall.Vehicles+Ashfall.Companion` **70/70** in `veh15-tests`; `veh3pass` imported vehicles, 15 posts,
and Pip meshes).

Latest check results:
- `check_vehicles.py` (**`veh15b`**, `unreal/evidence/slice/20261201/game-run/veh15b/`): **44/44 PASS** (`rc=0`, 0 AshfallVehicle warnings).
  Full depot driving/braking/charge/H-cell fit, Road Hauler power bay, 3-crate load, full 147.2 m Growers route with real keys
  (`minWheels: 4/4` on 1,950 samples, `minClearance: 0.464 m`, zero body overlaps), step out at Growers, unloading all 3 crates from
  the Mule bed to the receiving pallet, and 60-credit payout (`Hold a Line` unlocked) all pass.
- `check_pip.py` (**`pip2`**, `unreal/evidence/slice/20261201/game-run/pip2/`): **16/16 PASS**. Inspected
  `pip_meet.png` and `pip_docked.png`: Pip's weathered robot meshes are visibly rendered standing beside the player and
  folded/docked on the Mule (note: docked Pip sits slightly high behind the driver's shoulder).
- Side-by-side sheets regenerated at `unreal/evidence/port/20261202/vehicles/` (`mule.png`, `mule_seated.png`, `hauler.png`,
  `hauler_bay.png`, `crate_carried.png`, `growers_arrival.png`, `pip.png`).

Fixes landed in this pass:
1. `AAshfallVehicleDirector::GripsOf` now orients left/right crate grips around the crate toward the player's approach vector
   so pickups and bed loads succeed from any bearing.
2. `CancelMotion` in `AAshfallVehicleDirector::BeginPlay` now always clears `ApproachPath`, resets `MotionCrate`, restores
   `MOVE_Walking`, and re-seats crates even after `FAshfallCargoMotion::Abort()` clears `bBusy`.
3. `AAshfallVehicle::UpdateDriverPose` keeps the seated driver pinned to `SeatTarget` with `MOVE_None` so physics steps and
   teleports cannot drift the player out of cab interaction range over the 147 m drive.
4. `AAshfallVehicleDirector::BeginMotion` adds `AAshfallPerson` actors to `FStanceTraces::Params` so passing residents beside
   the Mule do not block cargo bypass paths at Growers.

Next steps (deferred to Wave 4 / polish):
1. Check `pip_docked.png` socket height on the Mule bed and adjust if needed.
2. Re-run `check_vehicles.py` and `check_pip.py` on the `port4` cooked package.

Ported since the last report: Growers route as data (`growers_route.json`) with the follower and tests; cargo approach
walk, colonist clips and two-hand IK (`AshfallBodyPose` → `UAshfallPeopleAnimInstance::BodyOverride`); Mule wishbone
and shock animation; Hauler power bay; Pip live helper client (off by default, refused under athen-qa, never launches
the helper, never logs the token).

## Decisions

- **Vehicle physics: own raycast suspension on one simulated box chassis, not ChaosVehicles.** In 5.9 preview 2
  `ChaosVehiclesPlugin` and `ChaosModularVehicle` are Experimental (`IsExperimentalVersion: true`,
  `EnabledByDefault: false`); Chaos wheeled vehicles need a skeletal mesh with wheel bones, a physics asset and a wheel
  anim graph, while the Unity vehicles are hierarchies of rigid parts that scene.json already exports as meshes. Unity
  drove them through WheelColliders; each wheel here keeps the WheelCollider's radius, suspension distance, spring,
  damper and target position (sprung weight + spring about the target + damper), motor/brake torque become forces at
  the contact (torque / radius, brake limited to stopping), grip is capped by extremumValue x stiffness x load, plus
  Unity's anti-roll per axle and its 1.15 x speed-cap force. No plugin added. Forces are applied per frame (no
  substepping); Unity used FixedUpdate at 50 Hz.
- The actor origin is the chassis box centre (the largest exported body collider: Mule "Chassis collision", Hauler
  "Chassis solid envelope"); every local in the actor is relative to the Unity vehicle origin (`ChassisCentre` offset).
- Entering does not possess a pawn: the character is attached to the seat with movement and collision off, the view
  target becomes the vehicle's camera (yaw/pitch from the character's view angles), driving reads keys from the
  PlayerController. E (the character's interact on the vehicle) enters and steps out.
- Vehicle and Pip state are save sections `yardMule`, `vehicles`, `pip` (Unity field names, v4 unchanged); mission
  progress stays story flags.

## Deviations (known, to revisit)

1. Cargo handling: the approach walk (C# CargoHandlingApproach: 16 bearings x 6 reaches, supported floor, a six-node
   walk round the vehicle) drives the character by `AddMovementInput` with an 8 s timeout (ContactFailed). The colonist
   clips (pickup_low, unload_bed, place_low, load_bed, carry_box at .65) and the two-hand IK go through
   `AshfallBodyPose` into `UAshfallPeopleAnimInstance::BodyOverride`. Contact is measured from the solved hand error
   (C# SampleVersion gate). The clips are exported from Unity's colonist (`build_characters.py`) and need the
   `characters` pass to import them; without them the clip weight is 0 and only the hand IK applies.
2. Pip's tray is seated on the bed / shop stand directly on E (Unity: an assisted lift with the cargo clips).
3. Driver pose: enter_vehicle, then sit_drive, with both hands on the steering wheel targets rotated by the steer.
   Pedal/foot IK is not ported (feet follow the clip).
4. Mule suspension (C# AnimateMechanism): the lower and upper wishbones aim at hub -5 cm / +23 cm, and the shock body,
   rod, coil and foot follow `rise * .24/.31`. Rise is measured from the target rest extension, not from the authored
   wheel position, and the coil turns without the axial scale. Hauler power bay (RoadHaulerMechanisms service hinge):
   post "E · Inspect/Close Road Hauler power bay"; it opens only when the Hauler is parked, empty and the clearance box
   is clear, and the service lamp is lit at night once it is open. The Hauler's rigid links and half shafts are not
   animated.
5. Pip live helper (C# PipBrainClient, `Companion/AshfallPipBrainClient`): **off by default**. It is enabled only with
   `-athen-pip-live` and is refused whenever the command line contains `athen-qa`. It reads `bridge.json` and accepts
   only `http://127.0.0.1:18094` with a non-empty token. It POSTs /decide (Bearer token, 8 s timeout, answers of at most
   4000 bytes, id/action/facts only) and never logs the token. Unlike Unity, the port **never launches** the helper
   process (`systemd-run`); it only talks to one that Carl started. Only "Any ideas?" asks it (Unity also asked on the
   35 s observation timer; that timer is not ported). Any failure falls back to the offline hint.
6. Pip's threats and pulse go through `AAshfallPip::Threats` / `Pulse` hooks (combat area); without them he never fights.
7. check_vehicles drives the full 147.25 m Growers route with real keys (`growers_route.json`: 7 waypoints and 12 local
   repair colliders, exported from Unity). The route follower (`FAshfallRouteFollower`, Unity drive_to) is tested
   offline on a kinematic bicycle model.

## Unity tests (translated / untranslated)

| Unity file | Tests | Translated | Not translated (why) |
| --- | --- | --- | --- |
| KaraveenCargoTests | 17 | 17 (+3 route/approach: Growers route, follower, bypass) | |
| YardMuleVehicleTests | 16 (+cases) | 13 | RecoveredPartsGoFromTheAuthoredCoilJig (needs the bench job prefab, benches area), CabEntryLeavesTheInteractorRegistry (Unity registry; here radius 0 while cargo blocks, covered by the actor), EntryShowsTheRealDriver / SeatedPoseReaches... (renderer modes, IK) |
| RoadHaulerVehicleTests | 7 | 5 | the two OnEnable/OnDisable registry tests (actor iteration in `FindById` keeps the duplicate rule) |
| PipCompanionTests | 10 (+cases) | 9 (+3 live helper: off/QA, endpoint/token, wire format) | CommandRaySkipsOurBodies (physics ray: runs in the game) |
| PipRecoveryTests | 3 | 3 | |
| PipSceneTests | 3 (+cases) | 2 partial (knee/cycle maths) + lattice link | scene-load test and the gait sole-plant measurement (needs the imported joints; check_pip covers the fold) |
| BermsJourneyTests | 17 | 8 (charge, recharge, workshop, dispatch, legacy Pip) | the rest are combat, bench and equipment-order tests of other areas |

## Hooks needed from other areas (call sites)

- **Animation instance (added by this area, additive):** `UAshfallPeopleAnimInstance::BodyOverride`
  (`FAshfallBodyOverride`: clip, time, weight over the locomotion; two-hand IK in component space) and
  `GetHandError(i)` / `GetHandSample()`. Callers go through `Vehicles/AshfallBodyPose` (`Apply`, `Clear`,
  `HandErrors`): from `AAshfallVehicleDirector::UpdateBodyPose` (cargo approach/pickup/carry/place) and
  `AAshfallVehicle::UpdateDriverPose` (seat); `Clear` in `AAshfallVehicle::FinishExit` and when a motion ends.
- **Player** (`AAshfallCharacter`): ideally a seat API (`SetSeated(USceneComponent* Seat)`) instead of the vehicle
  disabling movement/collision directly (`AAshfallVehicle::TryEnter`/`FinishExit`), and a handling block flag instead
  of `DisableMovement` in `AAshfallVehicleDirector::StartMotionNow`.
- **Interface**: captions from `AAshfallPip::OnCaption(speaker, text, seconds)`; dispatch lines are radio captions
  already; the radial menu draws `AAshfallPip::RadialNames()` and calls `AAshfallPip::CommitCommand(selection, guardPoint,
  enemy)`; posts and crates are ordinary `IAshfallInteractable`s.
- **Combat**: fill `AAshfallPip::Threats` (visible droids) and `Pulse` (EMP + damage); `WardenRescue` flags are read
  directly (`journey:warden_rescue:rifle`, `:wave2_started`, `:wave2`).
