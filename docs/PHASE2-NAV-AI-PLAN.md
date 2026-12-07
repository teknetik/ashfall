# Phase 2 Plan — Navigation, Crowd AI & StateTree Migration (Section 2.2)

**Author:** `nav-ai` (Wave 1 Audit & Specification)
**Date:** 2026-12-04
**Scope:** Recast NavMesh setup on `L_Ward`, `UNavModifierComponent` dynamic obstacles, `AActor` → `ACharacter` + `ADetourCrowdAIController` conversion for residents/NPCs/Pip/droids, and `StateTree` migration for `AAshfallDroid` and `AAshfallPip`.

---

## 1. World & Navigation Data Audit

### 1.1 Resident & Child Networks (`Content/Ashfall/Data/Json/People/`)

| Asset | Points | Destinations | Zones | Unity Bounds (m) | Edge Horizontal Span | Elevation / Slope Notes |
| --- | ---: | ---: | --- | --- | --- | --- |
| `PopulationTrialNetwork.json` | 3,535 | 436 | 9 | `X=[-42.50, 140.70]`, `Y=[-0.01, 2.65]`, `Z=[-83.65, 71.00]` | `0.026–2.150 m` (median `1.686 m`) | Flat (`Y≈0`) in 8 zones; `Works` rises `Y=0.00→2.65 m` (`|dy|≤0.392 m` per edge, `7.2°–14.6°`) |
| `ChildrenRoutineNetwork.json` | 118 | 43 | 1 | `X=[-14.35, -2.75]`, `Y=0.00`, `Z=[-70.25, -54.85]` | `0.101–2.150 m` (median `1.544 m`) | Flat courtyard (`Courtyard children`), adjacent to `South court` |

**City Zone Breakdown (`PopulationTrialNetwork.json`):**

| Zone | Points | Dest POIs | Unity X (m) | Unity Y (m) | Unity Z (m) | Key Cross-Zone Connections |
| --- | ---: | ---: | --- | --- | --- | --- |
| `Growers` | 850 | 93 | `-42.5 .. 80.0` | `0.00 .. 0.03` | `21.9 .. 71.0` | `Core`, `Freight`, Western service trail (`X=-55, Z=53`) |
| `Karaveen` | 506 | 62 | `43.0 .. 91.2` | `0.00` | `-27.0 .. 31.0` | `Core`, `Freight`, `Works` |
| `Repair court` | 478 | 51 | `12.2 .. 59.1` | `0.00` | `-83.7 .. -50.4` | `South court`, `Cistern court` |
| `Core` | 353 | 22 | `-13.4 .. 80.0` | `0.00` | `-20.6 .. 21.1` | `Growers`, `Karaveen`, West Gate (`X=-58.3`) |
| `Seed court` | 337 | 40 | `82.8 .. 109.2` | `0.00` | `-83.7 .. -50.4` | `Cistern court`, `Works` |
| `Cistern court` | 315 | 48 | `59.8 .. 84.2` | `0.00` | `-83.7 .. -50.4` | `Repair court`, `Seed court` |
| `South court` | 276 | 18 | `-27.6 .. 19.0` | `0.00` | `-83.7 .. -35.0` | `Repair court`, adjacent `Courtyard children` |
| `Works` | 255 | 78 | `79.4 .. 140.7` | `0.00 .. 2.65` | `-60.5 .. -28.0` | `Karaveen`, `Seed court` (elevated catwalks & ramps) |
| `Freight` | 165 | 24 | `58.0 .. 86.0` | `-0.01 .. 0.01` | `32.8 .. 66.0` | `Growers`, `Karaveen` |

### 1.2 People, Walkers, Player & Doors (`people.json`, `interact.json`, `AshfallCharacter.cpp`)

- **Population (`people.json`, 54 actors):** `8 npc`, `3 npc_walker`, `31 resident` (29 adults + 2 children), `7 static` (4 Wardens at Relay Outpost, 2 Karaveen dockers, 1 courtyard mender), `5 walker` (`npc_walker_01..03`, `courtyard_resident_grower`, `npc_yard_mechanic`).
- **Agent Radii & Heights:**
  - Adult residents: `radius = 0.28 m` (`28 cm`), `height = 1.57–1.90 m` (modal `1.80 m`), `Body` capsule `30 x 88 cm` (`AshfallPerson.cpp` L81).
  - Children (`resident_101`, `resident_102`): `radius = 0.18 m` (`18 cm`), `height = 1.40 m`.
  - Player (`AAshfallCharacter`): `radius = 0.35 m` (`35 cm`), `halfHeight = 90 cm` (`1.80 m` tall), `MaxStepHeight = 30 cm`, `WalkableFloorAngle = 45°` (`AshfallCharacter.cpp` L27–30).
  - Pip (`AAshfallPip`): capsule `radius = 0.22 m` (`22 cm`), height `0.41..1.36 m`, max step `0.29 m` (`AshfallPipRules.h` L81, L91).
  - Droids (`AAshfallDroid`): capsule radius clamped `0.20–0.80 m`, half-height from model bounds (`AshfallDroid.cpp` L219–220).
