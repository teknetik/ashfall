# Ten Ward characters for main integration

The five civilians and five city guards requested by Carl are complete as staged art. The current main integration owner controls all Unity, scene, build and native operations. This pass has made only CPU handoff checks since its private Blender session closed before 01:03 UTC.

## Frozen delivery

The import inputs are recorded in integration-freeze.json, with sizes and SHA-256 hashes. The full delivery-manifest.json covers source originals, concepts, provider replies, runtime derivatives and evidence. The import contract is character-contract.json. No existing Assets, scene, gameplay runtime or Builds path was edited by this art pass. No additional heavy application is queued.

Civilian keys are water_tender, seed_sorter, market_baker, pump_fitter and cloth_dyer. Guard keys are gate_veteran, market_watch, freight_watch, cistern_watch and lane_patrol. The guards have a shared indigo, slate and ochre identity, individual faces and armour cuts, and empty hands.

Each character has the following import files relative to this folder.

- runtime/KEY/rigged_fixed.glb contains the final two-LOD skinned model.
- runtime/KEY/anim_only/idle.glb contains own-rig human_000090.
- runtime/KEY/anim_only/rest.glb contains own-rig human_000093.
- runtime/KEY/anim_only/walk.glb contains own-rig human_000089.

The model contract follows the existing WardNpcInstall pipeline. The armature is Armature, the meshes are char1 and char1_lod1, and the 52 joint names include the existing Ward spine/neck aliases. Near/far meshes have 50K/7K triangles and four normalized influences. Derived textures are 2K colour and 1K data maps. Detailed 150K bodies, 4K textures, provider rigs and source clips remain intact in each character's source folder.

The contract records target height and reference uniform scale. Determine final standing scale and sole offsets from the imported animation poses through the existing importer. CourtyardResidents20261127 demonstrates extending WardNpcInstall.Import and BuildPrefabs to import walking, derive a fitted walk with WardWalkerInstall.DeriveWalk, compute StrideSpeed, assign ActorAnimation.walk/run and register all animation clips. WardNpcInstall.BuildPrefabs initially assigns the idle to walk/run, so the walking extension is necessary before adding these to the crowd. Validate actual two-foot motion in the normal resident routine after assignment.

The intended crowd change gives ten existing ambient slots these new appearances while retaining the current population target and existing resident identities and routes. Final assignment belongs to main integration. Preserve the installed pedestrian navigation and parked-vehicle repairs when replacing visuals.

## Finger defects and evidence

The seed sorter and water tender's original derived models had isolated fingertip vertices incorrectly bound to Hips. Final runtime/seed_sorter/rigged_fixed.glb corrects five vertices. Final runtime/water_tender/rigged_fixed.glb corrects eighteen vertices. Neighbouring finger skin weights replace the faulty weights. Independent finger animation and all finger bones are retained.

These final GLBs pass structural and normalized four-influence checks. Their final software previews were inspected in idle and walking poses and show the spikes removed. The final files differ from before-finger-fix.glb, which preserves the faulty geometry/weights for evidence. Their source.blend files and earlier Blender previews predate the final CPU correction. After rebuilding those two models, run fix_fingers.py, then the runtime and software checks. Use the final GLBs for import.

Every raw rig has 52 joints and all three requested clips. All ten final runtime files pass check_runtime.py. All clip paths and rest translations pass the existing clips.py binding checks. Fifteen CPU skin samples per character cover idle, alternate idle and walk, totalling 150 poses. Actual software standing and walking lineups were inspected. Per-character runtime-check.json and software-pose-check.json hold the reports.

Final corrected previews are review/characters.jpg, review/walking.jpg and review/finger-correction.jpg. Earlier two-character Blender previews containing spikes are retained as historical evidence. The final corrected two-character files have CPU previews only. CPU rendering and bounded sampled checks leave Unity import, in-game materials, sole alignment, locomotion, culling, sun/shade presentation and native performance acceptance pending. Some generated face/hair softness remains visible at close range.

## Provenance and preservation

All thirty paid provider jobs completed. The ledger conservatively reserves $17.50 for ten reference images, ten Rodin 2.5 High Pack generations and ten Rodin human rig/animation requests. Invoiced billing is unverified. Each character folder retains prompt/options, original reference, provider results and request records. fal_ledger.json holds resumable task IDs. No additional paid generation is needed for this handoff.

Preserve the full art folder, including editable intermediates, original sources, rejected hand-weight evidence, manifests and final derivatives during cleanup. Main may commit this staged folder with its integration. This pass will leave the frozen model and clip files unchanged pending main review.

No Kanban tool is exposed in this chat. Any follow-up card must use board="Ashfall". Shared Hindsight recall was unavailable for insufficient memory-account credit.
