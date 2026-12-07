# Ashfall Unreal 5.9 — `modern7` & `modern7b` Results (6 Dec 2026)

Consolidation and refinement pass on top of [MODERN5-RESULTS.md](MODERN5-RESULTS.md) and [MODERN6-RESULTS.md](MODERN6-RESULTS.md), focused on cooking cleanup, live Diegetic HUD activation, `FAshfallUnitySpace` hot-path removal, shade-sail wind isolation, and `` ` `` Developer Menu ergonomics.

Canonical packaged Linux player updated at `~/.local/state/ward-programme/unreal-slice/builds/ashfall/Linux/Ashfall.sh` (**`8.1G`**).

---

## 1. Summary of Changes Implemented & Verified

### A. Legacy Character Shell Cook Pruning (`modern7`)
- **Config:** [DefaultGame.ini](../unreal/Ashfall/Config/DefaultGame.ini) replaced the blanket `/Game/Ashfall/Ported/Characters` cook directory with the **`5`** kept character folders (`brann`, `colonist`, `courtyard_mender`, `mira`, `rodin_yard_mechanic`, plus `/Game/Ashfall/Rig/Locomotion/rodin_yard_mechanic`) and added **`30`** superseded legacy folders (+ corresponding `/Game/Ashfall/Rig/Locomotion/*` folders) to `DirectoriesToNeverCook`.
- **Level Cleanup:** `ASHFALL_PRUNE_APPLY=1 ue_pass.sh chaos-and-prune modern7-prune` (`rc=0`) cleared `47` hardcoded legacy meshes and `188` legacy animation overrides from `L_Ward.umap` (backup saved at [L_Ward.pre-modern7.umap.bak](file:///home/teknetik/.gemini/antigravity/brain/879fa415-e448-45e1-ac1a-e083f25616dd/scratch/L_Ward.pre-modern7.umap.bak)).
- **Packaged size:** dropped from **`8.3G`** (`modern6`) to **`8.0G`** (`modern7`) / **`8.1G`** (`ashfall` with `modern7b`).

### B. Live Diegetic HUD Glass Activation (`modern7`)
- Wired `UAshfallDiegeticPanel` + `MI_UI_DiegeticGlass` directly into the active HUD in [AshfallUiSubsystem.{h,cpp}](../unreal/Ashfall/Source/Ashfall/UI/AshfallUiSubsystem.cpp) and [AshfallSystemWidget.cpp](../unreal/Ashfall/Source/Ashfall/UI/AshfallSystemWidget.cpp), adding diegetic glass intensity/glitch pulse controls and `F9`/`DevMenu` preview triggers for `WardenIntro`, `SpanCollapse`, and `WardenRescue`.
- Visually verified in live gameplay captures (`i07-hud-day.png`, `i08-hud-night.png`, `m7b-devmenu-closed.png`), with `check_interface.py` **`60/60 PASS`** and `check_anchor.py` **`72/72 PASS`**.

### C. `FAshfallUnitySpace` Hot-Path Cleanup (`modern7`)
- Reduced or eliminated per-tick `FAshfallUnitySpace` coordinate round-trips across `11` runtime C++ modules:
  - `AshfallPip.cpp`: `0` per-tick calls on `CrowdMove` Assist follow.
  - `AshfallDroid.cpp`: `28 -> 14`; `AshfallPlayerCombat.cpp`: `17 -> 10`; `AshfallDroidEncounter.cpp`: `4 -> 2`.
  - Cleaned native paths in `AshfallCharacter.cpp`, `AshfallConversationCamera.cpp`, `AshfallPhotoCamera.cpp`, `AshfallVehicle.cpp`, `AshfallVehicleDirector.cpp`, `AshfallHudWidget.cpp`, and `AshfallPerson.cpp`.

### D. Living City Smart Slots & Shade Sail Wind Fix (`modern7` + `modern7b`)
- **Playable Smart Object Hubs (`modern7`):** Prioritized `EastGate` and `HillTree` landmark hubs in [living_city.py](../unreal/Ashfall/Content/Python/ashfall/living_city.py) (`21` Smart Object slots: `AwningShelter: 4`, `MarketBrowse: 10`, `RailingLean: 7`; `EastGate: 2`, `HillTree: 5`, `Core: 6`, `Karaveen: 6`, `Works: 2`) and added approach movement onto Smart Object slots in `AAshfallPerson`.
- **Shade Sail Artifact Fix (`modern7b`, no asset rebuild needed):**
  - **Root cause found:** In `Ported: Ward shade sails`, every shade sail already has cleanly split static sub-meshes (`SS_*_Poles_LOD0`, `SS_*_Steel_LOD0`, `SS_*_Stone_LOD0`, `SS_*_Corners_LOD0`, `SS_*_Hem_LOD0` border rope, `SS_*_FestoonBulbs_LOD0`, `SS_*_FestoonCable_LOD0`, `SS_*_FestoonDead_LOD0`, plus the pure fabric `SS_*_Fabric_LOD0` and shadow proxy `SS_*_Fabric_LOD1`). Earlier passes matched on actor label and applied `M_WardClothWind` onto poles, cables, opaque bulb sockets (creating double-vision overlapping bulbs against static emissive glass), hem ropes (flapping string edges), and editor cameras, while skipping `SS_*_Fabric_LOD0` because its parent was `M_WardFoliage`.
  - **Fix in [living_city.py](../unreal/Ashfall/Content/Python/ashfall/living_city.py):**
    1. Restored all **`90`** prior `Cloth/*_ClothWind` material slots back to their original rigid materials.
    2. Fixed `_material_blend_mode_name` (`BLEND_[A-Z_]+` regex) and `_material_is_emissive_or_translucent` (ignoring default `T_Default_White` `EmissiveTex` placeholders when `EmissiveColor == (0,0,0)`).
    3. Switched hashed `SM_<32hex>_*` matching to `VERIFIED_PORTED_CLOTH_MESHES` (`_HASHED_PORTED_MESH_RE` rejects all other hashed rigid meshes including `Hem`, `Poles`, `Festoon*`, `Steel`, `Stone`, `Corners`), converting **`9`** verified pure-fabric slots across `5` `BLEND_MASKED` instances (`M_WardClothWind_Masked` with `MSM_TWO_SIDED_FOLIAGE` subsurface translucency):
       - `4` Ward shade sail canopies (`SS_Courtyard_Fabric_LOD0`, `SS_Lattice_Fabric_LOD0`, `SS_Market_Fabric_LOD0`, `SS_Apron_Fabric_LOD0`, `pin_mode = 0.0`) + `4` matching shadow proxies (`SS_*_Fabric_LOD1`, `pin_mode = 0.0`).
       - `1` hanging Vanguard Hall banner (`VH_Banner_LOD0`, `pin_mode = 1.0`).
    4. Updated `CLOTH_WIND_HLSL` (`DEFAULT_CLOTH_AMPLITUDE = 7.5`, `DEFAULT_CLOTH_FREQUENCY = 1.9`) to remap canopy planar UVs (`saturate((UV0 - 0.04) / 0.92)`) so `sin(pi*u) * sin(pi*v)` locks all 4 outer seams tightly against the rigid hem/corners while only the interior belly billows (`[-10, 10] cm` clamp).

### E. Developer Menu Keybind Mapped to `` ` `` (`modern7b`)
- [DefaultInput.ini](../unreal/Ashfall/Config/DefaultInput.ini): Remapped Unreal's raw command-line console from `Tilde` to `F10` (`-ConsoleKeys=Tilde` / `+ConsoleKeys=F10`).
- [AshfallUiSubsystem.cpp](../unreal/Ashfall/Source/Ashfall/UI/AshfallUiSubsystem.cpp): Bound `EKeys::Tilde` in `FAshfallDebugInspectorInputProcessor` (skipping text input widgets) to call `ToggleDeveloperMenu()` from both Play HUD and when the Developer UI has Slate focus (`F9` remains bound too).
- [AshfallSystemWidget.cpp](../unreal/Ashfall/Source/Ashfall/UI/AshfallSystemWidget.cpp): Updated close button (`" ` / F9 / Esc"`) and footer (`"` or F9 toggles this menu anytime (F10 raw console)."`).

---

## 2. Verification Results (`modern7` + `modern7b`)

### Build & Unit/Automation Tests
- **Python importer/tooling tests:** `python3 -m unittest discover -s unreal/Ashfall/Tools/tests` -> **`142` run, `1` skipped, `0` failures** (`rc=0`).
- **Editor cloth passes:**
  - `ASHFALL_CLOTH_MASTERS_ONLY=1 ue_pass.sh living-city modern7b-cloth-masters2 --rhi --force` -> **`rc=0`, `0` errors**.
  - `ue_pass.sh living-city modern7b-living2 --force` -> **`rc=0`, `0` errors** (`9` converted slots, `0` rigid poles/hems/festoons/cameras).
- **C++ compilation:** `ue_build.sh AshfallEditor Development` **`rc=0`**; `ue_build.sh Ashfall Development` **`rc=0`**.
- **C++ automation tests:**
  - `modern7-tests` (`Ashfall`): **`275/275` PASS** (`0` fail).
  - `modern7b-tests` (`Ashfall.LivingCity+Ashfall.Ui+Ashfall.Diegetic+Ashfall.DebugInspector+Ashfall.People+Ashfall.Player`): **`rc=0 PASS`** (`passed=59`, `failed=0`, `notRun=0`, `total=63`).

### Packaged QA & Telemetry (`builds/ashfall` `8.1G` / `builds/modern7` `8.0G`)
| Check | Scope | Result | Notes |
|---|---|---|---|
| `ashfall-m7b-start1` | Packaged `builds/ashfall` | **PASS `1/1`** (`rc=0`) | Combat runtime bound cleanly at frame 620 |
| `ashfall-m7b-people` | Packaged `builds/ashfall` | **PASS `37/37`** (`rc=0`) | `0` Error/Fatal/ensure lines |
| `ashfall-m7b-interface` | Packaged `builds/ashfall` | **PASS `60/60`** (`rc=0`) | Live Diegetic HUD glass verified in `i07-hud-day.png`, `i08-hud-night.png` |
| `ashfall-m7b-berms` | Packaged `builds/ashfall` | **PASS `13/13`** (`rc=0`) | Clean pass on rebuilt build |
| `ashfall-m7b-visuals` | Packaged `builds/ashfall` | **PASS `5/5`** (`rc=0`) | Live XTEST `grave` (`` ` ``) open & close verified (`m7b-devmenu-tilde.png`, `m7b-devmenu-closed.png`), festoons/poles/canopies visually verified |
| `ashfall-m7b-pip` | Packaged `builds/ashfall` | **`12/16` (`rc=1`)** | Same pre-existing `modern7` 4s post-teleport Mule entry timeout in `check_pip.py` (snapshot confirms `lastEntryResult="entered"`, `riding=true`), while `check_vehicles.py` passed `44/44` in `modern7` |
| `modern7-slice_loop` / `vehicles` / `combat` / `anchor` / `warden_rescue` / `inspector` | `builds/modern7` | **PASS** | `53/53`, `44/44`, `29/29`, `72/72`, `11/11`, `3/3` |
| `modern7-measure-world` | `builds/modern7` | **PASS (`rc=0`)** | Game VRAM `~5,601 MiB` (`<= 6,144 MiB` cap), `36.68–53.17 FPS` (`default`), `cam_gate` `43.19 FPS`, `0` hitches `> 50 ms` |
