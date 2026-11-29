# South block: accumulated wear and street life — 27 November 2026

Carl accepted the household/resident pass, then asked for sand piles, foliage
through walls, posters, trash and miscellaneous objects across the block and
its surroundings. This layer covers the court, four outside lanes, wall feet
and both connections to the existing city. Keep all doors, the playable room,
four-metre street centres and resident routes usable.

## Available asset notes / reuse catalogue

| Need | Existing record | Available assets |
| --- | --- | --- |
| Windblown sand | [Sand kit](../wall_foot_drifts_20261001/README.md) | Eight three-LOD banks, corners, post tails and thin sheets; four sand/grime decal materials. |
| Street objects and rubbish | [Street dressing kit](../street_dressing_20260930/README.md) | 68 props: bins, drums, crates, tyres, tools, containers, sacks, tarp, salvage skip; papers, flattened cartons, crushed tins and rags. |
| Weathered equipment | [SimReady picks](../simready_props_20261122/PICKS.md) | 21 prepared CC-BY-4.0 picks, including wheelbarrow, shovel, toolbox, parts bins and shelving. |
| Weeds and creeping growth | [Hill plant manifest](../hill_20260930/polyhaven/manifest.json) | CC0 grasses, weeds, celandine, iceplant, succulents, shrubs and debris. Finished planted street props already contain reusable plant geometry and wind materials. |
| Posters and surface traces | [Surface wear editing notes](../../unity/EDITING.md) | Existing Warden, Karaveen and aquifer notices, repair graffiti, sand, scuffs, grime and runoff in `Art/Weathering`. |

The sand/plant/prop layer reuses finished assets; no new fal/Meshy generation or credit spend.
The four older Meshy street pieces are not needed. No sandbags are added.
Original licences and attribution remain in the kit records and
`Art/THIRD_PARTY_LICENSES.txt`.

Carl additionally requested imagegen posters during this pass. Four new designs
were made with the built-in `image_gen` tool: water conservation, repair,
courtyard swap and Karaveen trade. Original RGBA outputs are in `posters/`, with
verbatim prompts and original output paths in `poster-prompts.json`. Project
texture copies retain the generated alpha and use 1K BC7/mipmapped imports.
Nine larger prints are placed between openings and at both approaches; old
notices remain as partial layers. No fal credit is used for these images.
Original designs: [water](posters/water.png), [repair](posters/repair.png),
[courtyard swap](posters/swap.png), [Karaveen](posters/karaveen.png).
The [exact prompt set](poster-prompts.json) records the built-in generation path.

## Art direction and implementation

Sand accumulates unevenly at wall feet and inside corners, strongest on exposed
west/south faces. Papers and tins catch beside bins, repairs and sheltered
returns. Small plants occupy joints; creeping iceplant comes through selected
mortar cracks and damp downpipe returns. Worn public notices overlap at human
height. Repair stock, a discarded wheel and domestic odds and ends explain use.
Carl's in-progress correction, “not everything has to be so close to the walls”,
adds an off-wall communal table and repair containers in the east half of the
court, outlying lane stock, loose litter across open paving, joint weeds and
windblown sand tongues extending into the lanes and approaches. The children’s
loops and central walking line remain clear; the width feels used, rather than
all objects being lined up against a perimeter.

Carl also relaxed the mandatory 60 FPS target on the older RTX 3060 during
qualification. The working direction is steady 30 FPS, aiming higher where
possible, with visual detail and consistent frame pacing taking priority over
chasing 60. Actual cost and long frames remain recorded; raw results are retained.

`layout.py` records deterministic, editable placements in `layout.json`.
Plant mesh copies retain the existing leaf topology, UVs, normals and LODs;
container/soil submeshes are excluded and roots are recentered. Existing hill
materials restore the correct ground-level wind bend. No source model or shared
material is overwritten. The Blender live bridge was unavailable; this is Unity
assembly of finished assets rather than new model generation.

Installed as **accumulation-r3** in the normal
`unity/AthenHill/Builds/batch-final-20261127` player. Saved-scene clearance
passes 1,170 samples; native detail/table walk 18/18, connections 29/29,
households/residents 92/92, city/range 10/10 and installed smoke 29/29.
The residential walk is 50.6 → 50.7 FPS under the matched private 3,072 MB
streaming budget. Wide daylight hill performance has unresolved cost; this
does not certify whole-city High/steady-30 pacing. See the
[native record and limits](../../unity/evidence/residential_weathering/20261127/README.md).
The accepted household-r3 copy and previous installed player remain recoverable
under `~/.local/state/ward-programme/residential-weathering-20261127`.
No new fal/Meshy spend, runtime logic, commit, push or deployment.

## Authoring and recovery

`WardResidentialWeathering20261127` owns only **Residential weathering (20261127)**
under **Ward residential greybox (20261127)**. `assets` derives the three plant
prototypes; `posters` imports the four generated papers and their materials;
`install` assembles the recorded layout and refuses duplicates; `verify` reopens
the scene and samples player/resident routes. Use the programme's bounded
`pass.sh` wrapper, which compiles first and holds the shared Unity lock.

To refresh placements, run `rollback,install,verify`. To remove this iteration,
run `rollback` alone. It retains the finished block, households and all four
Rodin residents, plus the source and derivative asset GUIDs. Remove this layer
before rolling back residents, household dressing or the base block. The first
scene backup is `unity/evidence/residential_weathering/20261127/scene-before-weathering.unity`;
it is recovery evidence, not a scene to copy over unrelated later edits.
