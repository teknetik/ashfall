# Outer Berms outposts and field sites

Original Blender environment art for the existing Ward district on Tir. The Unity scene root is **Outer Berms / Outpost extensions**. Disabling the root hides the pass and its collision. All placements are ordinary prefab instances that can be moved individually.

| Existing location | New dressing |
| --- | --- |
| West Gate post | Inspection awning and counter, twin dust separators on a skid, spare filter cartridges and a night inspection lamp |
| Warden waystation | Tensioned water fly, cistern with hand valve and catch trough, return basket, two covered field berths and a night lamp |
| West Fans outpost | Partially stripped repair arch, extraction blower, damaged parabolic receiver and cable reel |
| Caravan ambush | Hand-painted goods carriage on three wheels and recovery cribbing, hanging goods scale |
| Scrapper camp | Split stator on a gantry, partly recovered copper windings, three material sorting bins |
| Post relay | Dead-letter pigeonholes and a two-arm route semaphore |
| Southern cache | Bypass line and shut-offs, silted flume and staff gauge |
| Depot–waystation–West Fans trails | Six enamel trail standards and five groups of wind-cut sandstone |
| Aquifer derrick | Missing-vane windpump with exposed crank and connecting rod |
| North and south washes | Broken trunks, floodwood with exposed roots, dry seed stalks and rosettes in the lee of ledges |
| North dunes wreck | Canted survey crawler with segmented tracks and a broken windscreen |
| Fallen Tube pylon | Ruptured coupling and an open freight capsule with strapped goods |
| Mesa roost | Damaged folding solar collector |

The carriage, bunks, pump and instruments are scenery. The existing points for salvage, the relay key, the arms locker and the respawn point provide the gameplay interactions.

## Source and import

Open **Outposts.blend** for the three Warden sites, trail standards and geology. **FieldSites.blend** contains the caravan, scrapper, Post and southern cache equipment. **Washlands.blend** contains the windpump, field lamp and wash vegetation. **OuterRing.blend** contains the crawler, Tube salvage and collector. Each collection is one asset. Individual members include separate frames, curved pipes, fabric, castings, ceramic/metal shells, lettering and hardware. Collections are spaced apart in the source file. The generated GLBs are centred on their own terrain pivot, in metres.

Run the following on Dawn from the worktree root to regenerate the four sets. Use the existing programme wrappers for Unity work.

```sh
~/.local/state/ward-programme/blender.sh "$PWD/art/berms_outposts_20261123/author.py"
~/.local/state/ward-programme/blender.sh "$PWD/art/berms_outposts_20261123/exploration.py"
~/.local/state/ward-programme/blender.sh "$PWD/art/berms_outposts_20261123/washes.py"
~/.local/state/ward-programme/blender.sh "$PWD/art/berms_outposts_20261123/outer_ring.py"
python3 unity/tools/compile_check.py
```

The GLB exports have a near model, a simplified distance model and a separate collision mesh. The editor pass binds the original Ward materials by name, including the weathered tank steel, patched market sail, Karaveen cloth colours and Poly Haven Cliff Side rock already in the project. Texture paths in the Blender sources are relative to the project. No external asset generation service is required.

Use **BermsOutpostsPass.RunBatch** with `--steps prefabs` to refresh generated Unity prefabs. The one-time `install` step refuses to overwrite an installed scene root. The incremental `extend` step adds missing placements and cameras, preserves moved instances and registers the two night lamps on the city circuit. `verify` reopens the saved scene and checks the artwork, prefab links, materials, both distance levels, collision and separation from live interaction, spawn, respawn and landmark positions.

Fixed review cameras start with `cam_bo_`. The comparison cameras are `cam_westgate_post`, `cam_bx_waystation` and `cam_bx_west_outpost`. The private native test uses `review_native.py` with `ATHEN_EXE` and `ATHEN_OUT`. It captures noon and dusk, then measures the same walked approaches with the new root alternately disabled and enabled.
