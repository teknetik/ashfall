# qa-tooling: native QA bridge, harness and job wrappers (current state, 24 Nov 2026)

Read-only map. Nothing was run, built or changed.

Path shorthand:

- `ROOT` = `/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface`
- `A` = `unity/AthenHill/Assets/AthenHill` (repo-relative)
- `QA` = `unity/evidence/gameplay-v2/20260930-reqa2/qa.py` (repo-relative). It is outside the listed scope but it is the
  real harness: every modern check imports it (`unity/tools/showcase_qa.py:14-15`,
  `unity/tools/check_lattice_device_native.py:16-17`, `unity/tools/check_inventory_redesign.py:29-30`). I read the parts
  cited below in full (lines 1-560, 700-730, 895-1000, 1095-1147).
- `W` = `/home/teknetik/.local/state/ward-programme` (outside the repo)

## 0. Where the brief is wrong or out of date

1. **The lattice-20261124 wrappers do not point at ROOT.** They hard-code
   `R=/home/teknetik/.codex/worktrees/lattice-interface/ao2` (`W/lattice-20261124/native_check.sh:4`, `build_to.sh:4`,
   `editmode.sh:3`) and `baseline.sh:4` points at `/home/teknetik/code/ao2`. They are a pattern to copy, not something to run.
2. **A wrapper set for this programme already exists**: `W/ashfall-interface-20261124/` (`env.sh`, `build.sh`, `native.sh`,
   `pass.sh`, `editmode.sh`, `cleanup_qa.py`, written 24 Nov 15:09) with `R` = ROOT (`env.sh:6`). Section 5 describes both.
3. **ROOT has no player build.** `unity/AthenHill/Builds/` does not exist in this worktree (only `Assets`, `Library`,
   `Packages`, `ProjectSettings`, `BUILDS-START-HERE.txt`). No native check can run until `build.sh` has produced
   `unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64`. `Library/Bee` is present, so `compile_check.py` works.
4. **Names collide with the brief.** In the current code the *wrist device* is called Lattice: `CityState.Lattice` and
   `LatticeBoot` (`A/Scripts/GameSession.cs:13`), F1 = `DeviceHome` opens it (`A/Scripts/GameSession.cs:736`,
   `A/Scripts/GameInput.cs:47`), `LatticeWristVisuals` raises the forearm (`A/Scripts/Combat/LatticeWristVisuals.cs:38-52`),
   UI elements are `lattice-home`, `lattice-tab-*`, `lattice-action-*`. The brief calls the wrist device Anchor and the
   ocular HUD Lattice. Existing checks, snapshot keys (`snapshot.json` → `lattice.wrist`) and save fields
   (`lattice.bootSeen`, `lattice.activeModules`, `lattice.scannedIds`) use the old meaning.
5. **Tab does not "open an inventory window" only.** Inventory, Journal, Map, Slate and the Lattice home are already
   "personal apps" of one shell that switch in place (`A/Scripts/GameSession.cs:722-761`, Ctrl+Left/Right cycles them).
6. **There is no bridge command for most interface verbs.** No command opens the pack, journal, slate, pause or settings,
   selects an item, draws a weapon or switches camera person. That is deliberate: the harness convention is "bridge
   observes and positions, real X11 input does every verb" (`unity/tools/check_lattice_device_native.py:4-5`,
   `unity/tools/native_client.py:46-47`, `unity/tools/check_inventory_redesign.py:6-8`, `QA:16-17`). Section 2 says what
   exists and what is done with keys.
7. `unity/tools/native_check.py` is the September launcher (fullscreen on the real monitor, `xrandr --output DP-0`,
   evidence in `unity/evidence/U5/native`, `native_check.py:5-16`). Nothing current uses it. `unity/guard.sh`, named in
   AGENTS.md, is not in this worktree.
8. **`unity/tools/check_ui_reference.py` is retired** (25 Nov 2026, task workspace; review-2 code review O2). It read
   `log-scroll`, `chat-heading`, `chat-footer`, `log`, `vitals`, `xp-meter` and `mark0`-`mark3`, which the rebuilt HUD no
   longer defines, expected key 5 → Inventory and key 6 → a `Notes` state, a Water Flask notice from `slot1`, and switched
   the monitor with `xrandr --output DP-0` (tests-contract 0.5 and 4.4). It now prints why and exits 2; the old body runs
   only with `ATHEN_RUN_RETIRED=1`. Its intent is covered by `check_hud_native.py` (groups inside the window, no overlap,
   lettering sizes), the three Anchor checks (`check_anchor_foundation_native.py`, `check_anchor_inventory_native.py`,
   `check_anchor_pages_native.py`) and `check_draggable_ui.py`, which again asserts that Tab opens `Inventory` and J opens
   `Journal` (hosted on the Anchor, where the modal is held, so only the Paused modal is dragged).

## 1. How a native check launches, connects and shuts down

### 1.1 The three layers

| Layer | File | Role |
|---|---|---|
| Job wrapper | `W/ashfall-interface-20261124/native.sh` (or `W/lattice-20261124/native_check.sh`) | locks, waits for Carl's game, brings up display :5, memory-capped scope, sets environment, logs |
| Check script | `unity/tools/check_*.py`, `capture_*_native.py` | assertions and captures; imports `qa` directly or through `showcase_qa` |
| Harness | `QA` (+ `unity/tools/showcase_qa.py` helpers) | launches the player, file bridge, XTEST input |
| In the player | `A/Scripts/NativeQa.cs`, `AthenDebugBridge.cs`, `DevBridgeCommands.cs` | polls `command.json`, writes state JSON |

### 1.2 Launch (`qa.launch`, `QA:55-93`)

Player arguments (`QA:76-82`):

```
<EXE> -force-glcore -screen-width 1920 -screen-height 1080 -screen-fullscreen 0
      -logFile <RUN>/Player.log --athen-qa <RUN>
      [--athen-qa-background]            # default on (background=True)
      [--athen-save-dir <abs folder>]    # when save_dir is given
      [extra...]                         # e.g. --athen-lattice-boot
```

| Argument | Read at | Effect |
|---|---|---|
| `--athen-qa <folder>` | `A/Scripts/NativeQa.cs:28-38` | development players only: creates the `Development QA` object, which polls `<folder>/command.json` |
| same | `A/Scripts/GameSettings.cs:100`, `A/Scripts/HudWindowLayout.cs:28` | PlayerPrefs prefix gets `QA.` so tests never touch Carl's settings or window layout |
| same | `A/Scripts/Save/WardSaveGame.cs:37` | default save folder becomes `<folder>/save` (development only) |
| same | `A/Scripts/GameSession.cs:663-672` | New game skips the optical boot (`LatticeBoot`) and marks it seen |
| `--athen-lattice-boot` | `A/Scripts/GameSession.cs:663` | cancels that skip, so the boot sequence can be tested (`check_lattice_device_native.py:89`) |
| `--athen-qa-background` | `A/Scripts/NativeQa.cs:34-36` | `Application.runInBackground=true`: renders without desktop focus |
| `--athen-save-dir <dir>` | `A/Scripts/Save/WardSaveGame.cs:36` | save folder override. **Not** gated on a development build |
| `-force-glcore` | Unity | OpenGL Core, the only API the build ships (`A/Editor/LinuxBuild.cs:20`) |

Isolation:

- **Config**: `XDG_CONFIG_HOME=<RUN>/config` (`QA:85`). The harness pre-writes `<RUN>/config/unity3d/{unknown/unknown,Free
  Column/Athen Hill}/prefs` with `AthenHill.Settings.v1.QA.Video` (base64 JSON; the High preset from
  `unity/evidence/courtyard/20260908/after-native/settings.json` with `antiAliasing=32`, 1920x1080 windowed) and, when
  `ATHEN_QA_MUTE=1`, a muted `...QA.Sound` (`QA:61-75`). It writes the file only if absent (`QA:69`), so a check may write
  its own prefs first (e.g. `AthenHill.Settings.v1.QA.Interface`, `...QA.ReducedMotion`; keys at
  `A/Scripts/GameSettings.cs:87,101-112,167,179-182`).
- **Save**: pass `save_dir=`; the file is `<dir>/ward-save.json`. Fixtures are written by the check before launch
  (`unity/tools/showcase_qa.py:214-238` `kit_save`, `check_lattice_device_native.py:145-171`,
  `check_inventory_redesign.py:53-84`). `showcase_qa.carl_save_copy` copies Carl's real save, read-only (`showcase_qa.py:241-246`).
- **HOME**: `showcase_qa.launch` points `HOME` at `<run>/home` during launch so photo-mode PNGs do not land in
  `~/Pictures` (`showcase_qa.py:52-65`).
- **Memory**: the player is exec'd through `systemd-run --user --scope -q -p MemoryMax=12G -p MemoryHigh=10G`
  (`QA:84`); `check_inventory_redesign.py:101` uses a named scope `ashfall-inventory-qa-<id>` with `MemorySwapMax=512M`.
  The player therefore runs in its **own** scope, not in the wrapper's `ward-native-*` scope (jobs.log shows the
  wrapper scope peaking at about 60-70 MB).
- **Executable**: `ATHEN_EXE` (`QA:29`, `showcase_qa.py:17-18`), else `unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64`.
- **Output folder**: `ATHEN_OUT` or argv[1] (`showcase_qa.py:20`, `check_lattice_device_native.py:19`,
  `check_inventory_redesign.py:282`).
- **Display**: the wrapper runs the script with `env -u WAYLAND_DISPLAY DISPLAY=:5` (section 5); the player inherits it.

### 1.3 Private display (`unity/tools/qa_display.sh`)

`qa_display.sh up` creates a headless Hyprland output `WARDQA` 1920x1080@60 scale 1 at x=20000, a named workspace
`wardqa`, and a rootful `Xwayland :5 -geometry 1920x1080` in scope `ward-qa-xwayland` (2 GB cap), fullscreen on that
output and never focused (`qa_display.sh:42-75`). XTEST sent to `:5` stays in that X server. `down` removes it; `status`
prints it. Wrappers call `up` only if `/tmp/.X11-unix/X5` is missing (`W/ashfall-interface-20261124/native.sh:13`).
There is no window manager on `:5`; `QA:305-307` and `unity/tools/desktop_input.py:15-16,24-25` handle that by walking
top-level windows and setting X focus directly.

### 1.4 Connect

There is no socket. The bridge is files in the run folder.

1. `qa.wait_menu()` (`QA:108-126`): waits up to 120 s for `snapshot.json` with `session.state == "MainMenu"`, runs
   `unity/tools/float_player_window.sh <pid>` (floats and sizes the window under Hyprland; finds nothing on `:5` and that
   is ignored), sends `resize` 1920x1080, focuses the window.
2. Start play with a real key: `qa.focus(); qa.tap('Return')` then wait for `Play` (`showcase_qa.py:68-76`). Return
   means Continue when the save folder has a save, New game otherwise.
3. Commands: `qa.cmd(action, **fields)` (`QA:173-191`) writes `command-<id>.tmp`, renames it to `command.json`, waits
   up to 10 s for `ack.json` with the same `id`, raises on `success:false`, then sleeps `settle` (0.12 s default).
   Player side: `A/Scripts/NativeQa.cs:53-149` (reads, deletes, dispatches, writes `ack.json`; an exception becomes
   `ack.json` with `code:"command_error"` plus `qa-error.json`, line 148). The id must match `^[A-Za-z0-9_-]{1,64}$`
   (`A/Scripts/DevBridgeCommands.cs:14,22-27`, release variant `A/Scripts/NativeQa.cs:160-161`).
4. State: `qa.snap()` reads `snapshot.json` (rewritten every 0.1 s, `NativeQa.cs:150`), `qa.dev()` reads
   `dev-state.json` (every 0.5 s and after each `dev.*` command, `NativeQa.cs:139-141,152`), `qa.craft()` reads
   `crafting.json`, `qa.ui()` sends `uiSnapshot` and reads `ui-layout.json` (`QA:194-209`).

Files the player writes into the run folder: `environment.json` (once, `NativeQa.cs:44`), `ack.json`, `qa-error.json`,
`snapshot.json`, `crafting.json` (`:191`), `pointer.json` (`:192-200`), `dev-state.json`, `ui-layout.json`,
`settings.json`, `memory.json`, `profile.json`, `actors.json`, `motion.json`, `set-active.json`, `time-state.json`,
`barks.json`, `visual-review-state.json`, `asset-review-state.json`, `<name>.png`, and `save/` when no save folder was
given. The launcher adds `pid`, `launch.json`, `Player.log`, `player-stdio.log`, `config/`.

All writes are atomic (tmp then replace, `NativeQa.cs:46`), and readers retry on a JSON decode error (`QA:151-157`).

### 1.5 Shut down

- `qa.stop()` (`QA:129-147`): `release_all()`, bridge `quit` (`Application.Quit`, `NativeQa.cs:134`, which runs the
  quit save), wait 15 s, then SIGTERM, then SIGKILL.
- `showcase_qa.finish()` scans `Player.log` for exceptions (ignoring Licensing, memorysetup, Shader warning, ALSA, FMOD,
  pulse), stops, writes `report.json`, returns 0/1 (`showcase_qa.py:93-118`). `S.run(body)` wraps a whole check (`:121-132`).
- Wrapper safety net: `cleanup_qa.py <EXE> <OUT>` on EXIT finds any process whose exe is that player and whose
  `--athen-qa` folder is under `<OUT>`, sends bridge `quit`, then SIGTERM (`W/lattice-20261124/cleanup_qa.py:10-34`).
  The lattice wrapper also stops any new `ashfall-*` scope it started (`native_check.sh:9-13`).

### 1.6 Attach to a running QA player

`unity/tools/run_native.sh <run-dir> <script.py>`: checks that `<run-dir>/pid` is a live `AthenHill.x86_64` whose
`--athen-qa` is that folder (`run_native.sh:16-30`), exports `ATHEN_NATIVE_DIR`/`ATHEN_NATIVE_PID`, runs the script with
`uv run --offline --with python-xlib --with pillow`. It never starts or stops a player. `unity/tools/native_client.py`
is the client those older scripts use (`Client.command`, `Client.snapshot`, `:7-32`).

### 1.7 Minimal new check (pattern in use today)

```python
# unity/tools/check_<name>.py     run: native.sh <NAME> unity/tools/check_<name>.py
import showcase_qa as S
from showcase_qa import qa, ok, cap

def body():
    S.launch(save=S.kit_save(S.OUT / 'save'))   # private run folder, config, HOME, save
    S.start()                                    # Return on the menu, wait for Play, weapons to full condition
    S.time_set(13)                               # timeSet + timePause
    qa.goto('hill_tree'); qa.view('follow')
    qa.tap('Tab', settle=.8)                     # real key
    qa.wait(lambda: qa.state() == 'Inventory', 5, what='pack open')
    lay = qa.ui()                                # ui-layout.json
    ok((qa.el(lay, 'modal') or {}).get('visible'), 'pack window shown')
    cap('01-pack')                               # 01-pack.png + 01-pack-layout.json in the run folder
S.run(body)                                      # report.json, exit code
```

