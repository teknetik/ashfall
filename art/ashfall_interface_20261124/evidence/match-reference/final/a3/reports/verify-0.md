matches: False

Not finished yet, though it is close on geometry. On the integrated player (integrate-final, 05:00:58) the measured shot holds. The corners are within 0.0069 of SHOT-v2, the share is 0.221, right/left is 1.119 and the slopes are +2.05/-1.95 degrees. The light-to-edge gap is 75.7 px. The device face is at (0.532, 0.715) and housing is about 170 px wide against concept 3's 169. The forearm rises 10.9 degrees. No arm, hand or device pixel lies in the workspace: the nearest is 46.7 px at 1080p and 31.1 at 720p, bare and armoured, by day and at night. No beam pixel lies over content, the mark is inverted and the fan is cyan by day (G-R +68, +25, +19, +20, +43 in 15 px bands). A 50 % blend over concept 3 (verify-3/shot/blend-day-c3.png) puts our device on concept 3's. What keeps it from matching is what a measurement only partly catches. The hand is a third smaller and flat, with no raised knuckles; it reads as a relaxed back-of-hand at 1x but as two fused waxy finger masses at 2.5x. The visible fan is a column leaning right, not concept 3's spreading cone. The forearm is still 1.3-1.4 times concept 3's and passes behind hotbar slot 1 and the level block. The skin reads as clay. The hand-side strap ring still stands proud.

