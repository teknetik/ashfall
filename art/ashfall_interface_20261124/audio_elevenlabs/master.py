"""Master the ElevenLabs takes in raw/ into game-ready clips and write out/, variants/, manifest.json,
spectrograms.png, candidates.png, montage_elevenlabs.wav and MONTAGE.md.

    uv run --no-project --with numpy --with scipy --with matplotlib python master.py

Revised after the independent review of 24 Nov 2026 (see README.md). Every one-shot: decoded to 48 kHz stereo
float, DC and sub-35 Hz removed, per-name repair (single channel for phase-cancelling takes, mono fold for the
Anchor, side narrowed for the Lattice, notches, band limits, softened onsets, an octave down for a too-high ping),
leading and trailing silence trimmed, length capped at 1.25x the synthesised set's slot with a release, levelled
to the synthesised set's target on the loudest 50 ms A-weighted (the measure ../audio uses since its 24 Nov
review), with a look-ahead limiter of at most 3 dB where the peak ceiling would stop the clip short, trailing
fade-out tail cut once it is 50 dB under the peak, TPDF dither to 16 bit. Anchor clips are mono placed on the left
wrist (constant-power balance -0.35, right ear 0.22 ms late); Lattice clips are centred. The hum loop blends two
looped takes, each made periodic with an equal-power crossfade of its own continuation and filtered circularly.

Nobody has listened to any of this: choices are by measurement and spectrograms only.
"""
import hashlib
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy import signal

SR = 48000
HERE = Path(__file__).resolve().parent
RAW, OUT, VAR = HERE / 'raw', HERE / 'out', HERE / 'variants'
SYNTH = HERE.parent / 'audio' / 'manifest.json'
ANCHOR_PAN, ANCHOR_ITD = -0.35, 0.00022
PEAK_CEILING_DB = -6.0
TRUE_PEAK_CEILING_DB = -5.5
LIMIT_MAX_GR_DB = 3.0          # the limiter may take at most this much off a peak; beyond it the clip sits short
LENGTH_OVER = 1.25             # one-shots are capped at 1.25x the synthesised slot (with a release)
LENGTH_UNDER = 0.35            # and flagged when shorter than 0.35x of it
LATTICE_SIDE_MAX_DB = -20.0    # Lattice clips: side at least 20 dB under the mid (they sit in the middle of the head)

# name: (slot seconds used before the synthesised manifest is read, fallback target, loop, use)
SET = {
    'anchor_raise': (0.35, -28.5, False, 'Wrist device: the arm comes up and the device unlatches.'),
    'anchor_project_on': (0.55, -24.5, False, 'Wrist device: the holographic workspace opens.'),
    'anchor_project_off': (0.3, -27.5, False, 'Wrist device: the workspace collapses.'),
    'anchor_lower': (0.25, -30.5, False, 'Wrist device: the arm goes down and the device latches.'),
    'anchor_hum_loop': (4.0, -47.0, True, 'Wrist device: very quiet bed while the workspace is open.'),
    'anchor_app': (0.2, -29.5, False, 'Wrist device: switch application or tab.'),
    'anchor_equip': (0.4, -24.5, False, 'Wrist device: an item is equipped and materialises.'),
    'anchor_unequip': (0.3, -27.5, False, 'Wrist device: an item is taken off.'),
    'anchor_inspect': (0.6, -25.5, False, 'Wrist device: the 3D item preview builds.'),
    'anchor_install': (0.5, -24.5, False, 'Wrist device: a module, mod or upgrade is installed.'),
    'anchor_error': (0.2, -27.5, False, 'Wrist device: action refused (cannot equip, no space).'),
    'lattice_sync': (1.5, -22.5, False, 'Ocular HUD: Lattice neural sync when the HUD comes up (load, wake).'),
    'lattice_level_up': (1.2, -20.5, False, 'Ocular HUD: level gained.'),
    'lattice_scan_lock': (0.3, -26.5, False, 'Ocular HUD: target identified and bracketed.'),
    'lattice_warning': (0.35, -21.5, False, 'Ocular HUD: amber caution (load, hunger, thirst, nano low).'),
    'lattice_critical': (0.5, -17.5, False, 'Ocular HUD: red critical state (health critical, hazard).'),
    'lattice_objective': (0.5, -22.5, False, 'Ocular HUD: objective updated or completed.'),
}
HEROES = ['anchor_raise', 'anchor_project_on', 'anchor_project_off', 'anchor_hum_loop',
          'anchor_equip', 'anchor_inspect', 'anchor_lower']

# per-name repairs from the 24 Nov review (applied to every take of the name, so candidates stay comparable)
FX = {
    # a steady whistle line at 4.79 kHz stood 26 dB over its neighbourhood: notch any such line in 2-12 kHz
    'anchor_unequip': {'notch_lines': (2000, 12000, 12.0)},
    # broadband clicks at each pulse onset: band-limit and soften the onsets
    'lattice_critical': {'hp': 80, 'lp': 3500, 'soften_ms': 2.5},
    # the later notes of the chosen take cancel between the channels: master from one channel
    'lattice_objective': {'single_channel': True},
}
# per-take repairs
TAKE_FX = {
    # the chosen raise keeps rising to the end of its window: end it near the review's 0.3 s, with a release
    ('anchor_raise', 'l'): {'cap_s': 0.32, 'release_frac': 0.35},
    # a 3.16 kHz ping (ticks, then tone): an octave down at half speed, then the steady tone shortened by a splice
    ('lattice_scan_lock', 'f'): {'octave_down': {'splice_at_s': 0.15, 'seconds': 0.33}},
}
# the hum is a blend: the chosen air take with its top shelved down, plus a low-mid body take, mixed so that a
# set share of the power lies above 3 kHz
HUM_BLEND = {'take': 'dg', 'air': 'd', 'body': 'g', 'air_shelf': (6000.0, -6.0), 'body_line_cut_db': -6.0,
             'share_above_3k': 0.35}
K_SOS = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585],
                  [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621]])


