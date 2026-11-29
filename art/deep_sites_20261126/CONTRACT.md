# Signal in the Deep Sites — Shared Implementation Contract

**Branch:** `feature/signal-deep-sites`  
**Date:** 2026-11-26  
**Single Source of Truth** for all Carbon swarm workers (`core-systems`, `art-voice`, `content-data`, `scene-pass`, `qa-tests`).  
Do **not** diverge from the IDs, class names, public signatures, asset paths, or coordinates below.

---

## 1. Story Flags (`GameSession.Flags`)

All flags live in `AthenHill.DeepSitesMission`:

```csharp
public static class DeepSitesMission
{
    public const string Mission1Id = "deep:m1";
    public const string Mission2Id = "deep:m2";
    public const string Mission3Id = "deep:m3";
    public const string Mission4Id = "deep:m4";

    public const string FlagOssaPing     = "deep:ossa_ping";
    public const string FlagM1Accepted   = "deep:m1_accepted";
    public const string FlagM1Cleared    = "deep:m1_cleared";
    public const string FlagM1Log        = "deep:m1_log";
    public const string FlagM2Active     = "deep:m2_active";
    public const string FlagM2Found      = "deep:m2_found";
    public const string FlagM2Linked     = "deep:m2_linked";
    public const string FlagM3Active     = "deep:m3_active";
    public const string FlagM3Identified = "deep:m3_identified";
    public const string FlagM3Stabilised = "deep:m3_stabilised";
    public const string FlagM4Active     = "deep:m4_active";
    public const string FlagM4ShutterB   = "deep:m4_shutter_b";
    public const string FlagM4Coupler    = "deep:m4_coupler";
    public const string FlagM4TubeReady  = "deep:m4_tube_ready";
    public const string FlagM4FringeSeen = "deep:m4_fringe_visited";
    public const string FlagM4CoreTaken  = "deep:m4_core_taken";
    public const string FlagM4Returned   = "deep:m4_returned";
    public const string FlagM4OssaDone   = "deep:m4_ossa_done";
    public const string FlagM4BrannDone  = "deep:m4_brann_done";
    public const string FlagComplete     = "deep:complete";
    public const string FlagSideShutter  = "deep:side_shutter_open";

    public const string DiscoveryMaint09 = "signal:deep_maint_09";
    public const string CompanionModuleId = "companion_link_mk1";
    public const string RequiredOrderId  = "order_steady_hands";

    public static bool IsEligible(GameSession s);
    public static bool IsEligible(IQuestState s);
    public static IReadOnlyList<Mission> BuildMissions(GameSession s);
    public static void TickSession(GameSession s);
    public static bool CompleteRelayLog(GameSession s, bool encounterCleared);
    public static bool TryHandshakeMaint09(GameSession s, out string feedback);
    public static bool TryInstallPowerRegulator(GameSession s, out string feedback);
    public static bool TryRepairTubeNode(GameSession s, out string feedback);
    public static bool TryExtractFringeCore(GameSession s, bool threatsClear, out string feedback);
    public static void CheckDebriefCompletion(GameSession s);
}
```

---

## 2. Canonical Item, Recipe, Loot Table, Lattice & Dialogue IDs

### Items (`Data/CityCatalog.asset`)
- Key/Quest items (`excludeFromTrade: 1`, `sellOnly: 0`, `buyPrice: 0`, `sellPrice: 0`, `partsPrice: 0`, tag `key_item`):
  - `deep_relay_log` — **Relay 4-South Buffer Slate** (`weightKg: 0.2`, `maxStack: 1`, `rarity: 1`)
  - `deep_regulator_housing` — **Burnt Class-B Regulator Housing** (`weightKg: 0.8`, `maxStack: 1`, `rarity: 1`, `identifyBy: npc_brann`)
  - `deep_power_regulator` — **Industrial Power Regulator** (`weightKg: 1.2`, `maxStack: 1`, `rarity: 2`)
  - `deep_tube_coupler` — **Deep Tube Coupler** (`weightKg: 1.5`, `maxStack: 1`, `rarity: 2`)
  - `ashfall_fringe_datacore` — **Basin Telemetry Data Core** (`weightKg: 1.0`, `maxStack: 1`, `rarity: 2`)
