# Outer Berms art review

The baseline is the native Linux main build of 23 November 2026. The first saved revision, `71e07095e`, adds 30 distinct Blender assets in 47 placements. The Linux build `batch-berms-outposts` contains that revision of the scene. The next saved revision, `7ddafb804`, has 39 assets in 56 placements, including a walk-in chart room. The sorting yards revision has 43 unique kits in 61 placements, 23 review cameras and four lights on the existing night circuit.

| Check | Result |
| --- | --- |
| Main baseline | Captured 9 fixed views at both 13:00 and 20:30 on the RTX 3060 at 1920 × 1080. Five-second West Gate samples measured 92.7 and 86.9 FPS. See `baseline.json`. |
| First scene | The editor reopened 30 kits and verified both distance levels, material and collision references, lamp wiring, and gameplay clearance across 47 prefab instances. |
| Survey office scene | The editor reopened 39 kits and verified 56 placements and 21 disabled review cameras. Includes three clock-controlled, unshadowed practical lights. |
| Scene integrity | Across the 39-asset pass the city scene gained 180 serialized records. Two pre-existing records changed, the parent transform and the city light circuit. All baseline records are present. |
| Blender | All six source files reopened. The Asset Browser contains 39 separate collections with embedded previews. Relative texture paths resolved for every file. A single-collection hand-edit export of InspectionAwning reproduced the original near/far/collision mesh identifiers, triangle counts, bounds and material names. |
| Wheelwright repair | Two pieces complete the wheel repair beside the ambushed carriage. All **49** editable Blender collections across nine source files successfully re-exported with matching mesh identities, triangle counts, bounds and material names. The editor reopened their **70 placements** and 25 authored review cameras. The three outdoor lamps follow the clock and the chart has its own continuously lit fixture. |
| Wash crossing | The reopened scene contains 47 kits, 68 placements and 24 review cameras. The unique assets use 242,236 / 56,670 / 31,182 near, far and collision triangles, respectively. Counts across all placements are 340,987 / 80,379 / 38,980 before culling. All 47 editable collections reproduced their shipping mesh identifiers, triangle counts, bounds and materials on a fresh Blender export. |
| Northgate and wash yards | The editor reopened 43 kits and 61 placements after the West Fans approach rocks moved clear of the historical camera. All 43 source collections re-exported with equivalent near/far/solid mesh names, geometry counts, bounds and material slots. All seven Blender source files resolved their textures and embedded previews. |
| Scene integrity through the yard pass | Compared with main, 197 serialized records were added. The existing parent transform and city light circuit changed. All original records are present. |
| First Linux review | 46 native day and dusk captures and eight matched walks. The waystation approach covered 12.2 m every time, with median frame time 5.65–5.68 ms disabled and 5.68–5.76 ms enabled. West Fans covered 7.7 m on every run. A foreground rock obscured the West Fans historical view and the repair bench was dim at dusk. The sorting yards revision repositions the rock and adds a task light. |
| First survey geometry | The unique kits total 184,504 near, 43,097 far and 22,302 collision triangles. Totals across placements are 248,514 / 61,426 / 29,932. These asset totals precede distance culling. |

The primary before/after views are Ossa's West Gate post, the Warden waystation and West Fans. The city control views use the original hill, avenue, gate, grid, Lattice and hero cameras. Source model reviews are in `outpost-kit.jpg`, `field-sites.jpg`, `washlands-and-outer-ring.jpg`, `reclamation.jpg`, `survey-office.jpg`, `sorting-yards.jpg`, `wash-crossing.jpg` and `wheelwright.jpg`.

## Native survey build

`batch-berms-survey` contains the 43-kit scene from `3452838f6`. At both 13:00 and 20:30, the 32 fixed cameras captured the three main outposts, their approaches, the new landmarks and six city controls. The relocated windstone clears the West Fans approach. Real first-person movement reached the office ramp, front door, chart rail, rear doorway and the ground outside. See `native/survey-review/review.json`, `survey-midday.jpg` and `survey-dusk.jpg`.

| Route on the 43-kit build | Artwork disabled | Artwork enabled |
| --- | --- | --- |
| Waystation, two 3.6-second walks | 12.2–12.3 m, p50 5.61–5.68 ms | 12.2 m, p50 5.67–5.92 ms |
| West Fans, two 3.6-second walks | 7.7 m, p50 4.91–5.00 ms | 7.7 m, p50 4.85–5.12 ms |

The first five-second West Gate sample at noon fell to 33.4 FPS with a 94.2 ms p95. The corresponding dusk sample reached 87.5 FPS with a 15.8 ms p95. The baseline noon sample was 92.7 FPS. The short approach walks alone cannot explain the cold-camera result. The next review profiles the same stationary cameras twice per condition after the camera tour.

The paper was hard to read under the office roof by day. At night the concentrated warm spot overlit the upper centre. The new lamp setup widens the beam and uses a softer, more neutral light both by day and at dusk. The camp mess view had a wall in the foreground and the conveyor view had a large foreground boulder. Both camera positions were revised for the next capture.

## Workshop scene

The saved scene contains **51 distinct assets in 72 placements** with 26 disabled review cameras. All ten Blender source files have relative texture links, editable geometry and one embedded Asset Browser thumbnail per kit. All 51 kits re-exported with the same mesh names, triangle counts, bounds and material slot names as their Unity models. Distinct kit totals are 260,908 near, 61,503 far and 31,986 collision triangles. Across placements the totals are 359,659, 85,212 and 39,784 before culling.

