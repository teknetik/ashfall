# Oasis art review

## Direction

Carl's supplied concept has dense food growing and trading, patched stone/metal/cloth, uneven shade and useful clutter. It establishes a surviving oasis and a used settlement. The existing structural city is retained; the concept is not copied literally. See `references/oasis-direction.png` and the supplied defect screenshots.

## Candidate r1 — rejected

Native close views at 13:00 and 20:30, not just Blender preview, exposed:

- Food signs were readable from the reverse side and therefore mirrored. Rotate the sign fronts.
- Small baskets and edible plants culled earlier than their contents at ordinary viewing distances. Correct the new instances' LOD transitions and make the harvest displays substantial enough for a working counter.
- The reused courtyard-tree-bed prefab contains the enclosure and its planting, not a tree. Add real trees from the existing Ward birch instances, retaining their materials and LODs; disable unregistered bed uplights.
- Phase 2 has another one-sided masonry skin on the shared edge. Removing only phase 1's skin left thin bevel fragments seen from behind. Clip both sides, retain the outer-wall end piers, and remove obsolete wall-foot sand/skirt dressing.
- Correct the 27.5 mm offset beneath shelf pots and make shop signs cull with the stall.

The r1 native frames are under the programme's `native/candidate-r1-detail`; its binary is retained outside Builds as `rejected-oasis-r1`. Generic runtime/log checks passed, but the visual defects reject delivery. This is why those checks alone are not art acceptance.

## Candidate r2

The corrected source proceeded through further native inspection; the later R5 review below records the resulting bounded art judgement. Existing architecture and the overall reference-quality gap remain relevant: a local dressing pass does not establish GTA6 or whole-game parity.

## R4 traversal correction

The final-budget household run passed 91/92 assertions and failed `rear_bench_approach stays on the paving datum`: player Y was 0.384 m because an added provision sack lay in the approach and the controller stepped onto it. There were no runtime exceptions. This is an actual placement failure, not a reason to change the 0.12 m assertion or claim a clean household run.

R5 moves all nine stall floor provisions into storage beneath their rear shelves, keeps the original bench/door approaches clear, and reruns the candidate checks. The R4 native report and exact pre-fix scene remain retained under the programme.


## Observed R4/R5 direction review

The final views retain the architecture and improve its use: the new opening reads as a shared garden lane, food supplies occupy supported shelves, window/ground plants have containers and growing stands, and repaired metal and cloth break some repeated masonry. The original door fronts remain visible after the herb-stand move.

| Criterion | Before | Local pass | Limits |
| --- | ---: | ---: | --- |
| Composition / silhouette | 2 | 3.5 | Open lane, trees and awnings improve depth; larger elevations remain regular. |
| Human scale | 3 | 4 | Counters, stands and crops are credible at player height. |
| Material detail | 3 | 3.5 | Existing PBR families and repair panels retain detail; the broader masonry/paving still needs more authored variation. |
| Lighting / depth | 3 | 3.5 | Clocked warm shop lettering is readable; shaded facades and night corners remain comparatively dark. |
| Density / use | 2 | 4 | Edible containers, harvest storage, cooking stock and the garden islands establish use. |
| Characters / animation | unchanged | unchanged | No actors or clips are replaced; resident and gameplay checks are separate. |
| UI / sign readability | 3 | 4 | Original painted labels are readable, oriented correctly and cull with their stalls. |

These scores describe the bounded additions and retained defects, not a claim that the concept or GTA6 target is met. Moving-view stability and final frame-time qualification are recorded with the native results. Carl's in-game judgement remains pending.
