# Ashfall — Oasis Visual & Environmental Pass TODO (4 Dec 2026)

Dedicated session plan to transform **Ward** from a cold, dusty street with ~6 trees into the lush, aquifer-fed oasis described in [lore.md](../lore.md) (`"rare natural depression fed by deep aquifers"`, `"partially intact hydroponics complex"`, `"half-collapsed factories"` next to thriving street-food and water courts) using native **Unreal Engine 5.9** systems and free CC0 / Fab assets.

Companion docs: [TODO-04-12-26.md](TODO-04-12-26.md) (engine modernization) | [TODO-04-12-26-POLISH.md](TODO-04-12-26-POLISH.md) (gameplay/UI/material polish).

---

## 1. Native UE 5.9 Plugins & Free Assets to Use

### Built-In UE 5.9 Plugins (Already Installed — Enable in `Ashfall.uproject`)
- [ ] **`Water` + `WaterExtras` + `WaterAdvanced`** (`Engine/Plugins/Experimental/Water*`): native spline water channels (`WaterBodyRiver`), sunken cistern/fountain pools (`WaterBodyCustom`), water surface ripples, refraction, shoreline foam/wetness, and Lumen Reflections integration.
- [ ] **`PCG` + `PCGWaterInterop` + `PCGBiomeCore`** (`Engine/Plugins/PCG/`, `Engine/Plugins/Experimental/PCG*`): procedural rule-driven foliage & stone scatter (e.g., dense reeds/ferns/moss within `0.5–2.0 m` of water channels and planter curbs; hard exclusion along NavMesh/roads/doorways).
- [ ] **Nanite Foliage & Foliage Paint Tool** (`r.Nanite.ProjectEnabled=True` + VSM already active): dense instanced palms/shrubs/vines casting crisp dappled shadows across masonry and paving.
- [ ] **`Niagara`** (`Engine/Plugins/FX/Niagara/`): hydroponic mister plumes, cistern waterfall/outflow spray, sunlit dust/pollen motes under canopies.
- [ ] **Live Wind (`MPC_Ward.Wind`)**: `AAshfallDayCycle` and `UAshfallWeatherSubsystem` already write wind direction & strength every tick to `/Game/Ashfall/Materials/MPC_Ward` — connect `MPC_Ward.Wind` into `Content/Ashfall/Materials/M_WardFoliage` World Position Offset so all palms, crops, reeds, and hanging vines sway with storms and gusts automatically.

### Free, Commercial-Safe Asset Sources (Zero Meshy Required)
- **Poly Haven (`polyhaven.com`, 100% CC0, direct GLB/FBX):** Already used for `jacaranda_tree`, `shrub_sorrel_01`, and `wild_rooibos_bush`. Source additional palms, olive/fig/acacia trees, ferns, reeds, potted herbs, ivy, wet stone, and soil maps.
- **Fab.com (Epic Marketplace — Free Quixel Megascans & Epic Samples):** Photogrammetry date/fan palms, agave, desert grasses, hanging creepers/vines, wet travertine stone, moss decals, and Nanite-ready foliage packs (check **Electric Dreams**, **Megascans Trees**, and **Free Megascans Foliage** collections).
- **AmbientCG (`ambientcg.com`, 100% CC0):** Wet flagstones, moss-in-crevice paving, damp garden soil, and woven linen awning fabrics.
- **Blender (`~/.local/state/ward-programme/blender.sh`):** Sapling Tree Gen / Geometry Nodes for custom hanging wall vines, courtyard trellises, and terraced hydroponic beds fitted to Ward's exact ledges and pipes.

---

## 2. Pilot Milestone: Water Court First

Before painting the whole city, prove the look, mood, and frame-time cost on one compact showcase area:

- [ ] **Prototype the complete Oasis recipe inside the Water Court** (`L_Ward`, around `Lamps_of_the_Water_Court` / water tender plaza)
  - Add sunken stone water basins + narrow inflow runnels (`WaterBodyCustom` / `WaterBodyRiver`).
  - Place canopy palms/trees + layered ferns, reeds, potted planters, hanging wall creepers, and 2 overhead fabric shade sails.
  - Add shoreline wetness bands, caustics, trickle audio, and fine mister spray (`Niagara`).
  - Capture before/after frames at `13:00` and `20:30` and measure VRAM + FPS delta on RTX 3060 before rolling out district-wide.

---

## 3. District Rollout: Water, Foliage, Shade & Atmosphere

