# Karaveen Yard Mule — isolated Blender asset programme

Carl requested a first build of vehicle 01, using AnyMachine's approach and allowing fal.ai if useful. Vehicle modification/repair is the future gameplay direction. The district session retains all city scene/build ownership.

## Blender revision 2 · 29 November 2026

[Editable R2 Blender model](r2/yard-mule-r2.blend) · [portable GLB](r2/yard-mule-r2.glb) · [concept and model comparison](r2/yard-mule-comparison.jpg) · [front render](r2/yard-mule-r2.png) · [verification](r2/checks.json).

The concept-led revision adds the raked hoop, pressed cab cheeks, rebuilt bonnet and optics, wraparound tyre tread, geared hubs, padded seat, cab display and diagonal freight lashings. The original concept and texture maps are packed in the Blender file. The saved source reopened with 97 working drivers. The GLB retains the R1 hierarchy, rest transforms and animation keys. The Unity project now imports R2 at the original Yard Mule asset path and GUID. The game-specific export preserves Unity's legacy subasset references. The saved Unity scene reopened with R2 on the drivable Mule and the dockworkers’ parked Mule. Eleven material batches draw the parked vehicle. The drivable Mule retains its four wheel bindings, controls, seat and mission references. Both beds accept the physical game crates. [Reopened scene check](r2/unity/editor-check.json) · [Parked mesh and scene changes](r2/unity/parked-delta.json). The combined Linux build contains both Mule scene objects, the three revised materials and the new parked optics mesh. [Compiled player check](r2/unity/compiled-package.json). Native driving and installed-player verification are pending.

## Delivered asset

Completed isolated Blender asset prototype, 28 November 2026. [Review sheet](review/yard-mule-review.jpg), [motion preview](review/yard-mule-mechanisms.mp4), [animated GIF](review/yard-mule-mechanisms.gif), [front service access](review/service.png), [battery extraction](review/battery_service.png).

- [Blender source](yard-mule-r1.blend): 1,007 separate mesh parts, packed surface textures, stable component/socket IDs and editable controls.
- [Portable GLB](export/yard-mule-r1.glb): 106 nodes, 61 meshes, 106,336 triangles, 11 materials, 24 embedded images; no external image dependency. Fixed pieces are consolidated per assembly while moving pivots remain separate.
- [Component manifest](export/parts.json), [construction brief](PARTS.md), and all authoring/verification scripts under `source/`.

Resting envelope including tow eyes: approximately 3.59 × 1.84 × 2.12 m. No Unity scene, asset, runtime, build or shipping setting was edited. The normal district package remains the other session's qualified `districts-r3b`.

## Controls and animation

Open the source in Blender 5.2.2 LTS. Select **YM_ROOT**, then Object Properties → Custom Properties. Twelve controls span 0–1: steering, hood, battery, tailgate, four wheel rotations and four independent suspension corners. Steering/suspension neutral is .5. The four suspension rigs turn the wishbones on chassis pivots, move the kingpins on their arcs, compress the coils and telescope the dampers. The steering wheel turns with the front steering.

Timeline frames1–121 at30fps play the source demonstration. For manual posing, temporarily unlink `YM_source_controls` from YM_ROOT in the Action Editor; keep the action datablock so it can be restored. Otherwise its keyframes overwrite manually edited values when changing frame.

The GLB has one baked demonstration clip, **YM_EXPORT**, with70 animation channels over52 animated nodes. Its timestamps preserve source frame/30: .033333–4.033333seconds. Source drivers are not required by the GLB. Individual parameter clips, vehicle physics and game-facing repair interactions are not part of this export. The rendered motion preview uses workshop stands so suspension droop remains above the floor; stands are review props and are excluded from the GLB.

## Verification

- [Mechanical check](review/mechanical-check.json): all97 drivers valid, all13 control-response assertions pass, all20 damper engagement/alignment checks pass. Hood21, pack21, front tyre81, rear tyre9 and tailgate21 surface-intersection samples: **153/153 clear** against the declared obstacles.
- [Fresh source reopen](review/source-reopen-check.json):97 drivers valid and moving at frames1/21/101 immediately after loading the saved file, without driver refresh or repair.
- [GLB roundtrip](review/export-check.json):55 selected joint transform comparisons pass. Zero measured translation/rotation error; maximum scale error2.53e-7; identical exported/reimported rest bounds. Actual [reimported GLB render](review/glb-front-three-quarter.png) was visually compared with the source render.
- [Binary structure](review/glb-structure-check.json): valid GLB2 header/length,106 nodes,106336 triangles, embedded textures and one animation. Motion preview:25 rendered frames,720×520,6fps,4.1667seconds.

Checks are bounded discrete surface tests, not continuous collision detection or a full engineering certificate for every interface. Earlier failed checks are retained under `review/`; final geometry clears the detected cage/hood, steering-column, bumper/drawer, tyre/support and tailgate-lamp conflicts. Rear lights now stay on the bed rather than swinging with the gate. Both the Blender source and GLB retain original textures; no runtime LOD or Unity performance claim is made.

## Visual review and limits

The compact open station, sloped sensor hood, four broad hub wheels, exposed service machinery, rear freight cases and asymmetrical repair colours follow the first concept. Construction changes include a rear-extracting battery, more upright front cage legs for hood clearance, inboard bed supports and a lowered rear bumper.

The model is plainer than the generated sheet: castings, seat forms and pipework are simpler, weathering uses shared tiled maps, and the panel wear could receive a more local art pass. The underside of the open hood has no detailed inner pressing/latch mechanism. Detailed steering-rack/tie-rod actuation, cable deformation, every fastener removal and cargo unloading are not animated. Source parts support further authoring; this is not a claim that complex repair/modification gameplay already exists. Carl's visual verdict is pending.

## Inputs and source

- [Original concept](../karaveen_vehicle_concepts_20261128/karaveen-goods-transport-v1.png), top vehicle only.
- [Resolved reference sheet](refs/turnaround.png), built-in imagegen; [prompt](refs/turnaround.prompt.txt).
- [Parts, dimensions and mechanical decisions](PARTS.md).
- [Vehicle builder](source/build_mule.py), [source controls](source/rig_mule.py), [bounded clearance checks](source/check_mule.py), [export and roundtrip verification](source/export_mule.py), [CPU review setup](source/review_mule.py).
- [Original material generator](source/make_textures.py): eight 1024px tiled base/ORM/normal sets. These are shared surface textures, not a claim of a bespoke unique vehicle bake.
- Licensed AnyMachine geometry helper copied from the existing pinned checkout, with [MIT notice](source/ANYMACHINE-LICENSE). No upstream executable or reference generation script has been run.

## Resource closure and scope

Coordinated a fresh20-minute resource window with district lead `01a221da-f0a2-75c3-b0bf-cdd36ff46e61`, held both shared locks and used a6G+1G bounded Blender scope with CPU4 rendering. The owned Blender process explicitly quit before lease expiry; scope inactive/dead/Resultsuccess and both locks verified free. The wrapper reported143 during teardown, which is retained separately. See [coordination](coordination.md). No heavy job remains from this programme.

The prototype does not implement Unity driving, fault/repair simulation, inventory, persistence, collision proxies, LOD variants or a player modification interface. Those require a later integration pass. No fal/Meshy task or cloud render spend occurred; one built-in imagegen reference refinement was used. Shared memory recall failed for insufficient credits; local project records are the source here.
