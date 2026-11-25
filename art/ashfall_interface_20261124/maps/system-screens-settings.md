# Map: system screens and settings (current code)

NAME: system-screens-settings. Read-only map of the worktree `ashfall-interface` at commit `bca667dff`.
Nothing was run: every statement below comes from reading the files. Paths are repo-relative.
`A` = `unity/AthenHill/Assets/AthenHill`.

Files read in full: `A/Scripts/SettingsPanel.cs` (217 lines), `GameSettings.cs` (291), `Camera/PhotoMode.cs` (531),
`Camera/PhotoModeModel.cs` (200), `DeveloperTimeMenu.cs` (129), `Save/WardSaveGame.cs` (245), `Save/WardSaveData.cs` (97),
`CityHud.cs` (670), `GameSession.cs` (815), `GameInput.cs` (88), `HudPresentation.cs` (138), `UiNavigation.cs` (83),
`LatticePanelLayout.cs` (30), `A/UI/StartupMenu.uxml/.uss`, `PhotoMode.uxml/.uss`, `DeveloperTimeMenu.uxml/.uss`,
`A/Tests/Editor/ReducedMotionSettingsTests.cs`, `unity/tools/check_settings.py`, `check_settings_options.py`,
`check_startup_menu.py`. Read in part (as far as the questions needed): `A/UI/CityHUD.uxml`, `CityHUD.uss`,
`LatticeTerminal.uss`, `CityPanel.asset`, `Data/Controls.inputactions`, `NativeQa.cs`, `CityAudio.cs`,
`HudWindowLayout.cs`, `Camera/ShowcaseQa.cs`, `Journal/FreightFieldNotes.cs`, the scene file (grep only).

---

## 0. Where the brief is wrong or incomplete

1. **There is no pause-menu controller and no start-menu controller.** Both live inside `CityHud` (`A/Scripts/CityHud.cs`).
   The pause menu is eight buttons in `#pause-panel` (`A/UI/CityHUD.uxml:175`) bound in `CityHud.Start`
   (`CityHud.cs:110,132-135,142-143`). The start menu is the template `StartupMenu.uxml` instanced into the HUD document
   (`CityHUD.uxml:8,45`) and driven by `CityHud.StartNewGame`, `ShowNewGameConfirm`, `RefreshStartupSave`
   (`CityHud.cs:137-141,170-190`) and `Refresh` (`CityHud.cs:333-339,458-464`).
2. **Pause and Settings are not separate screens today.** They are two of about fifteen panels inside the one shared
   `#modal` in `#shade` (`CityHUD.uxml:46-51,175`), the same frame the pack, journal, shop, dialogue and map use. Splitting
   SYSTEM from ANCHOR means splitting that modal; the header, Close button, subtitle, notice line and footer are shared
   elements whose text `CityHud.Refresh` rewrites per state (`CityHud.cs:361-365,392-393`).
3. **The names already mean something else in the code.** The existing wrist device is called *Lattice*:
   `LatticeShell`, `LatticeModel`, `LatticeWristVisuals` ("the brief wrist check", `A/Scripts/Combat/LatticeWristVisuals.cs:7-8`),
   `CityState.Lattice` (window title "Processor", `CityHud.cs:423-427`), the F1 key (`DeviceHome`,
   `A/Data/Controls.inputactions:746-750`). There is also the world's *Lattice Jack* (`CityState.Grid`). Nothing is called
   Anchor. The Larger-text USS class is `lattice-large-text`. Renaming is a decision, not a find-and-replace.
4. **Tab does not open a device home today.** Tab toggles `CityState.Inventory` (the field pack) directly
   (`GameSession.cs:743-744`); F1 opens the device home (`GameSession.cs:736`).
5. **The start screen title is "ATHEN HILL", not "ASHFALL"** (`StartupMenu.uxml:8-10,27`).
6. **`check_settings.py` and `check_settings_options.py` are stale** (evidence folder dated 8 Sep 2026, before the start
   menu of 26 Sep). Details in section 8.

---

## 1. Every setting

### 1.1 Storage

All settings are in Unity `PlayerPrefs`, never in the save file. `GameSettings` (`A/Scripts/GameSettings.cs`, execution
order -100, line 72) owns four JSON blobs under the prefix `AthenHill.Settings.v1.` (line 87). In a development build
started with `--athen-qa` the prefix becomes `AthenHill.Settings.v1.QA.` (line 100), so QA runs do not touch the
player's settings. Missing or unparsable keys fall back to the class defaults (`Read<T>`, lines 141-145); a missing JSON
field keeps its C# initialiser (JsonUtility), which is how new fields have been added without migration.

`GameSettings.Changed` (line 83) fires after every save or video-draft edit. Subscribers:
`GameSession.SettingsChanged` (`GameSession.cs:39,119`, which re-raises `session.Changed`, so the whole HUD refreshes),
`CityAudio.ApplyLevels` (`CityAudio.cs:49`), `SettingsPanel.Refresh` (`SettingsPanel.cs:118`), `BarkDirector.OnSettings`
(`A/Scripts/Npc/BarkDirector.cs:84`).

The settings window is built entirely in C# by `SettingsPanel` into the empty host `#settings-panel`
(`CityHUD.uxml:50`); there is no settings UXML. Three tabs: `sound-tab`, `video-tab`, `controls-tab`
(`SettingsPanel.cs:36-38`) over pages `sound-page`, `video-page`, `controls-page` (43-45).

### 1.2 Sound tab (PlayerPrefs key `…Sound`, class `SoundOptions`, `GameSettings.cs:10-15`; saved at once by `SaveSound`, 147-154)

| Field | Type | Default | Control (element name, `SettingsPanel.cs` line) | Affects |
|---|---|---|---|---|
| `master` | float 0-1 | 1 | `SliderInt` `master-volume` 0-100 (47) | `AudioListener.volume` (`GameSettings.cs:173`) |
| `muted` | bool | false | `Toggle` `mute-all` (48); also pause button `mute` (`CityHud.cs:142` → `GameSession.ToggleMute`, `GameSession.cs:791`) | `AudioListener.volume = 0` (`GameSettings.cs:173`); mirrored to `session.muted` (`GameSession.cs:39`) |
| `music` | float | 0.5 | `music-volume` (49) | `CityAudio.ApplyMusicLevels` (`CityAudio.cs:89`) |
| `ambience` | float | 1 | `ambience-volume` (50) | `CityAudio.cs:79`, `Weather/WeatherAudio.cs:29` |
| `effects` | float | 1 | `effects-volume` (51) | `CityAudio.cs:80`, NPC voices `NpcAgent.cs:53` and `GameSession.cs:39`, barks `BarkDirector.cs:93,224`, `Berms/FreightPresentation.cs:128`, bench audio `Assembly/AssemblySession.cs:196` |

Each slider has a value label `<name>-value` that prints `n%` (`SettingsPanel.cs:132,173`). Buttons, not settings:
`next-track` (63), `test-effect` (64), `reset-sound` (65). Label `current-track` shows the playing track (60, 213).

Under the heading "Accessibility" on the same tab:

| Setting | Type | Default | Control | Persisted |
|---|---|---|---|---|
| Reduced motion | bool | the scene-authored `GameSession.reducedMotion` (false, `Scenes/AthenHill.unity:553027`) until the player chooses | `Toggle` `settings-reduced-motion` (54); also pause button `reduced-motion` (`CityHud.cs:142`) | PlayerPrefs int `<prefix>ReducedMotion` (`GameSettings.cs:179-184`); read in `GameSession.Awake` (`GameSession.cs:28`) |
| Bark captions | bool | true | `Toggle` `bark-captions` (57) | PlayerPrefs int `AthenHill.Settings.v1.BarkCaptions`, owned by `BarkDirector.CaptionsEnabled` (`Npc/BarkDirector.cs:22,48-51`). **No QA prefix.** |

### 1.3 Controls tab

`ControlOptions` (`GameSettings.cs:18-31`), key `…Controls`, saved at once by `SaveControls` (155-161):

| Field | Type | Default | Control (line) | Affects |
|---|---|---|---|---|
| `sensitivity` | int percent, 25-300 | 100 | `SliderInt` `mouse-sensitivity` (68) | `FollowCamera.cs:98`, `Camera/PhotoMode.cs:255` |
| `invertY` | bool | false | `Toggle` `invert-mouse-y` (69) | `FollowCamera.cs:99`, `PhotoMode.cs:257` |
| `cameraShake` | int percent, 0-100 | 100 | `SliderInt` `camera-shake` (72) | `Combat/CameraImpulse.cs:61`; Reduced Motion forces 0 (`CameraImpulse.cs:50,60`) |
| `hitMarkers` | bool | true | `Toggle` `hit-markers` (73) | `Combat/CombatHud.cs:309` |

