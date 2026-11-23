# Back loadout: packs, belt and modules fitted to the hero base (23 Nov 2026)

Blender-only work, CPU only, every Blender step through the shared single slot
(`~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh`). Nothing under `unity/` was written or installed.
Outputs are in `../out/`, renders in `../renders/`, the check in `../check.json`, intermediates in `../work/`.

## What was built

| File | Triangles LOD0 / LOD1 | Notes |
| --- | --- | --- |
| `BL_field_backpack.glb`, `_LOD1` | 20,000 / 7,000 | procedural shoulder straps (see below); socket `pouch` |
| `BL_frame_pack.glb`, `_LOD1` | 21,999 / 7,699 | procedural shoulder straps, Rodin hip belt; `pouch, frame, molle_1, molle_2` |
| `BL_warden_patrol_pack.glb`, `_LOD1` | 22,000 / 7,700 | procedural shoulder straps, Rodin hip belt; `pouch, frame, molle_1..4` |
| `BL_warden_assault_ruck.glb`, `_LOD1` | 24,000 / 8,400 | procedural straps (fix round), Rodin hip belt stretched round to the front; `pouch, pouch_2, frame, molle_1..6, scabbard` |
| `BL_<pack>_bare.glb`, `_bare_LOD1` | same counts | **extra**: the same pack fitted to the bare body (see "Two variants") |
| `BL_webbing_belt.glb`, `_LOD1` | 7,000 / 2,450 | `holster, pouch, pouch_2` |
| `BLM_belt_holster.glb` (+`_LOD1`) | 4,000 / 1,400 | 0.10 x 0.085 x 0.26 m (file units) |
| `BLM_belt_med_pouch.glb` | 4,000 / 1,400 | 0.11 x 0.07 x 0.157 |
| `BLM_belt_cell_pouch.glb` | 4,000 / 1,400 | 0.057 x 0.068 x 0.146 |
| `BLM_molle_ifak_pouch.glb` | 4,000 / 1,400 | 0.094 x 0.06 x 0.209 |
| `BLM_molle_mag_pouch.glb` | 4,000 / 1,400 | 0.10 x 0.043 x 0.188 |
| `BLM_molle_utility_pouch.glb` | 4,000 / 1,400 | 0.128 x 0.104 x 0.209 |
| `BLM_pack_rifle_scabbard.glb` | 4,000 / 1,400 | 0.117 x 0.109 x 0.815 (game 11.2 x 10.4 x 78 cm; slimmed in the fix round) |

