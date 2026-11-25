# combat-hud: map of the current combat HUD and its data sources

Read-only map, 24 Nov 2026, worktree `ashfall-interface` (commit `bca667dff`).
`A/` = `unity/AthenHill/Assets/AthenHill/`. Line numbers are from the files as read today.

Files read in full: `A/Scripts/Combat/` CombatHud.cs (535), PlayerCombat.cs (871), CombatFeel.cs (214), CombatVerbs.cs (126),
WeaponBallistics.cs (86), WeaponFeel.cs (36), Health.cs (74), DroidThreat.cs (140), DroidWeakPoint.cs (58), DroidBounds.cs (45),
BermsCompassPoint.cs (24), BermsDangerAtmosphere.cs (398), WardenWaystation.cs (58), CameraImpulse.cs (249); tests
`A/Tests/Editor/` CombatFeelTests.cs (278), CombatVerbsTests.cs (161), HealthTests.cs (13). Read in full outside the scope
because the answers depend on them: BermsBallistics.cs, CombatFeelQa.cs, CombatFx.cs, FirstPersonViewModel.cs.
Read in part: FeralDroid.cs, CityHud.cs, HudPresentation.cs, FollowCamera.cs, GameSettings.cs, LatticeSensors.cs,
WeaponLoadout.cs, CityHUD.uxml/.uss, WorldMap.uss, Controls.inputactions, WardCrafting.asset.

## 0. Where the brief is wrong or incomplete

1. **There is no magazine, no reload and no reserve count.** The concept's "30 | 270", "MAG 30" and a reload are not in the
   game. Both weapons fire from one shared nano charge; the rifle additionally spends one pack round per shot (section 2).
2. **There is no fire-mode switch.** "AUTO" is a fixed property of the weapon id (`PlayerCombat.Automatic`, PlayerCombat.cs:129).
3. **There is no weapon-name element in the combat HUD.** The name only appears on hotbar slots 1 and 2 (`A/Scripts/HotbarView.cs:52-63`,
   out of scope) and in draw/holster notices (PlayerCombat.cs:383-384).
4. **"CombatHud" is not only combat.** It also owns the vitality and nano meters, the food/water row, the experience row,
   the salvage pickup toast, the scrap-heap search bar, the Lattice signal diagnostic line, the tracked-mission compass
   marker and the in-world mission guidance label. A Lattice rebuild that replaces "the combat HUD" replaces all of these.
5. **No single "in combat" flag exists.** There are six separate signals (section 3).
6. **The T key is hard-coded**, as the project guide already says: `Controls.inputactions` has no `CycleAmmo` action
   (PlayerCombat.cs:426 asks for one and falls back to `Keyboard.current.tKey`).
7. CombatHud's header comment still lists "the Outer Berms field-notes line" (CombatHud.cs:8); no such element is built, and
   the serialized `tutorial` field (CombatHud.cs:18) is never read in the class.

## 1. Every HUD element CombatHud builds or drives

CombatHud is a MonoBehaviour on the `City HUD` GameObject, on the same `UIDocument` as CityHud (CombatHud.cs:13-14; scene
`A/Scenes/AthenHill.unity:254476-254497`; added by `A/Editor/OuterBermsInstaller.cs:196-198`). The document is `A/UI/CityHUD.uxml`;
panel settings `A/UI/CityPanel.asset` scale with screen size against 1920x1080 (lines 21-29). Everything is built in `Start()`
(CombatHud.cs:78-154) and updated in one `LateUpdate()` (175-227). `play` means `session.State==CityState.Play` (186).
All HUD timers use `Time.unscaledTime`; PlayerCombat's gameplay timers use `Time.time`.

Parents: `root` = document root; `hud` = `#hud` (CityHUD.uxml:9). `Element(classes,parent)` makes a `VisualElement` with
`pickingMode=Ignore` (CombatHud.cs:169-174).

