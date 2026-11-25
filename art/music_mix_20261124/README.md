# Music mix, 24 November 2026

Carl: "Create some more music for the game the default one is fused in my brain now. Couple more tracks to add to the
mix maybe?"

Three new instrumental tracks, generated with ElevenLabs Music, mastered here, installed in the city playlist, plus a
playback order that opens each session on a different track and never plays a track twice in a row.

**Nobody has listened to these tracks.** Everything below was checked by measurement only (loudness, peaks, spectrum
over time, tempo and key estimates, silence, voice cues). Audition copies are in `final/`.

| Title | Length | Mood |
| --- | --- | --- |
| Lamps of the Water Court | 3:03 | Ward in the evening: plucked lute and bowed viola over hand drums and a soft pad, ~84 BPM, warm and unhurried |
| Cairns of the Outer Berms | 2:54 | The Outer Berms: low drone, sub bass, distant metal, no clear pulse; sparse, wary, not combat |
| Quiet of the Old Machines | 2:49 | The Lattice at night: soft synth tones and mallets over a muted 72 BPM synth-bass pulse, cool and patient (asked for glassy, bell-like tones; the take has almost nothing above 3 kHz, see the review round) |

Lengths are the v2 masters (review round, below): Cairns and Quiet lost 5 s and 10 s of near-silent intro.

## The existing music (measured first)

- **Oasis of Ruins** 4:00, MP3 48 kHz ~183 kbps VBR with cover art, -14.5 LUFS, true peak +0.1 dBTP (one sample at full
  scale), LRA 8.3, very dark (centroid 269 Hz, little above 4 kHz), tempo estimate 97 BPM, key estimate Bb minor.
- **Dust of the Giants** and **Dust of Alshain** are **different recordings** that happen to be the same size: both are
  exactly 60.03 s of 192 kbps CBR MP3 (44.1 kHz), so 1,457,353 bytes each. Their SHA-256 differ and their decoded audio
  has a normalised cross-correlation of 0.016 at the best lag within 2 s (`tools/compare_pair.py`): not the same music.
  Giants -20.2 LUFS, Alshain -15.0 LUFS, both -1.3 dBTP.
- All three estimate as Bb minor and sit at 80-106 BPM; all are dark and low-heavy. The three were supplied by Carl
  (8 Sep and 2 Oct 2026, `unity/AUDIO.md`), so there are no prompts for them; the only earlier music prompt in the
  project is the unused 8 Sep "Hill at Dusk" (`unity/tools/generate_elevenlabs_audio.py`, `MUSIC_PROMPT`): warm
  synth pads, oud-like plucks, breathy flute, soft frame drum, no climax, harmonious ends.

So the new pieces keep that palette's restraint (no hooks, no builds, quiet ends) and aim to move away from it in
tempo and instrumentation: one warm acoustic piece, one near-beatless drone, one electronic piece with a clear pulse.
Whether they also moved away in key is not established: the key estimates are weak and disagree between estimators
(review round, below).

## Briefs and exact prompts

`briefs.json` holds the request bodies; `takes/*.json` the request, response headers (song id) and SHA-256 of each take.
Every request: `POST /v1/music?output_format=mp3_48000_192`, `model_id: music_v2_5`, `force_instrumental: true`,
`music_length_ms` as below. Prompts describe music only: no project or setting names, no artists or works.

**a, Lamps of the Water Court** (take a2, 185 s; a1 was a 95 s first take of the same brief, kept in `takes/` unused):

> Instrumental acoustic ambient piece for an unhurried evening in a sunbaked desert town where people live and work,
> warm lamplight after the heat of the day. Warm plucked lute and a gently bowed viola trade slow, loosely improvised
> phrases; soft hand drums and a light shaker keep an easy, relaxed groove around 84 BPM; a soft warm synthesizer pad
> and a little low upright bass underneath. Key of G mixolydian. Intimate, lived-in, calm and friendly. Wandering
> melody with little repetition, drifting through several gentle passages over three minutes, sometimes just the pad
> and one instrument, no catchy hook, no big build, no climax, no dramatic drop. Starts gently from quiet with a single
> plucked instrument and ends by thinning out and settling on a long, soft, decaying chord. No vocals, no choir, no
> humming, no speech.