The Northgate tram, classifier, wheel repair and salvaged sorting shelter are shown in `sorting-yards.jpg` and `field-workshops.jpg`. The saved scope adds 227 serialized records when compared with main. The existing Berms parent and light circuit are the only two original records edited. The new gravel bar and western saltbush follow the local ground slope.

The 43-kit native build also passed all eight original Outer Berms expansion checks. It exercised first contact, waystation discovery, the caravan and relay encounters, the western outpost, its locker and return after death. See `native/survey-expanse/report.json`.

## Native workshop build

The Linux player in `batch-berms-workshops` contains revision `5ebcdd2b7`. The native review passed 35 fixed views at two hours, both office doorways, a chart-reading position, two sides of a trail marker and eight comparison walks. The 43-kit range tutorial also passed all 10 checks. Its report is in `native/survey-range/report.json`.

At the West Gate post, the first five-second sample reached 101.5 FPS at noon and 93.6 FPS at dusk on this run. To measure the marginal cost after loading, the review then held each camera fixed and alternated the entire artwork off/on twice. Means of the two enabled runs compared with the two disabled runs are below. Animation, streaming and background load contribute to run-to-run variation.

| View | Hour | Disabled FPS | Enabled FPS | Disabled p50 ms | Enabled p50 ms | Enabled p95 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| West Gate post | 13:00 | 88.1 | 86.1 | 11.03 | 11.09 | 15.89 |
| West Gate post | 20:30 | 79.9 | 74.9 | 12.07 | 13.21 | 17.82 |
| Waystation | 13:00 | 234.0 | 238.3 | 3.64 | 3.67 | 7.14 |
| Waystation | 20:30 | 162.3 | 201.0 | 5.20 | 4.40 | 10.52 |
| West Fans | 13:00 | 205.8 | 209.9 | 4.25 | 4.24 | 9.53 |
| West Fans | 20:30 | 152.7 | 171.7 | 5.05 | 4.95 | 12.22 |

The dusk gate had the largest measured median cost, 1.14 ms. The two moving routes covered the same distance with artwork enabled and disabled. The pass found a masonry wall across the camp camera, return-side trail lettering partly hidden by the signpost, and a hot patch on the chart. The follow-up turns the service counter into the open approach, tests the camera ray against solid geometry, fits separate enamel faces around the post and reduces lamp intensity.

Reproduction uses `review_native.py` with `ATHEN_SURVEY_OFFICE=1`, `ATHEN_WASH_CROSSING=1` and `ATHEN_STATIONARY_AB=1` against the workshop build or later. The historic reviews use their smaller camera lists.

The standard real-input city loop passed on the 51-kit workshop build. It exercised the East Gate start, the hill and shops, four named conversations, buying a flask, selling scrap and linking the Lattice Jack. The final session returned to Play. See `native/workshops-city/city-loop.json`.

## Trail and chart follow-up

The native Linux player in `batch-berms-trails` includes the scene and models in `06fb47523`. The review passed 35 fixed views at 13:00 and 20:30, both office doorways, the first-person trail-sign walk and eight timed approaches. The lettering clears the mast on both faces. The camera at the Fans mess shows the whole serving counter and draining rack from the open yard. The beam falls across the printed map in daylight and at dusk. For a fixed interior crop, median image luminance rose from 49/255 to 129/255 at noon. At dusk the area above 245/255 fell from 15.97% to 0.17%. The equivalent day and dusk comparison views are `trails-midday.jpg` and `trails-dusk.jpg`. See `workshops-in-game.jpg`, `wayfinding-in-game.jpg` and `native/trails-review/review.json` for the native close-ups and route results.

| Visual review | Score / 5 | Observation |
| --- | ---: | --- |
| Composition and silhouette | 4 | The pump, dish, workshop arch, conveyor and ridge window are recognisable on approach. The original West Fans gate wall still screens much of the service yard until the player rounds it. |
| Scale | 4 | Doorways, chart rail, taps and sorting surfaces read at standing height. First-person movement cleared both survey-office doors. |
| Material detail | 3 | Painted steel, folded louvres, recovered ceramics and wood are distinct. Some narrow parts pick up disproportionately large wear patterns from the shared Ward surfaces. |
| Lighting and depth | 4 | The corrected chart can be read in shade and at dusk. Parts of the galley and berth interiors stay dark against the exterior at noon. |
| Density and environmental storytelling | 4 | The caravan's missing wheel, replacement spoke, core samples and sorted metals connect each site to a specific job. Longer inter-site stretches still contain broad expanses of open sand. |
| Temporal stability | 3 | The two repeated movement routes kept their measured walk distances. Median timing stayed close on the waystation route. Dusk at the gate had a 17.82 ms enabled p95 in the preceding stationary comparison. |
| Wayfinding and UI readability | 4 | Both physical sign faces and the named chart destinations read at player height. The existing radio and encounter messages occupy the top of some shots. |
| Character and animation | — | This is an environment pass. Existing actors appeared in the comparison views. |

## Mesa roost terrace

The terrace extends the existing Mesa roost with a ramp to a timber platform and a brass sighting table. The table feet are seated against the platform collider at placement and the engraved rose faces world north. The source preview is `mesa-terrace.jpg`. The reopened scene contains **53 kits in 74 placements** and 27 fixed review cameras. All 53 Blender collections across 11 source files re-exported with their expected mesh IDs, counts, bounds and material names. The combined instances have 367,151 near, 86,937 far and 42,232 collision triangles before culling.

