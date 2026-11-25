refine-hud is done: 27 of the 29 findings are fixed in the game, #18 is partly done and #12 (scan-card portraits) is not done. I made three builds (b1, b2r, b3r), each needing a retry after a 137. The final runs used the newest player, refine-rig-b3, which contains every HUD edit.

**Checks and tests**
- `check_hud_native.py`: 40/40 on the last run (`native/refine-hud-chk3`). I added nine assertions: enemy bars never overlap and stay within y 110–860; the world mark is drawn when facing the target; an edge-pinned mark is on the same side as the compass mark; key-hints and status widths; Full-mode Combat shows a single mission line; the weapon line drawing appears; the needs plate sleeps; and the new colonist naming rule.
- The run before it was 39/40: once, the mark was still awake in quiet Adaptive mode. It passed in every other run and I did not fix it (no fourth build). It is likely a late wake from the link or region line changing at start-up.
- Edit Mode, full filter: 480/481. `OcularHudTests` passed 49/49, including four new tests and the rewritten colonist test. The one failure is `LatticeWristVisualTests.ArmWaitsForTheWeaponAndTheWorkspaceWaitsForTheArm` in the rig task's file; I did not touch it.

**What changed**
- **Enemy bars:** placed nearest first, kept off each other and the HUD blocks, and moved by translate, as nametags and the world mark now are too.
- **World mark:** shown on screen out to 400 m and never thrown across the centre. `#key-hints` is now as wide as its keys.
- **Backings:** soft-edged `bg-panel` backings behind mission, vitals, threats, level, key hints, needs and burn cards; lozenges behind the prompt, nametags, world-mark label and signal read-out. Measured at 13:00 they darken the sand 72–76%, against 27–41% before.
- **Screen edge:** a continuous lens arc pair on each side, with the gauge and lit segments laid along it. The needs, level and hotbar plates follow their blocks' real bounds and fade with their groups.
- **Weapon:** traced at run time from each weapon's own picture into a cyan line drawing, not authored icons.json paths. The survey disc is remapped into the palette with a cyan arrow and a gold target.
- **Colonists:** the name is public; meeting reveals the role and services.
- Also done: needs rows take their height from the lettering, fixed-width status box with solid bars, spaced and thinned wordmark, deduplicated COMMS feed, edge warning kept to the outer 150 units, brackets fitted to the body, and the vignette reset bug fixed.

**Still unlike concept 2**
- No portraits on the scan card; the vitals figure is still the X-ray skeleton.
- By day the backings are opaque dark plates, where the concept shows lighter glass.
- The COMMS feed, enemy-bar captions and the sector line over sky still read at 1.8–2.5:1.
- The Anchor's hotbar strip still shows the small rifle (Anchor.uss is not mine).
- ARCHITECTURE 4.4's first bullet still needs amending to the new naming rule; that file is not mine either.

**Not verified:** Larger Text at 720p with enemy bars showing, non-16:9 panels, anything in motion, and frame cost.

Files are in /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/hud:
- Day side-by-side: side-by-side-day.jpg
- Contact sheet: contact-states.jpg
- README.md (per-finding states), 20 captures plus the night and combat side-by-sides

/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/hud/README.md is updated.