def _a_weighting_sos():
    """IEC 61672 A-weighting (bilinear transform of the analogue poles), 0 dB at 1 kHz; same as ../audio."""
    w = [2 * np.pi * f for f in (20.598997, 107.65265, 737.86223, 12194.217)]
    z, p, k = signal.bilinear_zpk([0, 0, 0, 0], [-w[0], -w[0], -w[1], -w[2], -w[3], -w[3]], 1.0, SR)
    sos = signal.zpk2sos(z, p, k)
    _, h = signal.sosfreqz(sos, worN=[1000.0], fs=SR)
    sos[0, :3] /= np.abs(h[0])
    return sos


A_SOS = _a_weighting_sos()


def N(s):
    return int(round(s * SR))


def db(x):
    return 20 * np.log10(max(float(x), 1e-12))


def raised(u):
    u = np.clip(u, 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * u)


def decode(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ar', str(SR),
                                   '-ac', '2', '-'])
    return np.frombuffer(raw, dtype='<f4').reshape(-1, 2).astype(float)


def loudness_max(x, win=0.05, sos=A_SOS):
    """Loudest 50 ms, A-weighted, summed over both channels with the BS.1770 offset (as ../audio/build_audio.py)."""
    pad = np.concatenate([x, np.zeros((N(win), 2))])
    k = signal.sosfilt(sos, pad, axis=0)
    ms = (k ** 2).sum(axis=1)
    c = np.convolve(ms, np.ones(N(win)) / N(win), mode='valid')
    return -0.691 + 10 * np.log10(max(c.max(), 1e-20))


def envelope(x, ms=2.0):
    e = np.abs(x).max(axis=1)
    k = max(N(ms / 1000), 1)
    return np.convolve(e, np.ones(k) / k, mode='same')


def balance(x, p):
    th = (p + 1) * np.pi / 4
    return x * np.array([np.cos(th), np.sin(th)]) * np.sqrt(2)


def place_left(x):
    d = N(ANCHOR_ITD)
    right = np.concatenate([np.zeros(d), x[:-d, 1]])
    return balance(np.stack([x[:, 0], right], axis=1), ANCHOR_PAN)


def centre(x):
    """Equalise the two channels' RMS (the Lattice sits in the middle of the head)."""
    r = np.sqrt((x ** 2).mean(axis=0)) + 1e-12
    return x * (r.mean() / r)[None, :]


def rms(v):
    return float(np.sqrt((v ** 2).mean()) + 1e-15)


def cancelling_blocks(x, block=0.05, drop_db=6.0, within_db=30.0):
    """50 ms blocks (within 30 dB of the loudest) where the mid is more than 6 dB under the channels' mean level:
    the channels cancel there on mono playback."""
    b = N(block)
    rows = []
    for i in range(0, len(x) - b + 1, b):
        seg = x[i:i + b]
        rows.append((i / SR, db(rms(seg.mean(axis=1))), db((rms(seg[:, 0]) + rms(seg[:, 1])) / 2)))
    top = max(r[2] for r in rows) if rows else 0
    return [round(t, 3) for t, m, c in rows if c > top - within_db and m < c - drop_db]


def to_mono(x, notes):
    """Fold to one channel: the mid, unless the channels cancel somewhere, then the louder channel alone."""
    bad = cancelling_blocks(x)
    if bad:
        ch = int(np.argmax([rms(x[:, 0]), rms(x[:, 1])]))
        notes['mono_from'] = f'{"LR"[ch]} channel only (mid cancels at {bad[:4]} s)'
        m = x[:, ch]
    else:
        notes['mono_from'] = 'mid (L+R)/2'
        m = x.mean(axis=1)
    return np.stack([m, m], axis=1)


def narrow(x, max_side_db, notes):
    m, s = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
    sm = db(rms(s)) - db(rms(m))
    if sm > max_side_db:
        g = 10 ** ((max_side_db - sm) / 20)
        s = s * g
        notes['side_narrowed_db'] = round(db(g), 1)
    return np.stack([m + s, m - s], axis=1)


def rbj(kind, f0, gain_db=0.0, q=0.707):
    """RBJ cookbook biquad as one sos row (peak / highshelf)."""
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / SR
    al = np.sin(w0) / (2 * q)
    c = np.cos(w0)
    if kind == 'peak':
        b = [1 + al * A, -2 * c, 1 - al * A]
        a = [1 + al / A, -2 * c, 1 - al / A]
    else:  # highshelf
        sq = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + sq), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sq)]
        a = [(A + 1) - (A - 1) * c + sq, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sq]
    return np.array([[*(np.array(b) / a[0]), 1.0, a[1] / a[0], a[2] / a[0]]])