- **Speeds:** `0.80–1.75 m/s` across walkers/residents (`npc_yard_mechanic` / `resident_1016` being tuned in Phase 0).
- **Tight Alleys / Thresholds / Doors:**
  - `npc_nadje`: walks behind produce stock crates, pottery/water-jar stall, and behind the produce stall counter (`Unity [-37.0, 0.0, -3.9]` to `[-37.3, 0.0, 14.3]`).
  - `npc_oren`: walks to `home door, Wall home south 1` and `ration tap` (`Unity [20.4, 0.0, -38.95]` to `[15.9, 0.0, -37.95]`).
  - `npc_pell`: threads `Node 07 tally desk`, `platform scale`, `bay 1/2 canisters`, `porters' handcart` (`Unity [12.3, 0.0, 30.95]`).
  - `interact.json`: 1 dynamic door (`Ward home/Player home (WallHomeP)/Door` at Unity `[28.875, 0.502, -40.24]`, leaf collider `1.01 x 1.95 x 0.065 m`).

### 1.3 Outer Berms & Combined World Bounds (`berms_world.json`, `Combat/world.json`)

- **Outer Berms extents (`Unity X < -58.3 m`):**
  - 26 droid encounters (`X=[-492.0, -80.8]`, `Y=[-1.16, 5.11]`, `Z=[-176.0, 142.0]`)
  - 42 salvage nodes (`X=[-488.6, -71.0]`, `Y=[-1.16, 5.74]`, `Z=[-174.4, 155.2]`)
  - 22 compass points, 6 slates, 3 cairns, 3 locked caches, 10 freight points, 3 notices, 1 waystation (`[-266.0, -0.29, 52.0]`), `wardenRescue` (`[-314.0, 0.27, 60.0]`), 2 Burn Zones (`The Cinderline` at `[-141.0, -0.49, -2.0]`, `The Bloomworks` at `[-337.0, 0.74, -90.0]`).
- **Coordinate Conversion (`convert.py` / `AshfallUnitySpace.h`):** `Unreal (X, Y, Z) = (-Unity.x * 100, Unity.z * 100, Unity.y * 100)`.
- **Combined Data Bounds (UE cm):** `X=[-14070, 49200]`, `Y=[-17600, 15516]`, `Z=[-159, 828]`.

---

## 2. NavMesh Architecture & Tuning (`nav_setup.py`)

### 2.1 `ANavMeshBoundsVolume` Placement

To cover Ward, all 26 Outer Berms encounters (`LeashRadius = 30 m`), ridges, and hover droids (`HoverHeight = 1.6 m`):

- **Bounds Min (cm):** `(-16070, -20100, -609)` (covers East `Works` + margin and West `Fans camp` + 30 m leash)
- **Bounds Max (cm):** `(52200, 18016, 2200)`
- **Center (cm):** `(18065, -1042, 795)`
- **Full Size (cm):** `68270 x 38116 x 2809` (`682.7 m x 381.2 m x 28.1 m`)
- **Scale on `UActorFactoryBoxVolume` 200 cm cube brush:** `(341.35, 190.58, 14.05)`

### 2.2 `ARecastNavMesh` Tuning Parameters

Because `agent_radius = 28 cm` matches Ward residents (`0.28 m`), narrow market stalls (`npc_nadje`, `npc_pell`) remain navigable without sealing corridors, while `RVO` / `DetourCrowd` handles `0.35 m` player and variable-radius droids cleanly.

| Parameter | Value | Rationale |
| --- | --- | --- |
| `AgentRadius` | `28.0` cm | Matches adult resident `0.28 m` radius; prevents `34 cm` UE default from sealing tight stalls/alleys |
| `AgentHeight` | `180.0` cm | Matches `1.80 m` adult & player height (default `144 cm` is too low for overhang clearance) |
| `AgentMaxSlope` | `46.0` deg | Matches `45°` player walkable slope + `1°` tolerance for `Works` ramps & Berms dunes |
| `NavMeshResolutionParams[0].AgentMaxStepHeight` (Low) | `40.0` cm | Clears `Works` stairs and street curbs |
| `NavMeshResolutionParams[1].AgentMaxStepHeight` (Default) | `40.0` cm | Note: UE 5.9 deprecates direct `ARecastNavMesh.AgentMaxStepHeight` |
| `NavMeshResolutionParams[2].AgentMaxStepHeight` (High) | `40.0` cm |  |
| `NavMeshResolutionParams[0].CellSize` (Low) | `30.0` cm | Coarse fallback |
| `NavMeshResolutionParams[1].CellSize` (Default) | `15.0` cm | Crisp alley/doorway contour fidelity (`15 cm` vs `19 cm` default) |
| `NavMeshResolutionParams[2].CellSize` (High) | `15.0` cm |  |
| `NavMeshResolutionParams[0..2].CellHeight` | `10.0` cm | Exact `4` vertical voxels per `40 cm` step height |
| `TileSizeUU` | `1200.0` cm | `12 m` tiles (`80 x 80` default cells/tile); `~57 x 32 ≈ 1,824` tiles (`<< TileNumberHardLimit` `2^20`) |
| `MinRegionArea` | `400.0` cm² | Prunes `< 0.2 x 0.2 m` isolated slivers without dropping door thresholds |
| `MergeRegionSize` | `300.0` cm | `20 * CellSize` |
| `MaxSimplificationError` | `1.3` | Standard Recast contour fidelity |
| `SimplificationElevationRatio` | `1.0` | Preserves vertical fidelity along `Works` stairs/ramps |
| `DefaultMaxSearchNodes` | `4096` | Doubled from `2048` to support long Ward ↔ Outer Berms A* queries |
| `RuntimeGeneration` | `DynamicModifiersOnly` | Reuses baked tile-cache layers at runtime; supports `UNavModifierComponent` updates with minimal CPU/VRAM cost |
| `bSortNavigationAreasByCost` | `true` | Ensures `UNavArea_Null` / custom areas resolve deterministically |
| `bPerformVoxelFiltering` | `true` | Cleaner navmesh fit around `AAshfallColliderSet` primitives |

