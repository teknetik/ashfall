# Map: audio (interface sounds as they are today)

Scope read in full: `CityAudio.cs`, `Combat/CombatAudio.cs`, `Weather/WeatherAudio.cs`, `Audio/City.mixer`, `unity/AUDIO.md`,
`unity/tools/generate_pistol_audio.py`, `unity/tools/generate_combat_audio_20261119.py`, `unity/tools/generate_elevenlabs_audio.py`
(the base both import), `GameSettings.cs`, the Codex example `art/anchor_projection/build_audio.py`. Read in part, to follow
references: `GameSession.cs`, `Combat/CombatHud.cs`, `Assembly/AssemblyAudio.cs`, `Assembly/AssemblyAudioTable.cs`,
`SettingsPanel.cs`, `NativeQa.cs`, the Editor audio installers, the scene YAML for the AudioSources, two pure-synthesis
scripts under `art/`, and the bench audio generator.

Paths are relative to ROOT (`/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface`). `A` =
`unity/AthenHill/Assets/AthenHill`. Nothing was run in Unity; scene facts come from the YAML of
`A/Scenes/AthenHill.unity`. WAV levels were measured from the files with a stdlib script.

## 0. Where the brief is wrong or incomplete

1. **There is no "interface audio" class.** No interface script (`CityHud`, `PackPanel`, `LatticeShell`, `InventoryView`,
   `MerchantPanel`, `HotbarView`, `Map/*`, `Journal/*`, `Slate/*`) plays a sound or calls `CityAudio`. Every interface sound
   today is a side effect of game state: a state change, or a `GameSession` method that succeeded or was refused. The only
   interface script that touches `CityAudio` directly is `SettingsPanel` (Next track, Test effects:
   `A/Scripts/SettingsPanel.cs:30,63-64`).
2. **"The QA mute environment variable" is not read by the game.** `ATHEN_QA_MUTE=1` is read by some Python launchers, which
   write a muted Sound preference into the QA prefs file before starting the player (section 4). No C# reads it.
3. **Focus loss has no audio code.** There is no `OnApplicationFocus`/`OnApplicationPause` handler anywhere in `A/Scripts`
   (`A/Scripts/GameSession.cs:139-142` says why). What happens on focus loss is the engine default for
   `runInBackground: 0` (section 4).
4. **Nothing in `Resources` is audio.** There is no `.wav/.mp3/.ogg` under `A/Resources` and no `Resources.Load<AudioClip>`
   in `A/Scripts`. Every clip reaches the build through a serialized reference (section 3). The Codex example writes into
   `Resources/Anchor`, which is a new convention, not the existing one.
5. **`A/Audio/UI` holds four files and only one is an interface cue in the brief's sense** (`trade-click.wav`); the other
   three are combat hit ticks owned by `CombatHud`.
6. `unity/AUDIO.md` is partly stale: it says "twelve ElevenLabs effects" and describes the trade confirmation, but does not
   mention that the pack, journal, map, slate and Lattice app now play `lattice-open` when opened from play
   (`A/Scripts/GameSession.cs:728`), nor the hit ticks or bench UI cues.

## 1. How interface sounds are played today

### 1.1 The API (three entry points, all ending in `AudioSource.PlayOneShot`)

| Entry | Code | What it does |
| --- | --- | --- |
| State-change click | `CityAudio.Changed()` `A/Scripts/CityAudio.cs:154-162`, subscribed to `GameSession.Changed` at `:43` | On every change of `GameSession.State` (compared with the last state it saw), plays the `confirmation` source's own clip. Skipped when the previous state was `Boot` or the new state is `Grid` (`:158`). Also stops the `travel` source on leaving `Grid` (`:160`). `session.Changed` fires for many non-state reasons (notices, log lines, `:813` of GameSession); the `previous == session.State` guard at `:156` is what stops repeat clicks. |
| Named cue | `GameSession.Cue(CitySoundCue)` `A/Scripts/GameSession.cs:76`, or `SoundRequested?.Invoke(...)` inside GameSession; event declared `:74`; handled by `CityAudio.PlayCue` `A/Scripts/CityAudio.cs:171-180` | Four cues only: `enum CitySoundCue { Trade, Unavailable, LatticeOpen, LatticeLink }` (`CityAudio.cs:5`). `Trade` and `Unavailable` play on the `confirmation` source; `LatticeOpen` and `LatticeLink` on the `travel` source. Each increments a public counter (`TradeCount`, `UnavailableCount`, `TravelOpenCount`, `TravelLinkCount`, `:26-29`). |
| Preview | `CityAudio.PreviewEffect()` `A/Scripts/CityAudio.cs:113` | Plays the `confirmation` clip once; the Settings "Test effects" button (`A/Scripts/SettingsPanel.cs:64`). |

All three go through `OneShot(source, clip)` (`CityAudio.cs:164-169`): null-safe, `source.PlayOneShot(clip)`, `ClickCount++`.
`ClickCount` therefore counts every cue and click, not only clicks.

`CityAudio` is one MonoBehaviour on the scene object **City Audio** (`A/Scenes/AthenHill.unity:191655-191702`), wired to
`session` in the scene. It disables itself when `session` is null (`CityAudio.cs:41`). Other code finds it with
`FindAnyObjectByType<CityAudio>()` (GameSession `:805`, PlayerCombat `:336`, FieldOrders `:128`, BarkDirector `:77`,
BenchVoice `:76`, SettingsPanel `:30`, NativeQa `:105,189`).

### 1.2 The two sources that carry interface sound

From the scene YAML (Unity 6 stores the clip in `m_Resource`, not `m_audioClip`):

| CityAudio field | Scene object | YAML line | Mixer group | Volume | Spatial | Clip on the source | Priority |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `confirmation` | **Terminal feedback** (child of City Audio) | `AthenHill.unity:241186` | **UI** | 0.65 | 2D (blend 0) | `Audio/ElevenLabs/terminal-click.wav` (guid `30be71fc…`, line `:241197`) | 100 |
| `travel` | **Lattice activation and link** (child of City Audio) | `AthenHill.unity:3728` | **SFX** | 0.70 | 2D (blend 0) | `Audio/ElevenLabs/lattice-open.wav` (guid `a85336…`) | 100 |

Both: `playOnAwake 0`, `loop 0`, pitch 1, doppler 0, linear rolloff 2–16 m (irrelevant at blend 0).

The cue clips are fields on the component, not on the sources (`AthenHill.unity:191689-191692`):
`tradeConfirm` → `Audio/UI/trade-click.wav` (guid `7404c706…`), `unavailable` → `Audio/ElevenLabs/access-denied.wav`
(`390921d7…`), `latticeOpen` → `lattice-open.wav` (`a85336…`), `latticeLink` → `lattice-link.wav` (`f13dee15…`).

### 1.3 Mixer (`A/Audio/City.mixer`, guid `22230a9bdb65e6ba89462ba3f9cc67bb`)

