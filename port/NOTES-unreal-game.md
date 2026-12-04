# Unreal game logic: notes, deviations and open issues

Area: `unreal/Ashfall/Source/Ashfall/{Game,World,UI,Tests}`. Written 1 December 2026.

**Status: written and checked against the UE 5.9.0 preview 2 headers in `UE_ROOT` and against the core area's headers as they stood on 1 December. Not compiled, not run.** Fix round 1 (same day) aligned it with the core, characters and importer notes. No editor, build or test run was started (machine rules).

## What is where

| Unity source | Unreal |
| --- | --- |
| `ItemSpec`, `ShopProfile`, `DialogueChoice/Node/Entry`, `NpcDefinition`, `CityCatalog` (slice parts) | `Game/AshfallGameTypes.h` (USTRUCTs, C# field names in PascalCase, bools with `b`) |
| JSON reading | `Game/AshfallJson.*` (tolerant readers), `Game/AshfallDataLoader.*` (catalog, NPCs, audio path rule) |
| `ShopModel` | `Game/AshfallShopModel.*` (`FAshfallShopModel`, plain C++) |
| `MerchantStock` (in MerchantPanel.cs) | `Game/AshfallMerchantStock.*` |
| `IQuestState`, `QuestConditions`, `DialogueFlow` | `Game/AshfallQuestConditions.*` |
| `GameSession` dialogue/trade flow, `DevBridgeCommands` dev.item/credits | `Game/AshfallSessionSubsystem.*` |
| `NpcAgent` | `Game/AshfallNpc.*` |
| `DayNightFrame`, `DayNightLightingProfile`, `ClockMath` | `World/AshfallDayNight.*` |
| `CityTimeOfDay` clock | `World/AshfallTimeSubsystem.*` |
| `CityTimeOfDay.Apply` (lighting) | `World/AshfallDayCycle.*` |
| `CityLightCircuit` | `World/AshfallLightCircuit.*` (`FAshfallLightCircuitMath` + component) |
| `Tokens.uss` | `UI/AshfallStyle.h` |
| `CityHud`, `MerchantPanel` (much reduced) | `UI/AshfallHudWidget`, `AshfallDialogueWidget`, `AshfallTradeWidget`, `AshfallPauseWidget`, `AshfallUiSubsystem` |
| Edit Mode tests | `Tests/*.cpp` (`Ashfall.Shop.*`, `Ashfall.Quest.*`, `Ashfall.DayNight.*`, `Ashfall.LightCircuit.*`, `Ashfall.Data.*`), fixtures in `Tests/Fixtures/` |

Runtime data: `Content/Ashfall/Data/Json/city_catalog.json`, every `npc_*.json` there, and `daynight_ward_dustbowl.json`.

## Deviations from the contract

1. **`UAshfallTimeSubsystem` derives from `UTickableWorldSubsystem`** (which is a `UWorldSubsystem`), so it can advance the clock. Beyond the contract API (including `GetTimeScale()`) it adds `ResetToAuthoredDefault()`, `GetProfile()`, `OnTimeChanged`. It exists only in Game and PIE worlds.
2. **`HandleQaCommand` return**: false = not mine; true = handled, with `OutError` empty on success (the core bridge already reads it that way). Errors are `"<code>: <message>"` with Unity's codes (`invalid_state`, `unknown_item`, `invalid_range`, `insufficient`, `overflow`).
3. **dev commands**: Unity has `dev.item.grant/remove {itemId, quantity 1-99}` and `dev.credits.grant/remove {amount 1-10000}`; all four are kept with those argument names. `dev.credits.set {amount 0-1000000}` is new (from the brief). Adjustments are refused during a conversation, as in Unity.
4. **`AppendQaSnapshot` merges** into the `session` and `interaction` objects the bridge has already written (creating them only when absent). It adds `session {state, modal, credits, purchases, sales, boughtFlask, soldScrap, notice, spoken, dataLoaded, quantities{id: n for every catalog item}}` and `interaction {npc, node, choices, shop, flags}`; `prompt` and `target` stay the bridge's (from the character). `state` uses Unity CityState names (Play, Dialogue, Shop, Paused).
5. **NPC facing**: the importer places NPCs with the facing rotation (Unity forward on actor +X) and the imported model faces Unreal +Y, so the constructor gives `Mesh` a -90 degree relative yaw and `VisualForwardYaw` defaults to 0. C++ never touches the `Mesh` component's scale or location (the importer sets scale; Mira's foot lift is in her clips). The mesh is a child of a scene root `Root`.
6. **NPC animations** default to `/Game/Ashfall/Ported/Characters/<CharacterId>/A_<CharacterId>_idle` and `_talk` when `IdleAnimation`/`TalkAnimation` are unset; characters.json gives Mira exactly those roles (idle 13.967 s, talk 3.967 s, in place). The importer sets `npc_id` and `character_id`, which match the UPROPERTY names `NpcId` and `CharacterId`.
7. **One more item id rule**: ids are `FName`, which compares case-insensitively; Unity's were case-sensitive strings. All catalog ids are lower case. Tags and condition keys stay case-sensitive as in C#.
8. **Day cycle**: the importer places one `AAshfallDayCycle` at the origin and no other sun, sky, sky light or fog. The time subsystem spawns one only when the level has none (tests and empty maps).

