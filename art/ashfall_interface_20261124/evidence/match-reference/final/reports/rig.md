refine-rig: 17 of the 19 findings are done, 2 are partly done and 1 is not done. The full record, finding by finding, is in /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/shot/README.md.

**Results**
- I used all three builds: refine-rig-b1, b2 and b3.
- `check_anchor_foundation_native.py` passed 216/216 (run refine-rig-chk3, on build b3). `TUNE_BASE` set `projectAfterRaise` to 0.01 for that run, because b3 was built with 0. The earlier run without it also passed 216/216.
- Anchor and LatticeWristVisual Edit Mode tests passed 38/38 on the final code.
- Frame time, same view at 13:00, three alternating 8 s runs:
  - Anchor closed: p50 6.77 / 6.74 / 6.51 ms.
  - Anchor open: p50 7.00 / 7.10 / 7.49 ms.
  - Opening the Anchor costs +0.52 ms on average. GPU time was not reported.

**Finding 2 had a different cause.** The PC renderer (`Assets/Settings/PC_Renderer.asset`) has no PostProcessData, so URP runs no post-processing on any camera in the player. I built mode 2 (the scene's post-processing moved onto the arm's overlay camera, with the workspace drawn by a second camera on layer 30). Its frames were pixel-identical to mode 0. The fix that works is a tint on the arm that follows the time of day (mode 1, now the default):
- **Day:** forearm brightness is 0.549 of the ground; concept 3 is 0.550. Forearm colour (109,80,67) against concept 3's (114,83,66).
- **Night:** the forearm is darker than at noon and no longer orange.

This also means the Dustbowl grade does nothing in the player, which ARCHITECTURE section 9 assumed was on. That needs a decision from someone else.

**Other changes**
- **Hand:** added thumb adduction and opposition controls and widened the roll range. The hand now drapes in profile instead of reading as a fist, with no hanging lobe.
- **Elbow:** the forearm takes at most 30° of the roll (was 70°), which removed the S-shaped crease.
- **Beam:** cyan, fades with distance from the light edge, and has a faint grid. By day only 16 pixels clip.
- **Panel edge:** smaller per-corner chamfers; corner brackets now sit on the outline; the edge glow is narrower and the backing is blue-slate.
- **Emitter light:** brighter at night, as concept 3 shows.
- **720p:** the panel texture is 1292×837 and the hotbar counts are readable.
- **Opening timing:** matches ARCHITECTURE 3.4. A new value in the QA snapshot gives the time since opening, so the check tests the timing whatever the input latency.
- **QA:** the arm can be drawn in flat magenta with the HUD hidden, so its mask is exact at night and with gloves. Clipped workspace elements now carry `inView`, and `interface_qa.target()` refuses a clipped element.

**Test bound changes**
- **T19:** 0.93 H is gone. SHOT-v2's 0.86 H can't be met together with T13 by this hand: 14 poses gave 0.857–0.871. The final hand measures 0.866 bare and 0.893 gloved. As the review allows, the bottom is now recorded rather than asserted. The new T23 (no hand pixel inside any hotbar slot) passes everywhere.
- **Roll range:** the test now allows −45° to 30° (was ±30°).
- **Little-finger curl:** kept under the existing 120° limit.

**Still differs or not verified**
- **Hand (finding 1, partly done):** it is about 1.3 times the size of the painted hand and its thumb is mostly hidden.
- **Glove (finding 8, partly done):** one crumpled patch at the index knuckle by day.
- **Anti-aliasing (finding 14, not done):** it needs post-processing, which the renderer doesn't have.
- **Untested:** nothing was judged in motion, and `projectAfterRaise` 0.01 was never in a build.

Best frame: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/shot/frames/1300-02-tab-first.png
Day side-by-side: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/shot/frames/side-by-side-day-c3.png
Night side-by-side: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/shot/frames/side-by-side-night-c3.png
