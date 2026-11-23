# Burn-zone actors: cinder hound and two Berms scavengers (22 November 2026)

Two threats for the burn zones that are not droids (DESIGN.md section 6). Both run on `FeralDroid` with `organic` on.
The cinder skink of the first brief was replaced by the cinder hound during the pass (Carl: "Maybe some wild life.
Scary wild dogs or something", relayed by the orchestrator, with $10 of fal credit).

Unity status: the orchestrator ran `Build()` and the burn-zone verify on two earlier exports (installs bz1 18:42 and
bz2 19:11, verify PASS, 0 problems). **The final export was copied in at 19:19:06, after that install and during the
bz2 player build (19:17-19:21)**, so bz2 mixes new models with older derived clips and bounds. Run
`assets,install,verify` and a build again before judging the actors. Nobody on this pass has seen them in Unity.

## What ships

Into `unity/AthenHill/Assets/AthenHill/Art/BurnZones/Actors/` (`tools/ship.py`): `Models/`, `Source/` (one GLB per
clip), `Textures/` (base, normal, URP mask at 2k; eyeshine mask at 1k) and `actors.json` (stride speeds and impact).

| Actor | Body | Triangles LOD0 / LOD1 | Bones | Clips |
| --- | --- | ---: | ---: | --- |
| CinderHound | Rodin 2.5 HighPack, Hyper3D quadruped rig, two added ear bones, hackle tufts | 18,500 / 5,410 | 35 | idle, walk (stalk), run (rotary gallop), attack, hit, death |
| ScavengerGun | Rodin 2.5 HighPack, Meshy rig with fingers, scrap long gun (2,736) | 23,000 / 7,200 | 67 | idle, aim, attack, walk, run, strafe_left, strafe_right, hit, death |
| ScavengerBlade | Rodin 2.5 HighPack, Meshy rig (mitten hands), pry-bar cleaver (1,212) | 22,500 / 7,200 | 45 | idle, walk, run (charge), attack, hit, death |

Measured values are in `check.json`: stride speeds, planted-foot error, loop seams, lowest points, skin stretch.

## Run order

Blender goes through the shared slot (`tools/job.sh LABEL script.py args`; run `tools/job.sh LABEL` again to keep waiting).

```
python3 fal_run.py sheet|model|rig ...                    # paid, already done; a recorded job is only polled
python3 ../../../meshy/burn-zones-actors-20261122/meshy.py ...   # paid, already done
uv run --with pillow python tools/hound_panels.py         # sheet -> Rodin panels (people_panels.py for the two people)
tools/job.sh prep hound_prep.py RODIN.glb build/hound_torig.glb  # the mesh that was sent to the quadruped rig
tools/job.sh b1 bake.py hound     # then gun, then blade: ONE actor a job (three in one job passes the 6 GB cap)
tools/build_all.sh meshes         # about 1 min
tools/build_all.sh clips          # about 2 min
tools/build_all.sh check          # must print CHECK OK; also writes build/out/Actors/actors.json
python3 tools/ship.py             # into the Unity project (--check only reports)
tools/job.sh r review.py line hound gun blade strips:CinderHound strips:ScavengerGun strips:ScavengerBlade
```

Unity, by the orchestrator: `BurnZonesPass20261122` calls `BurnActorsBuilder20261122.Build()` and `Verify()`; alone it
is `-executeMethod AthenHill.Editor.BurnActorsBuilder20261122.BuildBatch -batchmode -nographics -quit`.

## How it is made

- **Geometry and maps.** Each Rodin mesh is decimated region by region (Blender's weighted collapse put 88 % of the
  triangles on heads and hands), unwrapped again and baked at 2k: colour, shading normal, metallic/roughness, position.
  Tangents are written into the GLBs with the sign of Blender's own exporter (+bitangent sign). The residents' older
  `lod_blender.py` writes the opposite sign; do not copy it.
- **Grades** are painted from the position bake: healed skin, char and ash, pale eyeshine (the hound), ash on
  shoulders and boots (people).
- **Hound motion.** Hyper3D's canine presets, re-cut in `tools/hound_clips.py`. The stalk has true lateral-sequence
  footfalls (LH LF RH RF). The gallop preset was transverse: its hind pair is mirrored into a rotary gallop
  (RH LH LF RF) with both suspensions. Stance paws travel at exactly the stride speed.
- **Scavenger motion.** Meshy library clips give legs, bodies and falls (`tools/scav_clips.py`). Both hands are solved
  onto the weapon in every frame; a `Weapon` bone in the right hand lets the deaths drop it. Strafes are retimed to
  the walk's stride speed, which is what FeralDroid divides by.
- **Weapons** are modelled and painted in `tools/weapons.py`. The image service refused the weapon concept sheet
  (moderation, "illicit"); it was not retried or reworded.

## Provenance and cost

Meshy: 173 of the 200-credit cap, balance 422 -> 249 (`meshy/burn-zones-actors-20261122/ledger.json`, task ids there).

| Meshy | Credits | Used |
| --- | ---: | --- |
| Three image-to-3D models (skink, gun a1, blade a1) | 90 | no: replaced by the hound and by Rodin bodies |
| Three meshy-6 retextures | 30 | no, same reason |
| Two rigs on those bodies | 10 | only as the source of the clips below |
| Six clips on those rigs (2, 525, 526, 335, 128, 219) | 18 | 2, 525, 526, 335 retargeted; 128 and 219 unused |
| Two rigs on the Rodin bodies | 10 | yes |
| Five clips on those rigs (178, 183, 512, 171, 184) | 15 | yes |

fal: $5.90 booked at list prices of the $9.50 cap (`fal_ledger.json`; request ids there).

| fal job | Booked |
| --- | ---: |
| `sheet:hound:v1`, `sheet:hound:v2` (nano-banana-pro 4K) | $0.60 |
| `model:hound:v2` (Rodin 2.5 HighPack) | $1.20 |
| `anims:list` | $0.00 |
| `rig:hound:v1` (failed: the endpoint refuses data URIs; booked anyway, possibly not billed) | $0.40 |
| `rig:hound:v2` (with ten canine presets) | $0.40 |
| `sheet:gun:v2`, `sheet:gun:v3`, `sheet:blade:v2` | $0.90 |
| `model:gun:v3`, `model:blade:v2` | $2.40 |

The rig's API list price is $0.40 and its page says $0.20; the higher one is booked.

OpenAI gpt-image-2: three sheets made (skink, gun, blade), a fourth refused (`concept/concepts.json`).

Sounds are wired by name from `Audio/BurnZones` (another agent's files). The gunner also uses the project's rifle
layers, the blade `work_pry` as its blow, and both the project's sand and gravel footsteps.

## The unused skink

`concept/skink_sheet.png`, `concept/p_skink.txt` and `meshy/burn-zones-actors-20261122/skink/` (model and retexture,
never rigged or animated). Nothing of it is in the Unity project.

## Fix round, 22 Nov night (after the first native frames on bz4)

- Hackles: 320 curved two-segment tufts laid back at 16-30 degrees, wide at the root, shaded mostly with the coat
  normal; they read as a ragged ruff, not spikes. LOD0 20,480 triangles.
- Blade hands: the auto-rig gave one finger chain per glove. Index, Ring and Pinky chains (3 bones each, 18 bones
  added; existing names unchanged) take the glove's finger skin by band across the hand, with curls staggered from
  index to pinky.
- Chop: both hands stay on the bar overhead. The bar is pulled in toward the shoulders and the left hand slides along
  it. Worst slip is 4 cm (was 13).
- Skin: seams between left and right limbs (and foreleg and spine on the hound) are relaxed, and so is the gunner's
  satchel and hem. The worst edge stretch over all clips: hound 14 -> 11 cm, gunner 11 -> 8.6 cm, blade 9 -> 11 cm
  (the new finger chains).
- Gunner face: the respirator and brow are matte sooted leather (roughness >= 0.82, lighter); the goggle lenses stay
  glass.

## Open defects and requests

- Not seen rendered in Unity or in motion at game speed: materials, eyeshine strength, slug look, glint width, sound levels, LOD
  switch and frame cost are all unjudged.
- One coat. A per-instance coat needs runtime code.
- Runtime requests (no runtime script was edited):
  - FeralDroid snaps position only, so the 1.5 m hound cuts into or floats off slopes: pitch `Visual` to the ground
    normal for organic quadrupeds.
  - A retreating ranged walker plays the forward walk or run while it moves backwards: a `walkBack` clip slot or a
    negative playback speed.
  - `Blocked` casts at 0.9 m and `CanSee` from 1.3 m whatever the body, so hounds ignore obstacles under 0.5 m and see
    over cover: a probe and eye height per prefab.
  - The warning before rivals attack is encounter logic; there is no warn clip.
- The coat is baked fur, not cards; the hackle ruff is opaque geometry.
- The blade's glove fingers are fused at the base in the mesh, so they curl together near the knuckles.
- Worst skin stretch elsewhere is 11 cm (hound gallop, blade fingers in the chop).
- The gunner's strafes are crouched.
- Deaths play on flat ground and will clip on slopes.