| Group | fileID | Line |
| --- | --- | --- |
| Master | `24300002` | `City.mixer:95-117` |
| Ambience | `7557591128253027134` | `:190-208` |
| SFX | `-2705682700631874584` | `:50-68` |
| UI | `3583287910516004314` | `:171-189` |
| Music | `-5463089824743298680` | `:31-49` |

Flat: four children of Master, one Attenuation effect each, one snapshot (`:132-142`), **no exposed parameters**
(`m_ExposedParameters: []`, `:84`), no sends, no ducking, no compressor. The mixer does no level control at runtime; it
is routing and a label that QA reads.

The scene has 74 AudioSources: 58 on SFX, 8 on UI, 6 on Ambience, 1 on Music, 1 with no group. The 8 serialized on UI are
`Terminal feedback`, `Hit feedback audio`, `Berms pistol audio`, `Pistol tail`, `Hall lamp sparks`, `Cradle arc`,
`Cradle hum`, `BermsDangerAtmosphere`. The UI group is not a clean "interface" bus. (`PlayerCombat.Start` moves the two
weapon sources onto the footstep source's group, SFX, at runtime: `A/Scripts/Combat/PlayerCombat.cs:336-339`.)

### 1.4 Volumes

- **Effects slider** is applied in code, per source, not by the mixer. `CityAudio.Start` records each managed source's
  authored volume (`CityAudio.cs:46-48`) and `ApplyLevels` multiplies it (`:77-84`): indices 0–3
  (`ambience, market, latticeHum, ringHum`) by `Sound.ambience`, indices 4–6 (`steps, confirmation, travel`) by
  `Sound.effects`. So click, Trade, Unavailable, LatticeOpen, LatticeLink follow Effects. It re-runs on
  `GameSettings.Changed` (`:49`).
- **Master and mute** are `AudioListener.volume` (`A/Scripts/GameSettings.cs:173`), so they reach every source without code.
- **Sources outside CityAudio's list do not follow Effects unless they do it themselves.** Those that do:
  `NpcAgent` voice (`A/Scripts/NpcAgent.cs:53,57`), `BarkDirector` (`A/Scripts/Npc/BarkDirector.cs:93,224`), `AssemblyAudio`
  (`effectsLevel`, set once per sitting at `A/Scripts/Assembly/AssemblySession.cs:196`), `FreightPresentation`
  (`A/Scripts/Berms/FreightPresentation.cs:128`), `WeatherAudio` (Ambience, `A/Scripts/Weather/WeatherAudio.cs:29`).
  Those that do not: the hit ticks (`CombatHud.PlayTick`, fixed volumes, `A/Scripts/Combat/CombatHud.cs:319-329`), combat
  verb cues (`CameraImpulse`), weapons and droids. A grep for `.Sound.` over `A/Scripts` finds no other reader.
- Effective cue level = clip level × source volume × Effects × Master. Measured clip levels are in section 2.
- The Settings note that defines the contract to the player: "Effects includes footsteps and interface sounds"
  (`A/Scripts/SettingsPanel.cs:52`); AUDIO.md: "Effects controls both SFX and UI" (`unity/AUDIO.md:23`).

### 1.5 Spatial or 2D

Every interface cue is 2D (spatial blend 0) on the two sources above. Nothing interface-related is positioned in the
world. The positional Lattice sound is the ambience loop `lattice-hum.wav` on **Lattice hum** at the Lattice Jack
(`AthenHill.unity:531886`, Ambience group, volume 0.7, blend 1, 3–19 m, `playOnAwake 1`, loop).

### 1.6 Pitch variation

None on interface cues. `PlayOneShot` uses the source pitch, which is 1 for `confirmation` and `travel` and never
changed. (The only pitch code in CityAudio is the legacy distance-cadence footstep, `CityAudio.cs:150`, which is dead while
`FootstepAudio` is active, `:140`.) Patterns that exist elsewhere and could be copied:
`Random.Range(.97f, 1.03f)` per one-shot (`A/Scripts/Assembly/AssemblyAudio.cs:63`, `A/Scripts/Combat/CameraImpulse.cs`
verb cues), per-event `pitchRange` (`A/Scripts/Assembly/AssemblyAudioTable.cs:16`), no-immediate-repeat variant pick
(`CombatAudio.PickIndex`, `A/Scripts/Combat/CombatAudio.cs:34-42`; `AssemblyAudio.Variant`, `:40-47`).

### 1.7 Rate limiting

None on interface cues: two cues in one frame both play and sum. In practice this happens by design:

- Opening a personal app from play fires the click (state change) **and** `LatticeOpen` in the same frame
  (`A/Scripts/GameSession.cs:727-728`).
- A refused trade fires `Unavailable` with no state change; a successful one fires `Trade`.
- `Notify` + `Cue` pairs are common; the notice is visual only.

Limiters that exist for other sounds (reusable as patterns, or directly):

| Limiter | Where | Rule |
| --- | --- | --- |
| Hit tick spacing | `A/Scripts/Combat/CombatHud.cs:31-32,325` | Hit and critical ticks closer than `tickSpacing` 0.05 s (unscaled time) are dropped; kills always sound. |
| `VoiceLimiter` | `A/Scripts/Combat/CombatAudio.cs:151-169` | Max voices and a same-clip window (0.07 s); "essential" sounds bypass the voice cap but not the same-clip window. Pure class, tested (`A/Tests/Editor/CombatAudioTests.cs:20,120`). Only instance: `VoiceLimiter.Droids` (10 voices). |
| Bench same-event window | `A/Scripts/Assembly/AssemblyAudio.cs:55,61` | Same event id within `sameEventWindow` (default 0.04 s) dropped; pool capped at `maxVoices` (default 8). |

Engine limits: 32 real voices, 512 virtual, DSP buffer 1024 (`unity/AthenHill/ProjectSettings/AudioManager.asset`).
Interface sources sit at priority 100 (hit ticks 40; ambience 180; music 160). Lower number wins.

### 1.8 Music ducking tied to interface states

`CityAudioMix.TargetMusicDuck` (`CityAudio.cs:186-206`): `Grid` → `travelMusicLevel` 0.4; `Dialogue, Shop, Stash, Rest,
Fabricator, Map, Journal, Inventory, Paused, Settings` → `dialogueMusicLevel` 0.65; everything else 1. **`Lattice`,
`Slate`, `Loot`, `Assembly`, `LatticeBoot`, `MainMenu` are not in the list**, so the Lattice app and the Field Slate do not
duck music while Inventory, Journal and Map do. Attack 0.45 s, release 1.6 s (`CityAudio.cs:21`), unscaled time (`:120`).
`WeatherAudio` reuses the same function for its own menu duck (`A/Scripts/Weather/WeatherAudio.cs:30`).

`CityState` is `{ Boot, Play, Dialogue, Shop, Grid, Paused, Inventory, Journal, Credits, Error, Settings, MainMenu,
Fabricator, Stash, Rest, Map, Assembly, Loot, Slate, Lattice, LatticeBoot }` (`A/Scripts/GameSession.cs:13`).

### 1.9 Other 2D feedback sounds that are interface-adjacent (not through CityAudio)

| Sound | Owner | Source | Notes |
| --- | --- | --- | --- |
| Hit / critical / kill ticks | `CombatHud.PlayTick` `A/Scripts/Combat/CombatHud.cs:319-329`, fired from `OnHitLanded` `:310-318` | **Hit feedback audio** `AthenHill.unity:186388`: UI group in the scene, volume 1, 2D, priority 40 | Volumes 0.45 / 0.6 / 0.75 (`:30`, scene `:254490-254492`). Gated by Settings › hit markers (`MarkersOn`, `:309`). Counter `TicksPlayed`. Its README says SFX group; the scene says UI. |
| Bench UI cues `asm.ui.glint`, `asm.ui.stage`, `asm.ui.job` | `AssemblyAudio.Play` from `A/Scripts/Assembly/AssemblySession.cs:487,1124,1321,1436,1493` | pooled sources under the bench, blend 0.55, SFX group | Clips `Audio/ElevenLabs/Bench/ui/ui-*.wav`, referenced from `Data/Assembly/AssemblyAudioTable.asset`. |
| Radio voice (Ossa's briefings) | `FieldOrders.Voice` `A/Scripts/Orders/FieldOrders.cs:122-140` | 2D source added at runtime; group borrowed from `CityAudio.steps`, else `confirmation` (`:128-130`) | Not scaled by Effects. |
| Combat verb cues (dodge, shove, EMP, overcharge) | `CameraImpulse` (`A/Scripts/Combat/CameraImpulse.cs:170-200`) | 2D source added at runtime | Clips synthesised at runtime when none authored (`CombatAudio.CreateVerbClip`, `A/Scripts/Combat/CombatAudio.cs:85-144`). |
| Freight bearing ping | `FreightPresentation` `A/Scripts/Berms/FreightPresentation.cs:26-33,128` | `bearingAudio` | 880 Hz, 0.2 s, built with `AudioClip.Create` at 24 kHz. |

## 2. Every existing interface cue

### 2.1 Clips (measured from the WAVs)

| Cue | Clip | Rate | Length | Peak | RMS | Source volume |
| --- | --- | --- | --- | --- | --- | --- |
| State-change click, "Test effects" | `A/Audio/ElevenLabs/terminal-click.wav` | 44.1 k mono 16-bit | 238 ms | −3.0 dBFS | −28.2 | 0.65 |
| `Trade` | `A/Audio/UI/trade-click.wav` | **48 k** mono 16-bit | 34 ms | −14.0 dBFS | −34.0 | 0.65 |
| `Unavailable` | `A/Audio/ElevenLabs/access-denied.wav` | 44.1 k mono | 680 ms | −4.6 dBFS | −22.0 | 0.65 |
| `LatticeOpen` | `A/Audio/ElevenLabs/lattice-open.wav` | 44.1 k mono | 1,897 ms | −7.0 dBFS | −20.0 | 0.70 |
| `LatticeLink` | `A/Audio/ElevenLabs/lattice-link.wav` | 44.1 k mono | 1,081 ms | −7.3 dBFS | −20.0 | 0.70 |
| (ambience, not a cue) | `A/Audio/ElevenLabs/lattice-hum.wav` | 44.1 k mono | 7,850 ms | −10.1 dBFS | −22.0 | 0.70 |
| Hit tick | `A/Audio/UI/hit-tick.wav` | 44.1 k mono | 50 ms | −4.0 | −22.8 | 0.45 one-shot scale |
| Critical tick | `A/Audio/UI/hit-critical.wav` | 44.1 k mono | 110 ms | −3.0 | −19.4 | 0.6 |
| Kill tick | `A/Audio/UI/hit-kill.wav` | 44.1 k mono | 300 ms | −3.0 | −15.7 | 0.75 |
| Bench glint ×2 | `A/Audio/ElevenLabs/Bench/ui/ui-glint-01/02.wav` | 44.1 k mono | 240 ms | −25.7 / −25.5 | −36.8 | table volume |
| Bench stage | `…/Bench/ui/ui-stage-01.wav` | 44.1 k mono | 420 ms | −18.1 | −30.5 | table volume |
| Bench job done | `…/Bench/ui/ui-job-01.wav` | 44.1 k mono | 800 ms | −16.4 | −29.0 | table volume |

Unreferenced leftovers: `A/Audio/ElevenLabs/trade-confirm.wav` (kept for rollback, `unity/AUDIO.md:63-65`) and the four
September mixes at `A/Audio/*.mp3` (`terminal-click-mix.mp3` etc.; the scene references none of their GUIDs).

Carl's recorded taste for interface sound: the ElevenLabs trade confirmation sounded "like a bell or hitting an empty
can"; he asked for "quiet but digital, *click*" (`unity/AUDIO.md:59-63`,
`art/next_level_20261002/combat/make_trade_click.py:2-5`). The bench UI cues were "kept away from bells" for that reason
(`art/steady_hands_bench_20261120/audio/README.md:91`).

### 2.2 The state-change click (one row per transition family)

All fire through `GameSession.SetState` (`A/Scripts/GameSession.cs:806`) → `Changed` → `CityAudio.Changed`
(`A/Scripts/CityAudio.cs:154-162`). Clip: `terminal-click.wav`.

| Transition | Where `SetState` is called |
| --- | --- |
| Play → Paused (Esc) | `GameSession.cs:154` |
| Any open window → Play (Esc / close button) | `Close()` `GameSession.cs:788` |
| Play → Dialogue | `GameSession.cs:182` |
| Dialogue → Shop | `GameSession.cs:203` |
| Dialogue → Fabricator (Brann's bench) | `GameSession.cs:216` |
| Play → Stash / Rest / Loot | `GameSession.cs:391`, `:397`, `:416` |
| MainMenu → LatticeBoot or Play (New game / Continue) | `GameSession.cs:667`, `:672`, `:684` |
| LatticeBoot → Play | `GameSession.cs:683-684` |
| Play ↔ personal apps, and app → app (Tab, J, M, L, F1, Ctrl+←/→, tab buttons) | `SwitchPersonalApp` `GameSession.cs:722-729`; callers `HandleDeviceShortcut` `:731-751`, `A/Scripts/CityHud.cs` and `A/Scripts/LatticeShell.cs` (one `session.SwitchPersonalApp` each) |
| Play → Fabricator / Assembly | `GameSession.cs:772`, `:780` |
| MainMenu / Paused → Settings and back | `Open` `GameSession.cs:785-786`, `Close` `:788` |
| **No click:** anything → `Grid` (Lattice Jack has its own cue), and the first transition out of `Boot` | `CityAudio.cs:158` |

### 2.3 Named cues: every firing site

`T` = Trade (`trade-click.wav`), `U` = Unavailable (`access-denied.wav`), `O` = LatticeOpen, `L` = LatticeLink.

| Cue | Meaning at the site | Fired at |
| --- | --- | --- |
| O | **A personal app (pack, journal, map, slate, Lattice) opened from play.** Not on app-to-app switches, not on close | `A/Scripts/GameSession.cs:728` |
| O | Lattice Jack used in Ward (state → Grid) | `GameSession.cs:183` |
| O / U | Field Lattice Terminal: respawn point saved / save failed | `A/Scripts/Combat/LatticeTerminal.cs:332` |
| L | Sector node selected in the Grid overlay | `GameSession.cs:502` |
| L | Fast travel arrived at a Berms terminal / at Ward | `GameSession.cs:549`, `:565` |
| L | Field Lattice Terminal activated (unlock + save) | `LatticeTerminal.cs:313` |
| U | Walked into the offline Ring Gate volume | `GameSession.cs:166` |
| U | Interact with nothing in range / Ring Gate | `GameSession.cs:185` |
| T | First-visit gift from a colonist | `GameSession.cs:194` |
| U | Sell refused: item locked | `GameSession.cs:226`, `:250` |
| T / U | Counter buy or sell result (`Trade`) | `GameSession.cs:240` |
| T / U | Sell salvage result | `GameSession.cs:254` |
| T / U | Buy part result | `GameSession.cs:266` |
| T / U | Buy magazine result | `GameSession.cs:289` |
| T / U | **Consumable used from the hotbar or pack** (`UseItem`): used / refused | `GameSession.cs:350` |
| U / T | Home lease: not enough credits / lease taken | `GameSession.cs:380`, `:384` |
| T / U | Home locker store or take | `GameSession.cs:432` |
| U | Fast travel refused (droids engaged, relay offline, no coordinates, expedition hold) | `GameSession.cs:536`, `:538`, `:542`, `:556`, `:558`, `:559` |
| U | **Hotbar: Lattice program could not run** | `GameSession.cs:602` |
| U | **Hotbar: item has no carry mount** | `GameSession.cs:610` |
| U | **Hotbar: slot empty** | `GameSession.cs:614` |
| U | Assign program to hotbar refused (success is silent, `:634`) | `GameSession.cs:631` |
| U | Assign item to hotbar refused by carry mounts | `GameSession.cs:646` |
| T / U | **Assign item to hotbar** result (drag or number key in the pack) | `GameSession.cs:652` |
| T | Field reward granted (`Reward`) | `GameSession.cs:704` |
| T / U | Loot pop-up: take all (something taken / nothing fits) | `A/Scripts/Loot/LootPanel.cs:110` |
| U / T | Loot pop-up: single stack refused / taken | `LootPanel.cs:131`, `:137` |
| T / U | Fabrication finished / failed | `A/Scripts/Crafting/CraftingSession.cs:93` |
| U | Fabrication cancelled or interrupted | `CraftingSession.cs:106` |
| U | Repair cannot start | `CraftingSession.cs:127` |
| T / U | Repair finished / failed | `CraftingSession.cs:143` |
| U | Repair stopped | `CraftingSession.cs:155` |
| T / U | Overhaul result | `CraftingSession.cs:167` |
| U | Bench job cannot start (fabricator path) | `A/Scripts/Crafting/AssemblyHost.cs:209` |
| U | Bench job cannot start (session path; then closes) | `A/Scripts/Assembly/AssemblySession.cs:180` |
| U | Bench job cannot be packed away | `AssemblySession.cs:699` |
| U | **Survival warning: hungry / thirsty / starving** (with a notice) | `A/Scripts/Survival/PlayerSurvival.cs:61` |
| U | Burn-zone salvage piece will not fit | `A/Scripts/BurnZones/BurnPiece.cs:48` |
| T | Data slate read | `A/Scripts/Berms/FieldDataSlate.cs:237` |
| T | Padlock shot off a cache; cache looted | `A/Scripts/Berms/LockedSalvageCache.cs:162`, `:213` |
| U | Locked cache refusals (padlock, junction box, cipher) | `LockedSalvageCache.cs:189`, `:195`, `:198` |
| T | Berms contract accepted | `A/Scripts/Berms/BermsActivities.cs:601` |
| T | Survey cairn used | `A/Scripts/Berms/SurveyCairn.cs:132` |
| U | Field terminal refusals (combat, missing key) | `LatticeTerminal.cs:248`, `:253`, `:292`, `:299`, `:326`, `:344` |

Two cues carry almost everything: `Trade` means "it worked" and `Unavailable` means "it did not" across shops, hotbar,
loot, crafting, survival and world objects. The call sites pass no context (no item, no app, no severity), so a rebuild
that wants distinct Lattice alert, Anchor confirm and merchant sounds cannot tell them apart from the enum alone.

### 2.4 What has no sound today

Hover and focus moves, tab changes inside a panel, drag start/drop, list selection, item details open/close
(`OpenItemDetails`/`CloseItemDetails`, `GameSession.cs:762-767`), equip and unequip, mod fit, filter and sort, map
waypoint set, journal track, scan, minimap, compass, notices and radio lines appearing, damage direction, low vitality,
level-up, weapon draw from the wrist (weapon foley is separate), LatticeBoot sequence (click only), closing an app
(click only), successful program assignment (`GameSession.cs:634`).

## 3. Import settings and where clips must live

### 3.1 `.meta` settings in use (AudioImporter `serializedVersion: 8`)

`loadType`: 0 Decompress On Load, 1 Compressed In Memory, 2 Streaming. `compressionFormat`: 0 PCM, 1 Vorbis.
`sampleRateSetting: 0` = preserve the file's rate (every file).

| File(s) | loadType | format | quality | preload | forceToMono | normalize | Written by |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `Audio/UI/hit-tick.wav`, `hit-critical.wav`, `hit-kill.wav` | 0 | 0 PCM | 1 | **1** | 1 | **1** | `A/Editor/CombatFeelPass20261119.cs:68-80` ("tiny, latency-critical clips: keep them decompressed and preloaded") |
| `Audio/UI/trade-click.wav` | 0 | 0 PCM | 0.8 | 0 | 1 | **0** | committed meta; "imported without normalization so it stays quiet" (`unity/AUDIO.md:63`) |
| `Audio/ElevenLabs/lattice-open.wav`, `lattice-link.wav`, `terminal-click.wav`, `access-denied.wav`, `trade-confirm.wav` | 0 | 0 PCM | 0.8 | 0 | 1 | 1 | `A/Editor/ElevenLabsAudioPass.cs:19-36` |
| `Audio/ElevenLabs/lattice-hum.wav` (loop) | 1 | 1 Vorbis | 0.8 | 0 | 1 | 1 | same, loop branch (`:25,29-30`) |
| `Audio/ElevenLabs/Bench/ui/ui-*.wav` | 0 | 0 PCM | 1 | 1 | 0 | **0** | generator writes the `.meta` itself: `art/steady_hands_bench_20261120/audio/gen_sfx.py:50-90` |

All: `loadInBackground: 0`, `ambisonic: 0`, `3D: 1`, no platform overrides.

Three conventions coexist. For a new short interface set the two that fit are:

- **Mastered-level clips** (trade click, bench cues): PCM, Decompress On Load, `normalize: 0`, levels fixed in the WAV.
  This is the only convention under which a deliberately quiet master stays quiet.
- **Peak-normalised clips** (hit ticks, September ElevenLabs set): `forceToMono: 1` with `normalize: 1`, balance set by
  source volume or `PlayOneShot` scale in code.

`preloadAudioData: 1` is the choice the project made for latency-critical one-shots (hit ticks, bench). The trade click
and the lattice cues have 0.

AUDIO.md's summary of the rule: "short effects use PCM with Decompress On Load… Generated effect masters are 44.1 kHz WAV"
(`unity/AUDIO.md:32-36`).

### 3.2 How a clip reaches the player build

Only by serialized reference from something in the build. Existing routes:

| Route | Example | File:line |
| --- | --- | --- |
| Field on a scene component | `CityAudio.tradeConfirm` etc. | `A/Scenes/AthenHill.unity:191689-191692` |
| `AudioSource` clip in the scene (`m_Resource`) | Terminal feedback → terminal-click | `AthenHill.unity:241197` |
| Field on a scene component, different owner | `CombatHud.hitTick/criticalTick/killTick` | `AthenHill.unity:254486-254489` |
| ScriptableObject table referenced from the scene | `AssemblyAudioTable` (`Data/Assembly/AssemblyAudioTable.asset`) via `bench.audioTable` | `A/Scripts/Assembly/AssemblyAudioTable.cs:5-8`, used at `A/Scripts/Assembly/AssemblyAudio.cs:57` |
| Prefab field | droid and weapon clip arrays | (combat, out of scope) |
| Built at runtime, no asset | verb cues, freight ping | `A/Scripts/Combat/CombatAudio.cs:138-144`, `A/Scripts/Berms/FreightPresentation.cs:26-33` |

`A/Resources` contains `CharacterCatalog.asset`, `LatticeCatalog.asset`, `LatticeShell.uss`, and folders `Lattice`,
`Slate`, `UI`, `WeaponPreviews`, `WorldMap`: no audio. `LatticeCatalog` is already loaded with `Resources.Load`
(`A/Scripts/GameSession.cs:134`), so a ScriptableObject in `Resources` that references clips is a route that would work
without touching the scene, but it would be the first audio loaded that way.

Folder convention: one-shot interface clips made without a service live in `A/Audio/UI/` (trade click, hit ticks).
`A/Audio/ElevenLabs/` is for service output and its mastered derivatives. Bindings are made by Editor installers by
asset path (`A/Editor/CombatNextLevelPass.cs:133-147`, `A/Editor/CombatFeelPass20261119.cs:355-372`), never by hand-typed
GUIDs; the bench generator derives stable GUIDs with md5 of a namespaced path (`gen_sfx.py:76-77`).

## 4. Mute paths

### 4.1 Settings

| Setting | Stored | Applied |
| --- | --- | --- |
| `SoundOptions { master=1, music=.5, ambience=1, effects=1, muted }` | `A/Scripts/GameSettings.cs:10-15`; PlayerPrefs key `AthenHill.Settings.v1.Sound` as JSON (`:87,152`) | |
| Master | | `AudioListener.volume = muted ? 0 : master` (`GameSettings.cs:173`), on `Awake` (`:115`) and every `SaveSound` (`:147-154`) |
| Mute all | Settings toggle `mute-all` (`A/Scripts/SettingsPanel.cs:48`); pause-menu button `mute` → `GameSession.ToggleMute` (`A/Scripts/CityHud.cs:142`, `A/Scripts/GameSession.cs:791`) | same line; `GameSession.muted` mirrors it for the HUD and QA (`GameSession.cs:39,45,119`) |
| Music | slider `music-volume` (`SettingsPanel.cs:49`) | `CityAudio.ApplyMusicLevels` (`A/Scripts/CityAudio.cs:86-102`) |
| Ambience | slider `ambience-volume` (`:50`) | `CityAudio.ApplyLevels` indices 0–3 (`CityAudio.cs:82`); `WeatherAudio.Drive` (`WeatherAudio.cs:29`) |
| Effects | slider `effects-volume` (`:51`) | `CityAudio.ApplyLevels` indices 4–6; the per-owner readers listed in 1.4 |
| Reset sound | button `reset-sound` (`:65`) → `GameSettings.ResetSound` (`GameSettings.cs:175`) | |

Values are sanitised to 0–1, NaN → 1 (`GameSettings.cs:146,149-150`). `GameSettings.Changed` is the one event
(`:83,153`); subscribers: `CityAudio` (`CityAudio.cs:49`), `GameSession.SettingsChanged` (`GameSession.cs:39,119`),
`BarkDirector` (`BarkDirector.cs:84,93`). `GameSession.OnDestroy` restores `AudioListener.pause=false; volume=1`
(`GameSession.cs:138`).

### 4.2 Pause

`AudioListener.pause = (state == Paused)` and `Time.timeScale = 0` for `MainMenu`, `Paused`, `Settings`
(`A/Scripts/GameSession.cs:806`). Only the ordinary pause menu pauses the listener; `Settings` and `MainMenu` freeze
time with audio running (AUDIO.md `:24`: "Settings pauses gameplay while playing audio for preview"). Personal apps
(`Inventory`, `Journal`, `Map`, `Slate`, `Lattice`), shops, dialogue, loot and benches do **not** pause time or audio:
`timeScale` stays 1.

`CityAudio.Update` skips music work while the listener is paused (`CityAudio.cs:117`).

Two Editor installers set `confirmation.ignoreListenerPause = true` (`A/Editor/AudioSetup.cs:37`,
`A/Editor/ElevenLabsAudioPass.cs:104`). That property has no field in the saved AudioSource
(`AthenHill.unity:241186-241215` lists the serialized fields; it is not among them) and no runtime code sets it (grep for
`ignoreListenerPause` in `A/Scripts`: none). So in the player the click source obeys the pause: the click fired on
Play → Paused is issued after `AudioListener.pause` is already true (`SetState` sets pause, then raises `Changed`) and
will sound on resume together with the resume click. Not verified by listening; it follows from the code order.

### 4.3 QA mute

- The player uses a separate PlayerPrefs namespace when started with `--athen-qa` in a development build: prefix becomes
  `AthenHill.Settings.v1.QA.` (`A/Scripts/GameSettings.cs:100`). Reduced Motion and bark captions share it (`:178-179`).
- `ATHEN_QA_MUTE=1` is an environment variable for the **Python launchers**. Each one that honours it writes
  `<pref name="AthenHill.Settings.v1.QA.Sound">` with `muted: true` into the run's private `prefs` file before launch:
  `unity/tools/lookbook.py:77-79`, `unity/tools/check_berms_expanse.py:22,34`, `unity/tools/check_checkpoint.py:10,19`,
  `unity/tools/check_inventory_redesign.py:28,98`, `unity/evidence/gameplay-v2/20260930-reqa2/qa.py:71` (the shared
  `qa.py`). Setup described in `unity/evidence/qa-display/20261005/README.md` ("game muted through its QA Sound
  preference"). Other launchers do not handle it.
- Effect in the game: `AudioListener.volume = 0`. Sources still play, counters still count, `AudioSource.isPlaying` is
  still true. `city_loop_check.py:60` was changed to assert the mute button toggles rather than an absolute value because
  QA-display runs start muted.
- Development-only snapshot: `NativeQa` writes `audio = { StepCount, ClickCount, TradeCount, UnavailableCount,
  TravelOpenCount, TravelLinkCount, paused, volume, sources[] }` where each source is
  `{ name, clip, playing, time, volume, spatialBlend, loop, group }` for **every** AudioSource in the scene
  (`A/Scripts/NativeQa.cs:204`). `PortDiagnostics` writes a similar Editor snapshot (`A/Editor/PortDiagnostics.cs:46`).

### 4.4 Focus loss

- `runInBackground: 0` (`unity/AthenHill/ProjectSettings/ProjectSettings.asset:90`), forced again at build time
  (`A/Editor/LinuxBuild.cs:21`). With that setting the engine suspends the player loop, and audio with it, while the
  window is unfocused. This is engine behaviour; the project has no code for it.
- Exceptions that keep it running: `--athen-qa-background` in a development build (`A/Scripts/NativeQa.cs:34-36`; used by
  `check_berms_expanse.py:36`, `check_depot.py:42`, `check_inventory_redesign.py:99`, `check_startup_menu.py:28`,
  `launch_phase1_qa.py:116`), and the 15 s video-preview window (`A/Scripts/GameSettings.cs:255-256`, restored `:265,272,281`).
- Session state is deliberately not changed on focus events (`A/Scripts/GameSession.cs:139-142`): no auto-pause.
- `GameInput` reads `Application.isFocused` only for cursor lock (`A/Scripts/GameInput.cs:70`).

## 5. How sounds were synthesised without a generation service

The ElevenLabs service must not be used. Three precedents in the repository made interface sounds with numpy alone, and
the two scoped generators contain reusable non-service code.

### 5.1 Pure-synthesis precedents

| Script | Output | Method | Rate / format | Level |
| --- | --- | --- | --- | --- |
| `art/next_level_20261002/combat/make_trade_click.py` (34 lines) | `Audio/UI/trade-click.wav` | 1.2 ms rectangular transient convolved with a 2.6 kHz damped resonator, plus a 22 ms 1.9 kHz blip at −14 dB starting 3 ms in; exponential decays; last 2 ms faded (`:14-27`) | 48 kHz mono 16-bit (`:11,31-32`) | peak-normalised then set to **−14 dBFS** (`:28`); no randomness. **Its `OUT` is an absolute path into the main checkout (`:10`): do not run it as is.** |
| `art/showcase_20261119/combat_feel/make_hit_ticks.py` (92 lines) | `Audio/UI/hit-tick.wav`, `hit-critical.wav`, `hit-kill.wav` | decaying sine partials with optional delay and upward glide (`partial`, `:24-30`) plus a one-pole high-passed noise click (`click`, `:33-41`); 2 ms fades (`finish`, `:44-50`) | 44.1 kHz mono 16-bit (`:15,56-61`) | peak **−4 / −3 / −3 dBFS** (`:69,77,86`); fixed seed 20261119 (`:17`); output path relative to the script (`:16`) |
| `art/steady_hands_bench_20261120/audio/gen_sfx.py` `synth()` (`:293-362`) | 22 clips incl. `Bench/ui/ui-glint`, `ui-stage`, `ui-job`, switch, relay, probe tick, buzzer, cure-lamp hum loop, power up/down | `res_noise` = noise burst through a damped resonance (`:281-286`); `blip(f0,f1,dur,gain,bright)` = glided sine with 2nd/3rd harmonics, 4 ms attack, exponential decay (`:343-347`); `place()` lays parts on a timeline and fades (`:348-352`). Glint = two soft blips a fifth apart at 2.4–2.7 kHz; stage = 660 Hz then 990 Hz; job = 523/659/784 Hz; power-up = 620→700 Hz then 1150→1200 Hz | 44.1 kHz mono 16-bit (`:32,110-116`) | fitted to an **event-loudness target** in LUFS per event (contacts −29 to −36 LUFS after a −4 dB shift), not to a peak; seeds from md5 of the recipe name (`:294`) |

Runtime synthesis also exists: `CombatAudio.GenerateVerbSamples` (`A/Scripts/Combat/CombatAudio.cs:85-137`), 22.05 kHz,
LCG noise with fixed seeds, 6 % fade in and 18 % fade out, clamped to ±0.85, tested for determinism
(`A/Tests/Editor/CombatVerbsTests.cs:104`).

### 5.2 Non-service helpers inside the scoped generators

`unity/tools/generate_combat_audio_20261119.py` (numpy + `ffmpeg`; importing it performs no network call, the API is
only reached through `city.generate` when `--generate` is passed, and `--procedural-only` exists, `:308,321`):

| Helper | Lines | Use |
| --- | --- | --- |
| `write(path, s)` | `:132-135` | mono 16-bit WAV at `RATE` 44,100 (`:33`, from `generate_elevenlabs_audio.py:24`) |
| `rms_db`, `peak_db` | `:138-139` | level checks |
| `lufs(samples)` | `:142-151` | EBU R128 integrated loudness and true peak through `ffmpeg -af ebur128=peak=true`. Writes a scratch file at `SOURCE/_measure.wav` (`:144`): `SOURCE` is `unity/staging/elevenlabs-audio/combat-20261119` (`:28`), so point it elsewhere first (the bench generator does: `gen_sfx.py:38`). |
| `event_lufs(x)` | `:154-158` | loudness of a short one-shot "as heard": four repeats with 0.5 s gaps, because a lone click is under the R128 400 ms gate. This is the project's comparison measure for one-shots. |
| `spectral`, `highpass`, `lowpass`, `low_shelf` | `:161-170` | zero-phase FFT filtering |
| `shape(x, limit, tau, fade_in)` | `:173-180` | hard length, exponential decay after 15 ms, 2 ms fade in, 12 ms fade out |
| `glue(x, target)` | `:183-197` | tanh soft saturation searched so RMS lands on a target with the peak at −3 dBFS |
| `trim`, `level(x, target_rms, peak_cap=-3)` | `:200-210` | edge trim with 3 ms / 25 ms fades; RMS target under a peak cap |
| `fit_lufs(x, target, cap=-3)` | `:213-226` | gain to an event-loudness target with a tanh limiter at −3 dBFS, at most 6 dB into the limiter |
| `roll_loop(seconds, seed)` | `:230-256` | a seamless loop built only from components periodic in the loop length (circular noise, integer-cycle tones): the way to make a seam-free hum or projection bed |
| `synth_click(seed, f, decay, body, length)` | `:259-265` | noise transient through two resonances plus an optional 140 Hz knock, levelled to −20 dBFS RMS |

`unity/tools/generate_pistol_audio.py` is service-driven end to end (every asset comes from `city.generate`, `:100`); its
non-service part is `glue` (`:64-83`) and the worst-case-sum rule: scale layer gains so the loudest variants summed and
aligned peak at −1.5 dBFS (`:108-122`). `generate_elevenlabs_audio.py:108-142` `master()` shows the original mastering
for one-shots: DC removal, trim to 1.5 % of peak with 4 ms lead and 50 ms tail, 4 ms fade in, 25 ms fade out, gain to a
target RMS but never above a −3 dBFS peak (`:132`); loops get a 150 ms linear overlap rotated into the body (`:113-119`).

### 5.3 Mastering levels on record

| Family | Target |
| --- | --- |
| September ElevenLabs one-shots | RMS target per sound (−20 dBFS click, trade, lattice open/link; −22 access denied), peak cap −3 dBFS (`generate_elevenlabs_audio.py:35-39,132`) |
| Trade click | peak −14 dBFS, imported without normalisation |
| Hit ticks | peak −4 / −3 / −3 dBFS, imported with normalisation, scaled 0.45 / 0.6 / 0.75 at play |
| Bench cues | event loudness −29 to −36 LUFS, `normalize: 0`; balance check that the loudest one-shots aligned stay under −1.5 dBFS (`art/steady_hands_bench_20261120/audio/README.md:40-41,52-57`) |
| Combat one-shots | event loudness −14.5 to −24 LUFS with a −3 dBFS soft cap (`generate_combat_audio_20261119.py:79-124,213-226`) |

### 5.4 The Codex example (`/home/teknetik/.codex/worktrees/lattice-interface/ao2/art/anchor_projection/build_audio.py`, 36 lines)

Stdlib only (`math`, `random`, `struct`, `wave`), 48 kHz mono 16-bit. One function `emit(name, duration, start, stop,
voltage)`: a glided sine with partials at 1.497× and 2.016×, plus low-passed noise with a fast decay as a "relay", under a
190/s attack and a `(1-x)^1.7` tail. Three clips: `Extend` 190 ms 215→515 Hz, `Retract` 125 ms 390→145 Hz, `Select`
78 ms 480→520 Hz. It writes straight into `Assets/AthenHill/Resources/Anchor/` (`:10`), writes no `.meta`, sets no level
target (the sum is written as is, peak roughly 0.5–0.75 of full scale), uses the same seed for every clip (`:14`), and has
no end fade beyond the tail curve. It differs from this repository's precedents on four points: folder (`Resources`),
no import settings, no loudness or peak target, no manifest. Treat it as an example of approach only.

### 5.5 What is available on this machine for doing it the same way

`python3` with `numpy 2.5.4` imports; `/usr/bin/ffmpeg` is present (needed for `lufs`/`event_lufs`); `sox` is not
installed. No Unity is needed to produce WAVs and `.meta` files.

## 6. Extension points worth building on

| Hook | Where | Why |
| --- | --- | --- |
| `GameSession.Cue(CitySoundCue)` + `SoundRequested` event | `A/Scripts/GameSession.cs:74-76` | The existing decoupled request channel: about 60 call sites in 13 files already raise it and any number of listeners may subscribe. A presentation-side listener can map cues to new sounds without touching the callers. |
| `GameSession.Changed` + `State` | `GameSession.cs:49,73` | How CityAudio detects open/close; `IsPersonalApp(state)` (`:716-718`) tells Anchor apps from other windows. |
| `GameSettings.Sound.effects` + `GameSettings.Changed` | `A/Scripts/GameSettings.cs:13,83,153` | The Effects slider contract; any new source must multiply by it and re-apply on `Changed`. |
| `CityAudio.confirmation.outputAudioMixerGroup` | `A/Scripts/CityAudio.cs:10`; scene `AthenHill.unity:241195` | The way existing code obtains the UI mixer group at runtime without a mixer reference (pattern at `FieldOrders.cs:128-130`). |
| `AssemblyAudioTable` + `AssemblyAudio` | `A/Scripts/Assembly/AssemblyAudioTable.cs:8-42`, `A/Scripts/Assembly/AssemblyAudio.cs:51-66` | A working event-id → clips table with variants, per-event volume and pitch range, same-event window, voice cap, Effects scaling, a `Log`/`Heard` record for tests, and silence when a clip is missing. The closest thing to the cue system a rebuilt interface needs. |
| `VoiceLimiter` | `A/Scripts/Combat/CombatAudio.cs:151-169` | Pure, tested limiter with an "essential" class; fits alerts vs. hover ticks. |
| `CombatAudio.PickIndex` / `Pick` | `CombatAudio.cs:34-48` | No-immediate-repeat variant choice, tested. |
| `CombatHud.PlayTick` | `A/Scripts/Combat/CombatHud.cs:319-329` | Example of a HUD-owned 2D source with spacing and a settings gate. |
| `WeatherAudio.Drive/Set` | `A/Scripts/Weather/WeatherAudio.cs:27-58` | Pattern for a driven loop: smoothed volume in unscaled time, start at a random offset, stop when silent, state duck, `State()` snapshot for QA. Fits a projection hum that follows the Anchor's open amount. |
| `CityAudioMix.TargetMusicDuck` | `CityAudio.cs:186-206` | The one place that decides which states soften music and weather. |
| `AudioClip.Create` runtime synthesis | `CombatAudio.cs:138-144` | A fallback that needs no asset or import; already tested for determinism. |
| Generator-written `.meta` with md5 GUIDs | `art/steady_hands_bench_20261120/audio/gen_sfx.py:50-90` | Fixes import settings and GUIDs without an Editor pass. |
| `NativeQa` audio snapshot | `A/Scripts/NativeQa.cs:204` | Counters and the full source list are already exported for native checks. |

## 7. Hazards

1. **Public fields `CityAudio.steps` and `CityAudio.confirmation` are used by other systems as mixer-group handles.**
   `PlayerCombat.Start` (`A/Scripts/Combat/PlayerCombat.cs:336-339`), `FieldOrders.Voice` (`A/Scripts/Orders/FieldOrders.cs:128-130`),
   `BarkDirector.Start` (`A/Scripts/Npc/BarkDirector.cs:77-78`), `GameSession.SpeakNode` (`A/Scripts/GameSession.cs:805`),
   `BenchVoice` (`A/Scripts/Assembly/BenchVoice.cs:76`). Removing, renaming or re-routing either source moves weapons,
   radio, barks and dialogue voices to another group or to none.
2. **`CityAudio` is expected to be unique.** `A/Tests/Editor/CharacterFeelTests.cs:72` does
   `All<CityAudio>(scene).Single()`; everything else uses `FindAnyObjectByType`.
3. **The cue enum is gameplay vocabulary.** `CitySoundCue.Trade`/`Unavailable` are raised from shops, crafting, loot,
   survival, terminals and world objects (section 2.3). Changing what those two clips are changes all of them at once;
   removing an enum member breaks about 60 call sites in 13 files.
4. **Opening the pack plays two sounds at once today** (click + 1.9 s `lattice-open` on a different source,
   `GameSession.cs:727-728`). A new Anchor raise sound added on top makes three unless the old pair is retired on purpose.
5. **A new AudioSource is visible to native checks through its mixer group.** `unity/tools/check_settings_options.py:89-94`
   asserts every source on SFX or UI has volume 0 with Effects at 0 and every Ambience source has volume 0 with Ambience
   at 0. `Hit feedback audio` (UI, fixed volume 1) already contradicts that, and `unity/tools/check_elevenlabs_audio.py:122`
   asserts exactly 8 sources, so these September checks are almost certainly stale; they were not run here.
6. **Counters are read by checks.** `ClickCount`, `TradeCount`, `UnavailableCount`, `TravelOpenCount`, `TravelLinkCount`
   appear in `unity/tools/check_elevenlabs_audio.py:138-159`, `unity/tools/check_ring_gate.py:87-90`,
   `unity/tools/audio_check.py:37` and in every `NativeQa` snapshot (`NativeQa.cs:204`). The property names are part of the
   snapshot JSON.
7. **Settings controls have stable names used by checks:** `mute-all`, `test-effect`, `next-track`, `reset-sound`,
   `master-volume`, `ambience-volume`, `effects-volume` (`unity/tools/check_settings.py:74-83`,
   `check_settings_options.py:84-96`), and the pause-menu `mute` and `resume` buttons (`unity/tools/city_loop_check.py:60`,
   `audio_check.py:39-40`). The SYSTEM rebuild keeps these or updates the checks.
8. **The sound preference shape is saved data.** `SoundOptions` field names (`master, music, ambience, effects, muted`)
   are the JSON in PlayerPrefs and the literal the QA launchers write (`lookbook.py:78`). Renaming a field silently
   resets players' volumes and un-mutes QA runs on Carl's desk.
9. **`normalize: 1` with `forceToMono: 1` is on most existing clips.** A quiet master imported with those settings will
   not stay quiet; the trade click and bench cues use `normalize: 0` for that reason (`unity/AUDIO.md:63`).
10. **`ElevenLabsAudioPass.Apply()` and `AudioSetup` are destructive re-installers.** `Apply` re-points
    `tradeConfirm` at the rejected ElevenLabs bell (`A/Editor/ElevenLabsAudioPass.cs:112`), resets the click source and
    re-imports with its own settings. Do not run it.
11. **Paused state defers the click** (section 4.2). A SYSTEM pause menu that expects audible button feedback while
    `AudioListener.pause` is true needs `ignoreListenerPause` set at runtime on its source; the Editor-set value does not
    survive in the scene.
12. **Apps do not pause time; menus do.** Sounds for the Anchor play at `timeScale 1` with the world audible; sounds for
    pause/settings/start play at `timeScale 0`. Anything timed with `Time.time`/`deltaTime` stalls in SYSTEM screens
    (the existing code uses unscaled time for ducking and tick spacing: `CityAudio.cs:120`, `CombatHud.cs:325`,
    `WeatherAudio.cs:34-35`).
13. **Music duck list is by state name.** Adding or renaming states without updating `TargetMusicDuck` changes the mix
    silently; `A/Tests/Editor/WorldAtmospherePolishTests.cs:47-55` pins Play, Dialogue, Stash, Rest, Map and Grid.
14. **`make_trade_click.py` writes to an absolute path in the main checkout** (`:10`), not this worktree.
15. **`generate_combat_audio_20261119.lufs` writes a scratch file under `unity/staging/…`** (`:144`) unless `SOURCE` is
    redirected.
16. **32 real voices.** Long tails on frequently fired interface cues (the 1.9 s `lattice-open` on every pack open) eat
    voices in a fight; interface priority is 100 against 40 for hit ticks.
17. **QA runs are muted, not silent in logic.** With `ATHEN_QA_MUTE=1` sources still play. A check that needs to prove a
    cue fired must read counters or `isPlaying`, not captured audio.
18. **ElevenLabs is on hold** (owner's instruction, also in this task): the `--generate` flags of the three scoped
    generators call the paid API and read the key from `.env` (`generate_elevenlabs_audio.py:56-65,72-105`). Running
    them without `--generate` only re-masters cached takes, but still rewrites committed WAVs.

## 8. What must not break

- **Every existing cue still fires for the same gameplay outcome.** The table in 2.3 is the list. Shops, hotbar use and
  assignment, loot, crafting, repair, survival warnings, terminals, caches and rewards must keep an audible "done" and
  "refused", following the Effects slider.
- **`GameSession.Cue`, `SoundRequested`, `CitySoundCue` and its four members** keep compiling for all current callers.
- **`CityAudio` stays a single component** with `session`, `steps`, `confirmation`, `travel`, `ambience`, `market`,
  `latticeHum`, `ringHum`, `music`, `footsteps`, the four cue clip fields, `PreviewEffect()`, `NextMusic()`,
  `CurrentTrack`, `MusicTransitions` and the five counters, because scene YAML, other scripts, the Settings panel and
  QA snapshots reference them by name.
- **`steps` stays on the SFX group and `confirmation` on the UI group**, since other systems copy those groups.
- **Mixer group names `Master`, `Ambience`, `SFX`, `UI`, `Music`** (`City.mixer`), which installers look up with
  `FindMatchingGroups` and QA reads as `group`.
- **Settings behaviour:** Master and Mute through `AudioListener.volume`; Music, Ambience and Effects sliders each
  changing what they change today; the saved `SoundOptions` JSON shape; the `…v1.QA.` namespace under `--athen-qa`;
  the control names in hazard 7.
- **Pause behaviour:** `AudioListener.pause` true only in `Paused`; Settings and the start screen keep audio running so
  "Test effects" and "Next track" are audible; music ducks to 0.65 in menus and 0.4 in the Grid and recovers.
- **Lattice Jack travel** (`Grid`): `lattice-open` on entering, no click on entering, `lattice-link` on selecting a
  node or arriving, the travel source stopped on leaving (`CityAudio.cs:158-160`). This is the physical terminal in the
  city, not the player's implant, and its sounds are separate from whatever the ocular HUD and wrist device get.
- **Lattice hum and Ring hum** positional loops at their world objects (Ambience).
- **Hit ticks:** three kinds, 50 ms spacing, kill always sounds, off with the hit-marker setting, `TicksPlayed` counter.
- **Bench cues** `asm.ui.glint/stage/job` and the rest of `AssemblyAudio` (covered by `A/Tests/Editor/AssemblyBenchTests.cs:74,380`).
- **Edit Mode tests that pin audio logic:** `WorldAtmospherePolishTests` (`CityAudioMix`, `:47-82`),
  `CombatAudioTests` (`VoiceLimiter`), `CombatVerbsTests:104` (`GenerateVerbSamples`), `CharacterFeelTests:72`
  (one `CityAudio`, its `footsteps` reference).
- **Dialogue voices, barks and radio lines** keep their routing: they depend on `CityAudio.steps` existing at `Start`.
- **No sound service at runtime or at build time**: every clip is a local asset or synthesised in code, and new clips
  are made with numpy as in section 5, not with ElevenLabs.
- **Reduced Motion** has no audio effect today; if new sounds are tied to animations that Reduced Motion removes, the
  feedback sound for the action itself must remain.
