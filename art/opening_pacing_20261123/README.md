# Opening-hour pacing (23 Nov 2026)

Carl: the opening was about 5 minutes of tutorial, then about 20 minutes of upgrading the pistol. Keep the interactive
weapon crafting (it is central to the game) but break play into a mix of **action, explore, lore and build**. Plan and
build log: `docs/plans/opening-hour-pacing.md`. Branch `ward/opening-pacing-20261123` (worktree `~/code/ao2-pacing`).
Nothing in the crafting system was removed.

## What a new game plays like now

| # | Beat | Kind |
|---|---|---|
| 0 | Primer with the range pistol; the depot nest. Ossa's last line: a droid was dragging a dead scavenger's pistol, take it to Brann | Action |
| 1 | **Steady Hands**: Brann first (the broken pistol is in the pack). The bench job opens with it, and you lay out and strip the pistol. On this first grip Brann does 16 repetitive steps himself (50 of 192 actions, captioned); later builds are the full job | Build |
| 1b | The job waits at "Open the servo": fetch a servo from the depot's worker droids | Action |
| 1c | Back at the bench: finish the grip, then the judged test string at the range | Build, Action |
| 2 | **The Scavenger's Camp**: find it in the Berms (a map site), search the kit for the notebook and two capacitors | Explore |
| side | **Med Run** (opens after Steady Hands): Tamsin's crate to Ossa, two medkits | Lore |
| 3 | **Keep the Charge**: one craft (2 capacitors + 2 scrap alloy) | Build |
| side | **Water for the Dock** (after Keep the Charge): Oren's cans to Pell | Lore |
| 4 | **Warden Kit: Helm** (teaches plate pressing) | Build |
| 5 | **Bore It True**: 1 plate + 2 scrap alloy | Build |
| side | **Node 07 Manifest** (after the helm): Pell's slate to Mira | Lore |
| 6 | **Nothing Off the Shelf** (vest at Torr's bench, proof post) | Build, Action |
| 7 | **The Depot Foreman** | Action |
| side | **Word from the Karaveen** (after the vest): Nadje's letter to Linn | Lore |
| 8+ | Bracers, Gloves, Leg Plates, Long Arm, Plate Carrier, Mark II (act 2, as before) | |

Outside the walls, **G** sets the pack down as a forward base. You move lighter (no pack load, +8 %) and your aim is steadier (cone ×0.75). Nothing more goes into the pack until you are back beside it. It is a compass and map site; E or G picks it up.

## Pieces

- Data: `apply_data.py` (idempotent; re-run after other passes rewrite the catalogs or orders). Items: scavenger's
  broken pistol, field supply crate, ration water cans, Node 07 manifest slate, Karaveen letter, scavenger's notebook.
  Loot table `loot_scavenger_camp`. Orders reordered; `order_scavenger_camp` added; the errands under `errands:`. NPC
  definitions `npc_nadje`, `npc_pell`, `npc_oren`; new nodes for Brann, Tamsin, Ossa, Mira, Linn. Input action
  `Gameplay/PackDrop` on G.
- Code: `FieldOrder` start items, report-first, the Deliver goal and errands (`FieldOrderSet.errands`, `availableAfter`);
  `OrderStage.Pickup`/`Deliver`; guidance key `npc:<id>`; dialogue condition `errand:ID[:Stage]`; journal errands;
  `NpcAgent` + `AmbientWalker.HeldByConversation` (walkers can be talked to); `PackDrop` (+ hooks in `Expedition`,
  `PlayerCombat.SteadyScale`, `PlayerGearVisuals.SlotHidden`); the bench split (`CraftIngredient.stage`,
  `CraftingModel.AssemblyWaitingFor`/`TopUpAssembly`, see the bench subagent's notes below).
- Scene: `Editor/OpeningPacingPass20261123.cs`, steps `residents`, `camp`, `fob`, `primer`, `verify`, and
  `rollback`, `camp-rollback`, `fob-rollback`. The `primer` step has no rollback of its own: the previous line is in
  its `primer.json` report.
- Voices: `voices/` (subagent; ElevenLabs, same voices as the characters already use).

## Defaults the agent chose (Carl can overrule)

- The range pistol stays yours. The broken pistol is a parts donor for the first upgrade, so you are never unarmed.
- The Foreman stays in the chain (order 7 of 12).
- The pack's place on the ground is not saved: a load puts it back on.
- Old saves are not migrated beyond what the order code already does (Carl, 22 Nov: "Don't worry about old saves").

## Not done or not checked

- No gameplay testing (Carl plays it). Nothing here has been seen running in the game.
- The camp spot was picked by the installer's grid search, and nobody has looked at it. Props are street-dressing pieces.
- Packing animations (set down, pick up) and the worn pack on the ground: the ground model is Field Supply's rucksack
  whatever pack is worn.
- While the pack is down, hotbar items in pouches on the pack are dimmed and do not work; belt kit does (`CarryMounts.SlotSetDown`).

## Voices: stopped (Carl, 23 Nov 2026: "dont use elevenlabs at al right now")

22 of 29 lines were voiced before that, using 1,476 credits (133 left on the account). The other 7 lines stay caption-only:
Ossa's start lines for Keep the Charge, Bore It True and Med Run, and the completion lines of the four errands. Do not
run `voices/voice_lines.py --generate` or `--retake` until Carl says ElevenLabs can be used again.