Skinned files (`BL_*`): root `Armature`, the 54 joints of `colonist.glb` in the same order with identical inverse bind
matrices (difference 0.0, `check.json`), at most 4 normalised influences, no unweighted vertices, no animations, one
mesh, one material (the Rodin PBR material: base colour, normal, metallic-roughness, 2048 px PNG, unchanged pixels).
Vertex normals are recomputed in the fit pose and carried back by each vertex's skin matrix
(`art/field_vest_fix_20261122/fix_normals.py`, read-only use). Sockets are empties that are **children of joint nodes**
(`Spine` on packs, `Hips` on the belt), named exactly after the catalog socket ids; local +Z points out of the surface,
+Y up (glTF axes). `PlayerGearVisuals` finds them by name; whatever installs the pack must keep them under the matching
player bone (the empties sit under the file's own joint copies).

Modules (`BLM_*`): rigid, unskinned, pivot at the strap-on point on the back face, outer face towards glTF +Z, +Y up.
Pivot height: belt pieces a quarter of their height down from the top (their belt loop), MOLLE pouches at the middle of
the back face, the scabbard 0.37 of its length down (between its two straps). Scabbard (fix round): 78 cm in the game,
`modules.py slim()` holds Rodin's cone to 10 cm wide x 8.5 cm deep below a 7 % collar of 11 x 9.5 cm (game units) and
presses the strap loops flat, so the 23 cm funnel is gone. Dropped under a socket empty with an
identity local transform, the module sits with its back on the surface (checked by re-importing the GLBs:
`renders/modules_on_ruck_and_belt.jpg`).

**Units.** Every file is in the colonist's file units (he is 1.88 m in the file, 1.80 m in the game). Real sizes from
the brief were multiplied by 1.88/1.80: the modules hang under his bones and take his 0.957 scale with them, so a
15 cm med pouch is 0.157 m in the file and 0.15 m in the game. Packs: field 0.47 m, frame pack 0.73 m (with frame),
patrol 0.57 m, assault ruck 0.73 m tall in the file.

## Method (`fit_pack.py`, `strapfit.py`, `skin_pack.py`)

As the hero armour (`art/hero_base_20261120/armour/README.md`): everything is fitted in the **neutral pose** (the idle
clip's collarbones and arms on an upright spine), weighted there and carried back to the rest pose by inverse skinning.

1. **Placement.** Uniform scale to the real height; body side towards the hero's back (`prep.py` turned three packs
   180 degrees, from the four-side renders in `work/inspect/`). The back panel is the frontmost 1 cm depth band that takes
   a quarter of the rays shot through the middle of the pack. The pack hangs at its hip-belt centre z = 1.10 (field
   backpack: top at 1.585) and is pushed back until its body clears the hull by 8 mm.
2. **Hull.** The arm-less body without head/neck, plus the Warden plate carrier and the Field Vest as they ship now
   (`art/field_vest_fix_20261122/out/`), both posed neutral; packs also clear the fitted webbing belt.
3. **Straps.** Everything in front of the panel (3 cm fade) is "strap". It is warped out of the hull along rays from the
   torso axis (refit.py's warp, but against the OUTERMOST hull crossing, so nothing stays trapped between body and
   carrier), settled down to 6 mm above it, warped again.
   - Hip belts: the ruck's Rodin hip belt is stretched forward (y scale about the panel, x2.4) so it wraps to a front
     buckle, and the added thickness is taken out afterwards along the same rays. Frame and patrol hip belts are not
     stretched.
   - All four packs: Rodin's shoulder straps did not survive that (wide flat straps edge-on round the
     flank became fins, a mantle over the patrol pack's shoulders, lumps through the upper arms on the ruck;
     `renders/look/` history). They are **cut off and
     replaced by procedural straps**: a guide line from the top of the panel over the trapezius, down the chest, under
     the armpit to the pack's lower corner (or hip belt), laid on the hull and swept with a rounded section (field
     50 x 10 mm, frame 60 x 14, patrol and ruck 65 x 16). Their UVs sample a patch of the cut Rodin strap (ruck: a
     patch of its own lid fabric, the darker grey-olive), so they carry its colour, roughness and normal, not its
     stitching or buckles. Fix round: the strap is cut from 4 cm above the hip-belt centre (was 7 cm) so no strap stub
     stands above the hip belt; the procedural straps are no longer moved by the field warps (those twisted their lower
     ends into fins); instead each 8-vertex ring is pushed out of the hull as a whole (`strapfit.ring_clear`), and
     below the armpits the strap's "out" direction is sideways. Frame pack: hip-belt strap tails standing more than
     4.5 cm off the hull are removed (`trim_tails`).
4. **Weights.** Pack body: one constant blend Spine 0.8 / Spine01 0.2 (this rig's two upper spine joints; the brief's
   "Spine2/Spine1"), so the bag is rigid on the rib cage. Straps and hip belts: the arm-less torso's weights at that
   point (no neck), smoothed over space (2.5 cm) so both faces of a strap move together; that gives collarbones over the
   shoulders and chest, spine at the flanks, Hips/Spine02 on the hip belts. Belt: Hips 0.9 / Spine02 0.1 everywhere.