> **UE 5.9 Critical Implementation Note (`RecastNavMesh.cpp` L1372–1424):**
> When `RuntimeGeneration == DynamicModifiersOnly` (`IsVoxelCacheEnabled() == true`), `ARecastNavMesh::PostInitProperties()` forces `TileSizeUU`, `NavMeshResolutionParams[0..2]`, and `AgentMaxSlope` to match `ARecastNavMesh::StaticClass()->GetDefaultObject()` (`DefaultEngine.ini`)! Therefore, **both** `DefaultEngine.ini` (`[/Script/NavigationSystem.RecastNavMesh]`) and `nav_setup.py` (which updates both the CDO in memory and the level `ARecastNavMesh` actor) must carry identical values.

### 2.3 Static Geometry & `ANavLinkProxy` Placement

- **Collision sources already in `L_Ward` (`place_scene.py`):**
  - Renderers (`InstancedStaticMeshComponent` on `Ported: *` actors) explicitly set `can_ever_affect_navigation = False` (`place_scene.py` L100) and `NoCollision`.
  - Blocking static geometry is provided by `AAshfallColliderSet` (`UBoxComponent`/`UCapsuleComponent`/`USphereComponent`, `BlockAll`) and `COL *` `StaticMeshActor`s (`BlockAll`, `CTF_USE_COMPLEX_AS_SIMPLE`, full-fallback Nanite). Both have `CanEverAffectNavigation = true` by default — ideal for clean NavMesh baking without visual-mesh artifacts.
- **Targeted `ANavLinkProxy` actors (all bidirectional, tagged `ashfall.nav.link`):**
  1. `NavLink_WestGateThreshold`: Ward Core/West Gate (`Unity (-58.3, 0, 1)`) ↔ Outer Berms checkpoint (`(-62.0, -0.5, 1)`)
  2. `NavLink_GrowersWestService`: Growers north lane (`(-42.5, 0.03, 54)`) ↔ Western service trail (`(-55.0, -1.27, 53)`)
  3. `NavLink_WorksRampLower`: Works ground (`(110.0, 0, -51)`) ↔ lower catwalk (`(113.0, 0.65, -50.4)`)
  4. `NavLink_WorksRampUpper`: Works mid-deck (`(86.0, 1.0, -38)`) ↔ upper catwalk (`(92.0, 2.0, -41)`)
  5. `NavLink_CourtyardChildrenGate`: Courtyard children (`(-11.5, 0, -54.85)`) ↔ South court (`(-11.5, 0, -52.5)`)

---

## 3. Dynamic Obstacles (`UNavModifierComponent`)

Under `DynamicModifiersOnly`, static collision changes (`SetCollisionEnabled`) do **not** re-voxelize tiles; **`UNavModifierComponent`** updates tile-cache areas dynamically without geometry re-gathering:

1. **`AAshfallVehicle` (`Source/Ashfall/Vehicles/AshfallVehicle.{h,cpp}`):**
   - Add `UPROPERTY(VisibleAnywhere) TObjectPtr<UNavModifierComponent> NavModifier;` attached to `Chassis`.
   - Set `NavModifier->AreaClass = UNavArea_Null::StaticClass()`, `NavModifier->FailsafeExtent = ChassisHalfSize + FVector(15.f, 15.f, 10.f)`, `NavModifier->bIncludeAgentHeight = true`.
   -Note: `Chassis` (`UBoxComponent`) already drives physics; verify `Chassis->SetCanEverAffectNavigation(false)` so the physics box doesn't double-register, while `NavModifier` dynamically carves the Mule/Hauler footprint (including parked Mule avoidance for `check_people` and Pip).
2. **`AAshfallBurnUnstableHazard` (`Source/Ashfall/Combat/AshfallBurnSubsystem.{h,cpp}`):**
   - `c_span` (`The Cinderline`) and any `Span` / `Overhead` collapse hazard toggle `StandingMesh`, `FallenMesh`, `SceneVisualActors`, `SceneColliderActors`, and `DisabledShapes` in `Collapse()` / `ResetState()`.
   - Add `UPROPERTY(VisibleAnywhere) TObjectPtr<UNavModifierComponent> NavModifier;` sized to `(Size.Y * 50.f, Size.X * 50.f, 60.f)`.
   - When intact (`!bCollapsed`): `NavModifier->SetAreaClass(UNavArea_Default::StaticClass())` (or `nullptr`/no-op so agents can cross standing spans).
   - In `Collapse()`: `NavModifier->SetAreaClass(UNavArea_Null::StaticClass())` so droids/Pip never attempt to path across a collapsed gap. Preserve `DisabledShapes`/`SceneColliderActors` disabling so `disabledColliders >= 1` in `check_warden_rescue` remains exact.
   - In `ResetState()`: restore `UNavArea_Default::StaticClass()`.
3. **`AAshfallHomeDoor` (`Source/Ashfall/Interact/AshfallInteractActors.{h,cpp}`):**
   - Add `UPROPERTY(VisibleAnywhere) TObjectPtr<UNavModifierComponent> NavModifier;` positioned over the door leaf opening (`FailsafeExtent = FVector(55.f, 25.f, 100.f)`).
   - Keep `LeafCollider->SetCanEverAffectNavigation(false)` (otherwise static navmesh bakes the door permanently shut!).
   - In `Tick()` alongside `LeafCollider` toggle: call `NavModifier->SetAreaClass(Model.LeafBlocks() ? UNavArea_Null::StaticClass() : UNavArea_Default::StaticClass())` only when `LeafBlocks()` state transitions.