The Linux player built from `598955726` passed the review with all 53 kits. The route used first-person movement from the apron, up the ramp to the instrument and back down. Player height rose from 1.098 m at the ramp foot to 2.912 m at the table. The return reached the apron at 1.059 m, within 3 mm of the starting apron height. At the table the cardinal letters and individual sight vanes are visible, and facing east gives an open view over the basin. After sunset the guardrails and surrounding hills read in silhouette and the table is difficult to see from the approach.

The same run captured 36 camera positions at noon and dusk, timed eight walked approaches, traversed both chart-room doors and walked around the two-sided trail standard. The six-view [outpost gallery](outer-berms-in-game.jpg), four-view [Mesa gallery](mesa-in-game.jpg), seven-second [first-person ascent](native/terrace-review/mesa-ascent.mp4) and [route measurements](native/terrace-review/review.json) come from this build. Comparison with the starting scene showed two existing records edited, for the Outer Berms parent and the outdoor light circuit. No existing scene records were removed.

On the two repeated moving approaches in this build, the mean of the two median frame times rose from 5.54 to 5.68 ms at the waystation and from 4.83 to 4.86 ms at West Fans when the art was enabled. West Fans' mean p95 rose from 9.56 to 11.26 ms. The [city-loop test](native/terrace-city/city-loop.json) also passed on this player, including four conversations, buying a flask, selling scrap and using the Lattice Jack.

The existing [Outer Berms expansion test](native/terrace-expanse/report.json) passed all eight checks on the same build. The route found the waystation, triggered the caravan and relay encounters, returned the player to the waystation after a knockdown and reached the fallen Tube pylon. The run recorded no player-log exceptions.

## Southern cache salt works · 24 November

The runoff below the fractured bypass and the nearby drying bed bring the district pass to 55 distinct kits across 76 placements. A seeded colour and normal bake gives the salt terraces polygonal cracks. Pale mineral grains in the trays match those in the deposit. The long-handled rake and the inclined wire sieve make the drying bed recognisable from the trail. Both source collections are editable in [SaltWorks.blend](../../../../art/berms_outposts_20261123/SaltWorks.blend).

The [first native review](native/saltworks-review/review.json) walked from the Southern cache perimeter onto the deposit and around to the drying bed. At standing height the three broad rims appeared as separate raised slabs. For the revision we sampled the saved high-detail ground mesh on a one-metre grid, fitted the floors and outer skirts to it, lowered the lips and broke up the chalk bands. The drying screen now faces the open approach. Both revised models re-exported from the saved Blender source with matching mesh names, triangle counts, bounds and material slots.

The revised native build, `batch-berms-saltshore`, passed the [first-person review](native/saltshore-review/review.json). At the same point on the rim the player's feet stood 0.118 m lower than in the first build. At the centre they stood 0.072 m lower. The player walked directly from the cache to the spillway, across the pool and around to the trays. The review covered 37 matched camera positions at noon and dusk, eight timed approach walks, the chart-room doors, both sides of the trail sign and the Mesa ascent and descent. The [four in-game salt works views](saltworks-in-game.jpg) show the result. At dusk the deposits are visible by their pale rims and the working surfaces of the sieve and trays are in shadow.

All eight [Outer Berms expansion checks](native/saltshore-expanse/report.json) passed on the revised salt works build, including waystation discovery, caravan and relay encounters, knockdown recovery and the Tube-pylon approach. The player log contained no exceptions.

## West Fans repair bay · 24 November

The west bay now holds a wind-sailer on two service cradles. The stepped foredeck, open cockpit, rolled gunwale, slatted seat, furled sail, supported outriggers and empty steering fork are separate editable parts. The detached runner on the nearby fixture has matching pivot eyes, a bent replacement shoe, bridge clamps and the removed pin. The craft is stationary scenery. A clamp-on inspection light takes its position and bearing from the first tie beam, aimed at the hull. Its frosted lens and wire guard face the work. The existing floor lamp still follows the night circuit.

The [57-asset native review](native/sailer-review/review.json) covered the walk from the landmark around the north end of the existing wall, past the fallen masonry, through the sandbag opening, alongside the cockpit and out to the fixture. In the first midday view the bright basin behind the arch made much of the hull read as a silhouette. That led to the addition of the inspection light. The saved scene then verified 58 kits in 79 placements. The three collections in [FansSailer.blend](../../../../art/berms_outposts_20261123/FansSailer.blend) reproduce the installed models' material slots, mesh names, bounds and triangle counts.

The [58-asset native review](native/worklight-review/review.json) passed all nine stops on the West Fans path, eight timed approaches and the previous site traversals. It captured 38 fixed views at 13:00 and 20:30. With the camera and time held constant, toggling only the inspection fixture raised median 8-bit luminance in the hull crop from 16 to 33 at noon and 12 to 26 at dusk. The crop spans 41.5–59.4% of frame width and 48.6–60.4% of height. It had no pixels at or above 245 in either lit capture. The warm light catches the bow, runner mounts and rolled sail. The rear locker stays in shade. See the [four player views](west-fans-sailer-in-game.jpg), [lamp comparison](west-fans-inspection-light.jpg) and [eight-second arrival on foot](native/worklight-review/west-fans-arrival.mp4).

A [separate real-input visit](native/fans-crates-final/review.json) walked from the outpost landmark to the sailer and runner jig, back through the yard opening, and up to the existing Warden arms crates. Pressing E opened the loot panel. It contained ten item stacks on this visit. Pressing T transferred items into the pack, including four scrap alloy, three nanite residue and a cracked optic lens. This checks the existing salvage interaction beside the new work area.

