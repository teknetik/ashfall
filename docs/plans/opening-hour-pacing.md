# Opening hour pacing — ideas (not started)

Started 23 Nov 2026 from Carl's note: about 5 minutes of tutorial, then about 20 minutes
of upgrading the pistol. Discussion only; nothing is built. Land after the 23 Nov
consolidation (`ward/integrate-20261123`) so it doesn't fight the merge.

## Problem

After the primer, the field orders go Steady Hands → Keep the Charge → Bore It True →
Foreman → Mark II back to back. Each one teaches a new crafting layer (salvage, refining,
intermediate parts, fitting), so the player gets the whole bench system at once and
spends the time going between the bench and the Berms with no story reason to.

## Carl's idea

At the end of the depot nest the player loots a **broken pistol**. Brann strips it down
and sends them out for one specific part, which is about 5 minutes. Back at the bench,
then the next part. The armour orders and a few side quests (medkits etc.) are mixed in.

## Carl's direction (23 Nov 2026)

- **Interactive weapon crafting stays and is central to the game.** The mistake was asking
  for 20+ minutes of it at the start. Keep the code and the workflow: bench, timed crafts,
  salvage, refining, intermediate parts, mods, the field-order data. This is a **content and
  pacing** change, not a rewrite of the system.
- **Mix the activities.** Break all play into four kinds and never run more than two beats
  of the same kind in a row:
  - **Action**: fights, elites, defending something.
  - **Explore**: finding a site, a cache or a route; the world map; discovery.
  - **Lore**: people, dialogue, terminals, Linn, notes, the city's life.
  - **Build**: bench work, crafting, fitting, and later settlement work.

## Proposed shape (v2)

Rules: each beat is about 5 minutes, adds **one** new verb or system and carries an
activity tag. Alternate between the city and the Berms. Every pistol beat must change
something the player feels: it fires, it hits harder, it reloads less often.

| # | Beat | Kind | Teaches | Reuses |
|---|---|---|---|---|
| 0 | Primer on the range with a **Warden loaner** pistol; first contact; the depot nest | Action | Move, shoot, loot | Range tutorial, first contact, depot |
| 1 | The nest drops a **dead scavenger's broken pistol**. Ossa takes back the loaner ("range kit stays on the range") and tells the player who the scavenger was | Lore | Loot with a story | Depot nest loot table |
| 2 | Brann **strips it on the bench**. It shows the grip, barrel and cell slots, and the firing servo is missing. Fetch one servo, then Brann fits it as one timed craft. **The gun fires** | Build | The bench, a single fetch | Steady Hands servo, now a repair, not a mod |
| 3 | City breather: buy the Field Vest from Mira; Tamsin's **medkit errand** (run medkits out to Ossa's post, keep two); meet Linn | Lore | Buy, hotbar healing | Field Supply, Mira's stock, Linn's lore lines |
| 4 | Find the scavenger's camp on the map (a lead from beat 1): their notes and a stash that holds the **cell** part | Explore | Map, discovery radius, setting the pack down (below) | Keep the Charge, now one found part plus one craft |
| 5 | Fit the cell; **Warden Kit: Helm**, the first armour order, given after the player has taken damage | Build | Armour crafting | Warden Kit orders |
| 6 | Pistol part 3: **barrel** (Bore It True), the barrel blank held by a droid pack | Action, then Build | Refining | Bore It True |
| 7 | Side: **Oren's water run** or **Pell's tally crate** (deliver salvage to the dock, which teaches selling) | Lore | Selling, the city's people | Residents (no quests yet) |
| 8 | **Depot Foreman**: end of act 1, gives the relay key | Action | Elite fight | Foreman |

## Backpack as a set-down forward base (Carl, 23 Nov 2026)

The new pack ladder (`ward/back-loadout-20261122`, not merged yet) makes the character
bulky. That's acceptable. Idea: **setting the pack down** turns it into a small forward base,
and doing so is always optional.

