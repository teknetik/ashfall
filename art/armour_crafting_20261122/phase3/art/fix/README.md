# Phase 3 art onto Torr's benches: heat glow, the crack, surfaces, sources (23 Nov 2026)

Prepared offline. Nothing here has run in Unity. Run `art.sh` (the coordinator runs it).

## What changes

| Item | Where | How |
|---|---|---|
| **The crack (open problem 2)** | `../vest/build.py` (re-baked) | `vest_cracked_plate` is now a sound plate (same node, pivot, outline and material as the back plate; its old rivets are plain steel). The crack, its bright torn lips and the proof dent are a child mesh `vest_cracked_plate_crack` under it. It is not a part, so parts.json and layout.json are unchanged. |
| | `VestBenchPass20261122` `prefabs` (`DressArt`) | Switched off (`SetActive(false)`) on the vest job's bench, left on on the repair's. It goes with the plate when the repair bins it. |
| **The heat (open problem 1)** | `Scripts/Assembly/AssemblyParam.cs` | The glow drives `_BenchEmission` when the renderer's material has it (the Bench Surface, whose `_EmissionColor` is the hover rim), otherwise `_EmissionColor` (greybox stand-ins on URP Lit; the Steady Hands schematic rows are greybox, so they are unchanged). The property is picked once per param. |
| | `../armourfix/build.py` (re-baked) | The coals carry an ember map again (cavity mask, full colour: `M_armourfix_emissive`). |
| | `VestBenchPass20261122` `surfaces` | That material is made with `_EMISSION` and the map, but `_BenchEmission` black: dark when cold. `ResetAsFound` sets heat 0, and the bellows Window drives it to 1 (`glow_color` 1.9, 0.6, 0.15). |
| **Bench Surface materials** | `VestBenchPass20261122` new step `surfaces` | One per GLB material in `Art/Bench/{Vest,Armourfix}/Materials/`, filled as the Steady Hands integration fills its own (`integration/look.json` surface numbers). `prefabs` puts every vest and armourfix renderer on them. Torr's benches have no BenchLook to do it at runtime (Brann's BenchLook is bound to `station_field_fabricator`). |
| **Source switch** | `VestBenchPass20261122` `Spec` | `vest` and `armourfix` come from `Assets/AthenHill/Art/Bench/<Family>/<family>.glb` (refuses if `../install.sh` has not run); fixtures and tools stay greybox. Default steps `greybox,recipes,surfaces,prefabs,selftest`. The `audio = ...` line (Torr's tables) is unchanged; `apply.py` refuses if it would change. |
| **Tests** | `Tests/Editor/ArmourBenchArtTests.cs` | Heat lights `_BenchEmission`, not the rim, and goes dark at 0. A stand-in still glows through `_EmissionColor`. The crack is on the repair's prefab only. Both prefabs: 50 art parts on the Bench Surface, coals with an ember map and `_BenchEmission` black, and the heat param bound to `_BenchEmission`. |
| **Install** | `../install.sh` | GLB and parts.json into `Art/Bench/{Vest,Armourfix}/`, a GLB `.meta` with fixtures.glb's import settings, and `installed.json` for `--rollback`. |

`apply.py` patches both copies of VestBenchPass identically. It is idempotent (`--check` exits 0 when applied) and stops
before writing if an anchor is not found once. It was applied to a sandbox copy of the tree, re-checked and compiled
offline: runtime, editor and Edit Mode tests all OK.

## The chain: `art.sh`

1. Wait until no Unity, no other phase script and no held Unity lock.
2. Inside the lock:
   - `validate.py`;
   - `install.sh`;
   - `apply.py` then `apply.py --check`;
   - `compile_check`.
3. Under guard, VestBenchPass `surfaces,prefabs,selftest`:
   - the Steady Hands scene, prefabs and recipe are compared with a backup and put back if they changed (as phase3a);
   - greybox mesh re-saves are noted;
   - it needs the `surfaces` result, both `crackShown` values and `selftest failed:0`.
4. `step3/install.sh verify`. Only if that fails (the rebuilt prefabs dropped the instances' overrides), `install.sh install`
   re-places both benches; it replaces what it made and verifies.
5. Edit Mode via `seq.sh tests armour-p3art`; only `AssemblyBenchTests.APartHeldInPlace…` may fail.
6. Build `sh-armour26` through `build_gated_tight.sh`, with up to three tries; each try waits for the game to close and
   retries on rc 137.
7. Natives: vest (job), rough, steady, armoury.

Evidence goes to `unity/evidence/armour_crafting/20261123/art/`, and dated lines go to `PROGRESS.md`.

## Unresolved, or not checked

- **Untested in Unity.** These have not been tried there:
  - Bench Surface on glTFast-imported vest and armourfix materials;
  - glTFast's names for the crack node and the coals' two submeshes;
  - the bot on real-art surfaces (`SurfacePoints` replaces the greybox boxes, as on Brann's real bench).

  The selftest and the natives are the test.
- **Bench re-place.** If the rebuilt prefabs do drop the scene instances' overrides, step 3's installer re-places them.
  Its `install` also backs up the scene (`step3/rollback/`). Nothing else in the scene is touched.
- **Driven glow.** An emissive material on a glowing part is drawn cold. If one were shared with a part that is not lit,
  that part would stay dark. Today the only emissive material is the coals' own.
- **Heat colour.** The heat glow's colour and level (`glow_color` × the ember map) have not been seen. Tune
  `glow_color` in `data/armourfix.parts.json` (it is copied into the art's parts.json by `write_parts`) after the playtest.
- Open problems 3 to 5 (bend, boxy laid-open vest, texel density) are left for Carl's playtest.

## 04:01 run: `surfaces` failed, fixed (23 Nov 04:20)

- **Cause.** The coals' node carries two materials: the ash bed on `M_armourfix` and the lumps on `M_armourfix_emissive`.
  The first `surfaces` counted every material on a glowing part as driven, so the plain `M_armourfix` tripped its own
  "no emission map" rule. The import was right: `surfaces-failed.json` shows `M_armourfix_emissive` made with
  `drivenByParam: true` and `M_armourfix` plain.
- **Fix** (`apply.py`):
  - A material is drawn cold only if it is emissive and on a part its param lights.
  - A glowing part must have at least one emissive material.
  - A cold-drawn material may not be used by a part the param does not light.
  - The 04:00 run's version of the block is upgraded in place (`ART_BLOCK_V1` -> `ART_BLOCK`).
  - The test is unchanged: exactly one ember material on the coals, drawn cold, heat bound to `_BenchEmission`.
- **Checked offline:**
  - on a copy of the tree as the 04:00 run left it (upgrade path) and on a reconstructed pre-patch copy (fresh path);
  - both give the identical `VestBenchPass`; `--check` is clean afterwards; both copies match; the compile check passes.
- **Left by the failed run** (all redone or harmless on the next run):
  - **Install:** the installed files read "same" on re-run.
  - **`AssemblyParam` and the tests:** applied, and stay as they are.
  - **`VestBenchPass`:** the old block; the next `apply.py` upgrades both copies.
  - **Materials:** three made in `Art/Bench/{Vest,Armourfix}/Materials` (`M_vest`, `M_armourfix`, `M_armourfix_emissive`);
    `surfaces` loads and refills them.
  - **Not touched:** the prefabs (still 01:58), the Steady Hands files (art.sh compared them and put back any that changed)
    and ProjectSettings (no diff).

## Torr's benches on the real Steady Hands fixtures and tools (`sh_real.py`, `sh_real.sh`; 23 Nov, prepared, not run)

**Why they were greybox.** Phase 3 step 2 built Torr's benches as a first greybox pass. `VestBenchPass.Spec` set every
family to `"greybox"`, and `make_data.py` copied the Steady Hands stand-in layout ("reuses the Steady Hands fixtures and
tools families as they are"). Nothing was missing from the real families:
- every tool tag the two jobs ask for exists as a real tool: `tool:drill`, `file`, `mallet`, `pick`, `pliers`,
  `punch`, `scribe`, `snips`. There are no tongs, awl or rivet set; those were only in DESIGN 1.4's armourfix list;
- every fixture they touch is real: bin, vise, vise_jaw, vise_screw, workmat, partsmat, worksurface.

Scale and placement agree. The real mats stand at the stand-ins' x and z with no rotation. The only differences are:
- the origin is the underside instead of the top;
- the work mat is 1.5 mm thicker (top 7.5 mm).

The one data gap is that the 11 vest-only places per job on the two mats had no `real` variant. The 32 places the vest
layout copied from Steady Hands already carry theirs.

**What `sh_real.py` changes** (idempotent, `--check`; it leaves `apply.py` clean):
- **`data/layout.json`:**
  - The 22 mat places (11 per job) get `real: {when: fixtures, pos: [x, real top + stacking, z], rest_on: true}`.
  - x is not mirrored: the Steady Hands mirroring fits Brann's printed pistol outlines.
  - `make_data.py` would drop these if it were re-run; the chain re-applies them.
- **`VestBenchPass` (both copies):**
  - fixtures and tools come from `SteadyHandsSource()`, which follows `art/steady_hands_bench_20261120/data/sources.json`,
    as Brann's bench does;
  - `DressArt` puts them on the integration's own Bench Surface materials, using `__lamp` for the bench lamps and plain
    instead of the wipe variants (no BenchLook masks on Torr's benches);
  - it refuses any stand-in other than the eight schematic rows, and reports them as `standIns`.
- **`Tests/Editor/ArmourBenchSteadyHandsTests.cs`:** every real fixtures/tools part is on Bench Surface in both prefabs,
  and the stand-ins are exactly the eight rows.

**`sh_real.sh`** is `art.sh` with these additions:
- runs `sh_real.py` after `apply.py`;
- guards Brann's re-bound clips (`Data/Assembly/Clips/fixtures__*`, `tools__*`; the stop restores them);
- uses its own evidence folder (`20261123/shreal`) and Edit Mode tag (`armour-p3sh`);
- builds `sh-armour27`;
- runs the same four natives.

**Still greybox after this:** `fixtures.schematic_r0`..`r7`, the eight stage-row strips of the schematic board. They are
stand-ins on Brann's real bench too: the real fixtures model has `schematic_s0..s7` params and `schematic_marks`, not the
rows. On Torr's benches they never light, because the session lights `<schematic>_<stage id>` and the vest's stages are
`v0..v8` and `f0..f1`.
- **To make them real for Brann:** add eight thin emissive strips to `steady_hands_bench_20261120/fixtures` (kit
  `F3.build_schematic`), re-bake fixtures, then re-verify Brann's bench (sight, selftest, natives). About half a session,
  and it touches Brann's bench.
- **Better for Torr:** an armourfix stage card (`armourfix.schematic` with rows `v0..v8` / `f0..f1` and its own params),
  plus `StationRoles.schematic` on Torr's benches pointing at it. That is a small Blender part, a data change in
  `make_data.py`, and a re-run of this chain.

**Fixtures the vest jobs never use go home `"gone"` on Torr's benches** (coordinator's decision, 23 Nov; in `sh_real.py`,
same build):
- **Gone (38 per job):**
  - board, board_clip_a/b, schematic, schematic_marks and the eight stand-in rows `schematic_r0..r7`;
  - cradle, dish, holster, jar, pad, tray;
  - lamp, lamp_arm1/2, lamp_head, lamp_turret;
  - mouldrack, mould_b/c, mould_tang, mould_charge;
  - press with its gauge, lever, ram, slug and vents;
  - tester with its lamp and probes.
- **Kept:** bin, vise_base, vise and every vise_* part, workmat, partsmat, worksurface, and every tool.
- **Checked:**
  - `steps.json`: both jobs name only bin, vise, vise_screw and the vise_jaw param.
  - The layouts' places: no place on a removed fixture takes a vest, armourfix or tools part (the dish's `*` slots and the
    press's mould seat take Brann's parts only), and no home points at one.
  - The native scripts name no fixture at all.
  - `sh_real.py` refuses to write if any of this changes (probed: it catches bin, vise_screw and workmat).
- **Camera shots** (`mat` frames the pad, `parts` the dish, `tray` the tray) are framed by the kit builder at build time,
  with every part present, so every camera stands where it did. "gone" only switches the parts off when the bench resets.
- **Device lamps** in the layout (tester_lamp, press_vents, lamp_head) go with their devices; SetLamp on a part that is
  switched off is harmless. The bench work light is a scene light.
- **Gone places can't catch a dropped part:** a gone fixture's places switch off with it, and the place search skips
  inactive markers (`AssemblyBench.cs:352`).
- **`ArmourBenchSteadyHandsTests` now checks:**
  - every kept fixture and every tool is a real model on Bench Surface, and none of them goes home "gone";
  - every other fixtures part goes home "gone";
  - with the rows gone, nothing a player sees on Torr's benches is a stand-in.

**Still to look at in the frames:** the vest plates in the real vise. The `#vest_*` vise places have no base place, so a
plate sits at the real `seat_work` mark itself, as it did on greybox. Check stage v4.

## 06:02 run: selftest 2/11 failed, fixed (23 Nov 06:40)

- **Cause.** It was not the 22 mat places: those sit mid-bench. The vest's **entry places** were laid out among the
  greybox tools, and the real tools rest elsewhere.
  - `place.entry.backing_front` and `backing_back` at (-0.9, 0.5) lay the two backings on the real snips and drill. The
    bot's click for the snips (v2.cut_front) took `vest.backing_back`.
  - The webbing entries at (0.95–0.99, 0.48) lie on the opened roll's strippers and cutters.
  - The three stock entries are 22 mm from the flat file.
  - Brann's soldering third hand (`tools.thirdhand`, not used by either job) stands over the work mat's back right corner,
    under the laid-open vest, the back plate and stock B.
- **Fix (in `sh_real.py`):**
  - **Entries moved to the bench's free back corners:** backings stacked at (-0.40, -0.20); webbing at (0.52 / 0.56,
    -0.28); buckles at (0.64 / 0.68, -0.33); stocks from z 0.06 to 0.04.
  - **`tools.thirdhand` goes home "gone".** Every other tool stays.
- **New offline checks** (`sh_real.py` refuses to write if either fails, in both jobs):
  - `tool_clearance`: no vest or armourfix part lying at any resting place comes within 30 mm (top view) of any tool at
    rest. Loose tools are at their own rest pose; the roll's tools are in the roll at the roll's real entry place. Places
    on fixtures use the real poses.
  - `fixture_clearance`: no entry place lays a part on a kept fixture or an armourfix part.
  - On the 06:02 layout they report 48 conflicts. After the fix there are none; the closest any resting place comes to a
    tool is 42 mm (the stocks).
- **The test** now expects `tools.thirdhand` to go home "gone", like the unused fixtures.
- **Left by the 06:02 run:**
  - Torr's two prefabs were rebuilt on the real fixtures and tools (06:02, the failing layout); the next run rebuilds them.
  - The chain stopped before `step3/install.sh verify`, so the scene's bench instances were not checked against those
    prefabs. The next run verifies them, and re-places them if needed.
  - The Steady Hands scene, prefabs, recipe and shared clips compared unchanged.
  - `layout.json`, both VestBenchPass copies and the test file hold the 05:34 sh_real. The next run's `sh_real.py`
    rewrites `layout.json` and the test only; VestBenchPass is unchanged.
  - `sh-armour26` is untouched.
