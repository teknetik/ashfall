# Playtest fixes, 23 Nov 2026: one-pass plan (not started)

Covers the 10 notes in `playtest-notes-20261123.md`. Base: `main` at 7b3c0af0a (everything
merged, build `batch-main-20261123`). Code facts below were read from that tree; paths are
under `unity/AthenHill/Assets/AthenHill/`.

## Decisions Carl needs to make (defaults in brackets)

1. **Reaper lethality.** One hit kills an unarmoured player, or two hits? [A lunge that does
   about 70 damage: two hits bare, about three with the vest. A pack of three is then lethal
   in seconds.]
2. **Item lock and selling.** Should a locked item also refuse to sell at a counter? [Yes.]
3. **Nest respawn timing.** How soon should the gate nest come back? [Two minutes, once you
   are 35 m away for 20 s.]
4. **Torr's pronoun.** Carl says "she"; the code comments call Torr "he". Is any dialogue or
   bark text gendered? [Follow Carl: she. Check the lines.]

## Per note

### 1. Torr stands stiffly
**What the code shows.** Torr plays Meshy library `idle_246`, the same clip as Brann's
working idle, and never anything else outside a conversation. Her arm-corrector override
holds her arms out (`abductionMin 13`, idle target 17) in `characters.json:190-203`, and
the 22 Nov README lists "Torr's arm stance" fixes as never committed.
**Fix.** Animate a calm counter idle on her current rig (Meshy library, a few credits;
candidates: the calm idle 244 she had in October, a lean or a hands-resting idle), and drop
or soften the override so the arms hang closer. Compare three idles in a capture before
choosing.

### 2. Bed marker on the map
**What the code shows.** A Home marker already exists once leased (`WorldMap.cs:101`,
`Shown()` line 135). It is a 6 px bronze square at the locker, so it is easy to miss.
**Fix.** Anchor it to the bunk, draw a bed icon at a readable size, label it "Home"
always, and add it to the compass and legend. If the bunk is Continue's wake point, say
so in its tooltip.

### 3. Shift-click in the home locker
**What the code shows.** Locker tiles select on click and move everything on double-click
or Shift+Enter (`StashPanel.cs:119-138`). There is no shift-click.
**Fix.** Shift-click moves the whole stack across (locker to pack or pack to locker),
respecting carry weight. Ctrl-click moves one. Update the footer hint.

### 4. Gate nest droids don't respawn after the primer
**What the code shows.** The primer's `Finish()` sets the depot nest to respawn every
240 s, but only once you are more than **55 m** away for **45 s** (`BermsTutorial.cs:140-149`,
`DroidEncounter.cs:129-141`). Close to the gate that rarely happens. The two first-contact
drones on the service road are only switched on by the primer step, so they never come
back.
**Fix.** After the primer, keep the depot nest respawning on a shorter rule (decision 3),
and turn the first-contact spot into a small repeat spawn of easy drones. Check that loot
and XP still follow the threat tiers: grey enemies give no XP, so make sure that is what
you want for an easy loop.

### 5. Oren walks oddly
**What the code shows.** Oren uses Pell's ordinary adult "Walking 2" clip. The pace slows
to 0.45× near each stop over 0.9 m, so the clip plays at about 0.43 speed (slow motion)
before every stop and at 0.78 at night. His route has a zero-length segment (waypoints 5
and 6 are the same) and corners turn late and sharply. The arm corrector also runs on him
with the default profile.
**Fix.** Remove the duplicate waypoint, shorten the slow-down, raise the minimum speed, and
widen the corner look-ahead. Then try an older-man walk that suits his 0.8 m/s route speed
(the elderly clip 553 was rejected before at 0.17 m/s). Judge it in a moving capture.

### 6. Item details in the locker (and the window width)
**What the code shows.** The normal inventory's details pane (`PackPanel.UpdateDetails`,
lines 561-600) gives price, description, equipment stats, uses, weight and stack. The
locker only has a one-line summary. The locker window is 1400 px wide (`max-width: 96%`),
and its footer hint does not wrap.
**Fix.** Pull the details pane into a shared component and use it as a third column in the
locker, then in the loot window (note 8). Fix the width: grids flex, the details column has
a fixed width, and the footer wraps. Check at 1920x1080 and 3840x2160. Your screenshot may
just have been cropped; the native capture will show.
**Stacking.** The code never splits one item into two cells. The cells that look the same
are different items sharing an icon: the quilted icon covers Padded Liner, Nanoweave Backing
and Med Dressing, and the metal icons cover 7–8 items each. The details pane will name them.
Distinct icons are a separate art task: noted, not part of this pass.

