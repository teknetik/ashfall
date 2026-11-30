# Resident walking and parked-vehicle repair — 30 November 2026

Carl reported that most added residents slid without walking, and about eight collected against his parked Mule.

The saved layer had 17 of 29 added actors with idle aliases or inadequate leg motion in their walk slots. New in-place walks transfer the existing Sel gait onto each affected actor's own skin bind pose. Meshes, materials, original named NPC clips and skeleton lengths are unchanged. The copied rigs use explicit legacy animation updates and bounds covering their clips. All 29 reopened rigs show more than 0.52 m of motion in each foot across the sampled walk.

Pedestrians now filter the authored graph against current vehicle footprints. Where a vehicle covers the narrow graph but clear paving exists beside it, a small local visibility graph checks full capsule clearance and sampled floor support around the vehicle. Unsupported or obstructed detours are rejected. Current resident positions protect personal space independently of PhysX's previous fixed-step trigger positions. Stable yielding lets one of an opposing pair step clear rather than both repeatedly replanning. Supported local connectors are compared with the authored graph by actual route length, so a small parked vehicle does not send a passer around a city-sized graph loop. A worker's explicit return destination remains pending while blocked.

The population remains 50. The network assets, vehicle physics and original world records remain intact. `unity/audit_scene.py` checks the exact retained scene against the repair: only the added-resident hierarchy may change, and the only new scene component is the converted copied rig's legacy Animation. An accidentally saved temporary donor in the initial authoring attempt was identified by the record audit and removed by its exact file ID before any build. Initial evidence and failed test attempts remain retained.

## Validation and installed player

- Final focused regression: 60/60, clean Editor exit 0 (`residents-tests-20261130T020854`). Includes eight opposing passers after a vehicle parks, 20 Hz and 3 Hz stepping, supported/unsupported local detours, an available 66 m graph-loop regression, Mule, Hauler and cargo checks.
- Reopened animation and eight-person real-yard local connectors: passed with clean Editor exit 0 (`residents-verify-20261130T021300`), supported connector lengths 7.57–17.67 m.
- Proper full Linux build of source `506ad1629`: succeeded, zero errors / 123 warnings, clean Editor exit 0 (`residents-build-20261130T021500`). The complete player is now installed at `unity/AthenHill/Builds/batch-final-20261127` after full byte/mode/link checks of all 346 files (13,791,798,160 bytes).

Dedicated native acceptance passes **8/8**, clean child exit 0 and full runtime-log review (`native-traffic-final-20261130T022326`). All 29 show actual walking time, both moving feet and travel. All eight opposite-side residents reach their destinations around the parked Mule. Across 40 observed traffic snapshots, minimum personal distance is 0.65135 m, physical vehicle penetration is zero, and nobody travels more than 9.067 m from the Mule. The observed-frame scope is explicit; this is not a claim about every rendered frame.

The normal installed-path smoke passes **3/3**, clean exit 0 and runtime log (`native-installed-20261130T023028`): actual Continue, 50-person roster, five separately observed walking actors and ordinary Play. The installed package is byte-identical to the candidate that passed the complete 29-rig/eight-person case.

The native case uses all 29 ordinary saved residents for gait observations. A separate adversarial setup places eight of those existing residents once at supported authored nodes, then uses the ordinary shipping routine throughout. Its Mule parking pose is restored from a private save before launch. No user save, actor clock, collision gate, world prop or runtime vehicle pose is changed. Native output is private Mesa 640×360/internal 50%/mip 2/AA off; this is functional and animation evidence, not default-quality GPU performance certification.

## Source, evidence and recovery

- Editor operation: `unity/AthenHill/Assets/AthenHill/Editor/WardResidentRepair20261130.cs`.
- Runtime navigation: `ResidentRoutine.cs`, `ResidentNavigation.cs`; initial and live diagnostics remain development opt-in.
- Saved clips: `unity/AthenHill/Assets/AthenHill/Art/ResidentLocomotion20261130/`.
- Evidence: `unity/evidence/resident_repair/20261130/`. Initial 17-actor repair is `animation-repair-initial.json`; the final repeat does not regenerate those clips.
- Owned job state: `~/.local/state/ward-programme/resident-repair-20261130/`. The untouched pre-repair scene is `scene-before.unity`; prior Editor logs/XML and failed crowd traces remain in its jobs directory.
- Preserve the complete grip1 checkpoint at `~/.local/state/ward-programme/integration-20261129/recovery/r3-grip1-1838/player` and the full ground-r5 rollback at `~/.local/state/ward-programme/road-hauler-20261129/installed-ground-r5-before-hauler`.

Pip and workshop remain separate prototypes. The concurrent character-variety art folder is outside this repair and has not been imported into the game. No push or Day deployment.

The first native diagnostic passed all 29 gait observations but exposed excessive city-scale graph detours. It was stopped deliberately with exit 130 and no runtime issues; traffic completion was not claimed. The earlier incomplete build and the local-verifier report serialization failure are retained alongside their corrected runs.

The reused Mule runner initially appended its older unrelated loader empty-return soak after all seven resident body checks passed. That diagnostic was deliberately stopped, retained without a whole-case pass, and rerun with a dedicated resident-only adapter. No resident, contact, movement or collision assertion was removed; the separate loader gate remains incomplete. The dedicated frozen adapter is `~/.local/state/ward-programme/resident-repair-20261130/native-v3`, with all helper hashes recorded. Keep its reused physical-input/X11 helper dependencies, including the Mule full-v3 helpers, private software-display Xvfb and vehicle cleanup utility.

## Cleanup and final identity

`unity/evidence/resident_repair/20261130/ACCEPTANCE.json` records the final source, proper build, native and installed scopes. The normal player contains 346 files / 13,791,798,160 bytes, source `506ad16296b16a13681d44bd175d4902f36c1881`. After installed smoke, the exchanged old `Builds/LinuxDevelopment` was rehashed against the untouched prior normal manifest and complete grip1 checkpoint, then retired. This removes a redundant logical player copy; reflink sharing means no physical disk-space saving is claimed. Both required complete grip1 and ground-r5 rollbacks remain. Unique art, sources, raw logs, fixture saves, prior failures and qualification evidence are retained.

Shared-memory recall and the final retain attempt both failed for insufficient server credits. This committed record is authoritative; no memory update is claimed. No push or Day deployment.