## Post relay parcel returns · 24 November

Parcel 17 pairs Nell’s handwritten letter with a mended cobalt-blue cup in an open carton. A cast cancellation press sits on the counter and a dispatch pannier hangs over a folding stand. The three kits comprise 93 editable parts. All three re-exported from the saved Blender scene with matching mesh names, triangle counts, bounds and material slots. The editor verified 61 distinct kits in 82 placements.

The [native first-person visit](native/post-visit/review.json) walked nine stops from the Post relay landmark to the letter, parcel and pannier, then back to the existing courier cache. Its original search prompt appeared. The counter lamp keeps the entire letter legible in both afternoon sun and dusk. The cup’s small brass repair is subtle at ordinary viewing distance. See the [four player views](post-returns-in-game.jpg).

The same build passed the [native city loop](native/post-city/city-loop.json), including four conversations, a flask purchase, a scrap sale and the Lattice transition.

## North dunes photographic survey · 24 November

The wreck now has a field photographer’s station. A folding bellows camera, a hooded changing chest with two arm sleeves, a line of three contact prints and a spare plate carrier stand beside the existing crawler. The photographs show the South Ridge rock window, the aquifer windpump and the Northgate wagon as they appear in the native game. Each has its own exposure number and location caption.

The four collections in [DunePhotography.blend](../../../../art/berms_outposts_20261123/DunePhotography.blend) contain 102 editable components. Re-exporting all four reproduced the original mesh names, material slots, bounds and triangle counts. The saved Unity scene passed the editor checks with 65 distinct kits across 86 placements. All 65 source collections have embedded Asset Browser thumbnails.

## Fallen Tube receiving shed · 24 November

Four reclaimed portal frames and sections of the curved outer jacket form an open-ended shed beside the freight capsule. Gaps in the skin expose copper bonds. The roller bed protrudes from the north portal. Inside, a two-wheel barrow stands opposite a partly opened slat crate marked AQUIFER 03. The crate’s broken-down cover exposes five pleated membrane filters. Both portals and the central aisle remain open.

The four collections in [TubeReceiving.blend](../../../../art/berms_outposts_20261123/TubeReceiving.blend) have 364 editable components. All four re-exported with matching geometry bounds, material slots, triangle counts and mesh names. Unity verified 69 distinct kits and 90 placements in the saved scene.

The [first-person receiving visit](native/tube-visit/review.json) passed sixteen stops. The player skirted the fallen pylon, entered beside the rollers, inspected the barrow and opened crate, exited through the far portal and walked back through the shed to the original Tube conduit salvage prompt. The [four native views](fallen-tube-receiving-in-game.jpg) show the shed’s lettering, the openings along the roof, the filter crate and the roller bed.

In the first [dune detail visit](native/dune-visit/review.json), the three photographs and their captions were better illuminated at dusk than at 13:00. The walk reached all four pieces. Its final approach targeted the crawler tread and stopped against it. The revised line faces 338° instead of 148°, turning the prints toward the afternoon light. The revised walk goes around the plate case and stops clear of the crawler tread. Unity reopened and verified the revised 69-kit scene.

The [revised first-person visit](native/dune-print-review/review.json) reached the photographer’s camp on foot, inspected the camera, dry-plate case, changing chest and both daylight and dusk prints, then returned past the crawler to the landmark. All three location captions are legible in the daylight view. At 13:00 the median 8-bit luminance of the central print crop rose from 29 to 164. Both captures use 42–57% of image width and 52–71% of height. See the [before and after](north-dunes-prints-comparison.jpg) and [four native photo-mode views](north-dunes-photography-in-game.jpg).

## South Ridge fossil beds · 24 November

Four bedding planes extend the walk through the stone arch. The frond bed carries two dark carbon impressions. A fan leaf continues across two displaced pieces of the same slab. A branching burrow trace sits on a separate exposure, and three staggered benches carry raised ripple marks. The baked shale atlas combines seeded stone inclusions, fine seams, flakes and the fossil impressions. Re-running the bake reproduced both source textures byte for byte.

The four collections in [SouthRidgeShore.blend](../../../../art/berms_outposts_20261123/SouthRidgeShore.blend) comprise 64 editable components. The four runtime meshes together have 41,408 near triangles, 12,420 distant triangles and 1,603 collision triangles. Separate collision simplification keeps the bedding detail in the visible surface. Re-exporting each collection from the saved Blender source reproduced its bounds, material slots, mesh identifiers and triangle counts. The saved Unity scene verified 73 distinct kits in 94 placements.

The [first native shore visit](native/shore-visit/review.json) passed through the arch and reached all four exposures. The approach to the ripple crest from its higher southern bedding edge stopped at the scarp. The [northern approach](native/shore-toe-baseline/review.json) passed all 19 walking stops, climbing 0.30 m from the northern edge to the crest, stepping off and returning through the arch.

In the first close views the matrix around the impressions was much smoother than the neighboring stone arch. The revised bake uses local flakes and joint detail from the existing CC0 Poly Haven Cliff Side scan. Fine mineral breaks interrupt the dark carbon traces. The backing rocks use the same Ward rock material as the arch and the upper shale courses remain distinct. The revisions bring the four collections to 31,040 near, 9,310 distant and 1,190 collision triangles. All four revised models reproduced their geometry measurements and materials on export from the saved source.

The [revised native shore review](native/shore-field-review/review.json) passed all 19 walking stops on the updated meshes. The player approached through the stone window, examined each fossil, crossed the ripple beds from the low northern edge and returned through the arch. The [four photo-mode views](south-ridge-shore-in-game.jpg) show the local rock grain crossing the fronds, the fan leaf across the open joint, and the silhouette of the ripple beds.

