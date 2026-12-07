# East Gate Engineering & Logistics Hub (Ward Garage Overhaul)

Deliverables and technical integration reference for the East Gate Engineering & Logistics district overhaul, **Modular Yard Mule** ownership/rebuild system, **Pip** companion hardpoint mounting, active crew AI, and Mission Chain in `L_Ward.umap` (Unreal Engine 5.9).

---

## 1. Level Layout & Art Direction

The East Gate courtyard in `L_Ward.umap` was transformed into a dense industrial repair and logistics hub via [build_garage_assets.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/build_garage_assets.py), [generate_garage_textures.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/generate_garage_textures.py), and [garage_setup.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Python/ashfall/garage_setup.py), while preserving the existing East Gate perimeter arches, Karaveen freight sheds, service posts, `yard_mule`, `road_hauler_02`, and Growers freight lane.

### Architectural Zoning & Coordinates (`L_Ward`)
- **3-Bay Main Garage (`SM_Garage_MainShell` + `SM_Garage_OverheadCrane`):** Placed at `UE (-5520, -1560, 0)`, `Yaw = 90°`, `Scale = (1.0, 0.84, 1.0)`, opening West (`-X` UE / `+X` Unity) onto the flat apron (`Unity X ∈ [55.2..70+]`).
  - **Bay 1 (Personal Mule Rebuild Bay):** Centered at `UE (-5720, -1050, 0)` (`Unity (57.2, 0, -10.5)`), housing `personal_mule` flanked by `Garage_Bay1_Terminal` (`UE (-6120, -820, 0)`) and lead mechanic Kess (`UE (-6250, -780, 88)`).
  - **Bay 2 (Structural Weld Bay):** Houses `SM_Mule_StrippedChassis` on jack stands with active Niagara welding sparks (`Garage_WeldSparks_Bay2` -> `/Game/Ashfall/Effects/Niagara/NS_WeldingSparks`) and cool arc work light.
  - **Bay 3 (Fabrication & Bench Bay):** Houses `Garage_Workbench_Bay3` (`station_garage_bench` at `UE (-5480, -2060, 12)`), wheel racks, engine block stands, nano-cell racks, and tool chests.
- **Surrounding Support Yard Structures:**
  - **Vehicle Wash / Repair Gantry (`SM_Garage_WashGantry`):** `UE (-6800, -650, 0)`.
  - **Fabrication Stalls (`SM_Garage_FabricationStall`):** Two open stalls at `UE (-6050, 1800, 0)` and `UE (-7000, -250, 0)`, with a secondary workbench (`Garage_Workbench_FabStall2`) and welding sparks (`Garage_WeldSparks_Stall2`).
  - **Locked Parts Storage Cage (`SM_Garage_PartsCage`):** `UE (-5400, 1800, 0)`.
  - **Cargo Loading Canopy (`SM_Garage_CargoCanopy`):** `UE (-7050, 1750, 0)` feeding north toward the freight dock.
  - **East Gate Sign Gantry (`SM_Garage_EastGateSignGantry`):** `UE (-5160, 600, 0)`, `Yaw = 90°`.
- **World Map Registration:** Added landmark `ward:east_gate_garage` (`"East Gate Garage · Engineering"`, `Workshop`, `x: 66.0, z: -10.0, radius: 24, landmark: "garage_bay1"`) to [world_map.json](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/UI/Map/world_map.json).

### Materials, Visual Density & Performance Budget
- **Textures & Materials:** 37 procedural PNGs (11 PBR texture sets: concrete, corrugated steel, structural frame steel, hazard stripes, emissive work lamp, diagnostic screen, ward stencils/signs, Mule armor, tire rubber, alloy metal, emissive nano-cell crystal) instantiated against `M_WardStandard`.
- **ISM Batching & Culling:** 41 yard props (`SM_Garage_WorkBench`, `SM_Garage_ToolChest`, `SM_Garage_WheelRack`, `SM_Garage_NanoCellRack`, `SM_Garage_EngineBlockStand`, `SM_Garage_OilDrum`, `SM_Garage_CableSpool`, `SM_Garage_JackStand`) batched into `Ashfall_Garage_Props_ISM` with `ld_max_draw_distance` culling (`3500–4400 cm`). Nanite is enabled on structural shells.
- **Practical Lighting & Acoustic Envelope:** 7 practical point lights (`Light_Bay1_Overhead`, `Light_Bay2_WeldWork`, `Light_Bay3_Bench`, `Light_Bay1_TerminalCyan`, `Light_WashGantry`, `Light_FabStall2`, `Light_CargoCanopy`) capped to `<= 2` shadow casters total and `MaxDrawDistance = 2200–2400 cm`, paired with bounded interior `PostProcessVolume` (`Garage_Interior_PostProcess`) and `AudioVolume` (`Garage_Interior_AudioVolume`).

