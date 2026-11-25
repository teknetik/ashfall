# Anchor wrist device (hero prop)

The physical Anchor: a rugged wrist module with an inset screen, the Anchor mark, cyan light bars, amber status
lamps, a projector lens facing the hand, an armoured link band and a webbing sleeve. Built for first-person close-ups
and fitted to the player body's left forearm (`colonist.glb`, rest pose). First export 24 November 2026, 16:50;
this is revision 2, made the same evening after an independent review.

## What is here

| Path | What |
| --- | --- |
| `AnchorDevice_LOD0.glb` | First-person mesh, 28,780 triangles, with the texture set embedded (41 MB) |
| `AnchorDevice_LOD1.glb` | Third-person mesh, 5,579 triangles, same UV layout, **no images** (372 KB): give its renderers LOD0's materials |
| `anchor_device.blend` | Working file after the bake (image materials, pieces grouped by material, LOD1 pieces hidden) |
| `textures/` | `AnchorMetal_*` 4096 px, `AnchorWebbing_*` 2048 px: `_BaseColor` (sRGB), `_ORM` (R occlusion, G roughness, B metallic, linear), `_Normal` (tangent space, OpenGL/glTF +Y). `AnchorScreen_Emissive.png` 1024 px (the printed screen layer) and `AnchorGlass_ORM.png` 512 px |
| `attach.json` | Where the device sits on the arm (transforms under `LeftForeArm` and `LeftHand`, glTF and Unity conventions), the mark's orientation, emissive values, wrist measurements, the emitter, and a read-back of both .glb files |
| `renders/` | The review set, described below |
| `ref/` | Enlarged concept crops used as reference (`crop_concepts.sh`) |
| `work/` | Arm measurements, logs, `build_info.json`, `bake_hash.json`, `review_pose.json`, `audit_lod0.json`, UV layout pictures, `first_export/` (the 16:50 LOD0 and its attach.json, so the first export can be put back) |

## Glb contents

Root node `AnchorDevice`. Origin: the centre of the module's underside. Axes: +X toward the little finger (ulnar),
+Y up out of the back of the forearm, +Z along the forearm toward the hand. Metres. Children:

- `AnchorDeviceBody`: one mesh, six material slots in this order.
  - `AnchorMetal`, `AnchorWebbing`: opaque, base colour, ORM and normal maps.
  - `AnchorGlass`: dark glass by factors, a roughness map with smudges, and an **emission map**: the printed screen
    layer (grid, ring, ticks, the word ANCHOR), strength 2.5. It is lit whenever the material is; nothing in it states
    a value.
  - `AnchorGlowCyan` (the two light pipes beside the screen), `AnchorLampAmber` (the pipe on the elbow side of the
    bezel, three lamp blocks in the link band, two of them on the little-finger side, and one lamp on the
    little-finger skirt) and `AnchorEmitter` (the projector lens): flat emissive colours.
- `AnchorMark`: separate mesh (5 triangles), material `AnchorScreenMark`, so code can light the mark on its own.
- `Emitter`: empty at the centre of the lens front. Local +Z is the throw, 35.0 degrees above the forearm axis
  toward the hand (42.7 degrees above the device's own +Z). Position in the device frame (0, 0.0113, 0.0314) m.

**The mark is worn inverted** (Carl, 24 November 2026: "I liked the upside down A"): a V with the small solid triangle
in its open top. The V's point faces the thumb side of the forearm, device −X in the glTF frame (+X after glTFast's
mirror in Unity); the open top faces +X. With the left forearm across the lower view from left to right, hand on the
right and the back of the wrist toward the eye, the little-finger side is the far side and so is up in the view: the
point is toward the bottom of the view. `attach.json` ("mark") records the axes and the measured direction in the
review pose. The word ANCHOR on the screen layer stays upright in that same view.

Emissive strengths in the file (cyan 6, amber 8, mark 5, lens 10, screen layer 2.5) are values for the tonemapped
review renders. The game normalises the four named slots and drives them itself; the screen layer on `AnchorGlass`
is not in that list, so it keeps its file value unless code adds it.

## Fit and attachment (details in attach.json)

- **The mount did not move.** The device frame is locked to the first export: origin 60 mm up the arm from the wrist
  joint, tilt 7.73 degrees. The transforms in attach.json are the first export's to within rounding
  (under `LeftForeArm` 0.0000 mm and 0.0000 degrees apart). The module itself grew round that origin.
- **Recommended parent: `LeftForeArm`.** From 10 mm up the arm the skin is bound 91-100 % to that bone. Parented to
  `LeftHand` the device would swing with every wrist bend. The rig has no twist bones.