(a1 had the same text with "Key of D dorian" and without the "drifting ... one instrument" clause.)

**b, Cairns of the Outer Berms** (take b1, 180 s):

> Instrumental dark ambient exploration music for crossing a vast, empty desert wasteland strewn with old industrial
> wreckage. Sparse and wide: low sustained drones, deep soft sub bass, distant resonant metallic scrapes and slow
> bowed-metal tones, airy wind-like noise, and a slow muffled heartbeat-like pulse around 60 BPM. A low drone on D
> minor, mostly one held note with rare, short low phrases on a breathy low flute or a soft bowed cello. Wary, alert
> and lonely, a quiet tension underneath, but not combat music: no drum kit, no percussion hits, no action build, no
> stingers, no climax. Plenty of space between sounds; it drifts slowly through several quiet passages over three
> minutes without repeating a theme. Fades in slowly from near silence and ends by dissolving into the drone and the
> wind. No vocals, no choir, no humming, no speech.

**c, Quiet of the Old Machines** (take c1, 180 s):

> Instrumental electronic ambient piece at night: cool, patient and quietly hopeful. Glassy bell-like synthesizer
> tones and soft mallet arpeggios in slow, irregular patterns; a gentle muted pulse around 72 BPM from a soft
> sequenced synth bass with no kick drum; cool analogue pads; faint tape hiss and a subtle digital shimmer, like old
> machines still humming and listening in the dark. Key of E minor, modal and unresolved. Calm and hypnotic, slowly
> evolving through several quiet passages over three minutes, no catchy melody, no build-up, no drop, no heavy beat, no
> climax. Begins softly with a single sustained pad and ends with the pulse stopping and a long gentle reverb tail. No
> vocals, no choir, no humming, no speech.

