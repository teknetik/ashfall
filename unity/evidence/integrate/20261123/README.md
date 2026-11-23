# Integration batch, 23 November 2026 (`ward/integrate-20261123`)

One branch holding `ward/next-level` (armour crafting phases 2-3, Steady Hands benches), the back loadout (1391f34e) and
the burn-zones port (e5ac3da4). This batch re-ran the scene passes on the merged scene, ran Edit Mode, made one clean
development build and ran the native checks on it. Worktree `~/code/ao2-integrate`; nothing pushed.

## Setup

| | |
|---|---|
| Unity | 6000.6.0f1 (f7f8ed4d1e24), URP 17.6.0, glTFast 6.20.0, Linux x86-64, OpenGL Core player |
| Machine | RTX 3060 12 GB (driver 615.78.08), 32 GB RAM, shared with the desktop; QA display :5, 1920x1080 |
| Wrappers | `~/.local/state/ward-programme/integrate-20261123/` (`pass.sh CLASS STEPS TAG`, `editmode.sh N`, `build_to.sh NAME`, `native_check.sh NAME SCRIPT BUILD [ENV=..]`, `sheet.py`) on the shared Unity lock and Blender slot, memory-capped |
| Build | `unity/AthenHill/Builds/batch-integrate-1` (clean: no PlayerDataCache, BuildPlayerData or build seeded), made at 3759181e (scene and assets final; later commits change QA scripts only) |
| Logs | `passes/*.log`, `editmode/`, `build/`, `native/<name>.out` and `native/<name>/` (logs and frames are not committed; report.json files are) |

Before the passes: the worktree had none of the gitignored art inputs (`art/**` non-text files: work/ outputs,
heightfields, `out/*.glb`). They were filled by reflink copy without overwriting tracked files: the three burn-zone art
folders from `~/code/ao2-burnzones`, `art/back_loadout_20261122` from `~/code/ao2-packs`, everything else from
`~/code/ao2`. `PORT.md` existed only (untracked) in the burn-zones checkout; it and `unity/port.py` are now committed.
The uv cache had lost numpy and python-xlib after the 06:53 reboot and was refilled once online.

## Scene passes (all `-nographics`)

