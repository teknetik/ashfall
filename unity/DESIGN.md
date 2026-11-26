---
name: Ashfall diegetic interface (Lattice HUD, Anchor workspace, Stations & System)
description: Diegetic ocular Lattice HUD, wrist-projected Anchor workspace, chamfered cyan/amber station overlays, and System screens.
colors:
  cyan: '#4CE0E8'
  cyanBright: '#8CF4FA'
  amber: '#F2AA45'
  amberText: '#F5C478'
  mint: '#5CE6A0'
  surface: '#08161A'
  white: '#F4F8F8'
  whiteDim: '#C2D4D6'
  vitality: '#E85A4F'
typography:
  body:
    fontFamily: Rajdhani / Exo 2 / IBM Plex Mono (Assets/AthenHill/UI/Fonts/)
    fontSize: 18px
    fontWeight: 500
  title:
    fontFamily: Exo 2 SemiBold
    fontSize: 20px
    fontWeight: 600
spacing:
  small: 8px
  medium: 16px
  large: 24px
---

## Ashfall diegetic interface (25 November 2026)

Supersedes the bronze-and-green terminal look (`CityHUD.uss`, `MerchantPanel.uss`, `LatticeTerminal.uss`, `LatticePack.uss`, `Resources/LatticeShell.uss` retired; active combat/burn-zone defaults and item artwork live in `UI/CombatAndBase.uss`, `UI/ItemIcons.uss`, and `UI/EquipmentIcons.uss`). Source specifications live in [art/ashfall_interface_20261124/ARCHITECTURE.md](../art/ashfall_interface_20261124/ARCHITECTURE.md), [design/KIT.md](../art/ashfall_interface_20261124/design/KIT.md), and [boards/RULES.md](../art/ashfall_interface_20261124/boards/RULES.md).

- **Design kit (`Resources/Interface/Tokens.uss`, `Kit.uss`, `icons.json`, `wordmark.json`):** Single source of palette, linear-light backings (`--af-bg-panel`, `--af-bg-cell`, `--af-bg-raised`), type scale (caption 14 through display 34, 1.25× under Larger Text), 129 vector icons (`AshfallIcon`, including `vitals-figure`), procedural `CutFrame`, `SegmentMeter`, `LineMeter`, `TickRuler`, `ArcSegments`, `KeyCap`, `Bracket`, and `LeaderLine`. Both `AshfallKit.LargerText` and `AshfallMotion.ReducedMotion` are wired to game settings.
- **Lattice ocular HUD (`Resources/Interface/Ocular.uss`, `Scripts/Interface/Lattice/`):** Information floating directly in the colonist's sight with fine lines, edge-less corner/side/compass falloffs, dark halos, and no rectangular plates by day (only the active comms feed, prompt, radio, and key-hints bands carry soft backings). Includes the `vitals-figure` outline silhouette, compass ticks and tracked diamond, edge gauges, Adaptive quiet fade, unified `#bark-caption` (scene falloff + speaker chevrons in play, amber station plate at benches), and lens-only HUD during station interactions.
- **Anchor wrist workspace (`Resources/Interface/Anchor.uss`, `Scripts/Interface/Anchor/`):** Nine personal applications (**Inventory**, **Equipment**, **Implants**, **Stats**, **Craft**, **Map**, **Journal**, **Diagnostics**, **Assistant**) rendered on an 870 × 563 world-space panel projected from the colonist's wrist device (`armScale = 0.75`, `strapFit = 0.72`). Switched with `Tab`, `F1`, `J`, `M`, `L`, bar clicks, or `Ctrl+Left` / `Ctrl+Right`. Footer hints follow `RULES.md` §1.1–1.3 (one key per cap, priority class drop order); notices pair an info (`cyan`) or warning (`amber`) icon with status tone; every overflowing column uses a 3 px vertical scroll track.
- **Conversation & Stations (`Resources/Interface/Station.uss`, `Scripts/Interface/Station/`, `Scripts/Interface/Bench/`):** Lower-third and centred dialogue (conversation camera held across shop transitions), Mira/Brann/Tamsin/Nadje counters, Loot overlay, Home Locker, Bunk Rest, Fabricator, Steady Hands & Armour benches (`AssemblyHud.uss`), and Lattice Jack sector grid. Stations stay anchored in place (non-draggable) and share `RULES.md` §2.2 focus (2.5 px `cyan-bright` bar + corner brackets + `bg-raised` band) and §3 disabled states (0.45 opacity + `lock` icon + reason line).
- **System screens (`Resources/Interface/System.uss`, `UI/StartupMenu.uss`, `Scripts/Interface/System/`):** Start menu, Pause column, Settings (Audio, Video, Controls, Interface including working Interface Scale, Larger Text, Adaptive HUD, Reduced Motion), Credits, Photo mode, and Knock-down card (`#oc-death.kd-card`) unified to the start menu's dark-slate chamfered look (`marks="false"`), 3 px cyan focus bar, and `0.85` shaded text halo.
- **Interface audio (`Resources/Audio/Interface/`, `Scripts/CityAudio.cs`):** 49 mastered interface cues (synthesised baseline + 17 ElevenLabs hero cues) wired to Anchor raise/project/app-switch/lower/hum loop, HUD/station/system open/close/hover/click/slider, and Lattice boot sync.

