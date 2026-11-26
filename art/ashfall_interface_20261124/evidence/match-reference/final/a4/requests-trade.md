# Cross-track requests from Wave 1B (`trade`)

Created 25 November 2026. None of these block Wave 1B — all four screens (`MerchantPanel`, `LootPanel`, `StashPanel`, `RestPanel`) work gracefully today via `TradeStationKit.ModalHost` and `StationTrade.uss`. These requests land cleanly in integration / sibling tracks so the surrounding camera, HUD, and window layout match `boards/trade/SPEC.md` and `boards/VERIFY-1.json` defaults.

## 1. `A/Scripts/Camera/ConversationCamera.cs` (`hud-talk` / camera owner)
- **Request:** Let `ConversationCamera.Wanted` hold while `session.State == CityState.Shop` (in addition to `Dialogue`), keeping the framing the conversation already chose (trader right of centre) when the conversation camera setting is on (`boards/trade/SPEC.md` §4.8, `VERIFY-1.json` Q2 default).
- **Current fallback:** Without this, the camera returns to follow camera when `Shop` opens (matching board `counter-today-camera`), and the left-side counter still works cleanly.

## 2. `A/Scripts/CityHud.cs` (`hud-talk` / integration owner)
- **Request A (Hold station modals):** Include `CityState.Shop`, `CityState.Loot`, `CityState.Stash`, `CityState.Rest` in `windowLayout.Hold(modal, ...)` so any saved modal drag offset is cleanly suspended by `HudWindowLayout` (`VERIFY-1.json` Q2 default).
  - *Current fallback:* `TradeStationKit.HoldStation` adds `NoDragClass` + `CtrlClickClass` on the panels and `ModalHost` zeroes `modal.style.translate` on open and restores it on leave.
- **Request B (Lens-only HUD in station states):** Pass `station = state is Shop | Loot | Stash | Rest` to `OcularFrame` (`OcularContext.cs` / `OcularMarks.cs`), keeping only the `OcularFrameLines.Lens` curves and hiding the hotbar, vitals, compass, mission, and needs while a station screen is open (`boards/trade/SPEC.md` §1.2, Q4 default).
  - *Current fallback:* The station screens draw over the HUD and remain readable; under `Full` HUD mode the hotbar/vitals sit behind the counter footer and locker band until `OcularFrame.station` lands.
- **Request C (Station modal classes & stylesheet fold):** At Wave 1 integration, fold `Resources/Interface/StationTrade.uss` into the `/* BEGIN trade section */` block of `Resources/Interface/Station.uss` and remove the temporary `StationTrade` entry from `CityHud.cs`.

## 3. `A/Scripts/UiNavigation.cs` (shared UI owner)
- **Request:** Optional `float margin = 0` parameter on `UiNavigation.KeepFocusVisible(ScrollView scroll, float margin = 0)` so focus brackets with `Inset = -3` are never clipped at scroll viewport edges (`boards/trade/SPEC.md` §2.1).
- **Current fallback:** `TradeStationKit.KeepFocusVisible(scroll, 5f)` provides this directly for `#merchant-scroll`, `#merchant-detail-scroll`, `#loot-cache-scroll`, `#stash-pack-scroll`, and `#stash-locker-scroll`.

## 4. `A/Scripts/CityAudio.cs` / `design/vector/icons.json` (optional polish)
- **Audio (`VERIFY-1.json` Q5 default):** Plain system cues (`system_open` / `system_close` / `system_move` / `system_select`) for station focus & navigation, and `lattice_scan_lock` / `lattice_scan_lost` / `lattice_sync` for overlays. Today `CityAudio` exposes only `Trade`, `Unavailable`, `LatticeOpen`, `LatticeLink`; trade and refusal cues remain intact.
- **Icons (`boards/trade/SPEC.md` Q8 default B):** Optional redraw of `mouse-left` / `mouse-right` in `icons.json` for clearer distinction at 20 px across all families.
