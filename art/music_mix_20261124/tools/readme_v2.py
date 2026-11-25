"""One-off: fold the review round (24 Nov 2026 evening) into README.md. Safe to re-run: each replacement checks first."""
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
p = HERE / 'README.md'
t = p.read_text()
table = (HERE / 'measure' / 'comparison.md').read_text().strip()


def sub(old, new):
    global t
    if new in t:
        return
    if old not in t:
        raise SystemExit('README anchor not found: ' + old[:60])
    t = t.replace(old, new, 1)


sub('''| Lamps of the Water Court | 3:03 | Ward in the evening: plucked lute and bowed viola over hand drums and a soft pad, ~84 BPM, warm and unhurried |
| Cairns of the Outer Berms | 2:59 | The Outer Berms: low drone, sub bass, distant metal, a slow pulse; sparse, wary, not combat |
| Quiet of the Old Machines | 2:59 | The Lattice at night: glassy synth tones and soft mallets over a muted 72 BPM synth-bass pulse, cool and patient |''',
'''| Lamps of the Water Court | 3:03 | Ward in the evening: plucked lute and bowed viola over hand drums and a soft pad, ~84 BPM, warm and unhurried |
| Cairns of the Outer Berms | 2:54 | The Outer Berms: low drone, sub bass, distant metal, no clear pulse; sparse, wary, not combat |
| Quiet of the Old Machines | 2:49 | The Lattice at night: soft synth tones and mallets over a muted 72 BPM synth-bass pulse, cool and patient (asked for glassy, bell-like tones; the take has almost nothing above 3 kHz, see the review round) |

Lengths are the v2 masters (review round, below): Cairns and Quiet lost 5 s and 10 s of near-silent intro.''')

sub('''So the new pieces keep that palette's restraint (no hooks, no builds, quiet ends) and move away from it in key, tempo
and instrumentation: G, C# and E centres instead of Bb; one warm acoustic piece, one near-beatless drone, one electronic
piece with a clear pulse.''',
'''So the new pieces keep that palette's restraint (no hooks, no builds, quiet ends) and aim to move away from it in
tempo and instrumentation: one warm acoustic piece, one near-beatless drone, one electronic piece with a clear pulse.
Whether they also moved away in key is not established: the key estimates are weak and disagree between estimators
(review round, below).''')

sub('''The key and tempo asks were partly followed: c1 measures 72.1 BPM / E minor (as asked), a2 84 BPM / G-centred (asked
G mixolydian; the estimator reads G minor, r 0.51, a weak call), b1 measures C# minor (asked D; its pulse is too weak
for a tempo estimate to mean much, strength 0.29). a1 asked D dorian and landed around F#/C#.''',
'''Tempo was followed: c1 measures 72.1 BPM with a very strong pulse, a2 about 82-84 BPM, b1 has no clear pulse (strength
0.29, as a drone piece should). Key is uncertain: this script's estimate (Krumhansl profiles on a plain FFT chroma) and
the reviewer's (Krumhansl on HPSS-harmonic CQT chroma) agree only for Quiet (E minor). For the rest the reviewer reads
Oasis D minor, Giants A major, Alshain C major, Lamps Eb major and Cairns D minor (this script: Bb minor for all three
old tracks, G minor, C# minor). So "moved away from Bb" is not established. Cairns and Oasis have the most similar
average chroma in the set (correlation 0.80) and both are bass-heavy: of the three, Cairns may feel closest to the track
Carl is tired of. Timbre separation is clearer: the new tracks' MFCC distances from each other are large and their
chroma correlations are negative. a1 asked D dorian and landed around F#/C#.''')

sub('''**4,395 credits used of the 4,500 cap; the account went from 8,032 to 3,637** (subscription counter read again after
the last take: 6,363 used of 10,000). No retakes were needed: no take was plainly wrong by measurement.''',
'''**4,395 credits used of the 4,500 cap; the account went from 8,032 to 3,637** (subscription counter read again after
the last take: 6,363 used of 10,000). There were no retakes for a fault, but brief (a) was paid for twice: a1 (652
credits, the rate test) is unused and a2 is the installed take. The review round spent nothing: 105 credits are left
under the cap, about 15 s of music, so no regeneration was possible.''')

sub('''## Measurements, old and new side by side

`measure/existing.json`, `measure/final.json` (full numbers, `tools/measure.py`), `measure/take-*.json` (raw takes).''',
'''## Review round, 24 Nov 2026 evening (v2 masters)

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
masters), `measure/take-*.json` (raw takes). New-track columns below are the v2 masters.''')