| Element | Built | Parent | Classes / name | Shown when | Updated | Positioned by |
|---|---|---|---|---|---|---|
| Vitality bar and value | UXML (CityHUD.uxml:13); found by class in C# (82-85) | `#identity #vitals` | `.vital-bar`, first `.vital-value` | always (panel fades with Adaptive HUD) | every frame: width % = `Health.Fraction`, text `ceil(Current) / round(max)` (179-180) | USS `.vital-bar` CityHUD.uss:19 |
| Nano bar and value | UXML (CityHUD.uxml:14) | same | `.nano-bar`, second `.vital-value`; `.overclocked` | always | every frame: width % = `Nano/Stats.nanoMax`, text `floor(Nano) / round(nanoMax)`, class `overclocked` while `combat.Overclocked` (181-183) | CityHUD.uss:20-22 |
| Food / water row | UXML (CityHUD.uxml:16) | `#vitals` | `#survival-row`, `#food-bar`, `#water-bar`, `#food-label`, `#water-label`; `.low`, `.empty` | `session.Survival.Enabled` | every frame (156-168) | CityHUD.uss:958-967 |
| Experience row | UXML (CityHUD.uxml:18) | `#vitals` | `#xp-row`, `#xp-bar`, `#xp-level`, `#xp-value`; `.xp-flash` | when a character exists | polled every frame, text rewritten only on change (343-364) | CityHUD.uss:878-885 |
| LEVEL UP badge | UXML (CityHUD.uxml:20) | `#identity` | `#level-up-badge`; adds `.level-up` to `#identity` | level >= 2 and unspent attribute or skill points (369) | on change (362-363) | CityHUD.uss:886-887 |
| Crosshair | C# (89-91): 4 ticks + dot | `hud` | `.crosshair`, `.crosshair-tick up/down/left/right`, `.crosshair-dot`; `.aiming` | `play && combat.Armed` (187) | class `aiming` = `combat.Aiming` | USS, fixed screen centre, 36 px (CityHUD.uss:514-525). It does not grow with the shot cone. |
| Hit marker | C# (92-93): 4 arms each holding a bar | `hud` | `.hit-marker`, `.hit-marker-arm ne/se/sw/nw`, `.hit-marker-bar`; `.critical`, `.kill` | `play && MarkersOn && markers.Visible(now)` (333-335) | event `combat.HitLanded` (142, 310-318) sets the kind; opacity and scale each frame from `HitMarkerState` | USS centre, 30 px (CityHUD.uss:526, 534-543). `.hit-marker-stroke` rules (527-530) are dead: nothing creates that class. |
| Hit tick sounds | AudioSource `feedbackAudio`, clips `hitTick/criticalTick/killTick` (28-32) | n/a | n/a | with the marker | `PlayTick` (319-329): kill always sounds, others dropped if closer than `tickSpacing` 0.05 s | 2D |
| Damage flash | C# (94), `SendToBack` | `root` | `.damage-flash` | opacity > 0 | `combat.Hurt` adds `amount/30` (144); exposed hit raises it to 0.85 (306); decays each frame (214-215) | full-screen 46 px border (CityHUD.uss:549) |
| Low-vitality edge | C# (96): three nested borders, `SendToBack` | `root` | `.low-vitality` > `.low-vitality-mid` > `.low-vitality-inner` | `play && Alive && Health.Fraction < lowVitalityThreshold (0.35)` | every frame via `VitalityWarning` (336-339); value exposed as `LowVitality` | full-screen borders 34/44/60 px (CityHUD.uss:546-548) |
| Damage direction ring | C# (146): pool of 4 zero-size pivots each holding an arc | `hud` | `.damage-dir` > `.damage-dir-arc` | alpha > 0 | `combat.HurtFrom` (147, 281-289): same attacker within 2 m refreshes, else the faintest is reused; alpha `max(old, .55+amount/40)`; fades 0.6/s (297) | pivot at screen centre, rotated by the signed flat angle camera-forward to attacker (298-300); arc sits 178 px above the pivot (CityHUD.uss:552, 560) |
| EXPOSED badge | C# with inline styles (112-128) | `hud` | `.exposed-hit-badge` (no USS rule; all inline) | `play` and within 1.6 s of `combat.ExposedHit` (57, 207-213, 303-307) | fades in the last 0.4 s | inline: left 50 %, top 38 %, width 260 |
| Aim hint | C# (101-103) | `#key-hints`, sent to back | `.hint .panel .aim-hint` ("RMB" key + "Aim · LMB Fire") | `play && Armed` (189) | static text | flows with the key-hint row |
| Verbs hint | C# (104-106) | `#key-hints` | same classes | `play && Armed` (190-200) | every frame: "C Dodge · V Shove · Q EMP (9s) · X Overcharge / X OVER (5s) / X Over (11s)" from `EmpCooldownRemaining`, `OverchargeActive`, `OverchargeRemaining`, `OverchargeCooldownRemaining` | key-hint row |
| Ammo hint | C# (107-110) | `#key-hints` | same classes | `play && Armed && ActiveWeaponUsesAmmo` (201-206), so rifle only | every frame: `FormatAmmoHud` (59-60): "T Ammo · AP (18)" or "T Ammo · STD (0 · fallback)" | key-hint row |
| Enemy health bar | C# on first sight of each droid (476-482) | `hud` | `.enemy-bar` > `.enemy-bar-fill`, `.enemy-bar-name` label, `.lattice-threat` label; `.tier-easy/.tier-normal/.tier-danger` (class only, no USS rule) | see section 4 | every frame for visible bars (497-518) | `RuntimePanelUtils.CameraTransformWorldToPanel(root.panel, d.BarAnchor, worldCamera)`, left = x-56, top = y-14 (502-503); USS CityHUD.uss:565-567 |
| Threat text on the bar | C# (480) | the bar | `.lattice-threat` (styled in `A/Resources/WorldMap/WorldMap.uss:119-132`) | only with `session.Device.Has(LatticeCapability.ThreatAnalysis)` (512-518) | "LOW THREAT / MODERATE THREAT / HIGH THREAT" (522) | absolute, above the name |
| Compass site markers | C# on first sight of each `BermsCompassPoint` (238-243) | `#compass-track` | `.compass-poi` + kind class `site/waystation/gate`; `.cleared` | `play && combat.InBerms`, `p.Shown`, 6 m < dist < `p.maxDistance`, bearing within 92 degrees (246) | every frame (228-252) | `style.translate` x = `width*.5 + delta*(width/190) - 5` (250) |
| Compass label | C# (150) | `#compass` | `#compass-poi-label`, `.compass-poi-label`; `.tracked` | a site within 7 degrees of centre, or the tracked target within 10 degrees or 6 m (234, 270, 275) | "NAME · 123 m" (+ " · cleared") (277-278) | CityHUD.uss:558 (under the compass) |
| Tracked mission compass marker | C# (152) | `#compass-track` | `#compass-tracked`, `.compass-tracked .diamond`; `.edge-left/.edge-right` | `play` and `session.Journal.Tracked.target` set, **inside and outside the Berms** (254-273) | every frame; clamps at +/-88 degrees | translate like the POIs (268); CityHUD.uss:741-744 |
| Mission guidance label | C# (131) | `hud` | `.checkpoint-guidance`; `.guidance--edge` | `play` and a tracked target; hidden when the tracked droid's own bar is showing (407-446) | every frame: "LABEL · 42 m"; on screen within `guidanceRange` 60 m it sits over the target; off screen within `edgeGuidanceRange` 400 m it is pinned to the edge with an arrow glyph | on-screen: `CameraTransformWorldToPanel`, then `AvoidNametags` (461-473) and `AvoidMinimap` (447-457); edge: computed from viewport direction (434-441) |
| Salvage / experience toast | C# (133-137) | `hud` | `.panel .loot-toast`, `.loot-toast-heading`, `.loot-toast-lines`, `.loot-toast-line` + `.rarity-*`, `.loot-toast-muted/-warning/-schematic` | for `toastSeconds` 4.5 s after `crafting.Collected` or `combat.ExperienceAwarded` | one shared card: a new event clears the lines (374, 398) | CityHUD.uss:606-612 right 20 px; `top` is rewritten to `#top-actions` bottom + 8 on geometry change (136-137) |
| Search progress | C# (138-140) | `hud` | `.panel .search-progress`, `-label`, `-track`, `-fill` | `play && SalvageNode.Searching` (217-219) | every frame | CityHUD.uss:614-617 |
| Lattice signal diagnostic | C# (129-130) | `hud` | `#lattice-signal-diagnostic`, `.terminal-mono` | `play && !PhotoMode.Active && session.Map.Sensors.Diagnostic(now) != null` (222-224) | every frame | WorldMap.uss:104-117 |