- Under `LeftForeArm` in glTF terms: position (-0.03617, 0.22761, 0.02065) m, rotation xyzw
  (-0.33297, 0.64871, 0.56738, 0.38260). attach.json also has the `LeftHand` values and the Unity form after
  glTFast's X mirror.
- The module covers 21-99 mm from the wrist joint and stands 20.8 mm above its underside; the sleeve covers
  0.6-121 mm, so it hides the body's own glossy wrist band (5-30 mm).
- Clearances from a smoothed envelope of the measured arm sections (never inside the skin, up to 3.8 mm outside
  it at the lumpy wrist band): sleeve 1.4 mm off and 2.4 mm thick, links 4.2 mm off, module underside 4.0 mm off.
- `TS_FPArms.glb` has the same `LeftForeArm`/`LeftHand` world matrices as `colonist.glb` (difference 0), so the same
  transform applies to the first-person arms.

## Review renders

Cycles on the CPU, 1280x720, 64 samples, denoised, AgX. A card of albedo 0.8 is in the lit views; the scripts print
its displayed value (about 205 of 255 in the studio views, 188 in the on-arm views), light grey and never clipped.

| File | What it shows |
| --- | --- |
| `anchor_beauty.png`, `anchor_close.png` | Three-quarter view, and the screen with the projector lens |
| `anchor_top.png`, `anchor_side.png`, `anchor_end.png` | Orthographic. The top view is turned the way the wearer sees it: hand to the right, little finger up |
| `anchor_firstperson.png` | The game's first-person arms (`TS_FPArms.glb`, with the body's skin material) placed in lens space as the game places them: 50 degree vertical field of view, the device at (0.60, 0.27) of the view and 0.38 m from the eye, forearm from the lower left, hand on the right. Bare arm, which is what a new colonist has. Bloom added afterwards (`bloom.py`) |
| `anchor_onarm_close.png` | The same pose from 0.21 m: **the on-arm close-up where the mark reads as a V** |
| `anchor_firstperson_armoured.png`, `anchor_onarm_close_armoured.png` | The same with `TS_Gloves.glb` and `TS_ArmGuards.glb` worn |
| `anchor_wrist_extension.png`, `anchor_wrist_flexion.png` | The hand bent 35 degrees each way, seen at the sleeve's edge |
| `glb_lod0_lod1.png` | Both exports re-imported, LOD0 left, LOD1 right with LOD0's materials |
| `clay_*.png` | Untextured forms and shading |
| `anchor_sheet.jpg`, `compare_concept1_firstperson.png` | Contact sheet; concept 1 above the first-person render |
| `first_export/` | Three renders of the 16:50 export, for comparison |

What they show:

- **First person.** The device reads as an armoured module, not a watch: the V, both light pipes, the amber lamp and
  the printed layer are legible at 1280x720. Because the forearm rises to the right and away, the mark's open top
  leans about 28 degrees to the left of the view's vertical; the point is still toward the bottom.
- **With gloves and arm guards.** The left arm guard covers the forearm from the elbow to the wrist. The device's
  sleeve, straps and stripe disappear inside it and the guard cuts into the module's elbow-side corner guards. The
  glove's cuff meets the sleeve's edge without a gap.
- **Wrist bends.** Extended 35 degrees, the back of the hand closes against the sleeve's edge and the skin overlaps its
  lip in the crease by a millimetre or two. Flexed 35 degrees, the heel of the palm pushes through the first few
  millimetres of the sleeve on the palm side, which first person does not show.

## How it is built

Everything is scripted; `rebuild.sh` runs the chain (about 30 minutes; it overwrites the .glb that
`tools/install_device.py` copies into the game). Blender runs only through the programme's `blender.sh` (headless,
CPU, one job at a time).

1. `measure_arm.py`, `arm_fit.py`: cross-sections of the left forearm every 5 mm (already run, output in `work/`), then
   a smooth envelope of them that the build samples.
2. `build_device.py` (with `device_geo.py`, `device_uv.py`): the model in the device frame from bmesh solids, booleans
   for recesses, pockets and countersinks, rounded 2-segment bevels of 1.0-1.8 mm on the main plates, Weighted
   Normal. The band, sleeve and straps are swept round the measured arm. A ray pass deletes contact faces nobody can
   see and marks covered ones so they get little texture space. LOD1 is a second build of the same sections with
   fewer segments, no small bevels and no lamp housing or buckle bars, made to its budget without decimation; it
   takes LOD0's UVs by nearest-triangle transfer.
3. `make_screen.py` (Pillow): the screen layer and the glass roughness map.
4. `bake_textures.py` (with `device_materials.py`): procedural Cycles materials baked to maps, then swapped for
   image materials. Must run on a freshly built file. Arguments: base size, samples, metal size, and optionally
   `reuse`, which skips the bake when only LOD1 changed (it checks a hash of LOD0 against the one the maps were baked
   from and refuses otherwise).
