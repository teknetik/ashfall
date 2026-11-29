# Area 3 review — cistern-r4

Native static and sampled-motion review completed on 28 November 2026 at 1920×1080 High,
render scale 1.0, OpenGL Core, private 3,072 MB texture budget. Agent review is
against the accepted Ward Area 1/2 material/detail standard, not a claim of GTA6
parity. Carl's in-game feedback is pending. The native evidence record contains the moving/performance results and the retained hitch limitation.

All 20 day/night native images were inspected, including pedestrian masonry,
shared boundary, cistern, shelter, player and first-person basin views. Original
frames remain in `unity/evidence/area3/20261128/native/captures/run/` after collection.

| Category | Static score / 5 | Finding |
| --- | --- | --- |
| Composition / silhouette | 4 | Staggered two/three-storey homes and a low open shelter create a narrower inhabited lane; both old streets continue through the shared boundary. |
| Scale | 4 | The 1.8 m player provides scale for doors, balcony supports, cistern, taps, tubs and furniture; the shelter entrance is clear of garments. |
| Material detail | 4 | Metre-scale Ward masonry/PBR materials retain recessed openings, mortar, coping, shutter ribs, cloth and metal wear in native close views. |
| Lighting / depth | 4 at working nodes | Warm inward lamps make the basin rims, work surfaces and approach readable. Perimeter lanes, the shared wall and the far side of the cistern remain dimmer. |
| Density / storytelling | 4 | Off-wall cistern/queue seating, sorting table and wash shelter give the open space a purpose. Sand, joint growth, papers and caught litter complement household stores. |
| Character / animation | Preserved; no new actors | Existing characters, rigs and routes are retained; inherited residents are checked separately. |
| Temporal stability | 4 within sampled route | 109.05 s native walkthrough, 1920×1080 at 20 fps capture; eight distributed frames inspected with 81/81 movement/camera assertions. No large geometry discontinuity is visible in those samples. Fine wide-edge shimmer remains; brief transitions are not exhaustively certified. |
| UI / readability | 4, preserved | The existing HUD remains readable; city/range and modal-input checks pass. Posters keep their torn alpha and original aspect ratios and occupy solid masonry. |

The initial r3 night shelter was rejected as too dark. r4 turns the front lamp
inward and adds a second inward lamp on the opposite post. No exposure/ambient
change conceals the correction. Pre-native corrections moved a watering can out
of a door approach, moved drying garments over the troughs and a paper off a
window, and removed a redundant shared-wall face. The failed/interrupted records
are retained; a successful screenshot script alone is not art acceptance.

Upper homes remain closed; water/crafting props here are dressing, with existing
crafting still at Brann/Torr. Textiles are static. No new residents or dialogue,
world-map artwork, paid generation or global asset replacement is included.

All six original city cameras were compared before/after by day/night. Existing
architecture, materials, skyline, planting and lighting remain consistent, with
the expected distant expansion. The new-area day/night walks average 66.7 / 65.8
FPS. Two camera pairs add 0.425–1.085 ms p50. Initial combined-sequence old-route
hitch clusters remain explicitly retained; isolated repeats have no frames over
100 ms on either build. The cause of the first clusters is unproven. See
`unity/evidence/area3/20261128/HITCH-REVIEW.md`; they are not explained away.

Agent verdict: accept this bounded addition with those recorded limits. User
in-game acceptance remains pending. No whole-city/default-budget certification.
