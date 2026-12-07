# Ashfall Ward Perimeter Wall Survey & Fortification Plan

> **Source basis & status:** `port/export/scene.json` was removed during the 4 Dec 2026 Unreal consolidation (`a3c32a5ef`). This survey is derived from the preserved Unity R17 scene (`archive/unity-r17-final:unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity`), `art/perimeter_walls_20261001/{pw_layout.py,layout.json}`, `art/west_gate_20260926/layout.json`, `art/west_gate_arches_20261001/README.md`, `art/ward_city_expansion_20261128/{remaining-zones-plan.md,README.md}`, `inspect-all.jsonl`, `PopulationTrialNetwork.json`, `port/data/world_map.json`, and `unreal/Ashfall/Content/Python/ashfall/{nav_setup.py,place_scene.py,world_optimize.py}`. Live `L_Ward.umap` counts in Section 5 remain to be populated after the coordinator runs `wall_fortify.py`.

---

## 1. Coordinate Convention & World Envelope

- **Transform rule (`convert.py` / `nav_setup.py`):**
  $$\text{UE }(X, Y, Z)\text{ cm} = (-100 \cdot \text{Unity } x,\; +100 \cdot \text{Unity } z,\; +100 \cdot \text{Unity } y)$$
- **Inner Ward vs Outer Berms:**
  - **Outer Berms** (combat zone with feral droids) lies west of the city at **Unity $x < -59\text{ m}$** ($\text{UE } X > +5900\text{ cm}$, extending out to $\text{UE } X \approx +54900\text{ cm}$).
  - **Expanded Ward** (`Core`, `Growers`, `Freight`, `Karaveen`, `Works`, and the four southern `Courts`) spans roughly **$\text{UE } X \in [-14400, +6000]\text{ cm}$**, **$\text{UE } Y \in [-8620, +7200]\text{ cm}$** (from `PopulationTrialNetwork.json` and district bounds).

---

## 2. Wall Architecture & Classification

`unreal/Ashfall/Content/Python/ashfall/wall_fortify.py` classifies all candidate level geometry (`StaticMeshActor`, `InstancedStaticMeshComponent` instances across `Ported:*` and `Ashfall_ISM_Batch_*` containers, and upright `AAshfallColliderSet` `Boxes`) into four categories:

### 2.1 `outer_perimeter` — Outer Ward Perimeter Walls (Fortified)

Walls and retaining boundaries separating the inner Ward districts from the Outer Berms / exterior terrain:

| Segment / Group | Unity $(x, z)$ m | Unreal $(X, Y)$ cm | Mesh / Collider Notes |
| --- | --- | --- | --- |
| **Core West — Berms wall north** | $x = -59.0,\; z \in [4.6, 44.0]$ | $X = +5900,\; Y \in [460, 4400]$ | `PW_BW_*` (3.0 m tall, 2.0 m thick) + `COL_BLD_berms_gate_wall_north` |
| **Core West — Berms wall south** | $x = -59.0,\; z \in [-44.0, -2.5]$ | $X = +5900,\; Y \in [-4400, -250]$ | `PW_BW_*` (incl. old siege `breach`/`collapse` at $z \in [-17.5, -7.5]$ backed by `COL_BLD_berms_gate_wall_south`) |
| **Growers West — Service Flanks** | $x = -60.0,\; z \in [44.5, 55.5]$ | $X = +6000,\; Y \in [4450, 5550]$ | `Retained boundary segment 1/2` ($z = 45.6, 53.9$) + `Edge wall 8` split |
| **South Court West** | $x = -30.1,\; z \in [-86.2, -44.5]$ | $X = +3010,\; Y \in [-8620, -4450]$ | `West terrace edge` retaining perimeter |
| **Courts South Retaining** | $x \in [-30.1, +110.2],\; z = -86.2$ | $X \in [-11020, +3010],\; Y = -8620$ | `South terrace edge`, `Repair`/`Cistern`/`Seed` `South retaining` |
| **Seed Court East (south of Works)** | $x = +110.2,\; z \in [-86.2, -62.0]$ | $X = -11020,\; Y \in [-8620, -6200]$ | `East retaining south` / `middle` |
| **Works Outer Perimeter** | $x \in [110.2, 144.0],\; z \in [-62.0, -40.0]$ | $X \in [-14400, -11020],\; Y \in [-6200, -4000]$ | `WorksYard_Retaining_LOD0`, `WalkInRepairShop`, `BrokenWorkshopRemnants` |
| **Karaveen & Freight Outer Edges** | $x \in [58.0, 98.0],\; z \in [-40.0, +68.0]$ | $X \in [-9800, -5800],\; Y \in [-4000, +6800]$ | Deliberately left open/unwalled in Unity expansion passes (`Freight` / `Karaveen` outer shoulders) |
| **Growers North & Upper West** | $x \in [-44.0, +58.0],\; z \in [54.0, 72.0]$ | $X \in [-5800, +4400],\; Y \in [5400, 7200]$ | `GrowersGround` terrace perimeter (north/west edges facing outer basin) |

