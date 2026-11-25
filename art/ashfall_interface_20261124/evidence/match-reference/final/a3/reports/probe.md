Probe-post is done. Post-processing is back off, and both the tree and the working player match the commit again.

**What changes to the eye with post-processing ON** (`WardDustbowlGrade`: ACES, exposure -0.3, contrast +24, bloom, vignette and the rest)
- **Day:** the world area falls to about a third of its brightness. Mean luminance at 13:00 goes from 106/92/105 to 44/32/44 (cam_hill, cam_avenue, cam_gate). 25–34% of world pixels crush to black, against 0% OFF. Saturation rises from 0.38–0.44 to 0.48–0.52.
- **Night:** 66–83% of the world goes black (4–9% OFF), with bright yellow blotches across sky, walls, ground and the player's trousers. They are there in the first frame, unchanged 8 s later, and unchanged with AA Off or SMAA. They disappear with post off. So the grade causes them, not TAA history. The exact cause is not established.
- **Weapon drawn:** the view-model overlay camera grades the frame a second time. At 13:00 the world mean drops from 36 to 7, and yellow blotches appear in the sky. OFF, drawing a weapon changes nothing.
- **Anchor arm:** with the default `armGrade` 1 the arm is not graded. Forearm skin stays at (174,104,70) while the wall behind it drops from luminance 9.7 to 1.2.
- **HUD and workspace lettering:** pixel-identical, because they are drawn after the post pass. The backings go near black, so contrast holds or rises (vitals WCAG 12.1→14.0) and everything still reads.

**Anti-aliasing:** "Temporal (TAA)", the High default, never runs. URP turns it off because the main camera always has the overlay camera in its stack (654 "Disabling TAA because camera is stacked" warnings). SMAA works (edge rise 0.90→1.57 px). On the OFF player all the Settings options do nothing.

**Frame time** (alternating launches, 3 rounds): +0.2 to +0.8 ms p50 in six of seven views, and −0.35 ms at cam_avenue 13:00. Anchor open is +0.26 ms. GPU time is unavailable on this player.

**Errors:** no exceptions. Besides the TAA warning, the depth-of-field and Panini shaders were stripped from the ON build, so depth of field would not draw. I did not check this in frames.

**Restore:** `PC_Renderer.asset` is copied back from the `.orig`. `git -C … status --short -- unity/AthenHill/Assets/Settings unity/AthenHill/ProjectSettings` prints nothing, and no other file was rewritten. The working player is `probe-post-off` (06:17, `bca667dff`), and its frames match OFF (cam_avenue luminance 91.4 vs 91.6). The ON build was killed once by the memory watchdog and passed on the retry. I deleted my temporary copy of the OFF player.

**Not verified:** SMAA and MSAA cost, `armGrade` 2, the conversation camera and photo mode under ON, 720p.

The two most telling sheets:
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/probe-post/sheet-1300-review-cameras.png
- /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/probe-post/sheet-1300-first-person-weapons.png

The README, with the night sheet `sheet-2030-night-blotches.png`, is at /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/probe-post/README.md
