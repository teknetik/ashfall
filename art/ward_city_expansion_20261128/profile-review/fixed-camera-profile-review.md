All 34 new fixed-camera samples have complete valid raw timing evidence, zero frames over 50/100 ms, and a worst frame of 37.865464 ms. The combined case finished 18:15:04 on 28 November 2026 with 1399/1399 functional assertions, native rc0 and health rc0, no nested failures. These are candidate-only stationary views, not proof of moving pacing or incremental city cost.

[Exact fixed-view JSON](./fixed-camera-profile-review.json) retains source/condition/definition IDs, raw-file hashes, all four original rows over 33.333 ms, full counter observations and worst-view rankings. [Immutable review013](./formal-profile-review-snapshot-013.json) contains the complete 70-sample evidence. No rows were excluded or pooled.

| Camera / hour | Frames | Actual seconds | Mean FPS | p50 / p95 / p99 ms | Max ms | >33.333 / >50 / >100 |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| cam_frt_arrival-1300 | 1120 | 7.150515 | 156.632076 | 5.373831 / 16.995890 / 19.298560 | 28.359240 | 0 / 0 / 0 |
| cam_frt_stores-1300 | 433 | 7.141506 | 60.631469 | 15.617638 / 20.687124 / 24.921790 | 27.337550 | 0 / 0 / 0 |
| cam_frt_dispatch-1300 | 1198 | 7.148347 | 167.591187 | 4.904549 / 16.294990 / 19.984396 | 37.865464 | 1 / 0 / 0 |
| cam_frt_gantry-1300 | 747 | 7.157295 | 104.369038 | 8.309162 / 18.157631 / 22.446599 | 34.424525 | 1 / 0 / 0 |
| cam_frt_overview-1300 | 354 | 7.141547 | 49.569095 | 19.946974 / 24.901780 / 28.269721 | 34.657817 | 2 / 0 / 0 |
| cam_wrk_road-1300 | 918 | 7.150471 | 128.383153 | 7.061217 / 18.337444 / 23.039350 | 27.368296 | 0 / 0 / 0 |
| cam_wrk_shop-1300 | 1233 | 7.150272 | 172.441001 | 4.783340 / 16.497223 / 18.779853 | 26.687777 | 0 / 0 / 0 |
| cam_wrk_repair-1300 | 1349 | 7.149095 | 188.695211 | 4.477324 / 16.066156 / 16.952878 | 21.866512 | 0 / 0 / 0 |
| cam_wrk_courts-1300 | 397 | 7.155371 | 55.482798 | 17.798150 / 22.137584 / 25.584474 | 28.178975 | 0 / 0 / 0 |
| cam_wrk_overview-1300 | 435 | 7.155077 | 60.795994 | 16.447363 / 21.491185 / 25.054012 | 26.638662 | 0 / 0 / 0 |
| cam_grw_core-1300 | 982 | 7.146903 | 137.402181 | 6.613726 / 17.358120 / 19.564407 | 26.367383 | 0 / 0 / 0 |
| cam_grw_street-1300 | 473 | 7.153812 | 66.118596 | 14.204273 / 20.065880 / 23.642376 | 28.037090 | 0 / 0 / 0 |
| cam_grw_beds-1300 | 1361 | 7.162983 | 190.004648 | 4.406661 / 16.245990 / 17.073242 | 23.225660 | 0 / 0 / 0 |
| cam_grw_channels-1300 | 1063 | 7.152047 | 148.628771 | 5.683496 / 17.438492 / 17.992863 | 21.744344 | 0 / 0 / 0 |
| cam_grw_nursery-1300 | 471 | 7.140761 | 65.959356 | 14.212946 / 20.131448 / 23.133020 | 24.981499 | 0 / 0 / 0 |
| cam_grw_packing-1300 | 1222 | 7.152508 | 170.849171 | 4.867269 / 16.808297 / 19.263392 | 24.514930 | 0 / 0 / 0 |
| cam_grw_overview-1300 | 375 | 7.144758 | 52.486036 | 19.038966 / 22.567779 / 25.297293 | 33.065326 | 0 / 0 / 0 |
| cam_frt_arrival-2030 | 779 | 7.160304 | 108.794264 | 8.845195 / 18.967984 / 21.147499 | 27.309544 | 0 / 0 / 0 |
| cam_frt_stores-2030 | 390 | 7.141738 | 54.608557 | 17.276552 / 23.844360 / 27.118934 | 28.648560 | 0 / 0 / 0 |
| cam_frt_dispatch-2030 | 1213 | 7.138108 | 169.932986 | 4.920033 / 16.871337 / 18.195367 | 24.324830 | 0 / 0 / 0 |
| cam_frt_gantry-2030 | 627 | 7.151689 | 87.671594 | 10.255563 / 18.966135 / 21.575306 | 25.070911 | 0 / 0 / 0 |
| cam_frt_overview-2030 | 351 | 7.157405 | 49.040120 | 20.195317 / 24.307780 / 28.677316 | 29.476644 | 0 / 0 / 0 |
| cam_wrk_road-2030 | 916 | 7.162337 | 127.891212 | 7.237124 / 17.605236 / 20.505378 | 32.250043 | 0 / 0 / 0 |
| cam_wrk_shop-2030 | 1280 | 7.150532 | 179.007668 | 4.670869 / 16.308177 / 18.365547 | 32.497216 | 0 / 0 / 0 |
| cam_wrk_repair-2030 | 1304 | 7.148543 | 182.414783 | 4.614746 / 16.286770 / 17.512402 | 22.229662 | 0 / 0 / 0 |
| cam_wrk_courts-2030 | 398 | 7.147675 | 55.682440 | 17.790023 / 22.127160 / 25.452118 | 26.628848 | 0 / 0 / 0 |
| cam_wrk_overview-2030 | 444 | 7.157230 | 62.035176 | 16.194338 / 19.765079 / 24.273172 | 25.446286 | 0 / 0 / 0 |
| cam_grw_core-2030 | 686 | 7.139780 | 96.081398 | 10.201183 / 18.753140 / 21.451397 | 24.992269 | 0 / 0 / 0 |
| cam_grw_street-2030 | 445 | 7.145174 | 62.279798 | 15.084637 / 20.732887 / 24.868893 | 26.905442 | 0 / 0 / 0 |
| cam_grw_beds-2030 | 1183 | 7.150298 | 165.447657 | 5.063414 / 16.703550 / 18.614221 | 24.789547 | 0 / 0 / 0 |
| cam_grw_channels-2030 | 886 | 7.152126 | 123.879252 | 6.840115 / 18.266901 / 21.170387 | 24.856215 | 0 / 0 / 0 |
| cam_grw_nursery-2030 | 445 | 7.160567 | 62.145917 | 15.333170 / 22.088103 / 25.570791 | 26.336076 | 0 / 0 / 0 |
| cam_grw_packing-2030 | 954 | 7.154400 | 133.344520 | 6.302161 / 17.750150 / 20.834949 | 28.020004 | 0 / 0 / 0 |
| cam_grw_overview-2030 | 344 | 7.146126 | 48.137972 | 20.532561 / 25.557100 / 29.568260 | 30.254330 | 0 / 0 / 0 |

