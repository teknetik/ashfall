# Trade station screens (Wave 1B)

Built 25 November 2026 for the Ashfall diegetic interface programme against
`art/ashfall_interface_20261124/boards/RULES.md` (rules 1, 2.2, 3, 4, 7),
`art/ashfall_interface_20261124/boards/trade/SPEC.md`, and `boards/VERIFY-1.json`.

## Files owned and changed

`A = unity/AthenHill/Assets/AthenHill`

| File | Role |
| --- | --- |
| `A/Scripts/Interface/Station/TradeStationKit.cs` | Shared Wave 1B helpers: `ModalHost` (`station-trade` / `station-counter` / `station-overlay` classes, procedural left-to-right counter `#shade` gradient, `#close` hint styling & restore, non-draggable hold), `StationButton` (RULES 2.2 focus bar + `Bracket` inset -3 + `CutFrame`, RULES 3 disabled `0.45` + `lock` icon + `KeyCap` removed + amber refusal flash), `PackReadout` (shared `FIELD PACK` slots, pack weight + `LineMeter`, carry + `OVER`), `NoticeLine`, `HintRow` (RULES 1.1), `WorldBracketAnchor` (world-to-panel 28 px `Bracket` + Elbow `LeaderLine`), and `KeepFocusVisible(scroll, 5f)` (SPEC §2.1). |
| `A/Scripts/MerchantPanel.cs` | Family 1 counter display (`CityState.Shop`): BUY, SELL, MAGAZINES for Mira, Brann, Tamsin, Nadje. Left-hand solid display (`CutFrame` cuts `28 8 28 8`, `bg-panel-deep`, notch 430/380), sign header, balance, tabs with 2 px cyan active underline, chips with RULES 3 lock when disabled, ledger rows with RULES 2.2 focus bar + bracket, card with kind chip, `IN PACK`/`MADE` tags, flexible picture box (112 px min), vertical `ScrollView` middle (comparison line, consumable/stack `LineMeter`s, pinned recipe row + Lock, facts, `ItemFacts` table + unmet-requirement warning inside the scroll, `TEACHES`, description), docked checkout, notice line, and footer (`PackReadout` + RULES 1.1 hints). Narrow 640 px layout when nothing is selected; single-column inspect mode only under `.small-window` + Larger Text. |
| `A/Scripts/Loot/LootPanel.cs` | Family 2 Lattice overlay (`CityState.Loot`): right-hand column (`left: 1220`, `top: 140`, `width: 600`) on a soft feathered dark falloff (`OcularTextures.ApplySoft`), world `Bracket` + Elbow `LeaderLine` anchored to `session.ActiveLoot`, 4-column grid (`141 x 96` cells, arrow navigation, 5 px scroll padding), docked horizontal-top item card below the grid, `PackReadout`, pinned recipe row, `NoticeLine`, `StationButton` actions (`R` Take all, Take 1, Take stack, `I` Inventory), and RULES 1.1/7 white hint row with `#close` at the end. |
| `A/Scripts/Home/StashPanel.cs` | Family 2 Lattice overlay (`CityState.Stash`): frameless two-grid overlay (5 cells/row, `88 x 74`, empty cells to pack/locker capacity, 6 rows visible / 5 Larger Text) on feathered dark falloffs, floating vertical item card (`left: 640`, `width: 312`) vertically aligned with the selected row, bottom band with selection line, `NoticeLine`, six `StationButton` actions (disabled `Take 1` / `Take stack` / `Store 1` / `Store stack` use RULES 3 `0.45` + `lock` icon), and RULES 1.1/7 white hint row with `#close` at the end. |
| `A/Scripts/Home/RestPanel.cs` | Family 2 Lattice overlay (`CityState.Rest`): world `Bracket` + Elbow `LeaderLine` anchored to `session.ActiveHome.bunk`, cut-corner plate (`left: 1100`, `top: 300`, `width: 560` / `640` Larger Text), `BUNK` header, two body paragraphs, three `StationButton` choices (`moon`, `sun`, `clock`) with RULES 2.2 focus bar + brackets, and RULES 1.1 hint row with `#close` at the end. |
| `A/Resources/Interface/StationTrade.uss` | Scoped stylesheet (`#modal.station-trade`, `#shade.station-counter-shade`, `#shade.station-overlay-shade`) loaded by `CityHud.cs` right after `Station.uss`. Uses kit tokens only, RULES 4 3 px vertical scroll tracks, square atlas rules for `.equipment-*-icon`, and Larger Text + 720p rules. |
| `A/Tests/Editor/MerchantPanelTests.cs` | Preserves all existing assertions and adds `TradeStationRulesApplyLockIconsScrollableCardAndScopedStyles` covering non-draggable counter hold, RULES 3 lock icons on disabled trade & locker Take buttons, unmet-requirement warning inside `merchant-detail-scroll`, detached bunk build, and `StationTrade.uss` scoping. |
| `unity/tools/check_trade_native.py` | Real-input native check across Mira, Brann, Tamsin (including MAGAZINES), Loot, Home locker, and Bunk. |
| `unity/tools/capture_trade_native.py` | Native capture suite across 13:00, 20:30, 1280×720, and Larger Text, producing contact sheets. |

## `VERIFY-1.json` findings addressed

1. **Larger Text unmet-requirement clipping (`counter-mira-larger-text`):** The card head and checkout stay docked while the picture box shrinks to `112 px` minimum (`min-height: 112px`) and all card facts (`ItemFacts` table, `You do not meet its requirements (in red)`, `TEACHES`, description) sit inside `#merchant-detail-scroll` (`ScrollView`, RULES 4 3 px cyan track; never `overflow: hidden` on text).
2. **RULES 1.1 key hints:** 14 px caps 600 `white` glyph in 22 px `KeyCap` (18 px in 28 px under Larger Text), 16 px Text-400 hint words (20 px Larger Text), one key per cap, 8 px cap-to-word gap, 24 px between hints; `white` words over soft dark falloff on scene overlays (`Loot`, `Stash`).
3. **RULES 2.2 focus look:** 2.5 × 20 px `cyan-bright` bar + `Bracket` (inset -3 on `CutFrame` elements) + `bg-raised` band on rows and buttons; `Bracket` 1.5 px `cyan-bright` on tabs, chips, search, grid cells, and `#close` hint; selection uses `CutFrame` `cyan` 1.5 px only, never the bar.
4. **RULES 3 unavailable/refusal look:** Disabled controls (`merchant-trade`, `merchant-sell-all`, disabled filter chips, locker `Take 1` / `Take stack` / `Store 1` / `Store stack` / `Store all`, loot actions) use `0.45` opacity, replace leading icon with `lock` (except owned magazine `check`), hide `KeyCap`, and place un-dimmed `amber-text` reason lines directly under actions.
5. **Held station screens (`VERIFY-1.json` Q2 default):** Station screens are held in place via `NoDragClass` + `CtrlClickClass` and zeroed translation; `FIN/a4/requests-trade.md` requests `CityHud.windowLayout.Hold` plus `ConversationCamera` in `Shop` and lens-only HUD in station states.

## Verification

*(Updated after Edit Mode, native check, and capture runs complete.)*
