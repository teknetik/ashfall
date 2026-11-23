# Playtest fixes, 23 Nov 2026, second round: plan (built, not played)

Covers the 10 notes in `playtest-notes-20261123b.md`. Base: `main` at 91f1eae49 (first-round
fixes and opening pacing merged). Paths under `unity/AthenHill/Assets/AthenHill/` unless given.
Code facts were read from that tree; nothing was played or run.

## Decisions for Carl (defaults in brackets)

1. **What broke in the upgrade tutorial?** Two candidates (note 1). [Fix both.]
2. **R and Reset.** R is Gameplay `Reset`, which sends the player back to the gate. Take all on R
   is safe while the pop-up is open (gameplay input is off), but a second tap just after the
   pop-up closes would reset. [Move Reset to a held key (hold R 1 s) and use R for take all.]
3. **Free stuff on the first visits.** [Mira: a flask; Torr: a part; Vex: a nano cell; Linn: a
   medkit. Small, useful in the primer.]
4. **Tamsin's shop props:** Blender models (no credits) or Meshy from the icons, like the packs?
   [Blender for the stock items and shelving; keep the structural counter with bevels.]

## Per note

### 1. Upgrade tutorial and vice snapping (important)
**What the code shows.**
- Parts dropped on the pad, mats, tray, dish, cradle, bin, holster or roll snap in from anywhere
  (22 Nov fix, `AssemblySettings.snapSurfaces`). **The vise is not in that list.** Vise seats use
  the strict socket test: hold point within 5 mm and yaw within 20 deg of the approach pose, not
  flipped, and on release the pointer within about 30 mm of the approach line
  (`Assembly/AssemblyVerbs.cs:181, 299-352`, `AssemblyPart.cs:21`). Close but not square, the part
  shudders and is refused. No vise step in `steps.json` loosens it. Eight steps seat in the vise
  (clamp, pin, servo swap, pry turn, cut, strap, press fit, slide).
- The opening-pacing commit (505f30a1a, never played) splits the job at "Open the servo": if the
  servo and sheets are not in the pack or locker, the bench closes mid-job (`PauseForParts`). With
  today's loot window, parts left in a cache are not in the pack, so the bench keeps refusing.
- Brann's first-build steps do not fire `ActionDone`, so the tutor never counts them; the tutor
  lines for the moved `s0.salvage` steps were not regenerated.
**Fix.**
- Vise capture: a drop area like the pad. Over the vise jaws, a released part whose step seats in
  the vise pulls in and squares itself (generous position and yaw window, any flip corrected),
  with a visible ghost of the seated pose while carried and a click on capture. Keep the strict
  test only where orientation is the lesson (flag per step).
- Make the stage-2 pause read as a pause: Brann says what he needs and where to get it, the job is
  saved on the bench, a journal step and map marker point at the source, and coming back resumes
  at the same step. Count parts in a nearby loot cache as missing with a clear message.
- Tutor: count Brann's steps as done for the tutor and regenerate the lines for the moved steps
  (by hand: `build_instructions.py` is not safe to re-run blind).
- An Edit Mode test that plays the whole first build through, vise seats included, with real art
  axes (+Y), and a native run of the tutorial with real input.

### 2. Loot pop-up
Today `Loot/LootPanel.cs` shows the cache, the whole pack and a details column in the 1660 px
transfer modal. **Fix:** a compact pop-up (about 520 px) with the cache grid only, a weight/slots
line, a hover tooltip using the item details view, "Take all (R)", and "Inventory" which closes
the pop-up and opens the pack. Click takes one stack.

### 3. Take all on R
`LootPanel.cs:76` (`tKey`) and four strings. Plus decision 2.

### 4. Neural Targeting implant
Item `targeting_implant_mk1`, slot `implant_head`, needs Intellect 10 (start is exactly 10).
Cause not confirmed; likely the drop target: the loadout opens on SECONDARY and HEAD is only a
target on the IMPLANTS tab, and the pack's own loadout cells are not drop targets. Failures show
only in a small result label. **Fix:** dragging an implant or armour switches to its tab and
highlights valid slots; pack loadout cells accept drops; double-click or Equip on an item picks
its slot; a failed equip says why in a toast. Check Carl's save for his Intellect.

### 5. Drag shows the icon
The ghost is a text label (`CharacterLoadoutPanel.cs:589`). **Fix:** a 64 px icon ghost centred
on the pointer, for every drag (pack, hotbar, locker, loot, loadout).

### 6. Item details table
`ItemDetailsView` writes one text block. **Fix:** header; **SLOT** row; a stats table (one row
per modifier, plus weight, stack, value); a requirements table (stat, needed, yours) with unmet
rows red; for packs the CARRIES section from note 8; description and known uses below. Same view
in the pack, locker, loot tooltip and Mira's and Tamsin's counters (`MerchantPanel`).

### 7. Tamsin's idle
She plays `idle_248` (the only idle bought for her) with the default arm profile. **Fix:** as for
Torr today (`TorrIdlePass20261123`): fetch three or four calm idles on her rig (about 3 credits
each), compare in a sheet, install as `TamsinIdlePass20261123`, and add a softer arm entry in
`characters.json`.

### 8. Packs show what they carry
Data exists (storage, slots, carry, sockets, carry mounts) but the shop and pack panes show only
raw modifiers. **Fix:** a CARRIES block: storage, slots and carry with the difference from what you
wear; configuration (for example "MOLLE x4, frame, pouch"); built-in mounts; for pouches what they
hold and where they fit.

### 9. Tamsin's shop props
Only the packs and Tamsin are Meshy; the stock (medkits, nano cells, surge packs), magazine shelf
and screens, pack stand and cabinet are boxes and cylinders from
`art/field_supply_20261005/field_supply_interior.py`. **Fix:** decision 4, keeping the record's
anchors; LODs; captures at the counter.

