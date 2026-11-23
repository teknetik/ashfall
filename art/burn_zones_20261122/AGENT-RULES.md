# Burn zones: rules and contracts for agents

Work only in `/home/teknetik/code/ao2-burnzones` (branch `ward/burn-zones-20261122`). `/home/teknetik/code/ao2` is
shared with other live sessions: never write there. Read `DESIGN.md`, `TABLES.md`, `layout.json` and the repository
`AGENTS.md` (sections 4-8) first.

## Hard rules
- Do not run Unity or the player. The orchestrator runs every Unity job.
- No git commit, add, reset, checkout, stash or push. No deletes outside the files you created.
- Blender only through `~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh script.py [-- args]` (one slot,
  6 GB cap, shared with other sessions). Keep jobs small and sequential. Cycles on the CPU for reviews, at most 16
  samples at 1280 px or smaller. The GPU and the desktop are shared.
- Other heavy Python through `~/.local/state/ward-programme/heavy.sh uv run --with ... python script.py`.
- Run long steps in the foreground (up to 10 minutes a call) and continue until finished. Never end your turn waiting
  on a background job.
- Secrets: read keys from `/home/teknetik/code/ao2/.env` inside a script only. Never print, copy or store them.
- Carl preapproved routine Meshy generation, rigging and exports for requested asset work (AGENTS.md section 5), up to
  the cap in your brief. Keep a ledger with task ids and credits. No ElevenLabs (his credits are held for voice
  retakes). fal only where a brief names a cap (Carl added $10 on 22 Nov for characters and wildlife). No other paid service except the OpenAI key for concept or texture images (at most 4 images).
- Edit only the paths your brief gives you. C# follows the file's style and must pass
  `python3 unity/tools/compile_check.py` once `Library/Bee` exists in this checkout.
- Coordinates: glTFast maps glTF (x,y,z) to Unity (-x,y,z). From a Unity-axes point (ux,uy,uz) author in Blender
  (Z up) at (-ux,-uz,uy). Prove it with a test on an asymmetric piece. Origins are on the ground at `at`; feet and
  skirts go 0.6 m below 0 because the ground is uneven.
- No sandbags. No real-world brands. No nuclear or radiation trefoils. No sameness: untouched boxes are a failure.
- Judge your own renders against DESIGN.md section 9 with a white and a mid-grey card in frame, at 1.65 m eye height.
  Fix and re-render before handing back. Report facts that contradict the brief, and what is still weak.
- Write `art/burn_zones_20261122/<your folder>/README.md` with run order, provenance, budgets and open defects.

## Asset contracts (paths under unity/AthenHill/Assets/AthenHill)

### Environment -> `Art/BurnZones/`
- `Structures/<zone id>_<structure key>.glb`: top nodes `LOD0`, `LOD1`, `LOD2` (optional), `COL_*` (low collider meshes,
  openings and routes clear, walkable ramps at most 25 degrees).
- `Structures/<zone id>_scatter.glb`: rubble, drifts, pipe fragments round the pocket, origin at the pocket centre and
  sampled to the real ground, same node names.
- `Moving/<hazard id>.glb` for every span and overhead: top nodes `Sound`, `Weak`, `Failing` (same footprint, states
  readable at 12 m by shape), `Fallen` (rubble; origin kept), `COL_Span` or `COL_Slab`, `COL_Fallen` (under 0.35 m or
  walkable). Origin at `at`, at height `y` above the ground.
- `Salvage/<node id>.glb` for every salvage node: `Body` (stays), `Work` (moves, pivot at the hinge or break), `Spent`
  (what is left afterwards). Origin at `at` + `y`.
- `Pieces/<item id>.glb` for every `piece` item id that is not a loot table: node `Piece`, origin at its centre.
- Geometry uses shared material names; write `Art/BurnZones/materials.json`:
  `{name: {base, normal, mask, emission?, emissionColor?, color?, metallic?, smoothness?, tiling?, doubleSided?, clip?}}`
  with texture paths relative to `Art/BurnZones`; mask = URP metallic smoothness (R metal, G AO, A smoothness). The
  installer builds URP Lit materials and remaps by name. No textures inside GLBs (Meshy heroes: extract them).
- `Ground/BurnMask_<zone id>.png`: 1024, linear, covers centre +/- (radius + 9) m, row 0 = max Z. R ash, G char,
  B embers, A bloom band (0 none, 0.33 glitter, 0.66 amber, 1 glass).

### Actors -> `Art/BurnZones/Actors/`, `Prefabs/BurnZones/`, `Editor/BurnActorsBuilder20261122.cs`
- `public static void Build()` makes `Prefabs/BurnZones/{CinderHound,ScavengerGun,ScavengerBlade}.prefab`, each a
  complete `FeralDroid` enemy (`organic` = true) that `DroidEncounter` can instantiate, with Health, colliders, clips,
  DroidThreat, LootSource (tables `loot_cinder_hound`, `loot_berms_scavenger`) and LOD.

### Atmosphere -> `Art/BurnZones/Atmosphere/`, `Audio/BurnZones/`, `Shaders/BurnZones/`, `Editor/BurnFxBuilder20261122.cs`
- `public static void Build()` makes `Prefabs/BurnZones/FX/<Name>.prefab` for: Fire, FuelJet (along +Y from the origin,
  2.6 m), JetPilot, FlareTip, Gas (3.6 m radius low cloud), GasBlast (one shot), HeatHaze (unit radius, scaled by the
  installer), NaniteMotes, DustFall (from the origin downward), Collapse (one shot), AshField (20 m radius, follows
  the player), EmberColumn, WorkSparks (one shot), WorkDust (one shot). Roots carry the ParticleSystem or renderer;
  no lights, colliders or scripts. Also `Art/BurnZones/Atmosphere/BurnGrade.asset` (VolumeProfile).
- `Audio/BurnZones/<name>.wav` mono 44.1 kHz: fire_loop, jet_tell, jet_loop, gas_loop, gas_blast, heat_loop, dose_tick,
  creak, collapse, ash_wind_loop, work_pry, work_cut, work_break, work_scrape, work_unbolt, piece_drop, piece_lift,
  inspect, burn_hit, responder_call, hound_alert, hound_attack, hound_hurt, hound_death, scav_hurt, scav_death.
