# Armour phase 3 step 3: Torr's bench goes live, and the proof post goes up

23 November 2026. DESIGN.md section 6, step 3 (with the post from step 5, so the vest can be proved on the stand-ins).
Written, compiled on a sandbox copy, **not run**: nothing here has touched the scene, Unity or the player yet.

After this, Torr's "Let's build it." opens the vest job on his bench in the Repairs room. A vest that cracks at the
proof post sends the order to Repair, and his "Show me the plate." opens the plate repair on the same bench.

## Files

| File | What it is |
|---|---|
| `runtime.py` | Runtime patch for more than one bench in the scene (below). `--check` exits 0 once applied. Idempotent. |
| `ArmourBenchInstall20261123.cs.txt` | Editor pass: install, verify, rollback. `install.sh` copies it to `Assets/AthenHill/Editor/`. |
| `install.sh` | `install` (install + verify), `verify`, `rollback`. Guard, lock, backups inside the lock, never while Carl plays. |
| `check_vest_bench_native.py` | Native check: Torr's dialogue, the whole vest job by mouse, the proof (`VEST_SCENARIO=job` and `rough`). |
| `state.json` | Written by the pass: what the scene had before (Torr's workbench, the station's state, the landmark) and `installed`. |
| `rollback/` | Written by install.sh: the first scene before install, a scene and state copy per run. |

## Run order

Each step should end green before the next. Unity steps go through the shared lock and the guard.

1. Steps 1 and 2 are green (apply.py, fix1.py, qa_saves.py, the two stand-in prefabs and recipe assets). The armoury pass
   must be installed and verified as phase 1 left it.
2. `python3 art/armour_crafting_20261122/phase3/step3/runtime.py`, then `python3 unity/tools/compile_check.py`, then the
   Edit Mode suite under the lock. The Steady Hands bench tests (`SteadyHandsCraftTests`, the bench bot) should not change.
3. `art/armour_crafting_20261122/phase3/step3/install.sh install`. It refuses without runtime.py, copies the pass in,
   compile-checks it, runs `install,verify`, and prints `rc=` and the log. The evidence goes to
   `unity/evidence/armour_crafting/20261123/bench/verify.json`.
4. Build the player. The native checks need it.
5. Steady Hands is unchanged: `check_steady_hands_bench.py` (default and `BENCH_REAL=1`), plus the full 288/288 run.
6. `check_vest_bench_native.py` with `VEST_SCENARIO=job`, then with `VEST_SCENARIO=rough`, through `native_check.sh`
   as the file's docstring shows.
7. Re-run the armoury verify only knowing it now fails on purpose (see the risks).

To take it out: `install.sh rollback`. It removes what the pass made and puts the station back to inert from
`state.json`. Then `runtime.py`'s changes come out with git, if wanted. The scene from before the first install is in
`rollback/first/AthenHill.before.unity`.

## What the pass does

- **Benches.** It makes `VestBenchStandIns` and `VestServiceBenchStandIns` children of "Repairs armoury interior", named
  "Armour bench (vest)" and "Armour bench (plate repair)".
  - Both sit on Torr's bench top and use the same table. The surface point is centred on the record's bench box
    (`repairs.json` interior, shop-local x -0.6, z -5.4) at the top's height of 1.42.
  - Both face the bench front (the shop's rotation; the prefab's +z, where its cameras are, is the player's side).
  - Each instance's `stationId` is overridden to `station_armour_bench` (the prefabs still say
    `station_field_fabricator`).
  - Each is `secondary`, and each one's `sharesTable` names the other. The repair is `partsOnlyWhenOpen`.
  - Both join the room's `InteriorLighting.interiorRoots`.
- **Station.** "Armour bench station" (from the armoury pass) is made active and its marker enabled. Its
  `WorldInteractable` stays disabled, so the bench has no E prompt and only Torr opens it. It becomes Torr's
  `NpcAgent.workbench`, which his `fabricator` choices use.
- **Guidance.** A `FieldOrders` guidance target `armoury_bench`, labelled "TORR · ARMOUR BENCH", is placed on the station.
  It is where `stationGuidance` already sends `station_armour_bench`.
