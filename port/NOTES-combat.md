# Port notes: combat (Outer Berms combat loop), started 2 Dec 2026

Owner: combat lead. Scope: Source/Ashfall/Combat, Source/Ashfall/Loot, Tests/AshfallCombat*, Content/Python/ashfall/{import_combat_assets,place_combat}.py,
port/tools/combat, port/export/combat, Tools/qa/check_combat.py. Staging: `~/.local/state/ward-programme/unreal-slice/combat/staging/` (mirrors
Source folders; `last-green/` holds the last compiling copies).

## State / next steps (updated 3 Dec 2026, Wave 6 & `port6` verified)

- **Wave 6 Unstable Collapse Geometry, `WardenRescue` QA, & `Q`/`X` Verb QA green (`port6`):**
  - Extended `Combat/AshfallBurnSubsystem.{h,cpp}` with `WeakKg`/`Dwell`/`FloorY` parsing, `AAshfallBurnUnstableHazard` (`StandingMesh`/`FallenMesh` + authored `Weak`/`COL_Span`/`COL_Slab` actor matching to hide standing geometry and disable `COL_Span`/`COL_Slab` collision on collapse), `Span`/`Overhead` ticking against `FAshfallBurnMath::SpanFailsIn`/`OverheadStarts`, `"unstable"` QA snapshot block, and `dev.burn.set_condition` (`hazardId`, `condition`); integrated with `Interact/AshfallInteractSubsystem.cpp` (`dev.interact.setFlag`).
  - Added `Tools/qa/check_warden_rescue.py` verifying distress post `E`, Wave 1 (4 attacking machines), all 3 surviving Wardens, Fallen Rifle recovery + Wave 2 (5 droids), and `c_span` failing collapse (`disabledColliders: 1`).
  - Added real-input `Q` (`empPulses`) and `X` (`overcharges`) verb assertions to `Tools/qa/check_combat.py`.
  - Verified: `Ashfall.Combat` **84/84 PASS**; packaged `port6-combat` **29/29 PASS** (`rc=0`), `port6-warden_rescue` **11/11 PASS** (`rc=0`), `port6-berms_world` **13/13 PASS** (`rc=0`), cooked logs **0** errors.

Earlier milestone (3 Dec 2026, Wave 5B & 5C HUD integrated):

- **Wave 5B Burn-Zone runtime + Wave 5C HUD telemetry green:**
  - Added `UAshfallPlayerCombat::TakeEnvironmentalHit` (`Combat/AshfallPlayerCombat.{h,cpp}`, bypassing physical plate mitigation for environmental ticks matching `PlateDoesNotStopFire`).
  - Added `Combat/AshfallBurnSubsystem.{h,cpp}` (`FAshfallBurnWorldData` reading `burnZones[]` from `berms_world.json`: 2 zones `bloomworks` / `cinderline`, 18 hazards, 22 `AAshfallBurnSalvage` inspect+pry actors, live `Heat`/`Fire`/`Jet`/`Gas`/`Nanite` ticking against `FAshfallBurnMath`, `Health.RegenCeiling`, Ward purge + West Gate treatment restock, `burn` QA snapshot + `dev.burn.*` commands). Integrated via `ue_integrate.sh combat` (exit 0).
  - Added Burn-Zone HUD telemetry card (`UAshfallHudWidget::PaintCombatFeedback`, `UI/AshfallHudWidget.cpp`, integrated via `ue_integrate.sh interface` exit 0) showing live `BURNING` / `NANITE BAND N` / `BURN HEAT` status with Heat and Dose bars while exposed in the Berms.
  - Verified: `Ashfall.Combat` **84/84 PASS** (`rc=0`, including `Ashfall.Combat.BurnZones.WorldExportLoadsZonesHazardsAndSalvage`); `check_berms_world.py` (`wave5b-berms4`) **13/13 PASS** (`rc=0`, 0 `LogLoadErrors`/`Error:`, confirming `bloomworks` Nanite dose `14.79` band 3, `b_plate` inspect+pry -> `scrap_alloy` + `burn_salvage:b_plate`, and Ward purge to `0`).
- **Remaining:** Package & certify `port5`; Anchor first-person wrist arm/projection.

Earlier milestone (3 Dec 2026, Wave 5A verified):

