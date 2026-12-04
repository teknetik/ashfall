# Port notes: world interactions (Lattice Jack and travel, container home, pack set-down, photo camera), 2 December 2026

Owner: world-interactions engineer. Area `interact`: `Source/Ashfall/Interact/`, `Source/Ashfall/Photo/`,
`Tests/AshfallInteractTests.cpp` (`Ashfall.Interact.*`, `Ashfall.Photo.*`), staging
`~/.local/state/ward-programme/unreal-slice/interact/staging/` (`.owned`: Interact, Photo; `../base/` holds the green copies
of the shared files I edit, for `git merge-file`), private syntax check `interact/tools/syntax.sh`, exporter
`port/tools/interact/export_interact.py` -> `port/export/interact/interact.json` (copied to
`Content/Ashfall/Data/Json/Interact/interact.json`), placement step `interact` (`Content/Python/ashfall/place_interact.py`),
check `unreal/Ashfall/Tools/qa/check_interact.py`, evidence `unreal/evidence/port/20261202/interact/`.

## State / next steps (keep current)

**State at 3 Dec 2026 (Wave 5B Berms interactables complete & verified).**
- **Export & runtime (`port/tools/interact/export_berms_world.py` -> `Content/Ashfall/Data/Json/Interact/berms_world.json`):**
  - Exported all remaining Outer Berms interactables: `FieldDataSlate` (6), `SurveyCairn` (3), `LockedSalvageCache` (3: Padlock, JunctionBox, CipherCrate), `FreightPoint` (10: 9 active at start + 1 inactive dead worker), `notices` (3: `CheckpointNotice` + `Bloomworks` / `Cinderline` Warden posts), `compassPoints` (22), and `WardenRescue` (`distressPost`, 3 `wardens`, `fallenRifle`). 0 export problems.
  - Added `Interact/AshfallBermsWorldData.{h,cpp}`, `Interact/AshfallBermsActors.{h,cpp}`, `UAshfallInteractSubsystem` spawning + `bermsWorld` QA snapshot + `dev.interact.completeOrder`, and `Ashfall.Interact.BermsWorldJsonLoadsAllRemainingInteractables` (`ue_integrate.sh interact` exit 0).
- **Verified:**
  - `Ashfall.Interact+Ashfall.Photo`: **10/10 PASS** (`rc=0`).
  - `check_berms_world.py` (`wave5b-berms4`, Xwayland `:5`): **13/13 PASS** (`rc=0`, 0 `LogLoadErrors`/`Error:`), verifying `CheckpointNotice`, `FieldDataSlate` (`cipher:417`), `CipherCrate` unlock+loot, `Padlock` shoot-to-break (`AshfallLockedSalvageCache_0/PadlockHit`) + loot, `SurveyCairn` (`cairn_outer_rim` discovering sites `3 -> 12`), and `FreightPoint` (`freight:page`) with real keyboard/mouse input.
  - `check_interact.py` regression (`wave5b-interact`): **58/58 PASS** (`rc=0`).
- **Remaining:** None for Wave 5B interactables (`WardenRescue` multi-wave combat and remaining 9 `FreightPoint` stages are wired in `AAshfallWardenRescuePoint` / `AAshfallFreightPoint` and ready for playthrough testing in `port5`).

**Earlier State at 3 Dec 2026 (Wave 4B pass `i1`).**
- **Placement pass (`ue_pass.sh interact i1`):** `rc=0`, **0 errors**; baked the 6 interact point actors (`jack: 1, terminal: 1, locker: 1, bunk: 1, door: 1, zone: 1`) directly into `L_Ward`.
- **Remaining:** E fabricator-window fallback on `AAshfallAssemblyBench` + remaining world interactables before final packaging.