def circular_filter(x, sos):
    """Apply a filter's response in the frequency domain, so a loop stays exactly periodic."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    _, h = signal.sosfreqz(sos, worN=f, fs=SR)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * h[:, None], n, axis=0)


def zero_phase(x, sos):
    pad = N(0.03)
    y = np.vstack([np.zeros((pad, 2)), x, np.zeros((pad, 2))])
    return signal.sosfiltfilt(sos, y, axis=0)[pad:-pad]


def spectral_lines(m, lo, hi, min_db, nper=4096):
    """Narrow lines standing min_db over the median of their +-1/3 octave neighbourhood, strongest first."""
    f, p = signal.welch(m, SR, nperseg=min(nper, len(m)))
    out = []
    for i in range(1, len(f) - 1):
        if not (lo <= f[i] <= hi) or p[i] < p[i - 1] or p[i] < p[i + 1]:
            continue
        nb = (f > f[i] / 2 ** (1 / 3)) & (f < f[i] * 2 ** (1 / 3))
        r = 10 * np.log10(p[i] / np.median(p[nb]))
        if r >= min_db:
            # refine by a parabola through the three bins
            a, b, c = np.log(p[i - 1:i + 2])
            off = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0
            out.append((round(float(r), 1), round(float(f[i] + off * (f[1] - f[0])), 1)))
    return sorted(out, reverse=True)


def soften_onsets(x, ms):
    """Make every onset rise over about `ms` (10-90 %): a gain that lets an attack-limited follower of the peak
    envelope catch up with the envelope itself. Falling parts are untouched."""
    e = np.abs(x).max(axis=1)
    rel = np.exp(-1 / (0.005 * SR))
    fast = np.empty_like(e)
    v = 0.0
    for i, s in enumerate(e):
        v = s if s > v else v * rel
        fast[i] = v
    a = 1 - np.exp(-1 / (ms / 1000 / 2.2 * SR))
    slow = np.empty_like(e)
    v = 0.0
    for i, s in enumerate(fast):
        v = v + a * (s - v) if s > v else s
        slow[i] = v
    g = np.clip(slow / (fast + 1e-12), 0, 1)
    k = max(N(0.0003), 1)
    g = np.convolve(g, np.ones(k) / k, mode='same')
    return x * g[:, None]


def true_peak(x):
    return float(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max())


def limiter(x, ceiling, lookahead=0.0015, release=0.04):
    """Look-ahead peak limiter (gain falls in a straight ramp over the look-ahead, recovers exponentially)."""
    up = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(axis=1).reshape(-1, 4).max(axis=1)[:len(x)]
    need = np.minimum(1.0, ceiling / np.maximum(up, 1e-12))
    L = max(N(lookahead), 1)
    padded = np.concatenate([need, np.ones(L)])
    fwd = np.lib.stride_tricks.sliding_window_view(padded, L + 1).min(axis=1)[:len(x)]
    ramp = np.convolve(np.concatenate([np.ones(L - 1), fwd]), np.ones(L) / L, mode='valid')[:len(x)]
    g = np.empty_like(ramp)
    r = np.exp(-1 / (release * SR))
    v = 1.0
    for i, t in enumerate(ramp):
        v = t if t < v else t - (t - v) * r
        g[i] = v
    return x * g[:, None], float(db(g.min()))


def level(x, target):
    """Gain to the A-weighted target; where that would pass the ceilings, limit by up to LIMIT_MAX_GR_DB, and
    beyond that sit short of the target."""
    tp_ceiling = 10 ** ((TRUE_PEAK_CEILING_DB - 0.1) / 20)
    pk_ceiling = 10 ** ((PEAK_CEILING_DB - 0.1) / 20)
    ceiling = min(tp_ceiling, pk_ceiling)
    info = {'limiter_gain_reduction_db': 0.0}
    y = x * 10 ** ((target - loudness_max(x)) / 20)
    over = max(true_peak(y) / tp_ceiling, np.abs(y).max() / pk_ceiling)
    if over > 1:
        # how far the peak would have to come down; reduce the overall gain by what the limiter may not take
        excess_db = db(over)
        pre = max(0.0, excess_db - LIMIT_MAX_GR_DB)
        y = y * 10 ** (-pre / 20)
        for _ in range(4):
            z, gr = limiter(y, ceiling)
            short = target - loudness_max(z)
            if short <= 0.05 or pre > 0:
                break
            y = y * 10 ** (min(short, LIMIT_MAX_GR_DB + gr) / 20)  # gr is negative
        y, gr = limiter(y, ceiling)
        info['limiter_gain_reduction_db'] = round(-gr, 2)
    # final safety: plain gain under both ceilings
    g = min(1.0, pk_ceiling / np.abs(y).max(), tp_ceiling / true_peak(y))
    y = y * g
    info['short_of_target_db'] = round(max(0.0, target - loudness_max(y)), 2)
    return y, info


def dither(x, rng, mask=None):
    d = (rng.uniform(-0.5, 0.5, x.shape) + rng.uniform(-0.5, 0.5, x.shape)) / 32768
    if mask is not None:
        d *= mask[:, None]
    return np.clip(np.round((x + d) * 32767), -32767, 32767).astype(np.int16)


def octave_down(x, splice_at_s, seconds):
    """Half speed (an octave down, twice as long), then the steady tone after splice_at_s is shortened so the
    clip lasts `seconds`. The removed span is a whole number of periods of the dominant tone and the join is a
    10 ms linear crossfade of two in-phase stretches of the same tone."""
    e = envelope(x)
    x = x[:min(len(x), int(np.flatnonzero(e > e.max() * 10 ** (-50 / 20))[-1]) + N(0.003))]
    y = signal.resample_poly(x, 2, 1, axis=0)
    m = y.mean(axis=1)
    f, p = signal.welch(m, SR, nperseg=4096)
    f0 = f[np.argmax(p * (f > 300))]
    cut = len(y) - N(seconds)
    if cut <= 0:
        return y, {'octave_down_f0_hz': round(float(f0), 1)}
    period = SR / f0
    cut = int(round(round(cut / period) * period))
    a, xf = N(splice_at_s), N(0.01)
    u = np.linspace(0, 1, xf)[:, None]
    join = y[a:a + xf] * (1 - u) + y[a + cut:a + cut + xf] * u
    out = np.concatenate([y[:a], join, y[a + cut + xf:]])
    return out, {'octave_down_f0_hz': round(float(f0), 1), 'octave_down_splice_s': [round(a / SR, 3),
                                                                                    round((a + cut) / SR, 3)]}


def master_oneshot(x, name, take, target_db, rng, slot_s):
    fx, tfx = FX.get(name, {}), TAKE_FX.get((name, take), {})
    notes = {}
    x = x - x.mean(axis=0)
    if 'octave_down' in tfx:
        x, n2 = octave_down(x, **tfx['octave_down'])
        notes.update(n2)
    # causal high-pass from rest takes DC and sub-35 Hz rumble out
    x = signal.sosfilt(signal.butter(4, 35, 'high', fs=SR, output='sos'), np.vstack([x, np.zeros((N(0.02), 2))]), axis=0)
    # stereo: one channel where the channels cancel, mono for the Anchor, a narrow image for the Lattice
    if fx.get('single_channel'):
        ch = int(np.argmax([rms(x[:, 0]), rms(x[:, 1])]))
        notes['mono_from'] = f'{"LR"[ch]} channel only (requested: the channels cancel in this take)'
        x = np.stack([x[:, ch], x[:, ch]], axis=1)
    elif name.startswith('anchor'):
        x = to_mono(x, notes)
    else:
        if cancelling_blocks(x):
            x = to_mono(x, notes)
        else:
            x = narrow(x, LATTICE_SIDE_MAX_DB, notes)
    if 'notch_lines' in fx:
        lo, hi, min_db = fx['notch_lines']
        lines = []
        for r, f0 in spectral_lines(x.mean(axis=1), lo, hi, min_db):
            if len(lines) < 5 and all(abs(f0 - g) > 150 for _, g in lines):
                lines.append((r, f0))
        for r, f0 in lines:
            x = zero_phase(x, signal.tf2sos(*signal.iirnotch(f0, 25, fs=SR)))
        notes['notched_lines'] = [{'hz': f0, 'db_over_neighbourhood': r} for r, f0 in lines]
    if 'hp' in fx:
        x = zero_phase(x, signal.butter(2, fx['hp'], 'high', fs=SR, output='sos'))
        notes['high_pass_hz'] = fx['hp']
    if 'lp' in fx:
        x = zero_phase(x, signal.butter(4, fx['lp'], 'low', fs=SR, output='sos'))
        notes['low_pass_hz'] = fx['lp']
    if 'soften_ms' in fx:
        x = soften_onsets(x, fx['soften_ms'])
        notes['onsets_softened_ms'] = fx['soften_ms']
    # trim: start 1 ms before the envelope first passes lead_db re its peak, end 3 ms after it last passes -50 dB
    e = envelope(x)
    pk = e.max()
    on = np.flatnonzero(e > pk * 10 ** (fx.get('lead_db', -45) / 20))
    off = np.flatnonzero(e > pk * 10 ** (-50 / 20))
    a, b = max(on[0] - N(0.001), 0), min(off[-1] + N(0.003), len(x))
    lead, tail = a / SR, (len(x) - b) / SR
    x = x[a:b]
    # a lone transient where the sound runs into the very end of the generation window: cut 5 ms before it
    e = envelope(x)
    k30 = N(0.03)
    if tail < 0.01 and len(x) > N(0.15) and e[-k30:].max() > 0.5 * e[:-k30].max():
        body = e[:-k30]
        thr = 2.5 * np.median(body[-N(0.08):]) + 1e-9
        onset = len(x) - k30 + int(np.argmax(e[-k30:] > max(thr, 0.25 * e[-k30:].max())))
        if onset > N(0.1):
            x = x[:max(onset - N(0.005), 1)]
            notes['end_transient_removed_at_s'] = round(onset / SR, 3)
    # cap the length at 1.25x the synthesised slot with a raised-cosine release over the last 15 %
    cap = N(tfx.get('cap_s', fx.get('cap_s', LENGTH_OVER * slot_s)))
    rel_n = 0
    if len(x) > cap:
        x = x[:cap].copy()
        rel_n = N(tfx.get('release_frac', 0.15) * cap / SR)
        notes['tail_capped_at_s'] = round(cap / SR, 3)
    if name.startswith('anchor'):
        x = place_left(x)
    else:
        x = centre(x)
    t = np.arange(len(x)) / SR
    fade = raised(t / 0.002) * raised((t[-1] - t) / max(0.005, rel_n / SR))
    x = x * fade[:, None]
    # remove what DC is left with an offset shaped like the clip's own envelope (both ends stay at zero)
    env = signal.sosfiltfilt(signal.butter(2, 150, 'low', fs=SR, output='sos'), np.abs(x).mean(axis=1))
    env = np.clip(env, 0, None) * fade
    x = x - (x.mean(axis=0) / (env.mean() + 1e-12))[None, :] * env[:, None]
    x, linfo = level(x, target_db)
    notes.update(linfo)
    # tighter tail: end 2 ms after the 2 ms envelope last passes -50 dB re peak or -60 dBFS, whichever is higher,
    # with a 2 ms fade to zero there
    e = envelope(x)
    last = int(np.flatnonzero(e > max(e.max() * 10 ** (-50 / 20), 10 ** (-60 / 20)))[-1])
    end = min(len(x), last + N(0.002))
    if end < len(x):
        notes['faded_tail_cut_s'] = round((len(x) - end) / SR, 4)
        x = x[:end].copy()
        fade = fade[:end].copy()
        u = np.arange(N(0.002))[::-1] / N(0.002)
        x[-len(u):] *= raised(u)[:, None]
        fade[-len(u):] *= raised(u)
    x[-1] = 0
    fade[-1] = 0
    return dither(x, rng, mask=(fade > 0).astype(float)), {'trimmed_lead_s': round(lead, 4),
                                                           'trimmed_tail_s': round(tail, 4), **notes}


def loop_layer(x, seconds=4.0, xfade=0.5, offset=0.25):
    """Equal-power crossfade loop: out[i] = x[o+i] for i >= X; for i < X the head fades in (sin) while the
    continuation x[o+T+i] fades out (cos), so out[T-1] -> out[0] is x[o+T-1] -> x[o+T]: continuous."""
    T, X, o = N(seconds), N(xfade), N(offset)
    if len(x) < o + T + X:
        o = max(len(x) - T - X, 0)
    seg = x[o:o + T + X]
    u = np.arange(X) / X
    gin, gout = np.sin(np.pi / 2 * u), np.cos(np.pi / 2 * u)
    out = seg[:T].copy()
    out[:X] = seg[:X] * gin[:, None] + seg[T:T + X] * gout[:, None]
    return out, o / SR


def share_above(x, fc=3000.0):
    f, p = signal.welch(x.mean(axis=1), SR, nperseg=8192)
    return float(p[f > fc].sum() / p.sum())


def finish_loop(out, name, target_db, rng):
    out = centre(out)
    if name.startswith('anchor'):
        # circular right-ear delay keeps the clip periodic, then the same balance as the one-shots
        out = balance(np.stack([out[:, 0], np.roll(out[:, 1], N(ANCHOR_ITD))], axis=1), ANCHOR_PAN)
    spec = np.fft.rfft(out, axis=0)
    spec[np.fft.rfftfreq(len(out), 1 / SR) < 25] = 0
    out = np.fft.irfft(spec, len(out), axis=0)
    out, linfo = level(out, target_db)
    return dither(out, rng), linfo


def master_loop(x, name, target_db, rng):
    out, off = loop_layer(x)
    q, linfo = finish_loop(out, name, target_db, rng)
    return q, {'loop_offset_s': off, 'crossfade_s': 0.5, 'crossfade': 'equal-power sin/cos', **linfo}


def master_hum_blend(raws, name, target_db, rng):
    """Air take with its top shelved down, plus a low-mid body take with its strongest line cut, mixed so that
    HUM_BLEND['share_above_3k'] of the power lies above 3 kHz. Both layers are looped the same way and filtered
    circularly, so the sum is exactly periodic."""
    cfg = HUM_BLEND
    air, o1 = loop_layer(raws[cfg['air']])
    body, o2 = loop_layer(raws[cfg['body']])
    fs, gdb = cfg['air_shelf']
    air = circular_filter(air, rbj('highshelf', fs, gdb, 0.707))
    cuts = []
    for r, f0 in spectral_lines(body.mean(axis=1), 150, 2000, 8.0, nper=8192):
        if len(cuts) < 2 and all(abs(f0 - g) > 60 for _, g in cuts):
            cuts.append((r, f0))
    for r, f0 in cuts:
        body = circular_filter(body, rbj('peak', f0, cfg['body_line_cut_db'], 6.0))
    air, body = air / rms(air), body / rms(body)
    lo, hi = -40.0, 40.0   # body gain in dB relative to the air, found by bisection on the share above 3 kHz
    for _ in range(40):
        mid = (lo + hi) / 2
        s = share_above(air + body * 10 ** (mid / 20))
        lo, hi = (mid, hi) if s > cfg['share_above_3k'] else (lo, mid)
    gbody = (lo + hi) / 2
    out = air + body * 10 ** (gbody / 20)
    q, linfo = finish_loop(out, name, target_db, rng)
    return q, {'blend': {'air_take': cfg['air'], 'air_loop_offset_s': o1, 'air_high_shelf': {'hz': fs, 'db': gdb},
                         'body_take': cfg['body'], 'body_loop_offset_s': o2,
                         'body_line_cuts': [{'hz': f0, 'db': cfg['body_line_cut_db'], 'q': 6.0,
                                             'line_db_over_neighbourhood': r} for r, f0 in cuts],
                         'body_gain_db_re_air_rms': round(gbody, 2), 'share_above_3k_target': cfg['share_above_3k']},
               'crossfade_s': 0.5, 'crossfade': 'equal-power sin/cos', **linfo}


def sub_bass_db(x, fc=40.0):
    n = max(len(x), N(0.5))
    spec = np.abs(np.fft.rfft(x.mean(axis=1), n=n)) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    return 10 * np.log10((spec[f < fc].sum() + 1e-30) / (spec.sum() + 1e-30))


def band_max10(x, lo, hi):
    y = signal.sosfilt(signal.butter(4, [lo, hi], 'bandpass', fs=SR, output='sos'),
                       np.concatenate([x.mean(axis=1), np.zeros(N(0.02))]))
    k = N(0.01)
    return db(np.sqrt(np.convolve(y ** 2, np.ones(k) / k, mode='same')).max())


def spectral_stats(x):
    m = x.mean(axis=1)
    f, P = signal.welch(m, SR, nperseg=min(4096, len(m)))
    P = P + 1e-20
    band = (f > 100) & (f < 16000)
    flat = float(np.exp(np.mean(np.log(P[band]))) / np.mean(P[band]))
    centroid = float((f * P).sum() / P.sum())
    return flat, centroid, float(P[f > 3000].sum() / P.sum())


def stereo_stats(x):
    L, R = x[:, 0], x[:, 1]
    d = N(ANCHOR_ITD)
    M, S = (L + R) / 2, (L - R) / 2
    b = N(0.05)
    blocks = [(db(rms(L[i:i + b])), db(rms(R[i:i + b]))) for i in range(0, len(x) - b + 1, b)]
    top = max(max(p) for p in blocks) if blocks else 0
    lr = [a - c for a, c in blocks if max(a, c) > top - 30]
    return {'side_minus_mid_db': round(db(rms(S)) - db(rms(M)), 1),
            'corr_at_itd_lag': round(float(np.corrcoef(L[:-d], R[d:])[0, 1]), 3),
            'lr_db_range_50ms_blocks': [round(min(lr), 1), round(max(lr), 1)] if lr else None,
            'cancelling_blocks_s': cancelling_blocks(x)}


def measure(q, slot_s, loop, target):
    x = q.astype(float) / 32768
    n = len(x)
    peak = np.abs(x).max()
    tp = true_peak(x)
    win = min(0.01, 0.15 * n / SR)
    m = (x ** 2).mean(axis=1)
    k = max(N(win), 1)
    st = np.sqrt(np.convolve(m, np.ones(k) / k, mode='valid'))
    bal = db(rms(x[:, 0])) - db(rms(x[:, 1]))
    flat, centroid, hf3 = spectral_stats(x)
    la = float(loudness_max(x))
    info = {'seconds': round(n / SR, 4), 'slot_seconds_synth': slot_s, 'length_vs_slot_pct': round(100 * (n / SR / slot_s - 1)),
            'peak_dbfs': round(db(peak), 2), 'true_peak_dbfs': round(db(tp), 2),
            'rms_dbfs': round(db(rms(x)), 2), 'short_term_max_rms_dbfs': round(db(st.max()), 2),
            'loudness_max_50ms_a': round(la, 1), 'loudness_target': target,
            'loudness_a_minus_target_db': round(la - target, 1),
            'loudness_max_50ms_k': round(float(loudness_max(x, sos=K_SOS)), 1),
            'below_40hz_db': round(float(sub_bass_db(x)), 1),
            'balance_left_minus_right_db': round(float(bal), 2), 'dc_max': round(float(np.abs(x.mean(axis=0)).max()), 6),
            'spectral_flatness': round(flat, 3), 'spectral_centroid_hz': round(centroid),
            'share_above_3k': round(hf3, 3), 'band_2_5k_max10ms_dbfs': round(band_max10(x, 2000, 5000), 1),
            **stereo_stats(x)}
    problems = []
    if db(peak) > PEAK_CEILING_DB + 1e-6:
        problems.append('peak above -6 dBFS')
    if db(tp) > TRUE_PEAK_CEILING_DB:
        problems.append('true peak above -5.5 dBFS')
    if info['dc_max'] > 0.001:
        problems.append('DC')
    if info['below_40hz_db'] > -20:
        problems.append('energy below 40 Hz')
    if la < target - 1.6:
        problems.append(f'{target - la:.1f} dB under its A-weighted target')
    if info['cancelling_blocks_s']:
        problems.append('channels cancel in places')
    if loop:
        steps = np.abs(np.diff(x, axis=0))
        jump = float(np.abs(x[0] - x[-1]).max())
        typical = float(np.percentile(steps, 99.5))
        kk = N(0.005)
        head, tail = x[:kk], x[-kk:]
        lvl = abs(db(rms(head)) - db(rms(tail)))
        sh = np.abs(np.fft.rfft(head.mean(axis=1) * np.hanning(kk)))
        stl = np.abs(np.fft.rfft(tail.mean(axis=1) * np.hanning(kk)))
        corr = float(np.dot(sh, stl) / (np.linalg.norm(sh) * np.linalg.norm(stl) + 1e-12))
        blk = N(0.1)
        r = [db(rms(x[i:i + blk])) for i in range(0, n - blk + 1, blk)]
        wrap = np.concatenate([x[-blk:], x[:blk]])
        lines = spectral_lines(x.mean(axis=1), 60, 16000, 0.0, nper=8192)[:1]
        info['seam'] = {'jump': round(jump, 6), 'typical_step_p99_5': round(typical, 6),
                        'level_diff_db_first_last_5ms': round(lvl, 2), 'spectral_corr_first_last_5ms': round(corr, 3),
                        'rms_100ms_spread_db': round(float(max(r) - min(r)), 2),
                        'level_diff_db_100ms_either_side': round(abs(db(rms(wrap[:blk])) - db(rms(wrap[blk:]))), 2)}
        info['strongest_line'] = {'db_over_neighbourhood': lines[0][0], 'hz': lines[0][1]} if lines else None
        if jump > max(typical, 2 / 32768):
            problems.append('seam jump larger than a typical step')
        if lvl > 3:
            problems.append('seam level differs')
        if corr < 0.8:
            problems.append('seam spectra differ')
    else:
        if np.abs(q[0]).max() > 1 or np.abs(q[-1]).max() > 1:
            problems.append('does not start and end at silence')
        e = envelope(x)
        above = np.flatnonzero(e > e.max() * 10 ** (-50 / 20))
        info['tail_under_m50db_re_peak_ms'] = round(1000 * (n - 1 - above[-1]) / SR, 1)
        a, b = n - N(0.005) - k, n - N(0.005)
        pre = rms(x[a:b])
        info['level_before_end_fade_db_re_max'] = round(db(pre) - db(st.max()), 1)
        if db(pre) > db(st.max()) - 20:
            problems.append('still sounding before the end fade')
        info['time_to_loudest_s'] = round(int(np.argmax(st)) / SR, 3)
        e1 = np.convolve(np.abs(x).max(axis=1), np.ones(N(0.001)) / N(0.001), mode='same')
        i = int(np.argmax(e1))
        j = i
        while j > 0 and e1[j] > 0.1 * e1[i]:
            j -= 1
        kk = j
        while kk < i and e1[kk] < 0.9 * e1[i]:
            kk += 1
        info['attack_10_90_ms_loudest_event'] = round(1000 * (kk - j) / SR, 2)
        if n / SR > LENGTH_OVER * slot_s + 0.002:
            problems.append(f'length {n / SR:.3f} s over 1.25x the synthesised {slot_s} s')
        if n / SR < LENGTH_UNDER * slot_s:
            problems.append(f'length {n / SR:.3f} s under 0.35x the synthesised {slot_s} s')
    return info, problems


def score(name, info, problems, raw_clip_frac, target, loop):
    """Lower is better (used only where choices.json gives no order)."""
    s = 2 * len(problems) + 50 * raw_clip_frac
    if loop:
        s += 0.15 * info['seam']['rms_100ms_spread_db'] + 2 * (1 - info['spectral_flatness'])
    else:
        s += 4 * abs(info['seconds'] / target - 1)
        s += 0.05 * max(0, info['level_before_end_fade_db_re_max'] + 35)
        if name.startswith('lattice'):
            s += 3 * info['spectral_flatness']
    s += 0.1 * max(0, info['below_40hz_db'] + 30)
    return round(float(s), 3)


def write_wav(path, q):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.astype('<i2').tobytes())


def read_wav(path):
    with wave.open(str(path), 'rb') as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, 2)


def synth_info():
    """Target (A-weighted loudest 50 ms) and slot length from the synthesised set's manifest."""
    targets, slots = {}, {}
    if SYNTH.exists():
        for c in json.loads(SYNTH.read_text()).get('clips', []):
            if not c.get('file', '').endswith(c['name'] + '.wav'):
                continue
            if 'loudness_target' in c:
                targets[c['name']] = c['loudness_target']
            if 'seconds' in c:
                slots[c['name']] = c['seconds']
    return targets, slots