---

## 4. `ACharacter` + `ADetourCrowdAIController` Conversion Blueprint

### 4.1 Shared Crowd Controller (`AAshfallCrowdAIController`)

Create `Source/Ashfall/AI/AshfallCrowdAIController.{h,cpp}` inheriting `ADetourCrowdAIController`:
- Constructor calls `Super(ObjectInitializer)` (which automatically substitutes `UCrowdFollowingComponent` for `PathFollowingComponent`).
- Configure `UCrowdFollowingComponent* Crowd = Cast<UCrowdFollowingComponent>(GetPathFollowingComponent())`:
  - `Crowd->SetCrowdAvoidanceQuality(ECrowdAvoidanceQuality::High);`
  - `Crowd->SetCrowdSeparation(true);`
  - `Crowd->SetCrowdSeparationWeight(2.0f);`
  - `Crowd->SetCrowdObstacleAvoidance(true);`
  - `Crowd->SetCrowdAnticipateTurns(true);`
  - `Crowd->SetCrowdSlowdownAtGoal(true);`
  - `Crowd->SetCrowdCollisionQueryRange(250.f);`
  - `Crowd->SetCrowdPathOptimizationRange(600.f);`
- Expose `void ConfigureCrowdAgent(float SeparationWeight, float QueryRange, int32 AvoidanceGroup, int32 GroupsToAvoid)` for residents vs Pip vs droids.

### 4.2 Player Crowd Registration (`AAshfallCharacter`)

Per UE 5.9 `CrowdManager.h` L56–63:
- Have `AAshfallCharacter` implement `ICrowdAgentInterface` (`GetCrowdAgentLocation`, `GetCrowdAgentVelocity`, `GetCrowdAgentCollisions` returning `(35.f, 90.f)`, `GetCrowdAgentMaxSpeed`).
- In `BeginPlay()` / `EndPlay()`, call `UCrowdManager::GetCurrent(this)->RegisterAgent(this)` / `UnregisterAgent(this)` so residents and Pip proactively sidestep around the player.

### 4.3 `AAshfallPerson` & `AAshfallNpc` (`Source/Ashfall/Npc/AshfallPerson.{h,cpp}`)

- **Class change:** `class ASHFALL_API AAshfallPerson : public ACharacter` (with `AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned`, `AIControllerClass = AAshfallCrowdAIController::StaticClass()`).
- **Subobject cleanup:** Remove custom `Root`, `Mesh`, `Body` `UPROPERTY`s that would shadow `ACharacter`! Reuse:
  - `GetCapsuleComponent()` (radius `28–30 cm` adult / `18 cm` child, half-height `88–90 cm` / `70 cm`; collision `ECC_Pawn`, `Block` pawns/world, ignore `ECC_Camera`, `SetCanEverAffectNavigation(false)`).
  - `GetMesh()` (same relative yaw `-90°` & offset from `people.json` `visual`, keeping `VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered`).
  - `GetCharacterMovement()` (`bOrientRotationToMovement = true`, `RotationRate = FRotator(0, 360, 0)`, `MaxWalkSpeed = RoutineSpeed * 100.f` or `WalkerSpeed * 100.f`, `MaxAcceleration = 400.f`, `BrakingDecelerationWalking = 500.f`, `MaxStepHeight = 40.f`, `SetWalkableFloorAngle(46.f)`).
  - Note: `ACharacter::Mesh` is reflected as `"mesh"`, so `place_people.py` line 89 (`a.get_editor_property("mesh")`) continues working unchanged. **Wave 2 must re-run `ue_pass.sh people <tag>`** so `L_Ward.umap` re-serializes the 54 placed actors as `ACharacter` instead of legacy `AActor` subobjects.
- **Navigation migration:**
  - **Static (`Mode == Static`):** Set `Movement->DisableMovement()` or idle in place; keep `GroundSnapCm` check at `BeginPlay` and `SetFacingOffsetYaw()` for `AAshfallNpc` conversations.
  - **Routine residents (`Mode == Routine`):** Replace the `1.39 MB` `PopulationTrialNetwork.json` edge graph + manual `RoutineWalk` capsule sweep + linear `Y`-lerp (`AshfallPerson.cpp` L789–858) with:
    - Extracting the destination POI table `(Zone, Label, Position, Facing)` once at startup (light POI tags instead of full 3,535-node adjacency A*).
    - Calling `CrowdController->MoveToLocation(DestUE, AcceptanceRadius = 25.f, /*bStopOnOverlap=*/false, /*bUsePathfinding=*/true)` via `UNavigationSystemV1` + `DetourCrowd`.
    - Deriving `UnityPos`, `UnityYaw`, `MotionSpeed` (`GetVelocity().Size2D() / 100.f`), `Travelled` (`+= FVector::Dist2D(Prev, Now) / 100.f`), and `GroundGap` (`GetCharacterMovement()->CurrentFloor`) directly from the live `ACharacter` transform so all QA fields remain exact!
    - Respecting `AAshfallPerson::bFreezeBehaviour`: when true, call `CrowdController->PauseMove()` and `Movement->StopMovementImmediately()`, resuming on unfreeze.
  - **Ambient walkers (`Mode == Walker`):** Drive `Walker` loops (`waypoints[]` from `people.json`) through `MoveToLocation` along NavMesh (or short `MoveToLocation` per waypoint with `bStopOnOverlap=false`) so walkers avoid parked Mules and peers automatically while honoring `WorkStop` pauses and weather pacing (`Visibility < 0.75f`).