- **Pack worn:** full carry and hotbar access as the back-loadout rules give it; slower and
  less steady (sway and spread).
- **Pack set down:** the player is faster and steadier (less sway, tighter spread) but only
  has what the belt and holster carry. The pack on the ground is a **FOB**: open it to swap
  items, restock pouches, maybe stash salvage. It's marked on the compass and map.
- Fits the beat mix: set the pack down before a fight (Action), go back to it to sort loot
  (Build), lose it if you wander too far (Explore tension).

Open design questions:
1. Is it safe on the ground, or can droids or scavengers raid or knock it over? Risk adds
   tension, but losing a pack early feels bad. Possibly risk only in later zones.
2. Is there one dropped pack at a time? (Yes, I'd say.) Does it despawn, or warp back to the
   home locker after N minutes or on logout?
3. Does it do more as you upgrade it (a Warden Patrol Pack with a beacon, a small
   respawn/heal point, a charge for nano cells)? That would make the pack ladder matter
   beyond carry weight.
4. Survival later: food and water live in the pack, so a dropped pack ties into that.
5. The bonuses should be visible (HUD, stance, sway) so players learn the trade without a
   tooltip.
6. Animations: set down and pick up (a short kneel), the pack's model sitting on the
   ground, a prompt.

Act 2 (optional and in parallel, not gated): Mark II, Long Arm (rifle), Plate Carrier,
the remaining kit pieces (bracers, gloves, legs), Field Supply magazines and pack upgrades.

## Smaller levers, whichever shape we pick

- Early recipes need at most one intermediate step. Mark II and the rifle keep the deep trees.
- Brann's dialogue explains each step in one line ("Barrel's pitted. Find me a bore blank").
  No reading of recipe trees in the opening.
- Put the needed part's source on the map and compass (tracked mission marker), not
  "search the Berms".
- Drop part rates high on the first run of a beat; bad-luck protection already exists.
- Measure: time each beat on a QA run and on Carl's save. Target is about 5 minutes, and
  none over 8.

## Open questions for Carl

1. Primer weapon: a Warden loaner that gets handed back (recommended), or does the player
   go into the primer unarmed or with melee?
2. Is the player **unarmed** between the nest and Brann's repair? (About a 2-minute walk
   in the city. Fine in my view.)
3. Should act 1 hard-gate the Foreman behind beats 2–6, or leave it open?
4. Which side quests: medkits (Tamsin), water (Oren), dock tally (Pell), something for
   Nadje? Two or three is enough for the opening.
5. Does the broken pistol need its own model (a damaged variant of the scrap pistol)?

## Touches when built (for scoping)

`WardFieldOrders.asset` (reorder and simplify), `WardCrafting.asset` (shallower early
recipes), depot nest loot, Brann, Ossa and Tamsin dialogue, primer end state (loaner
removed), save migration for players mid-chain, quest checks (`check_rifle_quest.py`,
range tutorial), possibly a broken-pistol mesh variant and the bench strip-down view.

## Build log

### Phase 1: re-paced act 1, code and data (23 Nov 2026, branch `ward/opening-pacing-20261123`)

Defaults I picked without Carl's answers to the open questions (any can be overruled):
- The player **keeps the range pistol**. The broken pistol is a parts donor for the first upgrade, not a weapon to
  repair, so nobody is ever unarmed and no weapon code changes.
- The Foreman stays gated, as before: it is order 7 of 13.
- The side errand is **Tamsin's medkit crate to Ossa**. The residents (Oren, Pell, Nadje) can't be talked to yet, so
  their errands go to phase 2.
- No new broken-pistol model; it uses the pistol icon.

What changed (data patch `art/opening_pacing_20261123/apply_data.py`, re-runnable):

