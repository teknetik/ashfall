The geometry of the shot is right. The workspace's corners, share of the frame (0.221 against c3's 0.216), small angle (right/left edge 1.119), light edge, gap, device size and place, the forearm's 11-degree line and its entry from the lower left all measure within SHOT-v2. In a 50 % blend at the same scale it reads as concept 3. No arm pixel is inside the workspace. The content covers the rays, the mark is inverted, and the surface is clear of the compass, hotbar and meter rows at 1080p and 720p.

The body and the light are not right.
- **Hand (blocker):** it reads as a dark loose fist seen from the thumb side. The fingers are fused and a thumb-side lobe hangs below the palm. Concept 3 and concept 4 both show a relaxed open hand.
- **Arm lighting:** the arm is not lit like the scene. By day its luminance is 0.28 of the sand's (c3 about 0.55). At 20:30 it is brighter than at noon, warm orange on a blue square. The likely cause is that the overlay camera draws it ungraded while the Anchor is shown (AnchorController.cs:348).
- **Fan by day:** it reads as white fog, clipped at the device and flat above it.

Two claims in the record do not hold:
- The "20:30 with gloves and arm guards" frames and tests were taken at 13:00. The check sets the day before armour_variants('2030'), so gloves at night were never tested.
- The T19 bottom bound was relaxed from 0.86 H to 0.93 H, just above the gloved 0.928 H. Its stated reason, that the hand stays above the hotbar, is false: the gloved hand goes behind slot 0.

The T18 relaxation (face gap up to 81 px with arm guards) and the T12 mask changes are justified. The T11 rewrite is only partly justified: it fixes the clipping problem but now passes the flat fan seen by day. The 193/193 run predates the check file now in the tree, which was saved a minute after the run ended. Nothing was seen in motion.

Full review: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/review-2/shot-review.md. Crops and scripts: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/review-2/shot/.