## 2. Bridge commands that matter for interface work

Two families: plain actions handled in `A/Scripts/NativeQa.cs:62-145`, and `dev.*` actions forwarded at
`NativeQa.cs:137-142` to `A/Scripts/DevBridgeCommands.cs:55-226`. Every command is a JSON object
`{"id": "...", "action": "...", ...}`; from Python: `qa.cmd('action', key=value)`.

`dev.*` preconditions: fails `not_in_game` on the main menu or boot (`DevBridgeCommands.cs:60-61`); "adjustable"
commands need state Play, Paused, Inventory or Shop (`:62`). Plain actions have no state gate.

### 2.1 Position, camera, time

| Want | Command and arguments | Source | Notes |
|---|---|---|---|
| Teleport to a landmark | `goto {landmark}` | `NativeQa.cs:65` → `A/Scripts/AthenDebugBridge.cs:14-19` | name of a direct child of `AthenDebugBridge.landmarks`; unknown name → `command_error`. Python `qa.goto(name)` (`QA:263-265`). Names and positions: `unity/tools/showcase_landmarks.json`. In use: `basic_general`, `west_gate`, `hill_tree`, `oa_hill`, `field_supply`, `salvage_bench`, `bench_steady_hands`, `armoury_bench`, `rifle_stand`, `home_door`/`home_inside`/`home_locker`/`home_bunk`, `checkpoint_*`, `depot_approach`, `lattice_jack`, `mission_slab`, `nextlevel_ironclad_camp`, `berms_*` |
| Fixed review camera | `view {camera}` | `NativeQa.cs:66-70` → `AthenDebugBridge.cs:20-31` | any scene `Camera` by object name (`cam_hill`, `cam_avenue`, `cam_gate`, …). Sets `FollowCamera.FixedView=true`, copies pose and FOV. `character` and `portrait` are placed relative to the player. `view {camera:"follow"}` returns to play (FOV 50) |
| Back to the gate | `reset` | `NativeQa.cs:71-75` → `AthenDebugBridge.cs:32` | player to gate, yaw -90, pitch 17, follow view |
| Aim the follow camera | `cameraYaw {yaw}`, `cameraPitch {pitch}` | `NativeQa.cs:76-77` | sets `FollowCamera.yaw/pitch` directly. `qa.yaw`, `qa.pitch`, `qa.face(x,z)`, `qa.aim_at` (`QA:272-277,433-435,688-704`) |
| **First / third person** | `cameraBoom {boom}` | `NativeQa.cs:78` | no dedicated command. `FirstPerson => boom<=.01f && !FixedView` (`A/Scripts/FollowCamera.cs:32`). `boom:0` = first person, `boom:1.6` or the default `4.2` (`FollowCamera.cs:9`) = third. Confirm with `snapshot.camera.firstPerson`. Inside the home the camera is confined to first person (`FollowCamera.cs:105`) |
| Time of day | `timeSet {hour}`, `timePause {paused}`, `timeSpeed {speed}`, `timeReset`, `timeState` | `NativeQa.cs:121-125` (development only) | `timeState` writes `time-state.json` (`:235-272`). `S.time_set(hour)` = set + pause (`showcase_qa.py:178-180`). Validated twin: `dev.time.set {hour 0..<24}`, `dev.time.speed {0.1..120}`, `dev.time.pause {paused}`, `dev.time.reset` (`DevBridgeCommands.cs:144-165`) |
| Weather | `dev.weather.set {state, instant?}`, `dev.weather.reset {instant?}` | `DevBridgeCommands.cs:70-80` | for readability in a dust front |
| Switch scene objects | `setActive {prefix, active}` | `NativeQa.cs:81-87` | every scene object whose name starts with `prefix`; writes `set-active.json`. Useful to A/B a HUD root's cost |

### 2.2 Windows and states

`CityState` values (`A/Scripts/GameSession.cs:13`): Boot, Play, Dialogue, Shop, Grid, Paused, Inventory, Journal,
Credits, Error, Settings, MainMenu, Fabricator, Stash, Rest, Map, Assembly, Loot, Slate, Lattice, LatticeBoot. Read it
from `snapshot.session.state` (`qa.state()`).

| Window | How a check opens it today | Source |
|---|---|---|
| Field pack (Inventory) | real `Tab` from Play; `Tab` or `Escape` closes | `GameSession.cs:743-744`; `check_inventory_redesign.py:343-345` |
| Journal | real `j` | `GameSession.cs:745` |
| World map | real `m`, **or** `mapOpen {open}` | `GameSession.cs:746`; `NativeQa.cs:113` → `A/Scripts/Map/WorldMapQa.cs:49-53` (opens from Play only) |
| Field Slate | real `l` | `GameSession.cs:747` |
| Device home ("Lattice") | real `F1` | `GameSession.cs:736`; `check_lattice_device_native.py:97-104` |
| Next / previous app | real Ctrl+Right / Ctrl+Left while an app is open | `GameSession.cs:737-742` |
| Pause, close anything | real `Escape` | `A/Scripts/GameInput.cs:43` |
| Settings | Escape, then `qa.activate('settings-button')`, then `qa.activate('controls-tab')` etc.; from the menu `startup-settings` | `check_showcase_interface.py:20-25`, `check_lattice_device_native.py:447-449` |
| Dialogue / Shop | `qa.goto(...)`, real `e`, then `choice0` | `check_inventory_redesign.py:470-477` |
| Home locker (Stash) | `dev.ui.stash` (leases the home if needed) | `A/Scripts/PlaytestUiQa.cs:51-57` |
| Loot window | `dev.ui.cache {items:[{itemId,quantity}], source?}` drops a cache 1.6 m ahead, then real `e`; `dev.ui.quickLoot {on}` | `PlaytestUiQa.cs:30-50` |
| Bench (Assembly) | `dev.assembly.open {fresh?, force?}`, `dev.assembly.close`, plus `complete`, `fault`, `grant`, `finish`, `abandon`, `shot`, `hint`, `state` | `A/Scripts/Assembly/AssemblyQa.cs:91-146` |
| Photo mode | `photoMode {open}`, `photoCapture`; or real `p` | `NativeQa.cs:110-111` → `A/Scripts/Camera/ShowcaseQa.cs:47-60` |
| Developer time menu | real `F8` (development builds) | `A/Scripts/DeveloperTimeMenu.cs:73` |
| Optical boot | launch with `--athen-lattice-boot`, new game | `GameSession.cs:663-668` |

There is no bridge command for Inventory, Journal, Slate, Lattice home, Pause, Settings, Fabricator, Rest, Grid or Credits.

### 2.3 Items, equipment, weapons