- **Wave 5A first-person weapon view model green:**
  - Added `UAshfallFirstPersonViewModel` (`Combat/AshfallFirstPersonViewModel.{h,cpp}`, integrated via `ue_integrate.sh combat`, exit 0): attaches cooked `SM_ScrapPistol` and `SM_FieldRifle` to `FollowCamera` in first person while armed (`DrawSeconds=0.28`, `AimSeconds=0.16`, `FpScale=0.65`), driving hip/aim/holster blend, look sway, lateral strafe roll, walk bob, handling sway/recoil overshoot, and Combat Verb kick poses (`FAshfallViewModelMotion::VerbPose`) while respecting `bReducedMotion`.
  - Wired into `UAshfallPlayerCombat` (`MuzzleUnreal` uses active first-person muzzle; third-person held meshes hide when first-person view model is active) and `UAshfallCombatSubsystem` (`fpViewVisible`, `fpDrawBlend`, `fpAimBlend`, `fpWeapon` in snapshot).
  - Verified: `wave5a-tests` (`Ashfall.Combat`) **83/83 PASS** (`rc=0`); `wave5a-combat` (`check_combat.py`) **27/27 PASS** (`rc=0`, **0 `LoadErrors`**; visual check of `c02-plate-shot.png`, `c03-plates-down.png`, `c04-droid-idle.png` confirms clean lower-right hip framing with cyan emissive coil and zero near-clip/crosshair obstruction, plus real-input `C` Dodge & `V` Shove passes).
- **Remaining:** burn-zone runtime actors + 65 world interactables (Wave 5B), and Anchor wrist view-model arm/projection.

Earlier milestone (3 Dec 2026, Wave 4C verified):

- **Wave 4C aim camera & combat verbs green:**
  - `Player/AshfallCharacter.{h,cpp}` (`ue_integrate.sh people`, exit 0): added `SetCombatAim` / `GetAimBlend`, smooth body yaw tracking toward view yaw while armed, third-person over-the-shoulder sweep (`AimShoulder = 55`, `AimBoom = 210`, `AimVerticalFieldOfView = 48`), and Reduced-Motion-safe sprint/dodge FOV.
  - `Combat/AshfallPlayerCombat.{h,cpp}` & `AshfallCombatSubsystem.cpp` (`ue_integrate.sh combat`, exit 0): implemented `TryDodge` (`C`, with i-frames and directional dash velocity), `TryShove` (`V`), `TryNanoEmp` (`Q`), and `TryNanoOvercharge` (`X`, with `OpticCombatLink` eye-implant synergy), plus snapshot counters (`overcharged`, `dodges`, `shoves`, `empPulses`, `overcharges`).
  - `Tools/qa/check_combat.py`: added in-frame gunner health restore + `launched0` delta check in `frames()` and real-input Dodge (`C`) check.
  - Verified: `wave4bc-tests` **144/144 PASS** (`rc=0`); `wave4c-combat2` (`check_combat.py`) **25/25 PASS** (`rc=0`, **0 `LoadErrors`**).
- **Remaining:** burn-zone actors and first-person view models (scoped post-`port4`).

- **Wave 4A combat HUD + cook + QA green:**
  - `UI/AshfallHudWidget.{h,cpp}` now renders combat HUD feedback: crosshair hit / critical / kill markers (respecting `Settings.bHitMarkers`), top-center targeted droid health bar (observed `FERAL SCRAP DRONE 75 / 75`, `FERAL WORKER DROID 130 / 130`), and `+N XP` toast (confirmed in `wave4a-combat3/c05-droid-dead-cache.png`).
  - `Config/DefaultGame.ini` adds `/Game/Ashfall/Ported/Combat` (alongside `UI`, `Benches`, `Pip`) to `DirectoriesToAlwaysCook` so cooked packages include FirstContact droids and combat assets.
  - `Tools/qa/check_combat.py` updated for clean Outer Berms service-road vantage `[-80.0, -0.5, -20.0]`, live camera tracking, and in-loop health/armed checks.
  - Verified `wave4a-combat3` (`check_combat.py`): **24/24 PASS** (`rc=0`, **0 `LoadErrors`** in `game.log`).
- **Next steps:** Wave 4C over-the-shoulder aim camera, Dodge/Shove/EMP/Overcharge input bindings, burn-zone actors, and first-person view models before `port4` packaging.

Earlier milestone (2 Dec 2026 ~10:45):

- **Integration rule (06:00):** C++ reaches Source ONLY via `unreal-slice/ue_integrate.sh combat` from `combat/staging/` (mirrors Source/Ashfall).
- **Source now (green):** rules + all four runtime pieces (below); `Ashfall.Combat` 82/82 (run `rt1`). Not yet run: `ue_pass.sh combat`
  placement, `check_combat.py`, any GPU run / frames (runtime engineer agent adca9a565d27667f0 is on these).