`InterfaceOptions` (`GameSettings.cs:35-45`), key `…Interface`, saved at once by `SaveInterface` (163-169):

| Field | Type | Default | Control (line) | Affects |
|---|---|---|---|---|
| `conversationCamera` | bool | true | `Toggle` `conversation-camera` (76) | static `ConversationCamera.Enabled` (`GameSettings.cs:172`, `Camera/ConversationCamera.cs:15,83`); also decides the lower-third dialogue layout (`CityHud.cs:517`) |
| `mode` | int, 0 Full / 1 Adaptive | 1 (Adaptive) | `DropdownField` `interface-mode`, choices `Full`, `Adaptive` (78) | `CityHud.Mode` (`CityHud.cs:58`) → `AdaptiveHudModel` (`HudPresentation.cs:91-137`); minimap fade (`Map/MinimapView.cs:99`). Any value other than 0 reads as Adaptive (`GameSettings.cs:44`) |
| `largeText` | bool | false | `DropdownField` `interface-text-size`, choices `Compact`, `Larger` (79) | USS class `lattice-large-text` on the document root (`CityHud.cs:330`) |
| `minimapHeadingUp` | bool | false | `DropdownField` `minimap-orientation`, `North-up` / `Heading-up` (81) | `Map/MinimapView.cs:109-127` |
| `minimapZoom` | int 0-2 | 1 | `DropdownField` `minimap-zoom`, `Close · 48 m` / `Standard · 86 m` / `Wide · 144 m` (82) | `InterfaceOptions.MinimapWidthMetres` (`GameSettings.cs:41`) → `MinimapView.cs:108` |

Also on this tab:

| Setting | Type | Default | Control | Persisted |
|---|---|---|---|---|
| Brann's guidance | bool | true | `Toggle` `bench-guidance` (77) | PlayerPrefs int `AthenHill.Settings.v1.BenchGuidance`, owned by `BenchTutor.Enabled` (`Assembly/Tutor/BenchTutor.cs:21-28`). **No QA prefix.** |

`reset-controls` (88) resets `ControlOptions` **and** `InterfaceOptions`; it does not reset Reduced motion, Bark
captions or Brann's guidance.

The "Keys" block is one hard-coded label (`SettingsPanel.cs:86`). **Keys are not rebindable.** The text lists WASD,
Shift, Space, E, Tab, J, 1, 2, 3–0, mouse buttons, G, wheel, R, Esc; it omits M (map), L (slate), F1 (device), P (photo
mode), C/V/Q/X/Z. The pause panel carries a second hard-coded key list (`CityHUD.uxml:175`, class `controls-copy`).

### 1.4 Video tab (`VideoOptions`, `GameSettings.cs:47-69`, key `…Video`)

Video is the only group with a draft: edits go to `GameSettings.Draft` (`Edit`, 242-247), **Apply video** starts a
15-second preview (`ApplyVideo`, 250-261), **Keep changes** writes PlayerPrefs (`KeepVideo`, 262-268), **Revert · Esc**
or the timeout restores (`RevertVideo`, 269-275; timeout in `Update`, 277, on `Time.realtimeSinceStartup` so it runs at
time scale 0). "Saved video is always the last confirmed setup. Previews never reach disk." (line 71).

| Field | Type | Default | Control (line) | Applied by (`GameSettings.cs`) |
|---|---|---|---|---|
| `width`, `height` | int | first run: the current `Screen` size (111); class default 1920 × 1080 | `DropdownField` `resolution` (91), list from `Resolutions()` (186-196) | `Screen.SetResolution` (210); clamp 800 × 600 to display max (199-200) |
| `windowMode` | int 0/1 | 0 Windowed, or 1 when launched fullscreen (111) | `window-mode`: `Windowed`, `Fullscreen (borderless)` (93) | `FullScreenMode.Windowed` / `FullScreenWindow` (210) |
| `preset` | int 0-3 | 2 (High) | `graphics-preset`: `Low`, `Medium`, `High`, `Custom` (96) | `UsePreset` (60-68): Low = 75 %, shadows 1, SMAA, half textures, no post; Medium = 100 %, shadows 2, SMAA; High = 100 %, shadows 3, TAA |
| `renderPercent` | int 50-100 | 100 | `SliderInt` `render-scale` (97) | URP `renderScale` (215). **3D only; the UI Toolkit overlay is not scaled.** |
| `shadows` | int 0-3 | 3 | `shadow-quality`: `Off`, `Low`, `Medium`, `High` (98) | shadow distance 0/45/90/150 m, cascades 2/2/3/4, map 2048/4096 (218-223) |
| `antiAliasing` | int code | 32 (TAA) | `anti-aliasing`: `Off`, `SMAA`, `Temporal (TAA)`, `2× MSAA`, `4× MSAA`, `8× MSAA` (99); codes `{1,16,32,2,4,8}` (56) | MSAA count on the pipeline (216), SMAA/TAA on each camera (229-235) |
| `textureLimit` | int 0-2 | 0 | `texture-quality`: `Full`, `Half`, `Quarter resolution` (100) | `QualitySettings.globalTextureMipmapLimit` (225) |
| `postProcessing` | bool | true | `Toggle` `post-processing` (101) | `renderPostProcessing` on every cached camera (233) |
| `vSync` | bool | false | `Toggle` `v-sync` (104) | `QualitySettings.vSyncCount` (226) |
| `frameLimit` | int | 60 | `frame-limit`: `Unlimited`, 30, 60, 90, 120, 144, 165, 240 fps (105; list at 86); disabled while VSync is on (`SettingsPanel.cs:198`) | `Application.targetFrameRate` (227) |

Any change to render scale, shadows, anti-aliasing, textures or post-processing sets `preset = 3` (Custom) (`Edit(…, true)`, 245).
Buttons: `reset-video` (110), `discard-video` (111), `apply-video` (112), `revert-video` (116), `keep-video` (117).
Labels: `settings-status` (108), `video-countdown` (114). The action row `video-actions` shows only on the Video tab
(`SettingsPanel.cs:202`); `video-confirmation` replaces it during a preview. While previewing, the tabs and the scroll
view are disabled (`SettingsPanel.cs:149,201`).

Two facts that bite a rebuild:

- `GameSettings.Start` clones the URP asset and installs the clone as the quality level's pipeline (120-127). Runtime
  code that wants pipeline values must use `GameSettings.Pipeline` (85).
- `GameSettings.Start` caches `FindObjectsByType<UniversalAdditionalCameraData>()` **once** (128-130). A camera created
  later (for example a hologram or UI camera) is not given the anti-aliasing or post-processing setting and is not
  restored in `OnDestroy` (279-289).

### 1.5 Other persisted interface state that is not on the Settings screen

| What | Where | Key |
|---|---|---|
| Dragged HUD and window positions | `HudWindowLayout` (`A/Scripts/HudWindowLayout.cs:26-28,95-99,195-197`) | `AthenHill.HudLayout.v1.<id>` (QA prefix `…v1.QA.`). Ids registered in `CityHud.cs:73-74,156`: `identity`, `compass`, `objective-box`, `chat`, `notice`, `radio`, `modal`, `quickbar`, `top-actions`, `interaction`, `key-hints`, `nametag-<npc id>`; the minimap attaches itself (`CityHud.cs:116`) |
| Bench legend seen | `Assembly/AssemblySession.cs:214-215` | `athen.assembly.legendSeen` |
| Field Slate "Online help" | `Slate/SlatePanel.cs:15,68-69` | `slate.online` |

---

## 2. Accessibility

### 2.1 Reduced Motion

One boolean, `GameSession.reducedMotion` (`GameSession.cs:45`). Restored in `Awake` (28), toggled only through
`ToggleReducedMotion` (792), which saves and raises `session.Changed`. It is **not** part of `GameSettings.Changed`.
Consumers read `session.reducedMotion` every frame; none cache it. Every consumer found (grep over `A/Scripts`):