| Want | Command | Source | Notes |
|---|---|---|---|
| Grant / remove an item | `dev.item.grant {itemId, quantity 1-99}`, `dev.item.remove {…}` | `DevBridgeCommands.cs:81-99` | only ids in the live catalogue, `^[a-z][a-z0-9_]{1,63}$` |
| Credits | `dev.credits.grant {amount 1-10000}`, `dev.credits.remove {amount}` | same | |
| Equip a carried item | `dev.carry.equip {itemId, slot}` | `DevBridgeCommands.cs:114-131` | goes through `CharacterModel.TryEquip`; grant it first. Slots: `primary`, `secondary`, `storage`, `belt`, `sling`, `armour_*`, `implant_*` |
| Fit / remove a component | `dev.carry.fit {slot, socketIndex 0-32, itemId}`, `dev.carry.remove {slot, socketIndex}` | `DevBridgeCommands.cs:104-131` | |
| Weapon mods | `dev.craft.fit {itemId, quality?, weaponId?}`, `dev.craft.strip {slot, weaponId?}`, `dev.craft.handmade {recipeId}`, `dev.craft.heat` | `A/Scripts/Crafting/CraftDevCommands.cs:20-57` | |
| Weapon condition | `dev.weapon.condition {weaponId?, full? | durability?, maxDurability?, repairs?}` | `DevBridgeCommands.cs:166-191` | `showcase_qa.full_condition()` calls it at every start |
| Learn a schematic | `dev.recipe.identify {topic | recipeId}` | `DevBridgeCommands.cs:171-180` | |
| **Draw a weapon** | none: real `1` (primary) / `2` (sidearm) | `capture_rifle_hands_native.py:31-46` | needs a sling or holster equipped (back loadout). Confirm with `snapshot.combat.Armed`, `weaponId`, `viewModelVisible`, `rifleViewModelVisible` |
| **Select an item** | none: real click on element `inv-<itemId>` | `check_inventory_redesign.py:346`, `capture_loadout_native.py:295` | or arrows + Return |
| Hotbar contents | none to set; read `snapshot.hotbar` | `A/Scripts/Home/HomeQa.cs:8` | assign with real drag onto `packbar-slotN` or select + number key |
| Starting kit | write it into the fixture save before launch | `showcase_qa.py:214-238` | preferred over granting at runtime (`check_inventory_redesign.py:54`) |

### 2.4 Vitals, survival, progression

| Want | Command | Source | Notes |
|---|---|---|---|
| Wound the player | `damage {amount}` | `NativeQa.cs:80` | `Health.Damage` at the player's position; the trigger for a "medical" HUD state |
| Full health | `heal` | `NativeQa.cs:88` | |
| Food / water | `dev.survival.set {food 0-100?, water 0-100?}` | `DevBridgeCommands.cs:133-143` | no state gate beyond in-game |
| Experience | `dev.ui.xp {amount 1-10000}` | `PlaytestUiQa.cs:22-29` | levels up like a kill |
| Enemies | `dev.encounter.activate {key}`, `dev.encounter.reset {key}`, `dev.range.raise` | `DevBridgeCommands.cs:194-224` | tutorial encounters, and field-order encounters after the primer; for a "combat" HUD state |
| Save now | `dev.ui.save` | `PlaytestUiQa.cs:58-62` | then read `<save>/ward-save.json` |
| Reset the city visit | `dev.interaction.resetCityVisit` | `DevBridgeCommands.cs:192-193` | |

Not available: set health to a value, set nano charge, set level directly, set carry weight, mark an NPC or machine as scanned.

### 2.5 Settings

| Want | Command | Source |
|---|---|---|
| HUD Full / Adaptive | `interfaceMode {mode: "full"|"adaptive"}` (saved under the QA prefix) | `NativeQa.cs:131` |
| Conversation camera | `conversationCamera {enabled}` | `NativeQa.cs:112` |
| Bark captions | `barkCaptions {on}` | `NativeQa.cs:128` |
| Read all settings | `settingsSnapshot` → `settings.json` (sound, video, draft, render scale, MSAA, shadows, vSync, frame limit, post-processing, music track, `timeScale`) | `NativeQa.cs:105` |
| Reduced Motion, text size, anything else | real UI: `qa.activate('reduced-motion')` in pause, `settings-reduced-motion` on the start screen, or pre-write the prefs file | `check_showcase_interface.py:112`, `check_lattice_device_native.py:449` |
| Video options at launch | `qa.launch(video={...})`, `lookbook.py --video shadows=2,renderPercent=80` | `QA:61-63`, `unity/tools/lookbook.py:71-74,138` |

### 2.6 Capture and read the interface

| Want | Command | Source | Output |
|---|---|---|---|
| Screenshot | `capture {name}` | `NativeQa.cs:89` | `ScreenCapture.CaptureScreenshot` → `<run>/<basename(name)>.png` at the window size, HUD included, written at end of frame |
| Element bounds and text | `uiSnapshot` | `NativeQa.cs:104,206-218` | `ui-layout.json`: `width`, `height` (window pixels), `state`, `focused`, `modalTabStops`, and `elements[]` for every element that has a name or is a `TextElement`: `name`, `type`, `visible`, `enabled`, `focusable`, `tabIndex`, `delegatesFocus`, `text`, `value`/`choices` (DropdownField), `bounds [x,y,w,h]`, `fontSize`, `classes`, `hasBackground` |
| HUD hide for stills | `reviewHud {hidden}` | `NativeQa.cs:115` → `A/Scripts/NativeVisualReview.cs:25-37` | **only during a dialogue**; otherwise it throws (logged as an exception, see 6) |
| Frame timing | `profileStart` / `profileStop` | `NativeQa.cs:90-103,180-186` | `profile.json`, one row per frame: `dt`, `allocatedBytes`, `layoutPasses` (UI Toolkit `LayoutUpdater.ComputeLayout` count), `draws`, `tris`, `batches`, `setPass`, `mainMs`, `renderMs`, `cpuMs`, `gpuMs`, `state`, `speed` |
| Memory | `memorySnapshot` | `NativeQa.cs:64,167-179` | `memory.json` |
| Actors, motion | `actorSnapshot`, `motionStart`/`motionStop` | `NativeQa.cs:106-108` | arm-raise review |
| Resize the window | `resize {width, height}` | `NativeQa.cs:133` | `Screen.SetResolution(w,h,Windowed)` |
| Quit | `quit` | `NativeQa.cs:134` | |

`snapshot.json` top-level keys (`NativeQa.cs:202-204`): `lattice` (`bootSeen`, `used`, `max`, `minimap`, `wrist`),
`atmosphere`, `weather`, `frame`, `width`, `height`, `session` (`state`, city flags, `muted`, `reducedMotion`, `notice`,
`radio*`, `credits`, `quantities` by item id, `focused` element name), `player`, `footsteps`, `guards`, `audio`,
`camera` (`yaw`, `pitch`, `boom`, `distance`, `firstPerson`, `playerHidden`, `position`, `overlaps`), `interaction`
(`prompt`, `npc`, `node`, `choices`, `station`, `shop`, `flags`), `combat` (armed, aiming, nano, health, weapon, view
models, worn armour and gear, enemies…), `fps`, `draws`, `triangles`, `cursor` (`lockState`, `visible`, `looking`,
`freed`), `hotbar`, `journal`, `home`, `barks`, `showcase`, `hud`, `map`, `assembly`, `burn`.

