# Phase 2: the bench at any station, making an item (draft)

22 November 2026. **Draft, not applied.** `apply.py` patches 13 runtime files and adds one test file. It was applied
to a scratch copy of the project's C#, where a second run changed nothing and `unity/tools/compile_check.py` passed for
runtime, editor and tests. Nothing has run in Unity.

Plan: `../PLAN.md` section 8 and `art/crafting_studio_20261121/PLAN.md` phases 1-2. Line numbers are from
`ward/next-level` at `b76b08e7` (phase 0 applied).

## What it does

| Goal | Change |
|---|---|
| No pistol written into the bench | `AssemblyCraftLink` takes the job's own `AssemblyRecipeData.weaponId` (`DefaultWeaponId`) where it wrote `"weapon_scrap_pistol"` (`:41`, `:92`). An item job has none, so the test-card handling falls back to the design numbers, as a detached job already did |
| Fixture ids become station roles | `AssemblyBench.StationRoles`: tool store, tool prefix, holder and its swivel and base, test board, schematic prefix, work surface, axis tool. The defaults are the old ids exactly, so the saved `SteadyHandsBench.prefab` and `SteadyHandsBenchStandIns.prefab` (neither has a `roles` field) read as before |
| Test aim per job | `AssemblyRecipeData.testReach`, `testSide`, `testLow`, where 0 means the bench settings (`AssemblySettings.aimReach` 0.42, `aimSide` 0.32, `aimLow` 0.42). `AimPose` takes the job as an optional last argument; its two other callers (`AssemblyBenchTests:352`, `Editor/AssemblySightCheck:152`) are unchanged |
| A job may make an item | `CraftingModel.ValidateAssembly` refuses `missing_weapon` only when the output is a mod for some weapon (`MakesWeaponMod`). `CompleteAssembly` needed no change: with no loadout it puts the output in the pack with its quality (`AddCarried`), which is already saved in `CraftingState.carriedQuality` |
| Worn quality | `CharacterModel` keeps a quality per worn slot. Wearing a piece takes the best carried unit's quality out of the crafting record (`TakeForEquip`); taking it off, or swapping it, gives it back (`ReturnFromEquip`). `Calculate` scales that piece's `armour` modifiers by `1 + armourQualityStep x (q - Standard)`, so Rough is -10% and Fine +10% (`CharacterCatalog.armourQualityStep`, default 0.1) |
| Guidance to the station | `FieldOrderSet.stationGuidance` maps a station id to a guidance key. `FieldOrderProgress.GuidanceKey` asks it for the current recipe's station; an unlisted station, or no recipe (the Mark II group order), still gives `"fabricator"` |

## Per file

| File | Edit |
|---|---|
| `Assembly/AssemblyBench.cs` | `StationRoles` and `roles` after `stationId` (:27); `ArtAxes` uses `roles.axisTool` (:128) |
| `Assembly/AssemblySession.cs` | schematic params (:196), test board (:353), tool store (:453, :1261, :1266) from `bench.roles`; `DefaultWeaponId` when the link is made (:120); job profile into `AimPose` (:793, :800-809) |
| `Assembly/AssemblyRecipe.cs` | `testReach`, `testSide`, `testLow` on `AssemblyRecipeData` (:99) |
| `Assembly/AssemblyVerbs.cs` | `SwivelOf` and `SwivelPivot` from the roles (:96, :104) |
| `Assembly/AssemblySupport.cs` | work surface (:77) and tool store (:212) from the roles; `IsSurface` (:83) becomes an instance method, and its only caller is in the class (:136) |
| `Assembly/AssemblyViseSwivel.cs` | the const `BodyId` becomes the bench's `roles.holder` |
| `Assembly/AssemblyCraftLink.cs` | `DefaultWeaponId`; `Handling` asks the crafting system only when there is a weapon |
| `Crafting/CraftingModel.Assembly.cs` | `MakesWeaponMod`, the relaxed weapon check, `TakeForEquip` and `ReturnFromEquip` |
| `Crafting/CraftingSession.cs` | wires the two quality hooks next to `SlotLocked` (:40) |
| `CharacterCatalog.cs` | `armourQualityStep` |
| `CharacterModel.cs` | `equippedQuality` with `TakeQuality`, `ReturnQuality` and `EquippedQuality`; `TryEquip`, `TryUnequip` and `TryMove` carry it; `Commit` keeps it with the slots that stay; `Calculate` scales armour; `Capture` and `Restore` |
| `Orders/FieldOrderSet.cs` | `StationGuidance[] stationGuidance` and `GuidanceFor` |
| `Orders/FieldOrderProgress.cs` | `GuidanceKey` for Fabricate, Fit and Craft |
| `Tests/Editor/BenchStationTests.cs` (new) | item job with no weapon and its quality; the grip is still a weapon mod; worn Fine scales armour by 1.1, saves, comes back on unequip and loads; an old save reads Standard; the role defaults equal the old ids; guidance per station |

