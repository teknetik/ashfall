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