Contributors: `CityHud.Qa()` → key `hud` (`A/Scripts/CityHud.cs:605-624`, plus `playtest` at `:627-643`);
`HomeQa` (`A/Scripts/Home/HomeQa.cs:8-23`); `WorldMapQa.State` (`A/Scripts/Map/WorldMapQa.cs:12-47`);
`ShowcaseQa.State` (`A/Scripts/Camera/ShowcaseQa.cs:7-44`); `LatticeWristVisuals.NativeSnapshot`
(`A/Scripts/Combat/LatticeWristVisuals.cs:38-52`); `AssemblyQa.SafeSnapshot` (`A/Scripts/Assembly/AssemblyQa.cs:27`);
`BurnQa.State`, `CombatFeelQa.State`, `RifleHandsQa.State`, `BarkDirector.Qa`, `WeatherDirector.QaSnapshot`,
`CraftQa.Snapshot`. `dev-state.json` is built by `DevBridgeCommands.State` (`DevBridgeCommands.cs:228-262`): session,
items, character (equipped, modifications, every stat, carry and pack figures), `preview` (3D preview active, showing
weapon, yaw), combat, crafting, field orders, tutorial, encounters, clock, weather.

### 2.7 Python helpers worth knowing (`QA`)

`launch` 55, `wait_menu` 108, `stop` 129, `cmd` 173, `snap` 194, `dev` 198, `ui` 206, `el(layout,name)` 212, `wait` 216,
`state` 230, `qty(item)` 234, `capture(name, layout=True)` 243, `goto` 263, `view` 268, `yaw` 272, `pitch` 276,
`focus` 317, `key(name,down)` 348, `tap(name,secs,settle)` 356, `hold` 366, `button(b,down)` 379, `click_at(px,py,b)` 387,
`release_all` 400, `focus_ui(name)` 410, `activate(name)` 419, `pos` 425, `face` 433, `walk_to` 438, `log_errors` 452,
`toast_lines` 707, `visible_text` 717, `inside`/`overlaps` 721-727, `profile_for` 895, `focused` 928, `focus_walk` 932,
`tab_cycle` 1100, `project(cam, pt)` 1134 (world point → screen pixel for the follow camera, FOV 50).
Click-by-name helpers live in the checks: `check_inventory_redesign.py:169-185` (`click(name, scroll)` with wheel
scrolling), `:192-206` (`set_text`), `:225-253` (`drag_equipment`), `capture_loadout_native.py:95-108` (`drag`).

## 3. Adding a bridge command, and what keeps the bridge out of releases

### 3.1 Recipe

**A plain action** (no gameplay mutation, or review-only):

1. Add `case "myAction": …; break;` to the switch in `A/Scripts/NativeQa.cs:62-145`. Read arguments from `j`
   (`(bool)j["open"]`, `(string)j["name"]`). Throw `ArgumentException`/`InvalidOperationException` to refuse: the catch
   at `:148` turns it into a failed ack. A success ack is written automatically (`:146`).
2. If it touches a development-only class, put the case inside the `#if UNITY_EDITOR || DEBUG` block (`:114-132`).
3. Put the logic in a static helper next to the feature, as `WorldMapQa.SetOpen` (`A/Scripts/Map/WorldMapQa.cs:49-53`)
   and `ShowcaseQa.SetPhotoMode` (`A/Scripts/Camera/ShowcaseQa.cs:47-53`) do, and go through the same session method the
   key uses so the command cannot reach a state the player cannot.
4. To write a result file use `Write("my-state.json", obj)` (`:46`).

**A `dev.*` action** (changes gameplay state):

1. Either add a branch in `DevBridgeCommands.Execute` (`A/Scripts/DevBridgeCommands.cs:55-226`) or, better, a prefix
   forwarder like the existing three (`:65`, `:67`, `:69`) to a new static class in a file wrapped in
   `#if UNITY_EDITOR || DEBUG` (model: `A/Scripts/PlaytestUiQa.cs:1,16-66`).
2. Return `DevBridgeCommands.Result.Ok()` or `Result.Fail(code, message)` (`:15-21`). Validate every argument by JSON
   type and range (helpers `Integer` `:28-35`, `Number` `:36-43`); the class contract is "No arbitrary prefab, position
   or scene writes" (`:10`).
3. Call `session.DevChanged(message)` after a change (`A/Scripts/GameSession.cs:707`; it posts a "Dev" notice).
4. `dev-state.json` is rewritten after every `dev.*` command (`NativeQa.cs:139-141`).
5. Add cases to `A/Tests/Editor/DevBridgeTests.cs` (its SetUp builds a `GameSession` by reflection, `:14-23`; existing
   cases at `:27-91` cover bad ids, `not_in_game`, ranges). `Execute` is static and runs in Edit Mode.

**New state in the snapshot**: add a key to the anonymous object at `NativeQa.cs:204` that calls a static, null-safe
`XxxQa.State(session)`. Additive keys are safe; existing checks read keys by name.

**Python**: `qa.cmd('myAction', open=True)`; for `dev.*` the same call.

### 3.2 Restrictions that keep it out of release builds

| Guard | Where |
|---|---|
| No listener unless a development build **and** `--athen-qa <folder>` | `A/Scripts/NativeQa.cs:31-33` |
| `DevBridgeCommands`, `PlaytestUiQa`, `CraftDevCommands`, `NativeVisualReview`, `NativeAssetReview`, `DeveloperTimeMenu` compile only under `UNITY_EDITOR || DEBUG` | first line of each file; `AssemblyQa.Execute` at `A/Scripts/Assembly/AssemblyQa.cs:91-146` |
| Development-only cases and the `dev.*` forwarder are inside `#if` | `NativeQa.cs:114-132,136-143` |
| `Goto` and `View` return silently in a release | `A/Scripts/AthenDebugBridge.cs:16,22` |
| Time diagnostics throw outside a development player | `NativeQa.cs:230` |
| QA prefs prefix and QA save folder only in development builds | `GameSettings.cs:100`, `HudWindowLayout.cs:28`, `WardSaveGame.cs:37` |
| Release smoke asserts a release ignores `--athen-qa` (no `snapshot.json`) | `unity/tools/check_release_smoke.py:44` |
| Release build = no `BuildOptions.Development`, so `DEBUG` is undefined and `Debug.isDebugBuild` is false | `A/Editor/LinuxBuild.cs:24` |

Things that are **not** guarded: `--athen-save-dir` works in a release (`WardSaveGame.cs:36`);
`AthenDebugBridge.ResetPlayer` has no check (`AthenDebugBridge.cs:32`, reachable only from the bridge); the plain cases
(`goto`, `capture`, `damage`, `setActive`, `resize`, `photoMode`, `mapOpen`, …) and the read-only `*Qa` state classes
compile into a release but nothing instantiates `NativeQa` there.

## 4. Screenshots at exactly 1920x1080 and at other sizes

How 1920x1080 is guaranteed, in order:

1. Build default 1920x1080 windowed, resizable (`A/Editor/LinuxBuild.cs:21`).
2. Launch arguments `-screen-width 1920 -screen-height 1080 -screen-fullscreen 0` (`QA:76`).
3. The pre-written QA video pref (width 1920, height 1080, windowMode 0) is applied at startup
   (`A/Scripts/GameSettings.cs:136`).