Things in the same frame that are **not** CombatHud's: compass ticks and N/E/S/W letters (CityHud.cs:160-165, 655-669),
hotbar slots 1-2 and the weapon-selected highlight (HotbarView.cs:48), nametags, minimap, the notice/log lines that
`session.Notify` produces.

### Enemy bar tint (set inline, so USS cannot override it)

`Tint()` (CombatHud.cs:524-532) writes `fill.style.backgroundColor`, `fill.style.borderTopColor` and `name.style.color`
from the constants at CombatHud.cs:75-77: Easy grey `(.56,.56,.53)`, Normal green `(.36,.72,.42)`, Danger red
`(.86,.25,.2)`. The tier is recomputed every 0.75 s (`TierRefreshSeconds`, 71, 484-495) and at once when
`combat.StatsChanged` fires (153). `TierShown(d)` is the public read (523).

### Hit marker state (pure, tested)

`HitMarkerState` (CombatFeel.cs:43-88): durations hit 0.14 s, critical 0.22 s, kill 0.38 s; kill outranks critical outranks
hit; a lesser hit during a greater marker only extends it; last 35 % fades; criticals and kills open at scale 1.35 and settle
in 0.1 s. "Critical" = weapon critical roll **or** weak-point hit (PlayerCombat.cs:724).

## 2. How ammunition really works

### One shared nano charge

- `PlayerCombat.Nano` (PlayerCombat.cs:72) is a single float on the player, not per weapon. It is clamped to the bound
  weapon's `Stats.nanoMax` whenever the loadout changes (318).
- Every shot of either weapon costs `Stats.nanoPerShot` (617, 645). Below that, the trigger clicks, a notice says
  "Nano charge depleted. Hold fire to let it refill." at most every 3 s, and the fire interval still elapses (617-624).
- It refills at `Stats.nanoRegen` per second once `nanoRegenDelay` (0.6 s, serialized, 30-31) has passed since
  `LastShotTime` (401). While `Overclocked` it refills at `nanoRegen*(1+OverclockBonus)` with no delay (400).
  `Recharge()` (79-88) is what nano cells call.
- The same pool pays for: dodge 12 when armed in the Berms (435-442), EMP 30, Overcharge 25 (CombatVerbs.cs:16, 27, 35),
  Field Scan 12 and Nano Repair 22 (PlayerCombat.cs:181). These also stamp `LastShotTime`, which pauses the refill (517).
  Program costs are scaled by the `nanoCostReduction` stat, cooldowns by `latticeCpuSpeed` (512-513).
- Restored to full on respawn and on `GivePistol`/`RestorePistol` (331, 351, 860).

Catalog values (`A/Data/Crafting/WardCrafting.asset:21-43, 100-122`), before mods and character:

| | Scrap Pistol | Field Rifle |
|---|---|---|
| nanoMax / nanoPerShot / nanoRegen | 100 / 9 / 30 | 100 / 8 / 30 |
| shots from a full charge | 11 | 12 |
| fireInterval | 0.28 s (semi) | 0.18 s (automatic) |
| damage / range / spread | 34 / 30 m / 4 deg | 27 / 95 m / 1.8 deg |
| durability | 100 | 100 |

### Rifle rounds (pack items), in addition to nano

- `RifleAmmoKind { Standard, AP, EMP }` (BermsBallistics.cs:8-13); item ids `ammo_rifle_standard`, `ammo_rifle_ap`,
  `ammo_rifle_emp` (44-46); they are ordinary pack stacks (`A/Data/CityCatalog.asset:1678-1710`), craftable.
- `ActiveWeaponUsesAmmo` (PlayerCombat.cs:172) is true for a weapon id containing "rifle" and not "pistol"/"nano"
  (BermsBallistics.cs:98-104). The pistol never uses rounds.
- Count = `session.Shop.Quantity(itemId)` (PlayerCombat.cs:177). `ActiveAmmo`, `ActiveAmmoCount`, `AmmoCount(kind)`
  are public (171-177).
- Each rifle shot: resolve the selected kind; if it is out, use the first stocked kind; if none is stocked, **the rifle
  still fires as Standard and consumes nothing** (PlayerCombat.cs:626-643; BermsBallistics.cs:179-202). One round is taken
  with `Shop.TryApply(-1)` (635). If the fallback changed the kind, `ActiveAmmo` changes and `AmmoChanged` fires (638).
- Effects per consumed round (BermsBallistics.cs:56-64): AP damage x1.05 and +10 armour penetration; EMP damage x0.9,
  +2 penetration and a 0.75 s stun with a 35 % armour strip for 5 s.
- **T** cycles kind while armed with the rifle (PlayerCombat.cs:426, 254-268): it skips unstocked kinds when anything is
  stocked, otherwise walks all three; it posts a notice. `SelectAmmo(kind)` sets one directly (269-275).
  `ActiveAmmo` is not saved by anything in the scope files (not checked in SaveGame).
- T is also "track" in the journal (`A/Scripts/Journal/JournalPanel.cs:51`) and "centre on tracked" on the map
  (`A/Scripts/Map/WorldMapPanel.cs:194`); those run in other states, so they do not collide today.

### Fire modes, reload, condition

- Automatic = weapon id in `automaticWeaponIds` (default `weapon_field_rifle`; PlayerCombat.cs:43, 129). Fire runs on
  `FirePressed`, or `FireHeld` when automatic (430). No burst or selector.
- No reload exists. `WeaponStats.reloadTime`, `heatGeneration`, `cooling`, `projectileVelocity` are catalog numbers
  (WeaponLoadout.cs:11) that no runtime script reads (searched `A/Scripts`).
