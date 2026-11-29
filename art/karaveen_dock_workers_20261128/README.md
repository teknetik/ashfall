# Karaveen dock workers — source and Rodin rigs

28 November2026. Carl authorised two new goods-handling workers through fal Rodin, explicitly including Rodin rigging, for the Yard Mule loading/delivery slice. Root owns all scene, Unity, native and shared GPU operations. This agent owns only this art folder. No Kanban tool is exposed; any future card must use `board="Ashfall"`.

## Delivered state

Two distinct original character references,150,000-triangle High Pack/PBR originals, Rodin human rigs and four stock clips per worker are complete. The final derived runtime files have60,000-triangle near and8,000-triangle far meshes,52 Rodin joints and four normalized skin influences. All source originals and4K PBR maps remain intact. This folder preserves the asset-production handoff; root has since authored the workers into the saved Unity scene and owns native acceptance.

Current qualification, 28 November 2026: source skin, clip-binding and sampled DCC deformation checks pass as described below. The integrated programme's current focused mission/vehicle suite passes 26/26 in actual Unity XML. The earlier full 1,071-test result predates the contact gate and mission voices. R6 native build/qualification is in progress; neither this source asset pass nor those Editor tests establish a native loading-loop pass. The current programme status and installation decision belong to [vehicle delivery](../karaveen_vehicle_delivery_20261128/README.md). Native hand/crate contact, paths, lighting, audio and performance remain pending at this checkpoint.

Runtime files: [loader](runtime/loader/worker.glb), [runner](runtime/runner/worker.glb), [machine-readable import contract](worker-contract.json). Each runtime folder includes animation-only `idle.glb`, `idle_alt.glb`, `walk.glb` and `carry_run.glb`, plus a Blender collection library and checks. Raw complete rigs/clips remain under `rig/<worker>/v1`.

| Worker | Reference | Intended game height | Dress |
|---|---|---|---|
| Loader | [sheet](concept/loader_sheet_v1.png) / [prompt](concept/loader.prompt.txt) |1.83m | Broad adult man, dark skin, indigo repaired work jacket, rust shoulder reinforcement |
| Runner | [sheet](concept/runner_sheet_v1.png) / [prompt](concept/runner.prompt.txt) |1.71m | Wiry adult woman, olive-brown skin, ochre utility shirt, indigo repairs, compact tied hair |

Originals remain under `rodin/<worker>/v1`. The references use built-in imagegen; prompt text and deterministic input crop script are retained. No crate, tool or weapon is fused into either body. Runtime carries must use separate crate objects.

## Provider route and provenance

- Generation: `fal-ai/hyper3d/rodin/v2.5`, Gen-2.5-High,150K Triangle, PBR, High Pack, A/T pose, texture delight and provider preview. Public pricing:$0.40 plus$0.80 High Pack per source.
- Rigging: **`hyper3d/rigging`**, `bone_template=human`, `skinning_method=core`, `in_place=true`, GLB. Both actual outputs have52 joints including all finger chains. The original Rodin geometry/textures are preserved by that endpoint.
- Animations requested per rig: idle090, idle093, walking089, carry-run049. The freshly queried human catalog has113 clips and no suitable lifting/placing stock clip; carry-run is not a slow carrying walk. Use explicit crate-contact IK and pick/place staging over the walk clip for those actions.
- Conservative rig reservation:$0.40 per request because prior authenticated pricing differed from the public$0.20 page. Actual invoiced spend is not confirmed by these estimates. Current reserved total:$3.20. `fal_ledger.json` holds all task IDs/times/status; ambiguous POSTs are never retried automatically.

Current official API references: [generation](https://fal.ai/models/fal-ai/hyper3d/rodin/v2.5/api), [rigging](https://fal.ai/models/hyper3d/rigging/api), [generation pricing](https://fal.ai/models/fal-ai/hyper3d/rodin/v2.5), [rig pricing](https://fal.ai/models/hyper3d/rigging).

## Runtime contract and checks

The actual new Rodin rigs have52 joints: Hips; Spine/Spine1/Spine2; Neck/Head; Left/RightShoulder, Arm, ForeArm and Hand; three bones per finger; UpLeg/Leg/Foot/ToeBase. Raw names are preserved. The two armature objects have unique names `DockWorker_loader_Armature` and `DockWorker_runner_Armature`; animation-only roots match those names. All eight own-rig clip bind-pose checks pass. Walk089 has a1.0333-second source period and1.8452m stride; drive playback from actor speed rather than sliding feet.

`source/prepare_workers.py` ran through live Blender MCP5.2.2 LTS in a6G+1G exclusive scope with CPU4 previews. It keeps head/hand detail, raw Rodin bone names and four skin influences. The final GLBs were re-imported and sampled under all four own-rig clips:20 finite/plausible deformation states per actor passed, and actual walking/carry poses were rendered and inspected. No extreme arm/torso collapse was seen in these samples. Face/brow texture softness and some thin hair strands remain art limits; these are background workers, not a claim of cinematic face quality.

Near/far front, back, face, walk and carry views are under `review/`. Final low-LOD front views were inspected after clearing stale split normals and merging coincident vertices; this removed the initially detected black triangulation artifacts. The importer-generated80-triangle display Icosphere is excluded from all final meshes. Both raw150K originals remain untouched. Final [runtime weight checks](runtime/loader/runtime-check.json) and [runner check](runtime/runner/runtime-check.json) confirm max4 influences,52 joints and weight-sum error below1.4e-7.

The rigs are centered vertically. Root's prefab must use a uniformly scaled visual child AND the game-space local Y offset below, or derive the equivalent from bounds. Do not scale the offset a second time.

| Worker | Uniform visual scale | Visual local Y offset after scaling | Final height |
|---|---:|---:|---:|
| Loader |0.9638422207668356 |+0.9159564188296393m |1.83m |
| Runner |0.8982738962320829 |+0.8545936751008925m |1.71m |

These checks cover structure, finite deformation and sampled DCC appearance. They do not certify native hand/crate contact, collision/access, idle blend transitions, city lighting or performance. Root must judge the worker loading loop with its real crate/path in the Linux player.

No Unity asset, scene or runtime code was edited by this worker-source task. The source/rig/LOD task used a conservative$3.20 fal reservation; actual invoiced billing is not independently confirmed. The owned Blender process2963131 explicitly quit at20:36UTC, scope inactive/dead/Resultsuccess, both locks free. Wrapper143 during teardown is retained separately. Root was notified of release before any further heavy work. Hindsight recall failed because the shared memory account has insufficient credits; local records and verified provider schema were used.
