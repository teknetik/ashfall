# Road Hauler 02 — editable parts and controls

Current R2source and derivative passed fresh mechanics, shared steering-centre, roundtrip and packed-source reopen checks. R1reports/renders remain frozen under `review/mechanical-r1/`; original core source is in `source/versions/mechanical-r1/`. Native integration is a candidate undergoing driver/route validation.

Source: `road-hauler-r2.blend`, scene `RH_SOURCE`, collection `Road Hauler 02`, root `RH_ROOT`. Metres, Z up, nose−X, driver left−Y. Portable file `export/road-hauler-r2.glb` uses glTF+Y up; normalize actual forward to Unity+Z at integration.

Measured source: 1554 mesh parts, 182,345 triangles. Full bounds include tow fittings and mirrors:9.3182×3.1700×3.4785m. Body width is approximately2.65m; do not confuse body and mirror envelopes.

The source keeps individual panels, fasteners, tyre blocks, assemblies and sockets. The derivative batches fixed meshes per actual parent and splits glazing, retaining moving nodes and stable source_node_id extras. Do not animate the mechanism demonstration during driving; physics and service code must own those transforms.

## Controls

| Root property | Range | Meaning |
| --- | --- | --- |
| `cab_tilt` | 0.0…1.0 | Stationary service; doors closed; front exclusion zone |
| `door_left` | 0.0…1.0 | Bounded source mechanism |
| `door_right` | 0.0…1.0 | Bounded source mechanism |
| `tailgate` | 0.0…1.0 | Bounded source mechanism |
| `service_left` | 0.0…1.0 | Bounded source mechanism |
| `service_right` | 0.0…1.0 | Bounded source mechanism |
| `power_out` | 0.0…1.0 | Lateral extraction in inter-axle bay; service panel open |
| `tank_lift` | 0.0…1.0 | External workshop lift; load straps released |
| `brake` | 0.0…1.0 | Bounded source mechanism |
| `throttle` | 0.0…1.0 | Bounded source mechanism |
| `steering` | -1.0…1.0 | Central front steer ±30 degrees; tandem reference at X2.625 |
| `spin_FL` | 0.0…1.0 | Bounded source mechanism |
| `travel_FL` | -0.09…0.09 | Metres, independently at each corner; fixed diff and articulated halfshaft |
| `spin_FR` | 0.0…1.0 | Bounded source mechanism |
| `travel_FR` | -0.09…0.09 | Metres, independently at each corner; fixed diff and articulated halfshaft |
| `spin_ML` | 0.0…1.0 | Bounded source mechanism |
| `travel_ML` | -0.09…0.09 | Metres, independently at each corner; fixed diff and articulated halfshaft |
| `spin_MR` | 0.0…1.0 | Bounded source mechanism |
| `travel_MR` | -0.09…0.09 | Metres, independently at each corner; fixed diff and articulated halfshaft |
| `spin_RL` | 0.0…1.0 | Bounded source mechanism |
| `travel_RL` | -0.09…0.09 | Metres, independently at each corner; fixed diff and articulated halfshaft |
| `spin_RR` | 0.0…1.0 | Bounded source mechanism |
| `travel_RR` | -0.09…0.09 | Metres, independently at each corner; fixed diff and articulated halfshaft |

No source action is linked, so frame changes do not overwrite manually set controls. Source controls passed a fresh saved-file reopen. Construction explicitly refreshes new drivers before saving; a user does not need a manual refresh on reopen.

## Assemblies

