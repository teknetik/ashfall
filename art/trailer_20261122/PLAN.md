# Ashfall trailer v3 — plan (22 Nov 2026)

Status: **plan only, nothing generated or spent.** Waiting on Carl's go and three decisions (end of file).

## Pitch

**"The wall that has never been allowed to fall."** About 2 min. A lore-led cold open in generated
concept art tells the Fall in under 40 seconds, then hands over to real gameplay of Ward and the
Outer Berms. The voice is Linn, the elder who remembers the Fall, so the trailer and the game share a
narrator. It ends on the player stepping through the West Gate into the Berms.

Rule for the cut: **every mechanic shown is real game footage**; fal art is used only for history the
game cannot show (the corporate era, the Fall, the first Tube delivery). Each fal shot is labelled
in the edit list so nobody mistakes it for the game.

## Structure (≈ 2:05)

| # | Time | Act | Picture | Source | Voice (Linn, VO) |
|---|---|---|---|---|---|
| 1 | 0:00–0:08 | Cold open | Black. Desert wind. A single Tube node hum. Slow push on Tir from orbit, a dead corporate station drifting. | fal still → Kling 3 Pro | — |
| 2 | 0:08–0:22 | The company world | Fabrication halls, ore conveyors, a Quantum Tube node flaring as goods vanish. Faded corporate sigil. | fal ×3 → Kling | "Tir was never a jewel. It was a holding. Ore in, product out, through the Tubes, to people we never met." |
| 3 | 0:22–0:38 | The Fall | Last supply ship leaving and not coming back. Factory lights die in a wave. Mining droids' optics turning red; a droid walking through a burning street. | fal ×4 → Kling | "Then the company died, somewhere out there. The ships stopped. And the machines kept working… on us." |
| 4 | 0:38–0:44 | Title sting | Hard cut to black. **ASHFALL** (1-frame impact, dust burst). | Edit | "We call it the Fall." |
| 5 | 0:44–1:00 | Ward | Dawn over the hero tree, aquifer tanks, hydroponics, the market waking, Karaveen porter Daro, Oren carrying water, Nadje's stall. Night lamps, festoon lights, barrel fire. | **Game** | "Ward held. Water under the stone. Seeds in the glass. One fab that still listens." |
| 6 | 1:00–1:14 | The people | Conversation camera: Mira, Torr in his armoury, Brann at the bench, Linn herself. Hero colonist face close-up. | **Game** (conversation cam, photo mode) | "Everyone here earns their place." |
| 7 | 1:14–1:26 | Build yourself | Brann's bench timed craft ticking, Field Supply magazines/schematics, armour going onto the body in Torr's walk-in armoury, the hotbar, the leased container home and its bunk. | **Game** | "Scrap and nanites. A roof. A rifle you built with your own hands." |
| 8 | 1:26–1:34 | The Wardens | Ossa at the gate, Wardens on the walls, gabion turrets, range plates, a dust front rolling in and Ossa's warning. | **Game** (weather front) | "The Wardens are the wall. They have never let it fall." |
| 9 | 1:34–1:56 | The Berms | Gate opens. Wide Berms bowl. Gunner droid's laser tell, dodge, rifle bursts, hit/critical markers, Scrap Reaper charging, Post Sentinel rolling, a droid optic weak-point kill, loot strongbox, waystation found. (Feral hounds if the burn-zones branch has landed — night shot.) Rhythm cuts on the score. | **Game**, first and third person | "Out there, the old machines still remember their orders." |
| 10 | 1:56–2:05 | Close | The player alone on a berm at dusk, Ward's lights behind, the Tube conduit glowing. World map pulled up, unknown sites. Logo + "Ward needs you" + site URL. | **Game** + edit | "Nobody ever came back for us. So we came back for Tir." |

Lore guardrails (from `lore.md` and AGENTS.md): the reason Tir was cut off stays **unknown** (Linn's
line says "somewhere out there", no war, no quarantine claim). The Tubes carry **goods**, never
people. The Free Column is not named or equated with the Wardens. No civil-war origin.

## New mechanics shown (all since the 5 Oct trailer)

Hero base colonist and conversation camera · walk-in Repairs armoury and armour on the body · timed
crafting at Brann's bench · Field Supply packs and magazine schematics · leased home, locker, bunk ·
configurable hotbar · field rifle with first-person hands · ranged droids with laser tells, Scrap
Reaper, Post Sentinel · hit/critical/kill markers and weak points · dust fronts announced by Ossa ·
world map and discovery · voiced residents and barks · night lighting. Optional: feral hounds and burn
zones (separate branch, not merged).