- **Cameras.** The bench shots are the prefabs' own `cam_bench_*`, 15 each. Two review cameras are added:
  `cam_armour_bench_job` and `cam_armour_bench_torr`.
- **Proof post.** It is a scene root, "Warden range proof post", at (-77, ground, 5.5), facing the vest order's firing
  line.
  - It is made of a foot, an upright, a crossbar and a backboard, all greybox in WardConcrete.
  - It has `Health` (max 100000, aim point at the backboard's centre) and `ProofPost` (wired to orders, crafting and the
    player, for `field_vest` in `armour_chest`).
  - Its "Shown vest" is a copy of `TS_FieldVest.glb` with its colliders removed. It starts inactive, and ProofPost shows
    it while the proof is due.
  - `cam_proof_post` sits at the `checkpoint_firingline` landmark at eye height (1.75 m, as `cam_checkpoint_plate*`).
    There is also a landmark `proof_post`, 2.5 m in front of the post.
- **Re-runs.** The pass replaces what it made.
- **Refusals.** It refuses a scene it does not know:
  - no armoury, or the station not as the armoury left it;
  - a live station, or a Torr workbench, that it did not set;
  - objects of its own in the scene without `installed` in state.json;
  - the three range plates not where OuterBermsInstaller put them;
  - Steady Hands not as installed;
  - something already standing where the post goes;
  - a post spot that fails the range clearance.

### Range clearance (install refuses, verify fails)

The post must:

- be at least 6 m outside the firing line (radius 4), and at least 3 m from each plate;
- be at least 1.2 m from every lane from the firing line to a plate, sampled from the centre, the landmark and eight
  points at 0.9 of the radius;
- leave no shot at the post, extended 15 m past it, within 1.2 m of a plate or within 1.5 m of Ossa.

In addition:

- the backboard must be the first thing a line from the firing eye meets;
- each plate must still be the first thing its line meets, so the range primer still works.

By the numbers, the post spot passes. The nearest lane, from the south edge of the line to plate 1, is 4.6 m away, and
the post is 8.1 m outside the line. Whether the terrain or a berm is in the way is only known when Unity runs the
raycasts.

### Verify also checks

- Torr's `talkNeedsSight` is still on, and no one else has it.
- Torr's `torr_ready` and `proof_repair` nodes have a `fabricator` choice.
- **Brann's bench is the only live Steady Hands station.**
  - There is exactly one live `station_field_fabricator` marker.
  - The scene has three bench sessions, and the only non-secondary one is "Steady Hands bench".
  - Brann's workbench is still his.
  - The tutor and the bench look are bound to `station_field_fabricator`.
- Every `cam_bench_*` of both benches is inside the room and has a clear line to the work surface.
- The surface is on the bench top, within 1 cm.

## Why runtime.py (design choices to check)

The scene had one `AssemblySession`. Three in one scene broke four assumptions:

1. **Opener.** Each session's `Start` replaced `CraftingSession.AssemblyOpener`, so the last bench to start would have
   been the only one that opens. Each session now keeps the opener it found and passes on any station or recipe that
   is not its own.
2. **Which job opens.** Both armour jobs share `station_armour_bench`. A session now opens only for
   `GameSession.ActiveAssemblyRecipe`, which every path into Assembly sets through `OpenAssembly`.
3. **`AssemblySession.Current`** (the QA snapshot, `dev.assembly.*`, the tutor) was whichever session was enabled
   last. A `secondary` session takes it only when its job opens. Every session takes it on open. So
   `dev.assembly.open` in the Steady Hands checks still finds Brann's bench.
4. **The tutor and the look.** `BenchTutor` drove whatever `Current` was, so Brann's guided-job lines would have played
   at Torr's bench. `BenchLook` took the first `AssemblyBench` it found. Both get a `stationId` field defaulting to
   `station_field_fabricator`. The existing scene components pick that default up without a scene change.

Two jobs on one table: `sharesTable` hides the other job's children (except its camera root and surface point) while
this one is open. `partsOnlyWhenOpen` keeps the repair's parts hidden until its job opens. Only what the session hid is
shown again. Brann's bench sets neither field, so its behaviour is untouched.

The alternatives were one bench object with a recipe swap (deeper `AssemblyBench` changes), or a second table in the
room (no table geometry to put it on). The shared table keeps the record's bench as the one place the work happens.