5. **Belt.** Uniform scale to 7.2 cm total height (webbing about 4.5 cm), then a radial fit round the hips: each vertex
   moves along its horizontal direction from the hip axis by one smooth function of the angle, so the innermost layer
   sits 8 mm outside the body and carrier hem at every angle. Centre z = 1.015 (trouser waist line).
6. Decimation (pymeshlab, texture-aware, after the fit), touch-up warp on the decimated mesh, skin, export, normals.

### Two variants (not in the brief; added because of the bare-body requirement)

Fitted over the vest/carrier, a pack's panel stands 4.5-5.5 cm off the bare back and its straps float 2-4 cm off a
bare chest (`renders/*_review.jpg`, bottom row). That never intersects, but on a new colonist the straps visibly hover.
So each pack also exists as `BL_<pack>_bare.glb`, fitted to the body alone (panel 1-2.5 cm off the back, straps on the
shirt). Same sockets, same skinning rules. It intersects the carrier and vest by design (check.json), so it is only
for an unarmoured torso. If one file must serve both, use the main file (no intersection either way).

## Rebuild

```
cd art/back_loadout_20261122
blender/build.sh prep                                  # sources -> work/src (Blender + pymeshlab)
blender/build.sh fit webbing_belt                      # belt first: the packs' hull includes it
for p in field_backpack frame_pack warden_patrol_pack warden_assault_ruck; do
  blender/build.sh fit $p; blender/build.sh fit $p hull=bare tag=bare; done
blender/build.sh makeall                               # decimate, skin, normals -> out/BL_*.glb (both variants + belt)
blender/build.sh modules                               # out/BLM_*.glb
blender/build.sh check                                 # check.json
~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh blender/batch.py -- \
  "review.py piece field_backpack" "review.py piece frame_pack" "review.py piece warden_patrol_pack" \
  "review.py piece warden_assault_ruck" "review.py piece webbing_belt" "review.py modules"
python3 blender/table.py                               # the tables below from check.json
~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh blender/diag_inside.py -- BL_warden_assault_ruck.glb,BL_frame_pack.glb   # which body part each pose touches
```
`batch.py` runs several of these scripts in one Blender process (one wait for the shared slot). `look.py` is the quick
workbench preview used while tuning (`renders/look/`). Tuning constants: `SPEC` in `fit_pack.py` (heights, hang,
straps), `SOCKETS` / `BELT_SOCKETS` in `skin_pack.py`, `SIZE` / `PIVOT` in `modules.py`.

## Sockets (rest-pose positions in `work/stage/BL_*.json`)

- Field backpack: `pouch` on its right side (-X), 42 % up.
- Frame pack: `pouch` outer face 80 % up, `frame` outer face 14 % up (by the hip belt), `molle_1` left side, `molle_2`
  right side (lash points), mid-height.
- Patrol pack: `pouch` lid (outer face 88 %), `frame` 10 %, `molle_1/2` outer face left/right column at 50 %, `molle_3`
  left side, `molle_4` right side.
- Assault ruck: `molle_1..4` outer face, two columns at 66 % and 36 %; `frame` outer face 6 %; `pouch`, `molle_5`,
  `molle_6` down the right side (80 / 50 / 20 %). Rows are about 21 cm apart so 20 cm pouches do not overlap.
  `pouch_2` lies on the lid's top face (ray straight down at its middle, rest z 1.714; socket +Z up, +Y towards the
  back, so the pouch lies flat along the lid and does not stand above it). `scabbard` on the left side, its pivot at
  z 1.103 so the collar (0.30 m above the pivot) is at about z 1.40, shoulder-blade height, and the tip near the back
  of the knee (about z 0.60); the socket's up axis leans back 10 degrees.
- Belt: `holster` on the right hip (-168 degrees, just forward of the side seam), `pouch` on the left hip, `pouch_2`
  front-left on the belt's double loop (-40 degrees). The belt's other Rodin loop (front-right, -141 degrees) is left
  empty: a holster there sat in front of the hip.

## Checks

