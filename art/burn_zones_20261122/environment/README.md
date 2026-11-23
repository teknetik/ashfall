# Burn zones: environment (22 November 2026)

Structures, scatter, moving hazard pieces, salvage nodes, loose pieces, materials, burn masks and the ground shader
edit for both pockets of `../layout.json`. Contract: `../AGENT-RULES.md` ("Environment"). Everything here is generated,
so edit the scripts and re-run. Do not edit the GLBs.

## Run order

From this folder, with `P=~/.local/state/ward-programme/heavy.sh` and
`B=~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh`:

    $P uv run --offline --with numpy --with pillow python textures.py   # texture sets, materials.json, decals.json (about 4 min)
    $P uv run --offline --with numpy --with pillow python ground.py     # both burn masks, ground.json, preview layer crops
    $B build.py                                                         # every GLB, built.json, anchors.json (about 12 s)
    $P uv run --offline --with numpy --with pillow python validate.py   # the contract, validate.json (about 1 min)
    $B review.py                                                        # the review set -> review/ (minutes, CPU)

`build.py -- <stem or group>` rebuilds a subset (groups: structures, scatter, moving, salvage, pieces), and
`review.py -- [quick] <shot or prefix*>` renders a subset. After any change of `../layout.json` or `../survey.json`
run `ground.py`, `build.py` and `validate.py`: skirts, scatter, colliders, masks and rects all sample the real ground.

## Files

| File | What |
|---|---|
| `textures.py` | Material set: steel states that share their corrosion fields, minerals, bloom, decal and sign atlas |
| `bz_mesh.py` | Mesh core in Unity axes: sweeps, torn shells (the tear follows a field across the cells), prisms, lumps, decals, export |
| `bz_kit.py` | Ground and exposure context, heat-driven material choice, damaged module library, hanger table `HANG` |
| `bz_shared.py` | Walkway with ramp, gap and island; Warden warning post |
| `bz_cinder.py`, `bz_bloom.py` | The 13 structures |
| `bz_props.py` | Five moving pieces (three states and fallen), 22 salvage nodes, 11 pieces |
| `bz_scatter.py` | Wreck piles at the places listed in `PILES` (wall feet, under collapses, along the line), ruins, bloom growth, dressing of the gas, fire and jet hazards |
| `ground.py` | Masks: R burnt ground and ash, G char halos, B embers, A bloom band (glitter ramps 0.21 to 0.45 inward and averages 0.33) |
| `validate.py`, `connect.py` | Contract test and the bearing test (nothing floats) |
| `check_shader.py` | All three shader passes through glslang against URP stubs |
| `burn_preview.osl`, `review.py` | Review renders with an OSL port of `ApplyBurn` (keep in step with the shader) |
| `anchors.json` | Flare tip, jet flanges and rupture, in structure axes |

## Contract details

- Axes: authored in Unity axes; `Part.to_object` writes Blender (-x, -z, y) with the winding reversed.
- `flare_stack.glb` has a top node `FlareTip` for the installer. Jet flanges sit at the minus end of each jet box,
  0.85 m over its ground, where the installer fires `FuelJet`.
- `COL_*` meshes carry `BZ_Char` so no primitive has a default material. The installer hides their renderers.
- Salvage with a solid body has `COL_Body`. Low mounds stay walkable.
- The island nodes (`c_bank`, `b_tiles`) are turned to face the span, the only way in.
- Overheads hang from carriers built into their structures (`bz_kit.HANG`), so moving a hazard needs both rebuilt.
- Shader: `_BurnMaskA/_BurnMaskB` (default black), `_BurnRectA/_BurnRectB` (x0, z0, 1/width, 1/depth),
  `_BurnStrength` (default 0). All burn work sits behind the strength and the rects. The masks reuse
  `sampler_VarSplatA`, so no sampler state is added. Ember and bloom emission are added after lighting.

## Bearing test

`connect.py` cuts every exported mesh into welded components and joins those within 5 cm. It requires:

- each component of the static set to chain to the ground without help from a moving piece or a salvage part;
- each moving state and each salvage state to chain to the static set or the ground;
- members over 2.4 m to bear at both ends;
- painted overlays to lie on a surface;
- LOD1 and LOD2 to keep their supports (12 and 40 cm tolerance).

`connect.ALLOW` is empty: there are no exceptions. Judge by eye with `review/side_*.jpg`.

Limit: the test proves contact, not that a member would carry the load.

## Provenance

- All geometry is authored in Blender 5.2 by these scripts. No Meshy (0 credits), no fal, no OpenAI images.
- Textures derive from the repository's CC0 Poly Haven scans (`art/west_gate_20260926`, `art/outer_berms_depot_20260927`)
  plus procedural fields. Sign lettering uses the OFL stencil fonts in `art/west_gate_20260926/fonts`.
- The ground detail borrows the existing Berms layer array and adds no ground textures except the two masks.

## Budgets

`validate.json` has the numbers per file and pocket. Targets: about 250k LOD0 a pocket, LOD1 30 %, LOD2 6 %,
colliders under 4k. Slots are capped at 10 / 6 / 4 per structure level and 11 / 7 / 4 for scatter.

## Open defects and limits

- `review/` predates the last fix round (ash ground, piles, banks, matte steel, amber crust, glitter ramp): the
  Blender slot was held by native runs. Re-run `ground.py`, then `review.py`, to refresh it.
- The glitter band in the mask is a ramp (0.21 to 0.45, median near 0.33) and no longer a flat 0.33.
- Reviews are Cycles with an approximate Berms sand, sky and ambient. Nothing here was judged in Unity by this pass:
  exposure, emission strength, decal z-fighting at distance and the glitter under TAA need a native look. The ground,
  scatter, drift and material round of 22 Nov evening answers frames from build bz2 and has not been seen natively.
- The first version of the shader built and ran in build bz2 (glcore). Later edits were compiled only with glslang
  against stubs. Its GPU cost inside the pockets is not measured. The
  pockets add four layer fetches and up to three cell lookups a pixel.
- Scatter is one mesh a pocket, so it culls as a whole and needs high LOD thresholds in the installer.
- Decals: the alpha rim is dithered (binary noise against a softened coverage), so TAA and the mips average it to a
  soft edge, and thin marks are thickened. `mipMapsPreserveCoverage` (alpha reference 0.5) on
  `BZ_Decals_BaseMap.png` in the installer would keep their coverage at range; not set here.
- Banks of sand and ash feather by colour (`BZ_Drift`): their geometry is opaque to the rim.
- Wear is still chosen per face, but where two faces of one surface take different steel states `Part.seams()`
  lays a strip of flaked scale (atlas cell `seam`) over the line; a change at a real arris is left as it is.
- The tower lip's outer cantilevers sit on raking struts from base plates low on the shell, besides chords and ties.
- The vat is lifted by material only (lighter shell bias, lighter glass with a faint body glow, stronger glass and
  crystal emission). No lights.
- Salvage bodies get arm's-length detail from `bz_props.dress()` (nut rows round the big panels, burnt-paint decals,
  worn corners in `BZ_Worn`) plus per-node handles, cut cable ends, hoses, hinges, vents and worn pins. The loose
  pieces are unchanged.
- An existing Searsia bush (renderer only) stands inside the Bloomworks tank row footprint.
