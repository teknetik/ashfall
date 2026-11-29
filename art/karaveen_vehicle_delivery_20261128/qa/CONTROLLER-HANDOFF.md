# Yard Mule runtime handoff

Historical authoring handoff. The [delivered programme](../README.md) supersedes implementation/test-status statements below; yard-mule-r12 is integrated and installed. Vehicle pose/wear/upgrade use optional version 4 save data alongside durable mission flags.

The controller, visible seated driver and seven Edit Mode tests are authored. CPU compilation passes for all runtime, Editor and test sources. These are source checks; no child agent has launched Unity, a player or a GPU job. Native controller, clearance, animation and mission acceptance remain the root session's responsibility.

## Installer contract

`YardMuleVehicle` owns four authored `WheelBinding`s, FL/FR/RL/RR. Each has a physical `WheelCollider`, independent tyre `visual`, and optional `upright`, arm pivots, shock body/rod/foot and coil. Bind caches all rest offsets once. Populate serialized references before entering play. The root vehicle uses its dedicated layer so the driving camera can exclude its own colliders. Physics/telemetry rays still exclude individual self colliders explicitly.

The authored configuration is radius .42 m, suspension .20 m, mass 700 kg plus loaded freight, 6/3 m/s forward/reverse, 24° road-wheel steering and an electronic steering wheel with 65° hand travel per side. Steering grip targets should be children of the source steering-input transform, preserving their authored world position. Hand target rotations are used as wrist orientations; inspect actual hero palm orientation in the live seated capture and adjust these anchors if needed.

Assign `seatHip`, both hand/pedal targets, side exit anchors, camera focus, depot, entry interaction, `driverPose` and optional looping `motorAudio`. Driver pose may live on the vehicle with explicit player/rigRoot/animationRoot references. The actual hero bone chains must resolve (`driverPose.Ready`); entry refuses an incomplete skeleton. Enter/drive/exit disable and restore player motor, CharacterController, normal animations, combat, grip/arm correctors, footsteps and cargo pose controllers. Source textures and the player remain visible in the driving camera.

`YardMuleDriverPose.SetVehicleForPreview(vehicle, player)` and `PreviewPose(weight)` are authoring operations on bone transforms only. They never occupy the Mule, disable player components or move the player root. Place the hero at `SeatedRootPosition` before sampling the actual clips. Runtime samples `enterClip`, `seatedClip`, `exitClip` while maintaining late contact IK and finger curl. Root entry and exit transitions take .7 s.

## Save and interaction contract

Public APIs: `Current`, `Driven`, `IsOccupied`, `Parked`, `SpeedMps`, `DrivingPrompt`, `TryEnter`, `TryExit`, `TryGetSafeExit(out feet)`, `PlayerResumePosition`, `ResetToDepot`, `Capture`, `Restore`, `TryRepair(out reason)`, `TryUpgradeMotor(out reason)`, `Condition`, `MotorUpgraded`, `NativeSnapshot`.

`YardMuleState` version1 stores position, yaw, condition and motor upgrade. Occupancy is never persisted. Save the on-foot player at `PlayerResumePosition` when occupied. Restore validates finite coordinates and bounded district limits, projects onto support and rejects body-obstructed saved positions to the depot. Reset recovers carried cargo while preserving loaded/delivered mission state. No occupancy resumes after reset/restore. Exit requires a stopped vehicle and supported, capsule-clear standing space with no crate-roof dismounts.

Service costs commit via atomic `ShopModel.TryApply`: repair3 scrap coils, motor5 coils +20 credits once. Collision wear retains a usable limp torque at condition0; recovery is free. Input, torque and audio respect modal/photo state; the vehicle applies parking brakes when not actively drivable.

## Test scope

Seven `YardMuleVehicleTests` cover atomic insufficient-parts/credits failure, successful and repeat-safe service, moving/modal rejection, hostile save coordinates/version, supported and obstructed restore, supported side/rear exit selection, and actual two-bone contact/restoration on a synthetic full skeleton. They compile but must be run by root in the capped Unity test window. The synthetic rig does not certify actual hero mesh contact or animation appearance.

Native telemetry reports wheel contact normals/compression/rpm, actual downward underbody rays, self-filtered chassis overlap paths, floor height variation, body pose/speed and seated driver readiness/contact error. `check_karaveen_vehicle.py` remains a root-run harness. A successful source survey never establishes live clearance or route safety.
