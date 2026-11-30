# Resident walking and parked-vehicle repair — 30 November 2026

Carl reported that most added residents slid without walking, and about eight collected against his parked Mule.

The saved layer had 17 of 29 added actors with idle aliases or inadequate leg motion in their walk slots. New in-place walks transfer the existing Sel gait onto each affected actor's own skin bind pose. Meshes, materials, original named NPC clips and skeleton lengths are unchanged. The copied rigs use explicit legacy animation updates and bounds covering their clips. All 29 reopened rigs show more than 0.52 m of motion in each foot across the sampled walk.

Pedestrians now filter the authored graph against current vehicle footprints. Where a vehicle covers the narrow graph but clear paving exists beside it, a small local visibility graph checks full capsule clearance and sampled floor support around the vehicle. Unsupported or obstructed detours are rejected. Current resident positions protect personal space independently of PhysX's previous fixed-step trigger positions. Stable yielding lets one of an opposing pair step clear rather than both repeatedly replanning. A worker's explicit return destination remains pending while blocked.

The population remains 50. The network assets, vehicle physics and original world records remain intact. `unity/audit_scene.py` checks the exact retained scene against the repair: only the added-resident hierarchy may change, and the only new scene component is the converted copied rig's legacy Animation. An accidentally saved temporary donor in the initial authoring attempt was identified by the record audit and removed by its exact file ID before any build. Initial evidence and failed test attempts remain retained.

## Validation and current boundary

- Final focused regression: 59/59, clean Editor exit 0 (`residents-tests-20261130T013208`). Includes eight opposing passers after a vehicle parks, 20 Hz and 3 Hz stepping, supported/unsupported local detours, Mule, Hauler and cargo checks.
- Reopened animation and eight-person real-yard layout: passed with clean Editor exit 0 (`residents-apply-20261130T013020`).
- Proper Linux build, native gait/traffic acceptance, normal-path exchange and installed smoke: pending at this source freeze.

The native case uses all 29 ordinary saved residents for gait observations. A separate adversarial setup places eight of those existing residents once at supported authored nodes, then uses the ordinary shipping routine throughout. Its Mule parking pose is restored from a private save before launch. No user save, actor clock, collision gate, world prop or runtime vehicle pose is changed. Native output is private Mesa 640×360/internal 50%/mip 2/AA off; this is functional and animation evidence, not default-quality GPU performance certification.

## Source, evidence and recovery

- Editor operation: `unity/AthenHill/Assets/AthenHill/Editor/WardResidentRepair20261130.cs`.
- Runtime navigation: `ResidentRoutine.cs`, `ResidentNavigation.cs`; initial and live diagnostics remain development opt-in.
- Saved clips: `unity/AthenHill/Assets/AthenHill/Art/ResidentLocomotion20261130/`.
- Evidence: `unity/evidence/resident_repair/20261130/`. Initial 17-actor repair is `animation-repair-initial.json`; the final repeat does not regenerate those clips.
- Owned job state: `~/.local/state/ward-programme/resident-repair-20261130/`. The untouched pre-repair scene is `scene-before.unity`; prior Editor logs/XML and failed crowd traces remain in its jobs directory.
- Preserve the complete grip1 checkpoint at `~/.local/state/ward-programme/integration-20261129/recovery/r3-grip1-1838/player` and the full ground-r5 rollback at `~/.local/state/ward-programme/road-hauler-20261129/installed-ground-r5-before-hauler`.

Pip and workshop remain separate prototypes. The concurrent character-variety art folder is outside this repair and has not been imported into the game. No push or Day deployment.
