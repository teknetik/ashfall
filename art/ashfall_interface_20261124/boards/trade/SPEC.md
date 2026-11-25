# Trade: counters, loot, the home locker and the bunk

Target boards and specifications, third round, 24 November 2026, for whoever rebuilds these screens in Unity next.
Nothing here was built or run in the game. A = `unity/AthenHill/Assets/AthenHill`. Citations give the member or selector
and the line in this worktree as read on 24 November 2026; several of these files are being edited by other agents, so
find by the member name if a line has moved. Values on the boards are a plausible save made of real items; every number
is a catalog value or derived with the game's own formula (section 12 lists what is assumed).
`boards/RULES.md` is binding on this family; section 2 says how it was applied. What changed since the first round, and
why, is in `CHANGES-2.md`; what the third round changed (the two reviewers' seven findings on the round-two boards) is
in `CHANGES-3.md`.

| Screen | `CityState` | Family | Boards (`png/<name>.png`, page `<name>.html`) |
| --- | --- | --- | --- |
| Merchant counter | `Shop` | 1 counter display | `counter-mira-buy` (main), `counter-mira-tab-focus` (focus on a tab), `counter-mira-search` (focus in the search field), `counter-mira-pack-full` (refused: slots), `counter-mira-larger-text` (Larger Text, the card scrolled to the unmet requirement), `counter-small-stock` and `counter-small-inspect` (`small-window` with Larger Text: stock, then Details / trade), `counter-today-camera` (today's follow camera), `counter-brann-sell-made` (a made item, focus on the trade button), `counter-brann-sell-salvage` (Sell one and Sell 14), `counter-brann-pinned` (a part for the pinned recipe, focus on Lock), `counter-tamsin-magazines` (longest name), `counter-tamsin-mag-owned`, `counter-tamsin-mag-short` (credits short), `counter-tamsin-mag-larger-text` (the shelf with Larger Text, the longest name focused), `counter-tamsin-cannot-afford`, `counter-tamsin-trade-done` (the notice after a trade), `counter-tamsin-over-weight` (refused: carry, OVER), `counter-nadje-sell-empty` (nothing to sell, card column collapsed, focus on Close) |
| Loot | `Loot` | 2 Lattice overlay | `loot-heap-day` (main, 13:00 sun, pinned recipe), `loot-heap-night` (20:30, after a take, pointer over Close), `loot-strongbox-pack-full` (Take all with a full pack), `loot-third-person` (follow camera, colonist in frame) |
| Home locker | `Stash` | 2 Lattice overlay | `locker-main` (main, carry OVER), `locker-stored-salvage` (after Store all salvage), `locker-empty` (first visit), `locker-take-refused` (a locker stack selected, Take refused), `locker-full-larger-text` (Larger Text, Store refused: locker full) |
| Bunk | `Rest` | 2 Lattice overlay | `rest-main`, `rest-larger-text` |

Also: `sheet-1.png` (counters, 20 boards) and `sheet-2.png` (overlays, 11 boards, then `q8-mouse-icons`: the
comparison for question 8, an annotation board, not a design), 3824 px wide, 8-bit; 1280 x 720 checks
`png/<name>-720.png` for `counter-mira-buy`, `counter-mira-larger-text`, `counter-tamsin-mag-larger-text`,
`loot-heap-day`, `loot-heap-night`, `locker-main`, `rest-main`, with 300 % crops of the smallest lettering
`png/<name>-720-crop-<k>.png`; the contrast record `work/contrast-2.json`; the hint spacing of every board
(`tools/gaps.py`, 24 everywhere). First-round pictures are kept in `round-1/`. Rebuild: `python3 -I tools/backdrops2.py`,
`python3 -I tools/build.py`, `python3 -I tools/render.py [names]` (`--720`, `--bare`, `--measure`, `--sheets`),
`python3 -I tools/crops720.py`, `python3 -I tools/contrast.py names`, `python3 -I tools/gaps.py`,
`python3 -I tools/q8_mouse.py` (before `--sheets`), `python3 -I tools/look3.py` (inspection montages in `work/look3/`).

**Torr** offers no counter. His conversation has no `shop` choice (`A/Data/npc_torr.asset:60-198`); he refuses to sell
armour (`:62`) and his `fabricator` choices (`:147`, `:175`) go to the armour bench (benches family). Mira, Brann, Tamsin
and Nadje are the four counters (`action: shop` in `A/Data/npc_mira.asset:32`, `npc_brann.asset:103`,
`npc_tamsin.asset`, `npc_nadje.asset`).

## 1. Two families

ARCHITECTURE 1 puts stations outside the Anchor: drawn on the screen as the station's own display, in the shared
language, without the Anchor frame. The brief, section 7: "Do not force every interaction into the same holographic
window." Two families, no more.

**Family 1, the counter display.** A counter is the trader's equipment and the trader stays in the conversation
(`ActiveNpc` survives Dialogue → Shop, `GameSession.Choose`, `A/Scripts/GameSession.cs:203`), so the screen is the
trader's own ledger: a solid upright display with the counter's sign at its head, standing in the **left** part of the
frame so the trader stays where the conversation camera already framed them (right of centre). Solid backing
(`bg-panel-deep`), no beam, no wrist, no tilt.

**Family 2, the Lattice overlay (loot, locker, bunk).** A cache, a locker and a bunk have no screen; the colonist looks
at them, so the Lattice brackets the object (where there is room beside it) and lays its readout beside it in the
ocular HUD's language: lettering with the halo over a soft falloff, item cells on cell backings, one card plate. The
colonist cannot move or look while these states are open, so nothing tracks.

### 1.1 Where each screen goes, and why

- **Counter**: left column, x 64 to 1144, vertically centred, height from its content (section 3.2). The conversation
  camera puts the trader right of centre (the conversation boards and the conversation camera's own captures), so the
  display does not cover them and the camera does not have to move.
- **Loot**: one column at x 1220-1820, top 140, on the right; the bracketed cache is left of it in first person
  (`loot-heap-day`, `loot-strongbox-pack-full`) and the colonist stands in front of the cache in third person
  (`loot-third-person`). The card stands **under the grid**, inside the column, so it never covers the cache, the
  bracket or the leader's start.
- **Locker**: first person at arm's length, the locker fills the middle of the frame (`home-inside-fp.png`, 1:1), so
  there is no room beside it for two grids. The pack column stands at x 140, the locker column at x 968 (over the
  locker's doors), the card between them (x 640-952) level with the selected row. **No bracket** on the locker: the
  review's alternative ("drop the bracket if the column has to stay on the doors").
- **Bunk**: a plate right of the bracketed bunk, leader from the bracket's top-right corner to the plate's head.

### 1.2 The Lattice HUD in station states (new)

Today `CityHud.Refresh` keeps the HUD shown but disabled in every modal state (`Show("hud",!startup)` and
`SetEnabled(!isModal||atBench)`, `A/Scripts/CityHud.cs:355`), and `OcularRules.Target` treats a window like the Device
state, so every edge group stays at full opacity (`edges=f.state==OcularState.Device||f.window`,
`A/Scripts/Interface/Lattice/OcularContext.cs:138`). That puts the hotbar, the level block and the vitals under the
counter's bottom edge and the locker's band, and the mission block under the locker's pack column.

**Target:** in `Shop`, `Loot`, `Stash` and `Rest` the HUD keeps **only the lens** and every other group gives way:

- `OcularFrame` gains `station` (true in those four states); `OcularRules.Target` returns `g==OcularGroup.Frame?1:0`
  when it is set, as it already does for the lower-third conversation (`if(f.lowerThird)return 0;`, `:133`).
- `OcularFrameLines` (`A/Scripts/Interface/Lattice/OcularMarks.cs:14`) gains a `Lens` mode beside `Quiet` (`:26`):
  only the top-corner arcs (TopLeft, TopRight runs), the four side boxes (MiddleLeft, MiddleRight) and the two lower
  lens curves (`0,780 … 58,948` and its mirror); not the compass runs, the level plate, the hotbar base or the needs
  plate, whose contents are hidden. The boards draw exactly these runs (`build.py` `hud_frame`).
- Nothing is lost: the counter shows credits in its head and the pack's three figures in its foot; the overlays show
  the pack readout; the colonist cannot act while they are open (`PlayerMotor.Blocked`, ARCHITECTURE 2.1).
- Owner: the Ocular HUD package (`OcularContext.cs`, `OcularMarks.cs`, `CityHud.cs`), ARCHITECTURE 8. Question 4.

## 2. Shared rules applied (`boards/RULES.md`)

`boards/RULES.md` (24 November 2026) binds this family; where this SPEC and RULES disagree, RULES wins. The table says,
rule by rule, what the boards draw; the third round's changes are marked **(r3)**. One local decision departs from the
letter of RULES 2.2 and says why (the Bracket's inset on outlined elements, row "2.2 Focus at stations").

| RULES | Applied here |
| --- | --- |
| 1.1 One hint | KeyCap 22 high (28 Larger Text), min 22 wide, 5 side padding, line 1.5 `white-dim`, radius 2; glyph caps 600 at 14 (18), `white`; 8 to the word; word text 400 at 16 (20), `white-dim` on a backing (counter, bunk plate), **`white`** over the scene (loot, locker rows). **(r3)** The lettering halo (`0 0 3px` halo 0.85, `--af-glow-halo`) is on the cap glyph, the word and the `/` `+` signs on **every** backing, the counter's included, as `apps.css:49/56`, `benches.css:55/59` and `system.css:74/81` draw it (until round two it was only under `.over`). 24 between hints, measured on every board from the end of one word to the next cap or icon (`tools/gaps.py`: 24 on all 30 boards, 0 off); one key per cap. Mouse input is the kit icon `mouse-left` / `mouse-right` at 20, **(r3) 25 at Larger Text** (20 x 1.25, as `apps.css:61` and `system.css:289`; it was 24), `white-dim`, in place of a cap. Alternatives with `/`, chords with `+`, pairs (`↑ ↓`) 4 apart. Left and right are hard to tell apart at 20: question 8 and `png/q8-mouse-icons.png`. |
| 1.2 Order, way out | The counter's `#close` is drawn as a hint (`[Esc] Close`) at the right end of the display's head, and the foot does not repeat it. On the loot, locker and bunk the `#close` Button is the last hint of the bottom row. **(r3)** It is a Button with padding 0 8, so its margin-left is **16**: 16 + 8 = the 24 of every other hint (it was 24 + 8 = 32; `conversation.css:186` does the same); first in a row (the counter head) it has no margin. |
| 1.3 Dropping | The counter foot's hints are class E (`↑ ↓ Item`, `Tab Select`) and D (`Enter Confirm`); under Larger Text, and always on the narrow 640 display, they wrap under the pack readout (8 below it, starting at its left) instead of dropping (none drops at 1080p). The overlays' rows hold class B/C hints and the way out and fit at both sizes. R Take all and I Inventory are not repeated as hints because their buttons carry the KeyCap (class D). |
| 2.2 Focus at stations | Rows and buttons: bar 2.5 x 20 `cyan-bright` 4 from the left edge (16 high on the 32-high Lock button), `Bracket` 8, line 1, `cyan`, band = the element's own `bg-raised` fill, lettering `white`. Cells, tabs, the search field and the `#close` hint: no bar; `Bracket` line 1.5 `cyan-bright`, 12 on cells, 6 on tabs, search and the hint, fill `bg-raised`, lettering `white`. **Where the Bracket sits:** on elements that carry a `CutFrame` outline (ledger rows, which are selected when focused, buttons, item cells, the bunk's choices) it is the kit Bracket with **`inset="-3"`** (KIT.md Bracket: negative goes outside), 3 px outside the border box; on the border box (inset 0, RULES 2.2's letter) it would lie on the outline (`cyan` 1.5 on a selected row or cell) and only the corner cuts would change, so focus and selection would look almost the same (REVIEW-1 finding 6). Tabs, the search field and the `#close` hint have it on the border box, as conversation draws its reply and hint. **(r3)** Because those brackets stand 3 px outside, every ScrollView that holds such elements keeps room for them (section 2.1). Pointer hover is the weaker form: **(r3)** the band at 0.45 (`bg-raised` 0.7 x 0.45 = `rgba(11, 38, 43, 0.315)`, as `conversation.css:187`), KeyCap outline `cyan`, word `white`, no bar, no brackets (`loot-heap-night`: pointer over Close). |
| 2.2 Selection | `CutFrame` outline `cyan` 1.5 in the element's cut, fill `bg-raised`, lettering `white`, no bar. A focused row or cell is also selected (focus selects: `MerchantPanel` row `FocusInEvent → Select`, `MerchantPanel.cs:135`; loot and locker cells, `LootPanel.cs:228`, `StashPanel.cs:183`), so it shows both. |
| 3 Unavailable | 0.45 on the whole control, its leading icon replaced by `lock` 16 (Take 1 / Take stack, Store 1 / Store stack, the trade button, the disabled chips), its KeyCap removed, no focus. The owned magazine keeps its own icon (`check`, the state's own icon). The reason line directly under the control: icon 16 + 6 + text 500 at 16 (20), both `amber-text`, wrapping, never dimmed; where the game has no reason string (the locker's Take 1 / Take stack when a pack stack is selected) none is written (question 6). |
| 3 Refused / notices | A refusal the game raised (`modal-notice`, `loot-result`) is `warning` 16 `amber` + text `amber-text`; information is `info` 16 `cyan` + text `white`. Over a limit: the figure in `amber-text` and the word `OVER`, never red. |
| 4 Overflow | Every list and the counter's card are ScrollViews with the 3 px track: tracker `cyan-faint` at the right edge of an 8 px hit area, dragger `cyan-dim`, at least 40 long, shown only when the content is taller; content keeps 11 of right padding. Only a scrolled viewport's top or bottom edge cuts a line, and only while the track shows. The counter's picture box gives way first (260 down to 112), then the card's middle scrolls; the head and the checkout never scroll. **(r3)** The lists that hold focusable outlined elements keep 5 px of room round them for the focus brackets (section 2.1). A shelf name or meta line that cannot fit at Larger Text wraps (`.af-wrap`, at most two lines) and its row grows from 64; on `counter-tamsin-mag-larger-text` none has to (the longest, "Ward Armourer's Digest · Liners & Plates", ends about 80 px before the price at 23 px). |
| 7 Tabs | Selected tab: label `white` + 2 px `cyan` underline at the label's foot (not `cyan-bright` with a glow). |
| 7 Lettering tones | No lettering in `cyan-dim` or `cyan-faint`; section heads in the card are caption 14 caps `cyan`, quiet captions `grey`. |
| 7 Disabled | 0.45 everywhere. |
| 7 Hint rows over the scene | A falloff texture behind the overlay columns reaching well beyond them (`tex/vig-loot.png`, `tex/vig-locker.png`: rounded rectangles 30 px beyond the column, blurred 44 px, `#020809` at 0.78; by day at 1.0, at 20:30 at 0.85), words `white`; measured in section 10. |

### 2.1 Room for focus brackets inside a ScrollView (third round)

A ScrollView's content viewport clips its children, so a Bracket 3 px outside a cell or row at the edge of the list was
cut (the reviewers' crops `../verify-1-builder/loot-cell-x5.png`, `loot-night-cell-x3.png`: cell 0, which takes focus
on opening, lost its top-left bracket and half of two others; the counter's first ledger row lost the same). Three
lists: `loot-cache-scroll`, `stash-pack-scroll` / `stash-locker-scroll` and `merchant-scroll`.

- **The viewport stands 5 px outside the list** on the left and top (`margin-left: -5px; margin-top: -5px` on the
  ScrollView) and its **content container has padding 5** on those sides (right 11 for the track, RULES 4), so the
  cells and rows stay exactly where they were and the brackets (3 px out, plus their 1 px halo) are inside it.
- **Below**: a grid cell keeps its own 8 px bottom margin, so a grid's viewport is `5 + rows × (cell height + 8)` high
  (loot 5 + 104 per row, locker 5 + 82 per row) and shows nothing of the next row. The ledger's rows keep only 2, so its
  viewport also reaches 5 below the list (`margin-bottom: -5px`, content `padding-bottom: 3px`, height rows × pitch + 8, pitch 42, 50 at Larger Text, 54 / 66 on the shelf).
  Nothing outside the lists moved.
- **Keyboard focus kept in view**: `UiNavigation.KeepFocusVisible` calls `ScrollView.ScrollTo(target)`, which stops
  with the target's own edge on the viewport's edge, so a focused cell at the bottom of the view would lose its lower
  brackets again. For these three lists, keep the target **5 px inside**: after `ScrollTo`, if the target's bounds are
  within 5 px of the viewport's top or bottom, move `scrollOffset.y` by the difference, clamped to the scroll range (a
  margin parameter, default 0, so other callers are unchanged). Presentation only.
- In USS: `#loot-cache-scroll, #stash-pack-scroll, #stash-locker-scroll { margin-left: -5px; margin-top: -5px; }`,
  their `.unity-scroll-view__content-container { padding: 5px 11px 0 5px; }`; `#merchant-scroll` the same with
  `margin-top: 1px` (the ledger's 6 less 5), `margin-bottom: -5px` and `padding-bottom: 3px`.

## 3. Shared parts (the Anchor's inventory look, at station sizes)

| Part | Drawn as | Source |
| --- | --- | --- |
| Item cell | `CutFrame` cut 6, line 1.5 `cyan-faint`, fill `bg-cell`; the item's picture (`ItemSpec.icon`) inset 4 / 14; count bottom right 8 / 3 in, count step 16 Num 600 `white`; `lock` 16 `amber-text` top left when locked; selected and focused as section 2. Empty cells to capacity: line 1 `cyan-faint`, fill halo at 0.35. Sizes are screen sizes for each overlay (loot 141 x 96, locker 88 x 74), not the Anchor's panel-unit cell (`.inventory-tile` 18.7 % x 52 units, `A/Resources/Interface/Anchor.uss:858-871`); only the look is shared. | `.inventory-tile.selected > .pack-tile-frame` and `:focus` (`Anchor.uss:875-880`), `StashPanel.TransferTile` (`StashPanel.cs:202-213`) |
| Ledger row | 40 high (48 Larger Text), 2 apart; icon 28, name body 18 `white-dim` (`white` when selected), carried data 18 `white-dim` 84 wide, unit price data 18 `amber-text` 100 wide; shelf rows 52 (64) with the meta line 16 under the name. | `MerchantPanel.Refresh` rows (`MerchantPanel.cs:122-136`) |
| Card | head: kind chip 36 x 34 (`CutFrame` cut 6, line 1 `cyan`, fill `cyan-dim/0.55`, `InventoryView.KindIcon` 22 `cyan-bright`); name heading 24 (mint uncommon, amber rare; wraps to two lines); kind line caption 14; tags (`IN PACK`, `MADE`); picture box (`CutFrame` cuts "10 0 10 0"); bars (`LineMeter`, label caption 96, value count 16); facts (text 400 at 16 labels `white-dim`, Num 600 at 16 values, 1 px `cyan-faint` rules, heads caption `cyan`, unmet rows `red` with "· unmet"); description text 400 at 16, line 21. | `InventoryView.KindIcon` (`InventoryView.cs:79-95`), `ItemFacts.Render` (`ItemFacts.cs:156`: "· unmet"), `ItemDetailsView.ShowItem` (`ItemDetailsView.cs:68-92`) |
| Pack readout | `FIELD PACK` label 18 `white-dim` · `n / m SLOTS` · `back-pack` + pack weight / storage (`0.0 / 0.#` kg) + `LineMeter` 90 (Low from 90 %, Critical full, amber, hatched) · `carry` + carried / carry capacity; a figure over its limit `amber-text` and `OVER`. | `CharacterModel.PackSlotsUsed`, `PackSlotCapacity`, `CarryWeight`, `CarryCapacity`, `StorageCapacity` (`A/Scripts/CharacterModel.cs:84-85, 154-160`) |
| Button | `CutFrame` cut 6, line 1.5 `cyan-dim`, fill `bg-raised`, 40 high (46), padding 0 16, label 18 caps 600 `white-dim`; primary: line `cyan`, fill `cyan-dim/0.55`, label `white`; KeyCap before the label where the button answers to a key (R, I). Labels exactly as the game writes them. | RULES 7 (button label case) |
| Prices | `amber-text` with " cr"; balance in the counter head value 22 `amber-text` with `credits` 22 `amber` and the amber glow. | |

## 4. Merchant counter (`CityState.Shop`)

**Opens** from a conversation reply with `action == "shop"` (`GameSession.Choose`, `GameSession.cs:203`); **closes**
with Esc or `#close` through `GameSession.Close` to Play. The colonist is blocked; personal-application keys are inert.

**Files** (presentation only): `A/Scripts/MerchantPanel.cs` (build order and classes; `Trade` `:241-248` and `SellStack`
`:249` unchanged), `A/Scripts/CityHud.cs` (modal classes `:364-369`: add `station`, `station-counter`; head texts
`:397-403`), `A/Resources/Interface/Station.uss` (new, ARCHITECTURE 5), `A/Scripts/Camera/ConversationCamera.cs:83`
(section 4.8). `LatticeTerminal.uss:164-234` (merchant rules) and `MerchantPanel.uss` retire for this state.

**Names kept** (HudPanelsTests, MerchantPanelTests, native scripts): `shop-panel`, `merchant-toolbar`,
`merchant-tab-buy|sell|magazines`, `merchant-balance`, `merchant-columns`, `merchant-browser`, `merchant-search`,
`merchant-filters`, `merchant-filter-<all|supplies|parts|equipment|implants|mods>`, `merchant-ledger-header`,
`merchant-scroll`, `merchant-item-<id>`, `merchant-empty`, `merchant-count`, `merchant-inspect`, `merchant-back`,
`merchant-detail`, `merchant-detail-scroll`, `merchant-rarity`, `merchant-name`, `merchant-art`,
`merchant-description`, `merchant-pinned-part`, `merchant-pinned-progress`, `merchant-lock-part`, `merchant-facts`,
`merchant-effects`, `merchant-checkout`, `merchant-price`, `merchant-after`, `merchant-actions`, `merchant-trade`,
`merchant-sell-all`, `merchant-reason`, `merchant-capacity`; host names `shade`, `modal`, `close`, `modal-title`,
`modal-subtitle`, `modal-notice`, `modal-footer-right` (its text stays whole for tools, RULES 1.3). The constructor,
`Opened/Refresh/Select/SetMode/ShowShelf`, the roving `tabIndex`, and the texts tests read ("Buy one · 4 cr",
`merchant-after` with the balance, `merchant-sell-all`) do not change.

### 4.1 Content

| Shown | Source |
| --- | --- |
| Sign `BASIC GENERAL` / `SALVAGE` / `FIELD SUPPLY` / `CARAVAN MARKET` (upper-cased in code) and the trader line | `ShopProfile.title`, `subtitle` (`npc_mira.asset:76-77`, `npc_brann.asset:559-560`, `npc_tamsin.asset:176-177`, `npc_nadje.asset:93-94`), set at `CityHud.cs:400` |
| Balance "25 cr" | `merchant-balance` (`MerchantPanel.cs:109`); start 25 (`A/Data/CityCatalog.asset:15`) |
| `[Esc] Close` in the head | `#close`, text "Close · Esc" (`CityHud.cs:380`), drawn as KeyCap + word |
| Tabs BUY, SELL, MAGAZINES (only with `ShopProfile.magazines`) | `MerchantPanel.cs:60-62, 108-109`; icons `inventory`, `credits`, `journal` from `icons.json` |
| Search "Search"; chips All … Mods, disabled when the trader has none of that category | `MerchantPanel.cs:66, 70-71, 113` |
| Ledger header ITEM / CARRIED / UNIT (shelf: ITEM / UNIT) | `MerchantPanel.cs:72-75` |
| Rows: icon, name, carried, unit price; shelf rows "Digital magazine · 3 schematics · New" / "· On your slate", "Owned" | `MerchantPanel.cs:122-136`; prices `MerchantStock.Price` (`:22`) |
| Count "31 of 31 items available", "11 of 11 carried items", "4 of 4 magazines · 1 on your slate", "1 of 31 items available" | `MerchantPanel.cs:142` |
| Empty "No matching items to sell. Try another category or clear the search." | `MerchantPanel.cs:141` |
| Card: name, "COMMON  /  SUPPLIES", chip glyph, picture, description | `MerchantPanel.UpdateDetail` (`:186-190`); shelf `:156` |
| Tags `IN PACK`, `MADE` | `PackPanel` inspector `Base(item,"IN PACK"…)` (`A/Scripts/PackPanel.cs:1005`); `MerchantStock.MadeTag` (`MerchantPanel.cs:17`) |
| Bars WATER +35, FOOD, STACK 2 / 20 | the Anchor's inspector builders: `PackPanel.AddConsumable` (`PackPanel.cs:1120`), STACK bar (`:1010`); new at the counter |
| "Worn now: Field Backpack" | `PackPanel.cs:1015` (comparison line); the counter's "DIRECT BONUSES VS …" lines (`MerchantPanel.cs:197-208`) stay for items with direct stats |
| Facts Unit weight, Carried, Stack limit, Buy price ("Not stocked"), Sell value ("Not purchased here") | `MerchantPanel.cs:191-192` |
| SLOT / STATS / CARRIES / REQUIRES rows | `ItemFacts.For` without the ITEM section (`MerchantPanel.cs:195-196`) |
| "You do not meet its requirements (in red)" | the Anchor inspector's sentence (`ItemDetailsView.ShowItem`, `ItemDetailsView.cs:85`, when `ItemFacts.AnyUnmet`); new at the counter, shown with `warning` in `amber-text` under REQUIRES |
| Pinned recipe "Charge Cell Core" / "Any capacitor · 1 carried · 0 in locker · 1 still needed" and Lock / Unlock | `merchant-pinned-part`, `RecipePinView.Progress` (`A/Scripts/Crafting/RecipePinView.cs:7-14`), `RecipePartProgress.Counts` (`CraftingModel.Pin.cs:59`), `RecipePinView.UpdateLock` (`RecipePinView.cs:16-24`; `MerchantPanel.cs:88-90, 182-185`) |
| TEACHES lines for a magazine, "· known" | `MerchantPanel.UpdateMagazineDetail` (`:160-171`); group labels `WardCrafting.asset:2915-2930`; modifiers `A/Resources/CharacterCatalog.asset:1231-1239` (rucksack), `:1668-1684` (pouches, hip belt) |
| PURCHASE / SELL VALUE / DOWNLOAD + price; "Balance after trade 21 cr", "Balance after download -20 cr", "Already on your field slate" | `MerchantPanel.cs:209, 172` (split into a label and a value) |
| Trade button "Buy one · 4 cr", "Sell one · 50 cr", "Download · 22 cr", "On your slate"; secondary "Sell 14 · 14 cr" | `MerchantPanel.cs:213, 174, 216-218` |
| Reasons "One item per purchase. Select equipment in your pack to fit it.", "Items and credits transfer together.", "Not enough credits for this item.", "This item stack is full.", "Not enough pack slot capacity.", "Not enough carrying capacity.", "You need 20 more credits.", "Every schematic in this issue is already on your slate.", "Downloads to your field slate; …" | `MerchantPanel.cs:214, 175`; `FriendlyReason` (`:225`); capacity reasons `CharacterModel.cs:359-361` through `ShopModel.Validate` (`A/Scripts/ShopModel.cs:85-96`) |
| Notice after a trade "Bought Cartography Mk I Chip for 16 credits. Open Lattice (F1) after leaving the counter to install it." | `modal-notice` (`CityHud.cs:360, 376`); `ShopModel.Trade` message (`ShopModel.cs:136`) + `GameSession.Trade` (`GameSession.cs:233-235`) |
| Pack readout | `MerchantPanel.cs:143` (`merchant-capacity`), drawn as the shared readout |
| Hints `[↑][↓] Item`, `[Tab] Select`, `[Enter] Confirm` | `MerchantPanel.Navigate` (`:256-261`); the modal Tab cycle; the footer text "Select · Inspect     Buy / Sell · Trade     Esc · Close" (`CityHud.cs:402`) stays in `modal-footer-right` for tools |

### 4.2 Layout at 1920 x 1080

Display `#modal.station-counter`: left 64, width 1080 (640 with no card), vertically centred, height from its content
(830 for 13 rows with a card, 560 with no card). `CutFrame` cuts "28 8 28 8", line 1.5 **`cyan`**, fill
`bg-panel-deep`, marks length 16 `cyan-bright`, a 430 px heading tab on the top edge (`notch` 430, depth 8; 380 on
the narrow and `small-window` display); padding 18 / 22 / 14 / 22. Behind it, `#shade` carries `tex/shade-counter-2.png`
stretched (0.62 behind the display on the left, 0.12 over the trader on the right) instead of the flat dim.

- Head 58: `trade` 28 `cyan`, 12, sign heading 24 tracking 2 px `white` with `glow-text-white`; trader line body 18
  `white-dim`. Right: `credits` 22 + balance value 22 `amber-text`; rule 1 x 26 `cyan-faint`; `[Esc] Close` hint.
  Rule 1 px `cyan-dim` 8 below.
- Tabs row 46: tabs label 18 tracking 1.5 with icon 20, padding 0 10, 12 apart; inactive `grey`; active `white` +
  icon `cyan` + 2 px `cyan` underline 4 above the tab's foot. Search at the right, 300 x 34, `CutFrame` cut 4 line 1
  `cyan-faint` fill `bg-cell`, `search` 16 `grey`, placeholder `grey`, text `white`.
- Body: ledger 580 wide, 24 gap, card column 432 (collapsed when nothing is selected: `merchant-detail` hidden,
  `MerchantPanel.cs:181`).
  - Chips row 36: `CutFrame` cut 4, height 28, padding 0 10, 6 apart, line 1 `cyan-faint`, label caption 14; active:
    line 1.5 `cyan`, fill `bg-raised`, label `white`, a 3 px `cyan` bar along its foot (shape as well as colour,
    as `Anchor.uss:816-821`); disabled: 0.45 and `lock` 16 before the label.
  - Ledger header 24, caption `grey`; rows from 6 below (the viewport itself from 1 below, section 2.1); at most 13
    rows in view, 8 at least when a card is shown; the list scrolls with the track; count caption `grey` at the foot.
  - Card column: head, picture box (grows to 260, gives way to 112), the scrolling middle (bars, pinned row, facts,
    TEACHES, notes, description), then the checkout docked at the bottom: 1 px rule, label / price row (value 22
    `amber-text`), balance row (data 18; negative in `amber-text`), the trade button full width with "Sell n · x cr"
    beside it for salvage, the reason line.
- Notice line (only when `session.notice` is set): above the foot, 1 px rule, the notice per section 2.
- Foot: 1 px rule, the pack readout left, hints right; under Larger Text the hints wrap under the readout.

### 4.3 Interaction (unchanged)

Pointer: click a row (`Select`), a tab, a chip, the search field, the trade button, Sell n, Lock / Unlock, `Details /
trade`, `Back to stock`, `[Esc] Close`. Keyboard: Tab / Shift+Tab cycle; ↑ / ↓ step and select; Enter presses the
focused control; Esc closes. Focus order: tabs → search → chips → the selected row (roving tab stop) → Lock →
trade → Sell n → close. After a refused trade focus returns to the row (`MerchantPanel.cs:247`), so a disabled
button never holds focus: every refused board shows focus on the row. On opening, focus goes to the selected row, or
to the search field when nothing is listed (`FocusStock`, `:226-229`); `counter-nadje-sell-empty` shows Close after
Tab. **Inspect mode** (`merchant-inspect` "Details / trade", `merchant-back` "Back to stock", class
`merchant-inspecting`, `:80, 84, 230-240`) is shown only with `small-window` (`CityHud.cs:332`: window under 1500 x 900)
**and** Larger Text, one column at a time (`counter-small-stock`, `counter-small-inspect`); at 1280 x 720 with normal
text both columns fit (the panel scaler keeps 1080p units).

### 4.4 States (boards)

Main BUY (Mira, 25 cr, 4 / 40 slots and 5.0 / 30 kg from the native frame
`unity/evidence/lattice/20261124/native-final/shop-1080.png`); tab focus; search focus with "flask" (1 of 31); pack full
(40 / 40, a new kind refused); Larger Text (Implants, the card scrolled to its end so REQUIRES, the unmet sentence and
the description show); small window stock and inspect; today's camera; SELL a made item (Refined Alloy Plate 50 cr in
the same list as Scrap Alloy at 1 cr, `CityCatalog.asset:189, 462`); SELL salvage (Scrap Alloy ×14: "Sell one · 1 cr"
and "Sell 14 · 14 cr", focus on Sell 14); BUY a part for the pinned Charge Cell Core (`WardCrafting.asset:440-456`)
with focus on Lock; MAGAZINES (longest name "Ward Armourer's Digest · Liners & Plates", two lines in the card, one in
the ledger); the shelf with Larger Text (third round: the same name focused, one ledger line at 23 px, two lines in the
card at 30 px, the card's middle scrolling under a 112 picture box); a magazine owned (Packcraft Quarterly · Issue 12: button "On your slate" disabled with `check`, reason
with `check` not amber, because the game does not mark it rejected, `MerchantPanel.cs:176`); a magazine 20 credits
short ("You need 20 more credits.", `:175`, worded differently from the item refusal); cannot afford (Warden Patrol
Pack 120 cr at 47 cr, "-73 cr"); after a trade (the chip bought, its stack of 1 full, the notice with the F1 hint);
over carry weight (33.4 / 30 kg OVER, a medkit refused for carrying capacity, storage still under its limit so the
carry reason is the one `CharacterModel.cs:359-361` gives); nothing to sell (Nadje, card column collapsed).

### 4.5 Motion

| Event | Normal | Reduced Motion |
| --- | --- | --- |
| Open (Dialogue → Shop) | the dialogue lower third fades out over `panel-fold` 160 ms; the display fades in and settles 24 px rightward over `panel-unfold` 220 ms; the shade fades in 220 ms | fades only, 120 ms |
| Tab change | list and card cross-fade `app-switch` 160 ms | 100 ms |
| Focus moves | `Bracket.PlayLock()` (`select` 140 ms), band `hover` 90 ms | at once |
| Trade done | balance and carried count tween over `value-change` 240 ms; notice `notice-in` 200 ms | jump; 120 ms |
| Refused press | the control's outline turns `amber` for `press` 60 ms | the same |
| Close | `panel-fold` 160 ms | 100 ms |

Nothing waits for an animation: the state changes at once (ARCHITECTURE 3.4).

### 4.6 Sound

Trade and download `CitySoundCue.Trade`; refusal `CitySoundCue.Unavailable` (`GameSession.cs:240, 254, 266, 289`). The
display is a plain screen: `system_open` / `system_close`, `system_move` on focus moves and tab changes, `system_select`
on a chip (`audio/manifest.json`). No Anchor or Lattice sound. None was listened to.

### 4.7 What changes, what stays

Changes: the centred 860 x 440 window becomes the trader's display on the left; the frame, tabs, chips and focus follow
RULES; the card gains the Anchor's bars, comparison line, chip and tags and scrolls; the pack line shows three figures
with OVER; the notice line has a place on the display; the HUD keeps only the lens. Kept: every verb, gate, refusal,
list, filter, search, tab, order, count, text the tests read, the roving tab stop and the focus return to the row.

### 4.8 The camera

`ConversationCamera.Wanted` requires `Dialogue` (`A/Scripts/Camera/ConversationCamera.cs:83`), so today the camera
returns to the follow camera when the counter opens (`counter-today-camera`: Basic General from behind the colonist).
Target: let `Wanted` hold in `Shop` too, with no new composition: the framing the conversation already chose (trader
right of centre) is kept, and the display stands on the left where that framing has the colonist's back. Off when the
conversation camera setting is off; then the board `counter-today-camera` is what the player sees, and it still works
(the display covers the left of the stall, not the controls). The conversation family's boards frame the trader the
same way (`boards/conversation`, c03 / c15).

### 4.9 Ideas left out (the game does not hold or show the data)

"Made from parts worth n cr" (tag inputs have no single price); what a counter buys, on an empty SELL tab (the string
exists only in dead code, `SalvageSalePanel.cs:55`); quantity selection (every verb trades one, or a whole salvage
stack).

## 5. Loot (`CityState.Loot`)

**Opens** with E on a `SalvageCache` or at the end of a heap / strongbox / burn-salvage search through
`GameSession.OpenLoot` (`GameSession.cs:413-417`); **closes** with Esc / `#close`, when emptied or expired, on any
damage ("Under attack: the salvage stays in the cache.", `LootPanel.cs:83`), or with I (`:64, 86`).

**Files**: `A/Scripts/Loot/LootPanel.cs` (build and placement; `Take`, `TakeAll`, `Click`, `Tick`, `Qa` unchanged),
`CityHud.cs:367, 431-437` (classes `station station-overlay`), `Station.uss`. **Names kept**: `loot-panel`,
`loot-cache-heading`, `loot-cache-scroll`, `loot-cache-grid`, `loot-cache-<id>`, `loot-carry`, `loot-details`,
`loot-selection`, `loot-pinned-part`, `loot-pinned-progress`, `loot-lock-part`, `loot-result`, `loot-actions`,
`loot-take-one`, `loot-take-stack`, `loot-take-all`, `loot-inventory`; `CityHud.Qa()` `playtest.loot`.

### 5.1 Content

| Shown | Source |
| --- | --- |
| `loot` + `SCRAP HEAP` / `STRIPPED CARGO STRONGBOX` + "· 4 stacks · 6 items" | `LootPanel.Refresh` (`:172-173`); "Scrap heap" `SalvageHeapNode.prefab:65`; "Stripped cargo strongbox" from the native frame `berms-outposts/20261123/native/den-from-the-yard/existing-strongbox-open.png` |
| Cells, rarer first then by name (ordinal) | `LootPanel.cs:159`; contents rolled from `WardCrafting.asset:1807-1868` (scrap heap) |
| Pack readout | `loot-carry` (`:174`) as the shared readout |
| "Micro Capacitor · 1 in the cache · 0.35 kg each" | `loot-selection` (`:177`) |
| Pinned recipe and Lock | `RecipePinView.Progress`, `UpdateLock` (`:178-181`) |
| Result "Took 2 × Copper Filament." / "Took Scrap Alloy ×2, Nanite Residue ×1. Your pack is full: … stays in the cache." | `LootPanel.Take` (`:136`), `TakeAll` (`:107-108`), refusals (`:124-130`) |
| Buttons Take all (R), Take 1, Take stack · n, Inventory (I) | `:57-61, 183-184` ("Take all · R", "Inventory · I": the key as a KeyCap) |
| Hints `[mouse-left] Take stack`, `[Ctrl] + [mouse-left] / [Enter] Take one`, `[mouse-right] / [L] Lock`, `[Esc] Close` | `LootPanel.FooterHint` (`:24`), keys `:232-239` (Shift+Enter takes the stack: not drawn, class E) |
| Card: name, "1 in the cache · 1 carried · Uncommon", the price line, ITEM rows, description, "Known uses: Charge Cell Core (Salvage workbench)", pinned progress | `ItemDetailsView.ShowItem` (`ItemDetailsView.cs:68-92`; Known uses `:82`, `KnownUses` `:62`; extra `:83`), `PackPanel.PriceLine` (`PackPanel.cs:924`), `ItemFacts` ITEM rows |
| Empty "The cache is empty." | `LootPanel.cs:242` (rarely seen: an emptied cache closes the window, `:104-105, 138`) |

### 5.2 Layout at 1920 x 1080

- `Bracket` round the cache's renderer bounds projected once on open and on resize, corners 28, 1.5 `cyan-bright`
  with the halo. `LeaderLine` (Elbow: the longer run first, then 45 degrees into the end; 1 px `cyan`, dots 2.5
  `cyan-bright`, halo) from the bracket's corner nearest the column to the column's head (x 1208, y 158).
- Column `#loot-panel`: left 1220, top 140, 600 wide, no frame. Behind it, on a full-panel element,
  `tex/vig-loot.png` (section 2) at 1.0 by day and 0.85 at night. Head 30 (`loot` 22 `cyan`, title 20 caps, count
  text 16); rule (64 px 2 `cyan` + 1 px `cyan-dim`, halo); the grid, 4 cells a row (141 x 96, 8 apart), at most two
  rows in view, then it scrolls with the track (the viewport 5 px outside the grid on the left and top, content padding
  5, so the focused cell's brackets are never cut: section 2.1); **the card under the grid**, the column's width (picture 132 x 104 on
  the left, head, price line and ITEM rows beside it, then the description and its extra lines across); the pack
  readout; the selection line; the pinned row (only when the item is a pinned part); the result notice; actions; the
  hint row (32 high: it holds `#close`).
- Bracket placement: the column never covers the bracket. If the projected bounds reach under x 1210, the bracket is
  clipped to the left of the column and the leader starts from its top-right corner; nothing else moves.

### 5.3 Interaction (unchanged)

Click takes the stack, Ctrl-click one; Enter one, Shift+Enter the stack; R / gamepad north take all; I opens the pack;
L / right-click / gamepad west lock; Esc closes; Tab cycles; arrows move between cells. On open the first cell (the
rarest) is focused and the card shows it. After a take that empties a stack, the selection falls to `inside[0]`
(rarest first) and that cell is focused (`:139-141, 159-161`): `loot-heap-night`.

### 5.4 Motion and sound

| Event | Normal | Reduced Motion |
| --- | --- | --- |
| Open | `Bracket.PlayLock` (select 140 ms); leader and column fade in `hud-wake` 300 ms | brackets land at once; fade 150 ms |
| Focus or hover a cell | the card cross-fades 90 ms (`hover`) | at once |
| Take | the count tweens, an emptied cell fades over `value-change` 240 ms; pack figures tween | jump |
| Result | `notice-in` 200 ms | 120 ms |
| Close (Esc, emptied, Inventory) | `panel-fold` 160 ms | 100 ms |
| Close on damage | at once | at once |

Sound: `lattice_scan_lock` on open, `lattice_scan_lost` on close; takes keep `CitySoundCue.Trade`, a refused take
`CitySoundCue.Unavailable` (`LootPanel.cs:110, 131, 137`). Focus moves are silent.

### 5.5 Changes and ideas

Changes: no window (`loot-modal` today); the column beside the bracketed cache; cells instead of 25 px rows; the card
under the grid; the HUD keeps the lens. Kept: every verb, key, refusal, the small footprint, the scene visible. Idea left
out: the distance to the cache (not given here).

## 6. Home locker (`CityState.Stash`)

**Opens** with E at the locker through `GameSession.OpenStash` (`GameSession.cs:387-392`; refused before the lease);
**closes** with Esc / `#close`.

**Files**: `A/Scripts/Home/StashPanel.cs` (build and placement; `Move`, `Click`, `StoreAll`, `StoreAllSalvage`,
`IsSalvage`, `TransferTile`, `KeyboardSubmit` unchanged), `CityHud.cs:364-366, 425-430`, `Station.uss`. **Names
kept**: `stash-panel`, `stash-columns`, `stash-pack`, `stash-pack-heading`, `stash-pack-scroll`, `stash-pack-grid`,
`stash-pack-<id>`, `stash-locker`, `stash-locker-heading`, `stash-locker-scroll`, `stash-locker-grid`,
`stash-locker-<id>`, `stash-details`, `stash-selection`, `stash-actions`, `stash-store-one`, `stash-store-all`,
`stash-take-one`, `stash-take-all`, `stash-store-every`, `stash-store-salvage`; `CityHud.Qa()` `playtest.stash`.

### 6.1 Content

| Shown | Source |
| --- | --- |
| `FIELD PACK` + the pack readout; `HOME LOCKER` + "8 / 60 STACKS" + "57 items" | `StashPanel.Refresh` headings (`:150-151`); capacity `WardHome.lockerSlots` |
| Cells, each side by name (ordinal), empty cells to capacity | `StashPanel.cs:137-138, 176-198` |
| Empty "The locker is empty." / "Your pack is empty." (above the empty cells) | `StashPanel.cs:197` |
| "Scrap Alloy · 14 in your pack · 0.7 kg each · salvage" (· locked) | `selection` (`:154`) |
| Buttons Store 1, Store stack · 14, Take 1, Take stack · 6, Store all, Store all salvage (primary) | `:48-55, 156-157`; `forward` / `back` mark the direction |
| Notices "Stored 52 items of salvage (13 kinds) in the locker. 1 locked kind stays in your pack (Scrap Coil).", "The locker is full (60 stacks). Take something out first.", "Your pack cannot hold more Scrap Alloy (limit 30)." | `StoreMany` (`:118-128`), `GameSession.MoveStash` (`GameSession.cs:424-431`) |
| Hints `[Shift] + [mouse-left] Move stack`, `[Ctrl] + [mouse-left] / [Enter] Move one`, `[mouse-right] / [L] Lock`, `[Esc] Close` | `StashPanel.FooterHint` (`:16`), keys `:183-194` |
| Card "14 carried · 6 in the locker · Common", price line, ITEM rows, description, "Salvage: Store all salvage takes it.", "Locked · kept by Store all and never sold" | `StashPanel.UpdateDetails` (`:161-169`), `ItemDetailsView.cs:83, 91` |

### 6.2 Layout at 1920 x 1080 (first person, 1:1)

- No bracket (section 1.1). `tex/vig-locker.png` behind both columns and the band.
- Pack column left 140, top 120, 5 cells a row (88 x 74, 8 apart): head (`back-pack` 22, title 20), rule, readout,
  then the grid to the pack's slot capacity, 6 rows in view (5 with Larger Text), scrolling with the track; both grids'
  viewports stand 5 px outside them on the left and top with content padding 5 (section 2.1).
- Locker column left 968, top 120: head (`home` 22, title 20), rule, "8 / 60 STACKS" (label `cyan-bright`) + item
  count (text 16), the grid to 60 stacks, 6 rows in view, the track.
- The card (`stash-details`, 312 wide, `CutFrame` cuts "14 6 14 6", `bg-panel`, marks) between the columns at
  x 640, level with the selected row on either side (clamped to the columns' height).
- Band left 140, top 768 (740 Larger Text): selection line, notice, actions, hint row (32 high).

### 6.3 Interaction, states, motion, sound

Interaction unchanged (click selects; Shift-click or double-click moves the stack; Ctrl-click one; Enter one,
Shift+Enter the stack; L / right-click lock; Esc closes; the card follows hover, then the selection). A move from the
locker when the pack's stack is at its cap: `Move` passes 1 when `TakeableCount` is 0 (`StashPanel.cs:72`), and the
pack refuses with the stack reason before any capacity check (`ShopModel.Validate`, `ShopModel.cs:85-89` before
`:90-96`): `locker-take-refused`. States on the boards: main (carry OVER), after Store all salvage (focus on the
button), empty locker, Take refused, full locker with Larger Text (the 8 stacks of `locker-main` plus 52 other kinds,
one each: 60 stacks, 109 items; Store refused for a kind the locker lacks, `StashModel.Store`, `StashModel.cs:26`).
Motion and sound as loot (5.4), plus a moved stack's cell fades out on one side and in on the other over `value-change`
240 ms (Reduced Motion: at once); moves keep `CitySoundCue.Trade` / `Unavailable` (`GameSession.cs:432`).

## 7. Bunk (`CityState.Rest`)

**Opens** with E at the bunk through `GameSession.OpenRest` (`GameSession.cs:393-398`); a choice rests and closes
(`GameSession.Rest`, `:438-454`); Esc / `#close` closes. **Files**: `A/Scripts/Home/RestPanel.cs`, `CityHud.cs:438`,
`Station.uss`. **Names kept**: `rest-panel`, `rest-text`, `rest-actions`, `rest-morning`, `rest-evening`, `rest-short`.

| Shown | Source |
| --- | --- |
| `bed`, `BUNK`, "Rest and save" | `CityHud.cs:438` (modal title and subtitle as the plate's head) |
| "A thin mattress on a welded frame, a blanket that still smells of caravan dust. It is 20:30. Vitality 78 / 102." / "Resting restores your vitality and nano charge and saves your progress. From now on, Continue wakes you here." | `RestPanel.Opened` (`RestPanel.cs:26-30`); vitality as the native frame `npc_rebuild/20261122/final/home/run/rest-open.png` |
| "Sleep until morning · 06:30" (`moon`), "Rest until evening · 18:30" (`sun`), "Rest a while" (`clock`) | `RestPanel.cs:20-22` |
| Hints `[Tab] Select`, `[Enter] Confirm`, `[Esc] Close` | `CityHud.cs:380, 382` |

Layout: `Bracket` on the bunk; Elbow leader to the plate's head; plate left 1100, top 300 (250 Larger Text), 560 wide
(640), `CutFrame` cuts "16 6 16 6", `bg-panel`, marks; padding 16 / 18; paragraphs body 18 (first `white`, second
`white-dim`); choices 46 high (54), `CutFrame` cut 6, line `cyan-dim`, fill `bg-cell` (focused: `bg-raised`, bar,
brackets, `white`), 8 apart; hints on the plate (words `white-dim`). Sleep until morning is focused on open
(`RestPanel.cs:31`). Motion: as loot's open and close. Sound: `lattice_scan_lock` on open, `lattice_scan_lost` on Esc,
`lattice_sync` on waking. The time 20:30 matches the frame; with the clock as shipped it reads 17:00, 18:30 or 06:30
(question 7).

## 8. Legibility

Nothing the player reads is under 14 px at 1080p (caption step); hint words, reason lines, notices, facts and
descriptions are 16. At 1280 x 720 (`png/*-720.png`, crops `*-720-crop-*.png`) 14 px lettering is about 9.3 px and 16 px
about 10.7 px: readable but soft; looked at: the counter's chips, ledger head, focused row and foot hints, the Larger
Text card, the loot head, cells, pack line and hints, the locker readout, the focused cell and the band, the bunk plate.
The focus brackets (1 px at 8 px length) are faint at 720; the bar and the band carry focus there. Single-line values
were checked against the longest real strings: "Ward Armourer's Digest · Liners & Plates" fits one ledger line at both
text sizes (third round, `counter-tamsin-mag-larger-text` and its 720 crop), "Neural Targeting Implant Mk I" (the
longest item name any counter lists, 29 characters) and "Reinforced Myofibre Implant" fit at Larger Text. Third round,
looked at enlarged on every board: the focused cell or row shows all four brackets, including cell 0 of each loot grid
and the first ledger row (`work/look3/`, the 720 crops).

## 9. Stand-ins on the boards (HTML for kit elements)

| On the board | Stands for |
| --- | --- |
| SVG outlines drawn by `trade.js` round `[data-cut]` (`data-notch` for the heading tab) | `CutFrame` (cuts, tone, fill, line weight, marks, `notch`, halo) |
| `.brk` four bordered corner boxes | `Bracket` |
| `.trk` (tracker and dragger divs) and the clamped `data-scroll` offset | the restyled ScrollView `Scroller` (RULES 4) and a scrolled viewport |
| `.sv` with `overflow: hidden` | the ScrollView's content viewport (it clips) |
| `.sv.pad5` (negative margins, `.svc` padding) | the ScrollView's own margins and its `.unity-scroll-view__content-container` padding (section 2.1; UI Toolkit takes negative margins) |
| `.brk.out3` (corner boxes 3 px outside) | the kit `Bracket` with `inset="-3"` |
| Inline SVG from `design/vector/icons.json` | `AshfallIcon` |
| `filter: drop-shadow` on icons, brackets and drawn lines; `box-shadow` on rules and meters | the kit's halo under-stroke (`halo="true"`) |
| `.lm` divs; the `repeating-linear-gradient` hatch | `LineMeter` (track, fill, end tick, Low marker, Critical hatch) |
| SVG polylines (brackets, Elbow leader, the HUD lens) | `Bracket`, `LeaderLine`, `OcularFrameLines` |
| `.key` boxes | `KeyCap` |
| PNG textures (`tex/shade-counter-2.png`, `tex/vig-*.png`) stretched to the frame | single stretched textures (ARCHITECTURE 4.2) |
| `position: relative` and `z-index` inside `.cf`; `:where()` | UI Toolkit draws children in tree order; specificity |
| `line-height` | UI Toolkit's measured label heights |
| CSS `letter-spacing` in px | USS writes tracking x 100 / font size (RULES 7): 1.5 px at 18 = `8.3px`, 2 px at 24 = `8.3px` |
| CSS `text-shadow` | Kit.uss halo and glows |

Not used: grid, `gap`, `::after`, `outline`, dashed borders, `calc()`, `max()`, `transform`, blend modes, blur filters,
clip-path, baseline alignment. Flex only.

## 10. Contrast over the scene (measured)

`tools/contrast.py`: for each lettering element over the scene (titles, counts, pack readout, selection line, result,
hint words), the brightest pixel under its box in a render with all lettering transparent, against the lettering's
colour, WCAG ratio, halo not counted. Worst per board (`work/contrast-2.json`): `loot-heap-day` 9.72 (13:00 sun on
gravel), `loot-strongbox-pack-full` 6.97 (13:00 sand), `loot-third-person` 9.51, `loot-heap-night` 5.45 (a star under
the count; 3.49 before the night falloff was raised from 0.62 to 0.85), `locker-main` 11.54, `locker-full-larger-text`
9.98. Every hint word is 9.98 or better. Board (sRGB) compositing, not the game's linear blending. Re-measured in the
third round on all nine overlay boards after the changes (fresh bare and measure renders): the same figures.

## 11. Backdrops (`bg/backdrops-2.json`, `tools/backdrops2.py`)

Native frames from the main checkout's evidence, read only: the conversation camera's captures for Mira (13:00) and
Tamsin (13:00), the conversation family's Brann frame (20:30), Nadje's residents check body camera at 20:50 (no
conversation-camera frame of Nadje exists; her face is visible), Basic General after a trade (today's follow camera),
the Northgate scrap heap and a cargo strongbox in first person (13:00), the colonist in the Outer Berms (follow camera),
the scrappers' camp at 20:30 (no heap at that spot: the board says so), the home locker in first person at 1:1, the
bunk at 20:30 (first round). Old HUD boxes are covered with a feathered copy of the frame beside them (`CLONE`) or
blurred (`BLUR`); a faint seam remains in the heap frame's gravel below y 900.

## 12. Not checked

- Nothing was built in Unity; no USS was written; no frame of the game shows these designs.
- Player states are plausible saves, not loaded saves. Assumed: credits other than the starting 25, what is carried,
  equipped weight (3.7 kg, or 7.2 kg on the locker boards as if armour were worn), vitality 78 / 102 (native frame),
  which magazine is owned, which recipes are known (only the pinned Charge Cell Core is drawn as known), the strongbox
  roll, the full locker's 52 one-each kinds. Carry over its limit (`locker-main`, `counter-tamsin-over-weight`) is
  shown as the first round had it; how a save gets there was not traced.
- The bracket and leader for a real cache, locker and bunk (projected bounds); the night loot frame has no heap.
- Whether `ConversationCamera` can stay wanted in `Shop` without side effects, and the counter in first person with the
  conversation camera off.
- The lens-only HUD in station states is a proposal for the Ocular HUD owner; not drawn in the game.
- The mouse icons at 20 px: left and right differ by a 4 x 5 px fill and are hard to tell apart, worse at 720
  (question 8). The redraw drawn on `q8-mouse-icons` (B) was seen only on that board, at 1080, over the locker frame;
  not at 720 and not over a bright frame.
- Third round: the 5 px scroll margin after `ScrollTo` (section 2.1) is specified, not drawn (every board is at a
  scroll position where the focused element is well inside its viewport). The hover band at 0.45 over the 20:30 frame
  is faint by design (it is the weaker form); not judged on a bright frame, since the only hover board is the night one.
- The magazine shelf at Larger Text is now drawn (`counter-tamsin-mag-larger-text`); the shelf at `small-window` is
  not.
- Contrast in the game's linear blending; the halo's softness (KIT.md); gamepad paths; the drag offset
  (`HudWindowLayout`); sounds (chosen by name).
- The first-round pages kept in `round-1/` now load the second-round `trade.css` and no longer render as they did; their
  pictures in `round-1/png/` are the record.

## 13. Questions for the owner

1. **Keep the conversation camera in `Shop`?** Default: yes, the framing the conversation chose (4.8); off when the
   conversation camera setting is off.
2. **Hold station screens in place instead of draggable?** One saved offset moves every modal (`HudWindowLayout`, id
   `modal`). Default: hold these four, as the lower third and the Anchor are (`CityHud.cs:342`).
3. **Esc at a counter back to the conversation?** Default: no change in this pass (a mechanic).
4. **The lens-only HUD in station states (1.2)?** Default: yes. The alternative (keep the hotbar and vitals) collides
   with the counter's foot and the locker band.
5. **Game strings that contradict each other** (left as they are, they are text and mechanics): the locked Scrap Coil's
   card says "Locked · kept by Store all and never sold" and also "Salvage: Store all salvage takes it."
   (`StashPanel.cs:168` adds the line whether or not the item is locked); weights in two formats on one screen, "0.7 kg
   each" (`StashPanel.cs:154`, `LootPanel.cs:177`, `0.##`) and "0.70 kg each" (`ItemFacts`, `0.00`). Default: hide the
   salvage line when locked; use one format.
6. **A reason for the locker's disabled Take buttons?** When a pack stack is selected, Take 1 and Take stack are
   disabled with no reason string. Default: none (the disabled look says it, RULES 3); a line such as "Select a stack
   in the locker to take it." would be new text.
7. **The bunk's clock.** The day clock starts paused at 17:00 and moves only when the colonist sleeps (ARCHITECTURE 9),
   so in play the bunk reads 17:00, 18:30 or 06:30, and at 18:30 "Rest until evening · 18:30" rests 0 hours
   (`GameSession.cs:443`). Default: no change; the board shows 20:30 to match its frame.
8. **Mouse icons in hint rows.** RULES 1.1 sets them at 20 `white-dim` (25 Larger Text); at 20 the kit's `mouse-left`
   and `mouse-right` differ by a 4 x 5 px block and look the same in the locker row, where both appear ("Shift + click
   Move stack" and "Right-click / L Lock"; the game's string is "Right-click / L · Lock", `StashPanel.cs:16`). The
   comparison board `png/q8-mouse-icons.png` (`tools/q8_mouse.py`) draws that row three ways over the real locker frame,
   at 1:1 at both text sizes and enlarged: **A** today's kit icons; **B** a redraw of the two kit icons (body 13 x 18.5
   of 24 instead of 10 x 16, the pressed button a 6.5 x 8.5 solid block instead of 5 x 6.5, no centre line), which
   helps a little and is still a small cue; **C** the game's words in a KeyCap (`Click`, `Right-click`), unambiguous
   but the row is about 100 px longer and it goes against RULES 1.1, which keeps spelled-out mouse buttons for the System KEYS reference.
   Default: **B**, made in the kit (`design/vector/icons.json`) so every family gets it; the boards keep the kit's
   icons until then. The other choice: C, which needs a RULES 1.1 change for every family.