### Historical notes and preserved behavioural contract

The behavioural contracts below (atomic trades, inventory/loadout/socket transactions, keyboard navigation, Adaptive HUD triggers, timed crafting, steady-hands bench, container home, and accessibility) remain in force unless superseded by the Ashfall interface rules above.

## Overview

The player wears a Lattice wrist processor linked to neural and ocular implants. Its green terminal readouts share the field with Ward’s streets and people. Each backed instrument uses a thin bronze edge, a dark reading surface and small native text. The shared dock groups the personal apps. Counters, conversations, benches and other world interactions retain their own controls. See the [compact Lattice layouts and concept images](../docs/plans/lattice-ui-20261124/README.md).

The startup menu uses original Ward arrival artwork with an ivory Athen Hill title,
bronze controls and restrained cyan focus. **Start Game** enters the East
Gate spawn; **Settings** opens the shared sound/video panel, including reduced
motion, and returns to the startup menu. The city HUD stays hidden and gameplay
stays blocked until Start Game. Escape cannot bypass this screen. Music remains
active in the menu and settings. The background is menu illustration, not an
in-game capture. Edit **UI/StartupMenu.uxml** and **UI/StartupMenu.uss** in UI Builder;
the original artwork and generation prompt are in **UI/MenuArt**.

## Colors

Phosphor green identifies controls and active links. Pale green marks keyboard focus, ivory carries dialogue and descriptions, and amber picks out tracked or warning states. Vitality, nano and immediate danger retain their gameplay colours.

## Typography

Liberation Mono sets keys, prices, values and instrument titles. Narrow sans carries prose and longer item names. Aim for 13 physical pixels for table values at both 1080p and 720p. Collapse secondary columns into the selected item’s inspector when space is limited. Larger Text increases type and lets tables scroll.

## Layout

Identity and vitals share the upper-left instrument panel. A heading compass centers above the city. Field notes and a utility strip sit upper-right. Local log sits bottom-left, a compact ten-slot hotbar bottom-center, keyboard hints bottom-right. The bar is 688 × 90 reference pixels, with ten approximately 64-pixel square slots. Since 5 October 2026 the bar is configurable: slot 1 shows the primary weapon and 2 the sidearm (bronze-lettered labels, the focus frame while drawn); 3–0 show the item the player assigned (medkit on 3 and nano recharge cell on 4 by default) with the carried count in a small corner numeral; a slot whose item has run out keeps it with a dimmed illustration, and an unassigned slot shows the dash marker. The center remains open. A compact arrangement reduces peripheral widths for narrow windows. Modal content has consistent headers, inset rows and a bounded scrolling area.