5. `export_device.py`, then `attach_data.py` (python3 + numpy), which also reads both .glb files back.
6. `render_review.py`, `bloom.py`, `render_glb_check.py`, `render_clay.py`, `make_sheets.sh`.
7. Checks: `diag_zfight.py` (coplanar overlapping faces) and the delivery gate of the `scenario-blender-expert` skill
   (`bx_audit.py --deliverable --profile game`) on the exported LOD0.

Results for this export:

- Both files read back (`attach.json`, "files"): node names, slot names and order, triangle counts, image sizes; the
  mark's vertices say which way it points; the emitter's +Z is (0, 0.6786, 0.7345), the first export's value.
- Delivery gate on LOD0: pass, no errors. Warnings: 4 zero-area faces, 131 back-to-back touching faces between
  stacked parts, 9 edges shared by three faces, 3 detached fragments.
- `diag_zfight.py`: 70 coplanar overlapping faces. 69 are on the arm-facing underside, where the cradle and the
  skirts were cut by the same surface and lie 0.2 mm above the sleeve, out of sight. One, about a square
  millimetre, is in the cone of a countersunk screw on a corner guard. The first export had none.
- The bake's `reuse` path was used once for this export: LOD1 was rebuilt after the bake, and LOD0's hash matched
  the baked one.

## What changed since the first export

Kept, so the game's mount and lighting code keep working: both file names; the nodes `AnchorDevice`,
`AnchorDeviceBody`, `AnchorMark`, `Emitter`; the material slot names and their order; the separately lit mark; the
emitter's +Z along the throw; origin, axes and the mount transform.

Changed for anyone who uses the files:

- **LOD1 no longer embeds images.** The first export carried the same nine maps in both files.
- **`AnchorGlass` is now emissive**: its emission map is the printed screen layer. It no longer has base colour or
  normal maps (factors only).
- **The `Emitter` empty moved** with the new lens, from (0, 0.0093, 0.0267) m to (0, 0.0113, 0.0314) m. Same
  direction.
- **The mark is inverted** and is now a flat 5-triangle mesh (it was a 23-triangle upright A).
- `AnchorMetal`'s maps are 4096 px and LOD0 is 41 MB (it was 24 MB at 2048 px).
- Emissive strengths in the file are higher (cyan 4 to 6, amber 3 to 8, mark 3 to 5, lens 6 to 10).

Changed in the model:

- The module is 71 x 77 mm and 20.8 mm tall with a 44 x 50 mm screen (it was about 46 x 58, 15.2 and 34 x 34): the
  screen is now a little over half the forearm's width.
- Stacked construction with parting lines: polymer cradle, steel skirts that wrap down both sides and carry screwed
  armour plates, chassis plate, anodised bezel, four corner guards, countersunk screws, guarded buttons on the thumb
  side.
- A round 9.8 mm projector lens in a machined ring replaces the pill-shaped slot. The light pipes are 37.6 mm long in
  lipped channels. The amber lamps are recessed blocks.
- The link band is 52 mm wide: pocketed steel links, polymer inserts, pinned knuckles, lamp blocks on three links, a
  buckle with a latch under the wrist.
- The 128 mm padded cuff with rolled rims is now a 2.4 mm sleeve with bound ends, two cross straps with buckles and
  tails, and the orange stripe.
- Materials: blackened steel, dark anodising and matte polymer now separate; bare steel shows only on worn outside
  edges; dust sits in cavities and as a thin film on upward faces; the webbing is dark olive ribbed nylon with
  low-contrast stitching; small painted labels on the skirt plates and beside the amber pipe.
- The screen has a printed, lit layer and smudged glass; the mark is cyan light.
- UVs repacked with hidden faces shrunk; LOD1 is its own lower-segment build.

## The review's sixteen points

