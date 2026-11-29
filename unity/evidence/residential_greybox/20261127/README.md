# South residential block — 27 November 2026

**Follow-on:** the installed path now contains household-r3. This record describes
its earlier, unpopulated art-v5 baseline; household/resident evidence is in
[the 27 Nov household review](/home/teknetik/code/ao2/unity/evidence/residential_dressing/20261127/README.md).

Playable first block south of Vanguard Hall: continuous raised terrace, both south-wall connections, a four-metre street loop, U-shaped housing and one walk-in scale room. The Blender pass uses the existing Ward masonry, metal, window and paving assets. Upper floors and other homes remain closed massing; no new NPCs or quests are installed.

Source and recovery: `art/ward_residential_greybox_20261127/README.md` and `ART-NOTES.md`. The scene is ordinary saved Unity content; imported GLBs, measured collision proxies and two LODs are preserved behind editable prefabs. `originals.json` records scoped recovery, and `rollback/` retains the pre-install and pre-finish scenes. Rollback has not been exercised.

## Identity and scope

Dawn only, branch `codex/ward-residential-greybox`, base commit `29539c3edde2531f903a53822dea12da501db4ff`, working-tree build. Existing uncommitted HUD/bench work was retained and is part of the source checkout. No commit, push or deployment was requested. Build/source hashes and the initial dirty-status preservation comparison are recorded in `build/`.

## Checks

- Compile: runtime 269 sources, Editor 227, tests 102, all passed.
- Edit Mode: 1,051/1,051 passed before the Blender asset finish. No runtime logic was changed by this programme. Asset changes subsequently receive compile, saved-scene and native checks.
- Scene: 868 capsule/ground samples across both approaches, the complete street loop, courtyard and sample room. Maximum height deviation is 0.025 m at the room threshold. Render-chunk fingerprints remain current, retired wall bays are inactive, materials resolve, and the finished geometry retains the surveyed bounds.
- Blender close model: export audit passes with no errors at 0.01 mm coplanar tolerance. Construction-joint/nonmanifold warnings remain in the report. The tool skips connectivity checks across thousands of individual stone components; ground contact, mounted trim, roof fittings and service pipes are also visually reviewed. This is not a watertight printable asset.
- Final art-v5 native checks: connections 29/29, room 29/29, first moving pass 21/21, separate walking video 24/24, twelve day/night captures 2/2, fully warmed traversal 45/45, range/core city regression 10/10. The current hall-district city loop completed its four dialogues, exact trading deltas, pack/Stats, shop routes and Lattice travel. No runtime exceptions were reported.
- Three completed alternating camera pairs; both warmed matched city walks passed 51/51. Qualification resumed after the documented camera-mode harness fix. Installed-path smoke passed 29/29 from `Builds/batch-final-20261127`, including first/third-person room entry and normal-HUD overview/court captures; no runtime exceptions. `build/installed-build.json` records full packaged-file SHA-256 hashes and same-filesystem promotion.

## Native environment and limits

RTX 3060 12 GB / i9-10850K, OpenGL Core, native 1920 × 1080, High preset, render scale 100%, no frame generation, uncapped. Exact driver, settings, actor count and available counters are recorded per run. Private QA saves/config/HOME avoid Carl's saves.

The desktop occupied about 4.7–4.9 GB of VRAM before the player. Native QA therefore uses the existing development-only mip-streaming probe to apply a **3,072 MB private residency budget**. Texture mip limit stays 0 and the shipped quality preset is unchanged. Actual texture use can exceed this budget because non-streamed textures alone occupy about 3.3 GB. The residential driver deactivates the diagnostic object before timing so its periodic resource enumeration cannot add profiling hitches. The same override applies to both copied baseline and candidate. This qualifies an A/B at the recorded residency budget, not unrestricted default-budget High performance. The scoped range adapter preserves the checkpoint assertions and invokes the current hall-district city loop in place of its retired September subprocess. Checkpoint timings, with its diagnostic scans still enabled, are functional-test evidence only.