- **Runtime (integrated 2 Dec ~10:40 via ue_integrate.sh, both targets green):** Combat/ AshfallCombatData (JSON loader + sound helpers),
  HealthComponent, CombatRuntimeRules (primer text, knock-down choice, steering, recoil kick), CombatFx (pooled basic-shape FX),
  DroidAnimInstance (own crossfade proxy + bone spins), Droid, DroidBolt, DroidEncounter, CombatPlaces (waystation, range plate, reset
  station, ARMS LOCKER), PlayerCombat, CombatSubsystem (adds health+combat to the pawn, session/order hooks, hotbar keys, primer, QA);
  Loot/ LootDrops, SalvageCache, SalvageNode; Tests/AshfallCombatRuntimeTests.cpp (10; Ashfall.Combat 82/82, run `rt1`).
  Game wiring (lines added only): `UAshfallSessionSubsystem::QaCommandExtensions` / `QaSnapshotExtensions` (header + 2 call sites in
  HandleQaCommand / AppendQaSnapshot). Script: `combat/staging-runtime/apply_game_hooks.py`. Staging scratch: `combat/staging-runtime/`.
  Importer: `Content/Python/ashfall/place_combat.py` (step `combat`). QA: `Tools/qa/check_combat.py` (imports check_slice_loop helpers).
- **Since (2 Dec, int5-int7 green):** combat assets load lazily and gate on compile (`FAshfallCombatAssets`; IsCompiling only, IsComplete
  never settles for unused permutations); the pistol grants its belt holster (Unity CarryKit.GrantHolster, flag carry:holster).
  Placement pass `cpl1`: 26 encounters, 42 salvage nodes, 1 waystation, 3 plates, 1 reset station, 1 locker = world.json, 0 errors.
  check_combat `cmb5`: 9/19 (holster missing -> no draw -> no plates/droids; knock-down/waystation/pause checks failed) -> fixed, rerun `cmb6`.
  Frames: no Unity combat reference frames exist yet (needs a Unity capture run: droids idle/aiming, bolt, pistol in hand, 13:00/20:30).
- **2 Dec ~20:45: check_combat `cmb10` PASSED 24/24** (int8/int9 green): range plates now tip the scene's own plate ISM instances and
  shots pass the plates' imported Unity BoxColliders (`UAshfallPlayerCombat::ShotIgnores`); waystation discovery also driven by the
  subsystem; the interface's loot window (modal Loot, R = take all) is used for caches and heaps. Frames + Unity side-by-sides:
  `unreal/evidence/port/20261202/combat/` (compare-1-bolts-gunners-pistol.jpg, compare-2-plates-kill-night.jpg, f13-/f2030-*, c0*).
  Seen: droids textured, correct scale and facing (worker charges the camera, gunners on the knoll, optic glow at 20:30), bolt core in
  flight at night, pistol lowered in the right hand, plates tip back.
- **Hooks needed / gaps:** (UI) hit/critical/kill markers, droid health bars, experience toast: data is in snapshot `combat.lastHit`,
  `UAshfallPlayerCombat::ExperienceAwarded`; (Player) fire/aim actions in the controller's contexts (combat polls IsInputKeyDown),
  over-the-shoulder aim camera and body facing the view while armed; (world) the scene's plate renderers/colliders duplicate RangeTarget.
  Not ported yet: FxBurst kill explosion (Unity's big burst; Unreal shows small sparks only), hover-wreck physics topple (scripted tip),
  belt holster visual, dodge/shove/EMP/overcharge input, first-person view models (design: weapon-driven view-model actor on the
  camera, arms IK onto grip sockets from weapons.json; ~600 lines + assets).
- **Frame-3 Nanite crash (2 Dec ~11:30):** combat now loads none of its meshes/materials until the player is past the gate
  (`FAshfallCombatAssets::Warm`, everything gated on IsCompiling/IsComplete). With that, launches st1-st5 (city, combat bound, no combat
  asset loaded) still crashed 2/5 in `Nanite::RecordShadingParameters`: not caused by combat assets (coordinator owns it).
- **Data source of truth:** `port/export/combat/world.json` (my exporter: resolved spawn world points, waystation respawn, range, tutorial).
  The world agent's `scene.json` `gameplay` section agrees on counts (26 encounters, 42 salvage nodes incl. the 9 next-level loot crates,
  which ARE SalvageNode components: nothing to add); its LockedSalvageCache (3) and BurnSalvage (22) are burn-zone/journey extras, out of this wave.