4. `qa.wait_menu()` runs `float_player_window.sh` (Hyprland only: float + resize 1920x1080; "a tiled window stalls the
   render loop and breaks the 1920x1080 capture", `unity/tools/float_player_window.sh:2`) and then sends
   `resize {1920,1080}` (`QA:121-124`).
5. Display `:5` is a 1920x1080 root with no window manager (`qa_display.sh:47,63`).
6. `capture {name}` saves the back buffer at the window size (`NativeQa.cs:89`).

Verification used by existing scripts: `snapshot.width/height == 1920/1080` (`check_inventory_redesign.py:336`),
PNG size assert (`unity/tools/lookbook.py:65`, `capture_rifle_hands_native.py:115-122`), `showcase_qa.png_stats` (`:183-196`).

Capture calls:

- `qa.capture(name, layout=True)` (`QA:243-260`): waits 3 frames, writes `<name>-layout.json`, sends `capture`, polls
  until PIL can open the PNG (up to 15 s), returns name, size and a hash. `showcase_qa.cap(name)` records it in the report.
- Transient moments (a pose at peak, a draw animation): `qa.cmd('capture', name=name, settle=0)` and read the file
  later (`check_lattice_device_native.py:78-80`, `capture_rifle_hands_native.py:58`).
- While keys or buttons are held: `grab(name, during=[('key','w'),('button',3)])` (`capture_rifle_hands_native.py:49-66`).

Other window sizes: `qa.cmd('resize', width=W, height=H)`, set `qa.PARK=(W-25, 25)` (where `focus()` parks the
pointer), sleep 1.5 s, re-open the window, capture, and restore 1920x1080 with `qa.PARK=None` at the end
(`check_inventory_redesign.py:535-537,569`, `capture_loadout_native.py:318-323`). Sizes exercised today: 1280x720,
1440x1080 (4:3), 1920x800 (ultrawide-ish). Nothing above 1920x1080 can be tested on `:5`.

Coordinates: the panel uses `ScaleWithScreenSize`, reference 1920x1080, match 0.5
(`unity/AthenHill/Assets/AthenHill/UI/CityPanel.asset:21-29`). `ui-layout.json` bounds are **panel units**, while
`width`/`height` are window pixels. Convert with the bounds of the element named `hud`:
`px = (x - hud.x) * layout.width / hud.w` (`check_inventory_redesign.py:130-138`, `capture_loadout_native.py:60-66`).
`check_lattice_device_native.py:54` uses `layout.width/1920`, which is only right at 16:9.

Fixed-camera lookbooks: `unity/tools/lookbook.py OUT --cams a,b --hours 13,20.5 [--profile 6] [--exe PATH] [--sheet]
[--set "Prefix=0;…"] [--video k=v,…]`. OUT must not exist (`:140`). It launches without a save (new game), sets and
pauses the clock per hour, `view`s each camera, asserts 1920x1080 per image, writes `lookbook.json` and contact sheets.
It launches the player directly (no systemd scope, no `--athen-qa-background`, `lookbook.py:85-89`).

Photo mode stills are a separate path: `photoCapture` → `PhotoMode.Capture` writes a 1x PNG and a supersampled copy to
`~/Pictures/Ashfall` (`A/Scripts/Camera/PhotoMode.cs:18,429-448`); paths come back in `snapshot.showcase.photo.lastCapture`.

## 5. How the wrappers serialise jobs, and what a wrapper set must contain

### 5.1 Shared pieces (`W/lib.sh`)

- `run_capped <kind> <MemoryMax> <MemorySwapMax> <cmd…>` (`lib.sh:6-37`): runs the command in scope
  `ward-<kind>-<pid>-<rand>` with `OOMPolicy=kill`, samples anon/file/swap peaks and system VRAM, SIGKILLs the scope
  afterwards so nothing is orphaned, removes `/dev/shm/udsMem*` after `unity`/`build` jobs when no Unity is left, and
  appends one line to `W/jobs.log`. Exit 137/143 means killed by its cap or the watchdog.
- `user_player_running` / `wait_for_user_player <label>` (`lib.sh:41-57`): any `AthenHill.x86_64` whose cgroup has no
  `ward-` is treated as Carl's game; GPU jobs sleep in 15 s steps until it closes.
- Locks: `W/unity.lock` (every Unity, build and native job) and `W/blender-1.lock` (taken by builds and native jobs as
  well, so a Blender render and a GPU job do not overlap). `flock -w 7200`; exit 92 on timeout.
- `W/watchdog.sh` (user unit `ward-watchdog`, restart it after a reboot): kills the largest `ward-*` scope on memory
  pressure, and the first `ward-unity/build/native/blender` scope when system VRAM stays ≥ 11,700 MiB (11,950 while a
  `ward-native-*` scope exists) or on a kernel NVKMS allocation failure (`watchdog.sh:22-40`).

### 5.2 The set that exists for this programme (`W/ashfall-interface-20261124/`)

| Script | Usage | What it does |
|---|---|---|
| `env.sh` | sourced | `W`, `S`, `R`=ROOT, `U`=Unity path; **overrides `user_player_running`** so a player with `--athen-qa` is not mistaken for Carl's game (`:10-21`); `unity_busy` by `/proc/*/exe` (`:22`); `wait_gate MIN_AVAIL_GB MAX_SWAP_GB TRIES` (`:36-45`); `settings_keep`/`settings_restore` put back `ProjectSettings.asset`, the URP global settings and `Assets/Resources/PerformanceTestRun*` (`:26-34`); `note` → `progress.log` |
| `pass.sh CLASS STEPS TAG` | Editor pass | compile gate, Unity lock, `wait_gate 9 22`, copies the scene to `passes/scene-before-TAG.unity`, `run_capped unity 13G 4G … -batchmode -nographics -executeMethod AthenHill.Editor.CLASS.RunBatch --steps STEPS` |
| `editmode.sh N [FILTER]` | Edit Mode tests | compile gate, Unity lock, `wait_gate 10 22`, `run_capped unity 14G 2G … -runTests -testPlatform EditMode`, summary of failures |
| `build.sh NAME` | development player | waits for Carl's game, compile gate, both locks, `wait_gate 12 18`, records revision and dirty files, `MemoryHigh 11G / MemoryMax 20G / swap 8G`, `-nographics -executeMethod AthenHill.Editor.LinuxBuild.Development`, result must contain `Result: Success` and the exe must exist in `R/unity/AthenHill/Builds/LinuxDevelopment` |
| `native.sh NAME SCRIPT.py [ENV=VALUE…]` | one native check | exe must exist, moves a previous `native/NAME` aside, cleanup trap, both locks, waits for Carl's game, brings up `:5`, `run_capped native 12G 1G timeout 1800 env -u WAYLAND_DISPLAY DISPLAY=:5 ATHEN_QA_MUTE=1 ATHEN_EXE=… ATHEN_OUT=$S/native/NAME … uv run --offline --with python-xlib --with pillow python SCRIPT > native/NAME.out` |
| `cleanup_qa.py EXE OUT` | from the trap | stops a surviving player of that case |

Commands:

```
S=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124
python3 unity/tools/compile_check.py            # seconds, no Unity; from ROOT
$S/editmode.sh 1 [AthenHill.Tests.DevBridgeTests]
$S/build.sh slice1
$S/native.sh hud-explore unity/tools/check_<name>.py [KEY=VALUE]
$S/pass.sh <EditorPassClass> install,verify <tag>
```

Differences from the lattice-20261124 set: the lattice build calls `AthenHill.Editor.HudArtImporter.BuildDevelopment`
(`W/lattice-20261124/build_to.sh:19`), which first force-reimports every texture under `A/UI/Art`
(`A/Editor/HudArtImporter.cs:22-29`); this set calls `LinuxBuild.Development` directly. The lattice native wrapper takes
a third argument BUILD (a folder under `Builds/`) and stops stray `ashfall-*` scopes; this one always uses
`LinuxDevelopment`. The lattice folder also holds one-off chaining scripts (`check-verified-r*.sh`,
`final-suites-r4.sh`), a qualifier (`qualify-r4.py`: clean revision, 849/849 Edit Mode, eight native reports all
passing, exe path and `AthenHill.Runtime.dll` hash matching the staged build) and install helpers (`exchange.py` swaps
two build folders with one `renameat2`).

### 5.3 What any new wrapper set must contain

1. One place that fixes `R` (the worktree), `S` (state folder outside `/tmp`) and the Unity path.
2. `compile_check.py` before every Unity job (exit 90).
3. `flock` on `W/unity.lock` for everything; `W/blender-1.lock` too for GPU jobs. Close both descriptors for the child
   (`7>&- 8>&-`) so a leftover process cannot keep the lock.
4. `wait_for_user_player` before and after queueing for GPU jobs, with the `--athen-qa` exemption.
5. A memory gate before Unity starts (available RAM, swap in use, no other `/Editor/Unity`).
6. `run_capped` (or the `MemoryHigh` variant for builds) so every job is its own `ward-*` scope and logs to `jobs.log`.
7. `-nographics` for builds, tests and passes.
8. Save and restore `ProjectSettings.asset`, `UniversalRenderPipelineGlobalSettings.asset` and
   `Assets/Resources/PerformanceTestRun*` around Unity (the build changes PlayerSettings, `LinuxBuild.cs:20-21`).
9. Native: exe check, private display up, `DISPLAY=:5` with `WAYLAND_DISPLAY` unset, `ATHEN_QA_MUTE=1`, `ATHEN_EXE`,
   `ATHEN_OUT`, a `timeout`, a cleanup trap that stops the player, one progress line per job.
10. Record the revision and dirty state with each build, so evidence can be tied to it.

## 6. Pitfalls recorded in comments (and a few seen in the code)

**Pointer lock**

- In play the cursor is locked. Any XTEST pointer move while it is locked arrives as one huge mouse delta (a ~300° turn,
  pitch to the clamp). The harness never moves the pointer while `snapshot.cursor.lockState == "Locked"`
  (`QA:160-170`, `focus()` at `:329`). Clicks and drags are only valid while a window has freed the cursor.
- A real relative mouse is tested separately by `unity/tools/check_mouse_look_native.py` (uinput on the seat; relative
  XTEST on `:5`, header lines 1-22).
- `qa.tap()` calls `focus()`, which re-centres the pointer when the cursor is free; that ends a held drag. Use raw
  `qa.key(name, True/False)` during a drag (`capture_loadout_native.py:111-113`). Set `qa.PARK` to park the pointer off
  the UI for keyboard tests (`QA:287`, `check_inventory_redesign.py:330`).

**Keys**

- Stuck keys: `release_all()` releases a fixed list (`QA:400-407`: w a s d e f r Shift_L space Return Escape Tab arrows
  1-7 Alt_L, buttons 1-3). Keys outside it (m, j, l, g, p, F1, F8, Control_L, 8, 9, 0) stay down if a script dies
  between press and release. Always release in `finally`.
- Chords: "Zero-duration XTEST chords can arrive after their modifier is released"; hold the modifier, sleep 0.12 s,
  tap with `secs=.12` (`check_inventory_redesign.py:194-201,495-500`).
- Drags must cross the 7 px capture threshold and move slowly enough for PointerDown to land first
  (`check_inventory_redesign.py:225-248`).
- Tab in a text field: "Unity 6000.6's single-line text editor also moves focus on KeyDown Tab", so the merchant
  search field stops that event and lets the HUD's navigation move handle it once, "or All is skipped"
  (`A/Scripts/MerchantPanel.cs:250-255`; asserted by `check_inventory_redesign.py:494-503`). Any new search field needs
  the same treatment.
- T is hard-coded in three places (AGENTS.md); L is both Slate and "lock item" (`GameSession.cs:747` `LockKeyOwned`);
  app shortcuts are ignored while `AppKeyboardBusy` or a menu popup is open (`GameSession.cs:733-734`).

**Focus and windows**

- Without `--athen-qa-background` the player stops rendering when unfocused (`runInBackground=false`, `LinuxBuild.cs:21`).
- A tiled Hyprland window stalls rendering and breaks 1920x1080 captures (`float_player_window.sh:2`).
- `focus()` on the real display activates the window and Hyprland warps Carl's cursor into it. Run on `:5`.
- Creating the headless output moves keyboard focus; `qa_display.sh` saves and restores it (`:9,25-40`). A Hyprland
  config reload drops its rules: run `down` then `up` (`:10-11`). Xwayland's own `-fullscreen` left a 640x480 root (`:67-68`).
- `qa_display.sh up` refuses if `/tmp/.X11-unix/X5` exists but its scope is not active (`:61`).

**Bridge behaviour**

- `Snapshot()` runs every 0.1 s **outside** the command try/catch (`NativeQa.cs:150`) and in every state including the
  main menu. An exception there repeats ten times a second, `snapshot.json` goes stale, and every check times out at
  `wait_menu`. Unguarded dereferences: `document.rootVisualElement.Q<Button>("slot1")` then `slot.worldBound`
  (`:198-199`), `session.player`, `bridge.follow`, `session.catalog.items`, `combat.Health.Current`,
  `document.rootVisualElement.focusController` (`:204`).
- `document` is `FindAnyObjectByType<UIDocument>()` (`NativeQa.cs:41`). The scene has exactly one UIDocument
  (`A/Scenes/AthenHill.unity`; `CityHud`, `CombatHud`, `BurnHud` share it, and `A/Scripts/Camera/PhotoMode.cs:336` says
  "the scene keeps a single UIDocument for QA and focus handling"). `uiSnapshot` walks only that document's panel
  (`:216`); `focused` and `pointer.json` picking are per panel.
- `visible` in `ui-layout.json` means display != none and visibility == visible up the tree (`NativeQa.cs:211`).
  **Opacity is not considered**: a panel faded to 0 reads as visible. The Adaptive HUD reports fading through
  `snapshot.hud.hidden` / `hud.opacity` instead (`CityHud.cs:618-619`).
- Only elements with a name, or text elements, are listed (`NativeQa.cs:213`).
- `reviewHud` outside a dialogue throws; the exception is logged and fails any "no exceptions in Player.log" check
  (`capture_rifle_hands_native.py:100-101`). `NativeQa.Update` also forces the HUD back on when the dialogue ends (`:50`).
- `capture` is asynchronous: the PNG appears after the frame ends; poll for it.
- `dev.*` is refused on the main menu (`DevBridgeCommands.cs:60-61`).
- `timeSet` has no range check (`NativeQa.cs:121`); `dev.time.set` has (`DevBridgeCommands.cs:149`).
- The snapshot itself costs time every 0.1 s (it enumerates audio sources, actors, catalogue items). Every profile taken
  under `--athen-qa` includes it on both sides of an A/B.

**Jobs**

- The player is not inside the wrapper's scope (1.2). Killing the wrapper scope (cap, watchdog, timeout) leaves the
  player running; only `qa.stop()` and `cleanup_qa.py` remove it. A leftover player then looks like "Carl's game" to
  `lib.sh:41-50` and every GPU job waits forever; `env.sh:10-21` fixes that for this programme only.
- Recent native jobs peaked at 11.4-11.8 GB system VRAM (`W/jobs.log`, 24 Nov 14:56-15:05) against the watchdog's
  11,950 MiB line. Extra render targets or cameras for a projected interface can push a run over it; the symptom is the
  check ending with rc=137 (as `trade-verified-r2` did, `W/lattice-20261124/progress.log:15`).
- `compile_check.py` replays the newest Bee response file (`:35-39`). In this worktree that is the Editor one
  (`UNITY_EDITOR`, `DEBUG`); a development-player one also exists (`DEBUG`, `DEVELOPMENT_BUILD`). The release variant
  (neither define) is never compiled by it: an unguarded reference to a `#if UNITY_EDITOR || DEBUG` class passes
  `compile_check.py` and Edit Mode and only fails the release build.
- `compile_check.py` is a compile check only; it does not import assets or prove serialized data loads (`:11-13`).
- Unity changes `ProjectSettings.asset` (`SENTIS_ANALYTICS_ENABLED`), the URP global settings and deletes
  `PerformanceTestRun*`; the wrappers put them back.
- The build refuses when render chunks are stale ("City sources changed", `A/Editor/StaticRenderChunksEditor.cs:99-104`).
- `A/Editor/HudArtImporter.cs:9-21` forces every texture under `A/UI/Art/` to uncompressed, no mipmaps, clamp,
  **max size 512**. New interface art placed there is capped at 512 px.
- `lib.sh:29` uses `pgrep -x 'Unity|Unity.DataStore'`; the Editor's process name is "Unity Main Thre", so only the
  DataStore name can match there.

## What must not break

1. **`snapshot.json` keeps arriving in every state.** Keep `NativeQa.Snapshot()` exception-free from the main menu
   onward. In particular a `Button` named `slot1` must stay in the document's tree (`NativeQa.cs:198-199`,
   `A/UI/CityHUD.uxml:32`), or that line must be made null-safe in the same change.