| Consumer | path:line | What it does when on |
|---|---|---|
| Lattice boot sequence | `GameSession.cs:682` | minimum boot time 1 s instead of 3.8 s |
| Boot HUD staging | `CityHud.cs:542` | all HUD panels appear at once |
| Boot log lines | `LatticeShell.cs:338` | all lines at once |
| Lattice Jack tunnel rings | `CityHud.cs:481` | not shown |
| Adaptive HUD fades | `CityHud.cs:588`, `HudPresentation.cs:63,130` | cut instead of fade |
| Minimap fade | `Map/MinimapView.cs:99`, `HudPresentation.cs:73-77` | cut |
| Wrist-device check animation | `Combat/LatticeWristVisuals.cs:64,107` | skipped |
| Fabricator progress bar | `Crafting/FabricatorPanel.cs:201` | steps of 10 % |
| Follow camera FOV kick | `FollowCamera.cs:124-128,162-172` | none |
| Conversation camera | `Camera/ConversationCamera.cs:90` | cuts |
| Camera shake | `Combat/CameraImpulse.cs:50,60,221`; `Combat/CombatFeel.cs:128` | off |
| Strafe roll, weapon sway, low-vitality pulse, hit-marker pop | `Combat/CombatFeel.cs:80-82,137-139,146-151,206-209` | off or steady |
| Damage flash | `Combat/CombatHud.cs:214-215` | faster, dimmer |
| Hit markers, damage direction | `Combat/CombatHud.cs:332,359` | no scale pop |
| First-person view model | `Combat/FirstPersonViewModel.cs:119` | reduced motion |
| Third-person weapon pose | `Combat/PlayerWeaponPose.cs:160` | reduced |
| Recoil kick to the camera | `Combat/PlayerCombat.cs:839` | none |
| Combat effects | `Combat/CombatFx.cs:35`, `Combat/FxBurst.cs:41-50` | optional particle systems skipped |
| Droid bolts | `Combat/DroidBolt.cs:134` | reduced |
| Droid sparks and motion | `Combat/FeralDroid.cs:588,662,684,839` | reduced |
| Berms danger ash | `Combat/BermsDangerAtmosphere.cs:121-127,248` | emission quartered, capped |
| Burn zones | `BurnZones/BurnZone.cs:66` | `Reduced` flag for zone effects |
| Salvage glow and motes | `Loot/SalvageCache.cs:58,79`, `Loot/SalvageNode.cs:77` | no pulse, no motes |
| Freight cart | `Berms/FreightPresentation.cs:148` | jumps to the end |
| NPC facing | `NpcAgent.cs:89` | snaps |
| Ambient life (smoke, embers) | `AmbientLife.cs:62` | stopped |
| Atmosphere drift | `CityAtmosphere.cs:32` | reduced |
| Windborne dust | `WindborneDust.cs:39` | reduced |
| Fire flicker | `FireFlicker.cs:20` | steady |
| Electric arcs | `ElectricArc.cs:27` | reduced |
| Ridge birds, wind sleeve, aquifer wind drive | `RidgeBirdMotion.cs:22`, `GateWindSleeve.cs:22`, `AquiferWindDrive.cs:20` | stopped |
| Day/night clock speed | `CityTimeOfDay.cs:30,96,258-278`; `DayNightLightingProfile.cs:102-105` | speed capped at 1×, slower easing, no dust or wind boost |
| Reflection probe cadence | `CityTimeReflections.cs:111` | follows the capped clock |
| Weather | `Weather/WeatherDirector.cs:44,121,137,250` | slower easing |
| Steady Hands bench | `Assembly/AssemblySession.cs:136,208,339,410,430,675,907,992`; `AssemblyCameraRig.cs:39,60,123-171`; `AssemblyVerbs.cs:15,279,360,521,631,650,736,778`; `AssemblyFeedback.cs:30,50` | camera cuts, no nudges, no buzz or tilt, no depth of field |
| Developer time menu status text | `DeveloperTimeMenu.cs:108` | "Reduced motion limits playback to 1×." |

Controls that set it: Settings › Sound › Accessibility (`SettingsPanel.cs:54`) and the pause button
(`CityHud.cs:142`; its text "Reduced motion: On/Off" is written at `CityHud.cs:393`). Many native checks toggle it
through the pause button by name (section 8).

Test: `A/Tests/Editor/ReducedMotionSettingsTests.cs` (4 tests). It sets the **private field `prefix`** of
`GameSettings` by reflection (line 33) and invokes the **private `GameSession.Awake`** by reflection on an inactive
object (line 73). It asserts: an unset preference returns the scene default and writes nothing (39-45); explicit on and
off survive a new `GameSettings` (48-54); the QA key cannot change the normal key (57-64); the session restores before
`Start`, and `ToggleReducedMotion` saves and raises `Changed` exactly once (67-81).

### 2.2 Larger Text: the mechanism

`InterfaceOptions.largeText` → on every `CityHud.Refresh` the document root gets or loses the class
`lattice-large-text` (`CityHud.cs:330`). There is no scale factor; the class only matters where a stylesheet has a
`.lattice-large-text …` rule. Today those rules are:

- `A/UI/LatticeTerminal.uss:161-162` (dialogue text and buttons 24 px, body copy 22 px), `232-234` (merchant rows),
  `299-300` (journal text; settings rows, fields and notes 22 px), `323-324` (objective, log, radio 21 px; key hints),
  `338-340` (locker and loot tiles), `350` (item facts)
- `A/UI/LatticePack.uss:110-113` (pack ledger, stats, item description 22 px)
- `A/Resources/LatticeShell.uss:27` (device home)
- `A/Resources/WorldMap/WorldMap.uss:100-102` (minimap and map text)

Not covered by any rule: the start menu, the pause buttons, the photo panel, the developer panel, compass, vitals,
hotbar, nametags, bark captions. It takes effect at once because `SaveInterface` raises `GameSettings.Changed`, which
reaches `CityHud.Refresh` through `GameSession.SettingsChanged` (`GameSession.cs:39`).

A second, automatic mechanism does a similar job: the root class `small-window` (section 6) raises many font sizes
when the window is small.

### 2.3 Interface scale

**None.** There is no UI scale setting, slider or field anywhere (grep for uiScale, ui scale, interfaceScale, hudScale,
textScale, fontScale over `A/Scripts`, `A/UI`, `A/Resources`: no hits). Scaling is automatic only (section 6). The
brief's "Support accessibility and UI scaling" has no existing setting to build on beyond `largeText`.

### 2.4 Interface mode

`InterfaceMode { Full = 0, Adaptive = 1 }` (`HudPresentation.cs:9`), default Adaptive. In Adaptive, `AdaptiveHudModel`
fades Identity, Field Notes, Log and Key Hints after `quietSeconds` (6 s, `HudPresentation.cs:95`; scene value
`Scenes/AthenHill.unity:254424`); Hotbar and Compass never fade on their own (105). Windows, combat (weapon drawn or
hurt within `hurtHoldSeconds`, `CityHud.cs:56,587`) and Left Alt hold every panel up (114, 123). A lower-third dialogue
hides every panel in both modes (112). `CityHud.UpdatePanels` feeds it (`CityHud.cs:537-603`) and writes inline
`opacity` and `visibility` on the element groups in `panelElements` (`CityHud.cs:80-85`). The model is pure and tested
(`A/Tests/Editor/InterfacePresentationTests.cs:73-154`).

### 2.5 Captions

- **Bark captions** (passing lines): toggle, default on (section 1.2). Lines with no voice take are skipped when
  captions are off (`Npc/BarkDirector.cs:212-214`). View: `#bark-caption` (`CityHUD.uxml:28`, `Npc/BarkCaptionView.cs`).
- **Conversations** always show their text (`SettingsPanel.cs:58`); there is no switch.
- **Radio lines** always show as text in `#radio` (`CityHud.cs:341-343`).
- No caption size, background or speaker-colour options.

### 2.6 Colour vision

**Nothing.** No colour-blind mode, palette switch or high-contrast option (grep for colourblind, colour vision,
deuter, protan, tritan, high contrast: no hits).

---

## 3. The pause menu

### 3.1 Structure

`#pause-panel` is a child of `#modal-scroll` in `#modal.panel` in `#shade` (`CityHUD.uxml:46-51,175`). It is shown only
when `session.State == CityState.Paused` (`CityHud.cs:355`). In order:

| # | Element name | Text | Action | Bound at |
|---|---|---|---|---|
| 1 | `resume` | "Return to the city" | `session.Close()` | `CityHud.cs:110` |
| 2 | `reset` | "Return to East Gate" | `session.ResetPlayer()` (`GameSession.cs:790`: closes, then expedition step-back or gate) | `CityHud.cs:110` |
| 3 | `settings-button` | "Settings · Sound, video and controls" | `session.Open(CityState.Settings)` | `CityHud.cs:135` |
| 4 | `mute` | "Mute audio" / "Unmute audio" (`CityHud.cs:393`) | `session.ToggleMute()` | `CityHud.cs:142` |
| 5 | `reduced-motion` | "Reduced motion: On/Off" (`CityHud.cs:393`) | `session.ToggleReducedMotion()` | `CityHud.cs:142` |
| 6 | `reset-ui` | "Reset UI positions" | `windowLayout.Reset()` + notice | `CityHud.cs:143` |
| 7 | `credits-button` | "Credits and licences" | `session.Open(CityState.Credits)` | `CityHud.cs:132` |
| 8 | `quit` | "Quit game" | `Application.Quit()`; hidden in the Editor | `CityHud.cs:134` |
| 9 | label `.controls-copy` | the key list | none | `CityHUD.uxml:175` |

Shared frame while paused: title "City paused", subtitle "Take your time. The hill will be here." (`CityHud.cs:393`);
`close` reads "Close · Esc" (`CityHud.cs:362`); footer "WARD  /  TIR" and "Tab · Select     Enter · Confirm"
(`CityHud.cs:363-364`). Default keyboard focus on opening is the **`close`** button, not `resume`
(`CityHud.cs:459-464`). Tab and Shift+Tab cycle only inside the modal (`GuardNavigation`, `CityHud.cs:200-211`;
`UiNavigation.TabStops`, `UiNavigation.cs:55-71`). There is **no "return to main menu"**: `HasStarted` never goes back
to false, so the start screen appears once per process.

### 3.2 Ways in and out

- In: Esc in play (`GameSession.cs:154`), HUD button `pause-button` (`CityHUD.uxml:24`, `CityHud.cs:132`), key-hint
  button `hint-pause` (`CityHUD.uxml:43`, `CityHud.cs:133`), and the developer time menu (section 5.2).
- Out: Esc, `close`, `resume` → `Close()` → `Play` (`GameSession.cs:788`).
- The game is deliberately **not** paused on focus loss (`GameSession.cs:139-142`).
- Esc is `UI/Cancel` (`Controls.inputactions:724-728`) read through `GameInput.Cancel` (`GameInput.cs:43`), which is
  withheld while photo mode is on, for one frame after it closes, and while `MenuPopupOpen` says a popup is open.

### 3.3 What each state does (all in one line: `GameSession.SetState`, `GameSession.cs:806`)

| State | `Time.timeScale` | `AudioListener.pause` | Gameplay input map | Cursor | `player.Blocked` |
|---|---|---|---|---|---|
| `Play` | 1 | false | on | locked, hidden (Left Alt frees it) | false |
| `Paused` | **0** | **true** | off | free | true |
| `Settings` | **0** | false (so volume changes are heard) | off | free | true |
| `MainMenu` | **0** | false (menu music plays) | off | free | true |
| `Credits` | 1 | false | off | free | true |
| `Inventory`, `Journal`, `Map`, `Slate`, `Lattice` (the personal apps, `GameSession.cs:716-718`) | **1 (the world keeps running)** | false | off | free | true |
| `Dialogue`, `Shop`, `Grid`, `Fabricator`, `Stash`, `Rest`, `Loot`, `LatticeBoot`, `Assembly` | 1 | false | off (`Assembly` then enables the Bench map) | free | true |
| Photo mode (state stays `Play`) | 0, set by `PhotoMode` (`PhotoMode.cs:149-151`) | false | off; Photo map on | locked | false |

So the answer to the brief's "does opening the device pause the game": **today it does not.** Time runs, the player
cannot move, gameplay input is off.

Other effects of pausing:

- `input.SetGameplay(false)` clears queued jump and dodge and unlocks the cursor (`GameInput.cs:85`). The `UI` map
  (Cancel, Map, DeviceHome) stays enabled always (`GameInput.cs:65`).
- HUD: `#hud` is disabled (`CityHud.cs:336`), `#shade` is shown (340), HUD elements are made unfocusable (`HudUnfocusable`, 193-198).
- Music: `CityAudio.Update` skips its music logic while `AudioListener.pause` (`CityAudio.cs:117`); in Settings the
  music ducks to the dialogue level instead (`CityAudio.cs:200-201`).
- A confirmation click plays on every state change except into the Lattice Jack (`CityAudio.cs:158-159`).
- Barks: cancelled on any state change except to Paused or Settings (`Npc/BarkDirector.cs:125`).
- Notice timer keeps counting on unscaled time; the radio queue counts only in play (`GameSession.cs:169-170`).
- Autosave still runs (`WardSaveGame.LateUpdate`, `WardSaveGame.cs:104`).
- `GameSession.OnDestroy` resets `Time.timeScale = 1`, `AudioListener.pause = false`, `AudioListener.volume = 1` (`GameSession.cs:138`).

### 3.4 Settings as a child of pause

`Open(CityState.Settings)` (`GameSession.cs:785-786`) records where to return: `MainMenu` when opened from the start
menu, otherwise `Paused` (even if opened from play). It calls `Settings.BeginEdit()` (`GameSettings.cs:237-241`).
`Close()` in Settings (`GameSession.cs:788`): if a video preview is running, Esc **reverts and stays**; otherwise
`EndEdit()` (flushes PlayerPrefs, `GameSettings.cs:276`) and returns. An open dropdown swallows Esc: `CityHud.PopupOpen`
looks for `.unity-base-dropdown__container-outer` on the panel's visual tree (`CityHud.cs:291`) and
`MenuPopupOpen` covers that frame and the next (`CityHud.cs:89,476`). In Settings the modal gets the class
`settings-modal`, `#modal-scroll` is hidden and `#settings-panel` shown (`CityHud.cs:359-360`); title "Settings",
subtitle "Sound and video · Make the city your own" (392); `close` reads "Back · Esc" or "Revert · Esc" (362).
`ModalScope` returns null for Settings, so the fields manage Tab themselves (`CityHud.cs:220`); arrow keys on the tab row
are handled in `SettingsPanel.NavigateTabs` (`SettingsPanel.cs:152-171`).

### 3.5 Credits quirks

Credits (`#text-panel`, `CityHUD.uxml:176`, text from `CityCatalog.credits`, `CityHud.cs:421`) opens from pause but is
its own state: **time resumes** while it is open (not in the time-scale-0 list) and closing it returns to **Play**, not
to Paused (`GameSession.cs:788`).

---

## 4. The start menu and the Continue summary

### 4.1 Markup

`A/UI/StartupMenu.uxml` (30 lines), instanced as `startup-instance` between `#hud` and `#shade` (`CityHUD.uxml:45`):

- `startup-screen` (3) → `startup-backdrop` (4, image `UI/MenuArt/WardArrival-v1.png`, `StartupMenu.uss:4`) and `startup-content` (5).
- Header "TIR  /  WARD" (6); eyebrow "THE OASIS CITY", title "ATHEN" / "HILL", rule, "A place to begin again." (8-12).
- `startup-actions` (13): `continue-game` with label "Continue" and detail label `continue-summary` (14);
  `start-game` with label `start-game-label` (15); `startup-settings` (16).
- `new-game-confirm` (18-25): title, `new-game-confirm-text`, buttons `confirm-new-game` and `cancel-new-game`.
- Footer: "Tab · Select     Enter · Confirm", rule, "WARD  /  ATHEN HILL" (27).

Styles in `StartupMenu.uss`: `#startup-screen { display: none }` (3) and `#continue-game { display: none }` (37) by
default; `.small-window` variants (27-31, 40, 45); `.startup-settings #shade` lighter shade (32). Menu art import rules
are enforced by `A/Editor/StartupMenuArtImporter.cs:8-20` for anything under `UI/MenuArt/`.

### 4.2 Flow

1. `GameSession.Start` ends with `SetState(CityState.MainMenu)` (`GameSession.cs:135`): time scale 0, gameplay input off.
2. `CityHud.Refresh`: `startup = !session.HasStarted` (`CityHud.cs:333`). While true: `SetMenuCamera(true)` sets the
   world camera's culling mask to 0 and clear flags to solid colour (`CityHud.cs:283-289`), so the city is not drawn
   behind the opaque art; `#hud` hidden (336); `#startup-screen` shown (337); `#startup-content` shown and enabled only
   in `MainMenu` (337-338).
