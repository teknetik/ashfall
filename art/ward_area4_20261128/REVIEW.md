# Seed court — native review, 28 November 2026

Candidate **seedcourt-r2**, 1920×1080 High, render scale 1.0, OpenGL Core.
Reference is the existing Ward masonry/domestic standard and Carl's accepted
south-block direction. No whole-game/GTA6 parity is inferred. Static and moving review are complete. Performance qualification has explicit
retained night/frame-cluster limits described below.

Twenty native day/night images cover eight fixed cameras, first-person potting
interiors and third-person player scale. Native traversal passes 98/98 and the
saved/reopened finished scene passes 871 clearance samples. The first r1 build
passed movement but was rejected for its packing-table/drying-post intersection
and dark central potting bench. r2 moves the table and seat and adds a central
practical task lamp. r1 images/package remain retained separately.

| Category | Score / 5 | Observed result and limits |
| --- | --- | --- |
| Composition / silhouette | 4 | A narrow planted working court, low potting shelter and staggered two-/three-storey homes differ from the earlier broad courts. Taller stepped retaining walls follow the eastern terrain. Both street links remain readable. |
| Scale | 4 | The 1.8 m player, 3.2 m shelter opening, 0.64 m beds, counter and picnic table establish useful human scale. Balcony supports, sill depth, roof thickness and door approaches are visible. |
| Material detail | 4 | Native close views retain chipped masonry, metre UVs, recessed frames, shutter ribs, rust/paint, cloth and soil. Original-alpha papers occupy solid wall faces. No source texture downsampling or shared-material changes. |
| Lighting / depth | 4 at working nodes | Two framed roof openings admit daylight. The central r2 task lamp makes the night bench, toolbox and work surface readable; pools define the entrance/floor. Shared boundary, outer lanes and beds are dimmer at night. Exposure/ambient unchanged. |
| Density / storytelling | 4 | Raised propagation beds, off-wall packing table, neighbour seating, drying cloths, potting counter/shelves, watering stock, barrow, saved cases and caught litter explain shared work. Seedlings are sparse young growth. Clear circulation remains. |
| Character / animation | Preserved; no new actors | Current player/NPC/resident models, rigs and routes are unchanged. Existing residents and city loop receive separate regression checks. |
| Temporal stability | 4 for sampled geometry; pacing limited | The 105.6-second real-input walkthrough passes 75/75, with eight distributed frames inspected and no large geometry discontinuity in those samples. Fine edge shimmer remains. The initial night profile has a 22-frame >100ms cluster; clean fresh-route and focused repeats do not explain or erase it. No unconditional pacing certificate. |
| UI / readability | 4, preserved | HUD remains readable in new-area native views. Inventory blocks movement, jumping lands correctly and first-/third-person entry works. City/range passes 10/10; earlier-area, resident and connection regressions pass. |

Upper homes remain closed, textiles static and planting/work fixtures are dressing.
No new residents, dialogue, paid generation or map artwork. Carl's ordinary in-game
verdict remains pending. Day traversal averages 66.83 FPS. Initial night is 60.50 FPS with a 228.396ms
cluster; fresh repeat is 65.18 FPS / 41.595ms max, focused turns 60.59 FPS /
59.471ms max, both with zero >100ms frames. The unchanged baseline separately
has a 24-frame night-gate cluster to 257.595ms. All results remain retained in
`unity/evidence/area4/20261128/HITCH-REVIEW.md`. Two camera pairs add
0.035–0.916ms p50; matched city/residential walks are 49.8→48.5 / 54.1→53.3 FPS.

Agent verdict: accept this bounded addition with those recorded limits. The first
night cluster remains unexplained; shipping/default-budget and broader prior
limits remain. Carl’s in-game verdict is pending.
