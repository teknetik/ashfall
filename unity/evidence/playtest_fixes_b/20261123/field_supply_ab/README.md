# Field Supply props: frame-cost A/B and probe re-bake (23 November 2026)

Subject: the Field Supply prop rebuild (`art/field_supply_20261005/props_20261123/`, `FieldSupplyPropsPass20261123`;
+60k LOD0 / +15k LOD1 triangles, unshadowed, interior light layer).

## 1. Frame-cost A/B

- A (before): `Builds/batch-main-20261123b` (data 13:29, old props).
- B (after): `Builds/batch-playtest-b` (data 15:01, new props, plus UI and bench code that does not render in these views).
- Native OpenGL Core development players, 1920×1080, High preset (lookbook's saved video settings, TAA), muted,
  on the private QA display `:5` (headless Hyprland output + rootful Xwayland), RTX 3060 12 GB.
- Three launches per build, alternating A B | B A | A B (`runs/before-N`, `runs/after-N`). Each launch profiles six
  cameras for 8 s each after a 2.5 s settle, at 13:00 and 20:30 (clock paused). Script:
  `~/.local/state/ward-programme/playtest-fixes-b/ab_field_supply.py`, run through `native_check.sh` (shared locks).
  Summary: `runs/ab-summary.json`; per run `runs/*/run.json`. No errors in any run. Load average 1–7.
- Caveat: absolute fps on `:5` are higher than on Carl's desktop output (cam_hill 85 fps here, about 59–63 in the
  20 Nov desktop runs), so compare the deltas, not the absolutes, with older records.

Means of three runs (p50/p95 in ms; Δ = after − before):

| View | fps A | fps B | p50 A | p50 B | Δp50 | p95 A | p95 B | Δp95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cam_fs_street 13:00 | 95.2 | 94.7 | 10.43 | 10.37 | −0.06 | 13.87 | 15.39 | +1.52 |
| cam_fs_street 20:30 | 68.4 | 67.6 | 14.59 | 14.71 | +0.12 | 15.75 | 16.12 | +0.37 |
| cam_nf_field_supply 13:00 | 101.5 | 109.9 | 9.21 | 9.04 | −0.17 | 17.25 | 13.02 | −4.23 |
| cam_nf_field_supply 20:30 | 78.8 | 78.2 | 12.70 | 12.77 | +0.07 | 14.37 | 14.84 | +0.47 |
| cam_fs_bay 13:00 | 95.0 | 95.5 | 10.31 | 10.41 | +0.10 | 14.17 | 13.74 | −0.43 |
| cam_fs_bay 20:30 | 69.7 | 70.0 | 14.26 | 14.20 | −0.06 | 15.94 | 15.92 | −0.02 |
| cam_fs_counter 13:00 | 99.8 | 98.3 | 9.93 | 10.11 | +0.18 | 13.36 | 13.30 | −0.06 |
| cam_fs_counter 20:30 | 48.9 | 48.2 | 20.35 | 20.63 | +0.28 | 21.69 | 21.84 | +0.15 |
| cam_hill 13:00 (control) | 85.3 | 84.7 | 11.61 | 11.68 | +0.07 | 14.15 | 14.09 | −0.06 |
| cam_hill 20:30 (control) | 77.2 | 76.2 | 12.91 | 13.09 | +0.18 | 14.17 | 15.29 | +1.12 |
| cam_avenue 13:00 (control) | 76.5 | 76.5 | 12.96 | 13.04 | +0.08 | 15.54 | 15.06 | −0.48 |
| cam_avenue 20:30 (control) | 74.8 | 73.7 | 13.37 | 13.55 | +0.18 | 15.09 | 15.27 | +0.18 |

Per-run p50s are in `ab-summary.json` (spread within a build 0.1–0.9 ms). Submitted triangles (all passes) rise by
about 0.05–0.12 M per view in B.

Verdict: every Δp50 is within −0.17…+0.28 ms, inside run-to-run drift; the control views move as much as the shop
views (+0.07…+0.18 ms), so no cost can be attributed to the props. p95 moves both ways (single-run spikes: max
frame per run 18–42 ms on both builds); no repeated hitches. **cam_fs_counter at 20:30 runs at 48–49 fps on both
builds**: under the 60 fps target, but already so on the baseline (old props), so it is not this pass's regression.
Its cause was not investigated (19 M submitted triangles at night vs 6 M at 13:00: probably night lights/shadow
passes seen from inside the shop).

