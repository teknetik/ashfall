# Cross-track requests from Wave 1D (`system`)

25 November 2026. Requests for files outside `system` ownership (see `FIN/a4/REQUESTS.md`).

## system to hud-talk: `CityHud.cs` — `compact` threshold under Interface Scale, framed modal hold, and `sys-hints` parent

1. **File**: `unity/AthenHill/Assets/AthenHill/Scripts/CityHud.cs` (`UpdateWindowSize`, line ~347)
   - **What is needed**: scale the `compact` width threshold by the active Interface Scale (`BOARDS/system/SPEC.md` §4 & §4.1 item 5):
     ```csharp
     float scale = session && session.Settings ? session.Settings.EffectiveInterfaceScale / 100f : 1f;
     root.EnableInClassList("compact", root.resolvedStyle.width < 1780f / scale);
     ```
   - **Why**: at 110% Interface Scale on 1920×1080, the scaled panel root is 1745 units wide (< 1780), and at 125% it is 1536 units wide, which would otherwise trip `.compact` on standard 16:9 screens.
   - **Done when**: at 110% and 125% Interface Scale on 1920×1080, `root` does not carry `.compact`.

2. **File**: `unity/AthenHill/Assets/AthenHill/Scripts/CityHud.cs` (`Refresh` / `windowLayout.Hold`)
   - **What is needed**: hold `#modal` (`windowLayout.Hold(modal, hosted || Layout == DialogueLayout.LowerThird || session.State == CityState.Paused || session.State == CityState.Settings || session.State == CityState.Credits)`) so System screens stay anchored at `(128, 120)` / full-screen and are not draggable (`BOARDS/system/SPEC.md` §3).
   - **Why**: Settings, Pause, and Credits are fixed System layouts aligned to the start menu's `left: 128px` column and bottom hint row.
   - **Done when**: dragging on the Settings or Credits header does not translate `#modal`.

3. **File**: `unity/AthenHill/Assets/AthenHill/Scripts/CityHud.cs` (`sys-hints` placement for Settings & Credits)
   - **What is needed**: keep `#sys-hints` as a direct child of `#shade` (or hide `#modal > #sys-hints` in `Settings` and `Credits`), because in Settings and Credits `#modal` is a content-hugging 840 px frame at `left: 128px; top: 120px`, whereas the bottom hint row must sit at screen `left: 128px; bottom: 48px` (centre y = 1021, matching `#startup-hints`).
   - **Note**: `System.uss` currently hides `#modal > #sys-hints` under `#shade.sys-settings` and `#shade.sys-credits`, and `SystemModalChrome` renders `#shade > #sys-screen-hints` with the live context-sensitive Settings hints (`← → Adjust`, `Home End Lowest / highest`, `↑ ↓ Choose`, `Esc Close list`) and Credits hints (`mouse-wheel Scroll`, `Enter Confirm`).
   - **Done when**: Pause uses `#sys-hints` (32 px at bottom 43, holding `#close`) and Settings/Credits show a single bottom hint row at `left: 128px; bottom: 48px` with no duplicate row.

4. **File**: `unity/AthenHill/Assets/AthenHill/Scripts/CityHud.cs` (`pause-shade` linear compensation)
   - **Notice (no action required beyond `REQUESTS.md`)**: `StartupMenuShade` now has `[UxmlAttribute] public bool LinearCompensated` and automatically applies the `unity_alpha` linear-light mapping whenever the element carries class `sys-pause-shade`. So `hud-talk`'s existing `REQUESTS.md` contract (`pause-shade` with class `sys-pause-shade`) already activates linear-light compensation automatically.