## Unity-to-Unreal factors (AAshfallDayCycle, category "Ashfall|Units"; first guesses)

| Property | First value | Meaning |
| --- | --- | --- |
| `SunLuxPerUnityUnit` | 6 | Sun lux per Unity key intensity; noon key 2.35 gives 14 lux. Assumes fixed exposure around a 10 lux sun. |
| `MoonLuxPerUnityUnit` | 0.6 | Same key at night (Unity's key light is the moon after dark): 0.5 gives 0.3 lux. |
| `SkyLightPeakIntensity` / `SkyLightMinIntensity` | 1 / 0.05 | Real-time-capture sky light intensity, scaled by ambient-sky luminance relative to the profile's brightest frame. Normalising avoids depending on the colour space of the exported colours. |
| `FogColorScale` | 1 | Height fog inscattering colour = frame fog colour × this. |
| `FogDensity` | 0.02 | The profile has no fog density (Unity's was static in RenderSettings). Constant. |
| `ExposureBiasScale` | 1 | Unbound post-process exposure compensation = Unity `postExposure` (EV) × this. 0 turns the drive off. |
| `SkyLuminanceScale` | 1 | SkyAtmosphere sky luminance factor = Unity `skyExposure` × this. |
| `WindDirection` / `WindStrength` | (-0.924, 0.383, 0) / 1 | MPC `Wind`; from the west-south-west (Unreal space). Unity had no wind vector, only a wind clock. |

Sun and moon share the key direction and colour; `sunVisibility` splits the key between them (sun × v, moon × (1 − v)). Both are atmosphere lights (index 0 and 1) and both cast shadows. Not applied: `fillColor/fillIntensity` (Unity's sky fill light; the sky light plays that role), `ambientEquator`, the sky gradient colours, cloud and ridge colours, `reflectionStrength` (Lumen reflections need no per-hour strength). They are evaluated and available in `GetCurrentFrame()` for the master materials or a later sky material.

MPC_Ward is written when `/Game/Ashfall/Materials/MPC_Ward` exists: `LampStrength` (the frame's), `NightAmount` (1 − sunVisibility), `TimeOfDay01` (hour / 24), `Wind`. Missing parameters are skipped.

## Light circuit

- Gathers every light component on actors tagged `circuit.practical` or `circuit.nightOnly` at `BeginPlay` (the component lives on the day-cycle actor) and records `Intensity`, visibility and `CastShadows` as authored.
- Each change of lamp strength: strength = lerp(MinStrength 0.04, 1, LampStrength); intensity = full × strength; night-only lamps hidden below 0.2; shadows off below 0.25 (as Unity). Restored at `EndPlay`.
- **Importer: circuit lights must be Movable** (no baked lighting), or `SetIntensity`/`SetCastShadows` are ignored.
- Dropped, deliberately: the per-viewer distance fade and shadow distance (Unity workarounds for the 32-light cap), the emissive material clones (master materials read `LampStrength` instead), and the light budget/pools.

## UI

- Built in C++ in `NativeOnInitialized` (no Widget Blueprints), default engine font. Real fonts for later: Sofia Sans Semi Condensed Regular/Medium/SemiBold and its tabular cut, `unity/AthenHill/Assets/AthenHill/UI/Fonts`.
- `UAshfallUiSubsystem` (a world subsystem, Game and PIE) creates the four widgets for the first local player, follows `OnModalChanged`, calls `AAshfallPlayerController::SetModalOpen`, then gives the open screen keyboard focus. It binds `OnNumberKeyPressed` (choices) and `OnCancelPressed` (pause in play, else close). A focused screen consumes Escape and 1-9 itself, so a press never acts twice.
- The HUD reads `AAshfallCharacter::GetInteractionPromptText()` each tick (hidden while a screen is open) and shows it after an `E` keycap. There is no session-side prompt any more.
- Pause uses `SetGamePaused`. Core sets `bTriggerWhenPaused` on Cancel, so Escape reaches the controller while paused even when the pause screen has lost focus; a focused screen consumes the key itself, so it never acts twice.
- List rebuilds are deferred to the widget's next tick so a button is never removed inside its own click.
- The dialogue panel is a fixed 1240 px lower third; the "at most 94 % of the window" rule and the compact arrangement are not done. The trade screen is a single centred window with Buy and Sell lists; no categories, search, detail pane, item art or Sell all keyboard path.

## Unity behaviour left out

- `CapacityFailure` (pack weight from CharacterModel) is supported by `FAshfallShopModel` but nothing sets it: the slice has no character model, so only stack caps limit purchases.
- Field orders, errands, primer, crafting, recipes, bench, magazines, home lease, item locks, provisions on the hotbar, Lattice discovery, journal and log: absent. Their condition terms evaluate as C#'s defaults (false / NotStarted). Choice actions `lease_home` and `fabricator` log a warning and follow `next`.
- `CityTimeReflections.Confidence`, `TerrainTimeLighting`, `WastelandAtmosphere` (Berms) and their tests: not ported (no Berms, Lumen reflections).
- Reduced Motion and the weather frame modifier: not ported; the clock always runs with reduced motion off.
- Voice mixer routing and the effects-volume setting: the NPC plays at `VoiceGain` 0.8 with linear attenuation 1.5–14 m.
- The optional footstep component was not written.
- Unity `Choose` adds the chosen line to the local log; there is no log.

## Tests

`Automation RunTests Ashfall` runs 36 tests; none needs a world or a GPU. Fixtures are read from `<project>/Source/Ashfall/Tests/Fixtures/` (so they run from an editor or `-nullrhi` commandlet run, not a packaged game): `city_catalog.json` (11 items from CityCatalog.asset), `npc_mira.json` (Mira, complete), `daynight_ward_dustbowl.json` (all 8 WardDustbowl frames; colours converted to linear with the sRGB curve, as the contract asks the exporter to do). Deliberate change from C#: frame blending returns the end values exactly at t = 0 and t = 1, so an authored key is reproduced exactly.

## Compile risks to look at first

- `UAshfallTimeSubsystem::OnWorldBeginPlay` spawning during world begin play.
- Lambdas capturing `this` stored in `UAshfallClickRelay::Callback` (UObject owned by the widget).
- Shadowing: locals avoid UWidget member names (`Slot`, `Padding`, `Content`), which UE builds treat as errors.