2. **One screen-space UIDocument that `FindAnyObjectByType<UIDocument>()` resolves to** (`NativeQa.cs:41`). If the
   Anchor gets its own document or a render-texture panel, `uiSnapshot`, `session.focused`, `pointer.json` and
   `reviewHud` will not see it unless `NativeQa` is extended; and `FindAnyObjectByType` may then return either document.
3. **The element named `hud` stays the full-panel element** (`A/UI/CityHUD.uxml:9`): pixel conversion in
   `check_inventory_redesign.py:130-138` and `capture_loadout_native.py:60-66` depends on it. `modal` is used for tab
   stops (`NativeQa.cs:217`) and size checks.
4. **Snapshot key names and shapes read by existing checks**: `session.state` values (the `CityState` names),
   `session.quantities`, `session.focused`, `session.notice`, `interaction.prompt/shop/choices`, `camera.firstPerson`,
   `cursor.lockState`, `combat.*`, `hotbar[] {slot,item,count}`, `journal`, `home`, `map`, `lattice {bootSeen, used, max,
   minimap, wrist{active, firstPerson, overlay, blend, bodyMounted, pistolMounted, rifleMounted, checkMounted, armourFit}}`,
   `hud {interfaceMode, hidden, opacity, conversationCameraSetting, barkCaptions, topCentre.depth, playtest}`,
   `showcase.photo`. Add keys; do not rename or drop them without updating the checks in the same change.
