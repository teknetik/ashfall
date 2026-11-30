# Ward civilian and city guard variety

Carl requested five ordinary people and five city guards on 30 November 2026 after reviewing Rodin character costs.

## Delivery

Ten distinct adult characters are staged in this folder. Each has a preserved 150K source model with 4K PBR textures, a Rodin human rig with 52 joints, two standing idles and a walk made for that rig. Derived runtime files have 50K near and 7K far meshes, four skin influences and smaller texture copies. Each model uses uniform scaling to its recorded height.

The civilians vary age, stature, body shape and work clothing. The guards share indigo textiles, slate armour and ochre identification, with individual faces, builds and equipment cuts. Heights range from 1.57 to 1.90 metres. The role labels in people.json describe asset designs. Guard equipment is represented by clothing and armour, with empty hands for ordinary patrol walking.

[Actual posed-mesh lineup](review/characters.jpg) · [Walking poses](review/walking.jpg) · [Import contract](character-contract.json)

The two lineups use a small CPU renderer of the actual exported meshes, textures and animation skinning. Studio Blender renders include front, back, walking and far-LOD views. The corrected seed sorter and water tender have software previews of their final derived files. Their earlier Blender previews retain the rejected hand weights and are historical evidence.

## Validation and remaining work

All ten raw rigs have 52 joints and their three requested animation files. All ten exported runtime files pass topology, joint, four-influence and normalized-weight checks. All three clips bind to the exported hierarchy. CPU skin evaluation passes 150 sampled poses across the ten characters. Standing and walking lineups were visually inspected.

The seed sorter and water tender had isolated fingertip vertices incorrectly weighted to Hips, producing thin spikes during movement. Five and eighteen vertices respectively now inherit nearby finger skin weights in the derived files. Original finger animation and all finger bones remain. The faulty derived files are retained as before-finger-fix.glb. Their source.blend files also predate this final correction. Run fix_fingers.py after rebuilding those two runtime models. The final GLBs and software pose previews show the corrected hands.

These are staged art assets. Unity prefab import, in-game sun/shade review, gait/sole alignment, crowd assignment and native performance qualification remain pending. The pedestrian-repair chat explicitly owns the main source, scene and build writer boundary and requested that this pass keep all work in its art folder until a handoff. No Unity Assets, scene, gameplay runtime or installed player was changed by this pass. Blender exited normally before 01:03 UTC and both shared locks were acquired and released together afterwards. No further heavy apps were launched.

The intended integration gives ten existing ambient crowd slots these appearances, retaining the current population target and identities. Existing WardNpcInstall.Spec import/build methods accept the runtime model and animation-only layout used here. The contract records each intended standing height and source-scale reference. The final scale and sole offsets must be derived from actual idle and walk poses through the existing importer.

Close views retain some generated face/hair softness. The studio and software checks do not establish in-game contact, lighting or frame cost. Native acceptance remains pending.

## Provenance and cost

Generation used fal Rodin 2.5 High, 150K triangles, PBR, High Pack and pose preparation. Human rigging requests include standing idle 090, alternate idle 093 and walking 089. Full provider files and original 4K textures remain intact. Runtime LODs and texture copies are separate derivatives.

The ledger reserves $17.50, comprising ten references at $0.15, ten High Pack models at $1.20 and ten rig/animation requests conservatively reserved at $0.40. All 30 paid requests completed. Final invoiced spend is unknown. Task IDs, provider replies and prompts are recorded per character and in fal_ledger.json. Source and derived file hashes are in delivery-manifest.json.

There is no exposed Kanban tool in this chat. Any later project card must use board="Ashfall". Shared Hindsight recall failed for insufficient memory-account credit. Local source and production records were consulted.
