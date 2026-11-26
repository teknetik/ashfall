# Ashfall Interface — Wave 4 Visual & Audio Review (`final-w4` / `final-w4b`)

- **Branch / Worktree:** `claude/ashfall-interface` (`/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface`)
- **Reviewed Builds:** `final-w4` (HUD, Anchor foundation/inventory/pages/apps, System) and `final-w4b` (fresh captures for Play HUD day/night, Anchor Craft & Equipment Primary, Conversation, Merchant Counters/Loot/Locker/Rest, Fabricator, Steady Hands Bench, Lattice Jack, and Start Menu)
- **Date:** 25 November 2026
- **Reviewer:** `visual-reviewer`

---

## 1. Visual Defect Resolution (`final-w3` → `final-w4` / `final-w4b`)

Every visual defect flagged during the pre-build `final-w3` visual inspection (board `#6`) plus the Lattice Jack duplicate-label race (`#14`–`#16`) was verified fixed visually on full-window `final-w4` / `final-w4b` screenshots:

| # | Defect on `final-w3` | Fix Applied | Visual Verification on `final-w4` / `final-w4b` |
|---|---|---|---|
| 1 | `#you-col` rendered inside Anchor Inventory, collapsing `#inventory-details` and triggering `GeometryChangedEvent` layout loop on Armour & Kit | Restored `#you-col` visibility rules + `.character-legacy-hidden` / `.character-preview-only` in `Anchor.uss` | **PASS** — `frames/anchor-1300-inventory.png` shows full Water Flask detail card; `frames/anchor-eq-armour-kit.png` renders cleanly with zero console errors. |
| 2 | `.pack-search` placeholder `"Search"` bled downward over Backpack slot 1 | Restored `.pack-search-box` / `.pack-search` / `.pack-search-placeholder` rules in `Anchor.uss` | **PASS** — `"Search"` sits crisply inside the search field across Inventory, Equipment, Implants, and Craft. |
| 3 | Equipment stat rows rendered in default black text on dark teal; right-hand 3D weapon preview column was blank dark void | Restored `:root { color: var(--af-color-white); }` in `CombatAndBase.uss` and `#preview-col` / `.preview-view` / `.preview-caption` rules in `Anchor.uss` | **PASS** — `frames/anchor-eq-primary.png` and `f4-found/run/1300-03-fit-view.png` display crisp weapon stats, mod sockets, and live rotatable 3D weapon renders. |
| 4 | Anchor vertical scrollbars rendered as solid white Unity default scrollers | Added RULES 4 dark/transparent scrollbar skin (3 px cyan-faint track, 3 px cyan-dim dragger) | **PASS** — Subtle thin cyan scroller across all Anchor pages. |
| 5 | Settings dropdown popups rendered as bright white Unity default light-theme boxes | Attached `.af-tokens`, `Tokens.uss`, and `System.uss` onto `panel.panel.visualTree` in `SettingsPanel.cs` + styled inner ScrollView | **PASS** — `frames/settings-video-dropdown.png` shows dark translucent Ashfall dropdown with cyan frame and crisp white choices (`Off`, `SMAA`, `✓ Temporal (TAA)`, `2×/4×/8× MSAA`). |
| 6 | Stray `[Tab] Select [Enter] Confirm` key-hint strip floated over Settings and Credits body text | Hid `#shade.sys-settings #modal > #sys-hints` and `#shade.sys-credits #modal > #sys-hints` in `System.uss` | **PASS** — `frames/settings-sound.png`, `frames/settings-video-dropdown.png`, and `frames/credits-720.png` have zero overlapping hint text. |
| 7 | Bottom-left XP bar (`XP 0 / 100`) touched hotbar slot 1 at 125% interface scale | Narrowed `#hud.ocular.oc-short #xp-row` in `Ocular.uss` | **PASS** — `f4-sys/run1/s19-anchor-at-scale-125.png` clears hotbar slot 1 cleanly. |
| 8 | Lattice Jack `node0-name` showed duplicate 1 px mixed-case bare label from `CityHud.UpdateGridNodes()` | Guarded `CityHud.UpdateGridNodes()` and cleared stale labels in `LatticeGridPresenter.BuildNodeRow()` (`final-w4b`) | **PASS** — `frames/lattice-jack-1300-choose.png` and `frames/lattice-jack-1300-linked.png` show crisp uppercase `.af-title` 20 px sector titles (`CROSSWIND REACH`, `DRYWATER WORKS`, `BEACON DUNES`) and mint linked state. |