| Pass | Result |
|---|---|
| `BurnZonesPass20261122 --steps survey` | 128 markers, 4,512 solids (same counts as 22 Nov); `layout.py` against it: 0 problems, layout.json unchanged |
| `BurnZonesPass20261122 --steps assets,install,verify` | assets 0 missing, installed 0 missing, verify PASS 0 problems (Cinderline 206,627 LOD0 tris, 63 renderers, 20 colliders, 88 particle systems, 1 light; Bloomworks 214,068 / 70 / 22 / 79 / 2) |
| `art/wash_crane_20261122` (collapse.py, then `WashCranePass20261122 install,verify`) | verify PASS, open 67/81 (as on 22 Nov) |
| `art/berms_cables_20261122` (ground_cables.py, then `BermsCablesPass20261122 install,verify`) | verify PASS (6 strands a site, highest 0.091 m) |
| `BackLoadoutPass20261122 --steps import,install,cameras,verify` | import copied 0 files (assets already equal `out/`); verify PASS (9 fits, 7 modules); scene diff against the pre-pass scene: 210 added, 3 changed, 0 removed, PASS (`backloadout-scene-diff.json`) |
| `VestBenchPass20261122 --steps selftest` | `{"failed":0,"scenarios":11}` |
| `art/armour_crafting_20261122/phase3/step3/install.sh verify` (Torr's benches) | verify ok, with the same three OPEN notes as before (reach wider than the bench top on both benches; vest height on the post unchecked) |
| `WardArmouryPass20261122 verify` | **FAILED**: "Torr's session wiring changed", "review cameras". Pre-existing: the same two problems on next-level's own scene (8c9a2348) before any pass ran. The check asserts `!agent.workbench`, written for phase 1, and phase 3 gave Torr his armour bench. Not changed here (`passes/armoury-verify.json`) |

The burn-zone `assets` step also changed ported assets: it is the first Unity import of the burn zones' last art round
(22 Nov 21:40-22:02, after the bz4 build): the new `BZ_Worn` material, stronger crystal and glass emission,
`mipMapsPreserveCoverage` on the decal atlas, and re-baked actor clips and prefabs. That round had never been seen in
Unity before this batch.

## Edit Mode

749/750. The only failure is the known `AssemblyBenchTests.APartHeldInPlaceWillNotComeAndShowsWhatHoldsIt`. The test
run deletes `Assets/Resources/PerformanceTestRunInfo.json`/`...Settings.json` and drops `SENTIS_ANALYTICS_ENABLED`
from ProjectSettings; both were put back from git (the build does the same deletion).

## Build

`batch-integrate-1`: Result Success, 346 s, anon peak 12.4 GB + 7.5 GB own swap (MemoryHigh 14G / Max 20G / swap 8G).
Capped load check (`art/burn_zones_20261122/unity/loadprobe.sh`, 9 GB no swap): anon plateau 5,355 MB at the menu
(bz4: 5,199 MB), no runaway allocation.

## Native checks on `batch-integrate-1`

| Check | Result | Notes |
|---|---|---|
| City loop (`art/burn_zones_20261122/unity/run_cityloop.py`) | **PASS** | third attempt. 1st: killed by the watchdog on an NVIDIA "can't alloc VA space" (NV_ERR_NO_MEMORY) line, system VRAM 11.3 GB; 2nd: player stopped updating after the flask purchase while a Chrome core dump was being written (no exception in Player.log) |
| Range tutorial (`check_checkpoint.py`) | **10/10** | |
| `check_burn_zones.py`, all five phases | **72/76**, then hazards+stakes+threats **45/45** after the fixture fix | first run: salvage 22/22, hazards 19/22, stakes 14/14, threats 7/8, look 10/10. The 4 failures were the fixture save without a belt (pistol not drawable, medkit with no pouch) |
| `capture_back_loadout_native.py` | **29/29** | |
| `check_home_journal_native.py` | **38/38** after two check fixes | first 36/37 (see below), then the door walk 37/38 twice |
| `check_field_supply_native.py` | **25/25** | |
| `capture_loadout_native.py` | **72/72** | |
| `check_rifle_quest.py` | **41/41** after the order index fix | first 15 checks, 3 failures (see below) |
| Vest job (`check_vest_bench_native.py`, job) | **194/194** after the fixture fix | first 191/194 ("pistol drawn at the firing line") |
| Rough repair (`check_vest_bench_native.py`, rough) | **61/61** | |
| Steady Hands whole job (`check_steady_hands_bench.py`, BENCH_REAL=1 BENCH_FULL=1) | **288/288** | fixture given the belt before the run |
| Armoury (`check_armoury_native.py`) | **5/5** | |
| Berms expansion (`check_berms_expanse.py`) | **8/8** | from the burn zones' `regress.sh` set |
| Gunner separation | **8/8** after the fixture fix | first: "pistol drawn with 2" failed; worst pair 2.12 m |
| Next-level enemies | **42/42** | fixture given belt and sling before the run |

### Check fixes committed (QA scripts only, no game change)

- Fixture saves made before the back loadout have no belt, so the pistol has no holster and hotbar medkits no pouch.
  `check_burn_zones.py`, `check_vest_bench_native.py`, `check_steady_hands_bench.py`, `check_gunner_separation.py`,
  `check_next_level_enemies.py` now give the colonist the starter webbing belt with holster, med and cell pouch (the
  next-level fixture also the rifle sling), as the back loadout did for `check_home_journal_native.py`.
- `check_home_journal_native.py`: it quit in the Berms and expected Continue to wake at the bunk; since the burn zones a
  run quit outside Ward resumes where it stood (`Expedition.Resume`, by design). It now comes home first and asserts
  it. Its door walk stopped 0.5 m short of `home_inside`, on the edge of the inside zone (2 of 3 runs failed while the
  frame showed the colonist inside in first person); tolerance 0.25 m.
- `check_rifle_quest.py`: armour phase 2 made `order_nothing_off_the_shelf` the second field order, so Long Arm is
  index 6, not 5 (pre-existing on next-level, not merge breakage).

## Defects and open points

1. **Game rule interaction, not fixed (design call).** A knock-down outside Ward takes the webbing belt, its holster
   and pouches (`BurnRules.cs` `KeepEquipped` keeps implants, issue pistol, issue pack and toolkit only), and
   `CarryMounts.GrantHolster` never re-issues once `carry:holster` is set. Afterwards the issue pistol cannot be drawn
   ("Your sidearm is packed away") until the player buys a belt (12) and holster (8). Seen in the first rifle-quest
   run: the new colonist was knocked down in the primer's depot fight and lost `webbing_belt`, `belt_holster`,
   `belt_med_pouch`, `belt_cell_pouch`, so the primer fight could not finish. The rerun passed only because he was not
   knocked down. Options: keep the starter belt and holster as issue kit, or re-issue the holster with the issue
   pistol after a death.
2. `WardArmouryPass20261122 verify` fails on next-level's own scene (stale phase-1 guard, see above).
3. Cinderline gate-side approach: a plain untextured dark box on the sand in `look-cinder-from_gate-day` (also in the
   burn-zones checkout's bz4 frame, so it predates the merge).
4. Burn-zone actor close-ups (`look-*-hound-*`, `-scavenger-*`) are crowded by orange worker droids in front of the
   camera; hounds and scavengers are small or partly hidden. Frames are usable for presence, not for judging the models.
5. Look-phase frame times (single runs, not an alternating A/B): Cinderline within about ±0.9 ms p50 of bz4; Bloomworks
   0.1-5.9 ms faster than bz4 in 13 of 19 views (bz4 ran with other load; not a measured improvement). Slowest views:
   Bloomworks catwalk 17.7 ms (day) / 18.9 ms (night), camp night 18.8 ms, Cinderline gantry/west about 16-16.8 ms,
   live fight in the Cinderline 19.0 ms p50 (50.9 fps).
6. No frame-time A/B of this build against a previous build was run.

## Frames looked at

- Back loadout (`native/capture_back_loadout/run`): field backpack, frame pack, patrol pack and assault ruck from back
  right and right; ruck from behind with MOLLE pouches and scabbard; plate carrier with backpack at 20:30; ruck in a run
  cycle; first person looking down. The ladder reads clearly, holster on the right hip, nothing floating. The
  burn-zone "OUTSIDE WARD · CARRIED GEAR AT RISK" panel and Ossa's radio warning appear in the same frames.
- Burn zones (`native/burn_zones_report/look-*`): Cinderline flare stack burning, pump hall, fuel line with fires,
  gantry, night stack and smoke; Bloomworks tower, glowing cyan crystal core and vat, tanks at night, camp, player on
  the catwalk road. All render with materials; one placeholder box (point 3).
- Armour (`native/armour_armoury`, `native/armour_vest`): armoury bay, Torr at 20:30, porch with the colonist's
  backpack, the vest bench from above in use. All normal.
- Sheets: `sheets/*.png` (not committed).
