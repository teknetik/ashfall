# East repair court — 27–28 November 2026

Area 2 is complete and installed as **repaircourt-r3** in
`unity/AthenHill/Builds/batch-final-20261127`. It continues the accepted south
residential block on the existing dirty `codex/ward-residential-greybox` checkout.
The working source remains ordinary editable Unity content. Agent art review and
native qualification are complete; Carl's in-game feedback on this new area is pending.

Reopened clearance passes **1,218 samples**. Final new-area traversal and installed
smoke each pass **119/119**; households/residents **92/92**, original connections
**29/29**, city/range **10/10**. The new 112.4 s walk averages **59.9 FPS**
(p50 14.93, p95 27.70, p99 33.48 ms). Matched existing-city walking is
50.2 → 49.5 FPS; old residential walking 58.2 → 55.4 FPS. Two alternating
camera pairs add 0.805–1.640 ms p50 across the tested day/night views.
The private 3,072 MB residency budget and inherited daylight hill limitation remain
explicit; this is not whole-city/default-budget High qualification.
[Full evidence](../../unity/evidence/next_area/20261127/README.md).

The source survey found no plan assigning the next parcel. East was selected:
it connects both existing street ends, its sampled terrain is −1.8…+0.3 m and it
has no gameplay structures within the parcel. West overlaps the Outer Berms
boundary/depot; south rises to 23.69 m. Full current-scene samples, renderer and
collider bounds are in `survey/adjacency-survey.json`. The selected site and
revision history are in `survey/repair-court-plan.json`.

The terrace is X 16…60 / Z −86…−45, top Y 0. Two 4.2 m openings continue the
first block's streets at Z −51 and −83 through its temporary east edge. The
linking lane is X 19 and the main working lane X 42.5. The north homes are
X 22…40 / Z −61…−54, two storeys; south homes X 22…39 / Z −80…−72, three
storeys. The low workshop is X 46…56 / Z −77…−60. Its genuine walk-in west bay
is centred on Z −66 with a 3.2 × 3.2 m opening. Upper homes remain closed.
The first greybox put the north row across the front street; clearance rejected
that before material integration. Revision 2 passes 814 route samples.

`author_repair_court.py` authors three independent building LOD pairs and a
separate boundary pair using the existing Ward masonry kit. It retains exact
window/door-height course breaks, metre UVs, recessed openings, copings, service
pipes, one steel-supported balcony and five static textiles. Source:
`repair-court.blend`; material previews and both-LOD geometry checks in `review/`.
The preview ground and lamps are excluded from model exports.

`layout_repair_court.py` records 82 existing props, 93 sand placements, 63 plant
clumps and 64 decals. Two occupied islands use the open square: a communal table
and a workbench with parts/barrow/stock. Lanes and workshop have purposeful
storage, used containers, caught paper/tins, irregular sand, joint weeds and
selected wall growth. Six prints reuse all four original imagegen poster designs.
Original texture/material/plant/prop licences remain in the earlier catalogue:
[weathering catalogue](../ward_residential_weathering_20261127/README.md),
[street kit](../street_dressing_20260930/README.md),
[SimReady picks](../simready_props_20261122/PICKS.md).
No fal, Meshy or new paid asset spend; no new residents or dialogue.

Editor pass `WardNextArea20261127` owns **Ward east repair court (20261127)**,
its `repaircourt_*` landmarks, new mesh variants and prefab instances. It changes
one basin chunk and both old boundary LOD references by scoped clipping; imported
originals and the first block's derived meshes stay intact. Original references
and the disabled edge collider are recorded under
`unity/evidence/next_area/20261127/originals.json`. Rollback restores these,
removes only the new root/landmarks and prunes its lights from existing circuits.
Never copy an old whole-scene backup over later unrelated work.

Programme: `~/.local/state/ward-programme/next-area-20261127/`. Wrappers compile
first, hold the shared Unity lock, use capped scopes and preserve incidental Unity
settings. The original installed player and pre-task scene are recoverable there.
Native runs use private display :5 and private saves. Steady 30 FPS is the working
floor, aiming higher; the inherited slower daylight hill and pacing limitations
remain unresolved until matched current measurements show otherwise.

The first native review passed 119/119 traversal checks. It identified a bare
workshop and a floor-level small anvil: the finish adds a braced 80 cm pedestal,
a correctly scaled bench anvil, repair stock and tool stations. The newly exposed
back of the shared wall receives its own masonry face and cut end reveals; six
papers retain their actual source aspect ratios. These changes are included in the installed r3 player and its final native proof.

Area 3 continues through the [fresh-chat handover](../ward_area3_20261128/HANDOVER.md).
The world-map artwork/schematic was not updated in Area 2; use the saved 3D scene
and survey JSON for subsequent layout work.
