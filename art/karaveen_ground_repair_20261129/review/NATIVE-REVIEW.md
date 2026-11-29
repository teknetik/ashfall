# Native review — ground-r5

The accepted scope is the reported eastern Karaveen ground/collision defect and arbitrary strip-wall endings. Carl confirmed the route was east past the repair shed and yard edge. This is not a new whole-district quality or GTA6 parity certificate.

Original, unedited final screenshots are in [final](final/); hashes and precise native source paths are in `unity/evidence/karaveen_ground_repair/20261129/native-images.json`. Day/night review uses 1280×720, 100% render scale, source textures with global mipmapLimit0 and a private 3,072 MB streaming target. Those settings do not guarantee full-resolution residency every frame. The separate actual Mule crossing used 1920×1080 with mipmapLimit0 and the same streaming target. Shipping defaults remain unchanged.

The eastern wall is absent in the final exit view; a graded, collidable surface replaces it. The south join no longer exposes the long undercut beside the road. Both remaining strip-wall ends lose whole masonry courses and have solid stepped cores and loose blocks. Regular steps in the exposed core still look modular; this is a bounded repair using the existing masonry library, not a new fractured-wall asset family. Night faces remain dim under existing lighting.

| Category | Review / 5 | Finding |
| --- | ---: | --- |
| Composition / silhouette | 4 | Open eastern exit; remaining ends read as missing courses with fallen masonry. |
| Scale | 4 | Existing wall thickness/course heights retained; debris stays away from the main spine and driving exit. |
| Material detail | 3.5 | Existing stone/soil detail is preserved; exposed core caps remain regular and repetitive. |
| Lighting / depth | 3 | Day/shade depth reads; inherited night darkness remains. No lighting qualification is claimed. |
| Density / storytelling | 4 | Rubble is localized to the missing sections, with continuous ground support. |
| Character / animation | N/A | No character asset or runtime edits; real entry/seated driving/exit and cargo service checks pass. |
| Temporal stability | Limited | Real walks/drives pass. The recorded warm-route video is a separate private half-texture capture; candidate frame-time tails remain worse in the sampled comparison. See the cost review. |
| UI / readability | N/A | No interface changes; city/trade/travel/modal tests pass. |

The smooth diagonal R3 wedge was rejected; its two original native frames remain in [rejected-r3](rejected-r3/). The final review does not award all categories a production-target score of four. Functional ground/wall repair is accepted with the stated art and pacing limits; Carl's in-game verdict is still pending.

[Rendering-cost review](../../../unity/evidence/karaveen_ground_repair/20261129/COST-REVIEW.md) preserves both candidate tails, including the first 22 frames over100ms. The better repeat does not erase them. GPU execution timing is unavailable.