Warden radio lines (field briefings) have their own panel under the compass: one line at a time, on screen for its reading time (about 0.3 s a word, 5–24 s), queued rather than replaced, and counting down only during play. Short notices sit directly below it while a line is up; salvage pickups use the toast under the utility strip and the local log, never the notice banner.

Tracked mission (5 October 2026): Field Notes heads the tracked mission's title in small bronze capitals above its current instruction, with one diamond per objective step (filled once done) and "n / m · J journal". The compass carries a cyan diamond for the tracked target everywhere (city and Berms); behind the player it waits at the compass edge with a cyan bar on the side to turn toward. When it sits near the centre its label (target and distance, in cyan) takes the place of the Berms site label below the compass. The in-world guidance label follows the same target.

The journal (J) uses the wide modal: MISSIONS / WARD NOTES tabs; on the left ACTIVE and COMPLETED lists of mission buttons (a diamond, bright when tracked; title; giver, or "TRACKED · giver" in cyan); on the right the selected mission's 30-pixel title, giver and area, a status chip (ACTIVE, cyan TRACKED, bronze COMPLETE), BRIEFING, OBJECTIVES (a diamond per step: dim to come, bronze done, bright current), NOW (the live instruction and marker distance, cyan) and REWARD, then **Track this mission · T**. Ward notes is the former City notes text.

The home locker window (wide modal) shows FIELD PACK and HOME LOCKER side by side as enamel columns of the pack's 64-pixel item tiles, a selection line and Store 1 / Store all · n / Take 1 / Take all · n / **Store all salvage**. The bunk's rest window is three stacked choices under a short description. The field pack gains a HOTBAR strip under the grid: ten compact cells (52 pixels high) using the hotbar's keycaps, illustrations, labels and counts. Since 20 November 2026 cells 1 and 2 (weapons) have a duller frame and a small gap before 3; dragging a cell onto another moves or swaps it, and while a cell or a pack item is dragged the cell under it takes the focus frame and the dragged one dims, with one drag label at most. The strip's help line names the verbs.

Outer Berms additions (2 October 2026): in the Berms the compass carries small rotated-square markers for the places the Wardens have marked (amber sites, dimmed once cleared; cyan waystation once found; pale West Gate), and the one under the centre of the compass is named with its distance just below the compass. Incoming damage shows a short red bar on a ring 178 reference pixels round the crosshair, turned toward the attacker and fading in about two seconds; it appears only when hurt, so the centre stays open.

The field fabricator and Basic General use a wide modal (1400 reference pixels, at most 96 % of the window). The fabricator shows schematics, the selected schematic (parts, actions, guidance) and the pistol (three slot cards and a Stat / Now / With mod / Change table) side by side; Basic General shows Supplies and Buy parts beside Sell salvage. Field Supply (5 October 2026) adds a third toolbar tab, **MAGAZINES** (150 reference pixels wide), beside BUY and SELL: the digital magazine shelf, with no category chips; each row shows "Digital magazine · N schematics · New / On your slate" and the price (cyan "Owned" once downloaded); the inspector lists what each issue teaches (the schematic, its stat lines and parts in smaller grey sub-lines) and the action reads "Download · N cr". Both fit at 1080p; in smaller windows the modal scroll view follows keyboard focus. Timed crafting (3 October 2026): while the bench works, a dark enamel strip under the actions carries "Fabricating the … · N s left", a thin cyan fill on the salvage-search track and a **Cancel** button (keyboard focus moves to it); the working schematic's state reads "Working" in cyan and the other actions dim. Reduced motion steps the fill in tenths.

The field pack (Tab / 5) follows the user's **Ashfall inventory references of 2 October 2026**, superseding the 30 September pack composition while retaining Ward's bronze frame, dark teal enamel, ivory lettering and restrained cyan focus. At the 1920 × 1080 reference size, the modal is 1740 reference pixels (at most 97% of the window). The left pack has search, catalogue filters, 64-pixel item cells with 47-pixel illustrations and quantities, and separate live **slots** and **carry weight** meters. One carried item-type stack occupies a slot; the model also enforces stack caps, pack weight and total carried weight. Capacity is data, never inferred from decorative empty cells.