### 2.2 `internal_expansion` — Internal Ward Expansion Walls (NEVER Touched)

Walls dividing inner Ward districts from each other must **never** be modified or patched:

- **Original North Wall** ($\text{UE } Y = +4450\text{ cm},\; X \in [-5850, +5850]$): separates `Core` from `Growers`; includes `Retained north wall west/east` and the open passage at Unity $x \in [19.6, 24.4]$ ($\text{UE } X \in [-2440, -1960]$).
- **Original South Wall** ($\text{UE } Y = -4450\text{ cm},\; X \in [-10850, +2850]$): separates `Core` from `South/Repair/Cistern/Seed Courts`; includes `East passage - repaired collapse`, `West passage`, and `NavLink_CourtyardChildrenGate`.
- **Original East Rampart** ($\text{UE } X = -4800\text{ cm},\; Y \in [-4400, +4400]$): `PW_EX_*` rampart separating `Core` from `Karaveen`, housing **East Gate** Arches A & B (`Gate infill` between arches).
- **Strip Wall** ($\text{UE } X = -5900\text{ cm},\; Y \in [-4350, +4350]$): `Retained outer strip north/south` inside the Karaveen arrival yard.
- **Court-to-Court Shared Boundaries** ($\text{UE } X \in \{-1600, -6010, -8620, -11020\},\; Y \in [-8450, -4550]$): `Retained shared boundary`, `Repair_Boundary_Masonry_LOD0_OpenSharedEdge`, `OriginalBoundary_LOD0_RepairCourtCut`, and `Retained Courts east wall north/south` (Works dogleg opening at $Y \in [-5310, -4890]$).

### 2.3 `outer_berms_basin` — Far Outer Berms Basin Boundary

- `Outer Berms/Berms expanse/Boundary/Edge wall 0..28` and old `Boundary colliders` (`Boundary west/north/south`) sit along the far mountain bowl perimeter ($\text{UE } X > +6600\text{ cm}$ or outer ring out to $550\text{ m}$), outside the Ward perimeter. They are ignored as Ward wall coverage.

---

## 3. Intentional Gates, Roads & `NavLinkProxy` Thresholds Preserved

`is_intentional_gate_opening(...)` and `find_perimeter_gaps(...)` subtract all intentional openings (plus configurable corridor padding, default `150 cm`) before emitting any wall patch:

| Opening / Corridor | Unity $(x, z)$ m | Unreal $(X, Y)$ cm | Notes |
| --- | --- | --- | --- |
| **West Gate Portal** (`west_gate`) | $(-59.0, 1.0)$, $z \in [-2.5, 4.5]$ | $(+5900, +100)$, $Y \in [-250, +450]$ | Main 7 m West Gate portal into Outer Berms; never closed |
| **`NavLink_WestGateThreshold`** | $(-58.3, 1.0) \leftrightarrow (-62.0, 1.0)$ | $(+5830, +100) \leftrightarrow (+6200, +100)$ | Bidirectional gate threshold ramp (`nav_setup.py`) |
| **West Gate Checkpoint Road / Long Gate** | $(-61.0..-63.0, -1.0..0.5)$ | $(+6100..+6300, -100..+50)$ | Warden post approach road & `cam_bv_long_gate` corridor |
| **East Gate Arches A & B** (`city:barred_gates`) | $(48.0, 0.0)$, $(48.0, 12.0)$, $(51.0, 6.0)$ | $(-4800, 0)$, $(-4800, +1200)$, $(-5100, +600)$ | On internal East Rampart (both classified internal & preserved) |
| **Growers Western Service Opening & `NavLink_GrowersWestService`** | $(-60.0, 50.0)$; $(-42.5, 54.0) \leftrightarrow (-55.0, 53.0)$ | $(+6000, +5000)$; $(+4250, +5400) \leftrightarrow (+5500, +5300)$ | 6 m western service trail connecting Growers to Outer Berms |
| **`NavLink_CourtyardChildrenGate`** | $(-11.5, -54.85) \leftrightarrow (-11.5, -52.5)$ | $(+1150, -5485) \leftrightarrow (+1150, -5250)$ | Internal South Court <-> Courtyard Children gate |
| **`NavLink_WorksRampLower` & `Upper`** | $(110..113, -51..-50.4)$; $(86..92, -38..-41)$ | $(-11000..-11300, -5100..-5040)$; $(-8600..-9200, -3800..-4100)$ | Internal Works elevation links |
| **Live Level Gate / `NavLinkProxy` Discovery** | — | Dynamic | `wall_fortify.py` also reads live `ANavLinkProxy` `point_links` and gate actors from `L_Ward.umap` |