3. On entering `MainMenu`: `RefreshStartupSave()` (`CityHud.cs:182-190,458`) reads `saveGame.HasSave`; shows
   `continue-game` only with a save; sets the New Game label ("New Game" with a save, "Start Game" without); gives
   `start-game` the class `arrival-primary` only without a save; fills `continue-summary`; hides the confirmation.
   Focus goes to `continue-game` when a save exists, else `start-game` (`CityHud.cs:459-464`).
   `continue-game` is disabled until `saveGame.Ready` (`CityHud.cs:477`).
4. **Continue** → `WardSaveGame.Continue()` (`CityHud.cs:138`, `WardSaveGame.cs:182-208`).
5. **Start Game / New Game** → `StartNewGame()` (`CityHud.cs:170-174`): with a save, show the confirmation in place of
   the actions (`ShowNewGameConfirm`, 176-180; focus on `cancel-new-game`; Esc cancels, 141); otherwise
   `saveGame.NewGame()` if ready, else `session.StartGame()`.
6. **Confirm** → `saveGame.NewGame()` (`WardSaveGame.cs:210-220`): copies the save to `ward-save.previous.json`,
   starts, writes a fresh save.
7. **Settings** → `session.Open(CityState.Settings)` (`CityHud.cs:137`); the root gets class `startup-settings`
   (`CityHud.cs:339`); Esc returns to `MainMenu`.
8. `GameSession.StartGame()` (`GameSession.cs:658-674`): sets `HasStarted`; if the device's boot has not been seen, the
   app is playing and this is not a plain `--athen-qa` run, state becomes `LatticeBoot`; otherwise `Play`.
   The boot ends after 3.8 s (1 s with Reduced Motion) or on a key or click after 0.18 s, once nothing is held
   (`UpdateLatticeBoot`, 676-685). During the boot the HUD panels appear in stages (`CityHud.cs:540-557`) and
   `LatticeShell` prints boot lines (`LatticeShell.cs:292,336-343`). **Continue never shows the boot**
   (`LatticeModel.Restore(state, continuing: true)` sets `BootSeen`, `LatticeModel.cs:179-181`, called from
   `WardSaveGame.cs:164`). QA runs skip it unless `--athen-lattice-boot` is passed (`GameSession.cs:663`).
9. Esc, movement and jump do nothing on the menu (`Close()` returns in `MainMenu`, `GameSession.cs:788`).

### 4.3 The Continue summary

`WardSaveGame.Summary()` (`WardSaveGame.cs:232-243`) reads and parses the save file from disk each time it is called
(only from `RefreshStartupSave`). It returns one line:

- no save: `null`;
- unreadable: "The saved game cannot be read; Continue starts a new game.";
- otherwise `progress · <credits> cr · saved <d MMM HH:mm local>`, where progress is
  `Field order i/N · <title>`, or "Free hunting in the Outer Berms" past the last order, or "Outer Berms primer", or
  "Arrived at East Gate";
- then `FreightFieldNotes.Resume` (`A/Scripts/Journal/FreightFieldNotes.cs:40-61`) replaces the whole line with
  `<latest discovery source> · <lead>` when the save holds freight-investigation discovery flags, falling back to the
  line above.

Pinned by `A/Tests/Editor/SaveGameTests.cs:190` (`StartsWith("Field order n/N · Plate Carrier · 37 cr")`) and `:241`
(`Contains("cannot be read")`). The summary shows no play time, location, level or screenshot; none of those are saved.

---

## 5. Photo mode and the developer time menu

### 5.1 Photo mode (`A/Scripts/Camera/PhotoMode.cs`, model in `PhotoModeModel.cs`)

**Opening.** `Gameplay/PhotoMode` = P (`Controls.inputactions:609-613`), polled at `PhotoMode.cs:110`. Only from plain
play: `CanOpen` (102-103) requires `HasStarted`, `State == Play`, gameplay input on, no fixed review camera, no popup.
QA can open it with the bridge command `photoMode` (`NativeQa.cs:110`, `Camera/ShowcaseQa.cs:47-53`).

**What it changes, all recorded in a `RestoreLedger` and undone in reverse on close** (`PhotoMode.cs:141-207`;
`PhotoModeModel.cs:181-199`): time scale → 0 (149-151); input map Gameplay → Photo (153-154); camera transform and field
of view (156-158); the base camera's overlay stack is emptied, so first-person arms and anything else on overlay cameras
disappear (160-167); colonist renderers (172-177); time of day (179-185); a transient post volume at priority 1001
(187-188); the interface (190); the panel (191-192). It also suspends the conversation camera (147) and sets
`PhotoMode.Active` and `CinematicCamera.PhotoActive` (144).

**While open.** `GameSession.Update` returns at its first line (`GameSession.cs:146`): no pause, pack, journal,
hotbar or notice timers. If the session leaves `Play` or the photo map is disabled, photo mode closes itself (114).
Other readers of `PhotoMode.Active`: `CityHud.cs:517`, `Combat/CombatHud.cs:222`, `Combat/LatticeWristVisuals.cs:64,107`,
`Map/MinimapView.cs:58`, `Map/LatticeSensors.cs:56`.

**Panel.** Hosted **inside the HUD's own UIDocument root** as a child named `photo-mode` (`EnsurePanel`, 330-367),
from `UI/PhotoMode.uxml` (scene reference `Scenes/AthenHill.unity:622093`) or built in code as a fallback (338-349).
`#photo-panel.panel` sits top right, 452 px wide (`PhotoMode.uss:4`). Rows come from the enum `PhotoRow`
(`PhotoModeModel.cs:8`), one element `photo-row-<Row>` each (`PhotoMode.cs:377`):

| Row | Kind | Range, step (coarse with Shift) |
|---|---|---|
| FieldOfView | slider | 15-90°, 1 (5) |
| Roll | slider | ±45°, 1 (5) |
| DepthOfField | toggle | default off |
| FocusDistance | slider, log | 0.3-80 m, ×1.05 (×1.25); dim unless depth of field is on |
| Aperture | slider, log | f/1.4-22, 1/6 stop (1/2 stop); dim unless depth of field is on |
| Exposure | slider | ±3 EV, 0.1 (0.5) |
| TimeOfDay | slider | 0-24 h, 0.25 (1), wraps; "n/a" without a clock |
| Player ("Colonist") | toggle | Shown / Hidden |
| Hud ("Interface") | toggle | Shown / Hidden; **hidden on open** (`hideInterfaceOnOpen`, scene `:622102`) |
| Capture | action | "Capture · F12 / click" |
| Exit | action | "Exit · P / Esc" |

Rows and their buttons and sliders are `focusable = false` (382, 393, 400): the panel is driven by the Photo action
map, not by UI Toolkit focus.

**Input (Photo map, `Controls.inputactions:757-1214`; read only through `GameInput.Photo*`, `GameInput.cs:49-55`).**

| Action | Keys |
|---|---|
| Exit | P, Esc |
| Move | W A S D |
| Rise / Fall | Space or E / C or Q |
| Fast / Slow | Left Shift / Left Ctrl |
| Look | mouse delta (scaled by the Controls sensitivity and invert settings, `PhotoMode.cs:255-257`) |
| Zoom | wheel: field of view by `zoomStep` 2° (128) |
| Capture | F12, left mouse (the click counts only while the cursor is locked, 126) |
| PanelUp / PanelDown / PanelLeft / PanelRight | arrow keys |
| PanelSubmit | Enter, numpad Enter |
| TogglePanel | H |
| ResetView | R |
| FreeCursor | Left Alt (frees the pointer to click rows) |

The free camera stays within 15 m of the colonist's head and collides with the world mask (265-266, 273-286).

**Hiding the interface.** `HideInterface` (304-315) collects the **top-level children of every `UIDocument` root**
except the photo panel, once, and sets `display: none` on them every frame; `ShowInterface` (316-322) restores and calls
`hud.Refresh()`. Anything not under a `UIDocument` root (a world-space mesh, a render-texture quad, a second camera) is
not hidden by this, and a top-level element added while hidden is not captured.

**Capture.** One frame without panel and interface, then `ScreenCapture.CaptureScreenshotAsTexture` (436-453); then a
supersampled render request at `Screen` size × `supersample` (2) (467-491). Files:
`~/Pictures/Ashfall/Ashfall_yyyyMMdd_HHmmss.png` and `…_2x.png` (`PhotoModeModel.cs:139-160`); PNG encoding runs off
the main thread (494-507). Photo mode never saves the game (class comment, 19-21).