The selected-item inspector sits **immediately to the right of the pack grid**. One click or arrow-key selection updates its larger illustration, description, unit weight, stack limit, trade value, equipment requirements and known crafting uses. Selection keeps the grid and filters interactive. Schematics use that same inspector for the selected recipe's parts. The next region has **PRIMARY / SECONDARY / STATS / IMPLANTS / ARMOUR** tabs. Primary and Secondary each show the actual item illustration, named attachment sockets and expandable effective weapon statistics; the separate pane renders a mesh-only copy of that weapon under studio lighting, rotated by dragging. A catalogue `previewPrefab` can provide any weapon, with the authored Scrap Pistol and Field Rifle as current sources. The copy runs no gameplay scripts and cannot appear in the world camera.

Transfer windows, locks and experience (23 November 2026, playtest fixes; not yet accepted by Carl): the home locker and the new loot window share one layout in a 1660-reference-pixel modal (at most 96 % of the window): two item grids that flex and scroll (pack | locker, or cache | pack) and a fixed 300-pixel third column with the pack's own inspector (ItemDetailsView), which follows the pointer and then the selection. Shift-click moves or takes a whole stack, Ctrl-click one, double-click and Shift+Enter the stack, Enter one; in the loot window **T** or **Take all · T** takes everything that fits and anything left stays in the cache in the world. The footer key line wraps. Right-click or L on any item cell (pack, locker, loot window) locks the item kind: a small bronze padlock in the cell's top-left corner and a bronze rim (focus and selection stay cyan); Store all, Store all salvage and counter sales skip locked kinds and say so. The vitals pane has a thinner third row, LV n with a bronze bar toward the next level and x / 100; a level-up flashes it (steady under Reduced Motion) and a bronze LEVEL UP · POINTS TO SPEND badge replaces the district subtitle while points wait.

**Implants are strictly two dimensional.** The generated anatomical scan has positioned body slots; selecting an installed implant opens its details and exactly three augmentation sockets. Selecting a socket opens a further panel for the installed augmentation and compatible carried candidates. The 3D camera is disabled throughout this tab. **Armour** uses the same body-slot language with the live colonist preview alongside it. Selected pieces expose their authored component sockets (for example chest plates and leg motors), with real requirements, inventory transfers and stat effects. The preview currently depicts the supplied colonist mesh; component installation does not invent a separate visible armour mesh. Empty slots explain what can be fitted, and rejected changes preserve inventory and report the reason.

Body maps (20 November 2026): body-map slots sit in a column either side of the figure, each as close as it fits to the height of the body part it names; a thin cyan leader runs from the box edge to a dot on that part (head on the cranium, eye on the eye socket, arms on the upper arm, chest on the sternum, wrist, waist, hand on the palm, legs on the thigh, feet, pack on the shoulder). The selected slot's leader and dot are brighter. No leader crosses a box. Implant slots: Head, Eye, Arms, Chest, Wrist, Waist, Hand, Legs, Feet. An empty slot's inspector says what fits it, or that nothing made in Ward does. No bare slot name is printed under the figure; the inspector names the slot. When the page is narrow the boxes drop their illustration (88 pixels wide).

Keyboard arrows traverse the pack; Up from the top row reaches filters and then tabs. The search field retains text input. Tab reaches loadout tabs, equipment slots, modification candidates and actions. Focus and selected equipment use a cyan border. Dragging a carried item to a compatible equipment or weapon socket uses the same model transaction as **Equip selected**; dragging installed equipment back to the pack removes it. Augmentation installation and removal use the nested socket panel. Escape closes the pack (or cancels an active drag / explicit external item inspection first).

