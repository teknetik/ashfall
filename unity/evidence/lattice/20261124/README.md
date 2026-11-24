# Lattice verification on Dawn

The Linux development player was packaged from `5b22eccb2` with Unity 6000.6.0f1. Unity reported zero build errors and 347 warnings. The build contains all 46 materialized Git LFS models, including the player and NPCs. The managed game assembly matches the preceding candidate byte for byte. The final change set the width of Brann's tutor panel before its labels measured their wrapped text. [Build report](build-report.json) · [SHA-256 manifest](player-files.sha256) · [Asset checkout record](worktree-assets.txt)

## Native acceptance

Eight suites exercised the packaged game on a private 1920 × 1080 display using isolated saves. Tests resized the actual player for smaller and wider layouts. All 264 native checks passed.

| Route | Passed | What the run exercised |
| --- | ---: | --- |
| [Device progression](native-final/lattice-device-r4.json) | 51 | Boot and Reduced Motion, migration, chip purchases, capacity expansion, suspension and resumption, Repair, Scan, typed hotbar saves and wrist handoffs to both weapons |
| [Mira at Basic General](native-final/lattice-trade.json) | 2 | Walk and talk, buy a flask, sell a coil, inspect a stat and return to movement and mouse look. Credits went from 25 to 21 to 22. |
| [Inventory](native-final/inventory-verified-r4.json) | 48 | Pointer and keyboard focus, filters, table and font measurements, scroll, fitting, armour drag and both live weapon previews |
| [Navigation](native-final/navigation-r4.json) | 34 | Three sensor tiers, map independence, settings, draggable minimap, waypoint and risk label clearance at 720p, discovery and Continue |
| [Field and Assistant](field-final.json) | 10 | Equipment advice against actual character stats, undiscovered records, app switches and three window shapes |
| [Interface](native-final/interface-r4.json) | 22 | Adaptive HUD, dialogue, photo mode, Reduced Motion and persisted settings |
| [Crafting bench](bench-r4/README.md) | 58 | Real mouse interaction through stages 0 and 1, recipe pinning, tutor text clearance at both sizes and return to the exact next step at stage 2 |
| [Home locker](native-final/locker-r4.json) | 39 | A legacy hotbar binding, transfers, healing hotkeys, typed bindings and locker quantities across Save and Continue |

The 1080p pack measured 1000 × 512 physical pixels and the merchant 860 × 440. Stats measured 784 × 432 at 720p. In quiet play, backed HUD elements covered 2.73% of the 1080p frame and 1.85% at 720p. The 720p Stats headers and values measured 11.33 and 12.67 physical pixels respectively. [Quiet HUD](native-final/hud-1080.png) · [Merchant](native-final/shop-1080.png) · [Stats](native-final/stats-720.png) · [Device home](home-720.png) · [Assistant](assistant-rifle.png)

## Frame timings

The earlier playable build and the final candidate each ran the same route twice at 1920 × 1080 on Dawn's RTX 3060 with OpenGL Core. Each entry lists median / 95th-percentile frame time in milliseconds. The walking route had the installed Cartography module on the new player. [Earlier player samples](field-baseline.json) · [Final player samples](field-final.json)

| Activity | Earlier run 1 | Earlier run 2 | Final run 1 | Final run 2 |
| --- | ---: | ---: | ---: | ---: |
| Quiet field | 20.2 / 26.7 | 20.6 / 27.0 | 20.7 / 24.9 | 20.7 / 24.4 |
| Scrolling pack | 20.6 / 27.3 | 20.5 / 27.7 | 20.5 / 25.6 | 20.7 / 25.7 |
| Walking | 19.1 / 29.1 | 21.8 / 43.2 | 19.5 / 27.8 | 19.8 / 28.2 |

Frame times include development-player instrumentation. The final field report contains allocation and layout samples. Those counters were unavailable in the earlier player. The native OpenGL draw-call counter returned zero, so the wrist's draw-call cost could not be measured. [Wrist and weapon captures](device-r3/README.md)

Earlier iterations also retained a native baseline with 22 passing interface checks and 38 focused managed checks. [Baseline interface report](baseline-interface.json) · [Earlier managed checks](managed-logic.txt)

## Installed player

The canonical Linux player at `/home/teknetik/code/ao2/unity/AthenHill/Builds/batch-final-20261124` was replaced on 2026-11-24T13:51:17+00:00. The installed SHA-256 hashes match the staged player for all 344 files. An independent launch from that directory continued an isolated legacy save, opened the Lattice with F1, showed both starter programs within capacity, and returned to play with Escape. The player logged no runtime exceptions. All three installed checks passed. [Release verification](release-verification.json) · [Installed player run](native-final/installed-smoke.json)

All 849 Edit Mode tests passed. During qualification, an optional Editor integration attempted to contact its local server during a bench test. The Editor bootstrap now requires explicit opt-in for that connection in batch mode. This change only affects the Unity Editor. [Full Edit Mode results](editmode.xml)
