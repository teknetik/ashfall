# ElevenLabs hero sounds: Anchor and Lattice

24 November 2026, revised the same day after an independent review. These are the 17 interface sounds that called for more character than code synthesis gives. They were generated with ElevenLabs text-to-sound-effects and mastered in code to sit with the synthesised set in `../audio/`. The file names match that set, so the game can use a file from here where one exists and fall back to `../audio/out/` otherwise.

**Nobody has listened to any of this.** Takes were chosen and checked by measurement and by reading spectrograms only. Audition `montage_elevenlabs.wav` with `MONTAGE.md` before using any of them.

## What is here

| Path | What it is |
|---|---|
| `out/<name>.wav` | The take chosen for each of the 17 names (48 kHz, 16 bit, stereo) |
| `variants/<name>_b.wav`, `_c.wav` | Other usable takes, mastered the same way (23 in all). Takes the review found unusable are not kept as variants |
| `raw/` | All 113 files the service returned (`<name>_<take>.wav`, 48 kHz stereo PCM) |
| `prompts.json` | Prompt, model, duration, loop flag, prompt influence and round for every raw take |
| `ledger.json` | Every call: seconds requested, account credits before and after, the call's own cost, and totals |
| `manifest.json` | Same shape as `../audio/manifest.json`, plus the raw take, prompt, repairs applied, measurements, selection notes and each variant's details |
| `choices.json` | The take order for each name, the reason, and the takes found unusable with why |
| `spectrograms.png` | Spectrogram and waveform of every kept clip. The chosen take is marked [OUT] |
| `candidates.png` | The same view of all 113 raw takes, each mastered the same way |
| `montage_elevenlabs.wav`, `MONTAGE.md` | Every kept clip in order (72 s). The order and start times are in `MONTAGE.md` |
| `generate.py` | Calls the service. Skips any take whose raw file already exists and enforces the credit cap |
| `master.py` | Rebuilds `out/`, `variants/`, the manifest, both sheets and the montage from `raw/` |
| `review_checks.py` | Read-only: the measurements behind the review fixes, on `out/` (and `variants/` with `--variants`) |
| `probe_account.py`, `check_no_key.py` | Read the account's billing fields, and confirm the key is in no file here |

To rebuild:

```
uv run --no-project python generate.py --generate --format wav_48000
uv run --no-project --with numpy --with scipy --with matplotlib python master.py
uv run --no-project --with numpy --with scipy python review_checks.py
```

`generate.py --probe` reads the balance without generating anything. Every take already has a raw file, so `--generate` spends nothing.

## Credits

| | |
|---|---|
| Spent by this task | **630 credits** for 113 generations and 114.3 s of audio requested: 519 in rounds 1-3, 111 in rounds 4-5 after the review |
| Account at the start | 10,000 credits |
| Account before round 4 / after the last call | 8,143 / 8,032 credits |
| Hard cap for this task | 6,500 credits, with a floor of 3,000 left on the account. Neither was reached |

Each call's cost is the `character-cost` header ElevenLabs returns, which matched the account's Sound Effects usage statistics exactly. This pay-as-you-go account was charged about **5.5 credits per second** requested (3 credits for 0.5 or 0.6 s, 27 for 5 s). ElevenLabs' own pages disagree with each other and with that: the capabilities page says 40 credits per second with a set duration, the API reference 20, and the help centre 11 for API users. The ledger records what was actually charged.

During rounds 1-3 the balance fell by 1,338 credits more than these calls cost, because something else used text-to-speech on the same account at the same time; each ledger row shows that as `other_account_usage_during_call`. During rounds 4-5 the balance fell by exactly the 111 credits the calls cost. The subscription endpoint's `character_count` can lag behind on this account, so the ledger reads the balance as the limit minus the larger of `character_count` and the usage statistics.

## How it was made

