# Karaveen ground and wall repair evidence — 29 November 2026

**Delivered locally: ground-r5 is installed at the normal player path**, retaining Yard Mule R12. [Source/recovery](../../../../art/karaveen_ground_repair_20261129/README.md), [native art review](../../../../art/karaveen_ground_repair_20261129/review/NATIVE-REVIEW.md), [rendering cost and limits](COST-REVIEW.md).

Saved/reopened verification passes **20,480 floor rays and 210 conservative vehicle-envelope poses**. Fresh inherited Editor scopes pass Karaveen1,044, Freight455, Works646 and Growers1,484 samples. Runtime/Editor/test source compilation passes281/242/104 sources; no fresh full Edit Mode suite is claimed.

| Final native case | Checks | Private texture limit | Streaming target | Scope |
| --- | ---: | ---: | ---: | --- |
| Day views / real walk | 36/36 | 0 | 3,072 MB | Five valid views plus30 real walking checkpoints; 1280×720. |
| Night views | 6/6 | 0 | 3,072 MB | Five valid night views; 1280×720. |
| Eastern Mule crossing | 24/24 | 0 | 3,072 MB | 1920×1080; two outward/reverse trips,98 samples, four tyres supported, no body overlap, minimum clearance0.45667m. |
| Freight services | 120/120 | 1 | 2,048 MB | Real repair, upgrade, loading, cancellation and recovery. |
| City / range | 10/10 declared outer scopes | 2 | 1,024 MB | Existing city dialogue, atomic trade, travel and modal tests plus checkpoint/range verbs. |
| Normal installed-path smoke | 83/83 | 2 | 1,024 MB | Byte-verified normal path; conversation, cargo, short forward/reverse drive, input blocking and return. |

Limits0/1/2 mean full/half/quarter global texture resolution in the isolated QA preference file. Source texture files, gameplay, shipping quality and rendering API are unchanged. All cases use private saves/display and capped, serialized jobs. Texture target is not a hard GPU-memory cap. Final broad logic tests needed lower private texture settings after GPU safety failures; these do not qualify default High. The original source-texture visual and actual east-drive cases passed separately. The runtime DLL is byte-identical to R12 and285 protected runtime/dependency/graphics files are unchanged at release.

The private matched1080p comparison has paired median changes−0.17/−0.36ms and mean changes+0.912/−0.126ms. Tail pacing is worse in the two candidate samples: B1 has34 frames>50ms,22>100ms, max181.93ms; B2 has17>50ms,0>100ms, max92.38ms. Baselines have3/0 frames>50ms and no>100ms. GPU execution timing is unavailable. No steady30, default-budget High, full-resolution-every-frame, whole-city or GTA6 parity certification is made.

`candidate-package.json`, `promotion.json` and `final-package.json` record package identity and complete byte/mode/link verification. `build-identity.json` mirrors the installed BUILD-IDENTITY.json. The prior player is retained at programme `previous-yard-mule-r12`; no old source/scene was restored.

Evidence includes raw survey and recovery JSON, the final source manifest, protected hashes, each final native report, exact drive traces, four comparison summaries, settings and the unedited image manifest. Raw logs/frame arrays and the original private warm-route video remain under `/home/teknetik/.local/state/ward-programme/karaveen-ground-20261129`.

Earlier failures are retained in `FAILURES.md`; successful retries do not erase them. The final surface is the direct verified mesh shared by rendering and collision. The early survey's selected `visualY` filter does not include every city floor, and a null sample alone is not proof of a visible hole. No whole-world driving certificate or expansion of the inherited vehicle save-pose bounds is claimed.