Conversation lower third (19 November 2026): while the conversation camera frames the colonist over the player's shoulder, the dialogue moves from the centred window to a panel along the bottom of the screen and the dark full-screen shade is dropped, so the framed colonist (head on the right-hand thirds line) and the street stay visible. The panel is the same bronze modal with its own opaque charcoal enamel as the local backing, 1240 reference pixels wide (at most 94 % of the window; 1100 in the compact arrangement), 24 pixels above the bottom edge and at most 42 % of the window high. Its name plate is the modal heading: the diamond emblem, the colonist's name in 26-pixel capitals and the Close · Esc button, with role · topic in bronze below. The line (22 pixels) fills the left; YOUR RESPONSE and the response buttons (48 pixels high) sit in a 470-pixel column on the right behind a thin rule (400 compact). The footer key line is left out to keep the panel low; notices still appear under it. A long line scrolls within 250 pixels. The event log, key hints and hotbar fade out while it is up and return afterwards; the identity panel, compass and Field Notes stay. The panel keeps its authored place: a moved dialogue window's saved position waits until the next centred window. In first person, with the conversation camera off, under a review camera or whenever the camera is not framing, the centred 860-pixel window over the shade is used exactly as before. Keyboard and mouse navigation, voices and branches are the same in both layouts. Trade, pack, journal, fabricator and every other window keep the centred or wide modal.

Interface mode (19 November 2026; Adaptive default since 21 November 2026, Settings › Controls › Camera and interface): **Full** keeps the layout above always visible. **Adaptive** (default) fades the identity panel, Field Notes with its utility strip, the event log and the key hints to hidden after about six quiet seconds (0.6 s opacity fade out, 0.2 s in). Each returns when it has something to say: vitals or nano change (identity), a changed objective, progress or credit count (Field Notes), a new log line (log), an interaction prompt (key hints). All four stay up while a window is open, in combat (a weapon drawn or hurt in the last six seconds) and while Left Alt is held, and wait the full quiet time afterwards. The compass, hotbar, crosshair, hit markers, enemy bars, radio, notices and toasts never fade. Reduced Motion cuts instead of fading. Hidden panels take no pointer input. The top-centre stack is at most two deep in either mode by construction: one radio line at a time with at most one notice under it.

Every HUD group and modal can be moved by its frame, header or small bronze grip. Ctrl-drag also works over controls without activating them. Positions persist across restarts and stay within the window when resized. NPC nameplates retain a movable offset from their character. Pause provides **Reset UI positions** to restore the authored layout.

## Elevation & Depth

Frames use original scalable artwork: a recessed black edge, bronze bevel, light upper rim, dark lower rim, small steel corner joints and restrained scratches. Item illustrations carry volume. Avoid bloom on whole panels; cyan illumination is a control state.

## Shapes

Clipped frame corners and rectangular inset controls. Small diamond markers identify colonists and progress. The Free Column insignia is original geometric artwork.

## Components

Shared nine-slice frame and button artwork. Hover brightens the inset, keyboard focus gains a cyan perimeter, pressed states darken, disabled states dim. Hotbar items retain compact number keycaps and labels, with square cells and prominent illustrations in a low bar. Trade and inventory rows share the same item illustrations. Dialogue, shop, lattice, notes, credits and pause share modal chrome. Lattice progress, drag grips and scrollbars use this palette.

## Do's and Don'ts

Preserve named controls and game data. Keep decorative children from intercepting mouse input. Keyboard: one arrow press is one step (lists and grids handle UI Toolkit's navigation event themselves; grid columns come from the laid-out tiles); a list is one Tab stop whose focus never changes the selection; every scroll view scrolls the focused control into view; after an action disables its own button, focus moves to the nearest usable control. In play the HUD cannot hold keyboard focus: WASD, arrows, Tab and Enter never navigate or press HUD buttons (they have hotkeys). Use real heading, credits, quantities and objective state. A local event log must not look like a working multiplayer message field. Preserve reduced-motion behavior and keyboard access.