- **Endpoint and format.** `/v1/sound-generation` with `output_format=wav_48000`, which returns stereo 16-bit PCM, so no lossy decode is involved. Prompt influence 0.8 throughout; the hum takes used `loop: true`. Prompts describe sounds only.
- **Round 1 (40 takes, v3).** Long prompts with a shared preamble. Most results were bare clicks or steady tones.
- **Round 2 (40 takes).** Short literal prompts, the v2 model alongside v3.
- **Round 3 (12 takes).** Aimed at structures still missing (falling pair, triple pulse, ticks into a tone, install's confirming tone).
- **Round 4 (13 takes, after the review).** Raise and lower with a pitched servo and a latch, equip with grains first, a lower scan-lock ping, and a soft low airy hum. The hum and the lower ping worked; raise, lower and equip did not.
- **Round 5 (8 takes).** Raise and lower again, worded like a small lens motor. This gave a rising whirr after a click (raise l) and a falling wind-down after a latch (lower k).
- **Choosing takes.** `choices.json`, written after reading every candidate's spectrogram against the brief and the review. Each entry states why.

## Mastering (`master.py`)

- **Clean-up.** DC and everything under 35 Hz removed (under 25 Hz on the loop).
- **Stereo.** Anchor one-shots are folded to mono (the mid, or one channel where the channels cancel) and then placed on the left wrist like the synthesised set: constant-power balance -0.35 with the right ear 0.22 ms late, which measures L-R +5.0 dB throughout every Anchor clip (each 50 ms block within 4.7 to 6.0 dB). Lattice clips are centred with the side at least 20 dB under the mid; where the channels cancel, one channel is used. That makes `lattice_sync` and `lattice_objective` mono.
- **Per-name repairs from the review.**
  - `lattice_objective`: mastered from one channel, because its later notes cancel between the channels.
  - `anchor_unequip`: steady whistle lines in 2-12 kHz notched (4.79, 6.47, 3.81, 6.29 and 5.01 kHz); the strongest remaining line is 14.6 dB over its neighbourhood, down from 26.
  - `lattice_critical`: band-limited to 80 Hz-3.5 kHz (zero-phase) and every onset softened to about 2.5 ms. Energy above 4 kHz is now 45 dB under the total (the synthesised critical: 39). Energy below 40 Hz is now 30 dB under the total (was 22). The loudest 10 ms in 2-5 kHz stays at -31.1 dBFS (synthesised: -35.4), because it is the take's own 2.09 kHz partial, not the onset clicks.
  - `lattice_scan_lock` (take f): an octave down at half speed (now 1.58 kHz, under the synthesised set's 1.66 kHz cap), with the steady tone shortened by a splice of whole periods so the clip lasts 0.28 s. Its loudest 10 ms in 2-5 kHz fell from -30.7 to -44.6 dBFS.
  - `anchor_raise` (take l): ended at 0.32 s with a 35 % release, because the whirr keeps rising to the end of its generation window.
  - `anchor_hum_loop`: a blend, described below.
- **Trim and length.** Leading silence trimmed from 1 ms before the envelope first passes -45 dB re peak. A lone transient where a take runs into the end of its generation window is cut. One-shots are capped at **1.25 times the synthesised set's length for the same name**, with a raised-cosine release over the last 15 %, and flagged under 0.35 times. Every chosen clip is within -11 % to +20 % of the synthesised length, except `anchor_project_on`, which is 0.22 s against 0.55 s (a click and a short ring that is under -60 dBFS after that).
- **Levels.** Each clip's loudest 50 ms, **A-weighted** (IEC 61672, the measure `../audio` has used since its 24 Nov review), is set to the `loudness_target` that `../audio/manifest.json` gives for the same name. A look-ahead limiter (1.5 ms look-ahead, 40 ms release) may take up to 3 dB off a peak to get there; beyond that the clip sits short. Sample peak at or under -6 dBFS, 4x true peak at or under -5.5 dBFS. Only `anchor_project_on` needed the limiter: it takes the full 3 dB and still sits 1.5 dB under its target (peak -6.4, true peak -6.1 dBFS). Every other chosen clip is on target within 0.05 dB.
- **Tail.** After levelling, a clip ends 2 ms after its 2 ms envelope last passes -50 dB re peak or -60 dBFS, whichever is higher, with a 2 ms fade there. Every chosen one-shot now spends at most 1.3 ms under -50 dB re peak at its end (the review found up to 44 ms).
- **Dither.** TPDF to 16 bit. The first and last samples of every one-shot are zero.

### The hum loop

The review found the old hum (take d) 96 % above 3 kHz with its centroid at 12 kHz, likely to read as hiss. The new `out/anchor_hum_loop.wav` blends two takes. Each is cut to exactly 4.000 s from 0.25 s in, with its own continuation crossfaded into its head (equal-power sine and cosine gains), so the last sample runs straight on into the first. All filtering is done in the frequency domain, so the sum stays exactly periodic.

- **Air (take d).** Shelved -6 dB above 6 kHz.
- **Body (round 4 take g).** A soft low-mid airy hum, with its two strongest lines (443 and 597 Hz) cut 6 dB.
- **Mix.** The body is mixed in so that 35 % of the power lies above 3 kHz (41 % as measured after placement and levelling). The centroid is now 5.0 kHz and the strongest narrow line stands 9.4 dB over its neighbourhood.
- **Seam.** The jump is 0.0031 against a typical step of 0.0143, the level difference is 0.5 dB over 5 ms, and the 100 ms RMS ranges 2.3 dB across the loop.

`variants/anchor_hum_loop_b` is g alone (centroid 600 Hz, closer to a soft hum), and `_c` is d alone as before.

## Chosen takes

| Name | Raw take (model, round) | Kept variants | s | Peak dBFS | Loudest 50 ms A (target) | What it is, by spectrogram |
|---|---|---|---|---|---|---|
| anchor_raise | l (v3, 5) | i, k | 0.31 | -11.2 | -28.5 (-28.5) | click, then a pitched whirr rising 2.8 to 3.2 kHz |
| anchor_project_on | c (v3, 1) | f, b | 0.22 | -6.4 | -26.0 (-24.5) | click with a short decaying ring |
| anchor_project_off | a (v3, 1) | f, e | 0.36 | -8.8 | -27.5 (-27.5) | short shimmer ending on two ticks |
| anchor_lower | k (v2, 5) | j, g | 0.29 | -14.3 | -30.5 (-30.5) | latch transient, then a decaying wind-down falling from about 1.5 to 0.6 kHz |
| anchor_hum_loop | d + g (v3, 2 and 4) | g, d | 4.00 | -32.5 | -47.0 (-47.0) | air over a soft low-mid hum |
| anchor_app | d (v2, 2) | b | 0.22 | -18.0 | -29.5 (-29.5) | short airy swell, now mono |
| anchor_equip | b (v3, 1) | d, a | 0.47 | -6.9 | -24.5 (-24.5) | granular materialising bursts, no thunk |
| anchor_unequip | c (v3, 2) | b | 0.36 | -8.0 | -27.5 (-27.5) | soft tap, then scattering grains, whistle notched |
| anchor_inspect | f (v2, 2) | a, e | 0.72 | -11.1 | -25.5 (-25.5) | granular crackle over tonal partials |
| anchor_install | e (v3, 3) | a | 0.44 | -10.6 | -24.5 (-24.5) | clicks, then two pings at 0.3 and 0.4 s |
| anchor_error | d (v2, 2) | b | 0.19 | -7.6 | -27.5 (-27.5) | two low dull ticks |
| lattice_sync | c (v3, 2) | a | 1.51 | -13.0 | -22.5 (-22.5) | warm low harmonic swell, now mono |
| lattice_level_up | c (v3, 2) | a | 1.25 | -12.6 | -20.5 (-20.5) | arpeggio into a held chord |
| lattice_scan_lock | f (v3, 3), an octave down | h | 0.28 | -25.7 | -26.5 (-26.5) | two pulses into a short 1.58 kHz tone |
| lattice_warning | g (v2, 3) | f | 0.40 | -15.5 | -21.5 (-21.5) | falling pair of tones |
| lattice_critical | f (v3, 3) | none | 0.58 | -9.7 | -17.5 (-17.5) | three to four soft pulses near 1 and 2 kHz |
| lattice_objective | b (v3, 1), one channel | d | 0.47 | -17.1 | -22.5 (-22.5) | rising three-note figure |

## Takes not kept because the review found them unusable

These are no longer in `variants/`, and are listed in `choices.json` and in the manifest's `raw_takes_not_kept`:

- **`lattice_critical` d** (was `variants/lattice_critical_b`): broadband distortion for 0.22 s, one channel stopping dead at 0.22 s, a tick at the end, and samples at full scale in the returned file.
- **`lattice_level_up` d** (was `_b`): a tick at 1.6 s.
- **`lattice_scan_lock` b** (was `_b`): its channels are out of phase, with the mid about 15 dB under each channel.
- **`lattice_objective` a** (was `_b`): a flat held tone cut off at full level.
- **`anchor_hum_loop` b** (was `_c`): a 6.7 dB 100 ms RMS range and a 2.2 dB level step at the seam.

The old `anchor_raise` f and `anchor_lower` b were flat noise blocks with no latch (raise f's latch was its loudest moment). The old `anchor_equip` a was a dull 210 Hz thunk 8 dB under its target. All three are replaced.

## What the measurements show, and what they cannot

Measured on `out/` by `review_checks.py`:

- All 17 clips are 48 kHz, 16-bit stereo.
- No sample is at full scale, DC is 0, and energy below 40 Hz is at least 29.9 dB under the total (`lattice_critical`; the rest are at least 36 dB under).
- No channels cancel anywhere. The Anchor one-shots' correlation at the 0.22 ms lag is 0.999 or more (the review found -0.08 to 0.19 for raise, lower and app). `lattice_sync` was folded to one channel because its mid cancelled in several 50 ms blocks.
- The structures in the table come from spectrograms and envelope measurements only.

Things no take provided:

- No take puts grains first and a thunk last for `anchor_equip`, in 10 attempts over four rounds.
- No take gives a clean rising servo ending in a latch for `anchor_raise`. The chosen take puts the click first.

None of this establishes how a clip sounds: whether it is harsh, cheap, too busy, or reads as "on the wrist" or "inside the head".

## Most in need of a human ear

1. **anchor_raise and anchor_lower.** They are new takes, chosen from spectrograms alone. Raise is a click, then a rising whirr that fades out instead of latching. Lower is a ratchet-like wind-down, which could sound like a toy or a clock spring. If either sounds wrong, use the synthesised one from `../audio/out/`.
2. **anchor_hum_loop.** It is now a blend of two takes. Listen to the seam and to whether it reads as a quiet projector rather than hiss or a fan, at the in-game level of -47.
3. **lattice_scan_lock.** It is played an octave down with a splice. Listen for a phasey or smeared start (the two opening pulses are stretched to twice their length) and for the splice at 0.15 s.
4. **anchor_project_on.** It is now 0.22 s, a click and a ring, and the only clip limited (3 dB, still 1.5 dB under its target).
5. **anchor_equip.** It is granular bursts with no thunk, and 99 % of its energy lies above 3 kHz.
6. **lattice_critical.** Check whether the softened, band-limited pulses still sound urgent. Its 2.09 kHz partial keeps 2-5 kHz louder than in the synthesised critical.
7. **The review's open ear questions still stand.**
   - `lattice_level_up` and `lattice_warning` show a 20-25 Hz ripple in their envelopes.
   - `lattice_warning` may not stand apart in timbre from the warm positive cues.
   - `anchor_inspect` is a dense crackle that could sound like static.
