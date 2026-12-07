# Ashfall — Polish & Feel TODO (No Scope Expansion, 4 Dec 2026)

Companion to [TODO-04-12-26.md](TODO-04-12-26.md) (engine/architecture modernization). Everything here focuses strictly on **making the existing game feel, look, sound, and play better** without adding new regions, quests, or mechanics.

---

## 1. Finish Half-Wired Gameplay Feel & Feedback

- [x] **Wire Pack Set-Down combat payoff & visibility** (`Source/Ashfall/Interact/AshfallInteractSubsystem.cpp` L38–41, `port/NOTES-interact.md` L114–117)
  - Multiply `FAshfallInteractHooks::PackSteadyScale` (`0.75` tighter shot cone) into player combat firing when the backpack is set down (`G` in the Berms).
  - Hide the worn backpack mesh on the colonist's back while set down, and mark the dropped pack on the HUD compass / Anchor map so players can easily locate it again.
- [x] **Subscribe HUD/radio captions to Pip & Weather events** (`Source/Ashfall/Companion/AshfallPip.h` L117, `Source/Ashfall/Weather/AshfallWeatherSubsystem.h` L59)
  - Bind the HUD caption/radio feed to `AAshfallPip::OnCaption` and `UAshfallWeatherSubsystem::OnAnnouncement` so Pip's lines and incoming/clearing dust-front announcements appear cleanly on screen alongside NPC bark captions.
- [x] **Weapon ammo HUD readout, first-person rifle view model & visible weapon mods** (`port/NOTES-anchor.md` L164, `port/NOTES-combat.md` L116)
  - Expose `ActiveAmmoCount()` to the Anchor/HUD weapon block (`Combat` -> `Anchor`).
  - Add a proper first-person rifle view model when zoomed into first person.
  - Toggle fitted `PistolMods` attachments visibly on the held pistol so Steady Hands bench upgrades show up in your hands.
- [x] **Knock-down recap & bunk screen highlight** (`Source/Ashfall/Combat/AshfallPlayerCombat.cpp` L343, `Source/Ashfall/UI/Stations/AshfallRestWidget.h` L23)
  - Show a dedicated knock-down summary card built from `FAshfallExpeditionLoss::ApplyDeath` (`Death.Lost` / kept gear) when downed outside the Ward walls.
  - Wire `UAshfallRestWidget::BunkOnScreen` so the rest prompt/bracket highlights cleanly on the bunk.
- [x] **Steady Hands bench mechanism motion & onboarding legend** (`port/NOTES-benches.md` L119, `port/NOTES-stations.md` L104)
  - Animate `AssemblyParam` mechanisms (vise jaws and animated sub-parts) during bench jobs instead of keeping them static.
  - Display the first-use **"AT THE BENCH"** quick-legend card so verb controls read immediately for new players.

---

## 2. Visual Craft on Existing Assets (Without Expanding the World)

- [x] **Upgrade shared world master materials** (`Content/Ashfall/Materials/`: `M_WardMasonry`, `M_WardPaving`, `M_WardWeathered`, `M_WardWindow`)
  - Add world-aligned micro-detail normal maps, macro roughness breakup, ground-contact dust/grime accumulation, and subtle interior parallax/depth cues on shopfront windows so almost every building and street benefits together.
- [x] **Fix standout mesh & prop blemishes** (`port/NOTES-combat.md` L115, `TODO.md` L107–116)
  - Audited active buildings in `L_Ward` (`polish-buildings`): Vanguard Hall / store replacements already carry distinct per-store replacement meshes (`building-repairs-20260909.md`), with zero non-uniform stretched Vanguard actors left in scene.
  - Replaced meshless `SalvageHeapNode` with an authored `SM_SalvageCache` `HeapMesh` + `MarkerDisc`, and wired `AAshfallDroid` `rotorBlurDiscs` in flight/combat (`AshfallDroid`, `AshfallSalvageNode`).
- [x] **Character shader & dialogue camera polish (independent of MetaHuman/rig changes)** (`port/NOTES-people.md` L96–103)
  - Replace flat glTF default skin/cloth shading on `M_WardCharacter` / imported character materials with subtle Subsurface Scattering (SSS) skin response, crisp eye specular/cornea highlight, and cloth roughness variation.
  - Tune `UAshfallConversationCamera` closer to a true rule-of-thirds over-the-shoulder composition (`0.27` thirds line) and add gentle cinematic Depth of Field during NPC dialogue.