Slowest mean: Growers overview night 48.137972 FPS (p50/95/99=20.532561/25.557100/29.568260ms). Next are Freight overview night 49.040120 FPS and day 49.569095 FPS; Growers overview day 52.486036 FPS. Largest individual frame: Freight dispatch day 37.865464 ms. Worst p95/p99 is Growers overview night 25.557100/29.568260 ms. These separate distributions are not pooled or before/after comparisons.

The case has 1,069 approximately 1 Hz whole-case pressure observations, peak **9,115,176,960 bytes**, observed high/max/OOM/kill 0, spanning 17:57:14–18:15:03 UTC. They include real approach walks and all fixed views, not one view's isolated residency/pressure. Final-observation limits remain; no synchronized hitch/cause inference. All 34 GPU/render timing streams are unavailable/nonpositive.

The unchanged source performs six real zone/hour approaches (454 saved approach checkpoint legs), selects 17 exact new cameras at 13/20.5, settles 3 s and requests 7 s fixed recording per camera. No screenshots/video/periodic texture scans or route-check assertions occur inside those recording sleeps. Actual summed frame durations above remain distinct from the nominal 7 s request. Approach assertions establish their own functional scope; stationary frame samples do not establish every district traversal.

Earlier candidate-b city hitches, dense moving-route tails, Works-edge/Freight/Growers-night pressure and prior failures/crash remain retained. No runtime/source/caps/quality changes, engine/native/GPU jobs or package promotion occurred during review. Vehicle use is separately coordinated after mainqueue release; inherited c/final84 before promotion, sparse follow-up and installed stages remain separate.
