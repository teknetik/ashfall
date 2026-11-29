# Road Hauler 02 packaging — 29 November 2026

Target is the original middle-row image in `refs/karaveen-goods-transport-user-reference.png`. Original retained unchanged. This is an engineering interpretation of perspective artwork, not dimensions supplied by Carl.

The near side shows one front wheel and two close rear wheels; the low central wheel belongs to the far side. Resolve this as **three axles / six single wide tyres**, one front steering axle and a rear tandem. No fourth hidden axle. The upright human is treated as approximately 1.8m: the depicted tyre is about 1.3–1.4m diameter, truck approximately twice human height. Perspective prevents a literal pixel-to-metre conversion along its length.

Authored dimensions: approximately 8.9m bumper-to-bumper, 2.65m body width, mirrors up to 3.15m, 3.45m cab roof; tyre radius 0.67m, width 0.46m. Final evaluated bounds, moving-envelope exclusions and imported dimensions must be reported from geometry. Axes: metres, Blender Z up, nose −X, driver left −Y; exported GLB +Y up, explicitly normalized +Z forward in Unity.

| Package | Position / contract |
| --- | --- |
| Axles | X −2.65, +1.90, +3.35; tyre centres Y ±1.08, Z .68 |
| Chassis | Twin longitudinal rails and crossmembers; skid underside .66m; bumper overhangs stay explicit |
| Cab | X −4.35…−1.15; floor 1.52m; roof 3.45m; sloped divided glazing; actual interior and two front-hinged doors |
| Driver | Left seat cushion near (−2.05,−.58,1.98); wheel near (−2.78,−.58,2.40); pedals near (−3.05,−.58,1.58); final hero contact fit pending |
| Power | Behind cab, X −1.15…+.35; visible radiator, manifold, pipes, insulated bus and isolation points |
| Cargo | X +.40…+4.25; structural deck 1.66m; tied cases/tarps forward, removable tank module aft |
| Access | Four cab treads with chassis stringers; side deck ladder in gap ahead of tandem; deck rail gates; safe-ground exit markers later surveyed |

Mechanisms: individual wheel spin and suspension travel at all six corners, front Ackermann steering referenced to the tandem midpoint, functional steering wheel/pedals, two doors with real hinge pivots, forward cab tilt on a front crossmember, rear-fold tailgate, side service shutter, lateral power cassette and vertically removable tank pallet with keyed sockets. Unlike the Mule, the hauler has a clear inter-axle bay for lateral cassette extraction; rearward extraction would strike deck bearers, so that initial packaging idea was rejected before execution. Cab tilt is a stationary workshop operation with doors shut and a front service exclusion zone; roof/engine gaps must be swept before acceptance. Tank removal assumes external lifting, not a magical in-game lift. Repair-ready interfaces do not claim a detailed damage simulator.

Keep local repairs legible: indigo replacement doors/panels, a differently cut ivory corner patch, welded reinforcement, oxidized lower frames, rubbed grab handles, grime beneath filler caps and pipe unions. Broad shared surfaces plus localized physical edge strips/patches and authored labels; no claim of unique high-to-low baking unless performed.

Asset gates: saved-file reopen, all live control responses, wheel/fender/steering/bump sweeps, cab/door/service access and intended-joint exceptions, damper engagement, portable transform animation, GLB reimport bounds/joints/materials and actual reimport render. Runtime gates later require stable per-vehicle identity, compatible v4 saves, six-wheel controller/visuals, fitted driver, safe entry/exit/modal brakes/recovery, supported full swept route, and regressions for the original Mule mission. The former 2.26m pedestrian connector is unsuitable for this 2.65m body; do not shrink the vehicle to pass it.

CPU preparation only at creation. No paid generation, extra workers/voices, new faction/story or fleet economy. Integration and native demonstration remain required after peer handoff.

R2measured full bounds9.318203×3.170000×3.478490m; source meshes1554/182345triangles. Native normalization maps(sourceX,sourceY,sourceZ)→(sourceY,sourceZ,−sourceX), without recentering. Imported6wheel hubs match within0.002mm. Authoring parking candidate(83,.05,−4)clears the complete existing3535node pedestrian graph, but later graph reexport and actual native parked/driving checks remain required. Original Scurve failed against mission provision crates; those crates and original routes are preserved. Failed geometry surveys remain in review/rejected-route*.json.