### 4.4 `AAshfallPip` (`Source/Ashfall/Companion/AshfallPip.{h,cpp}`)

- **Class change:** `class ASHFALL_API AAshfallPip : public ACharacter` (`AIControllerClass = AAshfallCrowdAIController::StaticClass()`, `AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned`).
- **Capsule & Mesh:** Size `GetCapsuleComponent()` to `(22.f, 68.f)` (matching `AshfallPipRules.h` L81 `radius 0.22 m, height 1.36 m`), `GetMesh()->SetHiddenInGame(true)` (Pip builds its rigid `JointComponents`/`PartComponents`/`Struts` hierarchy attached to `GetCapsuleComponent()` with Z offset `-68.f` so feet rest at capsule bottom!).
- **Seated / Riding Gate (CRITICAL):**
  - When `!Available() || bRide` (`FieldSeat`, `ShopSeat`, or Mule cargo bed): disable `GetCharacterMovement()->SetMovementMode(MOVE_None)`, disable capsule collision (`SetCollisionEnabled(NoCollision)`), and clear any active AI move (`StopMovement()`) before calling `SetActorTransform(Seat)`.
  - When `Available() && !bRide`: restore `GetCapsuleComponent()->SetCollisionEnabled(QueryAndPhysics)` and `SetMovementMode(MOVE_Walking)`.
- **Navigation migration:**
  - Replace `AshfallPipNavigation::FindPath` (29×29 grid A*) and `Segment()` floor sweeps with `CrowdController->MoveToLocation(TargetUE, 20.f, false, true)` + `UCharacterMovementComponent` (`MaxWalkSpeed` modulated `140–690 cm/s` by distance to target, `bOrientRotationToMovement = true`, `RotationRate = FRotator(0, 560, 0)`).
  - Keep `bOutOfView` catch-up teleport (`Delta > 15 m` while `Assist` & off-screen -> `UNavigationSystemV1::ProjectPointToNavigation` + `SetActorLocation`) and `Stuck > 4 s` fallback (`DropEnemy()` + `"blocked"` voice).
  - **Wave 2 must re-run `ue_pass.sh vehicles <tag>`** so `Pip` in `L_Ward.umap` re-serializes as `ACharacter`.

### 4.5 `AAshfallDroid` (`Source/Ashfall/Combat/AshfallDroid.{h,cpp}`)

- **Class change:** `class ASHFALL_API AAshfallDroid : public ACharacter` (`NotPlaceable`; spawned at runtime by `AAshfallDroidEncounter` -> no level actor migration needed; call `SpawnDefaultController()` on spawn).
- **Capsule & Movement:**
  - `GetCapsuleComponent()->InitCapsuleSize(Radius * 100.f, Half * 100.f)`, `GetMesh()->SetRelativeLocation(...)`.
  - **Walker / Wheeled (`Kind != Hover`):** `MOVE_Walking`, `MaxStepHeight = 40.f`, `SetWalkableFloorAngle(46.f)`, `bOrientRotationToMovement = true` (or `false` + `SetFocus(Player)` during `Alert`/`Windup`/`Firing`).
  - **Hover (`Kind == Hover`):** `MOVE_Flying` (with `HoverHeight` Z-offset maintained smoothly over NavMesh/ground trace), `CrowdFollowingComponent` velocity applied to `AddMovementInput` / `Velocity` so hover drones still use NavMesh pathing around cliffs/buildings!
  - **Syncing `Pos` / `Yaw` / `Velocity`:** Keep `Pos` (Unity m) and `Yaw` synced from `GetActorLocation()` / `GetActorRotation()` each frame (or when `ApplyShove` / `ResetToHome` teleports via `SetActorLocation`).
  - **Far-idle & Parked:** `SetParked(true)` disables tick, collision, `SetMovementMode(MOVE_None)`, and pauses StateTree/AI logic (`StopLogic("Parked")`). `bFarIdle` throttles `UStateTreeAIComponent` tick or keeps idle state dormant.

---

## 5. `StateTree` Architecture & State Transition Catalog

### 5.1 `AAshfallDroid` State Catalog & `StateTree` Design

**Current `EAshfallDroidState` (11 states in `AshfallCombatRules.h` L244):**