start = t.index('| | Oasis of Ruins |')
end = t.index('Reading: no clipping')
t = t[:start] + table + '\n\n' + t[end:]

sub('''Reading: no clipping, no silence inside any track, clean starts and ends, loudness matched to the default track. The
voice cues of the new tracks sit inside the range of the existing (instrumental) music, and `force_instrumental` was
set on every request; that is a cue, not proof there is no voice-like texture. All three are dark like the existing
music; Cairns is the darkest of the six (centroid 93 Hz, almost nothing above 4 kHz). Quiet of the Old Machines takes
about 20 s to emerge from near silence, so the first seconds after a crossfade into it will be very quiet.''',
'''Reading: no clipping, no silence inside any track, clean starts and ends, loudness matched to the default track. The
voice cues of the new tracks sit inside the range of the existing (instrumental) music, and `force_instrumental` was
set on every request; that is a cue, not proof there is no voice-like texture. The reviewer found three 4-6 s spans in
Cairns (about 40-44, 65-69 and 78-84 s in the v1 master, so about 35-39, 60-64 and 73-79 s in v2) where 300-3400 Hz
stands more than 10 dB above its neighbours, probably the requested flute or cello: listen there first. All three new
tracks are darker than the old ones (review round above); Cairns is the darkest of the six. Lamps is the narrowest in
stereo (L/R correlation 0.76; the others 0.46-0.70).''')

sub('''- copies `final/*.mp3` into''', '''- copies `final/*.mp3` (the v2 masters since the review round) into''')
sub('''Runs: `musicmix-1` install,verify rc 0 (imported the three files, playlist of six); `musicmix-2` install,verify rc 0
(no change).''',
'''Runs: `musicmix-1` install,verify rc 0 (imported the three files, playlist of six); `musicmix-2` install,verify rc 0
(no change; its record overwrote the first run's, which is why records are now appended); `musicmix-3`
rollback,install,verify rc 0 (v2 masters, scene byte-identical afterwards).''')

sub('''Unchanged: every public member of CityAudio''', '''Session-to-session evidence: the native check's three-launch test alone would pass a build without the feature with
probability (5/6)^2, about 69 %, but it also asserts that the prefs hold each launch's opener under the music key, which
a build without the feature never writes; the logic itself is covered by the Edit Mode tests.

Unchanged: every public member of CityAudio''')

sub('''## Rollback''', '''Review round (v2): compile check OK; Edit Mode `musicmix3` (MusicMixTests, WorldAtmospherePolishTests,
CharacterFeelTests, InterfacePresentationTests, CombatAudioTests, OuterBermsRobotAssetTests) 55/55; build and native
check: see **Verification, review round** at the end.

The development player writes PlayerPrefs to `config/unity3d/unknown/unknown`, not `Free Column/Athen Hill` (the
project's company and product names), in every native run of this programme; saves may follow the same path. That is
outside this task and is reported, not changed.

## Rollback''')

sub('''`pass.sh MusicMixPass20261124 rollback TAG` removes''', '''`pass.sh MusicMixPass20261124 rollback TAG` (exercised in `musicmix-3`) removes''')
sub('''The `.meta` GUIDs are stable, so a re-install gives the same scene references.''',
'''The `.meta` GUIDs are stable, so a re-install gives the same scene references. To go back to the first masters (no
intro skip, no EQ): `python3 art/music_mix_20261124/tools/master.py --v1`, then `install` (the files differ, so they are
re-copied).''')

start = t.index('## Left for others (outside this task\'s files)')
end = t.index('## Files')
t = t[:start] + '''## Left for others

- Dust of the Giants' level (above): needs Carl's agreement to a level-matched copy.
- The PlayerPrefs path of development players (above).
- `check_settings.py` and `check_settings_options.py` were fixed but not run.

''' + t[end:]

sub('''- `briefs.json`, `ledger.json`, `measure/`''', '''- `briefs.json`, `ledger.json`, `measure/` (incl. `spectrum-before.json`, `spectrum-after-v2.json`, `master_report-v1.json`)''')
sub('''`compare_pair.py`, `master.py`, `table.py`)''', '''`compare_pair.py`, `master.py`, `table.py`, `spectrum.py`, `spectrum_all.py`, `intro_levels.py`,
  `measure_final.py`, `restore_evidence.py`, `wait_compiles.py`)''')
p.write_text(t)
print('ok')
