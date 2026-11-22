# Steady Hands playtest, second round, 22 November 2026

Carl's three notes on `batch-sh-playtest22b`. Build: `unity/AthenHill/Builds/batch-sh-visibility22b`. Committed on
`ward/next-level`: the first part was swept into 48c4d1c8 at 11:06, the rest followed in its own commit.
Evidence: `unity/evidence/bench_visibility/20261122` (`before`, `after2`, `full`, `notes`, `tutor`, `before-after.jpg`).
The final run folders stay local: the repository is public and they hold saves and raw run state.

| Note | Cause (reproduced on his build) | Fix |
|---|---|---|
| Alloy scrap hidden under anything thicker (roll, tray) | Put-down lowered a part to the bare bench height, whatever was there. Sheet B's tray seat was 0.9 mm under the floor (a stand-in offset on the art's mark). The sheets and vial started where the roll opens | `AssemblySupport`: a part rests on what is under it, or slides to a clear spot; what gets covered comes out on top. Sheet B staggered on A. Sheets and vial start clear of the roll |
| No obvious way to change the driver's bit | Only R / middle button, named in the first-use legend. The line gave the turning instruction with the wrong bit in. Bits could not be clicked | The line says so, a button does it, the spare bit or its block can be clicked |
| Housing pin hard to find | With the punch in hand the line said "Put the punch back first", the glint lit the punch instead of the pin, and a click on the pin left the punch 87 mm short | Line and glint corrected, rings on punch, pin and punch head, close shot `cam_bench_pin`, one click sets the punch |

## Files

- Runtime: `AssemblySupport` (new), `AssemblySession`, `AssemblyVerbs`, `AssemblyBench`, `AssemblyHud`, `AssemblySettings`,
  `Tutor/BenchTutor`, `AssemblyHud.uss`.
- Data: `apply_data.py` (idempotent, `--check`), then `unity/install.sh install` (recipe, tutor lines, prefab). No scene write.
- Editor: `BenchVisibilityPass20261122` (install, verify, rollback). `AssemblyKitBuilder` honours a place's `at`.
  `AssemblyBenchInstall20261120` verify now knows the morning's A / E, V and G keys (it had been failing since then).
- Re-run the gate with `unity/gate.sh TAG`, build with `unity/build.sh sh-NAME`, native with `unity/native.sh`.
- Files as they were: `rollback/`. Rollback was not run.

## Verified

- Edit Mode 674/675 (the known `APartHeldInPlace...` failure from the Gemini merge), self-test 17/17, bench and tutor verify.
- Sight check: the same two failures as before, none new.
- `check_bench_visibility_native.py`: 39/39 here. The first version of it failed 8 of 32 on `batch-sh-playtest22b`.
- The morning's notes 37/37. Whole job by mouse 288/288, Fine 0.932, no faults (302 last time included 14 guidance checks,
  run separately here on stages 0, 1, 6 and 7: 95/95).

## Not verified / open

- Not played by a person. XTEST input, not a physical mouse. No keyboard-only native run.
- No city loop, range, rifle quest, lookbook or frame-time run. Put-down cost 33 ms in the batch Editor, not timed in a player.
- The bit goes back to slotted when a job is resumed (the button then says so).
- What is put down loose is not saved: on resume it is back where the job has it.
- `build_instructions.py` does not reproduce the saved `instructions.json` (three s2.pry lines). Do not re-run it blind.
- The build also holds other sessions' uncommitted work (NPC rebuild, Gemini's Berms progression and save changes).
