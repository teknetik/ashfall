# Interface sound set (Lattice, Anchor, System)

**Nobody has listened to these sounds.** They were checked only by measuring them and looking at their spectrograms
and level envelopes. Carl's ears are the first test.

## What is here

| Path | What it is |
|---|---|
| `build_audio.py` | One script that synthesises the whole set, runs the quality checks and writes everything below. |
| `out/*.wav` | 49 files: 13 `lattice_*`, 30 `anchor_*`, 6 `system_*` cues as 37 named clips, plus three extra round-robin versions (`_b`, `_c`, `_d`) of `anchor_hover`, `anchor_rotate_tick`, `system_move` and `system_slider`. Each file is 48 kHz, 16-bit stereo. |
| `manifest.json` | One entry per file with its system, length, loudness target, peak, true peak, RMS, loudest 50 ms (A-weighted), energy below 40 Hz, left/right balance, DC, loop flag, seam measurements for loops, round-robin set, intended use and sha256. |
| `spectrograms.png` | A contact sheet with one spectrogram per file. The colour scale (−110 to −20 dBFS) is the same for every clip, so they can be compared with each other. |
| `montage.wav`, `MONTAGE.md` | Every file played once at its authored level, 0.6 s apart. The two loops play twice so the seam can be heard. `MONTAGE.md` gives the order and start times. |
| `review_checks.py` | The measurements behind the 24 Nov review fixes (K- against A-weighted loudness, share below 150 Hz, centroid, 2–5 kHz level, attack, nearest neighbours by spectral shape, hum tonality, tick margins). Read-only; run it after a build. |
| `measure_existing.py`, `existing_clips.json` | Measurements of the interface clips the game uses today. Read-only. |
| `inspect_scene_sources.py`, `existing_sources.json` | The AudioSources that play those clips in the saved scene, with their volume, mixer group and spatial blend. Read-only. |

## Rebuild

```
cd art/ashfall_interface_20261124/audio
uv run --with numpy==2.3.5 --with scipy==1.16.3 --with matplotlib==3.10.7 python build_audio.py
uv run --with numpy==2.3.5 --with scipy==1.16.3 python review_checks.py      # optional measurements
```

The build takes a few seconds. Every random source has a fixed seed (a CRC of the file name). Two builds in a row
produced bit-identical WAVs, and each file's sha256 is recorded in the manifest. If any quality check fails, the script
exits non-zero and lists the failures.

## How the three systems differ

- **LATTICE** (centred, dry). An FM sine voice with a soft raised-cosine attack (2.1–3.7 ms measured 10–90 % on the
  loudest event of each tonal cue; 2.3 ms on the scan-lock ping), a tiny settling glide, and a modulation index that fades faster than the
  tone, so the onset is bright and the tail is pure. The two ears are detuned by about 0.1 % for a faint inner
  shimmer, and a short breath of band-passed noise sits on the onsets of the tonal cues. The scan and combat pings are
  soft FM blips with no breath, at 1.8 kHz or lower, so they do not borrow the Anchor's clicks. There is no room reverb.
  `lattice_sync` begins with detuned voices spread across both ears and pulls them into one centred chord.
  `lattice_low_vital` is a soft two-beat pulse at 60 per minute on 123 Hz with a 300–600 Hz layer that carries the
  beat on small speakers. Escalation from warning to critical runs on level, pitch, brightness, pulse count and tempo
  (warning's pair 0.14 s apart, critical's pulses 0.105 s apart).
- **ANCHOR** (about 4.5–5 dB left, 2.5–4 dB for the shortest ticks, with a 0.22 ms delay to the right ear because the
  device is on the left wrist). Each sound starts with a small mechanical transient: a latch or relay click made of
  short, damped, inharmonic modes, or a tiny geared servo. Parts settling into place use a pitch-dropping body at
  140 Hz or above (tau 25 ms or less) with a 400–900 Hz knock, so the settling survives laptop speakers. An airy part
  follows: band-pass noise sweeps that start around 450–600 Hz, glassy flickering partials up to 4.2 kHz, granular
  grains and a small decorrelated room. Tones are short glassy notes with decays of 70 ms or less, so nothing rings
  like a bell. Carl rejected an earlier confirmation sound for sounding "like a bell or hitting an empty can"
  (`unity/AUDIO.md`). `anchor_raise` is servo then a bright 3.4 kHz unlatch; `anchor_lower` is the reverse, a dull
  1.5 kHz latch with a knock, then a short muffled servo and a drier room. `anchor_hum_loop` is air, not a note:
  band noise 150 Hz–9 kHz breathing at 0.25 and 0.5 Hz, with three faint inharmonic partials buried in it.
