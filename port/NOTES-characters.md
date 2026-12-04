# Port notes: characters and the TreesBundleB licence (1 December 2026)

Owner: characters agent. Outputs are in `port/export/characters/` and the scripts are in `port/tools/characters/`. Rebuild with:

```
python3 port/tools/characters/build_characters.py   # colonist.glb, mira.glb, build-report.json
python3 port/tools/characters/validate.py           # validation.json
python3 port/tools/characters/write_manifest.py     # characters.json
~/.local/state/ward-programme/blender.sh port/tools/characters/blender_check.py -- <abs glb> <abs json>   # optional independent import check
```

## What the current build actually plays (and why the files differ from the plain source GLBs)

- **Player:** the mesh, skin and material come from `Art/Imported/Meshy/colonist.glb` (54 joints, `char1`, 80,000 triangles, `PlayerSkin`, 4096 base and normal maps and a 2048 roughness map). The clips are not all from that file:
  - idle = `Art/CharacterMotion/Player/lib_idle_252.anim`. The scene's Player instance overrides both `idle` and `talk` with it. It is close to the GLB's own `idle` (same Meshy library clip 252, identical at t=0, up to about 2 degrees different later in the clip).
  - walk = `colonist.glb#walk`.
  - run = `Art/CharacterMotion/Player/SoldierRun.glb#run`. This is the "loaded run" that `art/player_run/build_run.py` baked; MeshyPlayer.prefab has used it since commit 1bf0ef8f2 (`runStrideSpeed` 4.65).
  - The exported `colonist.glb` therefore carries exactly `idle`, `walk` and `run` as listed above. The GLB's original `idle` and `run` are left out.
- **Mira:** the mesh comes from `Art/Imported/Meshy/WardNpcs/Mira/Mira.glb`, the 22 Nov Rodin body on a Meshy finger rig. That file has 70 joints, is byte-identical to `art/npc_rebuild_20261122/build/out/mira/rigged_fixed.glb` and contains no animation. Her clips are the Unity `.anim` files `Clips/mira_idle_244.anim` and `Clips/mira_talk_313.anim`. `WardNpcInstall.DeriveClip` made them from the animation-only GLBs `Source/idle_244.glb` and `Source/talk_313.glb` (Meshy clips). It keeps the rotations, keeps only the Hips translation and raises it by the sole lift (+0.0485 m for idle, +0.0424 m for talk), and blends the last 0.3 s into the first frame so the clip loops.
- **Conversion:** clip data is read from the `.anim` YAML (`unity_anim.py`) and mapped back to glTF axes: position (-x, y, z), quaternion (x, -y, -z, w). The mapping was checked against the source rig GLBs: rotations match to 3e-8 over the first 70 % of each clip, before the loop blend starts.

## Deviation: no Blender re-export

The brief asked for Mira to be built in Blender. Both files were instead composed at the glTF level (`compose.py`). The source mesh, skin, inverse bind matrices, rest TRS, materials and embedded PNGs are copied byte for byte, and new animation samplers are appended. This guarantees that the bind pose, joint names and order, and proportions match Unity exactly, which a Blender import/export round trip does not: it changes bone axes and re-encodes data. Blender was used only for an independent headless import check, with no rendering. One more deviation: Mira's `char1_lod1` (9,499 triangles) was dropped, because Interchange would import it into LOD0 as a second, overlapping mesh. Unreal can regenerate LODs.

## Validation (validation.json, blender-check-*.json)

- Mesh attributes, indices, inverse bind matrices, joint order and rest TRS are identical to the Unity source for both characters.
- Colonist: 1 skin with 54 joints, root `Hips` under `Armature`. Rest pose against inverse bind: 1.6e-6.
- Mira: 1 skin with 70 joints. Rest pose against inverse bind: 1.1e-6.
- Every animation channel targets a skin joint.
- Durations: idle 6.000 s, walk 1.033 s, run 0.633 s; Mira idle 13.967 s, talk 3.967 s.
- Loop seams (first key against last key): 0.0 for all five clips.
- All clips are in place: the Hips' net displacement is 0, so there is no root motion.
- Joint world positions at t=0, compared with the source clip:
  - Colonist: 0 for all three clips.
  - Mira: 0 relative to the Hips, plus the expected uniform lift of 0.0485 m (idle) and 0.0424 m (talk).
- Blender 5.2 glTF importer: 54 and 70 bones, all five actions present with the same lengths, and joint heads at the first frame equal to the numpy evaluation (max difference 0.0 m).
- Game scale recomputed from the idle at t=0 matches the Unity prefabs:
  - Colonist: 0.95852 (prefab 0.95854).
  - Mira: 0.99573 (prefab 0.99571).

## Things that matter in Unreal

