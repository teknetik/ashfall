# R3 lamp source review and R3b candidate check — 28 November 2026

**Exact task targets are a sound improvement over a blanket downward pitch, but the first R3 emitter positions still intersect/straddle several corner skins and the sagging rest cloth. The lead's proposed R3b inward diagonal mounts and lower rest fixture clear the tested architectural triangle segments. Native illumination/attachment acceptance is still pending.** No source, scene, Assets, engine or native job was changed/run by this reviewer.

Reviewed [common Editor source](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/WardDistrictExpansion20261128.cs:317), [R3 method draft](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/r3_methods.cs.txt) and the owner's actual [R3 target evidence](/home/teknetik/code/ao2/unity/evidence/districts/20261128/r3-task-light-targets.json). The common source SHA at the CPU candidate check was `3dce63ed36b53a1734c29b5a073b8e8613d42e8251b70f96032065d6a5c20440`; the R3b candidates below were arithmetic substitutions in memory, not changes to that file.

## Confirmed source behavior

`TaskLightTargets` supplies7 Karaveen,5 Freight,4 Works and4 Growers targets. Factory and existing-scene paths call `ConfigureTaskLight` and record the Light/Transform prefab overrides. `Quaternion.LookRotation(target − emitterPosition, Vector3.up)` puts the task on the light axis instead of requiring each work surface to happen to lie inside a fixed pitched cone. Targets correspond to the recorded packing trolley, repair trolley, trade/rest tables, Freight stock/sorting, Works bench/bay and Growers packing/nursery work areas. Some targets are approximate work-zone points rather than a particular prop vertex; the broad spot still needs native judgment of its useful coverage.

The intensity expression selects6 for Karaveen indices0/4/6 and Freight1/4, otherwise4. Count stays20. Range10m,125° outer/75° inner cone, no shadows, colour and circuit/budget membership are unchanged by the aim method. The new strap uses existing `VH_Steel`; there is no new texture/material-family substitution to review. The owner's recorded R3 data independently shows20 targets inside10m,2.96256..8.35555m away and axis error≤0.02798°. This proves aim/range, not illumination or unobstructed emitter placement.

## First R3 geometry concern

A CPU-only two-sided segment/triangle test read the existing exported LOD0 architecture, converted glTF X to Unity X and checked identity node transforms. Emitter positions were computed from the fixture specs plus local child offset `(0,−.02,+.4)` and checked against the actual saved R3 positions. These tests found:

| Zone/index | First architecture intersected toward target | Distance from emitter |
| --- | --- | --- |
| Karaveen1, packing secondary | PackingShelter/WS_ContainerRust |0.0550m |
| Karaveen2, trade west corner | TradeRow/WS_ContainerRust |0.0440m |
| Karaveen3, trade east corner | TradeRow/WS_ContainerRust |0.0465m |
| Karaveen5, repair secondary | CartRepair/WS_ContainerRust |0.0115m |
| Freight0, stores corner | NorthStores/WS_ContainerRust |0.0153m |
| Freight3, dispatch rear corner | DispatchShed/WS_ContainerRust |0.0127m |
| Karaveen6, rest key | RestShade_canvas_LOD0/WS_ClothBone |0.1192m |

At corners, the physical mount is on a post but the original yaw sends the child offset along one adjoining wall instead of sufficiently into the room. Changing only the Light rotation cannot move an emitter out of that skin. The original rest emitter `(85.9,3.15,22.5)` is above the local sagging cloth; its axis hits it near `(86.0074,3.0986,22.5069)`, despite the beam strap itself having a plausible support.

Because the spot lights cast no shadows, these triangle hits do not by themselves prove a blocked real light or a dark native frame. They do establish an implausible near-surface origin/axis relationship. They also warrant checking the LightBudget fallback: its `PoolCentre` Physics ray follows the spot axis to its first collider, so a matching skin/cloth collider can change the chosen centre. Actual Physics/collider inclusion and pool behavior remain the owner's native/Editor checks.

The new rear packing key0, rear repair key4 and Freight rear-store key1 were clear in this architecture test; all eight Works/Growers emitter-to-target segments were clear too.

## R3b candidates checked for the lead