- Rapid-fire heat is a different thing: `PlayerCombat.Heat` 0 to 1.5 widens the next shot's cone by `1+heat` and halves
  every 0.35 s (WeaponFeel.cs:13-21; PlayerCombat.cs:186, 656-657).
- Condition: `Loadout.Durability / MaxDurability`, `Jammed`; a worn weapon can misfire, a jammed one will not fire
  (PlayerCombat.cs:599-616; WeaponLoadout.cs:72-112).
- Weapons draw only in the Berms (`InBerms`, x < `cityEdgeX` -58.3; PlayerCombat.cs:34, 89, 362, 403), only after the
  primer (`hasPistol`, 360), only with a carry mount (364) and not while on the bench (367).

### Numbers a weapon readout can truthfully show

| Readout | Source | Note |
|---|---|---|
| Charge now / max | `combat.Nano`, `combat.Stats.nanoMax` | shared by both weapons and the nano verbs |
| Shots left in the charge | `floor(Nano / Stats.nanoPerShot)` | derived; no property exists |
| Shots per full charge | `floor(Stats.nanoMax / Stats.nanoPerShot)` | the test at CombatFeelTests.cs:230 computes it this way |
| Refill state | `Time.time - LastShotTime > nanoRegenDelay`, `Stats.nanoRegen`, `Overclocked`, `OverclockUntil`, `OverclockBonus` | |
| Rifle round kind and count | `ActiveAmmo`, `ActiveAmmoCount`, `AmmoCount(kind)`, `BermsBallistics.ShortLabel/DisplayName` | 0 means "standard fallback", not "cannot fire" |
| Fire mode | `combat.Automatic` | fixed per weapon |
| Weapon name | `combat.Loadout.WeaponName` ("Scrap Pistol", "Field Rifle"), `Loadout.WeaponId`, `ActiveSlot`, `RifleActive` | `Loadout` is null before CraftingSession binds it (200-206) |
| Condition | `Loadout.HasCondition`, `Durability`, `MaxDurability`, `Jammed` | |
| Effective stats | `combat.Stats` (damage, fireInterval, range, spread, accuracy, criticalChance, armourPenetration ...), `EffectiveArmourPenetration` (178) | already includes mods and character |
| Range bands | `WeaponBallistics.EffectiveRange(range)` (full damage to 60 %), falloff to 35 % at range (WeaponBallistics.cs:15-17, 37-46) | |
| Heat | `combat.Heat`, `LastHeatScale`, `LastCone` | |
| Verb timers | `EmpCooldownRemaining`, `OverchargeActive`, `OverchargeRemaining`, `OverchargeCooldownRemaining`, `ShoveCooldownRemaining` (159-163); dodge cooldown lives on PlayerMotor | |
| Program readiness text | `combat.LatticeProgramStatus(id)` (520-538) | returns sentences such as "Ready." or "Cooling down · 4 s." |

## 3. What "in combat" means in code

There is no `InCombat` property. These are the signals and who reads them.

| Signal | Definition | Computed at | Read by |
|---|---|---|---|
| HUD combat hold | `(Armed || OverchargeActive) || now - lastHurt < hurtHoldSeconds (6 s)` | `A/Scripts/CityHud.cs:587`; `lastHurt` is set when the **displayed integer vitality drops** (CityHud.cs:570-574), not from a damage event | `AdaptiveHudModel` keeps every adaptive panel up (`A/Scripts/HudPresentation.cs`, `Target`/`Step`) |
| Weapon drawn | `PlayerCombat.Armed` (PlayerCombat.cs:70) | set in `ToggleDraw` (356-385), cleared on leaving the Berms (403), on death (850), on slot switch (289), by the bench (396) | crosshair and hints (CombatHud.cs:187-203), hotbar highlight (HotbarView.cs:48), view models (FirstPersonViewModel.cs:102), `LatticeProgramStatus` |
| Aiming | `Aiming = play && Armed && input.Held("Aim")` (407) | PlayerCombat.Update | crosshair class, `follow.aimMode` (408), move speed (409), cone (654) |
| Droid turned on the player | `FeralDroid.Engaged => Hostile` = state in Alert, Chase, Windup, Recover, Stagger, Firing, LungeTell, Lunge (`A/Scripts/Combat/FeralDroid.cs:241, 353`) | per droid | `LatticeTerminalLogic.AnyDroidEngaged()` blocks terminal use, fast travel and saving there (`A/Scripts/Combat/LatticeTerminal.cs:35-49`; `A/Scripts/GameSession.cs:535, 555`); pack calls (`DroidEncounter.cs:73, 114`); `LatticeSensors.ObserveEncounter` (`A/Scripts/Map/LatticeSensors.cs:63`); `BermsActivities.cs:128, 310`; `BurnClaim.cs:41`; `FieldOrders.cs:231` |
| Bar "engaged" | `Health.Alive && (Current < max || State != Idle && State != Returning)` | CombatHud.cs:498 | enemy bar visibility only. Wider than `Engaged`: a damaged idle droid shows a bar. |
| Hurt recently | `Health.LastDamageTime` (Health.cs:19, 49) | Health.Damage | passive regen delay (Health.cs:36); droid self-repair (FeralDroid.cs:438). Events `combat.Hurt`, `HurtFrom`, `ExposedHit` (PlayerCombat.cs:845-846) drive the flash, direction ring, shake and wake the minimap (`A/Scripts/Map/MinimapView.cs:48-51`) |
| Ambient danger | `BermsDangerAtmosphere.CurrentThreat` 0..1 = depth into the Berms x0.45 + droid proximity x0.55 + 0.2 in a tier-3 zone (BermsDangerAtmosphere.cs:100-115, 304-340), sampled every 0.35 s; `ActiveZoneId` | BermsDangerAtmosphere | only itself (ash wisps, crackles, zone warnings). Nothing on the HUD reads it. |
| Location | `combat.InBerms` (PlayerCombat.cs:89); `BermsBallistics.ThreatBandForX` 0-3 (BermsBallistics.cs:85-91) | | compass POIs (CombatHud.cs:231), draw rule, dodge cost |