- **SYSTEM** (centred, dry). Plain sines with a little third harmonic. They are short and quiet, with no effects.

## Levels

The clips are set by loudness rather than peak, because peak normalisation made the Lattice tones about 10 dB louder
than the Anchor clicks. The measure is the loudest 50 ms, **A-weighted** and summed over both channels with the
BS.1770 offset. It is only for comparing these clips with each other, not a LUFS reading. It was K-weighted until the
24 Nov review; K barely discounts low frequencies, so at interface listening levels the bass-heavy clips sounded far
below their slot (anchor_drop, meant to sit above select, was about 6 dB under it A-weighted). The targets are the
earlier K-weighted ones moved down 1.5 dB, the typical K–A difference of the mid-frequency clips, so those keep their
level. The hierarchy:

- `lattice_critical`: −17.5
- `lattice_warning`, level-up, sync and objective: −20.5 to −22.5
- notices, waypoint, projection, equip, inspect and install: −24.5 to −25.5
- scans, combat, app, select, error, drop, raise and lower: −26.5 to −31.5
- drags: −33.5
- the very small ticks: `system_slider` −41.5, `system_move` −42.5, `anchor_hover` −45, `anchor_rotate_tick` −47.5
- `anchor_hum_loop`: −47

On the 10 ms maximum RMS, hover sits 10.8 dB under select, `system_move` 10.6 dB under `system_select` (it was 7.4) and
the rotate tick 17.5 dB under install. Peaks run from −9.1 dBFS (`anchor_error`; then unequip, equip and raise at
about −9.7) down to −32.9 dBFS (the hum). The interface clips the game uses today peak at −3 dBFS and are normalised on
import, apart from the trade click, which peaks at −14 dBFS. This set is quieter on purpose, because these sounds play
hundreds of times an hour.

## Quality checks (asserted on every build)

- No sample at full scale. Sample peak ≤ −6 dBFS and 4× oversampled true peak ≤ −5.5 dBFS.
- DC below 0.001 on each channel. Energy below 40 Hz at least 20 dB under the total.
- Lengths within 10 % of the list. In practice every clip is exact.
- One-shots: the first and last samples are digital silence, the last 2 ms are below −60 dBFS, and the clip has
  decayed at least 20 dB before its final fade, so the fade never cuts off sound. Each one-shot ends with a
  raised-cosine release of at least 5 ms. Short clips get 15 % of their length, up to 30 ms, and longer releases are
  set per clip.
- Loops: every frequency is a whole multiple of 1/length, the noise is filtered circularly and the right-ear delay is a
  circular shift, so both loops are exactly periodic. The check requires the jump from the last sample to the first
  to be no larger than an ordinary step inside the clip. It also compares the last and first 5 ms in level and
  spectrum: within 3 dB and a correlation of 0.8, or no worse than the most different pair of neighbouring 5 ms blocks
  inside the clip (noise differs between neighbouring blocks by chance). The hum loop is rotated to start at its
  steadiest point, which keeps it periodic. Measured: low vital jump 0.00003, 0.5 dB, 0.987; hum jump 0.0007 against a
  typical step of 0.0031, 0.2 dB, 0.927.
- Each WAV is read back after writing and compared with what was written.

## The 24 Nov 2026 review and what changed

An independent review measured the first version and asked for ten fixes. All ten were applied. Before → after, from
`review_checks.py`:

1. **Hum was an A2 drone.** The 110/220/330 Hz sines are gone; the body is circular band noise. Spectral flatness
   0.007 → 0.047; no line now stands out of the noise (the strongest narrow peaks are 21–28 dB under the noise in
   their critical band); the 400–2000 Hz gap is filled (400–700 Hz −68 → −4 dB re total).
2. **Levelling** moved from K- to A-weighting (above). The largest K–A gaps: low vital 15.3 → 8.0 dB, drop 11.2 →
   4.9, error 5.9 → 3.8, raise 3.6 → 3.0.
3. **Low, boomy clips.** Share below 150 Hz: drop −0.1 → −7.1 dB, low vital −1.1 → −4.2 dB (still about 38 %; its
   123 Hz body is below 150 Hz by design), lower −2.9 → −16.8, raise −4.8 → −19.5, drag end −8.4 → −38, error
   −8.6 → −10.0.