---

## 2. Contact Sheet Visual Review (`sheets/`)

All five Pillow contact sheets under `art/ashfall_interface_20261124/evidence/final-w4/sheets/` were visually verified at full resolution:

- **Sheet A — Play HUD Day & Night (`sheets/sheet-a-hud-day-night.png`)**
  - Covers 13:00 third-person & first-person, Outer Berms tactical scan/threat/minimap, East Gate (`Vex`), and 20:30 night third-person & first-person.
  - Dark rectangular plates are gone (soft edge-less corner/side/compass falloffs only per ARCHITECTURE 4.2); `vitals-figure` cyan outline silhouette is crisp; text remains readable over sunlit sand at 13:00 and clean at 20:30 with no stray boxes.
- **Sheet B — Anchor Shot & All 9 Apps (`sheets/sheet-b-anchor-all-9-apps.png`)**
  - Covers bare-arm 13:00 & 20:30, armoured-arm 13:00, and all 9 Anchor apps: **Inventory**, **Equipment** (Primary + Armour & Kit), **Implants**, **Stats**, **Craft**, **Map**, **Journal**, **Diagnostics**, and **Assistant**.
  - `armScale = 0.75` and `strapFit = 0.72` sit flush on the forearm; beam cone wedge is soft and aligned; backing is legible day and night; chevron/eye icons have no miter spikes; all 9 apps lay out cleanly with live 3D item/weapon/body renders.
- **Sheet C — Conversation, Trade, Loot, Locker & Rest (`sheets/sheet-c-conv-trade-loot-locker-rest.png`)**
  - Covers Conversation lower-third (Mira day/night, Linn day), Mira Basic General (Buy), Brann Salvage (Sell + pinned schematic lock callout), Tamsin Field Supply (Magazines), Scrap Heap Loot, Home Locker, and Bunk Rest.
  - All station frames, key hints, and transaction previews read cleanly.
- **Sheet D — Fabricator, Steady Hands Bench & Lattice Jack (`sheets/sheet-d-benches-lattice-jack.png`)**
  - Covers Salvage Workbench Fabricator (ready schematic + timed craft progress with amber Cancel), Steady Hands Bench (pistol grip legend + tool roll fault state with amber recovery badge), and Lattice Jack Sector Lattice (destination choice + mint linked state with flanking segmented arcs).
- **Sheet E — Start Menu, Pause, Settings, Credits & Photo Mode (`sheets/sheet-e-system-screens.png`)**
  - Covers Start Menu (`Continue` summary over Ward evening key art — `capture_main_menu_native.py` **52/52 PASS**), Pause key-reference overlay, Settings Sound, Settings Video with dark dropdown popup, Credits & Licences, and Photo Mode.

### Non-Blocking Polish Observations (Logged for Follow-Up)
1. **Merchant counter header spacing (`frames/trade-mira-buy.png`, `trade-brann-sell.png`, `trade-tamsin-magazines.png`):** The dim `Esc Close` badge sits immediately left of / slightly overlapping the amber `¢` coin glyph next to `212 cr`; also long single-line item flavour text above `PURCHASE` / `DOWNLOAD` clips its descenders slightly at the scroll viewport boundary.
2. **Credits 1080p vs 720p in `check_system_native.py`:** `f4-sys/run1/s15-credits.png` displayed `"Credits unavailable."` on the first open while `s22-credits-720.png` (included on Sheet E) rendered the complete Third-Party Asset Credits & Licences text.
3. **Development-build console banner on bench captures:** Unity's Development Build `Assertion failed` console strip appeared at the bottom edge of `w4-cap-benches2` frames (absent in release players; `f4-bench-w4b` recorded 41/41 PASS and zero `Player.log` exceptions).
4. **3D forearm guard cuff (`frames/anchor-1300-armoured-arm.png`):** `TS_ArmGuards.glb` still reads thick under the Anchor strap (`deviceFitArms = 1.18f`); logged for a future 3D art pass.

---

## 3. Audio Asset Verification & Audition Checklist

### Mastered WAV Count & Integrity
- **Directory:** `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/`
- **Verified count:** **49 / 49 `.wav` files present and valid** (`wave` header & non-zero frame integrity check passed on all 49):
  - **32** synthesised interface cues (`anchor_back`, `anchor_drag_*`, `anchor_drop`, `anchor_hover*`, `anchor_rotate_tick*`, `anchor_select`, `lattice_combat_*`, `lattice_low_vital`, `lattice_notice`, `lattice_scan_lost`, `lattice_scan_start`, `lattice_waypoint`, `system_*`).
  - **17** ElevenLabs hero cues (100% match with `art/ashfall_interface_20261124/audio_elevenlabs/out/*.wav`).