def sheet(clips, path, cols=6, title=None, dpi=80):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows = int(np.ceil(len(clips) / cols))
    fig = plt.figure(figsize=(cols * 3.0, rows * 2.9), facecolor='#101418')
    gs = fig.add_gridspec(rows * 4, cols, hspace=1.1, wspace=0.25, top=0.96, bottom=0.01, left=0.03, right=0.99)
    for i, (label, q, info, chosen) in enumerate(clips):
        r, c = divmod(i, cols)
        ax = fig.add_subplot(gs[r * 4:r * 4 + 2, c])
        aw = fig.add_subplot(gs[r * 4 + 2, c])
        x = q.astype(float).mean(axis=1) / 32768
        nper = 256 if len(x) < 9600 else 1024
        f, tt, Z = signal.stft(x, SR, nperseg=nper, noverlap=nper * 3 // 4)
        S = 20 * np.log10(np.maximum(2 * np.abs(Z), 1e-9))
        ax.pcolormesh(tt, np.maximum(f, 1), S, vmin=-110, vmax=-20, cmap='magma', shading='auto')
        ax.set_yscale('log')
        ax.set_ylim(60, 20000)
        ax.set_xlim(0, len(x) / SR)
        ax.set_yticks([100, 1000, 10000])
        ax.set_yticklabels(['100', '1k', '10k'])
        ax.set_xticks([])
        ax.tick_params(colors='#808890', labelsize=6)
        col = '#e0a040' if label.startswith('anchor') else '#39c6d6'
        ax.set_title(f"{label}{'  [OUT]' if chosen else ''}\n{info['seconds']:.2f}s pk {info['peak_dbfs']:.0f} "
                     f"A {info['loudness_max_50ms_a']:.0f} L-R {info['balance_left_minus_right_db']:+.1f}",
                     fontsize=6.5, color=col if chosen else '#a0a8b0', pad=2)
        t = np.arange(len(q)) / SR
        aw.plot(t, q[:, 0] / 32768, lw=0.3, color='#e0a040')
        aw.plot(t, q[:, 1] / 32768, lw=0.3, color='#39c6d6', alpha=0.7)
        aw.set_xlim(0, len(q) / SR)
        lim = max(np.abs(q).max() / 32768, 1e-4)
        aw.set_ylim(-lim, lim)
        aw.set_yticks([])
        aw.set_facecolor('#101418')
        aw.tick_params(colors='#808890', labelsize=5)
        for a in (ax, aw):
            for s in a.spines.values():
                s.set_color('#30363c')
    fig.suptitle((title or 'ElevenLabs interface takes. [OUT] = chosen take.') +
                 '\nSpectrogram: mid channel, dBFS -110..-20, log 60 Hz-20 kHz. Waveform: L amber, R cyan, scaled to '
                 'each clip. A = loudest 50 ms A-weighted.', color='#d0d4d8', fontsize=10, y=1.0)
    fig.savefig(path, dpi=dpi, facecolor=fig.get_facecolor(), bbox_inches='tight')
    plt.close(fig)


def montage(groups, path, md_path):
    gap, name_gap = N(0.5), N(1.0)
    parts, pos = [np.zeros((N(0.3), 2), np.int16)], N(0.3)
    lines = ['# Montage order (ElevenLabs takes)', '',
             '`montage_elevenlabs.wav` (48 kHz, 16 bit, stereo) plays every mastered clip at its game level: '
             'each name\'s takes back to back (0.5 s apart, chosen take first), 1.0 s between names. '
             'The hum loop plays two cycles of each take so the seam can be heard. Nothing has been normalised '
             'for the montage. Nobody has listened to it yet.', '',
             '| # | Starts at | File | Name | Take from raw | Chosen | Length (s) | Peak (dBFS) | Loudest 50 ms (A) |',
             '|---|---|---|---|---|---|---|---|---|']
    i = 0
    for name, items in groups:
        for j, (file, rawtake, q, info, chosen) in enumerate(items):
            i += 1
            body = np.concatenate([q, q]) if name.endswith('_loop') else q
            lines.append(f'| {i} | {pos / SR:6.2f} s | {file}{" (x2)" if name.endswith("_loop") else ""} | {name} | '
                         f'{rawtake} | {"yes" if chosen else ""} | {info["seconds"]} | {info["peak_dbfs"]} | '
                         f'{info["loudness_max_50ms_a"]} |')
            parts += [body, np.zeros((gap, 2), np.int16)]
            pos += len(body) + gap
        parts.append(np.zeros((name_gap - gap, 2), np.int16))
        pos += name_gap - gap
    write_wav(path, np.concatenate(parts))
    lines += ['', f'Total length {pos / SR:.1f} s.', '']
    md_path.write_text('\n'.join(lines))


def main():
    OUT.mkdir(exist_ok=True)
    VAR.mkdir(exist_ok=True)
    st, ss = synth_info()
    targets = {**{k: v[1] for k, v in SET.items()}, **st}
    slots = {**{k: v[0] for k, v in SET.items()}, **ss}
    prompts = {(p['name'], p['take']): p for p in json.loads((HERE / 'prompts.json').read_text())}
    choices = json.loads((HERE / 'choices.json').read_text())
    for old in list(OUT.glob('*.wav')) + list(VAR.glob('*.wav')):
        old.unlink()
    manifest, sheet_clips, groups, failures, all_cands, omitted = [], [], [], {}, [], []
    for name, (_, _, loop, use) in SET.items():
        takes = sorted(RAW.glob(name + '_[a-z].*'))
        choice = choices.get(name, {})
        cand, raws = [], {}
        for path in takes:
            take = path.stem.rsplit('_', 1)[1]
            x = decode(path)
            raws[take] = x
            raw_clip = float((np.abs(x) >= 0.999).mean())
            rng = np.random.default_rng(int(hashlib.sha256(path.stem.encode()).hexdigest()[:8], 16))
            q, extra = master_loop(x, name, targets[name], rng) if loop else \
                master_oneshot(x, name, take, targets[name], rng, slots[name])
            info, problems = measure(q, slots[name], loop, targets[name])
            info.update(extra)
            info['raw_seconds'] = round(len(x) / SR, 3)
            info['raw_clipped_fraction'] = round(raw_clip, 6)
            sc = score(name, info, problems, raw_clip, slots[name], loop)
            cand.append((sc, take, path, q, info, problems))
        if name == 'anchor_hum_loop':
            rng = np.random.default_rng(int(hashlib.sha256(b'anchor_hum_loop_dg').hexdigest()[:8], 16))
            q, extra = master_hum_blend(raws, name, targets[name], rng)
            info, problems = measure(q, slots[name], True, targets[name])
            info.update(extra)
            cand.append((score(name, info, problems, 0.0, slots[name], True), HUM_BLEND['take'], None, q, info,
                         problems))
        for sc, take, path, q, info, problems in sorted(cand, key=lambda c: c[1]):
            model = prompts.get((name, take), {}).get('settings', {}).get('model_id', '')[-2:] if path else 'mix'
            all_cands.append((f'{name} raw {take} {model}', q, info, False))
        keep = choice.get('keep') or [c[1] for c in sorted(cand, key=lambda c: c[0])][:3 if name in HEROES else 2]
        if choice.get('omit'):
            omitted.append({'name': name, 'reason': choice['omit'], 'fallback': f'../audio/out/{name}.wav'})
        unusable = choice.get('unusable', {})
        by_take = {c[1]: c for c in cand}
        kept = [by_take[t] for t in keep if t in by_take]
        unused = [{'raw_take': c[1], 'seconds': c[4]['seconds'], 'problems': c[5],
                   **({'unusable': unusable[c[1]]} if c[1] in unusable else {})}
                  for c in sorted(cand, key=lambda c: c[1]) if c[1] not in keep]
        items = []
        for rank, (sc, take, path, q, info, problems) in enumerate(kept):
            to_out = rank == 0 and not choice.get('omit')
            vidx = rank - (0 if choice.get('omit') else 1)
            dest = OUT / f'{name}.wav' if to_out else VAR / f'{name}_{"bcd"[vidx]}.wav'
            write_wav(dest, q)
            assert np.array_equal(read_wav(dest), q)
            rel = str(dest.relative_to(HERE))
            raw_rel = str(path.relative_to(HERE)) if path else \
                [f'raw/{name}_{HUM_BLEND["air"]}.wav', f'raw/{name}_{HUM_BLEND["body"]}.wav']
            prompt = prompts.get((name, take), {}).get('prompt') if path else \
                [prompts.get((name, HUM_BLEND[k]), {}).get('prompt') for k in ('air', 'body')]
            entry = {'name': name, 'system': name.split('_')[0], 'file': rel, **info, 'loop': loop, 'use': use,
                     'raw': raw_rel, 'raw_take': take, 'prompt': prompt,
                     'model_id': prompts.get((name, take), {}).get('settings', {}).get('model_id') if path else
                     'mix of two eleven_text_to_sound_v3 takes', 'problems': problems,
                     'sha256': hashlib.sha256(dest.read_bytes()).hexdigest()}
            if rank == 0:
                entry['chosen_by'] = choice.get('reason', 'lowest selection score')
                entry['variants'] = [str((VAR / f'{name}_{"bcd"[k - (0 if choice.get("omit") else 1)]}.wav')
                                         .relative_to(HERE)) for k in range(1 if not choice.get('omit') else 0,
                                                                           len(kept))]
                if choice.get('omit'):
                    entry['not_in_out'] = choice['omit']
                if unused:
                    entry['raw_takes_not_kept'] = unused
                manifest.append(entry)
                if choice.get('omit'):
                    manifest[-1].setdefault('variant_details', []).append(dict(entry))
            else:
                manifest[-1].setdefault('variant_details', []).append(entry)
            items.append((rel, take, q, info, to_out))
            sheet_clips.append((Path(rel).stem, q, info, to_out))
            if problems:
                failures[rel] = problems
            print(f'{rel:38s} raw {take:2s} {info["seconds"]:.3f}s pk {info["peak_dbfs"]:6.1f} tp {info["true_peak_dbfs"]:6.1f} '
                  f'A {info["loudness_max_50ms_a"]:6.1f} ({info["loudness_a_minus_target_db"]:+.1f}) '
                  f'L-R {info["balance_left_minus_right_db"]:+5.1f} S-M {info["side_minus_mid_db"]:+6.1f} '
                  f'cen {info["spectral_centroid_hz"]:5d} >3k {info["share_above_3k"]:.2f} '
                  f'lim {info.get("limiter_gain_reduction_db", 0):.1f} {"; ".join(problems)}')
        groups.append((name, items))
    (HERE / 'manifest.json').write_text(json.dumps({
        'generator': 'master.py (sources: ElevenLabs eleven_text_to_sound_v3 and _v2 via generate.py)',
        'format': {'sample_rate': SR, 'bits': 16, 'channels': 2},
        'levels': 'loudest 50 ms, A-weighted (IEC 61672, as ../audio since its 24 Nov review), matched to the '
                  'synthesised set\'s loudness_target for the same name; a look-ahead limiter takes at most 3 dB off '
                  'a peak to get there, beyond which the clip sits short (short_of_target_db). Sample peak <= -6 '
                  'dBFS, 4x true peak <= -5.5 dBFS. Import in Unity without Normalize and without Force To Mono',
        'lengths': 'one-shots are capped at 1.25x the synthesised set\'s length for the same name (slot_seconds_synth) '
                   'with a release, and flagged under 0.35x; length_vs_slot_pct gives each clip\'s difference',
        'stereo': 'Anchor one-shots are mono (mid, or one channel where the channels cancel) placed on the left '
                  'wrist: balance -0.35 and the right ear 0.22 ms late. Lattice clips are centred with the side at '
                  'least 20 dB under the mid (mono where the channels cancel). The hum loop keeps its stereo air',
        'verified_by': 'measurement and spectrograms only; nobody has listened to these clips',
        'selection': 'the take order in choices.json, written from spectrograms and these measurements',
        'not_in_out': omitted,
        'clips': manifest}, indent=1) + '\n')
    sheet(sheet_clips, HERE / 'spectrograms.png')
    sheet(all_cands, HERE / 'candidates.png', cols=8, dpi=110,
          title='Every raw take mastered the same way (raw letter, model v2/v3)')
    montage(groups, HERE / 'montage_elevenlabs.wav', HERE / 'MONTAGE.md')
    print('problems:', json.dumps(failures, indent=1) if failures else 'none')


if __name__ == '__main__':
    main()