**State at 3 Dec ~00:50.**
- **In the tree, green:** everything is in the tree, including Wave 3 fixes integrated via `ue_integrate.sh interact`:
  - `UI/Stations/AshfallGridWidget.{h,cpp}` (`NativeOnPreviewKeyDown` Enter handling so Enter confirms relay travel even while `nodeN` keeps focus),
  - `Interact/AshfallInteractActors.cpp` (`D.LeafMatrix.GetTransposed().TransformPosition(D.LeafColliderCenter)` for `COL_DoorLeaf`),
  - `Photo/AshfallPhotoCamera.cpp` (direct `FViewport::TakeHighResScreenShot` + `FHighResScreenshotConfig::SetFilename` for reliable 2x supersampled capture),
  - `Interact/AshfallInteractHooks.h`, `Interact/AshfallInteractSubsystem.cpp`, `Combat/AshfallPlayerCombat.cpp` (`FAshfallInteractHooks::PackSpeedScale` so combat's per-frame `WalkSpeed`/`RunSpeed` update preserves `PackSpeedBonus` while the pack is down).
  Staging equals the tree (shared files removed from `interact/staging/`). `ue_test.sh "Ashfall.Interact+Ashfall.Photo"` (`interact4-tests`) passed **9/9**.
- **Placement pass:** not yet run on `L_Ward`; runtime BeginPlay spawns the 6 actor kinds from `interact.json` cleanly (`spawnedFallback: 6`).
- **Last check:** `check_interact.py` (**`interact4`**, `unreal/evidence/slice/20261201/game-run/interact4/`): **58/58 PASS**, `rc=0`.
  - Lattice Jack grid, link & Esc; relay unlock, Enter fast travel, E save & return fast travel;
  - Home locked door notice & `COL_DoorLeaf` collider toggle; Linn housing lease (40 cr); leased door swing (-176 deg) & collider off; indoor first-person confine & wheel lock; locker Store all / Take one; bunk rest to 18:30 & wake; Continue waking at bunk;
  - Photo mode P, paused time, W/Space fly, mouse turn, wheel zoom, F12 1x (`1920x1080`) & 2x (`3840x2160`) PNGs, Esc exit;
  - Scavenger's kit search; pack set-down `G` outside walls, rucksack mesh, x1.08 walk speed (`3.4 -> 3.672 m/s`), out-of-reach refusal (`7.27 m`), `G` pick-up, Warden pack recovery inside walls.
- **Comparison sheets:** 27 sheets generated in `unreal/evidence/port/20261202/interact/sheets/` (`continue-at-home.jpg`, `home-door-open.jpg`, etc.). Visual inspection confirms close parity inside the home (`continue-at-home.jpg`); note `i09-after-rest.png` at 18:30 is brighter than Unity before Look2 `l2f` day/night fill scaling, `linn-housing.jpg` has no dialogue screenshot in `check_interact.py` (`check_people.py` covers Linn), and `check_interact.py` uses adjusted `BUNK_STAND` `(26.55, 0.5, -41.05)` and open `BERMS_OPEN` `(-85.0, 0.1, 2.0)`.
- **Interaction table:** 68 of 133 done (all owners); **E fabricator-window fallback** on `AAshfallAssemblyBench` + 65 world interactables remain for Wave 4.
- **Next step:** Optional `ue_pass.sh interact i1` to bake the 6 point actors into `L_Ward` before final packaging.

## Interaction inventory (Unity scene vs Unreal)

Unity offers E through three paths in `GameSession.Interact`: a colonist in reach (`NpcAgent`), the Lattice point
(`latticePoint`, 3.15 m), a Ring Gate box (`ringPoint`: **null in the saved scene**, so the offline-ring line never fires),
then the nearest `WorldInteractable`. The saved scene has **132 WorldInteractable** components (exporter count), plus
runtime ones (PackDrop's ground pack, droid loot caches, BermsContractBoard). By script on the same GameObject:

| Unity (count in scene) | What E does | Unreal actor | Owner | State |
| --- | --- | --- | --- | --- |
| NpcAgent (talking colonists) | conversation | `AAshfallNpc` | people/session | done (theirs) |
| GameSession.latticePoint (1) | Lattice Jack sector grid | `AAshfallLatticeJack` | **interact** | done |
| GameSession.ringPoint (0) | offline ring line | none needed (null in scene) | - | n/a |
| LatticeTerminal (1, Waystation Lattice Relay) | key unlock, save, travel to Ward | `AAshfallLatticeTerminal` | **interact** | done |
| WardHome locker (1) | stash window | `AAshfallHomeLocker` | **interact** | done |
| WardHome bunk (1) | rest window | `AAshfallHomeBunk` | **interact** | done |
| HomeDoor locked prompt (1) + leaf | knock notice; door swings for the tenant | `AAshfallHomeDoor` | **interact** | done |
| CameraConfineZone (1) | holds first person inside | `AAshfallCameraConfineZone` | **interact** | done |
| PackDrop ground pack (runtime) | pick the pack up | `AAshfallDroppedPack` | **interact** | done |
| SalvageNode (42, incl. the scavenger's camp bedroll) | timed search -> loot | `AAshfallSalvageNode` | combat | done (theirs) |
| Droid loot SalvageCache (runtime) | loot window | `AAshfallSalvageCache` | combat | done (theirs) |
| RangeResetStation (1), ARMS LOCKER (1) | range reset, pistol | `AAshfallRangeResetStation`, `AAshfallArmsLocker` | combat | done (theirs) |
| Yard Mule (7) and Road Hauler (5) posts, dispatch | drive, load, repair, upgrade, recover | `AAshfallVehicle`, `AAshfallVehiclePost` | vehicles | done (theirs) |
| CargoCrateInteractable (3 provision crates) | carry crates | `AAshfallCargoCrate` | vehicles | done (theirs) |
| Pip tray + feeder trail (4) | Pip rescue steps | `AAshfallPipPost` | companion | done (theirs) |
| CraftingStationMarker (3 active, 1 inactive) | hands-on bench job if due, else fabricator window | `AAshfallAssemblyBench` (bench job) | benches | E opens the bench; **fabricator-window fallback on E not wired** (dialogue fallback is: below) |
| BurnSalvage (22), Burn-zone Warden posts (2) | heavy salvage, post notes | none | burn zones (not in this wave) | not ported |
| FreightPoint (10), Freight loading winch/release (2) | freight investigation | none | not assigned | not ported |
| FieldDataSlate (6) | read a slate | none | not assigned | not ported |
| SurveyCairn (3) | survey map sites | none | not assigned (map) | not ported |
| LockedSalvageCache (3) | locked crates | none | not assigned | not ported |
| WardenRescue: 3 defenders, fallen rifle, distress post (5) | journey rescue | none | not assigned (journey) | not ported |
| Journey boards (Field Supply equipment, Second Shift, Mule handling/range/speed, freight receiving, western trail) (7) | read a board | none | not assigned (journey) | not ported |
| CheckpointNotice (1) | checkpoint briefing | none | not assigned | not ported |

Counts: 132 scene WorldInteractables + the Lattice point. Done in Unreal (any owner): 42 + 2 + 12 + 3 + 4 + 1 (Jack) + 1
(relay) + 2 (locker, bunk) + 1 (door) = **68 of 133**; this area's share: **6 of 6** plus the runtime ground pack and the
confine zone. Not ported (no owner in this wave): 65, listed above for whoever takes the journey, freight, burn-zone and
map work.

## Hooks into finished areas (staged from `green/Source`, additive)

- `Player/AshfallCharacter.{h,cpp}`: `SetCameraConfined(bool)` / `IsCameraConfined()` (Unity `FollowCamera.Confined`):
  keeps the boom, holds first person and ignores the wheel while confined, gives the boom back on release.
- `UI/Stations/AshfallStations.h`: `IsPhotoOpen()`, `IsGridOpen()` (the photo camera follows the page).
- `UI/Stations/AshfallGridWidget.cpp`: linking a sector records `Core.bLinked`, `Core.SelectedDestination` and marks the save
  dirty (Unity `GameSession.SelectDestination`; the city visit's "Use the Lattice Jack" step never ticked before).
- `Game/AshfallSessionSubsystem.cpp`: the "fabricator" dialogue action, when the benches decline (no hands-on job due),
  asks `FAshfallInteractHooks::OpenFabricatorForNpc` (Brann: Salvage workbench, `station_field_fabricator`; Torr: armour
  bench), which closes the conversation and opens the stations' fabricator window.

Hooks set at run time (no file change): `UAshfallGridWidget::FastTravel` and `CombatBlock`, `UAshfallPhotoWidget::Capture`
(and an empty `ApplyCamera`: the camera reads the panel's `Controls` every frame), the session's `QaCommandExtensions`
(`dev.interact.*`) and `QaSnapshotExtensions` (`interact` block), the core's `Saved` (reason `rest` -> wake at the bunk),
the pack's `CapacityFailure` wrap and `FAshfallCarryMounts::SlotSetDown`.

## Decisions and deviations

- Actors are placed by the importer step `interact`; when a level has none of a kind, `UAshfallInteractSubsystem` spawns it
  at BeginPlay from interact.json (same class, same fields), so the features work before the pass runs.
- Unity's reach is a 3D distance from the feet; the port's scan is horizontal with a vertical window, so every point
  reports `sqrt(range^2 - dz^2)` for the player's current height (`AshfallInteractRules::HorizontalReach`). Points that
  are not usable (locker and bunk before the lease, the locked-door prompt after it) report a negative reach rather than
  hiding (hiding the door would hide its leaf).
- The door takes over the importer's leaf instance: it finds the ISM instance of `SM_<leaf mesh>` at the leaf's position in
  the `Ward home` container, hides it (or removes the instance), and draws a movable copy on a hinge at the Unity leaf
  transform; the leaf's box in the collider set is found by position and switched off while the door is open (Unity
  `leafCollider.enabled = OpenFraction < .15`). Door open/close sounds are not ported (Unity clips on the door).
- Continue wake: the core starts the session before the world exists, so the subsystem applies the wake once the pawn has
  begun play: the last unlocked terminal, else the bunk when leased and rested (Unity `WardSaveGame.Continue`); a new game
  has neither. The terminal case re-notifies "You wake at <relay>." (the core's greeting assumes Ward).
- Pack set-down: G in play outside the walls (combat's `InBerms`), rucksack mesh from Field Supply's stand
  (`SM_b6f3e917..._n8702613611514126381`), speed x1.08 on walk and run, carry mounts of the storage slot off, pickups refused
  out of reach. **Not ported:** the steadier shot cone (combat has no `SteadyScale`; `FAshfallInteractHooks::PackSteadyScale`
  returns 0.75 for combat to multiply), the hidden pack on the colonist's back, and the compass/map site for the pack.
- Photo camera: a transient `AAshfallPhotoCamera` view target, input from a Slate input pre-processor (game paused, gameplay
  mapping off); the panel keeps its keys. Capture: `FScreenshotRequest` (no UI) for 1x, then `HighResShot 2 filename=...`
  for the 2x copy; QA runs write to `<qa dir>/photos`. Left Alt freeing the cursor over the panel is not ported.
- Knock-down card: Unity shows it from `Expedition.LastDeath` (burn zones' expedition loss), which is not ported; nothing
  to hook until the expedition exists (combat's notes list it out of scope).
- Rest bracket (`UAshfallRestWidget::BunkOnScreen`): not wired (the rest widget is private to the stations manager).
