# Ward remaining districts — delivered qualification record

**Delivered locally: districts-r3b.** All four zones are connected and installed at the normal Linux player path, retaining all four Courts and oasis. Installed checks pass111/506/10 in their distinct scopes. Significant intermittent frame stalls remain; consistent pacing is not certified.

Karaveen, Freight, Works and Growers retain all four Courts, oasis and core gameplay. Patched walk-in work/rest sheds, open broken-wall transitions, static caravans, productive-looking beds/channels/nurseries and reused shade trees are scene/assets. They do not add vendors, driving, farming or crafting mechanics. No new residents/dialogue/runtime logic or paid generation was added by this district programme. The separately authorized Yard Mule source is not integrated. Carl's in-game verdict is pending.

## Exact identities and recovery

Normal Linux player: `unity/AthenHill/Builds/batch-final-20261127`, **districts-r3b**. Its345 package file hashes match the qualified candidate manifest exactly, before and after directory promotion. Prior **oasis-r5** is preserved outside Builds at `/home/teknetik/.local/state/ward-programme/karaveen-20261128/installed-before-districts-r3b`; profile baseline remains under the same programme's `baseline-oasis-r5`. Recover only a deliberately selected layer/package; never restore an old whole scene over the later districts.

Scene SHA256 `bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95`; released oasis scene `abf3a2ff24ca3a7db678227252e6d78b67f21bcd7a46846b4450129605d19cf7`. Runtime DLL unchanged: `b4849d7ca715cb03828b906fd203440b026aa5fdedb5f0f86b20f172432b6920`. Candidate345-file manifest fileSHA `598e41c41579d9ceb8ed44adbc14fd850bcae4d97286e3dc81dae83c54ea4a9d`; baseline manifest fileSHA `652b421542337f5f07085b980b6e77b14c9e3d262650b1dfd8b33f1992732230`. Final source proof:1,286 frozen source paths and2,357 protected preprogramme paths unchanged; scene and AGENTS current-build documentation intentionally differ. Source compile269/237/102; build0errors/350warnings. No fresh full EditMode suite.

[Exact exported evidence/index v2](final/export-index-v2.json), [promotion identity](final/identities/districts-r3b-promotion.json), [final source/package check](final/identities/delivery-freeze-final.json), [source/recovery](../../../../art/ward_city_expansion_20261128/README.md), [bounded delivery decision](../../../../art/ward_city_expansion_20261128/DELIVERY-REVIEW.md).

## Conditions and scope

Native Linux Unity6000.6/OpenGL on RTX3060 12GB,1920×1080; original source textures/mipmapLimit0 and private3072MB streaming target (`ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072`). Periodic texture diagnostic scans stop after application. This does not establish full-resolution texture residency in every frame. Shipping graphics defaults and runtime DLL unchanged. Serial heavy jobs use shared Unity/Blender locks, watchdog, private display/save fixtures and bounded parent/player memory caps. Private QA does not certify default-budget High. No whole-city consistent30FPS or GTA6 parity claim.

## Native physical and inherited core checks

Seven candidate connection reports passed7,999/7,999 assertions,2,648 expected recorded leg keys: Karaveen221, Freight1,029 at each hour, Works1,145 at each hour, Growers1,715 at each hour. These cover real-keyboard full routes, expected ground/grades, camera clearance, first-person interior entries, jump/Inventory blocking and real gate returns. Three bounded shoulder cases passed4,236 assertions,1,108 approach/home legs and290 shoulder legs at13/20.5: Freight retry956, Works1,316, Growers1,964. Natural probes extend beyond the return ramps onto local current-Basin collision; this does not qualify world-wide physics.

Inherited scopes: household92/92 at reviewed clear QApoint; oasis retry44/44 (declared full daytime route plus one nightcourtleg); Area4 98/98 (23day route, four first-person and three nightreturn legs); city/range10/10, including nested47/47 city legs, Vex/Torr/Linn/Mira modal blocking, atomic flask purchase/scrap sale and Lattice. These are not complete repeated night loops of all inherited content. City/range's original modern-path health-v1 mismatch is retained beside separate legacy-layout v2 review/native0; continuous cgroup pressure is unavailable for that original case. Seven inherited source verifiers+oasis120, source centre1,044/455/646/1,484, widths693/1,020/2,259 and north-apron572 pass.

Explicit normal-path verification passed: Karaveen daytime real-walking video111/111 (36 legacy authored legs; grounded flags recorded, not separately asserted); distinct Freight/Works/Growers day smoke506/506 with all167 authored endpoints (44/61/62), unchanged .30 finalXZ/.16 grade/ground/camera assertions and real gate returns; legacy city/range10/10 with its separate nested original-city loop. All native/healthrc0. Legacy city/range normal launch is corroborated by the frozen driver/environment use and saved Mono log; it has no modern actual-argv JSON. Its three transitive test dependencies are post-run hash-recorded in the independent review, outside the14 prelaunch-enumerated archive; they are not retroactively called pinned. No source-change evidence warranted another test. The smoke is not a repeat of dense2m/interior-first-person/input/night matrices; candidate qualification and exact package-byte identity remain separate. Video is H2641080,3,512 recorded frames/175.65s at nominal20fps, not a game-FPS measurement. Modern installed pressure observations192/713 have observedhigh/max/OOM/kill0; continuous legacy city/range pressure remains unavailable. [Installed Karaveen review](../../../../art/ward_city_expansion_20261128/profile-review/installed-karaveen-walkthrough-review.md), [installed route review](../../../../art/ward_city_expansion_20261128/profile-review/installed-district-routes-review.md).

