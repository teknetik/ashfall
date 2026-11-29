# Karaveen ground and wall repair — 29 November 2026

Carl reported holes in Karaveen, apparently hidden walls when driving out toward the Outer Berms, and arbitrary wall endings. He confirmed the blocked approach was east, past the repair shed and yard edge. This is a scoped repair of the existing saved scene, retaining Yard Mule R12, the four Courts, oasis and all districts. No branch switch/reset, original asset replacement, runtime feature work, paid generation, commit, push or Day deployment.

**Delivered locally:** ground-r5 is installed at `unity/AthenHill/Builds/batch-final-20261127`, with the final installed-path smoke passing83/83. [Native review](review/NATIVE-REVIEW.md) and [evidence/limits](../../unity/evidence/karaveen_ground_repair/20261129/README.md). The previous R12 player was retained at delivery; it was retired in the later authorized integration cleanup, after freshly verifying the complete installed ground-r5 package and its retained full rollback. See [cleanup/recovery](../ward_integration_20261129/README.md).

## Authored changes

- Replace the eastern yard's veneer-only retaining wall and its 30 separate box supports with a continuous, collidable terrain grade. The original EastShoulder prefab remains inactive for scoped recovery.
- Seal the exposed apron/terrain cut around the parcel. The new perimeter spans X58–104 / Z−42–38, excluding the existing yard interior. A continuous underlay extends beneath partially covered Freight/Works floor cells; their original rendered surfaces, route heights and supports remain in place. Two current Basin mesh references receive new derivatives, and two eastern natural-shoulder collision meshes follow the same terrain cut. The unrelated northern shoulder retains its original collision mesh.
- Break the two remaining strip-wall ends into whole damaged courses in every existing LOD and shadow mesh. Add opaque, stepped solid cores matching the broken profile and 48 individual chipped masonry fragments, including fragments spilling past the broken ends. Replace the two blunt strip-wall box colliders with the actual solid-core meshes.
- Four saved review cameras and three QA landmarks are additive. Everything is ordinary editable scene geometry, mesh assets, existing materials and colliders. Original city render chunks retain their source fingerprint.

## Source and recovery

The authoring/verification pass is `unity/AthenHill/Assets/AthenHill/Editor/KaraveenGroundRepair20261129.cs`; its added mesh assets live under `Assets/AthenHill/Art/KaraveenGroundRepair20261129`. Initial authoring fragments in this folder are historical drafts; the installed Editor source is authoritative.

`unity/evidence/karaveen_ground_repair/20261129/recovery.json` records the precise original scene paths, mesh GUID/local IDs, collider mesh references and active/enabled state. Recover only those selected references and remove the repair-owned root/landmarks; do not restore an old whole scene over later work. The original northern shoulder reference was restored during refinement and is not an intended change.

The programme directory is `/home/teknetik/.local/state/ward-programme/karaveen-ground-20261129`, with shared-lock, capped `pass.sh`, `build-final.sh`, `native.sh`, private saves/display, logs and pre-step scene snapshots. Its initial `scene-before.unity` is a safety snapshot, not a normal rollback instruction. Native tests never touch Carl's save. No Kanban tool is available in this session; any later task/card must use `board="Ashfall"`.

## Qualification and limits

See `unity/evidence/karaveen_ground_repair/20261129/README.md` for the final observed results and installed package identity.

Native art review rejected the first smooth diagonal wedge. The final whole-course revision retains original stone fragments instead of clipping their faces along one line, removes unsupported long coping fragments, and blends ground to the nearby city paving and Works/Freight surfaces.

The initial broad vehicle envelope extended into the existing steep eastern ridge and failed; a second starting envelope intersected the parked, visible cargo cart. Both original failure reports are retained. The qualified crossing corridor is chosen between the parked cart and the ridge, across the removed wall at X98.17. This does not certify arbitrary driving over the mountains or the whole Outer Berms. The vehicle's inherited bounded saved-pose policy is unchanged.

The wall/ground source survey covered X42–174, Z−100–100 at 1m intervals, plus collider/renderer bounds. Its `visualY` is specifically the enumerated terrain/apron meshes, not every city/household floor or roof; a null value alone is not proof of a visible hole. The initial `after-ground.json` also predates the continuous-underlay refinement and does not include the new grade in its visual-only filter. Final direct collider probes and native tests supersede it for the replacement surface. Native before views retain the actual exposed cut edges and abrupt ends.

No full Edit Mode suite or whole-city performance certification is claimed. Historical Yard Mule/district evidence remains scoped to its original revision. Shipping quality, textures, graphics API, gameplay and saves are unchanged.