| State | Entry Triggers | Tick Behavior | Exit Transitions |
| --- | --- | --- | --- |
| `Idle` | `Bind`, `ResetToHome`, `Returning` arrives `<1 m` of `Home` | `Wander(Dt)` (`WanderRadius`, `2.5–6 s` wait), `RepairStep` if undamaged `>4 s`, `bFarIdle` throttle beyond `40 m` | → `Alert` if `PlayerAvailable && Dist < SightRadius && CanSee` or `JoinAt` expires; → `Chase` on `OnDamaged`/`ApplyEmp` |
| `Alert` | `Alert()` from `Idle`/`Returning` | Face player, `Steer(Pos, 0)` for `AlertSeconds` (`0.7 s`), broadcast `Alerted` | → `Chase` when `Timer >= AlertSeconds`; → `Stagger` on poise break/`ApplyEmp`/`ApplyShove` |
| `Chase` | `Alert` timeout, `Recover` timeout, `Stagger` timeout, `OnDamaged` | If melee: `Steer(FlankTarget)` at `ChaseSpeed`; if ranged: `RangedManoeuvre(Dt, true)` | → `Returning` if `!PlayerAvailable || FlatDist(Pos,Home) > LeashRadius`; → `Windup` if melee `Dist <= AttackRange` (sets `bSlamming = IsSlam(++Strikes, SlamEvery)`) or ranged `bClear && Timer >= PauseFor`; → `LungeTell` if `bLunge && LungeReady && CanSee` |
| `LungeTell` | `StartLungeTell()` from `Chase` | Track player until `LungeTellSeconds * LungeCommitFraction`, then `CommitLunge()` (lead aim) | → `Lunge` when `Timer >= LungeTellSeconds`; → `Returning` if `!PlayerAvailable`; → `Stagger` if poise break |
| `Lunge` | `StartDash()` from `LungeTell` | Dash along `LungeDir` at `LungeDashSpeed` up to `LungeTravel`; hit check (`LungeReaches`) | → `Recover` (`bLungeRecovering=true`, sets `LungeReadyAt`) when `LungeTravelled >= LungeTravel` or `Blocked` |
| `Windup` | `Chase` in `AttackRange` or ranged `bClear` | Melee: face player, optional `HoverLunge`, `Strike()`/`Slam()` at `WindupNow`; Ranged: `UpdateLaser()`, face predicted aim | → `Recover` at `WindupNow + 0.2 s` (melee); → `Firing` at `WindupNow` (ranged); → `Chase` if ranged `!LineOfFire()` after `0.25 s`; → `Returning` if `!PlayerAvailable` |
| `Firing` | Ranged `Windup` complete | Face player, fire `BurstCount` bolts every `BurstInterval` | → `Recover` (`PauseFor = Rand(VolleyPause)`) when `ShotsThisBurst >= BurstCount`; → `Returning` if `!PlayerAvailable` |
| `Recover` | `Windup` (melee), `Lunge`, `Firing` | Melee/Hover: pause (`RecoverSeconds` / `SlamRecoverSeconds` / `LungeRecoverSeconds`); Ranged: `RangedManoeuvre(Dt, false)` for `PauseFor` | → `Chase` on timer expiry; → `Returning` if ranged `!PlayerAvailable` |
| `Stagger` | `OnDamaged` (poise >= `StaggerThreshold` & `StaggerReady`), `ApplyShove`, `ApplyEmp` | Hold position for `Max(StaggerSeconds, StaggerNow)` (immune to re-stagger during `Windup` melee slam & `Lunge`) | → `Chase` on timer expiry |
| `Returning` | `!PlayerAvailable` or `FlatDist(Pos, Home) > LeashRadius` | Move to `Home` at `WanderSpeed * 1.6`, `RepairStep` | → `Idle` when `FlatDist(Pos, Home) < 1 m`; → `Alert` if `PlayerAvailable && Dist < SightRadius*0.6 && CanSee` |
| `Dead` | `HealthComp->Health.Died` (`OnDied`) | Settle wreck (`DeathTip`), `TryPayLoot()` once settled, hide & sink after `CorpseSeconds` (`14 s`) | → `Idle` only via `ResetToHome(true)` |

**Target UE 5.9 StateTree Structure (`ST_DroidCombat` with `UStateTreeAIComponent` + `UStateTreeAIComponentSchema`):**
- **Root Evaluators (`FStateTreeEvaluatorCommonBase`):**
  - `FST_DroidPerceptionEvaluator`: updates `PlayerDistance`, `HomeDistance`, `bPlayerAvailable`, `bCanSeePlayer`, `bLineOfFire`, `WeatherSightRadius`, `bIsRanged`, `bFarIdle`, `bIsDead`, and mirrors the active StateTree state back to `AAshfallDroid::State` so `AAshfallDroid::StateName(GetState())` & QA `combat.droids[].state` remain 100% identical!
- **Gameplay Event Transitions (via `SendStateTreeEvent`):**
  - `Ashfall.AI.Event.Alerted` (from `OnDamaged` / `JoinFight` / `ApplyEmp`) → enters `Alert` or `Chase`
  - `Ashfall.AI.Event.Stagger` (from `ApplyShove` / `ApplyEmp` / poise threshold) → interrupts non-slam/non-lunge states into `Stagger`
  - `Ashfall.AI.Event.Died` (from `OnDied`) → enters `Dead`
  - `Ashfall.AI.Event.Reset` (from `ResetToHome`) → restarts tree at `Idle`
- **State Hierarchy:**
  - `Dead` (Terminal state: `FST_DroidDeadTask` settles wreck, drops loot, sinks at `CorpseSeconds`)
  - `Alive` (Parent state)
    - `Idle` (`FST_DroidWanderTask` using NavMesh `GetRandomReachablePointInRadius` + `MoveToLocation`, `RepairStep`, `bFarIdle` throttle)
    - `Returning` (`FStateTreeMoveToTask` to `Home` at `1.6x WanderSpeed`, `RepairStep`)
    - `Stagger` (`FST_DroidStaggerTask` timed wait `StaggerNow`)
    - `Engaged` (Parent state; condition `bPlayerAvailable && HomeDistance <= LeashRadius`)
      - `Alert` (`FST_DroidAlertTask`: face player + `AlertSeconds` wait + `Alerted.Broadcast`)
      - `CombatLoop` (Selector: Ranged vs Melee)
        - Ranged subtree: `RangedManoeuvre` ↔ `RangedWindup` (laser tell) → `RangedFiring` → `RangedRecover`
        - Melee subtree: `ChaseFlank` (`FST_DroidChaseFlankTask` calling `FAshfallDroidSteering::FlankTarget` + `MoveToLocation`) → `LungeTell` → `Lunge` / `Windup` (`Strike`/`Slam`) → `Recover`

### 5.2 `AAshfallPip` State Catalog & `StateTree` Design

