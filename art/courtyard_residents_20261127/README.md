# Four courtyard residents — 27 November 2026

Carl accepted this household/resident layer on 27 November 2026: “nice, good job”.
He then requested a separate accumulated-wear pass across the block and its approaches.

Carl approved up to **$15 on fal** for the first two adults and two children.
He then requested one adult/child rigged through both Rodin and Meshy, chose
Rodin, and asked to replace the wider existing Meshy roster/assets in a later
round. That wider replacement has not been started. The new four use Rodin
generation **and rigging through fal**, with photographic face repaints through
fal and cleanup/LODs in Blender.

## Current selection

| Resident | Height | Source | Rig / idle | Near / far triangles |
| --- | --- | --- | --- | --- |
| Grower | 1.67 m | `rodin/grower/v1` | `production/rig/grower-relaxed`, 090 | 36,000 / 7,000 |
| Mender | 1.78 m | `rodin/mender/v1` | `production/rig/mender-relaxed`, 093 | 36,000 / 7,000 |
| Boy, about eight | 1.23 m | `rodin/child_a/v2` | `production/rig/child_a`, 025; play 030 | 65,000 / 7,000 |
| Girl, about ten | 1.37 m | `rodin/child_b/v2` | `production/rig/child_b`, 025; play 007 | 36,000 / 7,000 |

The role titles are authoring labels, not new named talking NPCs or setting
history. The mender stands near the rear bench; the grower follows a short plant
inspection route. Two separate child loops sit west of the central path. They
pause facing one another for two complete play cycles, then walk on. Child play
uses normal playback speed so the stop ends on the landing pose. Their routes
and speeds are serialized with the existing `AmbientWalker`; no new runtime
behaviour or quest code was introduced.

The initial children's references/models were too stylized around the eyes.
Their v2 references keep ordinary child proportions and a photographic face
style. All candidates remain available. All full 150,000-triangle originals
and delivered 4K maps are retained separately from runtime derivatives.

## Rig comparison and finishing

See `comparison/README.md` for the controlled same-mesh adult/child comparison,
task IDs, matched poses and walking video. Rodin supplied 52 named joints and
finger bones. Both comparison outputs had no unweighted vertices. The user
selected Rodin; this does not prove that every earlier narrow body silhouette
was caused by Meshy rigging.

The existing head repaint method was adapted from the hero/NPC pipeline:
flat unlit front/three-quarter views, fal pixel-aligned photographic edits,
silhouette/edge alignment tests, UV projection and local normal/roughness
cleanup. All 12 views aligned on their first attempts. Original source maps and
the finished 4K repaint sets remain under `production/`; the runtime maps are
distinct 2K colour, 1K normal and 1K ORM copies. Unity imported them as BC7.

The first boy near LOD was rejected in the rendered review: his fully protected
head alone exceeded the 36K target, so reduction collapsed the body. Geometry
validity alone did not catch this. The builder now refuses a near-LOD target
that is smaller than the fully protected geometry: the boy has 42,411 protected
triangles before reduction. The rejected 36K target is reproduced as an expected
error in a budget-only check; the selected 65K budget passes without exporting. The corrected near LOD has 65K triangles,
preserving the head and adequate body geometry. All far LODs use partial head
protection so they can reach 7K without deleting limbs. The failed GLB, renders
and Carl's amused screenshot remain under `production-review/` for traceability.

Adults initially used a sideways, crouched idle (091). Three standing options
were rendered and inspected; 090/093 were selected on fresh rigs with clips
made for those rigs. No old Meshy arm correction profile is applied to them.

`production-review/runtime/` contains the final idle, walk and activity render
sheets and eight separate delivery audits. All eight pass. The near/far pairs
were inspected, including the corrected boy, before engine import. Four-weight
runtime skinning is used; the original higher-influence rigs remain intact.

## Runtime and Unity

`prepare_runtime.py` gives the rig and its own clips the existing Ward bone-name
contract (neck/spine aliases) without altering rest positions or geometry.
`production/build_npc.py` builds separate LOD meshes, protects near faces/hands
and exports four influences. Animation-only copies are stripped and checked
against the built skeleton, node by node. Every clip matched, with no missing
nodes or shifted rest offsets.

`CourtyardResidents20261127.RunBatch` supports `assets`, `prefabs`, `install`,
`verify`, `verify-all`, `rollback`. It reuses the existing character/clip tools
with a new art-root option; all old NPC asset paths keep their defaults.
Only the four new prefab/material paths are imported/rebuilt:

- `Assets/AthenHill/Art/CourtyardResidents20261127/`
- `Assets/AthenHill/Prefabs/CourtyardResidents20261127/`
- Scene root **Courtyard residents (Rodin 20261127)**.

Walk stride is measured from the planted foot and drives `ActorAnimation`:
grower 1.537 m/s, mender 1.645 (standing role), boy 0.922, girl 1.163.
Actual walking rates are 0.94× for the grower and 1.02× for the children.
Weather/night slow-motion pacing is disabled on these three short routes.
Saved bounds cover idle, play/rest and walk; skinning/animation cull off-screen.
Recovery removes only this new scene root and keeps all source/prefab assets.

Reopened Unity verification passes: four distinct models, 52 joints each,
correct idle heights, floor contact, clip binding and two LODs. Final native
courtyard movement/animation checks pass 83/83; day/night captures and an
18-second motion clip were reviewed. The inherited city/range loop passes
10/10 with the documented current keyboard app-switch adapter. Three camera
pairs and two matched walking comparisons qualify the asset addition under
its documented private 3,072 MB streaming budget.

The qualified household-r3 player is installed, and its installed-path smoke
passes **29/29 after Dawn's reboot**, at the original private 3,072 MB test
streaming budget. The earlier GPU allocation failure and common OpenGL startup
crash in the unchanged baseline and updated build are retained in
`unity/evidence/residential_dressing/20261127/installed-startup-notes.md`.
The reboot cleared the observed failure; the underlying cause is not proven.
No model/regeneration change was made in response to that host failure.

## Budget and provenance

The final ledger books **$12.70 of $15**: six reference sheets ($0.90), six
High Pack body candidates ($7.20), seven Rodin rig/animation requests ($2.80)
and twelve face repaints ($1.80). The public rig page and authenticated pricing
API differ; $0.40 per rig is conservatively reserved. Actual invoiced fal spend
is unknown because the current inference key cannot read billing events
(HTTP 403); no key/account permissions were changed.

Meshy reported **22 credits**, solely for the requested comparison (two rigs,
included walk/run, plus four extra actions). Current balance was 225 before
those tasks. No Meshy assets are installed by this resident pass.

`fal_ledger.json`, `brief.json`, provider request/result records, all prompts,
images, source GLBs and `runtime/sha256.json` provide provenance. Submitted jobs
are resumed by their saved IDs; uncertain submissions are never blindly sent
again. Shared Hindsight memory was unavailable for insufficient account credit;
project decisions are saved in this record and `AGENTS.md` instead.