### 3.1 Visible & Audible Aquifer Water
- [ ] **Aquifer runnels & irrigation channels**
  - Carve/line shallow stone channels feeding from the cistern/Water Court through Growers' terraces, Core square, and market stalls (`WaterBodyRiver`).
- [ ] **Hydroponic troughs & courtyard pools**
  - Fill Growers' beds and courtyard troughs with real animated/reflective water (`WaterBodyCustom`) instead of dry geometry.
- [ ] **Shoreline wetness & caustics**
  - Add wetness darkening + lowered roughness in `M_WardPaving` / `M_WardMasonry` around water margins, fountain splash rims, and leaking pipes, plus subtle animated water caustics in sunlit pools.
- [ ] **Spatialized water & oasis ambiance audio**
  - Place trickle/flow/drip sound emitters along channels, cistern outflows, and hydroponic misters (`AudioVolume` / spatialized MetaSound or SoundWave layers), plus subtle courtyard birds/insects tucked into dense foliage pockets.

### 3.2 Four Vertical Layers of Oasis Greenery
- [ ] **Layer 1 — Tree Canopy (Shade & Dappled VSM Shadows)**
  - Expand beyond the current ~6 trees using date palms, fan palms, and broad-canopy oasis trees across Water Court, Growers, Residential Courtyards, and avenue pockets so moving VSM leaf shadows fall across walls and stone streets.
- [ ] **Layer 2 — Vertical Wall Vines & Balconies (Lore Storytelling)**
  - Drape trailing vines, ivy/creepers, and cable-climbing plants down half-collapsed corporate concrete, rusted pipes, aqueduct arches, and roof parapets so the city visually reads as living nature reclaiming a derelict corporate outpost.
- [ ] **Layer 3 — Mid-Story Hydroponics, Planters & Market Stalls**
  - Fill hydroponic racks, terracotta/scrap planters, and shop thresholds with lush edible crops, agave, ferns, broadleaf potted plants, and reeds (`PCG` + curated hero clusters).
- [ ] **Layer 4 — Ground-Crack Weeds, Grass Tufts & Damp Moss (`PCG`)**
  - Drive a `PCG` graph constrained to damp kerbstone joints, stair edges, and planter bases (and masked off roads, walk loops, and shop interiors) to break up sterile bare stone.

### 3.3 Shade Sails & Warm-Sun / Cool-Oasis Color Contrast
- [ ] **Overhead woven shade awnings & pergolas**
  - String catenary terracotta/ochre/faded-teal fabric awnings between buildings in Market Lane and Core square, letting sunlight filter selectively through gaps.
- [ ] **Fix the "cold & sandy" atmosphere (`AAshfallDayCycle` + `PostProcessVolume`)**
  - Warm up midday direct sunlight and golden sky bounce while shifting shaded canyon/canopy pockets cooler and slightly greener/teal with rich damp contrast.
  - Enable gentle volumetric god-rays (`ExponentialHeightFog` volumetric fog scattering) filtering through palm canopies and water mist around `07:30–10:00` and `16:30–18:30`, plus cool warm-lit lanterns (`Lamps_of_the_Water_Court`) reflecting in water channels at `20:30`.

---

## 4. Performance & Memory Budget Gate (RTX 3060 12 GB)

Must stay safely inside the `port8` hardware budget defined in [AGENTS.md](../AGENTS.md) (`DefaultEngine.ini` pool caps intact):

- [ ] **Shared foliage atlases:** Pack new leaf/frond/bark textures into **2–3 shared 2K/4K BC7 atlases** (~100–150 MiB total VRAM) rather than importing dozens of unique 4K texture sets per plant.
- [ ] **Nanite / HISM instancing & tight leaf geometry:** Avoid huge stacks of semi-transparent grass cards (`Masked` Nanite geometry or tight opaque foliage geo with WPO wind) so night `20:30` overdraw doesn't tank frame rate.
- [ ] **Qualification pass before committing milestone:**
  - Peak game VRAM remains **<= ~6 GiB** (`port8` baseline `5,128–5,132 MiB`).
  - `measure_slice` / `measure_world` frame times stay at or better than `port8` (`native100` `31.68–48.70 FPS`, `default` scaling `41.01–60.00 FPS`).
  - Existing packaged QA checks (`check_world`, `check_people`, `check_vehicles`, `check_slice_loop`) pass with zero blocked walkways or NavMesh/collider collisions from new planters/trees.