**Current Modes & Conditions (`AshfallPipRules.h` & `AshfallPip.cpp`):**
- **Orders (`EAshfallPipOrder`):** `Assist`, `Stay`, `Guard` (at `Anchor`), `Attack` (targeted `Enemy`), plus `Recall` verb (resets to `Assist`, clears `Enemy` & `InspectPoint`).
- **Lifecycle Gates:**
  - `Docked / FieldRescue`: `!Available()` (not `Trusted` or Lattice link offline) OR `bRide` (`Assist` while `AAshfallVehicle::Driven() != nullptr`) → sits at `DurableSeat()` or Mule cargo socket `[2]`, `Kneel = 1.0` (folded, `124°` knees).
  - `Online`: `Available() && !bRide` → `SenseThreats()` every `0.2 s` (`6 m` radius in `Assist`, `GuardRadius = 8 m` in `Guard`, disabled in `Stay`), auto-acquires non-organic engaged droid (`CompanionValue.SetEnemy`), fires maintenance `Pulse` (`2.6 m`, `10 dmg`, `0.8 s` EMP stun, `6 s` cooldown), checks `CanPursue` leash (`GuardRadius = 8 m` or `AttackLeash = 14 m`).

**Target UE 5.9 StateTree Structure (`ST_PipCompanion` with `UStateTreeAIComponent` + `UStateTreeAIComponentSchema`):**
- **Evaluator:** `FST_PipContextEvaluator` — computes `bAvailable`, `bShouldRide`, `Order`, `bHasEnemy`, `EnemyActor`, `FollowSlotWorld` (`.86 m` right, `.78 m` behind player), `PlayerDistance`, `bOutOfView`, and triggers `SenseThreats` + `Pulse` cooldowns.
- **State Hierarchy:**
  - `Docked` (`!bAvailable || bShouldRide`): `FST_PipDockedTask` (`MOVE_None`, `NoCollision`, transform locked to `DurableSeat` / Mule bed socket `[2]`, `Pose(folded=true)`).
  - `Active` (`bAvailable && !bShouldRide`)
    - `InterceptEnemy` (`bHasEnemy && Order != Stay`): `FST_PipMoveToPulseTask` — moves to `MovementTarget` (`PulseRange * 0.72` offset around `Enemy`), fires `Pulse` when `Dist <= PulseRange`, calls `DropEnemy()` if `CanPursue` fails or enemy dies (`Order == Attack` falls back to `Assist`).
    - `GuardAnchor` (`Order == Guard`): `FST_PipHoldAnchorTask` — moves to `Anchor`, watches perimeter (`GuardRadius`), returns if displaced.
    - `StayAnchor` (`Order == Stay`): `FST_PipHoldAnchorTask` — stays at `Anchor`, suppresses threat acquisition.
    - `AssistFollow` (`Order == Assist`): `FST_PipFollowSlotTask` — follows player formation slot via `ADetourCrowdAIController`, preserves `bOutOfView` catch-up teleport when `Delta > 15 m`, inspects `InspectPoint` if set.

---

## 6. QA Snapshot & Command Contracts (100% Compatibility Matrix)

Every field below is read by `Tools/qa/check_*.py` and must remain **byte-for-byte schema-compatible** after `ACharacter` + `StateTree` migration:

| QA File | Commands Used | Snapshot / JSON Fields Asserted | Compatibility Requirement |
| --- | --- | --- | --- |
| `check_people.py` | `peopleState`, `peopleFreeze`, `peopleVariant` | `people[]`: `id`, `kind`, `position` (Unity m), `yaw`, `speed`, `visible`, `atWork`, `activity`, `clip`, `rate`, `walkStride`, `armRig`, `beyondCityEdge`, `ground`, `groundGap` (`\|gap\| <= 15 cm`), `groundActor`, `travelled`, `rendered`; `player.armRig` | `AAshfallPerson` keeps `GetUnityPosition()`/`GetMotionSpeed()`/`GetTravelled()`/`HasGround()`/`GetGroundGap()`/`GetGroundActor()` synced from `ACharacter` + `CurrentFloor` |
| `check_pip.py` | `dev.pip.trust`, `dev.pip.command` (`selection=1,4`) | `session.pip`: `available`, `order` (`Assist`/`Stay`/`Guard`/`Attack`), `anchor`, `position` (Unity m), `playerDistance`, `folded`, `leftKneeDegrees` (`124°`), `riding`, `liveHelper`, `liveHelperEnabled` | `AAshfallPip` keeps `FAshfallPipCompanionModel` as authoritative state/save model & `NativeSnapshot()` unchanged |
| `check_warden_rescue.py` | `dev.combat.grantPistol`, `dev.combat.health`, `dev.burn.set_condition`, `dev.interact.completeOrder`, `dev.interact.setFlag` | `combat.droids[]`: `state` (`Dead`), `position`, `aim`; `burn.unstable[]`: `id`, `collapsed`, `standingVisible`, `fallenVisible`, `disabledColliders` (`>= 1`) | `AAshfallDroid::GetState()` returns exact `EAshfallDroidState` via StateTree evaluator; `AAshfallBurnUnstableHazard` keeps collider disable count `>= 1` alongside `UNavModifierComponent` |
| `check_berms_world.py` | `dev.combat.grantPistol`, `dev.combat.health`, `dev.interact.completeOrder` | `interact.bermsWorld`, `burn.dataLoaded/outside/zoneId/dose/band/heat/salvageTaken` | Unchanged; NavMesh & `UNavModifierComponent` add zero regressions to `bermsWorld` or `burn` snapshots |