5. **UI element names existing checks click or read.** A partial list from `unity/tools`: `slot1`…`slot10`,
   `packbar-slot1`…`10`, `inv-<itemId>`, `inventory-scroll`, `inventory-details`, `details-title`, `pack-col`,
   `pack-search`, `pack-slot-capacity`, `pack-weight-capacity`, `pack-view-fit`, `pack-view-stats`, `pack-hotbar-help`,
   `character-tab-{implants,armour,primary,secondary}`, `character-scroll`, `equipment-<slot>`, `equipment-selection`,
   `equipment-inspector-scroll`, `modification-socket-N`, `install-augmentation-<id>`, `remove-augmentation`,
   `augmentation-details`, `implant-body-map`, `anatomy-image`, `anatomy-node-<slot>`, `preview-col`, `preview-view`,
   `preview-name`, `weapon-picture`, `breakdown-<stat>`, `character-stat-details`, `merchant-*` (`search`, `scroll`,
   `browser`, `detail`, `item-<id>`, `trade`, `tab-buy/sell/magazines`, `filter-*`, `inspect`, `back`,
   `ledger-header`), `choice0`/`choice1`, `dialogue-text`, `settings-button`, `startup-settings`, `controls-tab`,
   `sound-tab`, `video-tab`, `reduced-motion`, `settings-reduced-motion`, `interface-mode`, `conversation-camera`,
   `camera-shake`, `hit-markers`, `bark-captions`, `reset-controls`, `apply-video`/`keep-video`/`revert-video`,
   `lattice-boot-overlay`, `lattice-home`, `lattice-tab-hardware/software`, `lattice-action-<module>`,
   `lattice-bind-<program>`, `lattice-hotbar-N`, `lattice-port-implant_wrist`, `minimap`, `map-viewport`,
   `journal-tab-notes`, `stash-*`, `loot-*`, `fabricator-*`, `fab-*`, `xp-row`, `identity`, classes
   `loot-toast-line`, `equipment-drag-ghost`, `empty-slot`, `pack-ledger-mass`, `character-stat-number`.
   Renaming any of these breaks a native suite that passed on 24 Nov (`W/lattice-20261124/progress.log:34-42`).
6. **Keys the harness presses**: Return on the menu (Continue / New game), Tab (pack), Escape, e, 1/2 (draw), 3-0,
   m, j, l, F1, p, F8, f/LMB fire, RMB aim, g, Left Alt (free cursor), Ctrl+A in text fields, arrows/Return/Home in
   lists and dropdowns. `GameSession.HandleDeviceShortcut` (`GameSession.cs:731-750`) is where Tab, J, M, L and F1 land.
7. **Cursor rule**: a window that needs the mouse must free the cursor (and report `cursor.lockState != "Locked"`);
   otherwise the harness cannot click it and will not even try to move the pointer.
8. **Size checks baked into the inventory suite**: pack about 1000x512 px at 1080p (`check_inventory_redesign.py:356`),
   stats about 784x432 at 720p (`:556`), font sizes in physical pixels (`:359,558`), details to the right of the pack
   (`:350`). A holographic layout will fail these by design; the suite has to be re-based deliberately, not left red.
9. **Release isolation**: every new QA or dev command stays behind `#if UNITY_EDITOR || DEBUG` and/or
   `Debug.isDebugBuild`; a release with `--athen-qa` must still write no `snapshot.json`
   (`check_release_smoke.py:44`). The QA prefs prefix and QA save folder rules (`GameSettings.cs:100`,
   `HudWindowLayout.cs:28`, `WardSaveGame.cs:36-37`) keep tests away from Carl's settings and save.
10. **`DevBridgeTests`** (`A/Tests/Editor/DevBridgeTests.cs`) pin id validation, `not_in_game`, ranges and error codes.
11. **Job hygiene**: one Unity or player job at a time through `W/unity.lock`; never run a GPU job while Carl's own
    player is up; restore the three Unity-touched files; stop the QA player in every exit path.
12. **`LinuxBuild` settings** (`LinuxBuild.cs:20-23`): OpenGL Core only, 1920x1080 windowed default, company "Free
    Column", product "Athen Hill" (the prefs path the harness pre-writes, `QA:65`), single scene, output
    `Builds/LinuxDevelopment` or `Builds/Linux`.