## Waystation field folio · 24 November

The map room has a flat-file cabinet with a bound folio, a two-piece shale specimen and a folding field loupe. The left page shows the actual South Ridge arch and directs the reader beneath it. The right page shows the fan leaf and its fracture. The folio draws on the North Dunes photographer’s plate and the same vein pattern used on the ridge. Rebaking the pages reproduced the installed texture byte for byte.

[WaystationFolio.blend](../../../../art/berms_outposts_20261123/WaystationFolio.blend) contains four collections, 121 editable pieces and 26 linked images. All four reproduced their mesh identifiers, bounds, material slots and triangle counts on export. The saved Unity scene verified 77 distinct Blender kits and 98 placements.

The [native first-person visit](native/folio-visit/review.json) reached all eleven waystation stops and eight South Ridge stops. The player entered the office from the front ramp, read the folio at 13:00 and 20:30, examined the specimen, revisited the original wall chart and used the rear exit. The second walk started at the South Ridge landmark and passed through the arch to find the split fan. The review used the landmark jump between the two walks. The [four native photographs](waystation-folio-in-game.jpg) show the cabinet, the legible pages at dusk, the tray and the matching fossil on site.

## Aquifer windpump and draw point · 24 November

The existing wheel now turns on its original shaft and drives a 0.48 m pump stroke. The three missing vanes remain. A rear crank carries the top eye of a forged connecting rod. Its lower eye shares the wrist pin on the crosshead that moves the pump stem. The crank, rod and slide each have moving near and distant meshes. Walkable collision stays with the fixed tower and wellhead. The original editable pump in [Washlands.blend](../../../../art/berms_outposts_20261123/Washlands.blend) reproduced all nine runtime mesh identifiers, material sets, bounds and triangle counts on export.

The [first native wind test](native/wind-drive/review.json) viewed the wheel from the approach with the time held at 13:00. Across a one-second interval, mean absolute 8-bit pixel change inside the disk was 39.72 while turning, 0.60 in Reduced Motion and 43.08 after resuming. The [native motion clip](windpump-in-motion.mp4) shows the changing silhouette from the trail and the rear crank from below. The walk reached six stops. One forward photograph was taken under the roof of the bore-core archive, so the follow-up walk uses the clear approach farther south.

The new [AquiferDraw.blend](../../../../art/berms_outposts_20261123/AquiferDraw.blend) contains 55 editable pieces across the header trough, delivery head and enamel pail. The long cast trough has two mineral waterlines and a rippled surface beneath the copper spout. A graduated 25-litre pail sits on the wooden runners beside it. All three collections reproduced their geometry measurements and material sets on export. Unity reopened and verified the saved scene with 80 distinct kits, 101 placements and 35 review cameras.

On the first 80-kit build, the [draw-point visit](native/working-aquifer/review.json) reached all fourteen stops from the derrick approach, around the rear crank and along the trough. The [native expansion regression](native/working-aquifer-expanse/report.json) passed all eight checks, including the waystation discovery and return, and recorded no player-log exceptions. The [district review](native/berms-eighty-review/review.json) captured 44 fixed views each at 13:00 and 20:30, walked the map room, terrace, salt beds and sailer yard, and timed eight approaches. Averaging two runs per condition, median frame time at the waystation was 5.42 ms with the art disabled and 5.71 ms enabled. At West Fans the corresponding values were 4.56 and 4.74 ms. These timings apply to these two routes on Dawn.

The [morning light check](native/aquifer-morning/review.json) confirmed that the front of the pail and the capacity plate sat in shade at both 08:00 and 13:00. The revised draw side puts the stand on the opposite rim and turns the pail to face the approach. The trough has a cast number plate on both sides.

The [revised draw-point walk](native/sunlit-header/review.json) passed all fourteen stops. From the pump approach the player could see the wheel turning. At the water point, the pail's capacity plate and its graduations are readable in the noon view. The number on the trough also reads at 08:00. The [four native photographs](aquifer-draw-in-game.jpg) show the approach, the rear crank, the morning water point and the pail at noon.

## South Ridge nesting colony · 24 November

Five hollow chambers follow the actual rock face above the fossil walk. Their ceiling positions were measured by ray casting the arch in Blender. A broken chamber on the ground shows the dry lining and pieces of the wall. A bird perches on the lowest nest and intermittently turns its head. A second bird circles over the arch, banking into the turns and alternating short wingbeats with longer glides.

[RidgeColony.blend](../../../../art/berms_outposts_20261123/RidgeColony.blend) contains the four editable collections. The birds share one original 1024 px feather atlas. Their head and wing pivots have both near and distant meshes. Neither bird adds collision to the path. The bird in flight clears the highest point on the arch by over a metre at the lowest point of its orbit, measured at the bird's pivot.

The [first native ridge visit](native/ridge-colony/review.json) reached all ten stops including the fallen nest, the frond bed and the return through the arch. In the close views the perched bird's tail lay inside the opening. A fork now projects from the lower lip, so both feet sit forward of the mouth. The revision also gives the flying bird a closed wing section and uses dry brown lining in the fallen shell. All four revised collections re-exported from the saved Blender source with matching mesh identifiers, bounds, material slots and triangle counts.