- **Facing:** both characters face glTF +Z, with the left hand on +X. Under the README section 2 mapping that is Unreal +Y, so a character mesh component probably needs a -90 degree yaw. Confirm on import.
- **Scale and feet:**
  - Player: the file is 1.878 m tall at the idle's t=0 (1.88 m in bind). Scale it uniformly by 0.9585 and raise it 2.37 cm, because the idle soles sit at -0.0247 m in the file.
  - Mira: scale by 0.9957. Her lift is already in the clips.
- **Playback rates:** the clips are in place, and Unity plays the gaits at rate = ground speed / stride speed.
  - Walk: stride speed 1.6 m/s. Walking at 3.4 m/s therefore plays the clip at 2.125x.
  - Run: stride speed 4.65 m/s. Running at 6 m/s plays it at 1.29x.
  - The stance foot's speed measured from the clips at game scale is about 1.46 m/s (walk) and 4.12 m/s (run).
- **Arms out:** the Meshy clips hold the arms 12-27 degrees out. In Unity, `ArmPoseCorrector` (and `ArmPoseFingerPass` for the fingers) fixes this at run time on every humanoid, the player and Mira included. The clips do not contain that correction, so in Unreal the arms will look further out than in the game until an equivalent is built (control rig or post-process anim BP).
- **Fingers:** the player's idle does not key the fingers, so they stay at bind (open). In Unity, `PlayerHandGrip` curls them at run time. Mira's clips key all 70 bones, fingers included (Meshy clip data).
- **Clip timing in Unity:** idle plays from a random start phase with up to +-8 % rate jitter. The blend time is 0.15 s.

## TreesBundleB (finding for the owner, not legal advice)

- **Pack:** no licence file, only `ReadMe.txt`, which says "IL.ranch, 2020" and gives a contact email. Assume the Standard Unity Asset Store EULA. The search did not find the listing, so its licence field is unconfirmed.
- **EULA:** Unity Asset Store Terms of Service and EULA, https://unity.com/legal/as-terms (page last updated 4 Dec 2024; read 1 Dec 2026).
  - Section 2.2.1(a) licenses incorporating an Asset "together with substantial, original content not obtained through the Unity Asset Store, into an electronic application or digital media … ('Licensed Product')".
  - No clause ties a Licensed Product to the Unity engine.
- **Unity support article:** "Can I use assets from the Asset Store with other engines" (updated 2 Jul 2025; read 1 Dec 2026): https://support.unity.com/hc/en-us/articles/34387186019988-Can-I-use-assets-from-the-Asset-Store-with-other-engines. It says "Unity Asset Store assets are not restricted to Unity projects."
- **Verdict:** allowed, subject to the usual EULA conditions:
  - embedded in the game, not redistributed as extractable files;
  - one licence for the buying seat or entity;
  - not a Restricted Asset.
  - Confirm on the pack's store page that it uses the Standard EULA.
- **Placements:** one instance of each prefab in the scene, all at the scene root, scale 1. All are the `universal` prefabs; `birch 4b` is an old-style variant of the hdrp prefab.

  | Prefab | Unity world position (x, y, z) | Inside the slice box? |
  | --- | --- | --- |
  | birch 3 | (-19.60, 0.00, 25.55) | yes |
  | birch 4b | (-16.34, 0.00, -1.85) | yes |
  | maple 1 | (-55.47, 0.26, 16.99) | no |
  | crimean pine 1 | (-54.64, 0.00, 11.17) | no |
  | crimean pine 2 | (-55.54, 0.29, 11.24) | no |

  The three outside the box are near the city edge, so the scene export will include them. The details are in `port/export/characters/treesbundleb-scene-instances.json`.
- **Derived meshes:** the courtyard birches render through `Art/BirchCanopy` canopy meshes baked from the pack's meshes (`BirchCanopyPass`). Those are derived works of the pack and fall under the same licence.
- **Replacements already in the repo:**
  - The hero tree `Art/HeroTree/WardOasisTree.prefab` is from the Poly Haven `jacaranda_tree` (CC0, `art/quality_20260908`).
  - CC0 Poly Haven shrubs: `shrub_sorrel_01` and `wild_rooibos_bush` (`art/hill_20260930/polyhaven`, `art/west_gate_20260926/polyhaven`).
  - Fan palms authored in this repo: `art/berms_outposts_20261123/WashFans.blend`. Check that README for provenance before use.
  - There is no CC0 birch, maple or pine in the repo.

## What was run and what was only inspected

- **Run:**
  - Python scripts: build, validate, manifest, `.anim` and scene parsing.
  - Two headless Blender import checks through `blender.sh`, with no rendering.
- **Only inspected:** the Unity scene, prefabs, Editor installers and scripts.
- **Not run:** Unity and Unreal. Nothing has been imported into Unreal yet.