Quirk to know before reusing the HUD hold: hunger and thirst lower vitality through `Health.Drain` (Health.cs:56-62) with
no damage event, but the integer the HUD compares still drops, so starvation counts as "hurt" for the Adaptive hold.

## 4. Enemy data the HUD can get

### How the HUD finds enemies

- `FeralDroid.Active` (static list, `A/Scripts/Combat/FeralDroid.cs:229`) is the registry. CombatHud walks it each frame,
  creates a bar the first time it sees a droid and removes the bar when the droid is destroyed or disabled (CombatHud.cs:476-482, 489, 520).
- `Health.Targets` (static list of every enabled `Health` with `aimTarget`; Health.cs:24-27) includes range plates as well;
  aim assist, CombatFx and BermsDangerAtmosphere use it.
- A bar shows when `play`, the droid is bar-"engaged" (section 3), `BarAnchor` projects inside the viewport in front of
  the camera, and it is within `enemyBarDistance` 32 m of the player (CombatHud.cs:497-500). No line-of-sight test.
- There is **no "looked-at target" concept** in these files. Nothing raycasts for what the crosshair is over outside
  `Fire()`. Aim assist picks a target only at the moment of a shot (PlayerCombat.cs:810-824).

### Per droid

| Datum | Where | Shown today |
|---|---|---|
| Name | `FeralDroid.displayName` (FeralDroid.cs:28) | bar name; " · EMP" appended while `EmpDisrupted` (CombatHud.cs:508) |
| Kind | `FeralDroid.kind`: `DroidKind { Walker, Hover, Wheeled }` (8, 27) | no |
| Organic (hounds) | `FeralDroid.organic` (38) | no; Field Scan skips organics (PlayerCombat.cs:572) |
| Attack mode | `attackMode`: `DroidAttack { Melee, Ranged }`, `Ranged` (127, 257) | no |
| Health | `d.Health.Current / max / Fraction / Alive` | bar fill |
| State | `d.State`: `DroidState { Idle, Alert, Chase, Windup, Recover, Stagger, Returning, Dead, Firing, LungeTell, Lunge }` (11, 227); `Engaged`; `Slamming`; `FarIdle` | only through bar visibility |
| Level, XP value, flat armour | `DroidThreat.level`, `.experience`, `.armour` (DroidThreat.cs:65-69) on the same GameObject; `FeralDroid.armour`, `armourMinFraction`, `EffectiveArmour` (60-61, 250) | no numbers shown |
| Tier | `DroidThreat.Tier(droid, combat)` -> `ThreatTier { Easy, Normal, Danger }` (DroidThreat.cs:5, 79). It is **relative to the player**: equipped weapon's effective stats, character level, armour (rule at 87-134). | bar tint always; text only with ThreatAnalysis |
| Full estimate | `DroidThreat.Estimate(droid, combat)` -> `ThreatEstimate` with engagementRange, damagePerHit, hitChance, shotsToKill, playerTimeToKill, droidDamagePerSecond, droidTimeToDown, ratio, levelFactor, threat (DroidThreat.cs:7-13, 81-85) | no |
| Weak point | `DroidWeakPoint` on the droid: `Centre` (world), `WorldRadius`, `label` ("optic"), `damageMultiplier` (x1.5, x1.25 from level 3), `Hits` (DroidWeakPoint.cs:14-43) | not drawn. `CombatFeelQa.WeakPointZones()` already exports centre and radius (CombatFeelQa.cs:66-78). |
| EMP state | `EmpDisrupted`, `ActiveArmourStrip` (248-249) | name suffix |
| Bar anchor | `BarAnchor` = head bone + 0.3 m, else measured top + 0.25 m; `BarHeight` (232-235) | bar and guidance position |
| Events | `Alerted`, `Killed` (254-256); `Health.Damaged`, `Health.Died` | CombatFx, encounters |

What the player has "legitimately discovered": `session.Device.Has(LatticeCapability.ThreatAnalysis)` gates the threat text
(CombatHud.cs:512); `LatticeCapability { None, Minimap, ThreatAnalysis, LegacySignal }` (`A/Scripts/LatticeCatalog.cs:6`).
Field Scan records `device.Discover("scan:<kind>")` per droid kind in sensor range (PlayerCombat.cs:566-591). Minimap droid
contacts need Minimap tier 2 and carry the same tier (`LatticeSensors.Sample`, LatticeSensors.cs:85-93).
`DroidBounds` is edit-time tooling only (DroidBounds.cs:7-10); the HUD does not use it.

### Places

- `BermsCompassPoint.All` (BermsCompassPoint.cs:18): `displayName`, `kind { Site, Waystation, Gate }`, `maxDistance` (650),
  `Shown` (a waystation only once found), `Cleared` (its encounter is cleared). Also created at runtime for the dropped pack
  (`A/Scripts/PackDrop.cs:97`) and read by the world map (`A/Scripts/Map/WorldMap.cs:92-125`).
- `WardenWaystation` (WardenWaystation.cs): `Found` = story flag `waystation:<id>` or its terminal unlocked (22-23); found
  by walking within `discoverRadius` 10 m (39-43) with a notice; `NearestFound` picks the respawn point (46-56), used at
  PlayerCombat.cs:852 and WorldMap.cs:183. The flag is save data.

## 5. Experience, toasts and level-up

Flow for a kill:

1. `Fire()` lands a killing shot -> `AwardKill(target)` (PlayerCombat.cs:727, 731-748). Only droids killed by the
   player's own shot count (shove, EMP round stun and hazards do not go through here).
2. Tier at the moment of the kill -> `DroidThreat.AwardFor(experience, tier)`: Easy 0, Normal 1x, Danger 1.75x rounded
   (DroidThreat.cs:137-138). Default 10 if the droid has no `DroidThreat` (70).
3. `Character.GrantExperience(amount)` (`A/Scripts/CharacterModel.cs:411-417`): 100 XP per level
   (`A/Scripts/CharacterCatalog.cs:103`), each level gives 2 attribute and 10 skill points (102); `Experience` is the
   remainder within the level.