---

## 2. NPC Placement & Ambient Activity Plan

All East Gate personnel resolve through [modular_outfits.json](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/People/modular_outfits.json) (`MHC_Ward_*` MetaHuman rigs) and [people.json](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/People/people.json):

- **Lead Mechanic Kess (`npc_kess`):** Static foreman stationed at `UE (-6250, -780, 88)` outside Bay 1 with [npc_kess.json](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/npc_kess.json), [barks_npc_kess.json](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/barks_npc_kess.json) (6 contextual barks), and 13 ElevenLabs `eleven_v3` (`stability=0.5`) WAV voice lines (`7` dialogue nodes + `6` barks) generated via [generate_narrative_voices_elevenlabs.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/generate_narrative_voices_elevenlabs.py).
- **5 Active Garage Crew Walkers:** `garage_welder_01` (`UE (-6800, -1050)`), `garage_mechanic_01` (`UE (-6350, -1000)`), `garage_loader_01` (`UE (-7550, 750)`), `garage_fabricator_01` (`UE (-5420, -650)`), and `garage_diagnostics_01` (`UE (-5650, 400)`), patrolling closed yard loops between bays, fabrication stalls, and loading canopies.
- **12 Industrial Smart Slot Anchors:** Spawned across the bays and stalls using 5 new `EAshfallSmartActivity` types in [AshfallSmartObjectBridge.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/AI/AshfallSmartObjectBridge.h) and [AshfallPerson.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Npc/AshfallPerson.cpp):
  - `WeldStation` (3 anchors: Bay 2, North Stall, Fab Stall 2)
  - `UnderVehicleWork` (2 anchors inside Main Garage)
  - `EngineDiagnose` (2 anchors: Bay 1 apron, Wash Gantry)
  - `CargoLoad` (2 anchors at Cargo Canopy & loading lane)
  - `BenchFabricate` (3 anchors at Bay 3 Workbench & Fabrication Stalls)
- **Routine Unstick Hardening:** Updated `AAshfallPerson::Tick` (`AshfallPerson.cpp`) so stalled AI walkers advance `WalkerWaypointCursor` + `Distance` and call `ApplyTransform()` rather than retrying blocked waypoints indefinitely.

---

## 3. Mission Chain, Dialogue Beats & Progression

Implemented in [AshfallMuleWorkshop.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallMuleWorkshop.cpp), [AshfallSessionSubsystem.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Game/AshfallSessionSubsystem.cpp), [AshfallHudWidget.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/UI/AshfallHudWidget.cpp), and [AshfallVehicleDirector.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicleDirector.cpp):

1. **`garage:intro` — *Grease and Salvage***
   - Talk to Kess at Bay 1 (`greeting` -> `yard_overview` -> `starter_bought`) and purchase the rundown starter Mule for **2,725 credits** (`buy_starter_mule` choice action sets `garage:mule_owned` and unlocks `PersonalMule`).
   - Compass/HUD guidance keys: `garage:kess` -> `garage:bay1`.
2. **`garage:roadworthy` — *Four Wheels and a Pulse***
   - Fit all 4 wheels, open the hood to replace the burned drive controller (`wound_coil` or `mule_drive_controller`), slide open the rear cassette tray to seat a nano-cell cassette, and log `>= 25 m` on a Bay 1 test drive (`garage:test_drive_done`).
3. **`garage:outfitting` — *Built for the Berms***
   - Fit a rear bed/seating/heavy rack module, at least one utility kit (`mule_armor_kit`, `mule_weapon_mount`, or `mule_luggage_rack`), and the `mule_pip_bracket` docking cradle at the Bay 1 assembly terminal or fabrication workbench.
4. **`garage:shakedown` — *East Gate Shakedown Run***
   - Drive `personal_mule` out to Growers Receiving (`garage:shakedown_reached_growers`) and park back in Bay 1 (`<= 600 cm` from `GarageBay1Center`) to set `garage:operational`, awarding **85 credits** and **3 × `nano_cell`**.