## Risks

- **The armoury pass and its verify.**
  - `WardArmouryPass20261122` install destroys and rebuilds "Repairs armoury interior". Re-running it wipes the two
    benches and the review cameras, and makes the station inert again. After any armoury re-install, run this
    `install.sh install` again. state.json still says installed, so the pass rebuilds rather than refusing.
  - The armoury verify checks that the station is inert and that Brann's is the only live station. Both now fail by
    design. Its verify needs a follow-up edit, or should be read as superseded for those two lines.
- **Brann's voice at Torr's bench.** Both stand-in prefabs use Brann's `AssemblyAudioTable`. `BenchVoice` speaks a
  generic trigger (stage start, first fault, idle hint) as `npc_brann` from where Brann stands, captioned "Brann".
  Torr's lines are step 6 (voice). Until then, some of the bench lines at Torr's bench are Brann's. The tutor is
  fixed, but this is not.
- **Reach.** Both benches have `reach (1.08, 0.58)`. Torr's bench top is 2.2 × 0.8 m (half 1.10 × 0.40). A part put
  down at the front or back edge may hang off the top by up to 0.18 m. Verify lists it under OPEN, not as a failure.
- **Same names.** Each bench has the same 15 `cam_bench_*` names. `dev.assembly.shot` looks under its own bench and is
  fine. `AthenDebugBridge.View` takes the first camera of a name, so `qa.view('cam_bench_work')` is ambiguous.
  Nothing here uses that.
- **The proof check assumes several things.**
  - Hip fire (F) at `cam_proof_post` hits the backboard, as F at `cam_checkpoint_plate*` hits the plates in
    check_checkpoint.py.
  - The pistol draws with 2 at the range.
  - ProofPost counts a hit only from inside the firing line (radius 4 round (-65.47, 9.03)). `checkpoint_firingline`
    is 1.6 m from the centre.
- **The QA save** is hand-made in the current format:
  - `completed` is set, with order 1 at Fabricate;
  - the vest recipe is known;
  - the materials for the vest and one repair are in the pack;
  - no chest armour is worn, so the proof uses the carried vest's quality.

  If a field the game reads has moved, the first check line ("at Fabricate") fails.

## Unverified (only Unity or the player can settle these)

- That the pass runs and saves, and that verify passes. In particular:
  - the ground raycast at the post;
  - nothing standing at the post spot;
  - the backboard and the three plates each being the first thing their line meets;
  - every `cam_bench_*` having a clear line to the work, with Torr, the forge and the plate wall out of the way.
- How the vest stand-ins look on Torr's bench, and whether their parts and places fit the 0.8 m deep top.
- That the shared table works: the repair's parts are hidden while the vest job is open and while both are closed,
  and the vest's parts are hidden while the repair is open. Also that `InteriorLighting` and `ShowParts` agree on
  which renderers are on.
- That `runtime.py` changes nothing for Steady Hands in play. It compiles, but the Edit Mode tests and the native bench
  runs have not been re-run on it.
- That "Let's build it." reaches `UseStation`, then `AssemblyRecipeAt`, then the vest job. This needs
  `NeedsHandMade(recipe_field_vest)`, `SceneHasBench` and the crafting ticket all to say yes on a real save. The same
  goes for "Show me the plate." and the repair, including whether `recipe_field_vest_service` can be started without
  being taught first.
- That the stand-in vest job can be played to the end by the imported hands. The verbs were written for the pistol
  grip, and the vest's stages are new to them.
- Where the shown vest sits on the post. The worn mesh's pivot is assumed to be at the feet. It needs a frame.
- That the post does not interfere with Ossa's range lines (`RangeArrival`), the primer's tutorial flow, or aim assist
  (`Health.aimTarget` is on so that F finds it).

## Checked here

- Applied `runtime.py` to a copy of the project's scripts in the scratchpad sandbox. A second `--check` reported nothing
  to do.
- Put the pass in the sandbox's `Editor/` and ran `unity/tools/compile_check.py` against the sandbox. Runtime (190
  sources), Editor (208, with the new pass) and Edit Mode tests (75) all compiled OK.
- `bash -n install.sh`, and `py_compile` on both Python files.
