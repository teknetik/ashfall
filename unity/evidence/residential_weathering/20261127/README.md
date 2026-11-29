# Residential accumulated wear — 27 November 2026

Installed player **accumulation-r3**, based on
`29539c3edde2531f903a53822dea12da501db4ff` on
`codex/ward-residential-greybox`, at
`unity/AthenHill/Builds/batch-final-20261127`. **Installed-path smoke passes
29/29**, including room traversal, both camera modes, jumping and modal blocking.
The qualified package was promoted by directory renames; its predecessor remains
outside Builds under the programme's `installed-before-accumulation-20261127`.
Package hashes and inode/size/mtime checks link the tested and installed files.
No commit, push or deployment; existing uncommitted work remains.

Carl accepted the previous household/resident layer, then asked for sand piles,
foliage through walls, posters, rubbish and miscellaneous objects throughout the
new block and its surroundings. He corrected the perimeter-heavy first layout
and explicitly asked for imagegen posters. The final layout includes 155 sand
pieces, 83 plant clumps, 113 props/litter pieces and 105 projectors, including
nine prints of four new imagegen designs. Shared seating, repair containers,
lane stock, loose litter, joint plants and sand tongues extend into open space.
The court, all four outside lanes and both approaches are included.

Source, asset catalogue, exact image prompts, original RGBA poster files and
recovery instructions:
[art record](../../../../art/ward_residential_weathering_20261127/README.md).
The existing sand/prop/plant kits are reused; no fal/Meshy spend. Original
models/materials remain intact. Three small plant-only Unity mesh derivatives
remove their containers/soil and retain the source foliage UVs and LODs.

## Fresh verification

- Runtime/Editor/test sources compile through the bounded wrappers. This is an
  art/scene iteration with no new runtime logic, dialogue or save fields. The
  actual runtime assembly is byte-identical to household-r3:
  `b4849d7ca715cb03828b906fd203440b026aa5fdedb5f0f86b20f172432b6920`.
- Saved/reopened scene: **1,170** player/resident route clearance samples pass.
  Plant UVs and wind/static flags, source material bindings and absence of new
  lights are checked. Four new poster imports are mipmapped 1K BC7 RGBA.
- Native close review: **18/18** including a real-input circuit on all four
  sides of the communal table. All seven detail cameras and six common cameras
  reviewed at 13:00 and 20:30; see [visual review](review/REVIEW.md).
- Both existing street connections and the four exterior streets: **29/29**.
- The initial household run passes 91/92: all movement, room and child checks
  pass, but its observation ends after ten samples/approximately 16 seconds,
  while the grower remains in her authored 18-second stop. The unchanged grower
  route is not blocked. The observation now waits for her measured displacement
  as well as the children’s complete walk/play cycle, within the original
  55-second deadline; no assertion is relaxed. Original failed report and motion
  snapshots are preserved. The full rerun passes **92/92**, including measured
  grower travel of 1.16 m, all four residents, child walk/play changes, table
  detours, both room camera modes, jumping and modal input blocking.
- Complete city/range regression: **10/10**, including four conversations,
  exact trade deltas, keyboard Stats at 720p, restored movement/mouse look and
  Lattice travel. The original assertions remain intact.
- Three alternating camera pairs, extended first pair, both warmed city walks
  and both residential walks complete without runtime exceptions. Core camera
  suites pass 14/14, 51/51 and 8/8 per build; residential walks pass 45/45 each.
  Focused daylight rechecks pass 4/4 each. These assertion passes do not imply
  that every wide city camera meets the frame-time direction below.

## Measured cost and open limitation

The residential loop averages **50.6 → 50.7 FPS**, over 40.4/40.3 seconds.
Median frame time is **16.72 → 17.90 ms**, p95 **42.07 → 38.37 ms**, p99
**57.92 → 48.45 ms**, maximum **78.99 → 67.68 ms**. The new detail has a
modest median cost in this local walk; the longer-frame results vary.

The existing-city walk averages **41.6 → 42.5 FPS**. Median frame time is
**19.90 → 20.54 ms**, p95 **45.71 → 45.35 ms**, p99 **104.17 → 54.48 ms**,
maximum **318.40 → 77.60 ms**. These long-frame differences are not a demonstrated
optimization: the shared host varies, and the city already has substantial spikes.

The first complete camera pair has at most +0.45 ms median cost, but later
daylight samples are inconsistent. Across all three pairs the core mean median
changes range from **−0.47 to +7.25 ms**; do not substitute the first pair for
this full result. The old build itself shifts from 23.97 to 37.26 ms at the
daylight hill camera. A longer reverse-order recheck (candidate first, baseline
second; eight-second warmup, fifteen-second samples) puts the avenue at
**36.4 → 36.1 FPS**, median **26.24 → 26.13 ms**, but the hill remains
**40.1 → 30.3 FPS**, median **24.67 → 34.83 ms**. The hill cost is unresolved
and must not be dismissed as proven noise. GPU clocks remain around
1,972–1,987 MHz, 55–58°C in those focused samples; that does not establish a cause.

The agent accepts this pass for **local playable traversal and art integration**, with
the wide daylight hill view flagged for follow-up before whole-city High/pacing
approval. The user relaxed mandatory 60 FPS during this pass; this does not
erase the slower camera results or certify steady 30 FPS everywhere. The full
distributions and all runs remain in `performance-summary.json` and `native/`.

Qualification telemetry peaks at **11,814 MiB driver-wide VRAM**, with at least
**6,803 MiB available host RAM**. GPU memory includes the desktop. Hardware:
RTX 3060 12GB, i9-10850K, NVIDIA driver 615.78.08. The preserved 188 existing
building/household/resident asset paths are unchanged; no pre-existing dirty
status entries disappear. Source/package identities are under `build/`.

## Native conditions and limits

Dawn, RTX 3060 12GB shared with the desktop, OpenGL Core, 1920×1080 High,
uncapped, private display :5 and private HOME/config/saves. Matched runs apply
the existing development-only **3,072 MB** texture streaming budget, then stop
the probe’s periodic scans before timing. Shipping graphics settings remain
unchanged. This does not establish unrestricted default-budget High approval.
GPU time is unavailable in this OpenGL recorder. Profile runs are separate from
video capture; three alternating camera pairs and both existing-city and
residential walking comparisons are recorded. An additional reverse-order pair
uses longer samples for the two inconsistent daylight city views.

During this run Carl explicitly relaxed the previous mandatory 60 FPS goal on
the older RTX 3060. The working direction is steady 30 FPS, with 60 as desirable
headroom, visual detail and consistent pacing. This changes the acceptance
direction; it does not alter quality settings, counters or recorded results.

The original full Edit Mode result predates this layer and is not a fresh test
result for it. Native review identifies dim courtyard recesses at 20:30 and
remaining regular exterior massing. This is a local lived-in art pass, not
whole-city population, a new lighting standard or GTA6 parity. Carl’s feedback
on this new layer remains open.
