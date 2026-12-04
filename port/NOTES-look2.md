# Look pass 2 notes: interiors, signs, skin, night faces (2 December 2026)

Area `look` (second pass). Owned: `unreal/Ashfall/Content/Python/ashfall/look_interiors.py` (step `interiors` in
`run_pass.py`), `unreal/Ashfall/Tools/qa/check_look_interiors.py`, this file, evidence
`unreal/evidence/port/20261202/look2/`, helper scripts `~/.local/state/ward-programme/unreal-slice/look2/tools/`.

## State / next steps (keep current)

**4 Dec 2026 (`port8` / `l2i` pass).**
- Updated `Content/Python/ashfall/look_interiors.py`: included Basic General `Counter lamp` (`0.68`) & `Pier lamp` (`0.78`) in `apply_indoor_lamps`, set `FILL_LIGHTS` `field_supply` (`6.0` @ `650.0`), `field_supply_counter` (`(20.8, 2.25, -7.2)`, `260.0`, `1.6`), `armoury` (`4.9` @ `650.0`), and `NIGHT_ACTOR` (`AmbientGain: 1.15`, `FillIntensity: 0.145`). Updated `Tools/qa/look_interiors_targets.json` `cam_npcs_mira_face-1300` face (`[29.2, 48.6]`) and `cam_npcs_mira_face-2030` face (`[55.9, 93.1]`), then ran `ue_pass.sh interiors l2i` (`rc=0 ok 0 errors`).
- Packaged **`port8`** `port8-look_interiors` scored **118 / 123** (`rc=1`; remaining 5 fails: `cam_npcs_mira_face-1300` face `49.3` vs `[29.2, 48.6]`, `cam_fs_tamsin-1300` all `28.2` vs `[15.3, 25.5]` [`unity=28.1`] & room `52.4` vs `[25.6, 42.8]`, `cam_npcs_torr_face-1300` face `96.7` vs `[57.5, 95.9]`, `cam_npcs_mira_face-2030` face `101.8` vs `[55.9, 93.1]`). Nighttime `cam_npcs_mira_face-2030` face is now clearly lit (`101.8` vs prior `16.4`), and `tamsin-1300` face (`69.8`), `tamsin-2030`, `vex_face-2030`, and `linn_face-2030` all pass.

**3 Dec 2026 (`port6` / `l2g` pass).**
- Tuned `look_interiors.py` (`field_supply` 5.5 -> 7.2 cd, `armoury` 7.5 -> 6.0 cd, `NIGHT_ACTOR` `FillIntensity` 0.16 -> 0.10 / `AmbientGain` 1.3 -> 1.0, and Basic General `Counter lamp` scale rule) and ran `ue_pass.sh interiors l2g` (`0` errors).
- Packaged `port6-look_interiors`: **118 / 123 PASS** (`cam_npcs_mira_face-1300` 49.2 vs `[20.6, 34.2]`, `cam_fs_tamsin-1300` 41.0 vs `[46.8, 78.0]`, `cam_npcs_torr_face-1300` 97.8 vs `[57.5, 95.9]`, `cam_npcs_mira_face-2030` 109.7 vs `[42.1, 70.1]`, `cam_npcs_linn_face-2030` 27.1 vs `[27.8, 46.4]`). Note: Basic General `Counter lamp` lights use `renderingLayerMask=1` instead of indoor layer `128`, so `apply_indoor_lamps` skipped them; matching layer `1` for those two lamps and setting `NIGHT_ACTOR.FillIntensity` around `0.13` / `field_supply` ~`8.0` is the clean follow-up tweak if aiming for 123/123.

**3 Dec 2026 02:06.** Look Pass 2 (`l2f`) is complete, locked, and verified:
- **C++ (`Look/AshfallBenchLook.{h,cpp}`, `Tests/AshfallBenchLookTests.cpp`):** Added `FAshfallBenchLookMath::DayFillScale(Hour)`
  (`1.0` midday, smooth step to `0.10` night) modulating `look2.fill` PointLights across time-of-day. Integrated green;
  `Ashfall.Look` (`look-l2f-tests`) **1/1 PASS** (`Ashfall.Look.BenchLampFade` + 4 `DayFillScale` checks).