Tempo was followed: c1 measures 72.1 BPM with a very strong pulse, a2 about 82-84 BPM, b1 has no clear pulse (strength
0.29, as a drone piece should). Key is uncertain: this script's estimate (Krumhansl profiles on a plain FFT chroma) and
the reviewer's (Krumhansl on HPSS-harmonic CQT chroma) agree only for Quiet (E minor). For the rest the reviewer reads
Oasis D minor, Giants A major, Alshain C major, Lamps Eb major and Cairns D minor (this script: Bb minor for all three
old tracks, G minor, C# minor). So "moved away from Bb" is not established. Cairns and Oasis have the most similar
average chroma in the set (correlation 0.80) and both are bass-heavy: of the three, Cairns may feel closest to the track
Carl is tired of. Timbre separation is clearer: the new tracks' MFCC distances from each other are large and their
chroma correlations are negative. a1 asked D dorian and landed around F#/C#.

## Cost: research, plan and ledger

ElevenLabs' API pricing page gives Eleven Music as $0.15 per minute via the API and a 5-minute limit per generation;
localised pricing pages give "about 900 credits per minute" for plans; the help centre says the cost depends on length
and variants and does not give a rate. The compose endpoint (docs, read 24 Nov) takes `music_length_ms` 3,000-600,000,
`model_id` `music_v1`/`music_v2`/`music_v2_5`, `force_instrumental`, MP3 up to 48 kHz/320 kbps, PCM, Opus.
At 900/min the 4,500-credit cap would buy 5 minutes in total, so the first take was a 95 s test of brief (a) to
measure the real rate before committing the rest.

The account is on the `payg` tier with a 10,000 character limit. Its subscription counter lags behind music
generations (it had not moved a minute after a paid take), so the true cost of each take is read from the account's
usage stats (`/v1/usage/character-stats`, product "Music"). Measured rate: **6.87 credits per second, about 412 per
minute** for `music_v2_5`, less than half the published plan figure. That allowed three ~3-minute takes after the test.

| Take | Length | Cost | Task total | Account after |
| --- | --- | --- | --- | --- |
| a1 (test of brief a, not used) | 95 s | 652 | 652 | 7,380 |
| b1 | 180 s | 1,236 | 1,888 | 6,144 |
| c1 | 180 s | 1,236 | 3,124 | 4,908 |
| a2 | 185 s | 1,271 | 4,395 | 3,637 |

**4,395 credits used of the 4,500 cap; the account went from 8,032 to 3,637** (subscription counter read again after
the last take: 6,363 used of 10,000). There were no retakes for a fault, but brief (a) was paid for twice: a1 (652
credits, the rate test) is unused and a2 is the installed take. The review round spent nothing: 105 credits are left
under the cap, about 15 s of music, so no regeneration was possible. `ledger.json`
has every read; `tools/eleven_music.py` refuses a call that could pass the cap or take the account under 1,500.
The key is read from `/home/teknetik/code/ao2/.env` inside the script and is never printed or written.

## Mastering

`tools/master.py`, per take: decode to 48 kHz float, remove DC, trim dead air (0.25 s kept before the first sound,
0.5 s after the last), raised-cosine fade-in 1.5 s and fade-out 3.0 s on top of the takes' own soft ends, gain, ffmpeg
`alimiter` (-1.6 dBFS ceiling, 5 ms attack, 120 ms release, latency compensated), then MP3 (libmp3lame, 48 kHz stereo,
192 kbps CBR: the Dust tracks' bitrate and Oasis' sample rate), with an ID3 title. The gain is iterated on the decoded
MP3 until integrated loudness is -14.5 LUFS (Oasis of Ruins) within 0.15 LU and true peak is at most -1.0 dBTP.
The limiter touches 0.08 % (Lamps), 0.01 % (Cairns) and 0.36 % (Quiet) of 10 ms blocks, by at most 2.2, 1.1 and 3.1 dB.

The music `.meta` files have `normalize: 1`, but Unity applies Normalize only together with Force To Mono (off here),
so the file loudness is what the player hears. (A first mastering pass assumed peak normalisation; Unity's manual says
otherwise and it was corrected before anything was installed.)

## Review round, 24 Nov 2026 evening (v2 masters)

An independent review (verdict: needs fixes) measured the three masters against the old tracks. What changed:

- **Brightness.** All three takes are far duller than the supplied tracks, and the cause is the generation, not the
  mastering (raw takes measure the same). Band shares of total power (`tools/spectrum.py`, `measure/spectrum-*.json`):

  | dB of total power | 1-2 kHz | 2-4 kHz | 4-8 kHz | 8-16 kHz |
  | --- | --- | --- | --- | --- |
  | Oasis of Ruins | -16.0 | -26.7 | -40.1 | -46.1 |
  | Dust of the Giants | -20.2 | -25.3 | -33.9 | -45.9 |
  | Dust of Alshain | -13.5 | -24.9 | -32.6 | -35.1 |
  | Lamps v1 / v2 | -30.0 / -28.1 | -39.6 / -36.6 | -46.8 / -42.6 | -52.3 / -47.6 |
  | Cairns v1 / v2 | -29.4 / -26.9 | -37.9 / -34.3 | -50.5 / -45.9 | -66.5 / -61.2 |
  | Quiet v1 / v2 | -28.6 / -28.1 | -40.9 / -39.7 | -65.4 / -62.8 | -70.4 / -67.2 |

  Relative to their own 500 Hz-1 kHz level, Lamps and Cairns are not short of treble so much as heavy in 100-400 Hz
  (10+ dB more than Oasis); Quiet has a real cliff: -37 dB at 2.5 kHz, -51 at 3.2 kHz, -60 at 4 kHz (Oasis -23, -29,
  -34). Nobody could listen, so `tools/master.py` v2 applies only a gentle tilt before the gain stage: high shelf +3.5 dB
  at 3 kHz (slope 0.5) on all three, and low shelf -3 dB at 250 Hz on Lamps and Cairns. That lifts 2-8 kHz by about
  3-5 dB on Lamps and Cairns and 1-3 dB on Quiet, and closes perhaps a third of the gap. The rest is not in the takes:
  a stronger boost would mostly raise codec noise. Quiet does **not** have the "glassy, bell-like tones, faint tape hiss,
  digital shimmer" its brief asked for; the earlier description of it as glassy had no support. Lamps' light shaker is
  barely present either. They will probably sound darker than the old tracks; Carl's ear decides whether that is a
  problem. A fix beyond EQ is a retake, which needs new credit approval.
- **Intros.** Any track can now open a session, and Quiet sat near silence for its first 5 s and took about 30 s to
  arrive (Cairns about 30 s). v2 skips the first 10 s of Quiet and 5 s of Cairns after the dead-air trim, with a 2.5 s
  fade-in: Quiet now starts at about -35 dBFS (1 s RMS) and reaches its body around 23 s; Cairns starts at about -33
  and reaches its body around 25 s. Both are still slow, gradual openings by design of the takes.
- **Re-installed** through `MusicMixPass20261124` run `musicmix-3` with `rollback,install,verify` (rc 0): rollback
  removed three playlist entries and deleted the three assets, install re-imported the v2 masters, verify passed. The
  saved scene is byte-identical before and after (same stable GUIDs), so the rollback path is now exercised. The pass
  now appends to its result files with a timestamp instead of overwriting them.
- **Fixed outside this folder** (the review's findings 1-3): `Editor/CombatNextLevelPass.cs` verify accepts three or
  more entries with Oasis first and both Dust tracks present (run `musicmix-cnl-verify`: ALL PASS, record in
  `unity/combat-next-level-verify-20261124.txt`; the committed evidence file it overwrites was put back);
  `Editor/SettingsAudioPass.cs` ("Apply supplied city music") keeps the existing playlist and only adds a missing Dust
  track instead of replacing the playlist with two tracks; `unity/tools/check_settings.py` and
  `check_settings_options.py` assert that the track changed to another playlist track (the automatic-advance wait is
  now up to 250 s) instead of a fixed "Dust of Alshain"; `Scripts/SettingsPanel.cs` replaces the stale fixed note under
  "Now playing" with "Tracks play in a shuffled order, and each session opens on a different one."; `unity/AUDIO.md`
  describes the six-track shuffled playlist and points here. The two settings checks were syntax-checked only, not run:
  they write into committed evidence folders under `unity/evidence/settings/20260908/`.
- **Dust of the Giants** is -20.2 LUFS, 5.7 LU below the other five. Not changed: it is Carl's supplied file, and
  `CityAudio` has no per-track gain (a gain table could only lower the other five). A level-matched copy needs his
  agreement.
- `CityAudio`'s private constant `LastStartKey` (which held a prefix) is now `MusicPrefsPrefix`; the key is unchanged.

## Measurements, old and new side by side

`measure/existing.json`, `measure/final.json` (v2 masters, `tools/measure.py`), `measure/final-v1.json` (the first
masters), `measure/take-*.json` (raw takes). New-track columns below are the v2 masters.

| | Oasis of Ruins | Dust of the Giants | Dust of Alshain | Lamps of the Water Court | Cairns of the Outer Berms | Quiet of the Old Machines |
|---|---|---|---|---|---|---|
| Length | 4:00 | 1:00 | 1:00 | 3:03 | 2:54 | 2:49 |
| Format | mp3 48 kHz 183 kbps | mp3 44 kHz 192 kbps | mp3 44 kHz 192 kbps | mp3 48 kHz 192 kbps | mp3 48 kHz 192 kbps | mp3 48 kHz 192 kbps |
| Integrated LUFS | -14.5 | -20.2 | -15.0 | -14.5 | -14.5 | -14.5 |
| True peak dBTP | 0.1 | -1.3 | -1.3 | -1.8 | -1.8 | -1.8 |
| LRA LU | 8.3 | 10.2 | 13.9 | 6.1 | 14.1 | 12.6 |
| Samples at 0 dBFS | 1 | 0 | 0 | 0 | 0 | 0 |
| Centroid Hz | 269 | 118 | 159 | 287 | 101 | 308 |
| Band dB sub/low/lowmid/mid/high/air | -4 / -5 / -5 / -16 / -40 / -47 | -1 / -7 / -11 / -19 / -34 / -52 | -5 / -5 / -6 / -13 / -31 / -38 | -27 / -4 / -2 / -27 / -42 / -51 | -15 / -3 / -4 / -26 / -46 / -65 | -22 / -3 / -3 / -28 / -62 / -69 |
| Tempo est. BPM (strength) | 97.0 (0.76) | 80.4 (0.35) | 106.1 (0.28) | 82.7 (0.53) | 87.9 (0.29) | 72.1 (0.95) |
| Key est. (r) | Bb minor (0.68) | Bb minor (0.73) | Bb minor (0.70) | G minor (0.65) | C# minor (0.69) | E minor (0.82) |
| Stereo L/R corr. | 0.517 | 0.464 | 0.592 | 0.763 | 0.7 | 0.538 |
| Reaches body / leaves body before end (s) | 3.3 / 8.2 | 1.3 / 7.2 | 2.2 / 3.9 | 4.3 / 5.1 | 2.9 / 9.5 | 9.6 / 8.2 |
| First / last 2 s RMS dBFS | -47.83 / -51.65 | -31.15 / -62.79 | -33.85 / -51.05 | -44.06 / -57.3 | -35.47 / -60.2 | -39.57 / -56.39 |
| Silences > 1 s under -50 dBFS | 0.0-1.3, 238.4-239.9 | 57.4-60.0 | 44.0-45.4, 58.5-60.0 | 181.3-183.2 | 171.5-173.6 | 167.4-169.2 |
| Voice cue: 3-7 Hz modulation share (median) | 0.334 | 0.278 | 0.302 | 0.166 | 0.321 | 0.317 |
| Voice cue: 300-3400 Hz vs neighbours dB (median / p95) | 1.52 / 12.18 | -6.04 / 2.25 | -2.46 / 7.64 | -0.56 / 8.29 | -9.5 / 6.7 | 0.84 / 9.86 |

RMS per 10 s (dBFS):

- Oasis of Ruins: -22 -22 -22 -20 -19 -18 -15 -16 -15 -15 -14 -15 -15 -15 -15 -16 -15 -15 -13 -14 -16 -16 -16 -26
- Dust of the Giants: -24 -20 -21 -21 -17 -29 -89
- Dust of Alshain: -20 -16 -16 -17 -19 -20 -88
- Lamps of the Water Court: -24 -19 -18 -17 -17 -17 -16 -16 -17 -16 -16 -16 -16 -16 -16 -17 -17 -19 -46
- Cairns of the Outer Berms: -27 -24 -19 -12 -14 -15 -13 -12 -16 -18 -18 -17 -18 -18 -18 -18 -24 -48
- Quiet of the Old Machines: -32 -28 -20 -19 -19 -18 -17 -17 -17 -16 -16 -16 -15 -15 -15 -15 -30

Reading: no clipping, no silence inside any track, clean starts and ends, loudness matched to the default track. The
voice cues of the new tracks sit inside the range of the existing (instrumental) music, and `force_instrumental` was
set on every request; that is a cue, not proof there is no voice-like texture. The reviewer found three 4-6 s spans in
Cairns (about 40-44, 65-69 and 78-84 s in the v1 master, so about 35-39, 60-64 and 73-79 s in v2) where 300-3400 Hz
stands more than 10 dB above its neighbours, probably the requested flute or cello: listen there first. All three new
tracks are darker than the old ones (review round above); Cairns is the darkest of the six. Lamps is the narrowest in
stereo (L/R correlation 0.76; the others 0.46-0.70).

## Titles

In the playlist's "X of Y" shape, from places in the game: the water ration court behind Vanguard Hall (scene root
"Ward life: water ration court"), the Warden trail cairns of the Outer Berms, the old machines the Lattice talks to. A web search for each exact title found nothing.

## What the pass changed

`unity/AthenHill/Assets/AthenHill/Editor/MusicMixPass20261124.cs` (`files`, `install`, `verify`, `rollback`):

- copies `final/*.mp3` (the v2 masters since the review round) into `Assets/AthenHill/Audio/Music/` with a `.meta` that is Oasis of Ruins' `.meta` (streaming,
  Vorbis quality 0.85, preload off, `normalize: 1`, `forceToMono: 0`) under a stable GUID per title;