---

## 4. Gap Detection & Idempotent Fortification (`wall_fortify.py`)

1. **Gap Detection (`find_perimeter_gaps`):**
   - Projects all `outer_perimeter` wall/collider segments within `450 cm` lateral tolerance onto the 18-edge `WARD_OUTER_PERIMETER_EDGES` polygon.
   - Merges contiguous/nearly-contiguous wall intervals (welding $\le 5\text{ cm}$ seams), subtracts covered intervals and intentional gate/road/NavLink intervals, and flags remaining uncovered gaps $\ge 180\text{ cm}$.
   - Also provides `find_angular_perimeter_gaps(...)` for radial ring verification.
2. **Modular Patch Planning (`plan_wall_patches`):**
   - Subdivides any gap $> 500\text{ cm}$ into modular bays ($\le 500\text{ cm}$ each + `20 cm` joint overlap, `180 cm` thick, `300 cm` tall) tagged with the local district (`Core`, `Growers`, `Freight`, `Karaveen`, `Works`).
3. **Survey-Only vs Apply Mode:**
   - `ASHFALL_WALL_SURVEY_ONLY=1`: writes `wall-survey.json` in the run directory and exits without modifying `L_Ward.umap`.
   - Apply mode:
     1. Destroys all prior actors tagged `Ashfall.PerimeterPatch` (idempotent re-runs).
     2. Discovers existing outer perimeter wall `StaticMesh` and material (`M_WardMasonry` / matching `MI_*`, falling back to `/Engine/BasicShapes/Cube` + `/Game/Ashfall/Materials/M_WardMasonry`).
     3. Snaps each patch to terrain via downward `SystemLibrary.line_trace_single` (`compute_mesh_patch_transform` embeds the base `25 cm` into the ground and compensates for any off-center mesh pivot).
     4. Spawns `StaticMeshActor`s in folder `Ashfall/PerimeterPatches` with `STATIC` mobility, `BlockAll` collision (`ECC_Camera` & `ECC_Pawn` blocked; attaches a matching `BoxComponent` collider if the visual mesh has no authored simple collision hulls), `CastShadow=True`, `CanAffectNavigation=True`, and tags `Ashfall.PerimeterPatch` + `Ashfall.District.<district>`.

---

## 5. Live `L_Ward.umap` Audit & Patch Counts (`modern5-walls`)

- Survey audit: `ASHFALL_WALL_SURVEY_ONLY=1 ue_pass.sh wall-fortify modern5-walls-audit` (`rc=0`, `0` errors)
- Apply pass: `ue_pass.sh wall-fortify modern5-walls` (`rc=0`, `0` errors, followed by `ue_pass.sh nav modern5-nav` `rc=0`)
- Result artifact: `runs/pass-modern5-walls-20261205T230349/result.json`

| Metric | Value (`L_Ward.umap`) |
| --- | --- |
| Total candidate segments scanned | `10,887` (`1,800`-actor ward / `8,448` non-wall segments) |
| `outer_perimeter` segments | `138` |
| `internal_expansion` segments (untouched) | `1,003` |
| `outer_berms_basin` segments (ignored) | `1,298` |
| Intentional gate / checkpoint / `NavLink` / road exclusions | `133` |
| Unintended outer gaps detected (`>= 180 cm`) | `19` (`Works`: `23` bays, `Freight`: `18` bays, `Growers`: `18` bays, `Karaveen`: `12` bays) |
| `Ashfall.PerimeterPatch` actors spawned | `71` modular masonry bays (`removed_prior_patches=0`, `saved=true`) |
| Selected wall mesh / materials | `/Game/Ashfall/Ported/Meshes/SM_d194d7d0f59015923b19fe783495f5ec_7425920038587779726` + `3` matching wall `MI_*` materials (`MI_126d1eb1e33fc3c2fa2f69b63bb1c17f_2100000`, `MI_fce277f8e3fe5a5d58f0f0fd4a38e03d_2100000`, `MI_6b8224d5171385db3a09f6f57ef48f1a_2100000`) |