### Catalog & Crafting Ties
- **12 Mule Parts ([city_catalog.json](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/city_catalog.json)):** `mule_wheel_stock`, `mule_wheel_allterrain`, `mule_drive_controller`, `mule_power_cassette`, `mule_power_cassette_hc`, `mule_bed_flatbed`, `mule_bed_seating`, `mule_bed_heavy_rack`, `mule_armor_kit`, `mule_weapon_mount`, `mule_luggage_rack`, `mule_pip_bracket` — tagged `["garage_parts", "mule_part", "garage_only"]` and excluded from Mira's general store (`npc_mira.json`).
- **7 Workbench Recipes ([ward_crafting.json](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/ward_crafting.json)):** `recipe_mule_wheel_stock`, `recipe_mule_wheel_allterrain`, `recipe_mule_drive_controller`, `recipe_mule_power_cassette`, `recipe_mule_bed_flatbed`, `recipe_mule_armor_kit`, and `recipe_mule_pip_bracket` registered under `station_garage_bench` (`Vehicle` category).

---

## 4. Modular Mule & Pip Integration Notes

### Modular Vehicle System
- **17 Separable Blender GLBs** ([build_modular_mule_parts.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/build_modular_mule_parts.py)): imported under `/Game/Ashfall/Ported/MuleModules/` and mapped across 11 `EAshfallMuleSlot` slots (`WheelFL`, `WheelFR`, `WheelRL`, `WheelRR`, `Engine`, `PowerCell`, `Bed`, `Armor`, `WeaponMount`, `LuggageRack`, `PipMount`) in [AshfallVehicleRules.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicleRules.h).
- **Starter & Ownership Gates ([AshfallVehicleModel.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicleModel.h), [AshfallVehicle.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicle.h)):**
  - `personal_mule` initializes unowned (`bOwned=false`), with `FL`/`RR` wheels missing (displaying Bay 1 jack stands when `< 4` wheels and unoccupied), `burned` controller, hood hinged open (`74°`), and empty cassette tray (`FuelMetres() == 0`).
  - `yard_mule` remains untouched in its original courtyard slot (`UE (-8350, 1200, 81)`) with `PipMount` bracket support added so existing freight routes (`check_vehicles.py`, `growers_route.json`) remain regression-free.
  - All modular state + `personalMule` pose/modules serialize cleanly under the `"personalMule"` save section in [AshfallVehicleDirector.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicleDirector.cpp).
- **Garage Interactions ([AshfallGarageActors.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallGarageActors.h), [AshfallGarageModalWidget.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/UI/Stations/AshfallGarageModalWidget.cpp)):**
  - `AAshfallMulePartPoint` physical interaction points spawn per slot on `personal_mule` (`E` opens Bay 1 assembly pre-focused on that slot).
  - `AAshfallGarageBayTerminal` (`E · Recall Mule to Bay 1 & Open Assembly`) docks `personal_mule` back onto Bay 1 and opens the diegetic `BAY 01 // MULE MODULAR ASSEMBLY` UI (`slot list`, live `roadworthiness`/`range`/`torque`/`grip`/`armor` readout, `Open/Close Hood`, `Pull/Seat Cell Tray`, `Mount/Unmount Pip`, and pack part fitting/removal).
  - `AAshfallGarageWorkbench` opens the engineering fabrication bench filtered to `station_garage_bench`.
  - While driving an outfitted `personal_mule`, pressing **`F`** fires the Pintle Pulse Emitter (`TryFirePintlePulse()`).

### Pip Companion Hardpoint Mounting
- **API & Controls ([AshfallPip.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Companion/AshfallPip.h), [AshfallPip.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Companion/AshfallPip.cpp)):**
  - Added `TryMountOnVehicle`, `TryUnmountFromVehicle`, `IsMountedOn`, and Command Index 6 **`"Mount / Dismount Mule"`** (plus Bay 1 modal toggle and QA commands `dev.vehicle.mount_pip` / `dev.vehicle.unmount_pip`).
  - Mounting requires the target vehicle to have `PipMount` installed (or `personal_mule` bracket fitted) and Pip trusted (`robot:pip:trusted`).
  - While mounted, Pip tracks `Vehicle->GetPipMountWorldTransform()` cleanly, remains active for threat scanning and defensive EMP pulses, exposes `mountedOnHardpoint` / `mountedVehicleId` in snapshot telemetry, and persists mount affinity inside the `"pip"` save section.

---

## 5. Unlock & Progression Summary

1. **Unowned Hulks -> Starter Ownership (2,725 cr):** Visit Kess in the East Gate courtyard -> claim Bay 1 `personal_mule`.
2. **Roadworthy Rebuild:** Craft (`station_garage_bench`) or buy (`Kess`) wheels, rebuilt controller (`wound_coil`), and cassette -> install physically in Bay 1 -> log 25 m test drive.
3. **Custom Outfitting:** Swap flatbed/seating/heavy rack beds, bolt scrap armor (`-60%` impact damage), mount overhead luggage rack, install rollbar Pintle Pulse Emitter (`F`), and fit Pip's latch cradle (`Mount / Dismount Mule`).
4. **Operational Dispatch:** Complete `garage:shakedown` to unlock full Berms exploration/hauling/combat utility (`garage:operational`, +85 cr, +3 nano cells).

