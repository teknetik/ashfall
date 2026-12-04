# Atmosphere and audio: notes, deviations and open issues

Area: `unreal/Ashfall/Source/Ashfall/{Audio,Weather,Effects}`, `Tests/Ashfall{Audio,Weather,Effects}Tests.cpp`, importer step
`atmosphere` (`Content/Python/ashfall/atmosphere.py`, registered in `run_pass.py`), `Tools/qa/check_atmosphere.py`,
data exporter `port/tools/atmosphere/` (plain Python over the Unity scene YAML, read-only), data
`port/data/atmosphere_*.json`, staging `~/.local/state/ward-programme/unreal-slice/atmosphere/staging/`
(integrated only through `ue_integrate.sh atmosphere`), private syntax check
`~/.local/state/ward-programme/unreal-slice/atmosphere/syntax_check.sh` (editor flags, `-fsyntax-only`, stubbed UHT
headers; run with `nice -n 19`), evidence `unreal/evidence/port/20261202/atmosphere/`.

## State / next steps (keep current)

**4 Dec 2026 (Wave 7 footstep aiming hook, cirrus `atm3`, and `port8` 20/20 PASS).**
- Wired `Character->GetAimBlend() > 0.2f` in `Audio/AshfallFootstepComponent.cpp` (replacing the `/*aiming: combat port*/ false` placeholder) and integrated green via `ue_integrate.sh atmosphere`.
- `ue_test.sh Ashfall.Assembly+Ashfall.Audio+Ashfall.Weather+Ashfall.Effects` passed **59/59** (`rc=0`).
- Boosted `cirrusA` cloud brightness factor (`0.027 -> 0.052`) in `Content/Python/ashfall/atmosphere.py` and ran `ue_pass.sh atmosphere atm3` (`rc=0 ok 0 errors`).
- Packaged **`port8`** `port8-atmosphere` (`check_atmosphere.py`) passed **20/20 PASS** (`rc=0`, `missing-usage=0 startup-crash=0 load-errors=0`), with visual inspection of `01-berms-walk.png` and `fx-cam_hill-2030.png`.

**3 Dec 2026 (Wave 4A verified).**
- `FAshfallAtmosphereQa` wired into `Qa/AshfallQaBridge.cpp` (green, integrated via `ue_integrate.sh people`); live `music-volume`, `ambience-volume`, `current-track`, `next-track` wired in `UI/AshfallSettings.cpp`, and live weather HUD status (`Model.Weather` from `UAshfallWeatherSubsystem`) wired in `UI/AshfallHudWidget.{h,cpp}`.
- Verified `wave4a-atmo` (`check_atmosphere.py`): **20/20 PASS** (`rc=0`, 0 `LoadErrors` in `game.log`).
- Remaining atmosphere look items: cirrus brightness tuning against Unity, lamp cookies, and per-effect visual comparison table.

**3 Dec 2026 00:02.**
- In the tree (green, both targets): all 21 files of Audio/, Weather/, Effects/ and Tests/Ashfall{Audio,Weather,Effects}Tests.cpp.
  `ue_test.sh Ashfall.Audio+Ashfall.Weather+Ashfall.Effects`: **30/30** (run atm2).
- `check_atmosphere.py` (**`atmo-check3`**, `ATMO_MEASURE=1`, `unreal/evidence/slice/20261201/game-run/atmo-check3/`):
  **21/21 PASS** with zero log warnings/errors:
  - Footsteps: city paving 12 Stone steps (`stone-walk-02`), Freight apron 12 Concrete steps (`concrete-walk-12`),
    Berms road 11 Sand steps (`sand-walk-09`).
  - Music crossfade, sound-class sliders, weather front/buildup/wind/fog/visibility/reset, barrel fire day/night,
    and Reduced Motion all pass.
  - Effects cost (`ATMO_MEASURE=1`): `cam_hill_deltaP50: -0.14 ms` (p50 29.85-30.47 on vs 30.31-30.37 off),
    `cam_avenue_deltaP50: +0.49 ms` (p50 29.33-29.59 on vs 28.80-29.11 off).
- Cirrus fix verified earlier (`atm2`, `unreal/evidence/port/20261202/atmosphere/cirrus-fix/`): white jagged Berms sheet
  is gone; cirrus is currently very faint.

Next steps:
1. Ask the people/Qa owner to add the two-line `FAshfallAtmosphereQa` hook (see Hooks below); until then the check uses
   the side mailbox. Ask interface to wire the four Sound rows and draw `Core.RadioLine()`.
2. Unity reference frames for each effect (cameras listed in check_atmosphere `views`) and tune: cirrus brightness up
   against Unity (without saturating coverage), smoke/flame look, lamp cookies (48 lights, light function), then write
   the per-effect comparison into this file.
Anchor HUD status: read `UAshfallWeatherSubsystem::Get(this)->GetState()` / `FAshfallWeatherRules::Name()`.

## What is ported