4. `ExperienceAwarded(amount, tier, levelled)` fires even with 0 (PlayerCombat.cs:153, 747). Counters: `Kills`,
   `ExperienceEarned`, `LastKillTier` (96-98).

Presentation (all in CombatHud):

- Toast (371-386): heading "EXPERIENCE"; "+12 XP · Droid name" in `rarity-uncommon` green, or `rarity-rare` amber for a
  Danger kill; "Easy target · no XP · name" muted for 0. Second line: on a level-up "Level N · 2 attribute, 10 skill
  points" plus `session.Notify("Level N reached. Spend your new points in the character sheet.", "Ward")`; otherwise
  "Level N · x / 100 XP". The droid's name comes from `lastKilledName`, captured in `OnHitLanded` (312), which relies on
  `HitLanded` firing before `ExperienceAwarded` (PlayerCombat.cs:726-727).
- Experience row (343-364): polls the character; a rise in `Level` starts a 1.6 s flash (`levelFlashSeconds`), four pulses
  a second, or one steady highlight under Reduced Motion.
- LEVEL UP badge: stays until the points are spent (369); it also hides the district subtitle (CityHUD.uss:887).
- XP from other sources (crafting: `A/Scripts/Crafting/CraftingModel.cs:182`; QA: `PlaytestUiQa.cs:27`) moves the row, the
  flash and the badge because they poll, but produces **no** experience toast and no "Level N reached" notice: those are
  only on the kill path.
- There is no level-up sound in these files.

## 6. Camera shake, feel effects and Reduced Motion

Reduced Motion is `session.reducedMotion` (`A/Scripts/GameSession.cs:45`, toggled at 792, Settings › Sound,
`A/Scripts/SettingsPanel.cs:54`). Camera shake percent and the hit-marker switch are `GameSettings.Controls.cameraShake`
(0-100) and `.hitMarkers` (`A/Scripts/GameSettings.cs:19-31`; rows `camera-shake`, `hit-markers` at SettingsPanel.cs:72-73).

| Effect | Where | Trigger | Under Reduced Motion |
|---|---|---|---|
| Camera shake (trauma) | CameraImpulse.cs. Trauma 0..1, shake = trauma squared (CombatFeel.cs:92-100); rotation up to 2.2/1.6/2.4 degrees and 3 cm, Perlin at 17 Hz (22-25, 213-233). Applied only between `beginCameraRendering` and `endCameraRendering`, so raycasts and HUD projection see the steady camera (6-9, 213-245). | shot 0.2 (auto 0.11) x recoil and side-kick scale (143-149); hurt 0.22 + 1.1 x share of max vitality (151-155); dodge 0.14, shove 0.28, EMP 0.42, overcharge 0.22 (37, 157-166); droid wreck within 14 m via `CombatFx` -> `AddAt` (`A/Scripts/Combat/CombatFx.cs:83`) | **off**: `Suppressed` (50) and `Amplitude` returns 0 (CombatFeel.cs:128). Also off at slider 0, while `CinematicCamera.UnderControl`, and outside `CityState.Play` (220) |
| Verb audio cue | CameraImpulse.cs:168-204 (authored clip or a synthesized one) | same verb events | still plays |
| Recoil kick (real camera pitch/yaw) | `FollowCamera.ApplyShotKick` (`A/Scripts/FollowCamera.cs:47-65`) from `Fire()` (PlayerCombat.cs:679-683), shove (461), EMP (486) | every shot / verb | **not reduced**: it is gameplay recoil. No check in FollowCamera or at those call sites. |
| Hit punch on ranged damage | PlayerCombat.cs:839-844: exposed 4.2 degrees, armoured 1.4 degrees (BermsBallistics.cs:28-33) | ranged bolt hits | **off** |
| Death kick fallback | CombatFx.cs:84 (only when no CameraImpulse is bound) | nearby kill | off |
| Sprint / dodge FOV kick | FollowCamera.cs:124-128, 162-172 | sprint, dodge | off |
| Hit marker | CombatFeel.cs:80-85 | hit | no pop scale; still shows and fades |
| Low-vitality edge | CombatFeel.cs:198-212 | vitality < 35 % | steady at 0.8 x intensity instead of pulsing 0.6-1.0 at 1.1 Hz |
| Damage flash | CombatHud.cs:214-215 | hurt | peak opacity 0.5 instead of 0.85, decays at 3/s instead of 1.6/s |
| XP flash | CombatHud.cs:361 | level-up | steady highlight for 1.6 s instead of blinking |
| Damage direction ring | CombatHud.cs:290-302 | `HurtFrom` | unchanged (fade only) |
| EXPOSED badge | CombatHud.cs:207-213 | exposed hit | unchanged |
| First-person view model | FirstPersonViewModel.cs:119-161; `ViewModelMotion` (CombatFeel.cs:135-194) | look, walk, strafe, verbs | look sway, walk bob, strafe roll and verb poses off (a 4 mm static lift remains during Overcharge); idle handling sway x0.3; the view-model recoil still plays |
| Third-person weapon sway | `A/Scripts/Combat/PlayerWeaponPose.cs:159-161` | idle | x0.3 |
| Combat FX bursts | `FxBurst.Play(position, size, reducedMotion)` (`A/Scripts/Combat/FxBurst.cs:41-50`) | hit, critical, death | optional systems (embers, debris) skipped |
| Berms danger atmosphere | BermsDangerAtmosphere.cs | threat level | ash rate x0.25 capped at 3/s (121-128); no arc sparks (364); crackle volume x0.65 (390) |
| Droid presentation | FeralDroid.cs:588, 662-691, 839-942; DroidBolt.cs:134-144 | | fewer particles, no glow flicker, halved lunge pose |
| Adaptive HUD fades | HudPresentation.cs (`AdaptiveHudModel.Step`) | | cut, no fade |

Other feel facts: critical flash where a critical lands (CombatFx.cs:44-49, no light); at most `maxFxLights` 2 FX lights
(CombatFx.cs:24-26); weak-point hits stagger droids sooner (PlayerCombat.cs:718; CombatFeelTests.cs:160-169).
`HitMarkers` off also silences the ticks (CombatHud.cs:309-313). Low-vitality opacity and marker timing run on unscaled time.

