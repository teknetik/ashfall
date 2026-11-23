# Outer Berms burn zones: design

22 November 2026. Branch `ward/burn-zones-20261122`. Layout source: `layout.py` -> `layout.json`.
Coordinates, interactions, hazard numbers and encounters: [TABLES.md](TABLES.md).

## 1. Fiction

Burn zones are the factory districts that burned when Tir's industrial network failed in the Fall. They sit in the
Outer Berms, in sight of Ward's watchtowers. They are fuel lines, pump yards and a nanofabrication works. They are
not bunkers, there was no bomb and there is nothing nuclear: the gradient is nanotech contamination.

| Use | Never |
|---|---|
| the Fall, feral line droids, feedstock, bloom, fuel line, Wardens, scavengers, Karaveen, Brann's bench | nuclear, fallout, Geiger, vault, bunker, mutant, a war as the cause |

"Berms scavengers" are the "desperate scavengers" of lore.md, not a new faction. Hounds are dogs that went wild when the settlements fell, some of "the planet's
deadly ecology". Neither explains why Tir is isolated.

## 2. The loop

1. **Leave Ward.** The HUD shows load, treatments and what is at risk.
2. **Read.** Each pocket has a landmark, a Warden warning post and three grounds you can tell apart by eye.
3. **Commit.** Choose the long clean route or a short dangerous one. Inspect before you work.
4. **Extract.** Working is slow and loud. It knocks pieces loose, which are lifted one at a time at their real weight.
5. **Decide.** Heavy pieces slow you, break weak spans and fill the pack. Treatments do not refill out there.
6. **Come home.** Ward clears the dose and refills treatments. Brann's bench turns raw lumps into parts.
   Die out there and what you carried is gone.

Tense, readable scavenging comes before spectacle: one landmark per pocket, small fires, no explosions unless the
player causes one.

## 3. Layout rules

- **The Cinderline** (tier 2, 81 m from the gate) teaches. The flare stack is seen from the West Gate, the fuel line
  is a handrail through the yard and every hazard kind appears once at a survivable size.
- **The Bloomworks** (tier 4, 291 m out) tests. Concentric contamination round a burst vat. Value rises toward the
  middle and the way out is always the way you came.
- The first route of each pocket touches no fire, heat, gas or seep. `layout.py` fails if it does.
- The way out is visible from every reward. No entry opens into a hazard or a spawn.
- An interaction about every 8-10 m, about 20 per 45 m pocket.
- Reward follows risk: edge = loose common parts; hazard band = heavy raw parts; across a span or in the core = the
  best piece; jammed locker = after the pocket is quiet.

## 4. Interaction list

| Action | Input | Rule | Feedback |
|---|---|---|---|
| Inspect from range | hold Z on it for 0.7 s, up to 16 m | free and safe; no damage or state change | card with the read and this sortie's condition; a short label stays on it |
| Inspect salvage | first E | work is not offered until inspected | card with pieces, weight, seconds, how loud, and whether it fits the pack |
| Work | hold E | release, step away, get hit or open a menu and it pauses with progress kept | the part shakes and shifts, sparks or dust, verb sound, progress bar, noise |
| Break free | work completes | pieces drop and tumble on the ground | a thud per piece |
| Lift | E on each piece | enters the pack only if it fits; otherwise it stays in the world | weight in the prompt, load bar moves |
| Force a locker | hold E | only while the pocket is quiet | loot table into the pack, overflow left as a cache |
| Read the post | E at the Warden post | the pocket's warning and its three reads | notice and journal log |
| Treat | hotbar medkit | 3 a sortie outside Ward; contamination lowers the heal ceiling | counter, refusal says why |
| Process | Brann's bench | raw part + extras -> existing part | existing timed fabrication |

## 5. Hazard rules

Numbers live in `layout.json` `rules` and are serialized in the scene.

| Hazard | Read before commitment | Cost | Counterplay |
|---|---|---|---|
| Heat | shimmer, bare metal, ash blown clear | gauge +22/s at full, hurts from 70 (3-8/s) | put steel or masonry between; leave and it cools 14/s |
| Residual fire | flame or coals, light, crackle | 14/s, then burns 4/s for 3 s | go round |
| Fuel jet | pilot, soot fan, 1.4 s hiss | 22/s while live | cross on the count |
| Gas | stained grate, ochre cloud, hiss | 6/s while venting; a shot or flame lights it: 34 in 5 m | wait it out, or light it under a droid |
| Nanite gradient | teal glitter, amber crust, black glass | dose 0-100, stays until Ward; each 25 takes 12 % off the heal ceiling; at 100, 4/s | stay shallow; crust in the pack keeps dosing |
| Unstable span | level / sagged with cracked welds / hanging with dust | drops with you on it: 22 | inspect; weak holds a stated carried weight |
| Unstable overhead | tight / cracked sag / torn rebar with steady dust | 1.3 s of creak and grit, then 38 | inspect; do not work under a failing one |

- Every hazard has a visual tell that works without the HUD or sound, at 12 m, by day and at 20:30.
- Colour never carries a read alone: each state also changes shape or motion.
- Reduced Motion keeps the tells and removes shimmer, shake and most particles.
- The condition of unstable pieces is rolled once per sortie from a saved seed, so it is inspected and not memorised.
  It does not change while the player looks away.