## Performance: reviewed, with significant pacing limits

[Final84 review](../../../../art/ward_city_expansion_20261128/profile-review/FINAL84-REVIEW.md) was generated before promotion while approved executable paths existed:84 valid samples,21 actual condition/definition-matched comparisons,277,857-frame inventory and58>100ms-row inventory. These inventories are not pooled distributions. Main70 plus distinct late-uptime14; superseded short-c was unrun. Separate sparse Freight2 has zero baseline comparisons and is excluded from final84. Original actual launch paths/settings/clocks in raw evidence remain historical facts; portable derivatives relink only byte-identical input evidence.

All34 new fixed views have zero>50/>100ms; slowestmean48.137972FPS Growersoverviewnight, worstmaximum37.865464ms Freightdispatchday. Karaveen moving day/night have zero>50ms, maxima39.950940/46.106618ms. Ordinary high means do not clear intermittent long stalls.

| Moving diagnostic workload | Mean FPS | p50 / p95 / p99 ms | Max ms | >100ms rows |
| --- | ---: | --- | ---: | ---: |
| Freight13 |96.518|7.212 /21.795 /25.496|533.749|12|
| Freight20.5 |81.712|11.025 /22.579 /25.274|521.093|1|
| Works13 |94.563|7.495 /23.198 /25.610|609.025|2|
| Works20.5 |85.534|9.081 /23.996 /27.364|594.209|10|
| Growers13 |88.736|9.644 /22.754 /25.768|455.165|15|
| Growers20.5 |66.067|14.205 /23.887 /27.698|473.425|10|

These three zones use210/213/337 dense≤2m checkpoints per warm/sample pass with .22s settling, snapshots, grade/ground/camera assertions and report I/O inside timing. Karaveen uses36 legacy running endpoints; inherited city uses its original sparse running workload. Means are not interchangeable or matched incremental costs.

Repeated inherited city means baseline65.921→candidate63.334 and66.212→62.709FPS; gate median costs repeat, other camera/tail deltas mixed. Candidate-b retains six>100ms/max134.055763ms. The targeted440s-idle late-uptime pair records baseline67.754116FPS/max465.026528ms and candidate63.714784FPS/max450.860471ms, one>100ms each. Both actual host walk envelopes span savedlaunch+600s, but launch clocks/command envelopes/frame boundaries do not prove exact engine age, common mechanism, timer or cause. Candidate late daylight hill also retains max50.579105ms/p99 cost8.210162ms. Large late frames are not candidate-exclusive; this does not clear lower means or any earlier bursts.

Separate [sparse Freight review](../../../../art/ward_city_expansion_20261128/profile-review/freight-sparse-review.md):44warm+44sample walking endpoints,269 assertions each/native0/health0. Day18,845frames/194.622772s,96.828340FPS,max46.866916ms, zero>50/>100. Night15,316frames/192.451441s,79.583712FPS,max161.274120ms,29>50/16>100. Remaining endpoint settling/assert/report overhead is explicit. Process lifetimes407/401s do not distinguish diagnostic density from duration/uptime; sparse did not eliminate all hitches. No optimization or cause claim.

GPU/render timing is unavailable throughout. Resource findings remain: Works shoulder memory.high1070; dense Freightday2054/night5131; Growersnight2407. Sampled max/OOM/kill0 is bounded by1Hz sampling/final unobserved intervals, without synchronized hitch/resource causality. The seven original connection cases alone have4,247 exact-player observations with zerohigh/max/OOM/kill; it is not a programme-wide zero-pressure statement. Sparse day/night407/400 observations show peaks8,918,626,304/10,053,435,392B and observedhigh/max/OOM/kill0. Earlier GPU guard kills, daylight-hill/default-budget High and historical night hitch limits remain.

## Retained failures and art limits

Original failed evidence remains: stretched gate fitting art; route/rail/grade/desk/gantry conflicts; invalid UV metric2 call; two driver143 interruptions of unknown origin; old-shop porch obstruction; arrival overshoot; veneer-only interior bases, outward lamps and long north divider; Freight shoulder701/703; household91/92 near an old low-basket capsule overlap; private-display loss/Oasis17/18 with XIO→SIGSEGV; outer art driver2 despite inner captures complete; legacy-layout health-v1 mismatch. Scoped fixes/retries preserve unchanged thresholds and old props where possible. The Xserver loss/native fault cause is unknown; no system core was available. One opaque task-created Mono process-memory blob was metadata-hashed and removed without exporting its contents.

[Independent R3b art review](../../../../art/ward_city_expansion_20261128/NATIVE-ART-REVIEW-R3B.md) accepts the sampled task-light correction and earlier opaque interior/open north transition improvements. Dim nursery trays/dark upper corners and black paving stitches remain; motion/render cause is unproved. [Arrival source review](../../../../art/ward_city_expansion_20261128/profile-review/arrival-paving-source-review.md) records shallow surface/tile relief without establishing z-fighting or a shader cause. Counts/camera views do not establish new mechanics or Carl's acceptance.

Dawn only; no commits/push/Day deployment. The programme is a bounded environment delivery with explicit pacing/art limits, not a whole-game quality certificate.

Portable review delivery: [relocation audit and overview](../../../../art/ward_city_expansion_20261128/profile-review/PORTABLE-EVIDENCE-REVIEW.md). It links the84 formal samples/21 comparisons and separate sparse2/zero comparisons to exact exported copies, with original manifest/index provenance. Conditions, definitions, comparisons and historical actual launch/settings/clocks are preserved; original manifests remain immutable.
