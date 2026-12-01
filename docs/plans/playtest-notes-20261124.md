# Playtest notes, 24 Nov 2026 (not started)

Carl's notes from play on 24 Nov, on `batch-final-20261124`. Carl: "do not implement yet".

1. **Medkit shows nothing about what it heals.** The Field Bandage does, but as free text.
   Healing (and similar effects) belongs in the item stats table for every consumable, not in
   description text (follows note 6 of `playtest-notes-20261123b.md`).
2. **Ossa's orders wait for the arrival mission.** Ossa's field orders should not activate
   until the city arrival visit is complete. Until then Ossa tells the player to finish it,
   along the lines of: "Meet the rest of the folk and we can get you ready for exploring the
   Berms."
3. **Shorter Steady Hands pistol upgrade.** Keep the mission even shorter:
    - remove the pin and spring parts from the upgrade;
    - no wire-brushing the servo;
    - all four screws come out with the screwdriver (no pliers step);
    - no swirling the gimbal in cleaning fluid;
    - no pick on the gimbal: go straight to wire cutting.
4. **Punch template must line up.** When punching the grip holes ("With the punch, click each
   lit mark"), the template must align with the grip plate; misaligned, it hides the marks to
   punch. Screenshot: `playtest-notes-20261124/punch-template-hides-marks.webp`.
5. **Finished pistol stays on the bench; it should be holstered on the character.** After
   the bench job and Esc, the assembled pistol is still shown on Brann's bench, which reads as
   "the pistol is still over there, not with me". The save at 11:07 shows it is actually the
   existing scrap pistol with the Stabilised Grip fitted (Rough), equipped in the sidearm slot
   (hotbar 2, holster), and the order is at its test-fire step (three shots at the Warden range
   by Ossa's post). Carl: the bench should show you holstering it on your character. So at
   the end of the job: clear the pistol from the bench and play the player taking it and
   holstering it (the holster carry mount), with a line naming the upgraded pistol; fitted
   mods could also show on the sidearm in the loadout view.
6. **Steady Hands test fire only registers after resetting the range plates.** The test
   works, but Carl had to use the range reset first. First reading of the code
   (`Orders/FieldOrderProgress.cs` `NoteShot`, called from `PlayerCombat.ShotFired`): a counted
   shot depends on standing within 4 m of the firing line and on aim direction, not on hitting
   a plate, so plates being down should not stop it counting. Leads to check: with the plates
   down there is no "1 of 3" feedback, so the string may have counted unseen; stepping off the
   line clears the shots so far. Not reproduced. Fix to decide: the test arms the
   plates itself (no manual reset), and each counted shot shows progress.
7. **Capacitor bench job (second pistol upgrade, Keep the Charge) needs far better visuals
   and instructions.** Carl: he had no idea what was happening half the time and started
   guessing; the instructions were super vague. The job is defined in
   `art/crafting_depth_20261123/jobs/steps.json` (`assembly_cell_salvaged_capacitor`, and the
   related `assembly_charge_cell_core`): step labels such as "Thumb the latch and pull the charge
   cell onto its pad", "Desolder the burnt capacitor and bin it", "Bend it round on the anvil",
   "No lamp: reflow the dull joint". Needed: parts and tools that look like what they are,
   clear highlighting of the part, tool and target for each step, instructions that say which
   tool, where to click or drag and what done looks like, and visible feedback when a step
   lands (compare note 11 of `playtest-notes-20261123b.md` on filing and glue).
8. **Parts snap to the vice but not into its jaws.** Some parts snap to the vice yet sit
   beside or on top of it rather than clamped between the jaws. It does not block the job but
   breaks immersion. Each part that goes into the vice should seat between the jaws, at
   the right depth and turn, and the jaws should close on it (follows note 1 of
   `playtest-notes-20261123b.md` on vice snapping). Carl: both alloy pieces at the start of the job do it (likely the scrap alloy pieces in `assembly_alloy_plate`, stage "Flatten the scrap", in `art/crafting_depth_20261123/jobs/steps.json`; to confirm which job).
9. **Sell from the home locker at a shop.** At a shop counter the SELL list should also offer
   what is in the home locker (the container home's stash), not only the pack, so the player
   does not have to fetch items first. Carl: locker items get their own tab at the counter. Only
   with the home leased (the locker exists only then).