Tests: `A/Tests/Editor/ShowcaseCameraTests.cs:152` (`PhotoControlsStepClampAndWrap`), `:168`
(`PhotoSlidersRoundTrip`), `:213` (`LedgerRestoresInReverseExactlyOnceAndSurvivesAFailingStep`).
Native: `unity/tools/check_showcase_camera.py`.

### 5.2 Developer time menu (`A/Scripts/DeveloperTimeMenu.cs`, execution order -200)

Compiled only in the Editor and development builds (`#if UNITY_EDITOR || DEBUG`, 18; disabled otherwise, 33, 124-127).

- **Key:** F8 toggles, Esc closes; read straight from `Keyboard.current` (69-75), not from the action asset.
- **Install:** one frame after `CityHud.Start` (31-37) it clones `UI/DeveloperTimeMenu.uxml` (scene reference
  `Scenes/AthenHill.unity:461259`) into the **HUD document root** (45-47) and wraps the two input predicates
  `GameInput.MenuPopupOpen` and `PointerOverUi`, keeping the HUD's own as `previous…` (60-64). While open, or for one
  frame after closing, `MenuPopupOpen` is true, so `GameInput.Cancel`, `MapPressed` and the device shortcuts are withheld.
- **Open** (83-91): only from `Play` or `Paused`. It calls `session.Open(CityState.Paused)` (so time scale 0 and audio
  paused), then hides `#shade` so the pause sheet does not show, sets `clock.PreviewWhilePaused = true` (the lighting
  clock then runs on unscaled time, `CityTimeOfDay.cs:97`), shows the overlay and focuses `developer-time-dawn`.
  `LateUpdate` re-hides `#shade` every frame (76-82) because HUD refreshes show it again.
- **Close** (92-100): restores the shade's display style; returns to play only if it opened from play.
- **Structure** (`DeveloperTimeMenu.uxml:4-22`): `developer-time-overlay` → `developer-time-panel.panel` (top right,
  440 px, `DeveloperTimeMenu.uss:2`) with `developer-time-close`, `developer-time-readout`, presets
  `-dawn` (6.5 h), `-noon` (profile default), `-dusk` (17.5 h), `-night` (0 h), `developer-time-slider` (0-23.99),
  `developer-time-hour` (delayed float field), `developer-time-play`, `-speed1`, `-speed10`, `-speed60`,
  `developer-time-status`, `developer-time-reflections`, `developer-time-reset`.
- `CityHud` knows about it by element name: `ModalScope` returns null while `developer-time-overlay` is displayed
  (`CityHud.cs:216-217`) and `EnsureModalFocus` gives up when `#shade` is hidden (`CityHud.cs:241`).
- It depends on `#shade` existing and on the pause panel being **inside** `#shade`. If the rebuilt pause screen lives
  elsewhere, opening F8 will show the pause screen behind the lighting panel.
- Native check: `unity/tools/check_day_night.py:63,98,114,131-138` (uses the element names above and the pause
  button `reduced-motion`).

---

## 6. How window size and resolution reach the interface

1. **One UIDocument, one PanelSettings.** The scene has a single `UIDocument` (`Scenes/AthenHill.unity:254440-254442`)
   using `A/UI/CityPanel.asset`: `m_ScaleMode: 2` (Scale With Screen Size), `m_ReferenceResolution: 1920 × 1080`,
   `m_ScreenMatchMode: 0` (match width or height), `m_Match: 0.5`, `m_SortingOrder: 0`, no target texture. So UI Toolkit
   scales the whole panel with the window; on a 16:9 window the panel is always 1920 units wide (1280 × 720 → scale
   about 0.67, 3840 × 2160 → 2). Photo mode and the developer menu are hosted in the same document precisely so there is
   only one (`PhotoMode.cs:336`).
2. **Two root classes, set by `CityHud.UpdateWindowSize`** (`CityHud.cs:320-325`):
   `compact` when the root's resolved width is below 1780 panel units (only on aspect ratios narrower than 16:9);
   `small-window` when `Screen.width < 1500 || Screen.height < 900` in real pixels. It runs on the root's
   `GeometryChangedEvent` (75) and whenever `Screen.width/height` change, polled in `LateUpdate` (478).
   `small-window` exists because at small windows the panel scale makes authored text too small; it raises font sizes
   across `CityHUD.uss` (for example 469-472, 511), `LatticeTerminal.uss` (146-160, 290-298), `StartupMenu.uss`
   (27-31, 40, 45), `PhotoMode.uss` (21-23). The developer panel sets the same class on itself (`DeveloperTimeMenu.cs:111`,
   `DeveloperTimeMenu.uss:19`).
3. **Dragged windows are re-clamped** on root geometry change (`HudWindowLayout.RootResized`, `HudWindowLayout.cs:29,61`).
4. **Other geometry listeners**: field notes push `top-actions` down (`CityHud.cs:78`); the radio moves the notice
   (106, 268-273); `LatticePanelLayout.FillModalViewport` sizes an app to the modal's scroll viewport
   (`LatticePanelLayout.cs:10-28`); `CharacterLoadoutPanel.cs:89,375`; `Map/WorldMapPanel.cs:68`; `BurnZones/BurnHud.cs:65`;
   `Combat/CombatHud.cs:137`.
5. **Screen ↔ panel conversions in code**: pointer picking flips Y with `Screen.height` and uses
   `RuntimePanelUtils.ScreenToPanel` (`CityHud.cs:296-297`); nametags use `RuntimePanelUtils.CameraTransformWorldToPanel`
   (`CityHud.cs:499`); the compass reads the track's resolved width (`CityHud.cs:660`).
6. **Resolution changes** come from Settings (`GameSettings.ApplyDisplay`, `GameSettings.cs:210`), launcher arguments
   `-screen-*` (which override the saved video setup, 135-137), or the QA command `resize` (`NativeQa.cs:133`).
   `SyncDisplay` copies the real screen back into the options (209).
7. **Render scale is not UI scale.** `renderPercent` only changes URP's `renderScale` (`GameSettings.cs:215`); the
   settings note says so ("keeping the interface sharp", `SettingsPanel.cs:102`). Anything drawn in the 3D scene by the
   world camera (a world-space hologram, text on a mesh) **will** be affected by render scale, TAA or SMAA and the
   post-processing switch; the current overlay UI is not.

---

## 7. How save and Continue interact with interface state

**The save file** (`ward-save.json`, `WardSaveGame.cs:19,41`; version 4, `WardSaveData.cs:17`) holds, of interface
relevance:

| Field | Meaning for the UI | Line |
|---|---|---|
| `hotbar` (`HotbarEntry[]`) | hotbar assignments and order | `WardSaveData.cs:29` |
| `lattice` (`LatticeState`) | device modules and `bootSeen` | `WardSaveData.cs:31`, `LatticeModel.cs:9-11,173-181` |
| `journal` (`JournalState`) | the tracked mission and whether the player chose it | `WardSaveData.cs:33`, `WardSaveGame.cs:81,167` |
| `map` (`MapState`) | discovered places, last knock-down | `WardSaveData.cs:37` |
| `lockedItems` | item locks shown on tiles | `WardSaveData.cs:51` |
| `city.lastDiscovery`, `city.flags` | drive the Continue summary line | `WardSaveData.cs:7`, `FreightFieldNotes.cs:40-61` |
| `savedUtc`, `credits`, `orders.index`, `bermsStep` | the rest of the summary | `WardSaveGame.cs:236-242` |

**Not saved:** player position ("a loaded game resumes at the East Gate… or at the home bunk", `WardSaveData.cs:14`),
camera, the open window, time of day (not in `WardSaveData`), every setting (PlayerPrefs), dragged window positions
(PlayerPrefs), Reduced Motion (PlayerPrefs).

**When it saves.** `MarkDirty` on model events (`WardSaveGame.cs:63-78`: crafting, pickups, trades, flags, talks, item
use, character, device, orders, hotbar, home, terminals, locks, expedition, tracked mission, map), coalesced to one
write per frame in `LateUpdate`, and **only after `HasStarted`** (104); also on quit (105). Nothing in the menus saves
the game. Opening or closing a window does not save. A UI that mutates the hotbar, the tracked mission or the map marks
the save dirty through those models; a UI that keeps its own state does not.

**Format rule.** All additions since v4 are additive fields with a null default ("additive, still version 4",
`WardSaveData.cs:30-54`). A save with a higher `version` is refused and quarantined (`WardSaveData.cs:70`,
`WardSaveGame.cs:185-192,221-230`). Writes go through a temp file and replace (`WardSaveData.cs:83-95`).