| # | Point | State |
| --- | --- | --- |
| 1 | Proportion and silhouette | Applied: sizes above, skirts wrap both sides, thin sleeve, smoothed envelope. Not applied: the sleeve is 120 mm, not 90-100, because it has to cover the body's wrist band at one end and carry the straps at the other, and concept 1 sleeves the whole forearm |
| 2 | Material values | Applied. The blackened steel is sRGB 53, a little above the 30-50 asked: as a pure metal at that value it reflected less than the polymer beside it and read as black plastic, so the oxide coat is half dielectric |
| 3 | Bake artefacts | Applied: occlusion only in the ORM's red channel (4 mm, softened), dust from a soft cavity mask, no lighting in the albedo |
| 4 | UVs and texel density | Partly. Visible faces use 46 % of the metal sheet (65 % was asked) at 12.1 px/mm at 4096 px; webbing 71 % at 6.7 px/mm at 2048 px. Hidden islands are shrunk, but the cradle's top face under the bezel, never seen, still takes about 5 % of the metal sheet (the cover test is conservative). The glass keeps two small maps of its own instead of joining the metal atlas, because the printed layer needs a flat projection. One shared texture set: done |
| 5 | The screen | Applied: lit printed layer, glass roughness 0.10-0.22 with smudges, the mark as cyan light. The mark's shape was not redrawn toward concept 1: it is the first mark, 1.4 times larger, inverted on Carl's instruction |
| 6 | Emitter | Applied: recessed 9.8 mm domed lens, machined ring, inner seat; only the lens is emissive |
| 7 | Amber lamps | Applied: recessed blocks in steel housings, deeper amber, the bezel lamp on the elbow side where first person sees it |
| 8 | Cyan bars | Applied: 37.6 mm frosted pipes in lipped channels (75 % of the 50 mm screen edge) |
| 9 | Bevels and layers | Applied: rounded 2-segment bevels of 1.0-1.8 mm, stacked plates, countersunk screws, pin caps |
| 10 | Link strap | Applied |
| 11 | Webbing surface | Applied, with 1.1 mm ribs instead of finer ones so the grain survives at first-person distance |
| 12 | Wear and labels | Applied: wear only on outside edges, in patches; scrapes on upward faces; dust; three small painted labels |
| 13 | Fit on the arm | Applied: the sleeve starts 0.6 mm from the wrist joint and covers the body's band. Pose-tested with the game's first-person arms (Review renders, wrist bends). Not skinned |
| 14 | LOD1 | Applied: its own build of the same sections, made to the budget. Collapse decimation is gone: it shredded the thin links |
| 15 | Budget | Applied: 1,717 contact faces deleted, LOD0 at 28,780 of 30,000. Seven materials kept: each one is a slot the contract names |
| 16 | Review method | Applied: the game's arms and gloves, a sky and sun at a measured exposure, bloom |

## Sources and licences

Everything is original: the modelling and procedural textures were made here. No third-party meshes or textures and
no paid generation service. The lettering uses Sofia Sans Semi Condensed (SIL Open Font Licence), the project's own
interface font. The other inputs are the project's player body and armour files (`colonist.glb`, `TS_FPArms.glb`,
`TS_Gloves.glb`, `TS_ArmGuards.glb`, used for fitting and review renders only) and Carl's two concept images (crops
in `ref/`).

## Open issues and differences from the concepts

- **Not tested in Unity by this track.** The import, the Unity-side values in attach.json, the emission under the
  game's exposure, a LODGroup and texture compression are unverified here. The first export is already mounted in the
  game from these same transforms.
- **Not reviewed again.** The review above was of the first export; nobody but its author has looked at revision 2.
- **Arm guards.** With `TS_ArmGuards.glb` worn, the left guard and the device occupy the same stretch of forearm and
  intersect (see the armoured renders). Hiding the left guard's wrist end, or a guard cut for the device, is a
  separate job.
- **Rigid on a skinned arm.** The device is not skinned. A bent wrist pushes hand skin into the sleeve's first few
  millimetres, mostly on the palm side. Options: skin the sleeve's first centimetre to `LeftHand`, or slant its edge
  up the arm on the palm side.
- **Against concept 1.** The concept's forearm is sleeved and gloved, with padded panels and straps from elbow to
  knuckles; here a 120 mm sleeve ends on bare skin, so the device reads as a heavy wrist computer on an arm, not as
  part of an armoured sleeve. That sleeve and glove would be a separate asset. The concept's plates are also busier:
  chipped paint, more small lettering, vents. This model has procedural wear and three small labels; its large
  faces are plain.
- **Against concept 2b.** The concept's mark is amber and its link blocks throw light on the metal round them. Here
  the mark is cyan and the lamps are flat emissive faces; any spill has to come from the game. The links are flatter
  than the concept's chunky blocks.
- **The mark's shape** is the first export's, enlarged and inverted. It was not redrawn after concept 1's cut-leg A.
- The glass is opaque, so live screen content needs the game to draw it; the printed layer is static.
- The sleeve rides up over the body's wrist band under the module's hand end and hides the lowest edge of the lens
  ring. The module is tilted 2.7 degrees more than a fresh fit would give it, the price of keeping the mount where
  the game already has it.
- Texture space: the metal sheet is under half used and one hidden face still has full density (point 4 above).
  LOD0 is 41 MB; `bake_textures.py -- 2048 8 2048` gives a 2048 px metal set at about 6 px/mm if that is too much.
- LOD1 is plain close up: its links are slabs whose pockets exist only in LOD0's texture, its sleeve has 24 facets,
  and it has no lamp housing or buckle bars.
- The fist in the on-arm renders is a rough finger curl on the game's rig: the renders judge the device, not the
  hand.
