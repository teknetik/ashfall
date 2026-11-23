# Audio to regenerate (opening pacing, 23 Nov 2026)

ElevenLabs is on hold (Carl, 23 Nov 2026). These lines ship **caption-only** until you voice them. Everything below is
on branch `ward/opening-pacing-20261123` (worktree `~/code/ao2-pacing`).

Before your hold, 22 of 29 lines were voiced and bound. That used 1,476 credits and left **133**.
At this account's rate (0.4 credits per character), everything below costs about **625 credits**: about 400 for the 8 missing
lines and about 230 for the optional retakes.

## How to do it

The script reads the current text from the game data, generates the takes, masters them (−20 LUFS, mono 44.1 kHz) and
binds them. A run without flags is a dry run that lists what is missing.

```bash
cd ~/code/ao2-pacing
```

```bash
python3 art/opening_pacing_20261123/voices/voice_lines.py
```

```bash
python3 art/opening_pacing_20261123/voices/voice_lines.py --generate
```

For a retake, pass the line's key (listed below):

```bash
python3 art/opening_pacing_20261123/voices/voice_lines.py --retake npc_nadje-letter_wait
```

Voices, settings and file layout are in `art/opening_pacing_20261123/voices/README.md`. If you make the takes by hand
instead, put the WAVs at the paths below and the script's `--install` masters and binds them.

## 1. Missing: never voiced (7 lines)

All are radio lines in `Data/Crafting/WardFieldOrders.asset`. Each goes to
`Audio/ElevenLabs/OrderVoices/<order>-start.wav` or `-complete.wav`.

| Key | Speaker (voice) | Line |
|---|---|---|
| order_keep_charge-start | Ossa (Victoria `N8SmJJ4vvs5Mz9VaT6u5`) | That pistol runs dry after a dozen shots. I've sent a cell schematic to Brann's bench. Those two capacitors from the camp are exactly what it wants. |
| order_bore_true-start | Ossa (Victoria) | You know how to press plate now. A bored barrel throws a cleaner bolt: one refined plate and some scrap alloy at Brann's bench. |
| order_med_run-start | Ossa (Victoria) | Steady hands won't stop a clamp. My post is short of medkits; Tamsin at Field Supply has a crate for us. Bring it out when you're passing and two of them are yours. |
| order_med_run-complete | Ossa (Victoria) | That'll keep the post patched for a week. Keep those two kits close; a medkit on your hotbar is worth more than a full pack. |
| errand_water_run-complete | Pell (Alfie `BuptxElFd80GDtsmyQIU`) | Two full cans and not a drop spilled. Oren said you'd manage. Here, the dock owes you for it. |
| errand_dock_manifest-complete | Mira (Clara `aj0fZfXTBc7E3By4X8L2`) | Pell's tally. Good, now I know what to stock before the haulers do. Here's for your trouble. |
| errand_karaveen_letter-complete | Linn (Seer Morganna `7NsaqHdLuKNFvEfjpUno`, `art/linn_voice_20261120/voice.json` settings) | A Karaveen seal. I haven't seen one of these in years. Thank you; leave an old woman to read in peace. |

Write "Karaveen" as "Kah-rah-veen" in what you send for Linn (her voice.json already does this).

## 1b. Added after the hold (caption-only, 1 line)

| Key | Speaker (voice) | Line |
|---|---|---|
| npc_brann-steady_strip | Brann (Callum `N2lVS1w4EtoT3dr4eOWO`) | Bench is at the back. Lay the job out and strip that pistol down to the frame; the grip housing comes off clean. Then we'll need the servo. |

The script picks this up as missing (dialogue node with no voice). It adds about 55 credits.

## 2. Retakes worth doing (3 lines, voiced but flawed)

Speech-to-text flagged these takes; nobody has listened to them yet.

| Key | Speaker (voice) | Problem | Line |
|---|---|---|---|
| npc_nadje-letter_wait | Nadje (Kirsty `3HCsOhirtjbPmdcSOPBt`) | "Karaveen" comes out as "Caravene". Try sending "Kah-rah-veen" | Linn's on the hill, by the big tree. Don't let the seal crack; Karaveen take their wax seriously. |
| npc_tamsin-medrun_pickup | Tamsin (Evelyn `XEoBW4iDmiawQP72xnAF`) | May say "**you'll** pretend" instead of "**she'll** pretend" | Ossa's runner? Good. Crate's packed: dressings, sealant, two spare kits she'll pretend she didn't ask for. Mind the weight on the stairs. And come back when you've a pack that needs filling. |
| npc_nadje-letter_give | Nadje (Kirsty) | An ad-libbed chuckle | You've got honest boots. There's a letter for Linn, up on the hill. Sealed by an old friend of hers who still walks the southern loop. I'd take it myself, but the stall doesn't watch itself. |

Probably fine, but worth a listen: Ossa's scavenger-camp completion line ("the last page'll keep" may sound like "page
you'll keep"). The transcriber also mangled the names Bran, Lynn, Orin, Naje, Isolde and Osser; that is likely the
transcriber, not the takes.

## 3. Optional: lines that were never voiced, before or now

- **Ossa's primer closing line** (scene, `BermsTutorial.lineComplete`). The primer's radio lines have always been
  caption-only, because the primer has no voice fields. Its new opening: "Clean work. One of those droids was dragging a
  dead scavenger's pistol: frame's cracked, but Brann at Salvage can strip it for what's still good. Take it to him, on
  the north avenue inside the walls." The Berms directions that follow are unchanged. Voicing it needs a small code
  change first (a voice field on the primer lines).
- The camp's search prompts and the pack set-down notices are captions by design.

## Already voiced and bound (for reference, 22 lines)

Brann: report_ready, steady_gather, bench_how. Tamsin: medrun_pickup, medrun_wait. Ossa: medrun_deliver, and the
scavenger camp's start and completion lines. Mira: manifest_take. Linn: letter_take. Nadje: all 4 nodes. Pell: all 5.
Oren: all 3.
Text, files and GUIDs are in `art/opening_pacing_20261123/voices/manifest.json`.

A Steady Hands start take was made (62 credits) and then dropped, because that line is now empty. Its mp3 is in
`unity/staging/elevenlabs-audio/opening-pacing-20261123/`; it is not needed.