**Continue** (`WardSaveGame.Continue`, 182-208): only from `MainMenu` and only when `Ready` (43). Unreadable save →
moved aside as `ward-save.unreadable-<stamp>.json`, a new game starts with a notice. Otherwise `Apply` (136-180)
restores every model with `applying = true` so the restore does not mark the save dirty, then `StartGame()`, then the
wake point: still on an expedition → where it stood; else the last unlocked Lattice Terminal; else the home bunk once
leased and rested; else the East Gate (198-203). It ends with **`Session.Notify(…)`** ("Welcome back to Ward. Progress
restored · field order: …", 205-206), which the HUD shows in `#notice` and the event log. A rebuilt HUD must still show
`session.notice`, or this message and the "skipped entries" warning disappear.

**Interface state after Continue** is whatever the models say; `CityHud` rebuilds from `session.Changed`. The first
boot sequence is skipped (section 4.2). Saved window positions and settings apply independently of the save, from
PlayerPrefs, and survive New Game.

**Save location.** `Application.persistentDataPath`, or `--athen-save-dir <dir>`, or `<qa dir>/save` under `--athen-qa`
in development builds (`WardSaveGame.cs:30-40`).

---

## 8. Tests and native checks in scope

### 8.1 Edit Mode tests that pin this subsystem

| Test | path:line | What it fixes in place |
|---|---|---|
| `ReducedMotionSettingsTests` (4) | `A/Tests/Editor/ReducedMotionSettingsTests.cs:39-81` | private `GameSettings.prefix`; private `GameSession.Awake`; `ReadReducedMotion`, `SaveReducedMotion`, `ToggleReducedMotion` |
| `InterfaceDefaultsAreTodaysBehaviour`, `InterfaceSettingsRoundTripAndDriveTheConversationCamera` | `A/Tests/Editor/InterfacePresentationTests.cs:166,174` | `InterfaceOptions` defaults; unknown mode reads as Adaptive; `SaveInterface` raises `Changed` once and drives `ConversationCamera.Enabled` |
| `SettingsPanelShowsTheNewRowsWithTheirValues` | same file `:187-208` | **`new SettingsPanel(new VisualElement(), settings, session)` must work on a bare element** with an inactive session; element names and types `conversation-camera` (Toggle), `interface-mode` (DropdownField, choices exactly `Full`, `Adaptive`), `bark-captions` (Toggle), `hit-markers` (Toggle); containers `controls-page`, `sound-page` |
| `UxmlKeepsTheNamesTheHudBinds` | same file `:211-217` | `shade`, `modal`, `identity`, `objective-box`, `top-actions`, `chat`, `key-hints`, `quickbar`, `dialogue-panel`, `dialogue-line`, `dialogue-responses`, `radio`, `notice`, labels `modal-title`, `modal-subtitle` and others, in `CityHUD.uxml` |
| `TabCyclesOnlyThroughTheModalsOwnControls` | `A/Tests/Editor/GameplayV2Batch2Tests.cs:31-48` | elements `pause-panel` and `settings-panel` exist in `CityHUD.uxml`; `close` is a modal tab stop |
| `UxmlHasTheNewLayoutAndRadioElements` | `A/Tests/Editor/GameplayV2FixesTests.cs:133-146` | in `StartupMenu.uxml`, `new-game-confirm` and `startup-actions` share a parent |
| `MenusAndPausePanelNameTheEastGate` | `A/Tests/Editor/GateNamesTests.cs:12-18` | literal strings in the two UXML files: `text="Return to East Gate"`, `R · Return to East Gate`, `tooltip="Resume your saved game"`, `Enter the city at East Gate`; no "West Gate" in either file |
| `ControlOptionsKeepDefaultsForOlderSavedSettings`, `ControlOptionsClampSensitivity` | `A/Tests/Editor/CombatFeelTests.cs:212-217`, `HomeJournalHotbarTests.cs:67-71` | `ControlOptions` defaults and clamps |
| Save tests | `A/Tests/Editor/SaveGameTests.cs:190,237-270` | summary wording, corrupt-save fallback, newer-version refusal, New Game keeps `.previous`, autosave only after start |
| Photo model tests | `A/Tests/Editor/ShowcaseCameraTests.cs:152,168,213` | `PhotoControls`, `RestoreLedger` |

### 8.2 The three scripts named in the scope

All three launch a development player with `--athen-qa <dir>`, isolate PlayerPrefs with `XDG_CONFIG_HOME`, drive it
with real X11 keys and clicks, and read `snapshot.json`, `ui-layout.json` (bridge command `uiSnapshot`,
`NativeQa.cs:104,206-217`) and `settings.json` (`settingsSnapshot`, `NativeQa.cs:105`). They find controls by pressing
Tab until `session.focused` (the **name of the focused element**, `NativeQa.cs:204`) equals the wanted name, then
Return. So every control they use must be a Tab stop whose focused element carries that name.

**`unity/tools/check_startup_menu.py`** (26 Sep 2026; matches the current flow). It requires:

- state `MainMenu` at launch, default focus `start-game` with no save (128), `hud` not visible (130);
- W, Space and Esc do nothing on the menu (131-136);
- a mouse click on `startup-settings` opens `Settings` (138-139); click coordinates are computed from the bounds of
  `startup-screen` (120-125), so that element must exist and span the window;
- in Settings from the menu: time scale 0 and audio **not** paused (141-144);
- `settings-reduced-motion` toggles `session.reducedMotion` (145-147); `video-tab`, `graphics-preset`, `apply-video`
  start a preview (148-155); Esc reverts and stays in Settings (156-159); Esc again returns to `MainMenu` with focus back
  on `start-game` (160-162);
- `resolution` offers `1280 × 720`; `keep-video` keeps it; the menu is captured at 1280 × 720 (164-181);
- Return on the menu starts play (183-184); `hud` visible, `startup-screen` not (186-188); W moves (189-192);
- Esc → `Paused`; `settings-button`; Esc → `Paused`; Esc → `Play` (193-199).

**`unity/tools/check_settings.py`** and **`check_settings_options.py`** (evidence folders dated 8 Sep 2026). Read
against the current code they cannot pass as written:

- they never leave the start menu: they press Esc and look for `settings-button` (`check_settings.py:70-71`,
  `check_settings_options.py:70-71`), which is in the pause panel; nothing auto-starts the game under `--athen-qa`;
- `check_settings.py:106,112` expects `msaa == 2` for the Medium preset; Medium is now SMAA, which sets the MSAA
  count to 1 (`GameSettings.cs:65,216`);
- the default player path `AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64` (21) is not the current build location
  (override: `ATHEN_SETTINGS_PLAYER`).

What they still document as intended behaviour: Home/End/Left/Right move a focused volume slider and the character does
not move (`check_settings.py:76-80,85`); `mute-all` zeroes `audio.volume` (81); `next-track` crossfades to
"Dust of Alshain" within about 3.4 s while time scale is 0 (83-86); Esc on an open dropdown stays in Settings (89-90);
Low preset preview gives render scale 0.75 (98); the 15 s preview reverts by itself while paused (109-112); settings
survive a restart (119-123); a mouse click lands on the slider, not the draggable modal behind it
(`check_settings_options.py:72-85`); ambience and effects sliders zero only their own mixer groups (86-96); custom
options flip the preset to Custom and apply (99-107); frame limit 30 (109-110); borderless preview (112-117);
a 1024 × 768 layout (119-121).

### 8.3 Other native checks that reach into these screens by element name

| Element or behaviour | Used by (`unity/tools/…`) |
|---|---|
| Menu → **Return** starts play (default focus on Continue or Start) | `showcase_qa.py:68-76` (shared by the showcase checks), `check_npc_voices.py:49` |
| pause button `reduced-motion` | `city_loop_check.py:61-62`, `check_atmosphere.py:93`, `check_day_night.py:131,138`, `check_showcase_combat_feel.py:131,138`, `check_showcase_interface.py:112,120`, `check_showcase_weather.py:97,101`, `check_showcase_camera.py:197,204` |
| pause buttons `mute`, `resume` | `city_loop_check.py:60`, `audio_check.py:39-40`, `check_elevenlabs_audio.py:166,169` |
| pause button `reset-ui` | `check_draggable_ui.py:77` |
| `settings-button`, `interface-mode`, `conversation-camera`, `bark-captions`, `camera-shake`, `hit-markers`, `camera-shake-value`, `sound-tab` | `check_showcase_interface.py:22,51-81`, `check_lattice_navigation.py:104,114` |
| `startup-settings`, `settings-reduced-motion` | `check_lattice_device_native.py:447,449` |
| `developer-time-*` | `check_day_night.py:63,98,114,133` |
| HUD buttons disabled while a window is open (`slot1`, `inventory-button`, `hint-…`) | `check_ui_reference.py:66` |

---

## 9. Existing extension points

| Hook | path:line | Use |
|---|---|---|
| `GameSettings.Read<T>` + prefix + JSON options classes | `GameSettings.cs:87,100,141-145` | add an options group (UI scale, colour vision, caption size) with QA isolation and free backward compatibility |
| `InterfaceOptions` | `GameSettings.cs:35-45` | the place interface preferences already live; new fields keep defaults for old data |
| `GameSettings.Changed` | `GameSettings.cs:83` | one event that already refreshes the HUD, audio and the panel |
| `SettingsPanel` row builders `Slider`, `Toggle`, `Choice`, `Heading`, `Note` | `SettingsPanel.cs:122-146` | the panel is host-agnostic (built on any `VisualElement`) and separated from `GameSettings` |
| `CityHud.Refresh` root classes | `CityHud.cs:323-324,330` | existing pattern for global presentation switches |
| `GameSession.reducedMotion` / `ToggleReducedMotion` | `GameSession.cs:45,792` | single source of truth for motion |
| `GameSession.SetState` | `GameSession.cs:806` | the only place time scale, audio pause, input and blocking are decided |
| `GameSession.IsPersonalApp`, `SwitchPersonalApp`, `AppKeyboardBusy`, `LockKeyOwned` | `GameSession.cs:716-729,733-734` | the existing "device apps" grouping and its keyboard guards |
| `GameInput.MenuPopupOpen`, `PointerOverUi` | `GameInput.cs:17-18` | chainable predicates (see `DeveloperTimeMenu.cs:60-64`) |
| `HudFrame` + `AdaptiveHudModel` + `MinimapPresentation` | `HudPresentation.cs:47-137` | pure, tested presentation timing with Reduced Motion built in |
| `RestoreLedger`, `CameraState` | `PhotoModeModel.cs:171-199` | reversible takeovers of camera, input and time |
| `PhotoMode.HideInterface` / `ShowInterface` | `PhotoMode.cs:304-322` | the one "hide all UI" path |
| `WardSaveGame.Summary`, `Saved` event, `LastSaveReason`, `SaveCount` | `WardSaveGame.cs:26-29,232-243` | Continue card content; a save indicator |
| Additive save fields | `WardSaveData.cs:30-54` | the rule for any new saved UI state |
| `NativeQa` `uiSnapshot`, `settingsSnapshot`, `CityHud.Qa()` | `NativeQa.cs:104-105,206-217`; `CityHud.cs:605-624` | testing a rebuilt screen without new tooling |
| USS variables `--terminal-*` | `A/UI/LatticeTerminal.uss:2-14` | the only existing design tokens |
| `UiNavigation` | `UiNavigation.cs:9-82` | Tab stops, grid and list steps, focus-follow scrolling |

---

## What must not break

1. **The state semantics in `GameSession.SetState`** (`GameSession.cs:806`): time scale 0 in `MainMenu`, `Paused`,
   `Settings` only; audio paused in `Paused` only; Settings audible. Changing whether the device pauses is a gameplay
   decision the brief asks to be made explicitly.
2. **Menu → Return starts the game.** Default focus on `continue-game` with a save, `start-game` without
   (`CityHud.cs:459-464`). Most native checks start this way.
3. **Element names** used by code, tests and tools: `start-game`, `start-game-label`, `continue-game`,
   `continue-summary`, `startup-settings`, `startup-screen`, `startup-content`, `startup-actions`, `new-game-confirm`,
   `confirm-new-game`, `cancel-new-game`; `pause-panel`, `resume`, `reset`, `settings-button`, `mute`, `reduced-motion`,
   `reset-ui`, `credits-button`, `quit`; `settings-panel` and every settings control name in section 1; `shade`,
   `modal`, `close`, `modal-title`, `modal-subtitle`, `modal-scroll`, `modal-notice`, `hud`; `photo-panel`,
   `photo-rows`; `developer-time-*`.
4. **Tab reachability and focus names.** Every settings control must remain a Tab stop whose focused element has the
   control's name; Tab must stay inside the open screen.
5. **The literal strings in `GateNamesTests`** and the summary wording in `SaveGameTests`.
6. **`SettingsPanel` must stay constructible on a bare `VisualElement`** with an inactive `GameSession` and no audio.
7. **PlayerPrefs keys and JSON field names**: `AthenHill.Settings.v1.{Sound,Controls,Interface,Video,ReducedMotion,
   BarkCaptions,BenchGuidance}`, `AthenHill.HudLayout.v1.*`, and the `QA.` isolation. Renaming a field silently resets
   every player's setting.
8. **The video safety net**: draft → 15 s preview → keep or automatic revert on real time, Esc reverts and stays,
   `-screen-*` arguments win over a saved setup.
9. **Esc priority**: an open dropdown, a video preview, photo mode and the developer menu each take Esc before pause.
10. **The save contract**: version 4, additive fields only, nothing written before `HasStarted`, Continue only from
    `MainMenu`, the restore notice shown through `session.notice`, the unreadable-save and New Game copies kept.
11. **Reduced Motion** read live from `session.reducedMotion` by every new animation (the brief requires it; about 45
    consumers already do).
12. **Photo mode's full restore** (time scale, input map, camera stack, interface) and its "Interface: Hidden" row
    hiding whatever replaces the HUD; the developer menu's reliance on `#shade` and on pausing through the session.
13. **`small-window` and `compact`**: text stays readable at 1280 × 720 and 1024 × 768; a rebuilt screen needs its own
    rules or it inherits none.
14. **One `UIDocument`.** Photo mode, the developer menu, `NativeQa.UiSnapshot` and focus handling assume it.

## Hazards

- Pause, Settings and Credits share `#modal` with every in-world window; restyling the modal restyles all of them, and
  `LatticeTerminal.uss` (loaded after `CityHUD.uss`) already overrides much of it (for example
  `#modal.settings-modal` is 840 × 650 at `LatticeTerminal.uss:240`, not the 850 px height at `CityHUD.uss:478`).
- `GameSettings` caches cameras once at `Start`; later cameras miss the anti-aliasing and post-processing settings.
- A world-space or render-texture hologram is subject to render scale (down to 50 %), TAA and post-processing; the
  current UI is not. The settings note promises the interface stays sharp.
- `BarkCaptions` and `BenchGuidance` have no QA prefix: a native check that toggles them changes the real preference
  unless `XDG_CONFIG_HOME` is isolated.
- `reset-controls` also resets the Interface group (mode, text size, minimap), which the button's name does not say.
- Credits resumes time and closes to play, not to pause.
- There is no path back to the start menu; `SetMenuCamera` and `HasStarted` assume one start per process.
- `PhotoMode.HideInterface` only knows `UIDocument` roots and captures them once per hide.
- `DeveloperTimeMenu` re-hides `#shade` every frame and reads F8 and Esc directly from the keyboard.
- `CityState` names are printed into QA snapshots (`state.ToString()`); scripts compare `'Paused'`, `'Settings'`,
  `'MainMenu'`, `'Play'`.
- Two hard-coded key lists (Settings and pause) and the start-menu footer hint go stale when keys change.

## Open questions

1. Should opening the device keep the world running (today) or pause it? The brief asks for an explicit decision.
2. Does Carl want the start screen to read ASHFALL instead of ATHEN HILL, and the existing "Lattice" device renamed to
   Anchor in player-facing text?
3. Whether the dropdown popup rules at `CityHUD.uss:508-510` actually style the popup (UI Toolkit attaches it at the
   panel root, outside the HUD's template container). Not verified without running.
4. Whether the confirmation click played on entering `Paused` is heard (the listener is paused in the same call).
5. The exact UI Toolkit scale formula for Scale With Screen Size at match 0.5 on non-16:9 windows was taken from
   Unity's documented behaviour, not measured here.
6. Whether `check_settings.py` and `check_settings_options.py` have been run since September; by reading, they cannot
   pass.
7. Whether a UI scale and a colour-vision option are wanted in this pass: neither exists, and the brief's definition of
   done names UI scaling.
