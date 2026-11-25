# Montage order

`montage.wav` (48 kHz, 16 bit, stereo) plays every clip once at its authored level, 0.6 s apart, with 1.2 s between the three systems. The two loops play twice back to back, so the seam can be heard. Nothing in it has been normalised: it is how loud the clips are relative to each other.

| # | Starts at | Clip | System | Length (s) | Peak (dBFS) | Loudest 50 ms (A) |
|---|---|---|---|---|---|---|
| 1 |   0.30 s | lattice_notice | lattice | 0.25 | -20.35 | -24.5 |
| 2 |   1.15 s | lattice_warning | lattice | 0.35 | -16.85 | -21.5 |
| 3 |   2.10 s | lattice_critical | lattice | 0.5 | -10.94 | -17.5 |
| 4 |   3.20 s | lattice_scan_start | lattice | 0.2 | -23.66 | -29.5 |
| 5 |   4.00 s | lattice_scan_lock | lattice | 0.3 | -22.06 | -26.5 |
| 6 |   4.90 s | lattice_scan_lost | lattice | 0.15 | -24.95 | -30.5 |
| 7 |   5.65 s | lattice_objective | lattice | 0.5 | -18.58 | -22.5 |
| 8 |   6.75 s | lattice_waypoint | lattice | 0.4 | -21.15 | -24.5 |
| 9 |   7.75 s | lattice_level_up | lattice | 1.2 | -11.28 | -20.5 |
| 10 |   9.55 s | lattice_sync | lattice | 1.5 | -12.02 | -22.5 |
| 11 |  11.65 s | lattice_combat_in | lattice | 0.2 | -21.71 | -28.5 |
| 12 |  12.45 s | lattice_combat_out | lattice | 0.3 | -22.92 | -29.5 |
| 13 |  13.35 s | lattice_low_vital (x2, loop) | lattice | 1.0 | -17.52 | -32.5 |
| 14 |  16.55 s | anchor_raise | anchor | 0.35 | -9.72 | -28.5 |
| 15 |  17.50 s | anchor_project_on | anchor | 0.55 | -16.45 | -24.5 |
| 16 |  18.65 s | anchor_project_off | anchor | 0.3 | -16.1 | -27.5 |
| 17 |  19.55 s | anchor_lower | anchor | 0.25 | -11.99 | -30.5 |
| 18 |  20.40 s | anchor_hum_loop (x2, loop) | anchor | 4.0 | -32.9 | -47.0 |
| 19 |  29.00 s | anchor_app | anchor | 0.2 | -18.56 | -29.5 |
| 20 |  29.80 s | anchor_hover | anchor | 0.04 | -25.67 | -45.0 |
| 21 |  30.44 s | anchor_hover_b | anchor | 0.04 | -25.22 | -45.0 |
| 22 |  31.08 s | anchor_hover_c | anchor | 0.04 | -24.0 | -45.0 |
| 23 |  31.72 s | anchor_hover_d | anchor | 0.04 | -25.05 | -45.0 |
| 24 |  32.36 s | anchor_select | anchor | 0.12 | -18.47 | -29.5 |
| 25 |  33.08 s | anchor_back | anchor | 0.12 | -17.25 | -31.5 |
| 26 |  33.80 s | anchor_error | anchor | 0.2 | -9.08 | -27.5 |
| 27 |  34.60 s | anchor_equip | anchor | 0.4 | -9.7 | -24.5 |
| 28 |  35.60 s | anchor_unequip | anchor | 0.3 | -9.61 | -27.5 |
| 29 |  36.50 s | anchor_drop | anchor | 0.25 | -10.44 | -27.5 |
| 30 |  37.35 s | anchor_drag_start | anchor | 0.08 | -23.47 | -33.5 |
| 31 |  38.03 s | anchor_drag_end | anchor | 0.1 | -18.49 | -33.5 |
| 32 |  38.73 s | anchor_inspect | anchor | 0.6 | -15.0 | -25.5 |
| 33 |  39.93 s | anchor_rotate_tick | anchor | 0.03 | -24.17 | -47.5 |
| 34 |  40.56 s | anchor_rotate_tick_b | anchor | 0.03 | -26.82 | -47.5 |
| 35 |  41.19 s | anchor_rotate_tick_c | anchor | 0.03 | -24.59 | -47.5 |
| 36 |  41.82 s | anchor_rotate_tick_d | anchor | 0.03 | -24.74 | -47.5 |
| 37 |  42.45 s | anchor_install | anchor | 0.5 | -13.9 | -24.5 |
| 38 |  44.15 s | system_open | system | 0.15 | -22.45 | -28.5 |
| 39 |  44.90 s | system_close | system | 0.12 | -23.71 | -29.5 |
| 40 |  45.62 s | system_move | system | 0.03 | -31.0 | -42.5 |
| 41 |  46.25 s | system_move_b | system | 0.03 | -31.19 | -42.5 |
| 42 |  46.88 s | system_move_c | system | 0.03 | -31.07 | -42.5 |
| 43 |  47.51 s | system_move_d | system | 0.03 | -31.24 | -42.5 |
| 44 |  48.14 s | system_select | system | 0.08 | -22.12 | -30.5 |
| 45 |  48.82 s | system_toggle | system | 0.08 | -24.76 | -31.5 |
| 46 |  49.50 s | system_slider | system | 0.02 | -28.36 | -41.5 |
| 47 |  50.12 s | system_slider_b | system | 0.02 | -28.59 | -41.5 |
| 48 |  50.74 s | system_slider_c | system | 0.02 | -28.5 | -41.5 |
| 49 |  51.36 s | system_slider_d | system | 0.02 | -28.63 | -41.5 |

Total length 52.0 s.