## 2. Frames (rep 1 of each build)

Captures in `runs/before-1`, `runs/after-1` (9 cameras × 13:00/20:30); side by side (before left) in `compare/`;
crops in `crops/`. Seen:

- Room lamps: unchanged, pendants light the new counter, cabinet and case. The nano-cell status rings now glow
  as thin cyan rings; the old boxy stock glowed as bright white/cyan blocks, so the case and cabinet read darker and
  calmer at night (`compare/cam_fs_counter-h20.50.jpg`, `cam_fs_cabinet-h20.50.jpg`).
- Glass: the cabinet doors and the case read as smoked glass. Behind the cabinet glass the stock sits in front of a
  ribbed/louvred-looking surface (cabinet back or reflection); judge again with the re-baked probe (section 3).
- Labels: MED · NANO fascia, TRAUMA plate, FIELD READS lightbox and red crosses read cleanly at 1 m; no clipped or
  missing label seen in these views. The NANO CELL label on the case base is not in any review camera.
- From the street (`cam_fs_street`, `cam_nf_field_supply`, `cam_fs_bay`): before and after nearly identical at both
  hours; no wrong LOD or missing part. The LOD0→LOD1 switch in motion was not judged (fixed cameras only).
- Not the props, but seen in B only: **Torr's world name plate ("Torr · Local fixer" with a yellow "!") floats over
  Tamsin's cabinet**, visible through the shop walls in `cam_fs_cabinet` and `cam_fs_counter`; also a "HILL TREE 44 m"
  tracked-mission marker (UI/journal change in B).

## 3. Interior reflection probe re-bake

Original method (`Editor/FieldSupplyShopPass.cs` `Bake()`, 5 Oct 2026): the scene's `Field Supply interior/Interior
reflection` probe (box projection, 128 px, intensity 0.45, blend 0.4, importance 2, clear to skybox) is baked with
`Lightmapping.BakeReflectionProbe` after `InteriorLighting.ApplyInEditor` at 13:00, renders only Reflection Probe Static
renderers (all 21 `_Interior` renderers of both LODs carry the flag, including the new InteriorFittings and
InteriorLabels: flag value 84 in `Prefabs/WardShops/FieldSupply.prefab`), and the EXR is clamped to 6 with ImageMagick.
Re-run unchanged: `FieldSupplyShopPass --steps bake`.

- Wrapper: `~/.local/state/ward-programme/playtest-fixes-b/bake_fs_probe.sh` (Blender slot + Unity lock, waits for
  Carl's player, gate ≥14 GB available and ≤19 GB swap; graphics-mode batch Unity on display `:5`, MemoryHigh 12G /
  MemoryMax 17G / own swap 8G). Gate opened at 15 GB available, swap 14 GB. Ran 97 s, rc 0: anon peak 10.1 GB,
  own swap 6.3 GB, system VRAM peak 7.9 GB. Log `probe/bake.log`.
- Result: `Art/FieldSupply/FieldSupplyInteriorReflection.exr` re-baked, 768×128, mean 0.103 (was 0.113), max 6 (clamp
  held). Same path and `.meta` (GUID unchanged), so the scene reference is untouched. Faces before/after (×4, sRGB):
  `probe/old_vs_new.png`: the new glazed case, cabinet and shelf are in the bake; the room otherwise matches.
- Previous bake kept: `art/field_supply_20261005/props_20261123/previous/probe/` (EXR + meta, `sha256.txt`).
  Rollback: copy both files back over `Assets/AthenHill/Art/FieldSupply/`.
- Side effects put back: the bake re-saved `AthenHill.unity` (Editor re-serialisation: URP additional light data,
  light-probe-usage overrides; 667 diff lines, no probe change needed since the path and GUID are the same) and wrote
  float noise into eight `Art/FieldSupply/Props/Materials/FSP_*.mat`: the scene was restored from the pre-bake copy
  and the materials from git, under the Unity lock. ProjectSettings was compared and restored by the wrapper.
- Not seen in the game: no player has been built with the new bake.