verify-0 items against the new frames: 1 fixed (no game file is newer than the player apart from the wrappers' put-backs; foundation 223/223 on it). 2 partly. 3 fixed for colour; a new problem with the fan's shape. 4 partly (1.19-1.22 device widths, was 1.5-1.66). 5 fixed (720p fingertip at x 951, meters block from 1011). 6 not fixed. 7 partly (guard 252 px at x 768, was 328). 8 mostly fixed (O2 on the game's clock: arm 41 ms, light 76 ms, surface 143 ms), but the timed captures still cannot be dated: the 0.30 s frame is fully open while its snapshot reads unfold 0.126. 9 not fixed (whole game). 10 partly. 11 fixed. 12 fixed (V1: vertex gap 47.4 px against pixel gap 46.7). 13 not fixed. 14 fixed. 15 still not verified.

Arm A/B (final/a3-shot/arm-ab-day.png): armScale 0.75 is nearer the paint-over.
- Forearm at x 700/768: 202/208 px, against 284/281 at 1 and about 155/148 in concept 3.
- Fingertip reach: x 1426, against 1551 at 1 and 1440 in concept 3.
- Hand bottom: 902, against 937 at 1 and 893 in concept 3.
- Only the hand's area (3.85 % at 1, 2.11 % at 0.75, against 3.3 %) and its top (678 / 702 / 651) favour factor 1.

Integration record (final/a3/README.md): its numbers are true. Foundation 223/223, HUD 57/57, inventory 74/74 and apps 77/77 pass. Pages is 66/68: Ctrl+Left from the Assistant fails, and so does the next step, which depends on it. Edit Mode is 496/496 with the programme filter and 1030/1031 with every test. The failure is AnchorShellTests.FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd (test expects 2, FitCount returns 3), a class the programme filter misses.

I confirmed four things. The a3/shot frames are byte-identical to the run's. The run used the defaults (armScale 0.75, handPitch -14) with no dev.anchor.set override. The tree's foundation check is byte-identical to the a3-shot rig-chk2 run copy (edited 04:15, before both runs). No game file is newer than the player.

The record does not name every bound that was changed; it names none itself. For the shot they are named elsewhere:
- In a3-shot/README.md:
  - T19 area 2.5 -> 2.0 %.
  - T23 widened.
  - T23b/T23c measured, not asserted.
  - V1 and O2 new.
  - Edit Mode ranges: handPitch 0..15 -> -25..15, fingersTogether 0.2..0.8 -> 0..0.8, thumbAdduct 15..60 -> 0..60.
- In earlier records, and still in force:
  - T19's 0.86 H bottom no longer asserted.
  - T18 face-to-light up to 81 px with arm guards.
  - O1 tolerance 0.12.
  - handRoll ±30 -> -45..30.
  - T11's fade asserted only at night.

I did not diff the HUD, inventory, pages or apps checks: no earlier copies exist and they are outside this lens.

Not verified: motion, 4K, Larger Text for the arm, the gloved thumb, and any location other than basic_general and the one Berms pistol frame. Scratch crops and tools are in /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/verify-3/shot/.

REMAINING
1. The hand is still unlike concept 3's (verify-3/shot/hand-day-vs-c3-x15.png, hand-day-bare-vs-glove-x3.png). Area 2.16 % of the frame against 3.3 %; bbox 1103-1427 x 702-903 (324 x 201 px) against 1064-1440 x 651-893 (376 x 242). The back of the hand is flat (top y 702-710 from x 1150 to 1260), with no raised knuckles. At 2.5x the four fingers read as two fused waxy masses. The thumb lobe ends at x 1345 (mask rows 846-902) against concept 3's tip at x 1403. The lower top is required by T13; the size and shape are not.
2. The fan's shape is a column, not concept 3's cone (verify-3/shot/fan-day-vs-c3-x3.png; tools/fanprofile.py on beam-1300/2030 on-off). Added light starts at x ~963 at every height from y 700 to 630, while the design cone's left side runs from x 962 to 930 (SHOT-v2: leans 25 degrees; concept 3: 32). The left 15-35 px wedge of the cone gets 0 added light, by day and at night. The visible landing on the cut is about x 944-1100 (u ~0.055-0.25), against u 0.03-0.28.
3. The forearm is still 1.30-1.40 times concept 3's (flat mask cover-1300-arm: 202/208/202 px at x 700/768/860, against about 155/148 in concept 3) and 1.19-1.22 device widths, against about 0.9. Its extra width lies below, so at 1080p bare it passes behind hotbar slot 1 (3,634 px, 63 % of the slot) and the level block (53,489 px). Armoured, it is behind slots 1-4 (9,390 px; at 720p 4,231). Concept 3's arm clears the hotbar. This is recorded only (T23b/T23c), and Carl must still choose armScale on arm-ab-day.png.
4. The skin reads as clay or wax (verify-3/shot/elbow-day-night-x2.png, tools/armlum.py). On the same forearm strip, luminance p10/p90 is 26/172 against concept 3's 52/141: a hot top and a near-black underside. The mean is 0.47 of the ground above it, against 0.55. The surface is lumpy at low frequency with no pores. There is a hump on the top edge at the elbow (x 555-630, y ~790), and the undershirt's sleeve hem (x 240-335, y 900-950) is nearly the skin's tone, so it reads as a skin fold.
5. The hand-side strap ring still stands proud of the wrist (verify-3/shot/device-day-vs-c3-x25.png; tools/cols.py). The mask's top is at y 722-726 at x 1090-1100, against the skin's 736 at x 1110: 10-14 px above it. It reads as a smooth dark gasket; concept 3's band sits flush. The elbow-side strap reads as stacked smooth teal bands.
6. Glove and arm guard (verify-3/shot/armoured-day-night.png, hand-day-bare-vs-glove-x3.png). The finger and thumb openings show ragged, stretched dark tears at 2.5x. The guard is a bulky olive tube with a rolled top edge, 252 px tall at x 768 (1.48 device widths, against 208 bare), and it sits behind hotbar slots 1-4.
7. By day the emitter's cyan spill stains the shaded skin teal-grey (tools/sample.py on 1300-02-tab-first). At x 1140-1190, y 780-840 the colour is (59, 65, 56), G-R +6; next to the elbow-side strap, (43, 54, 50), G-R +12. The same hand 110 px further on is (83, 64, 57), G-R -19. Under the sun this reads as discoloured skin more than as light.
8. Night separation: at 20:30 the bare forearm is 1.08 and the hand 1.04 of the ground's luminance behind them (eroded mask on 2030-02-tab-first against cover-2030-noarm). They read only by hue and the device light (verify-3/shot/night-vs-day-arm.png).
9. No anti-aliasing: the arm, strap and device silhouettes are stair-stepped at 2.5x (device-day-vs-c3-x25.png). This is the whole-game post-processing finding (ARCHITECTURE 9), not the rig's; crawl in motion has not been judged.
10. The timed opening captures still cannot be dated. 1300-22-open-030s shows a fully revealed surface with the arm in place, while its snapshot reads sinceOpen 0.138 s, raise 0.685 and unfold 0.126. The latency is now measured on the game's clock (O2: state 0.8 ms, arm 41 ms, light 76 ms, surface 143 ms), but no one has seen the unfold grow out of the emitter at full speed.
11. The workspace sits up to 34 px from concept 3's quad: BR (1766, 674) against (1732, 658), TR (1765, 110) against (1775, 87); verify-3/shot/blend-day-c3.png. This is SHOT-v2's deliberate 9-degree yaw (concept 3 is 14), not a defect, but Carl should be told when he compares the two side by side.
12. The integration record (final/a3/README.md) itself names no changed bounds. The shot's changes are spread across a3-shot/README.md (T19 area 2.5 -> 2.0 %, T23b/T23c measured only, Edit Mode handPitch/fingersTogether/thumbAdduct ranges) and earlier records (T19 bottom dropped, T18 up to 81 px armoured, O1 0.12, handRoll -45, T11 fade asserted only at night). Whether the HUD, inventory, pages and apps checks (40 -> 57, 64 -> 74, 45 -> 68, new 77) changed any bound is not recorded or verified.
13. The tests on the integrated tree are not all green: check_anchor_pages_native is 66/68 (Ctrl+Left from the Assistant, then F1 from Diagnostics), and Edit Mode with every test is 1030/1031. AnchorShellTests.FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd expects 2 and gets 3 from InventoryView.cs:163, and the programme filter does not include that class.
14. Not verified by anyone: motion of any kind (idle sway against the lagged surface, edge crawl, unfold, push-in), 4K, Larger Text with the arm, the gloved thumb, and any location other than basic_general plus one Berms pistol frame.