The [revised first-person walk](native/ridge-eave/review.json) passed eleven stops. The player watched the bird circle above the arch, saw it pass overhead from closer in, inspected the perch and fallen shell, walked through to the carbon fronds and returned. The [native photographs](south-ridge-colony-in-game.jpg) show the bird's profile, wing, tail and feet out in front of the chamber. The [flight clip](south-ridge-flight.mp4) combines the regular approach view and the closer pass.

## Relay Knoll test house and North Wash palms

The [13-stop relay walk](native/knoll-final/review.json) starts at the original encounter landmark. The player passed the transformer, walked up the ramp through the sliding door, examined the meters and cable heads, left through the side door and walked back in. On the [first visit](native/knoll-visit/review.json) the recorder was much brighter than the adjacent meters. Moving the lamp back and toward the centre of the bench brought both scales into the beam. The [revised native views](relay-test-house-in-game.jpg) show the bridge balance needle, the voltage reading and the recorder’s red trace at 20:30.

The [nine-stop wash walk](native/palms-walk/review.json) starts at the Warden waystation, passes the broken culvert and reaches the fruit, crowns and seedlings on the bank. The sawtooth roof of the relay house is visible past the culvert in the [native photographs](north-wash-palms-in-game.jpg). The editor reopened 91 distinct Blender assets in 112 placements. The [Linux expansion check](native/knoll-wash-expanse/report.json) passed all eight checks, including discovering the waystation, returning there after knockdown and checking the player log. The seven new collections in KnollTestHouse.blend and WashFans.blend each re-exported with the same mesh identifiers, material names, bounds and triangle counts.

## Reaper den dust line and split palm fruit

The conveyor's head now discharges into its original hopper beneath a rusted extraction hood. The overhead duct meets the tangential inlet of a six-metre cyclone. The four-legged frame is open around a wheeled fines skip, and the damaged exhaust elbow has a hollow end. The remodelled palm fruit has smooth skins and two halves lying open around grooved kernels.

The [native dust-line walk](native/den-from-the-yard/review.json) reached seventeen stops. The player walked behind the transfer hopper, around the cyclone, up to the skip and back across the yard to the original cargo strongbox. Opening it offered eight stacks on this run. The [native photographs](reaper-den-dust-line-in-game.jpg) show the complete line in afternoon light, the hopper opening and the collected fines. The [return to the palms](native/wash-fruit-visit/review.json) reached the two split fruit from the Warden waystation.

The saved scene reopened with 94 distinct Blender collections across 115 placements, 40 disabled review cameras and eight lights. The collection exports contain 501,955 near triangles, 115,515 far triangles and 66,658 collision triangles across unique assets. All three dust-line collections and all three revised palm collections re-exported with matching mesh names, bounds, triangle counts and materials. All 94 collections had embedded Blender Asset Browser previews and their editable source files resolved their linked textures.

The [wider view beneath the trees](native/wash-fruit-wide/review.json) includes both kernels and the fallen frond in one frame. The final [North Wash photographs](north-wash-palms-in-game.jpg) show the fruit at player height. The [94-kit Linux expansion regression](native/den-expanse/report.json) passed all eight checks and recorded no exceptions in the player log.

The [full 94-kit review](native/berms-ninety-four-review/review.json) captured all 40 outpost cameras and nine historical and city control views at 13:00 and 20:30 on Dawn. It walked the chart room, trail standards, mesa terrace, salt beds and West Fans sailer yard. The waystation approach covered 12.24–12.27 metres. Averaging the two median frame times per condition gave 5.48 ms with the outpost art disabled and 5.88 ms enabled. West Fans covered 7.72 metres, with corresponding frame times of 4.79 and 4.71 ms. The dedicated exterior review camera for Relay Knoll stood behind the old transformer. The first-person walk photographs show the building from the clear path.

## West Gate wind sleeve

The 95th Blender collection adds a wind indicator to the checkpoint intake. A spindle and four cloth sections let the hoop swivel and the tip bend in the wind. Both distance meshes share the rig. The editor reopened 116 placements, 41 disabled outpost cameras and eight lights. The new collection reproduced its shipping meshes from the Blender source. The [native Berms regression](native/gate-wind-expanse/report.json) passed eight of eight checks with the wind indicator installed.

The [nine-stop intake walk](native/gate-wind-intake/review.json) inspected the winch and the striped cloth from both sides. In a fixed crop of the gusting sleeve, the median proportion of pixels changing by more than 26 levels in any colour channel was 5.02%. It fell to 0.00% with Reduced Motion enabled and returned to 6.12% when resumed. The [checkpoint photographs](checkpoint-wind-in-game.jpg) show the hoop, stripes, two wind states and the winch. The reframed Relay Knoll camera on the west side of the transformer now shows the full facade, ramp, windows and open front door. The [exploration gallery](berms-exploration-in-game.jpg) shows the test bench, culvert, dust line and wind sleeve in the Linux player.

## Northgate mineral tram and the Fans camp galley

Northgate’s five new kits bring its original NG 12 tipping wagon into a working layout. The rails meet the weighbridge at the wagon’s gauge. The side ramp leads to a beam balance with two poises, set to 3.5 tonnes and 360 kilograms. Ticket 00417 at the serving window records the same 3,860 kg gross weight, a tare of 1,240 kg and a net ore load of 2,620 kg. A plinth outside holds three cast check weights. The [first Northgate walk](native/northgate-scales-walk/review.json) crossed the rails, entered the office and opened the original scrap heap with four stacks. All eight [Outer Berms expansion checks](native/northgate-scales-expanse/report.json) passed on the 100-kit build.