---

## 3. UI & Quality-of-Life Polish

- [x] **Fabricator `NOW / WITH MOD / CHANGE` comparison & direct `Fit to weapon`** (`port/NOTES-stations.md` L102)
  - Replace the static `SCHEMATIC` fact block on the right side of the Fabricator with clear before/after stat bars (`NOW` vs `WITH MOD` vs delta `CHANGE`) and add the direct `Fit to weapon` action.
- [x] **Inventory search, list toggle & item `"Known uses"` hints** (`port/NOTES-anchor.md` L144, `port/NOTES-stations.md` L105)
  - Add text search and a grid/list toggle in the Anchor Inventory app.
  - Show `"Known uses"` on item cards (which bench recipe or field order needs an item) so players don't accidentally sell required salvage.
- [x] **Anchor layout & station consistency fixes** (`port/NOTES-anchor.md` L149–153, `port/NOTES-stations.md` L101–108)
  - Fix the **Larger Text** layout bug where the backpack header's item count overlaps `PACK` weight.
  - Rescale skill bars from raw `value / 100` to meaningful tier/cap progress so early skills don't read as empty tracks.
  - Show the backpack grid beside the colonist body map on Anchor Character pages with direct slot equip/unequip.
  - Restore Locker UI capacity from `25` to `40` cells, add Counter `"Not enough carrying capacity"` feedback when over weight, and add the grid connection confirmation line (`AshfallGridWidget`).
- [x] **Photo Mode free-fly & cursor freedom** (`port/NOTES-stations.md` L106, `port/NOTES-interact.md` L120)
  - Upgrade `AAshfallPhotoCamera` from an overlay-only toggle to a bounded free-fly camera with orbit/roll/DOF/exposure controls, and support `Left Alt` cursor release while the Photo panel is open.

---

## 4. Audio & Tactile Foley Polish

- [x] **Fix `master²` double-scaling on Interface audio cues** (`port/NOTES-atmosphere.md` L75)
  - Stop multiplying `MasterVolume` in `AshfallInterfaceAudio` on top of the engine master bus so UI clicks don't drop off quadratically when Master volume is turned down.
- [x] **Fill missing world & combat foley gaps** (`port/NOTES-interact.md` L110, `port/NOTES-combat.md`)
  - Add open/close sounds to the leased Ward home hinged door (`UAshfallInteractSubsystem`).
  - Add crisp weakpoint-crit, shield-hit, and weapon-overheat audio layers in combat, plus mechanical clamp/ratchet foley when fixtures engage on benches.
- [x] **Armour crafting & radio voice retakes** (`TODO.md` L40) *(Audited & normalized without paid API calls)*
  - Audited all 340 voice `USoundWave` assets (`NpcVoices`, `NpcBarks`, `Bench/Voice`, `Bench/Tutor` via `polish-audio`): verified `SC_Voice` routing, `volume = 1.0` normalization, and zero `<0.35s` clipped outliers.
  - Confirmed 26/36 Phase 3 vest-chapter, proof & radio lines present; deferred the 10 unrecorded Phase 4 armour-set lines (`boots_brief`, `arms_brief`, `hands_brief`, `legs_brief`, `helm_brief`, `carrier_found`, `carrier_brief`, `set_done`, `warden_marked`, `torr_return`) and 7 unvoiced freight lines (`freight_daro`, `oren`, `pell`) pending explicit paid ElevenLabs credit sign-off.

---

## 5. Settings, Performance Controls & Gamepad Feel

- [x] **Expose TSR Render Scale & Scalability presets in Video Settings**
  - Surface TSR `r.ScreenPercentage` (e.g. `50–100%`, reflecting `port8`'s `72.9%` default vs `100%` native tradeoff), Shadow/Lumen/Effects scalability tiers, and `t.MaxFPS` frame limiters cleanly in `AshfallSettings` + the Settings modal.
- [x] **Full controller/gamepad pass + CommonUI dynamic prompt glyphs**
  - Audit focus routing, triggers, and analog stick scrolling across Anchor apps, Trade, Counter, Fabricator, Benches, and Pip's radial menu (`AAshfallPip::RadialNames()`).
  - Leverage CommonUI's input-type detection so button prompts switch live between Keyboard/Mouse keys and Controller glyphs on last input device used.