---

## 7. Wave 1B Config Requirements & Wave 2 Execution Plan

### 7.1 Exact `unreal/Ashfall/Ashfall.uproject` Plugin Additions (Wave 1B)

`NavigationSystem` and `AIModule` are built-in Engine runtime modules (no `.uproject` plugin entry required). `StateTree` (`EnabledByDefault: false`) and `GameplayStateTree` (`EnabledByDefault: true`, depends on `StateTree`) must be enabled in `"Plugins"`:

```json
		{
			"Name": "StateTree",
			"Enabled": true
		},
		{
			"Name": "GameplayStateTree",
			"Enabled": true
		}
```

*(Note: `StateTree.uplugin` automatically pulls in `PropertyBindingUtils` and `PropertyAccessEditor`.)*

### 7.2 Exact `unreal/Ashfall/Source/Ashfall/Ashfall.Build.cs` Module Additions (Wave 1B)

Add to `PublicDependencyModuleNames`:

```csharp
			"NavigationSystem",
			"AIModule",
			"GameplayTasks",
			"StateTreeModule",
			"GameplayStateTreeModule",
```

### 7.3 Exact `unreal/Ashfall/Config/DefaultEngine.ini` NavMesh Defaults (Wave 1B)

Add to ensure `ARecastNavMesh` CDO matches `nav_setup.py` (`IsVoxelCacheEnabled()` requirement in `RecastNavMesh.cpp` L1372–1424):

```ini
[/Script/NavigationSystem.NavigationData]
RuntimeGeneration=DynamicModifiersOnly

[/Script/NavigationSystem.RecastNavMesh]
TileSizeUU=1200.f
NavMeshResolutionParams[0]=(CellSize=30.f,CellHeight=10.f,AgentMaxStepHeight=40.f)
NavMeshResolutionParams[1]=(CellSize=15.f,CellHeight=10.f,AgentMaxStepHeight=40.f)
NavMeshResolutionParams[2]=(CellSize=15.f,CellHeight=10.f,AgentMaxStepHeight=40.f)
AgentRadius=28.f
AgentHeight=180.f
AgentMaxSlope=46.f
MinRegionArea=400.f
MergeRegionSize=300.f
MaxSimplificationError=1.3f
SimplificationElevationRatio=1.0f
DefaultMaxSearchNodes=4096.0
bSortNavigationAreasByCost=True
bPerformVoxelFiltering=True
```

### 7.4 Ready-to-Execute Wave 2 Task Sequence

1. **Wave 1B (Coordinator):** Apply `.uproject`, `Ashfall.Build.cs`, `DefaultEngine.ini` edits and run `ue_build.sh` to verify clean compilation with `NavigationSystem` + `AIModule` + `StateTree`.
2. **Wave 2A — Live NavMesh Bake (`nav_setup.py`):**
   - Run `UnrealEditor-Cmd <Ashfall.uproject> -ExecutePythonScript="<repo>/unreal/Ashfall/Content/Python/ashfall/nav_setup.py --tag wave2-nav1" -nullrhi` (under the heavy-job wrapper/lock).
   - Inspect `nav-setup-report.json`: verify `16/16` POI projections and `6/6` cross-zone/Berms paths pass cleanly; prune or adjust any redundant `NavLinkProxy` positions if needed.
3. **Wave 2B — C++ Shared Crowd AI & Dynamic Modifiers (via `ue_integrate.sh` staging):**
   - Add `AI/AshfallCrowdAIController.{h,cpp}` (`ADetourCrowdAIController`).
   - Add `ICrowdAgentInterface` registration to `AAshfallCharacter`.
   - Add `UNavModifierComponent` to `AAshfallVehicle`, `AAshfallBurnUnstableHazard`, and `AAshfallHomeDoor`.
4. **Wave 2C — `ACharacter` Conversions & Re-placement:**
   - Convert `AAshfallPerson` (`Npc/AshfallPerson.{h,cpp}`), `AAshfallPip` (`Companion/AshfallPip.{h,cpp}`), and `AAshfallDroid` (`Combat/AshfallDroid.{h,cpp}`) to `ACharacter` + `AAshfallCrowdAIController`.
   - Run `ue_pass.sh people,vehicles wave2-re-place` so `AAshfallPerson`/`AAshfallNpc`/`AAshfallPip` actors in `L_Ward.umap` re-serialize cleanly as `ACharacter`, followed by `nav_setup.py` if needed.
5. **Wave 2D — `StateTree` Migration & Automation Tests:**
   - Implement `StateTree` evaluators/tasks + `ST_DroidCombat` and `ST_PipCompanion` assets for `AAshfallDroid` and `AAshfallPip`.
   - Add automation tests (`Tests/AshfallNavAiTests.cpp`) and run `ue_test.sh Ashfall.People+Ashfall.Combat+Ashfall.Pip+Ashfall.Nav`.
6. **Wave 2E — Live Native QA Verification (Private Display `:5`, one job at a time):**
   - `ue_game.sh wave2-people unreal/Ashfall/Tools/qa/check_people.py` (including parked-Mule avoidance)
   - `ue_game.sh wave2-pip unreal/Ashfall/Tools/qa/check_pip.py` (16/16)
   - `ue_game.sh wave2-rescue unreal/Ashfall/Tools/qa/check_warden_rescue.py` (11/11)
   - `ue_game.sh wave2-berms unreal/Ashfall/Tools/qa/check_berms_world.py` (13/13)
   - `ue_game.sh wave2-combat unreal/Ashfall/Tools/qa/check_combat.py` (29/29)