The first native visit showed daylight through the back faces of the hip roof and a dark ticket. The revised building has a timber soffit, hip rafters and a shaded reading lamp above the hatch. The tram, weighbridge and buffer stop also moved up together by 115 mm to expose the railheads through the drift.

Across the Berms, four additional kits extend the Fans camp’s existing mess. A lime-rendered oven has a hollow firebrick mouth and fuel stored beneath its hearth. A loading peel and an ash rake lean on the timber rest. The mill has an open feed eye and a flour bowl below its table lip. A cut seed loaf sits on the galley’s original chopping block. Its crust and crumb use an original baked texture.

The editor reopened **104 Blender kits in 125 placements**, with 43 disabled review cameras and nine lights. All 104 Blender collections had embedded previews and resolved their texture paths. The five Northgate kits and four bakehouse kits re-exported with matching Unity mesh names, materials, bounds and triangle counts. Across all unique kits, the two visual levels contain 530,172 and 121,692 triangles, with 75,044 collision triangles.

On the [104-kit Northgate return walk](native/northgate-lit-office/review.json), the player crossed the exposed railheads, entered and left the lined scale house, read the ticket at dusk and opened the existing scrap heap. It contained three stacks. The [weigh house photographs](northgate-weigh-house-in-game.jpg) show the yard and the reading light. The [20-stop galley walk](native/fans-bakehouse-yard/review.json) approached from outside the west wall and rounded the existing boulder between the mill and the serving counter. The [city loop](native/bakehouse-city/city-loop.json) and all eight [Berms expansion checks](native/fans-bakehouse-expanse/report.json) passed on that Linux build.

The first galley visit revealed a back-facing polygon at the end of the oven and a loaf in shade under the pressure shell. The revised oven has a visible refractory back. A fifth Blender kit for the galley adds an enamel serving lamp on a saddle bolted to the original shell. The editor checked its aim at the chopping block and reopened **105 kits, 126 placements, 43 review cameras and ten lights**. The five revised galley collections reproduced the shipping mesh names, bounds, triangle counts and materials on export from Blender.

On the [22-stop serving-line walk](native/galley-serving-light/review.json), the player came past the loading peel, looked into the oven, inspected the mill and flour bowl, rounded the boulder and saw the sliced loaf from the serving hatch at noon and 20:30. The original walls remain visible from the south approach. The [galley photographs](fans-bakehouse-in-game.jpg) show the oven, mill and chopping block. The [same-camera comparisons](outposts-in-the-landscape.jpg) show the Northgate and Fans camp approaches with the outpost art off and on. At the Fans camp viewpoint, a single three-second sample per condition measured a median frame time of 3.83 ms with the art disabled and 4.19 ms enabled.

The [105-kit Linux expansion regression](native/galley-serving-expanse/report.json) passed all eight checks, including the original waystation, encounters and recovery, and found no exceptions in the player log. The [two-site gallery](northgate-and-fans-in-game.jpg) pairs each outpost with a detail seen from the player’s route.

## Northgate wash pillar

A field card beside the weigh office sends the player 34 metres northwest to a pale gypsum seam. Its half-metre contours come from the shipping terrain triangles. The card sketches the forked crystals and marks a fallen vein block en route. The [25-stop first-person walk](native/pillar-field-walk/review.json) passed the block, entered the overhang, inspected the gypsum twins, looked back at the weigh office and walked out past the honeycomb shelf.

The first visit exposed a flat patch of terrain at the back of the alcove. The revised Blender model has a recessed, dipping bed, an eroded shelf against its base and fallen rock against the outside shoulder. All five collections re-exported from the editable file with matching mesh names, bounds, materials and triangle counts. The saved scene verified 110 distinct Blender kits, 131 placements, 44 disabled review cameras and ten lights.

The Fans galley lamp also moved forward on its bracket. In the [22-stop galley walk](native/pillar-galley-light/review.json) the light now reaches the crumb on both cut slices. The [first 110-kit Linux build](build/build-berms-pillar-field.result) passed [all eight Outer Berms expansion checks](native/pillar-expanse/report.json).

The [second 25-stop walk](native/pillar-inner-bed-walk/review.json) reached the seam after the rear bed was installed and photographed the route at 08:15 and 16:30. The [four in-game views](northgate-wash-pillar-in-game.jpg) include the contour card, the walk across the fan, the exposed mineral and the view back to the yard.

## South Wash flowers and Karaveen cargo

Three plant collections grow at six positions above the southern mineral pools. The wash trumpet has an open, five-lobed flower, two side buds and a separate folded pose in Blender. The game clock drives the fold in both visual levels. The other plants carry dry, split seed cases or form small rosettes. The daytime bud and folded-mesh displacements reproduced in a source round-trip. A prototype export had the daytime pose baked into its mesh. Measuring the open source before import now catches this error.

Five further Blender collections form the Karaveen unpacking area behind the goods carriage. The striped fly shelters a timber trestle, two handled water jars and four nested bowls. The pannier has alternating woven splints, two carrying bows and rush pads. Shards from a third jar carry the same fan band as the intact cargo. The revised weave and coils reduced the five-kit total from 101,310 to 70,974 near triangles, and from 16,436 to 3,188 collision triangles. All five assets reproduced their shipping mesh identifiers, bounds, materials and triangle counts when re-exported from the Blender file.

The Northgate map now has a hooded strip light and a small battery case. The [final 25-stop map and seam walk](native/pillar-map-and-seam/review.json) inspected the illuminated card, the newly exposed beds of rock across the back of the alcove, the gypsum twins and the view back to the weigh office. The [Northgate gallery](northgate-wash-pillar-in-game.jpg) uses this build. The previous [110-kit expansion regression](native/pillar-inner-bed-expanse/report.json) passed all eight checks.