- Deep-site & Ashfall Fringe Salvage:
  - `sintered_busbar` — **Sintered Busbar** (`weightKg: 0.9`, `rarity: 1`, `sellPrice: 14`, `partsPrice: 0`, `sellOnly: 0`, `maxStack: 30`, tags: `["salvage", "crafting_part", "deep_site"]`)
  - `quantum_seal_ring` — **Quantum Seal Ring** (`weightKg: 0.7`, `rarity: 2`, `sellPrice: 24`, `partsPrice: 0`, `sellOnly: 0`, `maxStack: 20`, tags: `["salvage", "crafting_part", "deep_site"]`)
  - `ashfall_alloy_ingot` — **Ashfall Furnace Alloy** (`weightKg: 2.4`, `rarity: 2`, `sellPrice: 32`, `partsPrice: 0`, `sellOnly: 0`, `maxStack: 15`, tags: `["salvage", "crafting_part", "ashfall_fringe", "process:press"]`)
  - `basin_thermal_coil` — **Basin Thermal Coil** (`weightKg: 1.1`, `rarity: 2`, `sellPrice: 28`, `partsPrice: 0`, `sellOnly: 0`, `maxStack: 20`, tags: `["salvage", "crafting_part", "ashfall_fringe"]`)
- New Crafted Upgrades:
  - `cell_fringe_stabilised` — **Fringe Coil Cell** (`weightKg: 0.5`, `rarity: 2`, `sellPrice: 120`, `maxStack: 4`, tags: `["weapon_mod", "made_weapon"]`)
  - `armour_fringe_baffle` — **Thermal Baffle Liner** (`weightKg: 0.9`, `rarity: 2`, `sellPrice: 140`, `maxStack: 4`, tags: `["armour_mod", "made_armour"]`)

### Recipes (`Data/Crafting/WardCrafting.asset`, station: `station_field_fabricator`)
- `recipe_deep_power_regulator` → `deep_power_regulator` ×1 (`RecipeGroup.Component`, `craftSeconds: 10`, `skill: robotics`, `craftXp: 30`, `skillUse: 1.0`, `requiredTools: ["tool:screwdriver"]`, `unlocks: [{type: identify, id: "npc_brann:deep_reg_id"}]`)
  - Inputs: `deep_regulator_housing` ×1, `sintered_busbar` ×2, `wound_coil` ×1, `micro_capacitor` ×2, `nanite_residue` ×3
- `recipe_process_ashfall_alloy` → `alloy_plate` ×4 (`RecipeGroup.Component`, `craftSeconds: 9`, `skill: engineering`, `craftXp: 25`, `skillUse: 0.8`, `requiredTools: ["tool:nanite_press"]`, `unlocks: [{type: acquireItem, id: "ashfall_alloy_ingot"}]`)
  - Inputs: `ashfall_alloy_ingot` ×1, `nanite_residue` ×2
- `recipe_fringe_coil_cell` → `cell_fringe_stabilised` ×1 (`RecipeGroup.WeaponMod`, `craftSeconds: 12`, `skill: electronics`, `craftXp: 45`, `skillUse: 1.2`, `requiredTools: ["tool:screwdriver"]`, `requirements: [{id: electronics, minimum: 15}]`, `unlocks: [{type: identify, id: "npc_brann:deep_debrief"}]`)
  - Inputs: `basin_thermal_coil` ×1, `sintered_busbar` ×2, `quantum_seal_ring` ×1, `charge_cell_core` ×1
  - Weapon modifier `mod_cell_fringe_stabilised` (slot `cell`, weapons `["scrap_pistol", "field_rifle"]`): `nanoMax +30%`, `nanoRegen +20%`, `nanoPerShot -10%`.
- `recipe_thermal_baffle_liner` → `armour_fringe_baffle` ×1 (`RecipeGroup.ArmourMod`, `craftSeconds: 14`, `skill: engineering`, `craftXp: 45`, `skillUse: 1.2`, `requiredTools: ["tool:screwdriver"]`, `requirements: [{id: engineering, minimum: 15}]`, `unlocks: [{type: identify, id: "npc_brann:deep_debrief"}]`)
  - Inputs: `ashfall_alloy_ingot` ×1, `basin_thermal_coil` ×1, `nanoweave_backing` ×1, `rivet_stock` ×2

### Loot Tables (`Data/Crafting/WardCrafting.asset`)
- `loot_deep_relay_cache`: `scrap_alloy` (2–3, 1.0), `micro_capacitor` (1–2, 1.0), `sintered_busbar` (1–1, 0.8, pity 1)
- `loot_deep_plant_vault`: `sintered_busbar` (2–3, 1.0, guaranteeUntilCollected: true), `quantum_seal_ring` (1–2, 0.85, pity 1), `micro_capacitor` (2–3, 1.0), `nanite_residue` (3–4, 1.0)
- `loot_deep_bay_b_seals`: `quantum_seal_ring` (2–2, 1.0, guaranteeUntilCollected: true), `sintered_busbar` (1–2, 1.0)
- `loot_ashfall_fringe_high`: `ashfall_alloy_ingot` (1–2, 1.0), `basin_thermal_coil` (1–2, 0.9, pity 1), `quantum_seal_ring` (1–1, 0.75), `ceramic_ballistic_plate` (1–1, 0.45), `nano_dormant_matrix` (1–1, 0.35)

