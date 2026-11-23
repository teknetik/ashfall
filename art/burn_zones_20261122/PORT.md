# Landing the burn zones on the main line (prepared 22 Nov 2026, night)

Nothing here is merged or committed. Carl decides whether and when it lands, after he has played the build.

## Where things are

| Place | What |
|---|---|
| `~/code/ao2-burnzones`, branch `ward/burn-zones-20261122` | Where the work was done and tested. No commits of its own: it sits on `d3bcd3ba` plus a copy of ao2's then-uncommitted armour work, plus the burn zones, the Wash crane fix and the Berms cable fix |
| `~/code/ao2-burnzones-port`, branch `ward/burn-zones-port` | A worktree made from main's `a5de6c22` with only this work's own changes carried over by `unity/port.py`. No Unity Library yet, so no scene or build there |

## What the port contains

`python3 art/burn_zones_20261122/unity/port.py ~/code/ao2-burnzones-port a5de6c22` (run from the burn-zone checkout):

- 839 new files: runtime scripts in `Scripts/BurnZones/`, the three Editor passes and two builders, art, FX, actors,
  audio, tests, the native check and the art folders.
- 25 of our edits to files main has not touched since: `PlayerCombat`, `Health`, `PlayerMotor`, `CharacterModel`,
  `CraftingModel`, `CraftingSession`, `DroidEncounter`, `FeralDroid`, `WorldInteractable`, `LootBook`, `NativeQa`, the
  save data, `Controls.inputactions`, `CityHUD.uss`, `BermsGroundV3.shader`, `BermsVarietyGround.mat`, `CityCatalog`,
  `WardCrafting`, two test files, `EDITING.md` and three QA tools.
- `GameSession.cs` merged three-way with main's version: no conflicts.
- Not carried: the scene (rebuilt by the passes below), evidence and builds. Three files that main already has in its
  own form (the armoury interior script and the field-vest notes) were left as main has them.

Compile check of the port (Roslyn replay with the burn-zone checkout's Bee response files): runtime, Editor and Edit
Mode tests all compile, including main's newer `WardArmouryPass20261122.cs` and `TalkSightTests.cs`.

## To land it (needs Unity in the port worktree)

1. Disk: a fresh Library is about 28 GB; `/home` had 69 GB free on 22 Nov. Do a full import with `-nographics`.
2. Re-run `port.py` first if the burn-zone checkout changed after this note. A file merged before is not merged again:
   restore it from main (`git checkout -- <file>`) and re-run, or merge it by hand.
3. Data: `python3 art/burn_zones_20261122/apply_data.py` (idempotent; the catalog files are already carried, this only
   confirms).
4. Scene, in this order, each through the shared lock and memory cap (`art/burn_zones_20261122/unity/run.sh` with
   `PASS=<EditorClass>`, or the install scripts):
   - `BurnZonesPass20261122 --steps survey,assets,install,verify` (survey first: main's scene has moved)
   - `art/wash_crane_20261122/install.sh` (collapse the scrapyard crane)
   - `art/berms_cables_20261122/install.sh` (ground the cable sites)
   - check that `layout.py` still reports 0 problems against the fresh survey; if a site moved, re-run
     `layout.py`, `environment/` (`ground.py`, `build.py`, `validate.py`) and the install.
5. Edit Mode tests, a clean build (never seed `Library/PlayerDataCache` or a build from another checkout), the capped
   load check, `check_burn_zones.py` (all five phases) and `regress.sh`.
6. Commit on `ward/burn-zones-port` and merge into the main line only when Carl says so.

## Known interactions with main

- Main's walk-in Repairs armoury (`f6650e29`) changed the city-loop route; the old 30 Sep city-loop runner loads the
  main checkout's tools by absolute path. Use `art/burn_zones_20261122/unity/run_cityloop.py` in whichever checkout
  you test.
- The death rule (gear lost outside Ward) changes existing checks: gunner separation and next-level enemies now call
  the development-only `heal` bridge command and report the healing they needed.
- Armour phase 0 (25 % damage floor, armour built not bought) is on main and was in the tested tree, so balance
  numbers carry over.