### 10. Opening: who to talk to, and gifts
The "Meet the colonists" step guides to one NPC at a time, only on screen and within 60 m; the
compass has no city targets; nametags are all the same. Visits give nothing. **Fix:** a "!"
nametag on colonists still to meet, visible from further away; the tracked target on the compass
in the city; the guidance marker clamped to the screen edge when off screen; a `gift:` dialogue
action for decision 3.

## Order of work
1. Vice capture, stage-2 pause, tutor counting, full-build test (note 1).
2. Item details table and CARRIES block (notes 6, 8).
3. Loot pop-up, R, Reset hold (notes 2, 3).
4. Drag icon, implant equip (notes 5, 4).
5. Opening markers and gifts (note 10).
6. Tamsin's idle (note 7), then her props (note 9).
7. Compile check, Edit Mode, verify. Per the 23 Nov rule Carl runs the native checks himself from
   the build; build `batch-main-20261123b` for him.

## Status (23 Nov 2026, branch playtest-fixes-b)

Carl said "Yes, start" with the defaults. Built as `Builds/batch-playtest-b` (follow-up below: `batch-playtest-b2`); Edit Mode passes apart from the known
`APartHeldInPlaceWillNotComeAndShowsWhatHoldsIt`. Nobody has played it; no native checks run (Carl runs them).

- Note 1: Carl's save stopped at `s1.clamp` (seating the frame in the vise), not at the stage-2 servo pause, which
  is unchanged. The vise is a drop area (`AssemblySettings.snapSurfaces`, also the mould press), and a part taken out
  of the vise to go back turned (the servo) drops in once within 45 degrees. Folded in the paused bench-guidance
  round (`~/.local/state/ward-programme/bench-guidance-20261123/wip.patch`): parts square themselves over their socket,
  one misaligned fault per carry, red/green part marks, and the live cue line with a gauge (bottom right of middle,
  x 1000-1580 at 1080p, inside the band kept clear of the work). Instruction lines no longer say "the wheel turns it
  to fit"; the plug line says to press R. Test `TheFrameDropsIntoTheViseFromAnywhereOverIt`.
- Note 11 (filing, nanite glue): hold windows rise at 0.45x inside the green band (`holdBandSlow`); traced lines
  catch the pointer at 2x the tolerance (`pathCatch`, scored on the real distance) and the tool eases along
  (`pathFollow`); cues and a gauge for holds ("2 of 4") and lines (on/off the line).
- Notes 2, 3: loot is a 600 px pop-up with the cache only, facts in a tooltip beside the tile, Inventory (I) and
  Take all (R). Reset (back to the gate) is a 1 s hold of R; QA scripts updated.
- Notes 4, 5: the drag ghost is the item's icon; dragging equipment switches to its page and lights the slots it
  fits; double-click equips; a refusal is also a notice. Carl's save has Intellect 10 of 10, so the implant failed on
  the drop target, not the requirement.
- Notes 6, 8: `ItemFacts` table (SLOT, STATS, CARRIES, REQUIRES with unmet rows red, ITEM) in the pack, locker, loot
  tooltip and both counters. Packs show storage, slots, carry against what is worn and their socket configuration.
- Note 7: `TamsinIdlePass20261123`, idle 244 (sheet `art/playtest_fixes_20261123/tamsin_idle/`), 12 Meshy credits.
- Note 9: `FieldSupplyPropsPass20261123`, props in `art/field_supply_20261005/props_20261123/` (+60k LOD0 tris,
  reflection probe not re-baked, frame cost not measured).
- Note 10: gold "!" nametags on colonists still to meet (80 m); the tracked target pinned to the screen edge when off
  screen (400 m); first-visit gifts: Mira 2 field bandages, Torr 3 rivet stock, Vex a nano cell, Linn a medkit (not a
  flask: buying one is still a city-visit objective). Carl's current save has met all four, so he will not see gifts.

## Follow-up (23 Nov 2026, evening; Carl: "work on everything you suggested then commit")

- Torr is a man (Carl): AGENTS.md updated. Carl's own test run of the opening: OK.
- Servo pause: the notice now says where each missing part comes from (`AssemblySettings.partSources`: servos from
  the worker droids at the machine depot, scrap alloy, nanite residue) and, when one lies in a salvage cache left in
  the world, how far away it is. The order already returns to Gather with the depot marker; the job resumes at s2.
- Tutor: Brann's first-build steps complete instantly and the tutor follows the session's live next action and
  drops stale lines, so it does not fall out of step; covered by the new whole-job test rather than a code change.
- New test `TheWholeFirstBuildPlaysThroughOnTheRealBench`: the bot plays the whole first build on the installed bench
  art. It caught a fault in this round's smoother tracing: catching at 2x tolerance let the work run ahead of the
  pointer and the line then scored poor (the damper loop tuck went to its recovery). Now the loose catch only creeps
  1 cm when the pointer is stuck; the whole build passes.
- Open: in that recovery (`s5.damp.r`, ease the pinched lead), the servo's gimbal cradle covers the start of the line
  on the real art. Reached only after a poor tuck.
- Field Supply: no measurable frame cost (p50 within -0.17..+0.28 ms, controls the same;
  `unity/evidence/playtest_fixes_b/20261123/field_supply_ab/README.md`). cam_fs_counter at 20:30 is 48 fps on both
  builds (night lighting seen from inside, not this pass). Interior reflection probe re-baked with the original
  settings (previous bake in `art/field_supply_20261005/props_20261123/previous/probe/`).
- Fixed: the "!" nametags showed through walls (the sight check had been dropped for colonists still to meet).