| # | Order | Kind | What changed |
|---|---|---|---|
| 1 | Steady Hands | Build | Starts with the **Scavenger's Broken Pistol** in the pack. **Brann first** (he strips it and names the part), then fetch one servo. No more showing the servo to Ossa. Recipe: broken pistol + servo + 2 scrap alloy + 2 nanites (was 5 nanites). The 81-step hand bench job and the judged test string are unchanged. |
| 2 | **Med Run** (new) | Lore | Collect Tamsin's crate at Field Supply, carry it to Ossa. Reward: 2 medkits, 15 credits. |
| 3 | Keep the Charge | Build | One craft: 2 capacitors + 2 scrap alloy (was coil, then core, then cell). |
| 4 | Warden Kit: Helm | Build | Moved up; teaches plate pressing. |
| 5 | Bore It True | Build | 1 plate + 2 scrap alloy (was 2 plates + a coil). |
| 6 | Nothing Off the Shelf (vest) | Build, Action | Moved after the helm. |
| 7 | Depot Foreman | Action | End of act 1 (was order 11). |
| 8+ | Bracers, Gloves, Leg Plates, Long Arm, Plate Carrier, Mark II | | Act 2, unchanged. |

Code (no crafting code removed):
- `FieldOrder`: `startItems`, `reportFirst`, and a new **Deliver** goal (`pickupFrom`, `pickupBrief`, `pickupGuidance`,
  `deliverQuantity`); `OrderStage.Pickup` and `Deliver`; save fields `pickedUp` and `delivered` (additive, still v4).
- Guidance key `npc:<id>` points the marker at a colonist, so errands need no scene markers.
- The journal shows the report-first and errand steps.
- The coil and charge-core recipes and the identify mechanism stay in place for later content.

Still to check in phase 1: Edit Mode tests, then one build and the native checks (city loop, range tutorial, rifle
quest, Steady Hands), then a timed walk through act 1.

### Phase 2 (in progress, 23 Nov 2026)

**Bench job audit** (counted from the job assets; time per action is a guess until Carl plays it):

| Job | Steps (required) | Hand actions | At ~5 s an action |
|---|---|---|---|
| Stabilised Pistol Grip (Steady Hands) | 81 (65; 14 recovery, 2 optional) | 213 | about 18 min |
| Field Vest (Nothing Off the Shelf) | 35 | 119 | about 10 min |
| Vest service (repair) | 6 | 16 | about 1 min |

The grip job alone explains most of the 20 minutes. Phase 2 splits it at "Open the servo": the first visit (lay out,
strip the pistol) comes before the servo fetch, the rest after it, so neither sitting is much over 10 minutes and the
fight for the servo sits between them. I have not cut any steps: Carl likes the hands-on build. If it still drags after his
playtest, the next levers are (a) Brann does "Lay out the job" and "Test it" for you on the first build, about 40 actions,
or (b) a shorter first-build variant of stage s3 "Work the parts", the longest stage (lines 3428-5911 of the asset).

**Done, installed and checked in Edit Mode** (23 Nov 2026, afternoon; no gameplay testing: Carl plays it):
- The Steady Hands bench job is split at "Open the servo". The job opens with the broken pistol alone; the player lays out
  and strips it; at s2 the bench takes the servo, alloy and nanites from the pack or locker, or says what it is waiting
  for and keeps the job. Steady Hands then goes back to Gather (the depot's servo) and returns to Fabricate when the parts
  are there. Brann has a caption-only line for the first visit (`steady_strip`).
- Scene (`OpeningPacingPass20261123`, verify clean): the residents are talkable (11 talkable NPCs); the scavenger's camp
  is at (-160, 35), 108 m from the gate by the north-west Warden trail; the pack forward base is on the session; the
  primer's last line sends the player to Brann (its Berms directions are kept).
- Edit Mode: 764 of 765 pass. The one failure (`AssemblyBenchTests.APartHeldInPlaceWillNotComeAndShowsWhatHoldsIt`)
  also fails on a clean `main` checkout (7b3c0af0a, run 23 Nov 2026 through `pacing-20261123/maincheck.sh`: 20/21 in
  `AssemblyBenchTests`, the same test failing), so it predates this work.
- Voices: 22 of 29 new or changed lines voiced before ElevenLabs was put on hold; the list of what is left is in
  `docs/plans/audio-to-regenerate-20261123.md`.

- **First-build trim (phase 2 item 2).** On the player's first hand-built grip only, Brann does 16 repetitive steps
  himself, shown on the bench with a caption: 50 of the 192 required actions (26 %). No step teaches a verb the player
  hasn't already used by hand (a test checks this). Every later build plays all 192, and none of it is a timer (Carl,
  21 Nov: "no auto assemble for anything ever"). His steps leave the quality grade unchanged and are kept in the save.
  The list and captions are in `steps.json` `firstBuild` (for example s1.scales, the tray, s2.board, s2.trunnion,
  s4.open, s5.start, s6.screws, s6.cell). With the split, the first build is about 142 hands-on actions over two sittings.