### 7. Right-click to lock items
**What the code shows.** The pack is a set of item quantities, with no per-cell state.
Right-click is only used on the hotbar strip.
**Fix.** A `lockedItems` list in the save (additive, still v4). Right-click toggles the lock
in the pack, the locker and the loot window, with a lock icon on the cell. "Store all",
"Store all salvage" and selling skip locked items (decision 2). Keyboard: L on a focused
cell.

### 8. Loot window
**What the code shows.** Pressing E on a droid's dropped cache takes everything at once
(`SalvageCache.Use`, `CraftingSession.Collect`). Scrap heaps, locked caches and burn salvage
roll straight into the pack after a timed search. Leftovers in a dropped cache stay there
for 10 minutes, and are not saved. **T is already used**: rifle ammo cycling
(`PlayerCombat.cs:421`), centring the map on its target, and tracking in the journal.
**Fix.** E on any loot source opens a transfer window (contents on one side and your pack on
the other, plus the details pane and locks). Click or shift-click to take, and **T takes
all**. T is free while the window is open, because gameplay keys are blocked then. Heaps
and locked caches: the timed search runs first, then the window shows what was found, and
anything left stays in a cache. Pack full: whatever doesn't fit stays put, with a message.
QA scripts that expect instant pickup (`check_next_level_enemies`, `check_burn_zones`,
rifle quest, crafting flow, vest bench, gunner separation, Steady Hands, `showcase_qa`) get
a "take all" step. The fast loot path stays for QA.

### 9. Scrap Reapers are no threat
**What the code shows.** Chase speed is 4.6 m/s, and a strike does 18 damage in a 2 m reach
every 1.7 s. Through the vest that is 14; with full kit, 7. A player running away simply
outpaces them.
**Fix.** Add a **lunge**: from 4–9 m, a 0.5 s crouch-and-glow tell, then a dash of about
5 m that hits for decision 1's damage. Dodging sideways during the tell beats it. Raise
chase to just under your run speed (to be measured from `PlayerMotor`) so retreating
doesn't simply work, and let the pack spread to cut you off (the flank value already
exists). Raise the basic strike to about 30. Re-tune against the level 3 balance: a modded
rifle and the basic armour set should still win, carefully. Update
`check_next_level_enemies` and add a check that a running player is caught.

### 10. XP gauge on the vitals pane
**What the code shows.** Level and experience exist (100 XP per level, 2 attribute and 10
skill points per level), along with a "+N XP" toast and a level-up notice. The vitals pane
has only Health and Nano rows.
**Fix.** A third, thinner row: "LV n", a bar for XP towards the next level, and "x/100".
When you level up, the bar flashes, and a "LEVEL UP: points to spend" badge stays on the
pane until the points are spent in the character panel. Make the pane taller
(`#identity`, including the `.small-window` size).

## Order of work (one pass, one build)

Code-only and save work first, art last, so a single Unity session covers it:

1. Shared item details component; locker third column and width; shift-click (notes 6, 3).
2. Item locks with the save field (note 7).
3. Loot window, its input and the fast QA path (note 8).
4. XP row and level-up badge (note 10).
5. Bed marker (note 2).
6. Nest respawn and first-contact repeat spawn (note 4).
7. Reaper lunge and tuning (note 9).
8. Oren's route and walk tuning (note 5); Torr's idle and arms (note 1), with Meshy
   animation on their existing rigs.
9. Edit Mode tests (new: locks save round-trip, loot transfer, lunge damage, XP bar maths).
10. One `-nographics` build. Native: city loop, range tutorial, home/journal, loadout,
    next-level enemies, burn zones, rifle quest, Berms expansion, new checks for the loot
    window, locks, XP row and Reaper catch. Captures of Torr, Oren (moving), the map and the
    locker at 1920x1080 and 4K. A/B frame time against `batch-main-20261123`.
11. Record (`art/playtest_fixes_20261123/README.md`, AGENTS.md rows), commit on a branch,
    and give Carl a build to play.

Machine rules as usual: one Unity or player job at a time, memory-capped scopes, and no
builds while Carl is playing.

## Not in this pass

Distinct icons for items that share one, the opening-hour pacing rework
(`opening-hour-pacing.md`), and the open items from the hero base.