## Production

1. **Script lock** (free). Final VO text and shot list approved by Carl.
2. **Voice** — fal `elevenlabs/tts/eleven-v4` ($0.08 / 1k chars; the whole VO is ~700 chars, so
   cents per take). Voice: **Seer Morganna**, the voice Carl picked for Linn on 20 Nov, so the
   trailer narrator *is* Linn. Eleven v4 audio tags for breath and weight. Fix the known
   mispronunciations with IPA ("Berms", "Karaveen"). ~10 takes per line budgeted. If the fal endpoint
   can't take a library voice ID, fall back to the ElevenLabs account the game already uses.
3. **Concept stills** — fal Nano Banana Pro ($0.15 each) via the existing ledgered script
   (`art/steady_hands_bench_20261120/imagegen/fal_image.py`, Teknetik key). 8 shots × ~3 variants
   ≈ 24 images ≈ **$3.60**. Same palette as the game: warm sandstone, rusted metal, restrained cyan.
4. **Motion** — fal Kling 3 Pro image-to-video ($0.14/s). 8 clips × 5 s ≈ **$5.60**, plus retakes
   ≈ $8 total. Kling's native audio off; we score it ourselves.
5. **Score and SFX** — fal ElevenLabs Music ($0.60/min): a 2:05 cue built around a hard drop at 0:38
   and a rise into the Berms at 1:34, 3 versions ≈ $4. SFX v2 for whooshes, impacts, Tube hum
   (pennies). Game audio (rifle layers, droid clips, barks) used under the gameplay.
6. **Game capture** — rebuild the HUD-free capture build. **The 5 Oct trailer folder
   (`~/Videos/ashfall-trailer`, its `rig.py`/`shots.py`/`deflash.py`) no longer exists**; the method is
   in memory (temporary `trailerHud` QA command, 1920×1200 Xwayland on :6 to crop the watermark,
   pactl stream move for FMOD, optical-flow retime, deflash for muzzle flashes) and has to be rebuilt.
   New: photo mode's fly camera and the conversation camera do much of the cinematography for free.
   Scripted shots through the QA bridge at 13:00, 17:00 and 20:30. One native job at a time,
   not while Carl is playing.
7. **Edit** — ffmpeg/Python timeline in `~/Videos/ashfall-trailer-v3/` (outside the repo, as last
   time), grade the fal shots towards the game's grade so the hand-over isn't jarring, letterbox
   2.39:1 for the lore act, full 16:9 for gameplay. Masters: 1080p60 and a 30 s cut for socials.

**Budget (revised 22 Nov, Carl: "about $6 on fal"): hard cap $5.50 in the ledger, $0.50 left as slack.**

| Item | Model | Amount | Cost |
|---|---|---|---|
| Concept stills | Nano Banana Pro, $0.15 | 8 shots, ~12 images (1–2 tries each) | ~$1.80 |
| Motion | **Kling 2.5 Turbo Standard**, $0.042/s (not Kling 3 Pro at $0.14/s) | 8 × 5 s + 4 retakes | ~$2.50 |
| Linn's voice | Eleven v4, $0.08 / 1k chars | ~700 chars × ~10 takes | ~$0.60 |
| Sound effects | ElevenLabs SFX v2, $0.002/s | whooshes, impacts, Tube hum | ~$0.10 |
| Score | **the game's own ElevenLabs tracks** ("Oasis of Ruins" and others), cut to the edit | — | $0 |

Where a Kling clip fails twice, that shot becomes a slow push/parallax on the still (free). Ken Burns
on stills also covers any shot over budget. ElevenLabs itself has 2,333 characters left until 4 Dec,
kept as a fallback for the voice only.

**Time:** script + art + voice ≈ half a day; game capture is the long part (rebuilding the rig,
plus a build) ≈ a day; edit ≈ half a day.

## Decisions for Carl

1. **Narrator** — Linn's voice (Seer Morganna, in-world, recommended) or a separate cinematic
   trailer voice?
2. **Hounds** — wait for the burn-zones branch to land so feral hounds and burn zones are in the
   trailer, or cut now without them?
3. **Budget** — OK to spend up to ~$20 of fal credit on this?