`check.json`: hard file checks PASS for all 26 skinned files (joints, names, inverse bind matrices, influences, weights,
animations, every socket present, LOD0 triangles in budget). Penetration is reported, not gated.

inside the body: vertices / deeper than 3 mm / deepest mm

| Piece | rest | neutral | idle:0 | idle:50 | walk:25 | walk:75 | run:25 | run:75 | clip:aim_95:50 | clip:rifle_573:50 |
|---|---|---|---|---|---|---|---|---|---|---|
| field_backpack | 0/0/0 | 4/2/5 | 11/6/7 | 16/5/10 | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | 5/4/6 | 138/124/40 |
| field_backpack_bare | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | 8/2/4 | 1/0/0 | 15/10/8 | 11/8/6 | 38/10/8 |
| frame_pack | 0/0/0 | 14/9/15 | 29/20/50 | 28/18/17 | 3/1/4 | 0/0/0 | 0/0/0 | 0/0/0 | 15/10/7 | 115/109/44 |
| frame_pack_bare | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | 101/63/12 | 87/32/8 | 192/100/15 | 156/84/13 | 227/100/10 | 52/21/13 |
| warden_patrol_pack | 0/0/0 | 17/8/18 | 28/23/51 | 26/20/20 | 115/63/7 | 0/0/0 | 163/130/10 | 73/42/6 | 239/104/9 | 119/109/46 |
| warden_patrol_pack_bare | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | 366/197/16 | 121/57/11 | 588/360/19 | 397/218/13 | 932/539/15 | 44/25/16 |
| warden_assault_ruck | 0/0/0 | 16/7/17 | 42/21/52 | 41/19/20 | 10/7/7 | 16/6/5 | 12/6/9 | 2/0/3 | 22/13/8 | 150/123/47 |
| warden_assault_ruck_bare | 0/0/0 | 0/0/0 | 61/27/8 | 61/27/8 | 99/53/15 | 153/101/14 | 88/54/20 | 110/71/15 | 77/43/15 | 119/53/16 |
| webbing_belt | 0/0/0 | 0/0/0 | 135/5/5 | 135/5/5 | 43/5/4 | 244/107/8 | 32/5/6 | 21/0/2 | 52/19/8 | 128/41/8 |

under the plate carrier (vertices within 6 cm of skin with carrier cloth further out)

| Piece | rest | neutral | idle:0 | idle:50 | walk:25 | walk:75 | run:25 | run:75 | clip:aim_95:50 | clip:rifle_573:50 |
|---|---|---|---|---|---|---|---|---|---|---|
| field_backpack | 1 | 136 | 152 | 144 | 89 | 116 | 124 | 144 | 202 | 117 |
| field_backpack_bare | 1194 | 1335 | 1333 | 1333 | 1329 | 1330 | 1335 | 1319 | 1264 | 1345 |
| frame_pack | 19 | 133 | 121 | 117 | 96 | 127 | 168 | 155 | 224 | 92 |
| frame_pack_bare | 1936 | 1622 | 1625 | 1625 | 1534 | 1531 | 1435 | 1468 | 1315 | 1881 |
| warden_patrol_pack | 188 | 288 | 176 | 174 | 197 | 416 | 346 | 289 | 583 | 93 |
| warden_patrol_pack_bare | 3179 | 3215 | 3157 | 3161 | 2966 | 3035 | 3236 | 2962 | 2747 | 2916 |
| warden_assault_ruck | 15 | 238 | 249 | 235 | 75 | 159 | 131 | 144 | 222 | 317 |
| warden_assault_ruck_bare | 1606 | 1631 | 1606 | 1606 | 1534 | 1529 | 1745 | 1475 | 1440 | 1611 |
| webbing_belt | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 |

socket drift off the skinned surface, max mm over the sockets

