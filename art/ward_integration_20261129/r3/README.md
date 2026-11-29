# R3 scoped integration handoff — 29 November 2026

Combined source/scene/build writer stays 01a226cb-00ce-71b3-b34d-665728b28bec. This directory is outside Assets and was prepared CPU-only by Hauler chat01a226de. No import, scene mutation, app or new build has run here. Kanban tools absent; use board="Ashfall" if available later.

Carl's explicit scope, confirmed by R3 art owner01a227aa-1542-7743-addd-1169eed0cbb4: “Can you hand the R3 Road Hauler over to the Unity integration session so it can go into the next build?” This is in that chat, “Refine Road Hauler 02 in Blender”, immediately after R3 delivery/comparison. Ownership was not transferred by the art handoff.

Input /home/teknetik/code/ao2/art/karaveen_road_hauler_20261129/r3/export/road-hauler-r3.glb SHA2567311e6bdd71ee0213fbb29baeeb1811c2f5179e66ea11472d678d90856a191d4.

CPU contract.json independently proves all218 node names, parent relationships and local TRS exactly equal R2;93 mesh names/order equal. R3 has198128 triangles,28 materials including12 RH_R3 variants,48 images. GLB glass is BLEND/double-sided, alpha.55/roughness.23. Blender preservation/mechanism/17 socket checks remain dated art-owner evidence; no native claim. New roof reaches3.516m, whereas old query stops3.49m. Height fix keeps underbody query bottom.39m and roof collider bottom3.34m.

## Owner execution sequence

1. Take FRESH scoped recovery of CURRENT scene (normal50/camera/input fixes), full own RoadHauler art tree and metadata, current full candidate plus source/evidence freeze. Preserve old native-asset-conversion.json/unity-reference-verify.json/current-scene-route-survey.json before helpers overwrite them. Do not restore an earlier whole R2 scene. Recovery and lease/apps/caps remain combined owner's responsibility.
2. Inspect SHA256.json, helper and route-envelope.diff. Copy ONLY RoadHaulerR3Upgrade.cs to Assets/AthenHill/Editor, apply the one-line route-envelope.diff if its before hash still matches. The route change uses the actual serialized hauler snapshotBodyHalfSize/bodyQueryCentre, eliminating stale R2 hardcoded height. Do NOT rerun old Install/driver baking or replace old runtime source from staged copies.
3. Run compile_check.py (288 runtime +252 Editor including this staged helper compiled CPU-only here; actual source owner must repeat after copy). The helper has NOT been executed in Unity.
4. Use owner's current safe capped nographics authoring wrapper, fresh bounded grant and both locks/watchdog, one app, normal player priority. Environment RH_R3_APPLY=7311e6bdd71ee0213fbb29baeeb1811c2f5179e66ea11472d678d90856a191d4 and RH_R3_REVIEW=<fresh absolute per-attempt evidence directory>. executeMethod RoadHaulerR3Upgrade.ApplyBatch. It owns copying the verified R3 over the live Models/RoadHauler02.glb with meta unchanged, sets existing importer Legacy/readable/mips, invokes existing RoadHaulerRuntimeAssets.Prepare SAME prefab path, and checks rest/reference/clip/GUID contract before any scene save. It empties the scene during prefab rebuild and then reopens CURRENT saved scene. On ANY contract drift stop, retain reports, inspect recovery; no auto rollback or dangling reference acceptance.
5. In a separate fresh-process safe authoring job, same RH_R3_REVIEW, invoke RoadHaulerR3Upgrade.VerifyBatch. It verifies reopened contract/materials plus existing source verifier and PATCHED static route survey. Separately run source owner's population capsule/floor graph export+verification, child network and normal50 census checks. Review exact source/scene deltas, then relevant focused/full suite as owner determines and a proper full asset build. All build/native acceptance is outstanding.

## Expected mutations

- New Editor helper +meta and one existing RoadHaulerRouteSurvey line.
- Same live GLB path replaced R2→R3; .meta SHA/GUID unchanged.
- Native RoadHauler assets regenerated through existing pipeline, same prefab path/GUID. Existing meshes/materials/textures copied in place by existing name+localID keys; new variants/images get own native assets. No speculative deletion of old assets.
- Existing scene: exactly3 Hauler query vector fields; Cab roof Transform localPosition.y3.40→3.43; Cab roof BoxCollider size.y.12→.18. Query centreY1.94→1.965, physical halfY1.55→1.575, snapshot halfY1.55→1.575. Other axes unchanged. RoofTransform/collider may be nested scene children, durable IDs captured in before.json.
- No other mechanics, wheel configs, depot, save identity, driver clips/bindings, worker/NPC/mission/world/scene-graph changes are allowed. Current native prefab transform hierarchy and object IDs must survive; helper fail-closes on any drift.
- Existing generic native-asset/reference/survey report files are rewritten by existing pipeline; retain their R2 evidence first. Helper writes before/expected/material/apply/verify reports to RH_R3_REVIEW.

## Limitations / next native gates

This is a reviewed, compile-checked helper; actual Unity import/binding/material validation is UNRUN. Quarterlights are batched into inherited exported mesh nodes, so render-state/count checks do not establish visual correctness. Inspect actual cab side glass on both sides, transparency/depth/double-sided state, driver/door clearance and materials in native day/night views. Existing native adapters outside Assets remain suitable after candidate refreeze, with explicit real-key Continue and all-run runtime log scans. They cover boarding/clips, six-wheel steering/braking/forward/reverse, service panels/repair/upgrade/free and blocked recovery/Continue. They do not expose every23 Blender workshop controls as gameplay. Keep those source mechanisms editable; do not invent gameplay endpoints to claim full coverage.

GPU still had <8700MiB free at last observation. No native grant. Two startup ceiling failures are retained, no guard relaxation; shippingHigh is not qualified. Preserve installed ground-r5 until full candidate qualification and owner's deliberate promotion.
