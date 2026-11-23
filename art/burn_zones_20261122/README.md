# Outer Berms burn zones (22 November 2026)

Two pockets of burnt industry from the Fall, west of the West Gate: **the Cinderline** (tier 2, 81 m out) and **the
Bloomworks** (tier 4, 291 m out). Goal and rules: [DESIGN.md](DESIGN.md). Coordinates, interactions, hazards,
encounters and recipes: [TABLES.md](TABLES.md).

Branch `ward/burn-zones-20261122`, checkout `~/code/ao2-burnzones`, made because `~/code/ao2` had other live sessions
and uncommitted work. The checkout started as a copy of that working tree, so it also carries the armour economy
phase 0 changes that were uncommitted there.

## Run order

    uv run --offline --with numpy --with pillow python layout.py     # layout.json, layout-check.json, work/plan.png
    python3 doc_tables.py                                            # TABLES.md
    python3 apply_data.py                                            # items, recipes, loot tables (idempotent)
    environment/ atmosphere/ actors/                                 # each has its own README
    unity/run.sh steps TAG assets,install,verify
    unity/run.sh tests TAG
    unity/run.sh build NAME                                          # Builds/batch-NAME in this checkout
    unity/native.sh batch-NAME TAG unity/tools/check_burn_zones.py ATHEN_BURN_EVIDENCE=<new dir>
    unity/lookbook.sh batch-NAME TAG
    BASE_BUILD=<earlier build> unity/regress.sh batch-NAME TAG

Rollback and A/B: `unity/run.sh steps TAG toggle:off` (and `toggle:on`).

## Decisions taken

| Decision | Why |
|---|---|
| Death takes the pack, worn armour, rifle and upgrades. Issue pistol, issue pack, toolkit, keys, implants and credits stay | "loss of carried gear/salvage" without a dead end for a player with nothing |
| Quit-and-Continue, R and gate shuttling no longer escape a run | each defeated the death rule |
| Passive recovery stops at 35 % outside Ward (not during the primer outside pockets) | the player regenerated 8/s everywhere, so limited healing meant nothing |
| Wildlife is a hound pack | Carl: "Scary wild dogs or something" |
| Raw parts are `berms_part`, processed at the bench, not bought by traders | follows the catalog's convention and keeps crafting as their use |
| Pockets sit on the current scene's survey | the first Bloomworks site, chosen on an older survey, stood on outcrops |
