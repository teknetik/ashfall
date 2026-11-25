matches: False

The HUD is close, but I would not show it to the owner as finished yet. I judged the integrated player's frames (integrate-hudcap, build integrate-final 05:00:58). No game file is newer than that player apart from the Edit Mode put-backs, so these frames show the current tree. I compared them with concept 2a scaled x1.148, region by region at one pixel per 1080p pixel.

**What now matches concept 2:** the wordmark, mission, THREATS, status, compass tape, the SCAN // MACHINE card with a picture, RESOURCES (NEARBY), notice, weapon line drawing, reticle and navigation diamond. The night frame (2030-01) reads very like the concept.

**verify-1 items:**
- Fixed (11): 1 (nametags clear of the mission block in 1300-19/20/22), 2 (RESOURCES card drawn in 1300-30/31), 3 (cyan heading, amber status, a still), 5 (Device hotbar cells luma 43 against ground 184), 6 (dark disc, one arrow), 7 (edge mark pinned at the side, on the compass's side), 9 (burn card amber), 11 (STANDARD, Switch ammo), 13 (no hairline), 14 (6 compass sites; XP at least 5.7:1), 15 (manifest has hud.ocular, quiet rule judged on one snapshot, feed assertion now has a line, 720p screen units).
- Fixed in the feed only (1): 10. No Dev: line and no repeats, but bridge wording still reaches the NOTICE plate in two fixture frames.
- Partly (2): 4 and 8. Feed 4.3-13.6:1, bark 7.6-11:1, enemy captions 4.7-9.4:1 and prompt 3.3:1 now hold, but the edge-pinned world-mark label does not. The lens band swells, but its bow is unchanged.
- Not done (1): 12, the X-ray vitals figure.

**What stops it being finished:**
- The day backings are dark plates. Mission backing luma 28 against 95 beside it; THREATS 36 against 140; compass 50 against 117. This contradicts binding ARCHITECTURE 4.2 ("does not sit on dark rectangles") and concept-2-spec line 45 ("Backings: almost none"). Neither document has been amended, and the owner has not chosen.
- The vitals figure is still the skeleton.
- The scan-colonist state frame shows no scan card, and the capture tool reported no failure.
- The edge-pinned label reads at 2.1-2.4:1 over sand.

**Checks on the one integrated player:**
- Passing: check_anchor_foundation 223/223, check_hud 57/57 (no nametag at 1080p, so not tested there), check_anchor_inventory 74/74, check_anchor_apps 77/77.
- Failing: check_anchor_pages 66/68 (Ctrl+Left from the Assistant).
- Edit Mode: programme filter 496/496; every test 1030/1031 (AnchorShellTests.FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd against FitCount's half-unit tolerance).

**Does the a3 record name every bound that was changed?** No. It says the tools are unchanged and names T23b/T23c/T14 as recorded, not asserted. It does not name O1's per-snapshot ±0.12 tolerance or T19's bottom bound (now only recorded; its 0.836/0.854 H values would pass the old 0.86 H limit anyway).

For the HUD check, I compared refine-hud-chk3 (40) with integrate-hud (57). No value was loosened. The quiet rule was restated (documented). The not-yet-met fixture moved from res_pell to the first of nadje/pell/oren, which is not documented.

**Not verified:** motion (tag slide, pin crossing 30°, fades), Reduced Motion as motion, 4K, real input, the bark at 720p, sound.

Scratch crops and scripts are in art/ashfall_interface_20261124/evidence/match-reference/verify-3/hud/.

REMAINING
1. Day backings are dark plates, against ARCHITECTURE 4.2 and concept-2-spec line 45 ('Backings: almost none'). In 1300-30 the mission backing is luma 28 against 95 next to it. THREATS is 36 against 140, and its plate runs about 165 px past its words (x 235-400). The compass box is 50 against 117 below it, about 640x100 px over the sky. At 20:30 they almost vanish. Either the owner approves this trade and 4.2 is amended, or it is reworked (region-E-compass.png, region-C-threats.png).
2. The vitals figure is still the Implants X-ray skeleton in every frame (region-D-vitals.png). Concept A05b is a line figure with a faint fill.
3. The scan-colonist state was never captured. 1300-06-scan-colonist has state 'exploration' and focus null in the manifest, with no scan card in the frame. The capture still reported 'could not do 0 step(s)'. The not-yet-met card exists only as a check assertion (res_nadje), on no picture.
4. The edge-pinned world mark is weak over sand. Measured against the brightest ground behind it, the label 'SCAVENGER'S CAMP' is 2.06:1 in 1300-05, 2.11:1 in 1300-06 and 2.39:1 in 1300-08. The distance is 2.25-2.89:1. It is pinned under the vitals in most 13:00 frames (worldmark-1300-05.png).
5. The scan portrait is weak for droids. droid_feral_worker_droid.png crops off the droid's head and shows the colonist's body at its right edge. The frame is 72x71 px against concept A10b's 106x93 (portrait-1300-30.png). Mira's still in 1300-05 is a proper bust.
6. A nametag runs into the right lens band. In 1300-06, 'Torr / Local fixer' at x 1820-1910, y 280-315 crosses the band's lit segment (torr-tag-1300-06.png). PlaceTag avoids readout blocks but not the frame, and check_hud never tests a nametag at 1080p ('NOTE could not').
7. Developer wording reaches the NOTICE plate. 1300-11 shows 'survival food 20 water 18' and 1300-12 shows 'survival food 0 water 0', from DevBridgeCommands.cs:144 session.DevChanged. The comms filter drops these lines, but the notice does not (notice-dev-1300-12.png).
8. In the dust-front status, '13:00 | DUST FRONT BUILDING' ends about 5 px from the signal bars (1300-13, status-1300-13.png). The 720p and Larger Text versions with a front were not captured.
9. With Larger Text at 720p, the compass cuts 'SE' in half at the tape's left end (1300-24, compass-1300-24.png). Letters are hard-clipped, not faded.
10. The resource distances' tilde renders flat and reads as a minus: '~ 29 m' looks like '– 29 m' (1300-30/31, tilde-1300-30.png). Concept A11 reads '~ 18 m'.
11. Two concept elements have no counterpart. Concept 2's A13 bottom status strip ('LATTICE // OCULAR v3.7.2 | TIR_NET | ANCHOR SYNC') is missing. The Device state drops the heading under the compass, where concept 1 keeps '314°' (1300-14 shows the tape only).
12. The survey disc still has colour outside concept 1's cyan-on-black: two pale green rings and an orange square marker at about x 105-125, y 780-795 in 1300-30 (survey-rings-1300-30.png). The lens band's bow is unchanged at about 30 px, against roughly 60 px in concept 1 (the band does swell from 11 to 24 units).
13. Staging problem in an owner-facing frame: in 1300-05, Mira's body intersects the colonist (scan distance < 1 m).
14. Small items: the survey coordinates 'TIR -302, +8 m' read 2.72:1 (1300-30), and the status separator '·' reads 2.2:1 in every frame. The red '0' on hotbar slot 4 shows in every frame, which is red for an empty stack rather than a critical state.
15. Gaps in the record. The a3 README names no changed bounds: not O1's per-snapshot ±0.12 tolerance, and not T19's bottom bound, which is now only recorded (its values would pass the old 0.86 H limit). check_hud's not-yet-met fixture changed from res_pell to the first of three residents with no note. Not verified: motion, Reduced Motion as motion, 4K, real input, the bark at 720p, sound.
