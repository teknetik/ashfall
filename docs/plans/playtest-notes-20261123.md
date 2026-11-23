# Playtest notes, 23 Nov 2026 (not started)

Carl's notes from play, to look at later. Nothing is built yet.

1. **Torr's stance.** Torr looks stiff behind the counter, "like she is about to jump over that
   counter". Make her stand more relaxed. Torr's model and idle come from the 22 Nov NPC
   rebuild (`art/npc_rebuild_20261122`), and the arm corrector (`characters.json`) may also
   play a part. Check her idle clip and her arm-pose override before re-rigging anything.
2. **Bed marker on the map.** Once the container home is leased, show the bed on the world
   map (M). Relevant parts: `WardHome`, the lease state in the save, and the world map
   markers (`WorldMapInstall20261119`). The bunk is also the respawn and Continue point, so
   the marker should match that.
3. **Shift-click in the home locker.** In the stash locker, shift-click an item to move it
   into the inventory (and probably the other way too). Relevant parts: `StashModel`, the
   stash/pack UI drag code in `PackPanel.cs`.
4. **Depot nest droids don't respawn.** The basic droids at the nest by the West Gate stay
   dead after the tutorial, so the player has to go further into the Berms for easy salvage.
   Decide whether the nest should respawn after the primer (on a timer, or on sleep or
   reload), and check how the encounter's respawn rules treat the primer nest. This ties into
   the opening-hour pacing ideas (`opening-hour-pacing.md`), which want an easy loop close
   to the gate.
5. **Oren's walk.** Oren "walks really weirdly". Oren is one of the 20 Nov residents
   (`art/ward_residents_20261120`): a Meshy rig with a library walk, plus `AmbientWalker`
   work stops that ease the speed in and out. Not rebuilt in the 22 Nov NPC pass. Check for
   foot sliding (clip stride against route speed and easing) and for the arm corrector's
   effect on the walk.
6. **Item details pane in the home locker.** When the pointer is over an item in the locker
   transfer window, show a third pane with the item's stats and description, as the normal
   inventory does. At the moment only a one-line summary appears under the grids ("Biogel
   Ampoule · 2 in your pack · 0.18 kg each · salvage").

   Also seen in the same screenshot (Carl did not raise these):
   - The locker window is wider than the screen at that size: the HOME LOCKER grid and the
     "Store all salvage" button are cut off on the right. The details pane will need room, so
     the layout has to be fixed anyway.
   - Matching items in the pack are not stacked (the two quilted pads and two parts crates
     show as separate ×1 cells). They may be different items with the same icon; check.
7. **Lock items in the pack.** Right-click an item in the inventory to lock it, so "Store
   all" and "Store all salvage" in the home locker leave it in the pack. Needs a visible lock
   mark on the cell, right-click to toggle it off, and the locks kept in the save (additive
   field, like the hotbar order). Decide whether a lock also stops selling it at a counter.
8. **Loot window.** Looting a crate, cache, scrap heap or droid should open a transfer window
   (like the home locker) to choose what to take, instead of taking everything at once.
   **T** takes all. Reuse the locker's transfer UI and the item details pane from note 6.
   Things to check when building: what happens when the pack is full or over weight (leave
   the rest in the container and keep it there?), whether a container keeps what was left
   (save field), T not clashing with an existing binding, keyboard and controller access, and
   the quest checks that loot by interaction (`check_next_level_enemies`, rifle quest, field
   orders) and expect instant pickup.
9. **Scrap Reapers are no threat.** Tough to kill, but too slow to catch the player: Carl took
   on about 8 with no real challenge. If they do catch you it should be close to instant death.
   So they need to close distance, not just hit harder: more speed or a gap-closer (a lunge or
   charge with a readable tell), possibly packs that cut off the retreat, and a melee hit that
   is lethal or nearly so against the basic armour set. Keep it fair: a clear wind-up the player
   can dodge, and threat tier/level still shown (red). Re-run the balance numbers in
   `art/next_level_20261002/enemies` and `check_next_level_enemies` (42/42) after.
10. **XP gauge on the vitals pane.** Add an experience bar to the health and nano pane, and
    show clearly when a new level is reached (the gauge, plus a mark that stays until seen).