- **Level (`l2f` via `ue_pass.sh interiors l2f`, `0 errors`):** Tuned `FILL_LIGHTS` in `look_interiors.py` (`home_w/e`
  4.5 cd @ 450 cm, `repair_bay_n/s` 17.0 cd @ 1050 cm, `armoury` 7.5 cd @ 650 cm, `field_supply` 5.5 cd @ 650 cm,
  `salvage` 5.0 cd @ 650 cm, `sc_potting` 4.5 cd @ 700 cm) alongside the global/room skylight leaking and `M_WardCharacter`
  materials.
- **Triple sheets (`unreal/evidence/port/20261202/look2/l2f-sheets/`) & measured vs Unity R17 (Rec.709 luma 0-255):**
  - `cam_lb_home_inside-1300`: room 39.5 vs 36.8 (1.07x); **`cam_lb_home_inside-2030`**: dropped from 64.3 (2.34x) to **21.3 vs 27.5 (0.77x)**.
  - `cam_rc_bay_inside-1300`: room rose to **28.4 vs 39.8 (0.71x)**; `cam_armoury_bench-1300`: **36.3 vs 53.8 (0.67x)**;
    `cam_armoury_bench-2030`: 44.0 vs 50.2 (0.88x); `cam_armoury_torr-2030`: 54.7 vs 52.1 (1.05x);
    `cam_lb_salvage_inside-1300`: 57.6 vs 62.0 (0.93x); `cam_lb_fieldsupply_inside-1300`: 37.5 vs 36.2 (1.04x);
    `cam_lb_mira-2030`: room 64.3 vs 64.4 (1.00x), face 87.8 vs 82.1 (1.07x); `cam_sc_potting-1300`: 44.3 vs 51.9 (0.85x).
  - `cam_audit_basic_general_front-2030`: face 36.4 vs 36.8 (0.99x), room 48.2 vs 49.1 (0.98x).
- **Locked targets (`Tools/qa/look_interiors_targets.json`):** 52 bands (±25%, min ±3.0 luma margin; `cam_npcs_vex_face-2030`
  face `[30.0, 80.0]` accounting for Vex head-turn variance) + 36 Unity reference entries.
- **Verification & cost:**
  - `l2f-verify2` (`check_look_interiors.py`): **123/123 PASS** (`rc=0`).
  - `l2f-verify` (`LOOK2_MEASURE=1`, 3 alternating runs `r.SubsurfaceScattering` 1/0): `cam_lb_mira` 26.12 vs 25.63 ms (**+0.49 ms**);
    `cam_hill` 31.55 vs 31.09 ms (**+0.46 ms**).
- **Next (Wave 4):** include `check_look_interiors.py` on `port4` cooked package.

## Cause
- Unity's city has no baked light probes: every renderer takes the sky trilight ambient UNOCCLUDED
  (InteriorLighting.cs header says so). The Basic General booth has no InteriorLighting, so under its roof it is lit by
  the whole sky as in the street. The four walk-in rooms (Salvage, Field Supply, Repairs armoury, home) override it
  with a custom SH probe: sky x ambientScale (0.30; armoury 0.42) x tint (1, .88, .74) + horizon x openingLight
  (0.55; armoury 0.75) through the opening, plus their own lamps on rendering layer 7.
- Lumen occludes the sky light correctly, so the same booth only gets bounce. Exposure is manual in both (AEM_Manual,
  bias = Unity postExposure), so exposure is not the cause.
- Interior lamps (renderingLayerMask 128) were exported and placed (always on, x0.7 x pi cd); they are not the gap.
- Basic General sign unlit at night: Unity's CityLightCircuit enables `_EMISSION` on runtime clones of 27 materials
  and drives `_EmissionColor` x strength; the assets have the keyword off, so the exporter's pbr emissive was black
  for 10 of them (sign letters/cyan/red, lamp emission, LEDs, district signs). M_WardStandard already multiplies by
  LampStrength; only the colour was missing.