- **Rules (rules engineer, 2 Dec ~05:45):** `AshfallCombatRules.cpp` + `AshfallBurnRules.{h,cpp}` implemented, 72 `Ashfall.Combat.*` tests
  pass (run `test-rules1`); header gained members only (see the Rules section). Staging `combat/staging-rules/` (+ `last-green/`).
- **Data (done, plain python):** `port/tools/combat/export_combat.py` reads the Unity prefabs and scene YAML directly ->
  `port/export/combat/droids.json` (10 droids incl. Foreman variant, 3 burn-zone enemies; 4 bolt prefabs; C# field names, enums as ints:
  kind 0 Walker/1 Hover/2 Wheeled, attackMode 0 Melee/1 Ranged) and `world.json` (26 encounters / 86 spawns, 42 salvage nodes, 1 waystation,
  3 range targets, 1 reset station, the tutorial, PlayerCombat tuning). Copied by hand to `Content/Ashfall/Data/Json/Combat/`.
  Note: droids carry TWO armours, both applied in Unity: DroidThreat.armour (PlayerCombat ArmourReduced, 20 % floor) and FeralDroid.armour
  (Health.AdjustIncomingDamage, armourMinFraction floor).
- **Assets:** pass `ca3` (2 Dec 05:12, -nullrhi, --force) rc=0, 0 errors: 10/10 droids (SK + 54 A_ clips, lengths match), 5/5 static meshes, 128/128 SoundWaves, 2 FX masters, 0 missing. See the combat-assets section.
- **Steps registered** in run_pass.py: `combat-assets` (import_combat_assets.py) and `combat` (place_combat.py, written, not yet run).
- **Next, in order:** `ue_pass.sh combat <tag>` and check placement counts vs world.json; `ue_game.sh <tag> Tools/qa/check_combat.py`;
  look at frames (droids, pistol, bolt + laser tell, plate down, cache); fix round.
- **Not in scope this wave:** first-person view models, burn-zone hazards/expedition, combat verbs' Lattice programs beyond EMP/overcharge rules.
- **Files wanted from the world agent's exporter** (until then read from Unity YAML): DroidEncounter, SalvageNode, WardenWaystation,
  RangeTarget/RangeResetStation, BermsTutorial, LatticeTerminal positions and fields; Berms colliders for droid ground/LOS traces.


## Combat assets (combat-assets engineer, updated 2 Dec 2026 05:15)

- **Imported (pass `ca3`, run dir `unreal-slice/runs/pass-ca3-20261202T050751`, report `combat-assets-report.json`):** all 10 droids
  (`/Game/Ashfall/Ported/Combat/Droids/<id>/SK_<id>`, `SKEL_`, `PHYS_`, `A_<id>_<role>`; bones 5-72, no missing bones or clips, clip lengths
  equal the Unity sources), `Weapons/SM_ScrapPistol`, `SM_FieldRifle`, `Props/SM_RangeTargetPlate`, `SM_RangeTargetStand`, `SM_SalvageCache`,
  128 combat SoundWaves (contract paths), `FX/M_CombatFX_Additive` (Color, Intensity) and `M_CombatFX_Translucent` (+Opacity; unlit, two-sided;
  compiled on first load with an RHI, -nullrhi cannot compile). JSON copied to `Content/Ashfall/Data/Json/Combat/` (droid-visuals, weapons, fx, audio).
- **Facing verified** from the reference pose (UAnimPoseExtensions.GetReferencePose/GetBonePose, AnimPose.h 5.9): worker `socket_eye` at
  component (0, 22.5, 139.7) cm = Unity (0, 1.397, 0.225) m. Models face Unreal +Y, so the mesh component needs the -90 yaw (as characters).
  Ref-pose positions exclude `meshTransform` (gunner x1.001, reaper x1.206, scrap drone rig offset/x0.657) and the actor rootScale (Foreman 1.3).
- **Bone names** checked through `AnimPoseExtensions.get_bone_names` (the guessed API is gone).
- **Exported (plain python, run and checked):** `port/tools/combat/build_assets.py` rebuilds all (build_droids, validate_droids, build_fx_weapons, build_audio; fbx_to_glb.py via blender.sh for SalvageCache, run once).
  - 10 droid GLBs `port/export/combat/droids/<id>.glb`: one skinned mesh each; rigid droids (Lancer, Sentinel, ScrapDrone) are skeletal with rotors/wheel/Muzzle as bones; added socket bones `socket_eye`, `socket_glow`, `socket_weakpoint`. Foreman has its own GLB (worker mesh, RB_ForemanDroid material). Materials from the Unity .mat files (mask maps converted to glTF metal/rough with ImageMagick).
  - `validate_droids.py`: all pass (rest vs inverse bind <1e-6, rest = source model, clip lengths = Unity m_StopTime / source GLB, first frames match).
  - `droid-visuals.json` (sockets rest + idle0, Unity space, droid-root relative at rootScale 1; meshTransform; heightM; glowMaterialSlots; boneNames), `weapons.json`, `fx.json`, `audio.json` (128 clips, 0 missing). Weapons/props GLBs in `weapons/`, `props/`.