The lead proposed the following fixture yaws and rest height. The emitter coordinates include the unchanged local offset. All listed target rays become clear in the exported geometry:

| Zone/index | Candidate fixture change | Candidate emitter XYZ |
| --- | --- | --- |
| Karaveen1 |yaw225° |74.59716,2.68,−15.43284 |
| Karaveen2 |yaw45° |62.40284,2.68,22.43284 |
| Karaveen3 |yaw315° |75.59716,2.68,22.43284 |
| Karaveen5 |yaw135° |87.40284,2.68,−9.43284 |
| Freight0 |yaw315° |72.59716,3.08,58.43284 |
| Freight2 |yaw45°, symmetric corner |84.40284,2.88,41.43284 |
| Freight3 |yaw135° |84.40284,2.88,56.56716 |
| Karaveen6 |whole fixtureY2.75; yaw90° |85.9,2.73,22.5 |

The full20-candidate pass included12 architecture GLBs: Karaveen PackingShelter/TradeRow/CartRepair/RestShade, Freight NorthStores/DispatchShed/UnloadingGantry, Works WalkInRepairShop/OpenRepairShade and Growers HarvestPacking/NurseryEast/NurseryWest. All20 segments were clear between normalized segment fractions`1e−5 < t < .995`, with distances2.96257..8.19047m. This is a centre-axis/source-triangle test; it excludes lamp fixture meshes, loose props, characters, runtime renderer/collider differences, cone-volume coverage, shading and native image quality. Endpoint trimming avoids counting the intended target's own surface as an intervening blocker. It does not test every point in a125° cone.

The proposed vertical rest hanger centredY3.0 with height0.55 spans2.725..3.275, overlapping the fixture atY2.75 and the actual roof beam nearY3.2. It is a credible way to retain structural attachment while lowering the emitter below the cloth. Its steel material reuse is appropriate; retain the intended non-colliding decorative support. Fresh close views must still show the diagonal corner fixtures' backplates meeting their posts/brackets, rather than hovering or buried in corrugations. Do not treat a clear light axis as a complete fixture-mount audit.

Carry the source target strategy forward with the corrected emitter placement, retain the exact first-R3 provenance and repeat the worktop-focused20:30 views before closing [R2's lighting rejection](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/NATIVE-ART-REVIEW-R2.md). Confirm the packing/repair/rest tables, Freight sorting/stock, Works rear bench and Growers counter/trays themselves receive usable warm light. A bright entrance floor, source range/axis success or successful build remains insufficient. No global ambient/exposure/runtime/budget change is indicated. Scene/build/native ownership remains with the lead; all Kanban operations explicitly use `board="Ashfall"`.

## Subsequent owner-applied R3b Physics evidence

The reviewer read the saved [R3b target results](/home/teknetik/code/ao2/unity/evidence/districts/20261128/r3b-task-light-targets.json) and [native Editor light-axis Physics rays](/home/teknetik/code/ao2/unity/evidence/districts/20261128/r3b-native-light-rays.json). Task rows are identified by `Warm task pool`/`Warm work pool`; additional raw inherited tree-uplight rows must not be counted as newly added task lights or used as evidence that a task emitter still has a near-surface hit. There are20 task fixtures. Their target distances remain2.96256..8.19047m, and maximum recorded axis error is0.01979°. The recorded positions match the proposed corrected corner/rest origins above.

Actual task rays no longer report immediate cladding/canvas hits. In particular the packing key now hits its toolbox about4.13m away, rest key its table5.85m, dispatch its toolbox5.41m, sorting its tools7.81m, a Works shop ray its toolbox4.89m and nursery rays their tables4.14m. Other rays meet farther owned floor/wall/table geometry or report no hit within the owner's tested distance. This supports resolution of the near-emitter placement concern; a no-hit centre ray is not proof of tabletop illumination or a defect by itself.

Evidence SHA256: rays `1f524b4377521e4fa5eb00ca58dfcada43674d0e2ee04d0df055545a3d9c46b4`; targets `e3e1887f8125a7794b29c254b2e7d284875a5f769ef527b2e47593b049b0cf48`. Execution and scene application remained with the owner. The R3b build/native images are pending at this addendum, so the night visual verdict remains open.
