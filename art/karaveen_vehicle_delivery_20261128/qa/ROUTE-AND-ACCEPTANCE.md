# Yard Mule delivery route and acceptance scope

This is a proposed contract, not native evidence. Root owns the current Unity scene, installer, vehicle controller, shared files, GPU and build. QA writes only isolated source/scripts. All Kanban operations must use `board="Ashfall"`; no Kanban tool is exposed in this session. Project Hindsight recall failed for insufficient credits, so local evidence is used.

## Proposed first job

Load three provision crates in Karaveen at a vehicle parking/dispatch point near **(80,0,12)**. Drive north on the existing spine through **(80,0,28)**, **(80,0,32)** and **(80,0,36)** to a receiving parking point near **(80,0,48)**. Exit and unload on foot. The mission agent supplies station/crate marker placement and exactly-once reward semantics; root records final values.

This stays on authored flat support and avoids the Works grades, gates, shed interiors and unsupported outside terrain. The authored Freight connector cut is X77.9–82.1 over Z32–36 (4.2m). A 1.836m-wide Mule nominally has1.182m straight side margin there before collider/prop extents and steering deviations. Its2.04m wheelbase and24-degree central steering yield approximately4.58m centre turning radius, so a U-turn in the connector is inappropriate. Test reverse return with real S input first; a forward U-turn needs a separate live apron envelope survey.

## Source findings and narrow removals

`survey_vehicle_route.py` hashes and inspects the current saved scene, authored layouts and legacy placement manifests without launching a game. Its output lists placement anchors near the route and explicitly does **not** infer collider clearance from them. No ground cluster is currently nominated for removal from that source survey. Do not remove the supported arrival yard, Freight apron, current Basin derivatives or district shoulder colliders.

If root's current-scene volume probes identify an obstruction, record full path, collider type, mesh GUID/localID, original enabled/active state and geometry bounds. Prefer moving or narrowly trimming the named cluster rather than deleting terrain. Rebuild any affected derived render chunk and re-run the original pedestrian connection/width checks alongside the loaded vehicle checks. User authorisation permits necessary ground-cluster removal, not unrecorded wholesale floor deletion.

## Required observation contract

Native QA requests `vehicleState`, which writes `vehicle-state.json`. Suggested shape:

```text
vehicle: position[3], forward[3], speedMps, occupied, groundedWheelCount,
         wheels[{grounded, compression, groundDistance, contactNormal}],
         clearance{minUnderbodyClearance, bodyOverlapPaths, floorSampleY, maxFloorDelta},
         collisions[path]
mission: accepted, paid, loadedCount, deliveredCount, carriedIndex, objective,
         stage, vehicleParked, vehicleAtReceiver
```

The bridge may observe, choose setup landmarks and save/read a private fixture. Every interaction and measured driving leg uses real E/W/A/S/D/Space input. No vehicle teleport, injected transform or direct mission-progress command may satisfy a route assertion. Store a timestamped trace of position, speed, heading, wheels, ground clearance, obstacles and mission state through the loaded leg.

## Required native runs

1. Fresh private save: accept job by E, pick up each physical crate, seat all3 by E, confirm identities/count/visible sockets. Inventory/pause blocks player/vehicle input. Enter by E; normal walking controls restore after exit.
2. Daylight: steering in a surveyed wide apron, accelerator, brake, reverse, safe exit. Drive fully loaded north along the full route with keyboard input. Stop inside the receiver bay, exit into clear supported space, unload3, receive exactly30 credits once. Repeated E must not add another reward.
3. Night20:30: repeat from a fresh fixture and include the full loaded route. Capture separate architecture/worker/vehicle views; captures do not contaminate timing runs.
4. Save/resume: partially loaded cargo, fully loaded parked vehicle, carried crate, partial unloading and paid state. Resume must preserve or safely restore counts/identities without duplicate cargo or payment. Recovery returns loose cargo to source/socket and cannot softlock the job.
5. Off-route/recovery: only within surveyed supported shoulders; recover via the player-facing action with cargo retained. Return with real driving/reverse and safe exit. Do not force exploration onto unknown terrain to create a test.
6. Ground clearance: wheel contact and chassis-underbody samples along route and at turned/loaded positions. No floor fall-through, grounding on decorative plants, chassis scrape or collider overlap. Report actual minimum clearance; do not substitute the source mesh's nominal .4m clearance for a measured result.
7. Original city/range loop, Karaveen/Freight pedestrian connections, and any changed cluster's inherited verifiers. Record source-texture, quality, resolution, driver/API/hardware and frame distributions. Existing district hitch limitations remain; do not erase old failures with clean repeats.

No native run has been performed by this QA subagent. Root must bind these assertions to its actual snapshot/API and record tested source/build identity and results.