4. **Critical was harsh.** Harmonic FM at index 0.55, breath cut, low-passed at 3 kHz. 2–5 kHz loudest 10 ms −25.8 →
   −35.4 dBFS; centroid 1019 → 729 Hz; peak −10.1 → −10.9.
5. **Lattice pings were clicks.** Scan start, scan lock and combat-in pings: attack 0.6–0.8 ms → 3.5 ms in code
   (2.3 ms measured on scan lock), pitch capped at 1.66 kHz, no breath.
6. **Hover was shrill.** The 5.2 kHz glass is now about 2.7 kHz and 6 dB down, the click is lower; centroid 5206 →
   about 2800 Hz. Hover, rotate tick, system move and system slider have four round-robin versions each.
7. **Top-heavy air.** Share above 3 kHz: app 93 % → 60 % (centroid 4539 → 3325 Hz, low-passed at 6.5 kHz),
   project_on 78 % → 49 % (4280 → 2810 Hz; sweep from 450 Hz, shimmer 6 dB down without its 5.3 and 7 kHz partials),
   unequip centroid 4222 → 2566 Hz.
8. **Raise and lower were the same sound.** Their 1/3-octave distance went from 3.0 dB to over 14 dB; lower's nearest
   neighbour is now error at 10.4 dB.
9. **Tempo now escalates** (warning 0.14 s, critical 0.105 s).
10. **system_move** is 10.6 dB under `system_select` on the 10 ms RMS (was 7.4).

## Using them in Unity

- Import with **Normalize off** and **Force To Mono off**. The current UI clips have both on, which would raise every
  clip to full scale and remove the Anchor's left placement. Use Decompress On Load for the short clips. The hum loop
  could be Compressed In Memory.
- Play them from a 2D source (spatial blend 0) on the UI mixer group, as `CombatHud.feedbackAudio` does. A 3D source
  would replace the authored left offset with the world position.
- Rotate the round-robin sets (`anchor_hover`, `_b`, `_c`, `_d`, and so on) in code, avoiding an immediate repeat, and
  add a little random pitch (±2–3 %) as well.
- Loop `lattice_low_vital` and `anchor_hum_loop` with `AudioSource.loop` and fade them in and out in code (about
  0.3 s). Neither has a fade of its own.
- `ARCHITECTURE.md` §6 plans to play them through `CityAudio` with new cues, under `Assets/AthenHill/Audio/Interface/`.
  None of that wiring is done here.

## Sources and licences

Everything is original synthesis written for this project in `build_audio.py`: no samples, no recordings and no
generation service. The only external inputs are numpy, scipy and matplotlib, all BSD-licensed tools. The K- and
A-weighting filters use the published ITU-R BS.1770 coefficients and the IEC 61672 pole frequencies.

## Open issues and what a listener should check first

1. **`lattice_critical` and `lattice_warning`.** Do they sound urgent without sounding like an alarm clock, and do they
   sit under combat audio? They are still the most "beep-like" part of the set.
2. **The hum.** It is now noise. Does it read as a quiet projector or as hiss? At −47 it may be inaudible under the
   ambience, which is intended.
3. **The Anchor clicks and knocks.** Do `anchor_raise`, `anchor_lower`, `anchor_drop` and `anchor_install` sound like a
   small latch or part settling, or like wood blocks? The servo in raise and install (0.17–0.21 s of buzz) may sound
   toy-like.
4. **`anchor_error`** now has the set's highest peak (−9.1 dBFS) because A-weighted levelling raised it about 4 dB.
   Check it is not jumpy when refused actions repeat.
5. **Remaining near pairs and band levels (by measurement only).** `anchor_raise` and `anchor_project_off` are the
   nearest pair at 5.8 dB (time-averaged spectra; their time shapes differ). `anchor_equip` and `anchor_unequip` now
   have the highest 2–5 kHz level (−28.5 and −29.3 dBFS over 10 ms), below what `lattice_critical` had (−25.8).
   `lattice_low_vital` still has about 38 % of its energy below 150 Hz.
6. **The left placement.** At 4.5–5 dB with a 0.22 ms delay, is the offset noticeable but not distracting on
   headphones? Does it vanish on speakers?
7. **The loudness hierarchy is a first guess**, and A-weighting is only a proxy for loudness at low playback level. It
   was not set against the game's music, ambience or combat mix.
8. Nothing has been imported into Unity or played in the game.