- appends the three clips to `CityAudio.musicPlaylist` in the saved scene after the three existing entries. The scene
  diff is exactly three added lines. Re-running is a no-op ("files already in place; playlist already holds the new
  tracks"). The playlist before the first install is in `unity/previous-playlist.json`;
- `verify` (read-only, `unity/verify.json`): files equal the mastered copies, `.meta` equals Oasis' apart from the GUID,
  clips import as 48 kHz stereo streaming, one CityAudio, original three first and in order, each new track once, no
  empty entries, music source on the Music group, render-chunk fingerprint unchanged.

Runs: `musicmix-1` install,verify rc 0 (imported the three files, playlist of six); `musicmix-2` install,verify rc 0
(no change; its record overwrote the first run's, which is why records are now appended); `musicmix-3`
rollback,install,verify rc 0 (v2 masters, scene byte-identical afterwards).

## Playback order (runtime, `A/Scripts/CityAudio.cs`)

Before: the game opened every session on `musicPlaylist[0]` (Oasis of Ruins) and advanced in list order.

Now: a shuffle bag. At scene start the playable tracks are shuffled and the order may not open on the track the
previous session opened on (remembered in PlayerPrefs `AthenHill.Music.v1.LastStart`; development players run by the
QA harness use `AthenHill.Music.v1.QA.LastStart`, like the settings keys). Next track, and the automatic advance at a
track's end, take the next track in the bag; every track plays once per round, and a new round is reshuffled so it does
not start with the track that just played. So: a different opening track each session, never the same track twice in a
row, and nothing repeats until everything has played. With a single playable track it still plays it again.

Session-to-session evidence: the native check's three-launch test alone would pass a build without the feature with
probability (5/6)^2, about 69 %, but it also asserts that the prefs hold each launch's opener under the music key, which
a build without the feature never writes; the logic itself is covered by the Edit Mode tests.

Unchanged: every public member of CityAudio (`NextMusic()`, `CurrentTrack`, `MusicTransitions`, ...), the serialized
data (no new serialized fields), the Settings "Next track" button, the 3 s crossfade and ducking.
`CityAudioMix.NextPlayableTrack` keeps its sequential contract (pinned by
`WorldAtmospherePolishTests.CityAudioMixSkipsNullPlaylistEntries`, still passing) but CityAudio no longer calls it.
New pure helpers `CityAudioMix.IndexOfTrack`, `ShuffledOrder`, `AdvanceShuffle`.

## Verification

- `python3 unity/tools/compile_check.py`: runtime, Editor, tests OK.
- Edit Mode `musicmix1`: MusicMixTests, WorldAtmospherePolishTests, CharacterFeelTests 20/20.
- Edit Mode `musicmix2`: CombatAudioTests, InterfacePresentationTests, OuterBermsRobotAssetTests, MusicMixTests 41/41.
- `MusicMixTests` (new, 6 tests): shuffle holds each playable track once and never opens on the avoided one (300
  seeds); 600 advances x 40 seeds never repeat a track and play every track each round; one/no/disappearing tracks;
  200 simulated sessions never open on the previous opener and every track gets to open; the new files import like
  Oasis; the saved scene's playlist keeps the original order and holds each new track once.
- Build `musicmix2` (development player, `Builds/LinuxDevelopment`, 18:36, HEAD `bca667dff` plus this worktree's
  uncommitted changes including the other interface agents' work in progress). The first attempt (`musicmix1`) was
  killed by the memory watchdog (137) within two minutes and succeeded on the retry.
- Native `unity/tools/check_music_mix_native.py`, run `musicmix2`: **27/27 PASS** (`unity/native-musicmix2/`). Launch 1
  opened on Dust of Alshain; in Play the clock advanced; five real Tab/Return presses on Settings > Sound > Next track
  played Oasis of Ruins, Dust of the Giants, Lamps of the Water Court, Cairns of the Outer Berms, Quiet of the Old
  Machines (each a change, no repeats, each clock advancing, all six heard, all three new ones among them); the prefs
  held the opener. Launch 2 (launch 1's prefs) opened on Cairns of the Outer Berms, launch 3 (launch 2's prefs) on
  Lamps of the Water Court; no runtime exceptions. The player runs muted on a private display: the check reads clip
  names and source clocks only. The first native run (`musicmix1`, 21/23) failed only its own prefs lookup: the
  development player writes PlayerPrefs under `unity3d/unknown/unknown`, not `Free Column/Athen Hill`; the check now
  reads and carries both.

Review round (v2): compile check OK; Edit Mode `musicmix3` (MusicMixTests, WorldAtmospherePolishTests,
CharacterFeelTests, InterfacePresentationTests, CombatAudioTests, OuterBermsRobotAssetTests) 55/55; build and native
check: see **Verification, review round** at the end.

The development player writes PlayerPrefs to `config/unity3d/unknown/unknown`, not `Free Column/Athen Hill` (the
project's company and product names), in every native run of this programme; saves may follow the same path. That is
outside this task and is reported, not changed.

## Rollback

`pass.sh MusicMixPass20261124 rollback TAG` (exercised in `musicmix-3`) removes the three clips from the playlist (saves the scene) and deletes the
three assets; `final/` keeps the masters, so `install` restores them. The playback order is code: revert
`A/Scripts/CityAudio.cs` to its previous revision to go back to fixed-order playback opening on Oasis of Ruins.
The `.meta` GUIDs are stable, so a re-install gives the same scene references. To go back to the first masters (no
intro skip, no EQ): `python3 art/music_mix_20261124/tools/master.py --v1`, then `install` (the files differ, so they are
re-copied).

## Left for others

- Dust of the Giants' level (above): needs Carl's agreement to a level-matched copy.
- The PlayerPrefs path of development players (above).
- `check_settings.py` and `check_settings_options.py` were fixed but not run.

## Files

- `final/Lamps of the Water Court.mp3`, `final/Cairns of the Outer Berms.mp3`, `final/Quiet of the Old Machines.mp3`:
  the installed masters, for auditioning.
- `takes/`: the ElevenLabs originals (a1, a2, b1, c1) and their request records.
- `briefs.json`, `ledger.json`, `measure/` (incl. `spectrum-before.json`, `spectrum-after-v2.json`, `master_report-v1.json`) (the 200 MB float WAV intermediates in `measure/master_work/` were deleted;
  `tools/master.py` rebuilds them and the masters from `takes/`), `tools/` (`eleven_music.py`, `eleven_usage.py`, `measure.py`,
  `compare_pair.py`, `master.py`, `table.py`, `spectrum.py`, `spectrum_all.py`, `intro_levels.py`,
  `measure_final.py`, `restore_evidence.py`, `wait_compiles.py`), `unity/` (pass records).
- Native check: `unity/tools/check_music_mix_native.py`.

## Verification, review round

- `python3 unity/tools/compile_check.py`: runtime, Editor, tests OK (after waiting for another agent's in-progress edit
  to compile; the first build attempt, `musicmix3`, stopped at the compile gate with exit 90 for that reason).
- Pass `musicmix-3` (MusicMixPass20261124 rollback,install,verify): rc 0, scene byte-identical afterwards.
- Pass `musicmix-cnl-verify` (CombatNextLevelPass verify): ALL PASS with the six-track playlist.
- Edit Mode `musicmix3`: 55/55 (MusicMixTests, WorldAtmospherePolishTests, CharacterFeelTests,
  InterfacePresentationTests, CombatAudioTests, OuterBermsRobotAssetTests).
- Build `musicmix4` (development player, HEAD `bca667dff` plus this worktree's uncommitted work, including the other
  interface agents' work in progress): OK, data staged 19:30.
- Native `check_music_mix_native.py`, run `musicmix3`: **30/30 PASS** (`unity/native-musicmix3/`). Launch 1 opened on
  Quiet of the Old Machines; five Next track presses played Cairns, Dust of Alshain, Lamps, Dust of the Giants, Oasis
  (each clock advancing, no repeats); then, with no press, Oasis ended and the playlist advanced on its own to Quiet (the
  automatic advance, new in this check); launches 2 and 3 opened on Oasis of Ruins and Quiet of the Old Machines, each
  different from the launch before, and the prefs held each opener. The Settings screenshot shows the new note under
  "Now playing". The player ran muted: clip names and clocks only.
- Not run: `check_settings.py`, `check_settings_options.py` (syntax-checked; they write into committed evidence).

**Nobody, including the reviewer and this round, has listened to any of the tracks.**