## 7. Events and public API the HUD depends on

PlayerCombat events (PlayerCombat.cs:133-157, 322) and today's subscribers:

| Event | Payload | Subscribers |
|---|---|---|
| `HitLanded` | `CombatHit { target, point, dealt, critical, weakPoint, killed, zone }` (866-870) | CombatHud (marker), CombatFx (critical flash) |
| `TargetHit` | `(Health, killed)` | none found |
| `ExperienceAwarded` | `(amount, tier, levelled)` | CombatHud |
| `Hurt` | `amount` | CombatHud (flash), CameraImpulse, MinimapView, BurnZone |
| `HurtFrom` | `(amount, from)` | CombatHud (direction ring) |
| `ExposedHit` | `(amount, from)` | CombatHud |
| `Downed` | | DroidEncounter, WorldMap, PlayerSurvival, BurnZone |
| `StatsChanged` | | CombatHud (tier refresh), a test |
| `AmmoChanged` | `RifleAmmoKind` | none found |
| `ShotFired`, `ShotLine`, `WeaponHandled` | | CameraImpulse, FieldOrders, BurnZone, CraftingSession |
| `Dodged`, `Shoved`, `EmpTriggered`, `OverchargeTriggered` | | CameraImpulse, FirstPersonViewModel |

`from` in `HurtFrom`: the bolt's firing origin for ranged hits (`DroidBolt.cs:117, 129`), the droid's position for melee
(`FeralDroid.cs:646, 677, 694`), the hazard position for burn zones (`BurnZone.cs:351, 368`). CombatHud ignores sources
closer than 1 m (CombatHud.cs:283), so the dev bridge's self-damage shows no ring.

QA surface that reads the HUD:

- `CombatFeelQa.State` (CombatFeelQa.cs:10-56), exported as `combat.feel` by `A/Scripts/DevBridgeCommands.cs:255`: reads
  `hud.MarkerShown`, `hud.Markers.Hits/Criticals/Kills`, `hud.TicksPlayed`, `hud.LowVitality`, and from CameraImpulse
  `Impulses`, `Trauma`, `LastAngle`, `PeakAngle`, `Suppressed`. It finds the HUD with `FindAnyObjectByType<CombatHud>()`.
- `unity/tools/check_showcase_combat_feel.py:114-123` asserts `feel.marker.lowVitality`.
- `A/Scripts/NativeQa.cs:217` writes `ui-layout.json` by walking the CityHUD document root. Native checks look elements up
  in it: class `checkpoint-guidance` (`unity/tools/check_lattice_navigation.py:338`, `check_rifle_quest.py:271`), name
  `compass-tracked` (`check_home_journal_native.py:203`).
- `CityHud.PlaytestQa` reads `#xp-row`, `#xp-level`, `#xp-value`, `#level-up-badge`, `#identity` (CityHud.cs:632-643).
- `A/Editor/CombatFeelPass20261119.cs:350-408, 477` verifies `CombatHud.feedbackAudio` and the three tick clips.

Edit Mode tests on this surface:

| Test file | What it pins |
|---|---|
| CombatFeelTests.cs | `WeakPointMath`, `Health.Damage(amount, point, afterMitigation)` and `LastDamageDealt`, `DroidWeakPoint.Centre/WorldRadius/Test`, `HitMarkerState` ranking, durations, fade, pop and Reduced Motion, `ImpulseState` trauma, falloff, `ForDamage`, `Amplitude`, `VitalityWarning`, `FeralDroid.StaggerReady`, `FxBurst` light cap, `ControlOptions` defaults (`cameraShake` 100, `hitMarkers` true), the pistol-versus-level-3 balance rule against the saved prefabs and catalog |
| CombatVerbsTests.cs | `CombatVerbs` constants and helpers, `DodgeState`, `ImpulseState.ForVerb`, `ViewModelMotion` incl. Reduced Motion, synthesized verb cues, `DroidBolt`, `DroidEncounter`, `WeaponBallistics` edge cases |
| HealthTests.cs | damage clamps and dies once, zero damage ignored, heal never exceeds max or revives |
| BermsCombatProgressionTests.cs:166-167 | `CombatHud.FormatAmmoHud` text contains "AP"+"18", and "STD"+"fallback" |
| PlaytestUiTests.cs:175-180 | `CombatHud.ExperienceFraction`, `CombatHud.LevelBadge` |
| InterfacePresentationTests.cs:205 | the `hit-markers` toggle exists in Settings |

29 test files in `A/Tests/Editor/` reference the scope's types (each name + `Tests.cs`): ArmourEconomy, BermsCombatProgression, BermsDanger, BermsExpanse, BurnZones, CharacterFeel, CharacterModel, CombatAudio,
CombatBalance, CombatFeel, CombatVerbs, FieldSupply, GameplayV2Batch2, GameplayV2Fixes, GameplayV2Scene, HomeJournalHotbar,
HudPanels, LatticeTerminal, LoadoutFix, NextLevelEnemies, PackPanel, PlaytestUi, PlaytestWorldCombat, SaveGame,
SteadyHandsCraft, Survival, TimedCrafting, WeaponCondition, WeaponLoadout.

Stylesheet order matters when reading the USS line numbers above: CityHUD.uxml:3-7 loads CityHUD.uss, MerchantPanel.uss,
EquipmentIcons.uss, LatticeTerminal.uss, LatticePack.uss in that order, and `A/UI/LatticeTerminal.uss:81-119` overrides
several HUD rules from CityHUD.uss (`#identity` width 238, `#compass` width 408, `.nano-bar` colours, `.hint` height 28,
`.xp-row` height 15). The values on screen are the later ones. The combat rules at CityHUD.uss:513-567 are not overridden
there; `.lattice-threat` and `#lattice-signal-diagnostic` are styled only in `A/Resources/WorldMap/WorldMap.uss`.

## 8. Extension points worth building on