## Save format

Additive only, and no version changes:

- `CharacterState.equipped[]` entries already carry `SlotEntry.quality` (`WeaponLoadout` uses it); worn pieces now fill
  it with `"Rough"` or `"Fine"`. Absent means Standard, so every existing save loads as before.
- Quality of carried pieces is the existing `CraftingState.carriedQuality`.
- Serialized assets: `AssemblyBench.roles`, the three `AssemblyRecipeData` test fields,
  `CharacterCatalog.armourQualityStep` and `FieldOrderSet.stationGuidance` are new fields. Unity gives a missing field
  its initialiser, so no asset needs re-saving.

## Steady Hands unchanged: how to prove it

Run these in this order, after `apply.py` and with the Unity lock:

1. `python3 unity/tools/compile_check.py`
2. Edit Mode: `seq.sh tests TAG`. Expect today's 686/687 (the known `APartHeldInPlace...`) plus the 6 new tests passing.
   The existing `FieldOrderTests` (guidance `"dealer"` and `"fabricator"`), `AssemblyBenchTests`, `BenchPlaytestTests`,
   `SteadyHandsCraftTests` and `WardenKitTests` are the regression net.
3. Bench self-test and sight check:
   `unity.sh LOG AthenHill.Editor.AssemblyBenchInstall20261120.RunBatch -nographics --steps sight,selftest`.
   Expect `selftest real 17/17` and `stand-ins 17/17`, with the same two known sight failures
   (`s1.pin:punch`, `s6.pin.r:flush`). `art/bench_visibility_20261122/unity/gate.sh` runs this with the guard.
4. A built player: `check_steady_hands_bench.py` whole job by mouse (last 288/288 Fine), and the city loop.
5. Diff the AimPose result at the card. With `testReach/Side/Low` at 0 the maths is the old expression, so self-test
   and frames should be identical.

## Risks

- **Bench code with many owners.** `Scripts/Assembly/**` belonged to the Steady Hands `bench` agent. That programme is
  finished, but check `list_sessions` and the progress logs first, so nobody is mid-change.
- **Static to instance.** `AssemblySupport.IsSurface` is no longer static. Only its own class calls it, and the
  compile check proves that for runtime, editor and tests. Editor scripts that copy the old ids (installers, the sight
  check) still say `"tools.roll"` and so on; they are Editor-only and correct for Brann's bench.
- **Worn quality hooks are set by CraftingSession.** A `CharacterModel` without them (Edit Mode fixtures, any code that
  builds one) treats every piece as Standard, which is today's behaviour.
- **Equip order.** The quality is taken before `Commit` and handed back if `Commit` refuses. Taking it after would let a
  `Changed` handler reconcile the carried record first, and that drops Rough before Fine.
- **TryUpgradeImplant and TryGrantEquipped** keep or clear a slot's quality; implants and grants have none today.
- **Not done here, because the risk outweighs this phase:**
  - `AssemblySettings.snapSurfaces` (already data, Brann's names) is left alone.
  - The station's own job list. Each bench object holds one recipe (`AssemblyBench.recipe`), and `AssemblyHost` finds a
    bench by recipe, so a second station is a second bench object with its own `AssemblySession`. That works as is,
    but the studio plan's "station spawns the job" split stays in phase 3.
  - Editor installers are not generalised.

## Not verified

- Nothing ran in Unity: neither the tests nor the self-test or a native run.
- That Unity gives `roles` its defaults on the saved prefabs is standard serialization behaviour. It was not observed
  in this project.
- Whether `AssemblySession` or the HUD assumes a weapon in ways this draft did not reach (the vise clamp, the test card
  steps) only shows with a real item job; there is none until phase 3.