### Lattice Module (`Resources/LatticeCatalog.asset` & `LatticeCatalog.cs`)
- Enum: `LatticeCapability.CompanionLink = 4`
- Module ID: `companion_link_mk1`
  - `label`: `"Companion Link Mk I"`
  - `description`: `"Low-bandwidth telemetry link for a single industrial maintenance chassis (follow, light caddy, basic fixture actuation)."`
  - `kind`: `0` (`Module`), `capability`: `4` (`CompanionLink`), `capacityCost`: `1`, `tier`: `1`, `priority`: `95`, `starter`: `0`, `requiredDiscovery`: `"signal:deep_maint_09"`

### QuestConditions Extension (`Scripts/QuestConditions.cs`)
- Add `completed:<orderId>` condition term to `IQuestState` (`bool CompletedOrder(string id) => false;`), `GameSession`, and `QuestConditions` (`Keys` + `Term` + `Problems`).

### Dialogue Nodes (`Data/npc_ossa.asset` & `Data/npc_brann.asset`)
- **Ossa (`npc_ossa.asset`):**
  - `deep_offer` (`requires: "completed:order_steady_hands, !flag:deep:m1_accepted"`)
  - `deep_offer_detail`
  - `deep_m1_reminder` (`requires: "flag:deep:m1_accepted, !flag:deep:m1_log"`)
  - `deep_m2_check` (`requires: "flag:deep:m1_log, !flag:deep:m4_returned"`)
  - `deep_debrief` (`requires: "flag:deep:m4_returned, !flag:deep:m4_ossa_done"`)
  - `deep_debrief_close`
  - Radio voice WAV: `Assets/AthenHill/Audio/ElevenLabs/OrderVoices/deep-ossa-ping.wav`
- **Brann (`npc_brann.asset`):**
  - `deep_reg_id` (`requires: "flag:deep:m3_active, carry:deep_regulator_housing, !flag:deep:m3_identified"`)
  - `deep_reg_remind` (`requires: "flag:deep:m3_identified, !flag:deep:m3_stabilised"`)
  - `deep_tube_advice` (`requires: "flag:deep:m3_stabilised, !flag:deep:m4_returned"`)
  - `deep_debrief` (`requires: "flag:deep:m4_returned, !flag:deep:m4_brann_done"`)
- Dialogue WAV paths: `Assets/AthenHill/Audio/ElevenLabs/NpcVoices/npc_ossa-<node>.wav` and `npc_brann-<node>.wav`.

---

## 3. Companion & Deep Sites Runtime Types (`namespace AthenHill`)