- `PlayerCombat` events (PlayerCombat.cs:133-157): a new presenter can subscribe beside CombatHud without touching gameplay.
- `HitMarkerState`, `VitalityWarning`, `ImpulseState`, `ViewModelMotion` (CombatFeel.cs): pure, tested, already take a
  `reducedMotion` argument. A new marker or edge effect can reuse them unchanged.
- `DroidThreat.Estimate` (DroidThreat.cs:81-85): gives numbers for a scan card without new gameplay.
- `DroidWeakPoint.Centre/WorldRadius/label` (DroidWeakPoint.cs:33-43): a world-space "vulnerability" bracket has its data.
- `FeralDroid.BarAnchor` (FeralDroid.cs:235): animated head anchor for world annotations.
- `LatticeCapability.ThreatAnalysis` + `device.Discover("scan:<kind>")` (CombatHud.cs:512; PlayerCombat.cs:586): the existing
  "what the implants know" gates.
- `BermsDangerAtmosphere.CurrentThreat` / `ActiveZoneId` (BermsDangerAtmosphere.cs:212-213): an unused 0..1 danger number.
- `BermsCompassPoint.All` and `WardenWaystation.All`: registries for compass and world markers.
- `CombatHud.FormatAmmoHud`, `ExperienceFraction`, `LevelBadge`, `TierShown` (CombatHud.cs:59, 366, 369, 523): static or
  public helpers that tests and QA call by name.
- `AdaptiveHudModel` / `HudFrame.combat` (HudPresentation.cs; CityHud.cs:585-590): the only existing exploration-versus-combat
  presentation switch.
- `RuntimePanelUtils.CameraTransformWorldToPanel` usage at CombatHud.cs:425, 502: the working world-to-panel projection.

## What must not break

1. **Gameplay sits in PlayerCombat, Health, DroidThreat, WeaponBallistics, WeaponFeel, CombatVerbs, BermsBallistics.**
   None of it needs to change for a presentation rebuild. In particular keep the order `HitLanded` then `AwardKill`
   (PlayerCombat.cs:726-727) and `Hurt` then `HurtFrom` then `ExposedHit` (845-846).
2. **The public names QA and tests call**: `CombatHud.MarkerShown`, `Markers`, `LowVitality`, `TicksPlayed`,
   `LevelBadgeShown`, `ExposedIndicatorShown`, `TierShown`, `FormatAmmoHud`, `ExperienceFraction`, `LevelBadge`; and the
   type name `CombatHud` itself (`FindAnyObjectByType<CombatHud>` in CombatFeelQa.cs:13 and three Editor passes). If the
   class is replaced, `combat.feel.marker` in the dev bridge goes null and `check_showcase_combat_feel.py` fails.
3. **Element names and classes other code looks up**: `#hud`, `#identity`, `#key-hints`, `#top-actions`, `#compass`,
   `#compass-track`, `#minimap`, `.nametag`, `.vital-bar`, `.nano-bar`, `.vital-value` (first = vitality, second = nano,
   by document order: CombatHud.cs:83-84), `#xp-row`, `#xp-bar`, `#xp-level`, `#xp-value`, `#level-up-badge`,
   `#survival-row`, `#food-bar`, `#water-bar`; in `ui-layout.json`: class `checkpoint-guidance`, name `compass-tracked`.
   CityHud also builds the compass ticks into `#compass-track` and reads its `resolvedStyle.width` (CityHud.cs:163-164, 660);
   CombatHud's POI maths assumes the same 190-degree span (CombatHud.cs:250, 268).
4. **The serialized CombatHud component in the scene** (`AthenHill.unity:254476-254497`): references to session, combat,
   worldCamera, the tick AudioSource and three clips. Removing or renaming fields drops them silently; removing the
   component breaks `CombatFeelPass20261119 verify`.
5. **Ammo truth**: do not show a magazine or a reserve. Zero rounds does not stop the rifle. Nano is shared with dodge,
   EMP, Overcharge, Field Scan and Nano Repair, so a "shots left" figure changes without firing.
6. **The T key** is read in PlayerCombat.Update (426) only while armed with the rifle in `Play`; the journal and map use T
   in their own states. An Anchor that stays in `Play` while open, or a new T binding, would collide.
7. **Tier colour is set with inline styles** (CombatHud.cs:528-529) and the EXPOSED badge is fully inline (113-126): a new
   stylesheet alone will not restyle them. `.tier-*` classes are already added to the bar for a USS-based restyle.
8. **Reduced Motion and the two Controls settings** must keep working: camera shake off, no marker pop, steady
   low-vitality edge, steady XP highlight, weaker flash; `hitMarkers` off hides the marker and silences the ticks;
   `cameraShake` scales `CameraImpulse`. `ControlOptions` field names are saved JSON (CombatFeelTests.cs:211-218).
9. **CameraImpulse's contract**: it moves the camera only during rendering. World-space annotations projected in
   `LateUpdate` use the steady camera and will not shake with the picture; anything drawn in the 3D scene (a world-space
   hologram, a world-space bracket) will.
10. **Photo mode and non-Play states**: every combat element is gated on `State==Play`; `flash` and `lowVitality` are
    direct children of the document root, placed with `SendToBack` (CombatHud.cs:94-96). PhotoMode hides root children by
    setting their `display` (`A/Scripts/Camera/PhotoMode.cs:303-321`), while CombatHud rewrites `lowVitality`'s display
    every frame (339).
11. **Save data touched from this scope**: story flag `waystation:<id>` (WardenWaystation.cs:22, 41), character
    level/experience/points (CharacterModel.cs:482), pack ammo stacks, Lattice discoveries `scan:*`. None of it is HUD
    state; a presentation rebuild should not write any of it.
12. **Performance habits already in the code**: text is rewritten only when it changes (CombatHud.cs:351-357, 509, 517),
    moving markers use `style.translate` with `UsageHints.DynamicTransform` (92, 152, 240), tiers are recomputed every
    0.75 s rather than per frame. CityHud's comment at CityHud.cs:158-159 records that rewriting compass labels fragmented
    the UI vertex pages.