| Piece | rest | neutral | idle:0 | idle:50 | walk:25 | walk:75 | run:25 | run:75 | clip:aim_95:50 | clip:rifle_573:50 |
|---|---|---|---|---|---|---|---|---|---|---|
| field_backpack | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 8.4 | 0.5 | 3.2 | 0.0 | 0.0 |
| field_backpack_bare | 0.0 | 0.0 | 0.0 | 0.0 | 2.7 | 7.6 | 0.3 | 3.0 | 0.0 | 0.0 |
| frame_pack | 0.0 | 0.0 | 0.0 | 0.0 | 2.9 | 5.3 | 4.1 | 2.2 | 0.0 | 0.0 |
| frame_pack_bare | 0.0 | 0.0 | 0.0 | 0.0 | 2.8 | 4.7 | 4.5 | 2.0 | 0.0 | 0.0 |
| warden_patrol_pack | 0.0 | 0.0 | 0.0 | 0.0 | 3.7 | 8.6 | 1.9 | 3.5 | 0.0 | 0.0 |
| warden_patrol_pack_bare | 0.0 | 0.0 | 0.0 | 0.0 | 3.4 | 7.7 | 1.9 | 3.3 | 0.0 | 0.0 |
| warden_assault_ruck | 0.0 | 0.0 | 0.0 | 0.0 | 4.6 | 9.8 | 6.1 | 5.5 | 0.0 | 0.0 |
| warden_assault_ruck_bare | 0.0 | 0.0 | 0.0 | 0.0 | 4.3 | 8.8 | 5.4 | 5.3 | 0.0 | 0.0 |
| webbing_belt | 0.0 | 0.0 | 1.6 | 1.5 | 1.6 | 2.6 | 4.7 | 1.6 | 12.5 | 3.5 |