---

## 6. Verification & Performance Summary (`builds/garage1`)

| Suite / Check | Scope | Result | Notes |
| --- | --- | --- | --- |
| C++ Build (`ue_build.sh AshfallEditor Development`) | Full Editor + Runtime C++ | **Succeeded (`rc=0`)** | Zero compile warnings/errors |
| C++ Automation Tests (`ue_test.sh Ashfall.Garage+Ashfall.Vehicles+Ashfall.Companion`) | Garage, Modular Mule & Pip tests | **76/76 PASS (`rc=0`)** | Executed after UI modal fix |
| C++ Automation Tests (`ue_test.sh Ashfall.LivingCity+Ashfall.Nav+Ashfall.Garage`) | SmartObjects, Nav, Walkers, Garage | **15/15 PASS (`rc=0`)** | Executed after final C++ edit (`AshfallPerson.cpp`) |
| Python Tooling Tests (`python3 -m unittest discover -s unreal/Ashfall/Tools/tests`) | Blender assets, JSON, Garage setup & QA tools | **159 OK (1 skipped)** | Executed after final script edits |
| Editor Passes (`ue_pass.sh garage-setup,nav` + `chaos-and-prune`) | Level geometry, navmesh, MetaHuman prune | **0 errors (`rc=0`)** | 9 structures, 41 ISMs, 7 lights, 12 SmartSlots, 6 crew; `projected=16/16 paths=6/6`; 45 legacy refs pruned |
| Packaged Build (`ue_package.sh garage1`) | Linux Development build | **8.3G (`rc=0`)** | `~/.local/state/ward-programme/unreal-slice/builds/garage1` (`ashfall` baseline untouched) |
| Native Garage QA (`check_east_gate_garage.py` on `builds/garage1`) | Starter state, Kess voice/dialogue, Bay 1 modal UI, rebuild, 35.4 m drive, Pip mount/unmount, day/night captures | **19/19 PASS (`rc=0`)** | `VRAM delta = 5,369 MiB` (`totalPeak = 9,723 MiB`); `0` log errors/fatals/ensures |
| Native People Regression (`check_people.py` on `builds/garage1`) | All 61 NPCs/crew groundedness, MetaHuman modular rigs, gait, camera framing, 61-NPC A/B sweep | **37/37 PASS (`rc=0`)** | All 5 `garage_*` crew moved `2.25–5.18 m`; `0` log errors/fatals/ensures; VRAM baseline `4,281 MiB`, peak `10,660 MiB` (`~6,379 MiB` during 61-NPC A/B camera sweep) |
| Native Vehicles Regression (`check_vehicles.py` on `builds/garage1`) | Legacy `yard_mule` + Growers freight delivery loop | **44/44 PASS (`rc=0`)** | Ran on `builds/garage1` prior to the `AshfallPerson.cpp` walker-unstick edit; `0` log errors/fatals/ensures |
| Native Pip Regression (`check_pip.py` on `builds/garage1`) | Pip companion follow, commands, legacy bed docking | **16/16 PASS (`rc=0`)** | Ran on `builds/garage1` prior to the `AshfallPerson.cpp` walker-unstick edit; `0` log errors/fatals/ensures |

### Key Artifacts & Source Links
- [garage_setup.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Content/Python/ashfall/garage_setup.py) · [build_garage_assets.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/build_garage_assets.py) · [build_modular_mule_parts.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/build_modular_mule_parts.py) · [generate_garage_textures.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/generate_garage_textures.py)
- [AshfallVehicleRules.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicleRules.h) · [AshfallVehicle.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicle.h) · [AshfallVehicleDirector.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallVehicleDirector.cpp) · [AshfallMuleWorkshop.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallMuleWorkshop.cpp)
- [AshfallGarageActors.h](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Vehicles/AshfallGarageActors.h) · [AshfallGarageModalWidget.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/UI/Stations/AshfallGarageModalWidget.cpp) · [AshfallPip.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Companion/AshfallPip.cpp) · [AshfallPerson.cpp](file:///home/teknetik/code/ao2/unreal/Ashfall/Source/Ashfall/Npc/AshfallPerson.cpp)
- [check_east_gate_garage.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/qa/check_east_gate_garage.py) · [generate_narrative_voices_elevenlabs.py](file:///home/teknetik/code/ao2/unreal/Ashfall/Tools/generate_narrative_voices_elevenlabs.py)