```csharp
// Scripts/Companion/CompanionModel.cs
public enum CompanionTier { Unlinked = 0, Degraded = 1, Stabilised = 2 }
public enum CompanionWorkKind { SideShutter, PowerNode, BayBShutter, TubeInterlock, FringeConsole }

[Serializable]
public sealed class CompanionState
{
    public bool unlocked;
    public int tier;
    public bool holding;
    public ItemStack[] caddy;
}

public sealed class CompanionModel
{
    public const int DegradedSlots = 6, StabilisedSlots = 8;
    public const float DegradedWeightKg = 12f, StabilisedWeightKg = 18f;

    public bool Unlocked { get; private set; }
    public CompanionTier Tier { get; private set; }
    public bool Holding { get; private set; }
    public StashModel Caddy { get; } // initialised to StabilisedSlots (8)
    public int ActiveSlotLimit => Tier >= CompanionTier.Stabilised ? StabilisedSlots : DegradedSlots;
    public float ActiveWeightLimitKg => Tier >= CompanionTier.Stabilised ? StabilisedWeightKg : DegradedWeightKg;

    public event Action Changed;
    public bool LinkOnline(LatticeModel device);
    public bool CanActuate(CompanionWorkKind kind);
    public float CaddyWeightKg(ShopModel pack);
    public bool TryStore(ShopModel pack, string itemId, int count, out string reason);
    public bool TryTake(ShopModel pack, string itemId, int count, out string reason);
    public void UnlockDegraded();
    public void UpgradeStabilised();
    public void SetHolding(bool hold);
    public CompanionState Capture();
    public void Restore(CompanionState state, Func<string, bool> knownItem);
}

// Scripts/Companion/CompanionAgent.cs
[RequireComponent(typeof(WorldInteractable))]
public sealed class CompanionAgent : MonoBehaviour
{
    public GameSession session;
    public Transform homeAlcove;
    public Light statusLight;
    public Renderer[] beaconRenderers;
    public static CompanionAgent Active { get; private set; }
    public bool Busy { get; }
    public void WarpBeside(Transform target);
    public void CommandWork(Transform target, float durationSeconds, Action onComplete);
    public void ToggleHold();
}

// Scripts/Companion/CompanionWorkPoint.cs
[RequireComponent(typeof(WorldInteractable))]
public sealed class CompanionWorkPoint : MonoBehaviour
{
    public CompanionWorkKind kind;
    public string displayName;
    public string completedFlag;
    public GameSession session;
    public Transform workSpot;
    public GameObject closedObject;
    public GameObject openObject;
    public GameObject revealObject;
    public float workSeconds = 2.2f;
}

// Scripts/Companion/QuantumTubeTransit.cs
[RequireComponent(typeof(WorldInteractable))]
public sealed class QuantumTubeTransit : MonoBehaviour
{
    public string nodeId; // "tube_09_deep" or "tube_fringe_04"
    public string displayName;
    public bool isOutboundToFringe;
    public Transform destinationPoint;
    public GameSession session;
    public BurnZone destinationBurnZone;
    public DroidEncounter[] destinationEncounters;
    public Light[] statusLights;
    public Renderer[] statusRenderers;
}

// Scripts/Berms/DeepSitesInteractable.cs
public enum DeepSiteAction { RelayConsole, PowerNode, CouplerLocker, FringeExtractionConsole }

[RequireComponent(typeof(WorldInteractable))]
public sealed class DeepSitesInteractable : MonoBehaviour
{
    public DeepSiteAction action;
    public string displayName;
    public string targetLabel;
    public GameSession session;
    public DroidEncounter[] guardEncounters;
    public GameObject inactiveVisual;
    public GameObject activeVisual;
    public static DeepSitesInteractable Find(DeepSiteAction action);
}
```

### `GameSession` & `WardSaveData` Additions
- `WardSaveData`: `public CompanionState companion;` (additive v4 field)
- `GameSession`:
  - `public CompanionModel Companion { get; }`
  - `public bool StashIsCompanion { get; }`
  - `public bool OpenCompanionCaddy();` (opens `CityState.Stash` bound to `Companion.Caddy` with companion weight/slot rules)
  - `public bool CompletedOrder(string id)` (implements `IQuestState.CompletedOrder`)

---

## 4. 3D Asset & Prefab Paths

### Rodin 2.5 GLBs (`art-voice` outputs → `scene-pass` consumes)
Directory: `unity/AthenHill/Assets/AthenHill/Art/DeepSites/`
- `maint_09_lod0.glb`, `maint_09_lod1.glb`
- `relay_mast_4s_lod0.glb`, `relay_mast_4s_lod1.glb`
- `power_node_09_lod0.glb`, `power_node_09_lod1.glb`
- `tube_node_deep_lod0.glb`, `tube_node_deep_lod1.glb`
- `fringe_console_lod0.glb`, `fringe_console_lod1.glb`
- `fringe_manifold_lod0.glb`, `fringe_manifold_lod1.glb`

### Prefabs (`scene-pass` creates in `Assets/AthenHill/Prefabs/DeepSites/`)
- `CompanionMaintenanceDroid.prefab`
- `RelayMast4S.prefab`
- `PowerNode09.prefab`
- `TubeNodeDeep.prefab`
- `FringeConsole.prefab`
- `FringeManifold.prefab`

---

## 5. Scene Layout, Coordinates, Cameras & Landmarks

Scene root: **`Outer Berms/Deep sites`**  
Review camera root: **`Deep sites review cameras`**

| Location | World Position `(X, Z)` | Ground Y | QA Landmark | Review Camera(s) |
|---|---|---|---|---|
| Relay Post 4-South | `(-190, -110)` | Raycast | `ds_relay` | `cam_ds_relay` |
| Sub-Processing Plant 09 | `(-520, 65)` | Raycast | `ds_plant_entry`, `ds_plant_alcove`, `ds_plant_tube` | `cam_ds_plant_entry`, `cam_ds_plant_alcove`, `cam_ds_plant_tube` |
| Ashfall Fringe Platform 04 | `(-950, -260)` | `25.0f` (authored elevated platform) | `ds_fringe_pad`, `ds_fringe_console` | `cam_ds_fringe_pad`, `cam_ds_fringe_console` |

All structures use weathered masonry/steel/concrete — **zero sandbags**.