How to read the armour numbers: `check.json` also has `carrier` and `vest` (nearest-surface sign against those shells)
and `under_vest`. The nearest-surface sign is unreliable against thin open shells (vertices near the carrier's and
vest's edges count as inside although the radial test of the fit clears them), so it overstates. `under_carrier` counts
piece vertices near the skin with carrier cloth further out on the skin-to-vertex line. For the `_bare` files both are
large by design.

## Looked at vs measured

Looked at (CPU Cycles, 16 samples, `renders/`): every pack and the belt in idle (frame 0) from back, three-quarter and
side, over the carrier, with the `_bare` file on the bare body, and with the main file on the bare body
(`<item>_review.jpg`); the assault ruck and belt with all seven modules at their sockets over the carrier from six
sides (`modules_on_ruck_and_belt.jpg`); the ruck over the carrier and the field backpack's MAIN file on the bare body in walk 25 %, run 75 % and the aim clip
(`*_motion.jpg`). Workbench previews of every fitting round in `renders/look/`.
Fix round (looked at): `warden_assault_ruck_review.jpg`, `warden_assault_ruck_motion.jpg`,
`modules_on_ruck_and_belt.jpg`, and, because the strap code changed for all packs, `frame_pack_review.jpg`,
`field_backpack_review.jpg`, `warden_patrol_pack_review.jpg` (all re-rendered from the re-exported files).
`field_backpack_motion.jpg` is from the first round (previous strap code).
Only measured, not looked at: rest, neutral, idle 50 %, walk 25/75 %, run 25/75 % and the rifle-hold clip for the
other packs; the LOD1 files; the vest (all renders use the carrier); all `_bare` files in motion except the field pack.
Not looked at in Unity at all.

## Open defects

- **Weapon clips: straps against the arms.** In the rifle-hold clip every pack has 115-150 vertices inside the body,
  40-47 mm deep (`work/diag_inside.json`): the right shoulder strap against the right forearm (z 1.26-1.32) and the
  lower straps against the left upper arm and forearm (z 1.11-1.25), where the clip presses the arms on to the chest and
  flanks. It is not the lower back: the pack-body rows of the same check are 5-7 vertices, 6-7 mm, at z 0.94-1.07 in
  the aim clip and none in the rifle clip. So the Spine02 blend on the bottom of the pack (fix-round item 5) would not
  touch it and was not made.
- **Idle: lower strap under the arm.** Main files 11-42 vertices in idle, mostly the strap's lower run at z 1.19-1.23
  touching the hanging upper arm / elbow (up to 17 mm), plus 1-3 vertices of the right strap's top arc at z 1.65 inside
  the neck/head in idle (about 50 mm; the head tilts in the idle clip). The `_bare` files are 0 in idle except the ruck
  (61 vertices, 8 mm). Since the fix round the procedural straps are not field-warped any more, which keeps them clean
  but leaves these few contacts (field/frame/patrol idle were 0-6 vertices before).
- **`_bare` files in motion:** patrol bare 588 / 19 mm in run 25 % and 932 / 15 mm in the aim crouch (its hip belt into
  the thighs, z 0.82-0.88); frame bare 192 / 15 mm in run. Only the field pack's main file was rendered in motion.
- **Main files on a bare body:** panel 4.5-5.5 cm off the back, straps 2-4 cm off the chest (bottom row of each review
  sheet). That is why the `_bare` files exist.
- **Procedural straps:** plain fabric patch texture, no buckles, sternum strap or load lifters; constant width; slightly
  faceted where they bend over the shoulder (decimated sweep). The ruck's look dark green-grey; whether that "matches"
  is a judgement call.
- **Frame pack hip tails:** the stub seen from the back is gone, but seen from the side the trim leaves ragged ends
  of the hip-belt strap tails hanging by the lower frame rail (`frame_pack_review.jpg`, right column, z about 1.05).
  Rodin's hanging tails were there before the trim too; trimming made them ragged rather than removing them.
- **Hip belts:** frame and patrol hip belts end at the sides (not stretched to a front buckle). The ruck's hip belt is
  stretched round to the front and sits above the webbing belt.
- **Sockets:** pack sockets ride on `Spine` while the pack body is Spine 0.8 / Spine01 0.2, so in motion they part from
  the surface by up to 10 mm (walk 75 %); the belt's by up to 12.5 mm in the aim clip. The scabbard's collar sits
  near armpit height in the renders (estimated by eye; the socket puts it at z 1.40). The lid pouch lies flat on the
  lid top, so it adds about 6 cm on top of the pack.
- **Holster:** on the right hip it sits where the right hand hangs; hand/holster contact was not measured.
- **Belt:** 135 vertices inside the body in idle (5 mm deepest), 244 / 8 mm in walk 75 %; it is rigid on the hips.
- **Armour numbers:** see "How to read" above; motion over the vest was not rendered.
- **File size:** 11-16 MB per skinned GLB and 9-18 MB per module (each file embeds its three 2048 px PNGs).

## Could not do / differs from the brief

- Shoulder straps of all four packs are procedural, not Rodin's (above). Their texture is a sampled patch: plain fabric,
  no stitching or hardware.
- The brief's "Spine2/Spine1" are this rig's `Spine` and `Spine01` (order Hips > Spine02 > Spine01 > Spine).
- The `_bare` variants are an addition. Nothing chooses between them yet.
- Sizes are in the colonist's file units (x 1.0444), see Units.
- No rifle sling (out of scope). Nothing installed in Unity.
- Metallic: the Rodin maps were kept as they are. Share of texels above 0.5: ruck 26 %, frame pack 15 %, utility pouch
  10 %, holster 8 %, belt 7 %, the rest under 3 %. On the maps looked at (ruck, frame pack, utility pouch,
  `work/metal/`) the metallic areas are the frame, buckles, snaps and grey hardware; on the ruck some dark grey parts
  could not be told apart from black nylon, so a few fabric areas may be marked metal.

## Provenance

Sources: the Rodin meshes in `../rodin/` (fal, made 22 Nov). No generation or paid calls in this step. pymeshlab is a
tool only.
