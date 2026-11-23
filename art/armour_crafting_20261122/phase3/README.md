# Phase 3, steps 1 and 2 (offline build, 22 Nov 2026)

These are the pieces of DESIGN.md section 6, steps 1 and 2. Nothing has been applied to `unity/AthenHill/Assets`.
Everything below was checked in a sandbox copy only.

## How to run them (main thread, in this order)

1. Apply the data and code, then check that a second run changes nothing:

   ```
   python3 art/armour_crafting_20261122/phase3/apply.py
   python3 art/armour_crafting_20261122/phase3/apply.py --check
   ```

   It needs phase 2 applied, and it stops before writing if any anchor is not found exactly once.
2. Regenerate the job data and check it offline. `--check` exits 1 if a reference is broken or the files are stale.

   ```
   python3 art/armour_crafting_20261122/phase3/data/make_data.py --check
   ```

3. Copy `unity/VestBenchPass20261122.cs.txt` to `Assets/AthenHill/Editor/VestBenchPass20261122.cs`, then compile:

   ```
   python3 unity/tools/compile_check.py
   ```

4. With Unity under the lock, run Edit Mode tests, then
   `-executeMethod AthenHill.Editor.VestBenchPass20261122.RunBatch -- --steps greybox,recipes,prefabs,selftest`.
   Evidence goes to `unity/evidence/armour_crafting/20261122/phase3/`.

## Files

| File | What it is |
|---|---|
| `apply.py` | The order, the ProveItem goal, the save migration, `ProofPost`, the quality material hook, and the recipe, item and dialogue data. It also updates the tests the change breaks and adds `ArmourVestOrderTests` |
| `data/make_data.py` | Writes `steps.json`, `layout.json`, `vest.parts.json` and `armourfix.parts.json`, then validates them (references, plus a port of `AssemblyRecipeData.Validate`) |
| `unity/VestBenchPass20261122.cs.txt` | Editor pass: copies the greybox families, generates the two recipe assets, builds two stand-in prefabs and runs the bot self-test |