| Unity | Unreal | Notes |
| --- | --- | --- |
| City.mixer (Master, Music, Ambience, SFX, UI; all 0 dB) + CityAudio.ApplyLevels | `UAshfallAudioSubsystem`: sound classes SC_Music/Ambience/Effects/Voice/Interface (assets from the step, transient fallback); `Properties.Volume` = the Settings value, re-read by the audio device every frame | Master stays the device primary volume (FAshfallSettings::Apply). Voice = Effects setting (Unity voices were on SFX). The step assigns the class on every ported SoundWave by folder, so barks, dialogue and combat follow the sliders without code there |
| CityAudio music: shuffle bag, opener differs from last session (`LastStart`), 3 s equal-power crossfade, duck 0.65 in dialogue/counters/menus/pause, 0.4 travel, attack .45 / release 1.6 | `FAshfallAudioMix` (pure) + two 2D components | LastStart in GameUserSettings `[Ashfall.Music.v1]` (`.QA` under --athen-qa). Pause: the tickable stops with the game pause, as Unity skipped while AudioListener.pause |
| Placed AudioSources (scene, 81) | the `place` step's AAmbientSound actors, found by their Unity path tag at BeginPlay and given Unity's rolloff (linear exact; log as a custom Min/d curve; custom curve re-based), spatial/2D and class | Music and weather copies stay silent (driven by code). `atmosphere_audio.json sources[].usedBy` names the script and clips that play each clip-less source (pistol, droids, burn zones, vehicles, Pip, dispatch radio): those belong to their systems' areas |
| FootstepAudio | `FAshfallFootstepModel` (pure) + `UAshfallFootstepComponent` added to the player pawn | Contact from LeftFoot/RightFoot height above the capsule feet (0.165 / 0.21 m), distance cadence without bones, landings after 0.28 s air, no immediate repeats, ±5 % pitch, ±2 dB, first person ×0.7. Surface: mesh-collider actors by their Unity path tag (rule walk leaf→root, Berms map, variety map); primitive colliders (merged into AAshfallColliderSet) by 770 exported oriented boxes. Aiming scale waits for the combat port. Unity plays footsteps for the player only |
| WeatherModel/WeatherDirector/WeatherAudio | `FAshfallWeather*` (pure) + `UAshfallWeatherSubsystem` | Same schedule table, grace 480 s, first front 900 s, gap 1200 s, primer rule (BermsStep from the session core), Ossa's lines via `Core.RadioSay` + `OnAnnouncement` (caption event), stale warning dropped on clearing. Not saved (Unity: neither). Look applied after the day cycle (no hook in World): sun/moon × (1 − sunDim) and warm tint, sun disc scale, sky light fill lift, height-fog density × haze and dust colour, SkyAtmosphere Mie × haze^1.5 and luminance tint. Lamp strength is never touched: a day front leaves the lamps off. Wind → MPC_Ward.Wind w (0 under Reduced Motion, Unity froze the wind clock). `FAshfallWeatherConditions::Visibility()` for droid sight |
| AmbientLife (barrel fire, 2 flue smokes, relief steam, generator haze), CityAtmosphere drifting dust, WindborneDust (dust sheets, grit, cookfire), blowing sand, FireFlicker | `UAshfallEffectsSubsystem` + GPU sprite clouds | see Particles. Day/night tint from LampStrength, steam in puffs, barrel light night-only flicker (Unity's own light, found by tag), cookfire/burn glows flicker, dust × weather emission and drift, Reduced Motion hides all |
| WardSkyV2 stars, cirrus | sky-layer dome (8 km, additive, follows the camera) | Hash-grid stars ported; cirrus approximated (streaked value noise); galaxy band and textured moon disc not ported |
| Night facade wall-lamp cookie (48 spot lights) | light function M_AshfallLampCookie set at run time on the tagged lights | |

## Particles: why no Niagara

UE 5.9's NiagaraEditor exposes no scripting API for building or editing emitters (only `UpgradeNiagaraScriptResults`),
so systems cannot be authored headless from Python, and the module would need `Niagara` in Ashfall.Build.cs (core's file).
Instead each Unity ParticleSystem becomes a static mesh of N quads (slots) whose material computes every particle in
closed form from a simulation time: slot i spawns at i/Rate and every max(N/Rate, LifeMax); randoms from (seed, cycle);
cone/box/circle shapes, start speed, velocity over lifetime, size over lifetime, 4-key alpha gradient, wobble noise,
stretched or billboard, soft-particle depth fade; puffs and emission scaling decided at spawn time; viewer-centred dust
wraps a world-anchored field around the player. One draw per system, no CPU particle work; C++ only sets a few MID
parameters per frame. Limits: no collision, no per-particle history (emission-scale changes pop a few motes), the
Unity noise module is a sine wobble, smoke is lit as volumetric non-directional translucency.

## Deviations

- Ungrouped Unity sources (vehicles, beacons) are put in Effects (Unity: only master applied).
- Ducking follows Unity (by state). Barks do not duck music (Unity did not either).
- Interface cues multiply master themselves and the device also applies master: master² on cues (interface area).
- Assets live in `/Game/Ashfall/Ported/Audio/_Atmosphere` because that folder is always cooked.

## Hooks wanted from other areas

- Qa (people area): in `AshfallQaBridge.cpp` before the session fallback:
  `if (FAshfallAtmosphereQa::HandleQaCommand(World, Action, Command, Folder, OutError)) { return OutError.IsEmpty(); }`
  and in the snapshot next to People/Barks: `FAshfallAtmosphereQa::AppendQaSnapshot(World, Root);`
  (`#include "Audio/AshfallAtmosphereQa.h"`). Until then the side mailbox serves the same commands.
- Interface: Settings rows `music-volume`, `ambience-volume`, `current-track`, `next-track` are wired now
  (`UAshfallAudioSubsystem::GetCurrentTrack()`, `NextMusic()`); remove them from `IsWired`'s inert list. The radio line
  (`Core.RadioLine()`) needs drawing; weather also broadcasts `UAshfallWeatherSubsystem::OnAnnouncement`.
- Combat: droid sight × `FAshfallWeatherConditions::Visibility()`; do not multiply Effects into combat sounds (their
  SoundWaves carry SC_Effects); footstep aiming scale needs an `IsAiming()`; burn-zone HeatHaze is theirs.
- People: AmbientWalker pacing reads wind/visibility in Unity (`FAshfallWeatherConditions`); bark audio needs no
  volume code (SC_Voice).