## 6. Threats

| Faction | Who | Behaviour |
|---|---|---|
| Feral droids | worker, drone, gunner, lancer (existing prefabs) | hold the yard and the valuable middle, call the pack |
| Wildlife | cinder hound, a lean, scarred feral dog gone wrong in the burn | hunts as a pack: circles, flanks, fast and fragile; immune to EMP |
| Rival scavengers | gun and blade | warn first and give a few seconds to leave their claim; shot at, they fight at once; immune to EMP |

A pocket is **cleared** when all three groups are down. It reads "quiet for now": the locker can be forced, the
hazards stay and responders keep arriving on a timer from outside sight. Noise (work, shots, gas) brings one sooner.

## 7. Stakes

| On death west of the wall | |
|---|---|
| Lost | everything in the pack: salvage, parts, consumables, ammunition, spare gear; worn armour; the rifle with its fitted mods; upgraded packs and fitted pack and armour upgrades |
| Kept | credits, XP and skills, schematics, the home locker, the body's implants, the issue pistol with its mods, the issue backpack, Field Toolkit, key items, a weapon left on Brann's bench |
| So nobody is stranded | a lost one-time story part drops again; the starting scrap coil is kept until the city-visit sale is done; the issue backpack is put back on |

Three escapes are closed:
- **Quit and Continue** resumes where you stood outside Ward, with that health, dose and treatment count.
- **R** outside Ward steps back to a recent safe footing instead of teleporting to the gate.
- **Re-entering the gate** does not re-roll or restock a pocket inside 180 s.

Limited healing: the body's own recovery (8/s after 5 s unhurt) stops at 35 % outside Ward, so anything
above that takes one of the three treatments. Ossa's primer keeps full recovery outside the pockets, because a new
colonist has no medkits yet.

Carrying: from 70 % of the weight left for a pack (capacity less worn gear), speed falls to 78 % at full. Sprint
still works, worn armour alone never slows anyone, and weak spans weigh the pack. Pickups respect weight and slots.

Menus stop fires, fuses, cycles and recovery alike. The Lattice carries a clean run home, but not contamination or raw
burn-zone salvage, and a jump does not refill treatments. If R has no footing left it offers a Warden rescue on a
second press, which costs what a death costs. Implants are fitted only inside the walls.

## 8. Salvage and crafting

Pockets pay in existing parts (Damaged Servo, Scrap Alloy, Nanite Residue, Copper Filament, Micro Capacitor) and in six
raw forms which are worth carrying because they process into more of them. They are Berms parts, not counter salvage: they go to Brann's bench or the home locker, and no trader buys them.
Each carries a `process:*` verb tag
(strip, smelt, purge, press, open) so a hands-on bench job can take over its timed recipe later without changing ids.

## 9. Art direction

**One sentence:** orange lives low and small inside a cold grey field, and the desert round it stays warm sand.

| Region | Albedo (sRGB) | Surface |
|---|---|---|
| Ash | #8C8A86 to #6B6A68 | matte, fine, gathers on tops and in lee corners |
| Char | #1E1C1B | cracked, dead matte |
| Burnt steel | #3A3836 with rust #6E3B22 and heat-tint straw to blue near sources | scaled, bent |
| Melted alloy and slag | #4A4744 | rounded runs, sags, puddles frozen on the ground, semi-gloss |
| Concrete | #77716A, soot above openings | spalled, rebar showing |
| Ember and fire | emission #FF6A1E to #FFC27A | never more than about 5 % of the frame |
| Bloom | glitter #4FB7AE, amber #B8792E, glass #0B1112 with crystal | three distinct textures |
| Warden paint | hazard ochre #C9A13A, worn | hand-painted bars and symbols |

- **Silhouette:** leaning stack, split tower, bowed frames, sagged pipe. Nothing melted is straight and nothing
  standing is plumb. No untouched boxes.
- **Storytelling:** damage radiates from the sources. Paint survives only on faces turned away from them. Pipe bends
  toward the heat. Wear at hinges, flanges, handholds and drag paths.
- **Join to the Berms:** the last 6-8 m of each pocket is ash streaked downwind (toward ENE) into untouched Berms
  ground. Sandstone, scrub and sand colours of the bowl are not changed. Sand drifts bury the outer feet of ruins.
- **Scale:** 1.8 m person, 2.4 m doors, 0.9 m rails, 0.15-0.5 m pipe, 1.6 m walkways.
- **Air:** ash drifting down and sideways inside the pocket, embers rising only from sources, heat haze only over heat
  sources, a local cool grey grade blended by distance. It must not flatten the long view.
- **Cost:** two shadowless fire lights per pocket plus emissive and the existing light budget. Everything culls and
  parks beyond the pocket. Target within +1 ms p50 outside the pockets and 60 fps average inside at High 1080p.

## 10. Scene contract

`Outer Berms/Burn zones/<zone>/{Structures, Hazards, Salvage, Threats, Atmosphere}` plus the review cameras
`cam_bz_*`. The pass is additive and re-runnable; it moves no existing site, spawn, route or collider. Structures are
authored in Unity zone axes with their origin on the ground at their `at` point, yaw 0.
