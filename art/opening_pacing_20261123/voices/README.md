# Opening pacing voices (23 Nov 2026)

`voice_lines.py` voices the dialogue nodes and Ossa/resident radio lines that the opening pacing programme added or
changed, then binds them (voice fields only). Run it from the repository root: no flag = dry run, `--generate` = paid takes
for missing lines, `--install` = master and bind cached takes, `--stt` = transcribe the installed takes, `--retake KEY`.
Text is read from the assets on every run, so a changed text shows up as a missing take.

- Model `eleven_multilingual_v2`, mp3_44100_128; mastering `art/linn_voice_20261120/linn_voice.py master()` (-20 LUFS, -2 dBTP, mono 44.1 kHz).
- Voices: Brann Callum `N2lVS1w4EtoT3dr4eOWO`, Tamsin Evelyn `XEoBW4iDmiawQP72xnAF`, Ossa Victoria `N8SmJJ4vvs5Mz9VaT6u5`,
  Mira Clara `aj0fZfXTBc7E3By4X8L2` (settings 0.55/0.78/0.12, speaker boost); Linn Seer Morganna `7NsaqHdLuKNFvEfjpUno`
  (voice.json settings and spellings); Nadje Kirsty `3HCsOhirtjbPmdcSOPBt`, Pell Alfie `BuptxElFd80GDtsmyQIU`, Oren Bill `pqHfZKP75CvOlQylNhV4`.
- Files: dialogue `Audio/ElevenLabs/NpcVoices/<npc>-<node>.wav`; radio `Audio/ElevenLabs/OrderVoices/<order>-start|complete.wav`
  (new folder). Fresh GUIDs, same AudioImporter block as the NPC voices. Takes and request records:
  `unity/staging/elevenlabs-audio/opening-pacing-20261123/`. Text-to-file map with GUIDs: `manifest.json`.
- Credits: `ledger.json` (1,476 by response header for 23 takes; 0.4 credit per character on this account). Speech-to-text
  showed no subscription change. Transcripts: `stt.json`.
- 23 Nov: order_steady_hands startLine emptied by the coordinator; its take (t1, 62 credits) was made but is not installed or bound.

Not voiced (ElevenLabs account down to 133 credits, about 342 needed): order_keep_charge start, order_bore_true start,
order_med_run start and complete, errand_water_run, errand_dock_manifest and errand_karaveen_letter completeLines.
`--generate` makes them once credits are available.