| Component ID | Source origin in metres | Service interface |
| --- | --- | --- |
| `root` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `chassis` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `power_cassette` | -0.450, 0.000, 1.460 | -Y driver left |
| `axle_F` | -2.650, 0.000, 0.680 | Fixed or suspension assembly |
| `suspension_FL` | -2.650, -0.840, 0.680 | Fixed or suspension assembly |
| `damper_body_FL` | -2.650, -0.770, 1.290 | Fixed or suspension assembly |
| `damper_rod_FL` | -2.650, -0.980, 0.720 | Fixed or suspension assembly |
| `coil_FL` | -2.650, -0.980, 0.760 | Fixed or suspension assembly |
| `steer_FL` | -2.650, -1.080, 0.680 | Fixed or suspension assembly |
| `wheel_FL` | -2.650, -1.080, 0.680 | Y |
| `suspension_FR` | -2.650, 0.840, 0.680 | Fixed or suspension assembly |
| `damper_body_FR` | -2.650, 0.770, 1.290 | Fixed or suspension assembly |
| `damper_rod_FR` | -2.650, 0.980, 0.720 | Fixed or suspension assembly |
| `coil_FR` | -2.650, 0.980, 0.760 | Fixed or suspension assembly |
| `steer_FR` | -2.650, 1.080, 0.680 | Fixed or suspension assembly |
| `wheel_FR` | -2.650, 1.080, 0.680 | Y |
| `axle_M` | 1.900, 0.000, 0.680 | Fixed or suspension assembly |
| `suspension_ML` | 1.900, -0.840, 0.680 | Fixed or suspension assembly |
| `damper_body_ML` | 1.900, -0.770, 1.290 | Fixed or suspension assembly |
| `damper_rod_ML` | 1.900, -0.980, 0.720 | Fixed or suspension assembly |
| `coil_ML` | 1.900, -0.980, 0.760 | Fixed or suspension assembly |
| `steer_ML` | 1.900, -1.080, 0.680 | Fixed or suspension assembly |
| `wheel_ML` | 1.900, -1.080, 0.680 | Y |
| `suspension_MR` | 1.900, 0.840, 0.680 | Fixed or suspension assembly |
| `damper_body_MR` | 1.900, 0.770, 1.290 | Fixed or suspension assembly |
| `damper_rod_MR` | 1.900, 0.980, 0.720 | Fixed or suspension assembly |
| `coil_MR` | 1.900, 0.980, 0.760 | Fixed or suspension assembly |
| `steer_MR` | 1.900, 1.080, 0.680 | Fixed or suspension assembly |
| `wheel_MR` | 1.900, 1.080, 0.680 | Y |
| `axle_R` | 3.350, 0.000, 0.680 | Fixed or suspension assembly |
| `suspension_RL` | 3.350, -0.840, 0.680 | Fixed or suspension assembly |
| `damper_body_RL` | 3.350, -0.770, 1.290 | Fixed or suspension assembly |
| `damper_rod_RL` | 3.350, -0.980, 0.720 | Fixed or suspension assembly |
| `coil_RL` | 3.350, -0.980, 0.760 | Fixed or suspension assembly |
| `steer_RL` | 3.350, -1.080, 0.680 | Fixed or suspension assembly |
| `wheel_RL` | 3.350, -1.080, 0.680 | Y |
| `suspension_RR` | 3.350, 0.840, 0.680 | Fixed or suspension assembly |
| `damper_body_RR` | 3.350, 0.770, 1.290 | Fixed or suspension assembly |
| `damper_rod_RR` | 3.350, 0.980, 0.720 | Fixed or suspension assembly |
| `coil_RR` | 3.350, 0.980, 0.760 | Fixed or suspension assembly |
| `steer_RR` | 3.350, 1.080, 0.680 | Fixed or suspension assembly |
| `wheel_RR` | 3.350, 1.080, 0.680 | Y |
| `driveline` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `front_fenders` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `rear_fenders_M` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `rear_fenders_R` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `cab_tilt` | -4.030, 0.000, 1.460 | Y |
| `door_L` | -3.260, -1.220, 1.620 | Z |
| `door_R` | -3.260, 1.220, 1.620 | Z |
| `steering_wheel` | -2.820, -0.580, 2.410 | Fixed or suspension assembly |
| `brake` | -3.100, -0.700, 1.570 | Fixed or suspension assembly |
| `throttle` | -3.100, -0.440, 1.570 | Fixed or suspension assembly |
| `cab_mounts` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `power_core` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `service_panel_L` | 0.260, -1.170, 2.630 | outwards |
| `service_panel_R` | 0.260, 1.170, 2.630 | outwards |
| `cargo_deck` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `case_0` | 1.130, -0.550, 1.720 | +Z |
| `case_1` | 1.130, 0.550, 1.720 | +Z |
| `case_2` | 2.250, -0.520, 1.720 | +Z |
| `case_3` | 2.250, 0.520, 1.720 | +Z |
| `tied_load` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `tank_pallet` | 3.570, 0.000, 1.720 | +Z |
| `deck_sockets` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |
| `tailgate` | 4.350, 0.000, 1.750 | Y |
| `rear_lights` | 0.000, 0.000, 0.000 | Fixed or suspension assembly |

## Verified scope

Current source checks: 23 responsive controls, 154 valid drivers, 42 wheel poses, 18 telescoping-damper engagement checks, 72 rigid-link length checks and 88 service poses; all pass the declared discrete scope. Earlier failed packaging remains under review/rejected-r1-packaging.

Portable roundtrip: 208 nodes/93 meshes/191,972 triangles; 1092 selected pose comparisons. Bounds/translation/rotation errors0; maximum scale error6.19e-07. The initial defaultCube/multi-scene export and ambiguous-name failure remain retained. GLB length/scene/node validation confirms only the hauler scene.

These are discrete geometric checks, not load/stress or continuous-collision certification. Intended mating/hinge contacts and constraint supports are excluded as listed in the checker. Native physics, all-route support, actual hero hand/boot fitting, save/service/modal behaviour, performance and final art acceptance are still pending. Tank lift assumes an external workshop lift. Original workers/voices and the first Mule mission remain untouched.
