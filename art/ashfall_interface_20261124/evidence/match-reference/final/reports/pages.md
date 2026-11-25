## Pages task: character pages and Diagnostics, final report

**Builds:** four logical builds, all run through the wrappers. Most attempts were retried:
- pages1 was killed by the memory watchdog (137); pages1b built.
- pages2 failed to compile in two other owners' files while they were mid-edit. 2b was refused (rc 90), 2c was killed, and 2d built.
- pages3 was killed; pages3b built.
- pages4 was killed; pages4b is the final player.

**Checks**
- `check_anchor_pages_native.py` (new) passed **45 of 45** on pages3b and again **45 of 45** on the final pages4b. It uses real input through the angled surface, at 1080p and 720p.
- **The socket fault is fixed.** A click on the grip socket now selects it. Remove reads "Remove mod" and returns the grip to the pack while the pistol stays worn.
  - Cause: the mod sockets sat below the scroll's fold, so the earlier click landed on the footer. Remove then acted on the weapon slot that was selected by default.
  - Fix: a new weapon card on concept 2's layout puts the sockets in the first view. Remove now names what it takes off. Pressing a control no longer scrolls the page.
- Every behaviour on your list passes: wear and take off from the body map, drag both ways between pack and body map, install and remove mods and augmentations, spend attribute and skill points, and install, load, bind and unload a program. The page keys pass too.
- Esc during a drag clears the drag and closes the application in the same press, the same as on main.

**Edit Mode:** the full filter gave **479 of 481**.
- `CharacterSheetTests.LegacyLines…` is mine. It had never run and expected "AUGMENTATIONS 0 / 0". A fitted core unit has three sockets, so I corrected it to "0 / 3". My four test classes then passed 29 of 29.
- `LatticeWristVisualTests.ArmWaitsForTheWeapon…` is the rig's and is still failing: it expected 0 and got 0.936.
- I replaced one `LoadoutFixTests` assertion on purpose. It required boxes to be exactly `LargeBoxHeight` tall. Boxes now shrink so a column of five never overlaps, down to a minimum of 48 (54 under Larger Text), and the test now asserts no overlap at every size.

**What the frames show, page by page**
- **Equipment, weapon pages:** concept 2's card. The weapon and DMG/RPM/RANGE are on the left; the bars and three mod sockets are on the right. The preview column now has a backing.
- **Equipment, ARMOUR & KIT:** nine boxes with no overlap and their real pictures. They had been showing the whole six-picture equipment sheet in every box.
- **Implants:** the core units show their own pictures, the sockets read AUG 1, 2 and 3, and the core chip wraps instead of being cut.
- **Stats:** the column heads line up with their values, the breakdown is shown as rows in its own scroll, and over-capacity weight is amber.
- **Diagnostics:** the figure fills its section with the three ports on the right. Every program is named, and the buttons stay inside the panel.
- **All five pages:** the sections now have the panel backing; before, the street showed through.

**Review findings applied:** pages items 2, 5, 16 and 17 from the workspace review, and P1–P5 from the code review. For I1 I added a `DropElsewhere` hook; PackPanel still has to wire it.

**Still different, or not mine**
- The pack column and the Craft page belong to the inventory section. I removed my one-build rules for them once that owner restyled both.
- Lists end on a half-visible row.
- Under Larger Text the sockets and the Diagnostics actions are below the first view.
- At 720p captions are 8–10 px.
- The figures are not concept 1's hologram.
- Tab only switches applications from play or the Inventory, which is how GameSession is written.
- Not checked: Reduced Motion, frame cost, and Larger Text driven with input.

**APPS.md** now has section 10.2 describing all of this.

Contact sheet: /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/pages/contact.png

README, 20 captures and tools are in /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/pages/
