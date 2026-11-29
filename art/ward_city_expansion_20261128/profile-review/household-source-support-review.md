# Household endpoint support candidate — 28 November 2026

The owner reports a genuine **91/92, rc1** household regression: `east_households` target `(−3.4,−63)` ended at `(−3.40465665,.130306974,−63.1220551)`, grounded and camera-clear. The inherited `R.walk` flat-datum assertion is `abs(Y)<.12`; this observation exceeds it by .010306974m. No tolerance change or scene/prop mutation is justified by this source review.

**An existing low basket collider is a concrete support/contact candidate.** This is saved-source evidence and a CPU footprint calculation, not an actual Unity contact diagnosis. The owner is independently querying native Editor Physics.

- [Dressing layout](/home/teknetik/code/ao2/art/ward_residential_dressing_20261127/layout.json) places `basket_lidded` at `(−2.9,.014,−63.1)`, scale1.2/yaw15.
- [Saved household prefab](/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Art/ResidentialDressing20261127/ResidentialHouseholdDressing.prefab:1636) confirms nested instance4232183479421424876 named `11 basket_lidded (floor)`, actual saved local position `(−2.9,.014472548,−63.1)`, scale1.2 and yaw quaternionY.1305262/W.9914449. No collider component is removed from that instance.
- [Basket source collider](/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Prefabs/StreetDressing/SD_basket_lidded.prefab:66), GUID `ec770b5a7b9cb27559a4456f4fd9b89f`, is an enabled non-trigger BoxCollider, size `(.319148,.2005,.23414001)`, center `(0,.10025,0)`. At the saved placement its height is .2406m and its top is approximately .255072548m.
- [Saved CharacterController](/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity:75454) has height1.8, radius.35, centerY.9, stepOffset.3 and skinWidth.03. A rounded lower capsule can contact the basket's edge even while a central downward floor ray does not intersect the basket.

For the horizontal footprint test, inverse-rotate player minus basket centre by the saved15° yaw; subtract scaled collider half extents from the absolute localX/Z, clamp each remaining component to zero, then take Euclidean length. This uses the authored/saved placement, assuming the inherited household parent frame remains unchanged. It is not a renderer AABB approximation and does not model capsule contact resolution, vertical collision normals, skin width, motor snap or effective runtime scale.

| Source-space point X/Z | Nearest basketBox distance | Nearest shared-tableBox distance |
| --- | --- | --- |
| Actual −3.40465665/−63.1220551 | .290489m | 1.004613m |
| Nominal −3.4/−63 | .317356m | 1.031466m |
| Candidate −3.7/−63 | .607134m | .743662m |
| Candidate −3.8/−63 | .703726m | .650182m |
| Candidate −3.9/−63 | .800614m | .558963m |
| Candidate −4.0/−63 | .898175m | .471320m |

The actual and nominal endpoint are both within the .35m capsule radius of the basket footprint. Overshoot is therefore **not necessary** for a footprint conflict, though the observed Z offset brings it closer. The table comparison uses the existing `picnic_table` placement `(−5.6,.015,−64.1)`, yaw18/scale.85 and source BoxCollider size `(2.06172,.746,2.7805161)`.

X≈−3.8 is only a candidate for the owner's capsule/floor survey: moving west increases basket clearance but reduces table clearance. Test the complete approach, room return and arrival tolerance envelope, not one nominal point. Nearby grass pot `(−2.5,−62.2)`, bench `(−2.5,−64.1)` and other props still matter. Wind-laid sand source centres sit farther east atX−2.01; these centre positions alone cannot exclude their mesh extent or collision policy. Do not infer the support cause from visual prop centres, a single vertical ray or this footprint calculation.

Preserve the failed native report and old route evidence. Any owner-adjusted QA path must be source-recorded and qualified with real keyboard input, without moving inherited props or widening the flat-floor assertion. The reviewer ran no engine/native/GPU job and changed only this isolated review record. All Kanban explicitly `board="Ashfall"`.

## Owner Physics evidence and wrapper review

The subsequently saved [floor survey](/home/teknetik/code/ao2/unity/evidence/districts/20261128/household-floor-readonly-survey.json) confirms centre-ray floorY0 and the exact basket bounds/top≈.255072564m. The [capsule survey](/home/teknetik/code/ao2/unity/evidence/districts/20261128/household-route-capsule-survey.json) reports oldX−3.4 basket overlaps, while candidateX−3.8/−3.9/−4.0 have no nonfloor overlap across82/82/81 approach/return samples respectively. This confirms the old path's capsule-footprint conflict and supports surveying a revised QA path. These are owner-run Editor observations, not a native retry result or continuous contact-force trace.

The82 nominal route samples do **not certify a full isotropic .35m arrival-error envelope**. The nominalX−3.9 tableBox gap≈.559m leaves≈.209m beyond the .35m capsule radius. Keep the legacy native arrival/floor/camera assertions and exact observed positions; do not generalize those centreline samples to blanket off-route clearance.

The owner selectedX−3.9 and wrote [the isolated wrapper](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/native-draft/check_households_clear_route.py). Static review finds that it delegates the entire legacy body, keeps all original `R.walk` assertions/arguments, and remaps only `east_households` X−3.4→−3.9 atZ−63 after checking its original coordinates. It requires `RESIDENTIAL_SHARED_TABLE=1`, records original/new coordinates and source/survey provenance, requires exactly one adjusted call, and restores the shared walker in `finally`. Resident, room, video and day/night capture logic remain in the legacy body.

[CPU guard review](/home/teknetik/code/ao2/art/ward_city_expansion_20261128/profile-review/household-wrapper-cpu-review.json) executes only the AST-extracted wrapper function with fake legacy/R/S objects; it imports neither the wrapper nor a native harness. All seven cases pass: exact one-point success and unchanged other points/arguments; missing environment; changed legacy point; duplicate point; missing point; legacy exception; and an original failed assertion retained as failed. Original walker restoration is checked after every case. No material static wrapper defect was found. The new native full household case must still pass; original91/92 remains retained.