- **Audition montage:** `art/ashfall_interface_20261124/audio_elevenlabs/montage_elevenlabs.wav` (48,000 Hz, 16-bit, stereo, **71.91 s** — plays each name's takes back-to-back at game level, chosen take first, 0.5 s apart, 1.0 s between names; hum loop plays 2 cycles per take so loop seams can be heard).

### 7-Clip Priority Audition Table (from `audio_elevenlabs/MONTAGE.md`)

> Note: Nobody has listened to the montage yet — Carl should audition these 7 hero cues directly in `art/ashfall_interface_20261124/audio_elevenlabs/montage_elevenlabs.wav` or via the individual WAVs below.

| Cue | Game WAV (`Resources/Audio/Interface/`) | Montage Start (Chosen) | Length / Peak / Loudest 50 ms (A) | Alternate Variants (Path & Montage Timestamp) |
|---|---|---|---|---|
| `anchor_raise` | `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/anchor_raise.wav` (`out/anchor_raise.wav`, take `l`) | **0.30 s** | 0.3098 s / -11.21 dBFS / -28.5 | `audio_elevenlabs/variants/anchor_raise_b.wav` (**1.11 s**, take `i`); `audio_elevenlabs/variants/anchor_raise_c.wav` (**2.01 s**, take `k`) |
| `anchor_lower` | `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/anchor_lower.wav` (`out/anchor_lower.wav`, take `k`) | **9.87 s** | 0.2862 s / -14.28 dBFS / -30.5 | `audio_elevenlabs/variants/anchor_lower_b.wav` (**10.66 s**, take `j`); `audio_elevenlabs/variants/anchor_lower_c.wav` (**11.46 s**, take `g`) |
| `anchor_hum_loop` | `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/anchor_hum_loop.wav` (`out/anchor_hum_loop.wav`, take `dg`, ×2 cycles) | **12.76 s** | 4.0000 s / -32.47 dBFS / -47.0 | `audio_elevenlabs/variants/anchor_hum_loop_b.wav` (**21.26 s** ×2, take `g`); `audio_elevenlabs/variants/anchor_hum_loop_c.wav` (**29.76 s** ×2, take `d`) |
| `lattice_scan_lock` | `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/lattice_scan_lock.wav` (`out/lattice_scan_lock.wav`, take `f`) | **63.34 s** | 0.2821 s / -25.68 dBFS / -26.5 | `audio_elevenlabs/variants/lattice_scan_lock_b.wav` (**64.12 s**, take `h`) |
| `anchor_project_on` | `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/anchor_project_on.wav` (`out/anchor_project_on.wav`, take `c`) | **3.38 s** | 0.2197 s / -6.36 dBFS / -26.0 | `audio_elevenlabs/variants/anchor_project_on_b.wav` (**4.10 s**, take `f`); `audio_elevenlabs/variants/anchor_project_on_c.wav` (**5.27 s**, take `b`) |
| `anchor_equip` | `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/anchor_equip.wav` (`out/anchor_equip.wav`, take `b`) | **40.68 s** | 0.4711 s / -6.92 dBFS / -24.5 | `audio_elevenlabs/variants/anchor_equip_b.wav` (**41.65 s**, take `d`); `audio_elevenlabs/variants/anchor_equip_c.wav` (**42.63 s**, take `a`) |
| `lattice_critical` | `unity/AthenHill/Assets/AthenHill/Resources/Audio/Interface/lattice_critical.wav` (`out/lattice_critical.wav`, take `f`) | **67.79 s** | 0.5837 s / -9.66 dBFS / -17.5 | *(no alternate variants — single mastered take)* |

---

## 4. Evidence Index

- **Contact sheets:** `art/ashfall_interface_20261124/evidence/final-w4/sheets/`
  - `sheet-a-hud-day-night.png`
  - `sheet-b-anchor-all-9-apps.png`
  - `sheet-c-conv-trade-loot-locker-rest.png`
  - `sheet-d-benches-lattice-jack.png`
  - `sheet-e-system-screens.png`
- **Curated full-window captures (39 PNGs):** `art/ashfall_interface_20261124/evidence/final-w4/frames/`