The saved scene verified 118 distinct Blender kits across 142 placements, with 46 disabled outpost review cameras and 11 lights. The 118 editable collections had embedded Asset Browser previews and their linked textures resolved on Dawn. Across the unique exports the two visual levels contain 636,246 and 145,949 triangles, and the collision meshes contain 83,161.

The [118-kit Linux build](build/build-berms-caravan-slipware.result) ran the [12-stop flower walk](native/south-wash-open-flowers/review.json) from the southern cache around the screens and the bend. At a fixed player viewpoint the flower measured 28 pixels across at 13:00 and 135 pixels at 17:15 in a 480-pixel-wide image. The test isolated the petals by photographing the same paused frame with their renderer visible and hidden. It also recorded the intermediate fold, the open flower after dark, dawn, and its return to the daytime bud. The [South Wash gallery](south-wash-flowering-in-game.jpg) shows the two daylight poses, the seed capsules and the planting around the original drying screens.

The [23-stop caravan walk](native/karaveen-cargo-walk/review.json) went round the existing wreck and wagon, under the fly, to the unpacked jars, bowls, broken ware and pannier. It returned to the original **Spilled caravan crates** interaction and opened its six loot stacks. The [Karaveen cargo gallery](karaveen-slipware-in-game.jpg) shows the unpacking site and the matching slip decoration on the intact and broken pieces. The [city loop](native/cargo-city-loop/city-loop.json) also passed on the 118-kit player, including conversations, trading and the Lattice return.

All eight [Outer Berms expansion checks](native/ceramic-cargo-expanse/report.json) passed on the same Linux player. The [district review](native/berms-118-review/review.json) captured 55 cameras at 13:00 and 20:30, walked the chart room, trail markers, mesa terrace, salt beds and West Fans repair yard, and profiled eight approaches. The contact sheets show the 46 outpost views at [midday](district-118-midday.jpg) and [night](district-118-night.jpg). Averaging the two median frame times per condition on Dawn gave 5.48 ms with the art disabled and 5.76 ms enabled at the waystation. West Fans measured 4.59 ms disabled and 4.71 ms enabled.

The [three-site gallery](outer-berms-field-visits.jpg) combines the Northgate survey and outcrop, the South Wash flower and the Karaveen ware.

## West Fans sail loft, western fossil wash and North Dunes cut

West Fans now has a cart ramp and an open loft beside the original wind-sailer repair arch. The torn sail hangs by three lines. Inside, a sprung batten follows the chalk sail plan, three bolts sit on a stock rack, and the lit treadle holds a partly stitched repair. In the first player review the fabric flickered under the needle. The final mesh uses the existing two-sided fabric material on a single surface. The [35-stop first-person walk](native/west-fans-canvas-floor/review.json) climbed the ramp, inspected the repair by day and at 20:30, and returned to open the original Warden arms crates with seven stacks. See the [West Fans photographs](west-fans-sail-loft-in-game.jpg).

The [20-stop walk west from Relay Knoll](native/western-relay-fossil-wash/review.json) followed the exposed roots, broken trunk and radial wedges to a quartz-lined branch hollow and then rejoined the Warden road. The [fossil wash photographs](western-fossil-wash-in-game.jpg) show the specimens as seen from the player. In a short matched view from the road, the median frame time was 4.60 ms with the outpost art hidden and 5.96 ms with it visible. Both walks used the [129-kit Linux player](build/build-berms-fossil-wash.result).

The North Dunes cut extends the walk beyond the survey photographer’s camp. Its two eroded banks enclose a winding channel. A fallen bed marks one entrance, and a sandstone chockstone spans the passage overhead. The colour and normal textures combine original cross-bedding with scanned cliff grain already used in the district.

The final saved scene verified **133 distinct Blender kits, 157 placed instances, 52 disabled outpost review cameras and 12 lights**. All 133 collections have embedded previews and resolved texture links. The 15 new collections reproduced their Unity mesh names, triangle counts, bounds and material assignments on a fresh export from their editable files. Relative to the 118-kit scene, Unity added 48 serialized records and updated the existing outpost root transform’s child list. It retained every original record.

The first named [Linux development build](build/build-berms-outposts-20261124.result) is in `unity/AthenHill/Builds/batch-berms-outposts-20261124`. On that version, [all eight expansion checks](native/final-berms-expansion/report.json) passed. The [release gallery](berms-outposts-release-in-game.jpg) shows the North Dunes entrance, West Fans sail loft and the western fossil wash.

The first North Dunes walk reached the chockstone, then met the original invisible playable boundary near the far mouth. The four related placements moved 4.4 metres east and 21.8 metres south. Both review cameras moved with them. The editor now samples player clearance against the existing boundary every half metre from before the first mouth to beyond the far exit.

The [revised Linux player](build/build-berms-outposts-20261124-r2.result) is in `unity/AthenHill/Builds/batch-berms-outposts-20261124-r2`. A [26-stop first-person walk](native/accessible-north-cut/review.json) began at the photographer’s camp, passed beneath the chockstone and emerged on open ground beyond the far mouth. The player looked back down the channel from the exit. All [eight Outer Berms expansion checks](native/release-berms-expansion/report.json) passed on this version.

The [native city loop](native/release-berms-city/city-loop.json) also passed on the revised player, covering 46 movement legs, five stops, dialogue, trading and the Lattice transition.