- **Importer:** `Content/Python/ashfall/import_combat_assets.py` (step `combat-assets`; also creates unlit FX masters `/Game/Ashfall/Ported/Combat/FX/M_CombatFX_Additive` (Color, Intensity) and `_Translucent` (+Opacity)). Unit tests pass (63/63).
- **Still to do / limits:** nothing rendered yet (materials and droids not seen in a frame); rotor blur discs are numbers only (fx.json, droid-visuals rotorBlurDiscs); SalvageHeapNode has no mesh (prefab is lights + motes only); the visible held pistol is the Steady Hands `pistol_hand.glb` (ScrapPistol.glb renderer disabled, PistolMods inactive).

## Rules (rules engineer, 2 Dec 2026 ~05:45)

- **Files:** `Combat/AshfallCombatRules.cpp` (every declaration of the header), `Combat/AshfallBurnRules.{h,cpp}` (BurnRules defaults,
  DoseRing, BurnMath, ExpeditionLoss, the death decision, treatment count), tests `Tests/AshfallCombat{Feel,Verbs,Balance,Burn}Tests.cpp`
  (72 tests). Staging `~/.local/state/ward-programme/unreal-slice/combat/staging-rules/` with `last-green/`.
- **Header additions (members only, nothing renamed):** `FAshfallDroidWeakPointRules::Centre/WorldRadius/Test` (DroidWeakPoint's zone
  maths with the anchor pose and the droid root scale passed in; FQuat holds Unity quaternion components);
  `FAshfallDroidProfile::FromRecord(record)` (C# DroidProfile.From from one Combat/droids.json record).
- **Burn rules API:** `FAshfallExpeditionLoss::ApplyDeath(whereX, cityEdgeX, shop, character, model, loot, soldScrap, primerDone, out death)`
  = Expedition.OnDowned without the world parts (dropped-kit cache, crumbs, ClearBody, notices); false = C# null (inside the walls).
  `FAshfallExpeditionTreatments` = TreatmentsUsed/TreatmentRefusal/CountTreatment. `FAshfallBurnMath::Roll` = FNV-1a + one SplitMix double.
- **Reuse:** `FAshfallWeaponBallistics::SkillFor/Accuracy` forward to `FAshfallWeaponStatPipeline` (same needle list incl.
  heavyweapons/energyweapons, same constant, static_assert on it).
- **Unity semantics kept:** Mathf.Lerp clamps t (re-created; FMath::Lerp does not); RoundToInt -> RoundHalfToEven (AwardFor, verb sample
  count); Vector3.Angle/normalized/ProjectOnPlane thresholds re-created; float arithmetic as C# (vectors are double FVector, compared
  with tolerances as the C# tests do).
- **Ambiguities resolved:** ThreatEstimate.ToString prints infinity as "Infinity" (Mono) and follows the C# formats ("0.#" trims zeros);
  droids.json fields missing from a record keep their C# defaults (lunge false, lungeDamage 70); `volleyPause` read as [x,y];
  the BurnZones rig has no BermsTutorial, so its deaths use primerDone = false and soldScrap = false as C#.
- **Not translated (reason):** FxBurst light budget, ControlOptions (not rules); CombatAudio SelectSet/Pick/Choose/droid field defaults/
  rifle clip folder (AudioClips, MonoBehaviours, Unity Assets; PickIndex covers the index rule); DesertRolloff's AnimationCurve
  interpolation (ported on RolloffGain, the curve's keys); NextLevelEnemies Ironclad retirement and outer POIs (assets/scene) and the
  "no nested droid" checks (prefab hierarchy); InstalledWeakPoints' anchor/height checks (prefab transforms; data half ported);
  PlaytestWorldCombat MapHomeMark and the BermsTutorial half of the primer test (ShouldReform ported); GameplayV2Fixes cache prefab /
  CraftingSession / source-text parts (EvictionOrder ported); BurnZones data tests (raw parts, loot tables, merchants), save round
  trip, PlateDoesNotStopFire, Inspect key, dropped-kit recovery (world code). LootTests has no EvictionOrder test.
