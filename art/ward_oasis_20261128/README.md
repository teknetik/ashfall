# Ward oasis, food and repair pass — 28 November 2026

Carl requested closure of the hole beside the phase 1 entrance behind Vanguard Hall, removal of the phase 1/2 dividing wall, and a less clinical district informed by his attached concept art. He clarified that Ward is an oasis: food shops and substantially more planting are central to the direction. The image is a visual reference, not setting canon or an exact reconstruction target.

Work continues in the existing dirty `codex/ward-residential-greybox` checkout. Scene-only authoring preserves the four existing areas, actors, dialogue, inventory and controls. No push or Day deployment is authorized.

The original food-stall geometry has two LODs, an editable Blender source, sagging canvas, timber counter and shelves, mismatched painted boards and iron repairs. Existing Ward PBR material families are reused. Existing hydroponics produce, herbs, planted containers and tree assets retain their original provenance. `author_oasis.py`, `layout.py` and `layout.json` record authoring. Painted signs are original Pillow typography, not generated lettering or a copied logo. No new paid generation.

The food stalls in this art pass are environmental stalls; this does not add a new shop inventory, vendor NPC, cooking system or purchase interaction.

## Recovery and verification

The independent root is **Ward oasis food and gardens (20261128)**. Boundary mesh derivatives preserve the original shared edge meshes; `unity/evidence/oasis/20261128/recovery.json` records original scene mesh references and disabled collision paths. Do not restore a whole old scene over subsequent edits.

Programme state, the pre-pass saved scene, baseline player captures and capped wrappers are under `~/.local/state/ward-programme/oasis-20261128`. Baseline view and timing evidence applies only to seedcourt-r2. Oasis-r5 passed the final candidate pipeline and reopened scene checks and is installed at `unity/AthenHill/Builds/batch-final-20261127`. The installed-path smoke result is recorded with the native evidence. The previous seedcourt-r2 player is preserved as `installed-before-oasis-r5` outside Builds; the qualified oasis package is `qualified-oasis-r5` in the same programme.

For any Kanban work use `board="Ashfall"` explicitly. No Kanban tool is exposed in this session. Hindsight recall failed because its bank service has insufficient credit.

## Final authoring state

The saved pass owns three food-stall shells, 108 provision/plant props (78 planted containers), 98 climbing-growth placements, two additional living birches in reused beds, five herb stands and nine facade repairs. Nine provision objects are stored under the rear shelves, rather than in the original bench and door approaches. Food signs have separate original letter masks and use the existing day/night circuit. Three counter pools use the existing light budget; the new bed uplights are disabled.

The divider had two masonry skins: both phase 1 site LODs and all four phase 2 boundary mesh parts now use owned derivatives. Short end piers retain the outer perimeter joins. Seventeen obsolete wall-foot objects are retired, without deleting their sources. `recovery.json` retains all six original mesh paths and the disabled-object paths/sibling indices.

For a fresh installation the Editor sequence is `install,polish`, followed by the same final tidy, food-lighting and door-front corrections used by `BuildCandidate`. These authoring helpers save ordinary scene objects and prefab instances; nothing regenerates the city in a player. Do not run `install` over an installed pass.

To undo this pass deliberately: remove its three lights from `CityLightCircuit.practicalLights/nightOnlyLights` and `LightBudget.lamps`, remove its three sign materials from the circuit's emissive list, restore the six original mesh references from `recovery.json`, reactivate all three **Retained shared boundary** children and the recorded retired wall-foot objects, then remove only the oasis root and rebuild any affected static chunks. Disabled objects must be resolved through their active parent and recorded sibling index; `GameObject.Find` does not find inactive roots. The pre-pass scene remains recovery evidence, not a scene to copy wholesale over later work.


## Delivery checks and limits

All seven legacy saved-scene verifiers pass; 120 new seam capsule samples are clear. Full-texture households pass 92/92, native crossings 44/44, city/range 10/10 and the separate walkthrough 36/36. Final source compilation passes 269/234/102; no fresh full Edit Mode suite was run. Matched day/night walks are 64.9→64.0 and 70.3→70.0 FPS under the private 3,072 MB streamed-texture target. Final route/camera samples have no >100 ms frames, with GPU timings unavailable. Shipping settings and runtime DLL are unchanged. Full-texture GPU-guard failures before desktop headroom was freed remain recorded; default-budget High and whole-city performance are not certified. See the native evidence for all percentiles, earlier failures and inherited limits. Carl's in-game verdict is pending.