- Edit Mode after the trim: 769 of 770 (the one failure is the same pre-existing one).

**Earlier list (code and data):**
- The scavenger's camp (Explore), a new order 2: find the camp in the Berms (a map site, no fight), search the
  scavenger's kit. You get the notebook (the goal) and two micro capacitors, which is exactly what Keep the Charge needs next.
  The spot is chosen by the installer: flat, empty, 70-170 m from the West Gate, at least 35 m from any droid encounter.
- Side errands that run alongside the main chain (`FieldOrderSet.errands`), each opening after a main order:
  Med Run (Tamsin to Ossa, after Steady Hands), Water for the Dock (Oren to Pell, after Keep the Charge),
  Node 07 Manifest (Pell to Mira, after the helm) and Word from the Karaveen (Nadje to Linn, after the vest).
  Errands show in the journal and can be tracked, and they are saved in the order state.
- Nadje, Pell and Oren can be talked to: they get dialogue, and their walk pauses while you talk to them.
- The pack forward base: G sets the worn pack down outside the walls (in reach: G or E picks it up). While it is down,
  the pack's load stops slowing you, you get +8 % speed, and your shot cone is 25 % tighter. Nothing more goes into the
  pack until you are beside it again. It is a marked site on the compass and map. If you walk into Ward without it, a
  Warden brings it in. Saving or loading puts it back on (its place on the ground is not saved).
- The changed and new lines are being voiced (subagent; same voices as before).

**Act 1 now:** Steady Hands: Brann strips the pistol (Build) → a servo from the depot droids (Action) → the grip
finished at the bench (Build) and the test string (Action) → Scavenger's Camp (Explore) → Med Run (Lore, side) → Keep the Charge (Build) → Water for the Dock (Lore, side) → Helm (Build)
→ Bore It True (Build) → Manifest (Lore, side) → Vest (Build, Action) → Foreman (Action) → Karaveen letter (Lore, side).

### Phase 2 plan as written (kept for the record)

1. **Split the Steady Hands bench job across two visits.** The "Strip the pistol" stage (s1) runs on the first visit,
   with the broken pistol. The job stays open on the bench while you fetch the servo; s2–s7 run on the second visit.
   This needs bench code, so it can pause at a stage that waits for an input.
2. Time each order with a QA walk and trim any hand-built bench job over about 5 minutes for its first build (a shorter
   first-build path, with the full one kept for later builds).
3. The scavenger's camp (Explore): a site in the Berms, found on the map, with notes and a stash. Scene work.
4. Resident errands (Oren's water, Pell's dock tally), which needs talkable residents.
5. Side orders that run alongside the main chain (act 2 is linear today).
6. **Pack set-down forward base** (after the back-loadout rules are seen in play).
7. Voices: 22 of 29 new or changed lines voiced; ElevenLabs on hold (Carl, 23 Nov 2026), so the other 7 stay caption-only.