Three alternating baseline/candidate rounds cover hill, avenue and gate at 13:00 and 20:30; the first round additionally covers grid, Lattice and hero cameras. Moving residential performance is recorded separately from the video capture, with a further fully warmed traversal after the first timing pass. A matched existing-street walk is warmed and sampled in round two. `telemetry-v5.csv` records driver-wide VRAM and host memory; it includes the desktop and is not player-only residency. Unavailable CPU/GPU counters are reported as unavailable.

## Performance result

Warmed residential traversal: **64.9 FPS over 40.9 s**, 2,656 frames; p50 **11.17 ms**, p95 **32.41 ms**, p99 **55.17 ms**, maximum **185.95 ms**, 110 frames over 33 ms. CPU-frame mean 15.49 ms; main-thread mean 15.41 ms. GPU time, batches and draw counters are unavailable in this recorder. The first traversal was 75.4 FPS over 38.5 s, with p99 44.47 ms and max 155.58 ms; both records are retained. Warm-up did not remove the host's frame-time spikes.

Matched existing-city walk: **55.3 → 55.9 FPS**, p50 **14.44 → 14.62 ms**, p95 **45.18 → 44.65 ms**, p99 **69.18 → 70.90 ms**, max **85.97 → 79.98 ms**; baseline 51.0 s, candidate 50.6 s. Frames over 33 ms: 298 → 252. This route does not show a material average-FPS regression, but **the city-wide 60 FPS target is not met in this profile**, before or after the block. It must not be reported as whole-city performance acceptance.

Across the three-round core camera cases, mean p50 cost is +0.293 to +0.973 ms. Average FPS is lower in most camera cases and improves at the night gate; see `performance-table.md` and the full p95/p99/max records in `performance-summary.json`. The busy desktop, near-full VRAM and existing wide-view spikes limit these measurements. This is a playable scale/material study with disclosed performance limits, not a production-quality certification of the whole district.

Driver-wide VRAM peaked at **11,906 MiB**, including desktop and player; minimum host available RAM across build/QA sampling was 4,183 MiB. The original and candidate `AthenHill.Runtime.dll` hashes are identical (`b4849d7ca715cb03828b906fd203440b026aa5fdedb5f0f86b20f172432b6920`). The addition introduces assets and scene authoring, not gameplay-code changes. Native triangle counts include submitted geometry across render passes, not unique visible mesh triangles.

## Earlier attempts and fixes

- The initial default-budget greybox street and room suites passed 28/28 each.
- `walk-v1` was interrupted with exit 143; incomplete evidence is retained.
- `moving-v2` was stopped by the watchdog after a kernel GPU allocation failure (VRAM 11,572 MiB); it is not a passing performance run. The watchdog remains enabled.
- `moving-v3` failed in menu focus after interrupted XTEST input. The driver now releases held keys and focuses Continue explicitly with real keyboard navigation.
- Textured `art-v2`: connections 29/29, room 29/29, moving 21/21 and day/night capture 2/2 passed. Native first-person review then exposed hairline room-lining gaps. Art-v3 closes those butt joints. Its separate distant-model audit then caught embedded door-frame caps and shallow shutter hinges overlapping the stone; art-v4 shortens the embedded caps and brings the hinges clear of the masonry before rerunning qualification. A running shell driver was edited during the v2 loop and exited 2 after capture; the replacement v3 driver is a new, unchanged script. That exit is a tooling error, not a game result. Art-v4 connections and room passed 29/29 each, and the room leaks were visibly resolved. Art-v5 seats all four added lamp mounts against the masonry; v4 qualification was deliberately stopped between native stages (exit 75) for this scene fix.

- `baseline-art-2-camera-failed`: stationary samples completed, but the walk began with a fixed review camera active and steering timed out at the gate. The driver now explicitly restores Follow view before that walk; the failed record is retained and round two is repeated.

- The first installed-path smoke completed the movement checks, then rejected an optional `reviewHud` request because hidden-HUD companion capture is restricted to active dialogue. The guard is unchanged. The unsupported request was removed and the repeated smoke passed 29/29 with the normal HUD; the rejected-command record is retained.

## Remaining scope

No furnished interiors, upper-storey circulation, populated households, functional home leases or district-wide defences. The world-map survey/schematic still depicts the previous city boundary. Native visual review supports this block's scale/material study; it does not certify a complete city or whole-game fidelity target. Carl has not yet judged the finished block in play.
