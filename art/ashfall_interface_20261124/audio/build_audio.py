#!/usr/bin/env python3
"""Ashfall interface sound set: LATTICE (ocular HUD), ANCHOR (wrist device), SYSTEM (menus).

Everything is synthesised here with numpy and scipy from fixed seeds; no samples, no generation service.
Rebuild the whole set (WAVs, manifest, spectrogram sheet, montage) with:

    uv run --with numpy==2.3.5 --with scipy==1.16.3 --with matplotlib==3.10.7 python build_audio.py

Outputs: out/<name>.wav (48 kHz, 16 bit, stereo; the four most frequent ticks also as round-robin _b, _c, _d),
manifest.json, spectrograms.png, montage.wav, MONTAGE.md. Levels are set on the A-weighted loudest 50 ms.
Quality control (asserted): no clipping, peak <= -6 dBFS, DC below 0.001, one-shots start and end at silence
and have decayed before their final fade, loops continuous at the seam, lengths within 10 % of the list.
"""
import hashlib
import json
import wave
import zlib
from pathlib import Path

import numpy as np
from scipy import signal

SR = 48000
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
ANCHOR_PAN = -0.35          # the device is on the left wrist: about 4 dB left of centre
ANCHOR_ITD = 0.00022        # and the right ear hears it 0.22 ms later
END_FADE = 0.005            # every one-shot ends with at least a 5 ms raised-cosine fade


# ----------------------------------------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------------------------------------

def N(sec):
    return int(round(sec * SR))


def tvec(n):
    return np.arange(n) / SR


def rng_for(name, k=0):
    return np.random.default_rng(zlib.crc32(f"{name}:{k}".encode()))


def raised(u):
    """0..1 raised-cosine ramp of a 0..1 parameter."""
    u = np.clip(u, 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * u)


def env_ad(t, t0, attack, tau, hold=0.0):
    """Soft raised-cosine attack, optional hold, exponential decay; zero before t0."""
    tl = t - t0
    rise = raised(tl / attack) if attack > 0 else (tl >= 0).astype(float)
    dec = np.exp(-np.maximum(tl - attack - hold, 0.0) / tau)
    return np.where(tl >= 0, rise * dec, 0.0)


def env_span(t, t0, t1, a, r):
    """Trapezoid between t0 and t1 with raised-cosine edges a (in) and r (out)."""
    return raised((t - t0) / a) * raised((t1 - t) / r)


def glide_freq(t, t0, f0, f1, dur):
    k = raised((t - t0) / dur)
    return f0 * (f1 / f0) ** k


def phase(f):
    return 2 * np.pi * np.cumsum(f) / SR


def lowpass(x, fc, order=2):
    """Along time (axis 0), so it works on mono and on (n, 2) stereo alike."""
    return signal.sosfilt(signal.butter(order, fc, "low", fs=SR, output="sos"), x, axis=0)


def highpass(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, "high", fs=SR, output="sos"), x, axis=0)


def bandnoise(n, lo, hi, rng, order=2):
    y = signal.sosfilt(signal.butter(order, [lo, hi], "band", fs=SR, output="sos"), rng.standard_normal(n))
    return y / (np.std(y) + 1e-12)


def circ_bandnoise(n, lo, hi, rng):
    """Band-limited noise filtered in the frequency domain, so it is exactly periodic over n (for loops)."""
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    lf = np.log2(np.maximum(f, 1.0))
    centre, half = (np.log2(lo) + np.log2(hi)) / 2, (np.log2(hi) - np.log2(lo)) / 2
    spec *= np.exp(-0.5 * ((lf - centre) / (half * 0.85)) ** 4)
    y = np.fft.irfft(spec, n)
    return y / (np.std(y) + 1e-12)


def sweep_noise(n, f0, f1, bw_oct, rng, shape=1.0, span=None):
    """Noise through a band-pass whose centre moves from f0 to f1 (log-frequency Gaussian, STFT domain)."""
    x = rng.standard_normal(n + 2048)
    f, tt, Z = signal.stft(x, SR, nperseg=1024, noverlap=768)
    u = np.clip(tt / (span or n / SR), 0, 1) ** shape
    fc = f0 * (f1 / f0) ** u
    sigma = bw_oct / 2.355
    lf = np.log2(np.maximum(f, 1.0))[:, None]
    Z = Z * np.exp(-0.5 * ((lf - np.log2(fc)[None, :]) / sigma) ** 2)
    _, y = signal.istft(Z, SR, nperseg=1024, noverlap=768)
    y = y[:n]
    return y / (np.std(y) + 1e-12)


def st(m):
    return np.stack([m, m], axis=1)


def balance(x, p):
    """Constant-power balance of a stereo signal; p=0 leaves it unchanged, p<0 favours the left."""
    th = (p + 1) * np.pi / 4
    return x * np.array([np.cos(th), np.sin(th)]) * np.sqrt(2)


def place_left(m, p=ANCHOR_PAN, itd=ANCHOR_ITD):
    """A mono source on the left wrist: constant-power pan plus a short delay to the right ear."""
    d = N(itd)
    right = np.concatenate([np.zeros(d), m[:-d]]) if d else m
    return balance(np.stack([m, right], axis=1), p)


def room(x, wet, tau, rng, lp=6500, predelay=0.003):
    """A small, airy, decorrelated space for the projected light (Anchor only; Lattice stays dry)."""
    n = len(x)
    L = N(min(5 * tau, 0.35))
    tt = tvec(L)
    out = x.copy()
    for c in range(2):
        ir = rng.standard_normal(L) * np.exp(-tt / tau) * raised(tt / 0.004)
        ir[: N(predelay)] = 0
        ir = lowpass(ir, lp)
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, c] += wet * signal.fftconvolve(x[:, c], ir)[:n]
    return out


def grains(n, specs, rng):
    """Hann-windowed sine grains: specs are (t0, freq, dur, amp, pan)."""
    out = np.zeros((n, 2))
    for t0, f, dur, amp, p in specs:
        m = max(N(dur), 8)
        i = N(t0)
        if i >= n:
            continue
        m = min(m, n - i)
        g = np.sin(2 * np.pi * f * np.arange(m) / SR + rng.uniform(0, 2 * np.pi)) * np.hanning(m) * amp
        th = (p + 1) * np.pi / 4
        out[i:i + m, 0] += g * np.cos(th)
        out[i:i + m, 1] += g * np.sin(th)
    return out


# ----------------------------------------------------------------------------------------------------------
# Voices
# ----------------------------------------------------------------------------------------------------------

def ltone(t, t0, f, tau, rng, attack=0.004, fm_ratio=2.0, fm_idx=0.5, glide=0.008, detune=0.0012,
          h2=0.06, breath=0.05, hold=0.0, f_end=None, glide_time=0.05):
    """LATTICE voice: a soft FM sine heard from inside the head.

    Fast but soft attack, a tiny settling glide at the onset, modulation index that dies faster than the tone
    (bright touch, pure tail), left and right detuned by a hair for an internal shimmer, a breath of noise."""
    n = len(t)
    tl = np.maximum(t - t0, 0.0)
    env = env_ad(t, t0, attack, tau, hold)
    base = f * (1 + glide * np.exp(-tl / 0.012))
    if f_end is not None:
        base = base * glide_freq(t, t0, 1.0, f_end / f, glide_time)
    out = np.zeros((n, 2))
    idx = fm_idx * env ** 1.5
    for c, s in enumerate((-1, 1)):
        ph = phase(base * (1 + s * detune))
        y = np.sin(ph + idx * np.sin(ph * fm_ratio + 0.3 * s)) + h2 * np.sin(2 * ph + 0.7)
        out[:, c] = env * y
    if breath > 0:
        be = env_ad(t, t0, max(attack, 0.002), 0.014)
        for c in range(2):
            out[:, c] += breath * be * bandnoise(n, 2500, 8000, rng)
    return out


def click(t, t0, rng, fc=3000.0, decay=0.0025, noise=0.5, body_f=None, body_amt=0.0, body_tau=0.012):
    """ANCHOR mechanism: a small latch or relay click made of a few short, damped, inharmonic modes."""
    tl = t - t0
    on = tl >= 0
    tl = np.where(on, tl, 0.0)
    y = np.zeros_like(t)
    for i, r in enumerate((1.0, 1.47, 2.09, 2.78)):
        y += 0.8 ** i * np.sin(2 * np.pi * fc * r * tl + rng.uniform(0, 2 * np.pi)) * np.exp(-tl / (decay / (1 + 0.6 * i)))
    burst = rng.standard_normal(len(t)) * np.exp(-tl / 0.0006) * on
    y += noise * highpass(burst, 1500)
    y *= np.clip(tl / 0.00015, 0, 1)
    if body_f:
        y += body_amt * np.sin(2 * np.pi * body_f * tl) * np.exp(-tl / body_tau) * np.clip(tl / 0.0008, 0, 1)
    return y * on


def thunk(t, t0, f0, f1, tau, attack=0.0015):
    """A soft low body: a sine whose pitch drops quickly, like a part settling into a socket. Kept at 140 Hz or
    above with tau 25 ms or less, and always paired with a knock(), so the settling survives laptop speakers."""
    f = glide_freq(t, t0, f0, f1, 3 * tau)
    return np.sin(phase(np.where(t >= t0, f, 0.0))) * env_ad(t, t0, attack, tau)


def knock(t, t0, rng, f=560.0, decay=0.009, noise=0.35):
    """The audible part of a part settling: a few damped, inharmonic modes in 400-900 Hz and a band-passed tap."""
    tl = t - t0
    on = tl >= 0
    tl = np.where(on, tl, 0.0)
    y = np.zeros_like(t)
    for i, r in enumerate((1.0, 1.31, 1.62)):
        y += 0.7 ** i * np.sin(2 * np.pi * f * r * tl + rng.uniform(0, 2 * np.pi)) * np.exp(-tl / (decay / (1 + 0.4 * i)))
    y += noise * bandnoise(len(t), 400, 900, rng) * np.exp(-tl / 0.004)
    return y * np.clip(tl / 0.0008, 0, 1) * on


def servo(t, t0, dur, f0, f1, rng):
    """A tiny geared motor: buzzy harmonic series with a gliding fundamental and gear grit, band-limited."""
    n = len(t)
    tl = t - t0
    f = f0 * (f1 / f0) ** np.clip(tl / dur, 0, 1) * (1 + 0.015 * np.sin(2 * np.pi * 23 * tl))
    ph = phase(np.where((tl >= 0) & (tl <= dur), f, 0.0))
    buzz = sum(np.sin(k * ph + 0.37 * k) / k ** 0.8 for k in range(1, 18))
    grit = bandnoise(n, 2000, 6000, rng) * (0.5 + 0.5 * np.sin(ph * 0.25)) ** 6
    y = signal.sosfilt(signal.butter(2, [500, 4000], "band", fs=SR, output="sos"), 0.6 * buzz + 0.25 * grit)
    return y * env_span(t, t0, t0 + dur, 0.012, 0.02)


def glass(t, t0, f, tau, attack=0.001, f_end=None, glide_time=0.04):
    """ANCHOR tone: a short glassy note (sine plus a quieter, faster-dying inharmonic partial). Kept short so it
    never rings like a bell."""
    ff = f if f_end is None else glide_freq(t, t0, f, f_end, glide_time)
    ph = phase(np.where(t >= t0, ff * np.ones_like(t), 0.0))
    return (np.sin(ph) * env_ad(t, t0, attack, tau)
            + 0.22 * np.sin(2.76 * ph + 1.1) * env_ad(t, t0, attack, tau * 0.45))


def shimmer(t, freqs, rng, flick_hz=35.0, vib=0.002):
    """Holographic glitter: high partials with independent random flicker in each ear."""
    n = len(t)
    out = np.zeros((n, 2))
    for i, f in enumerate(freqs):
        rate = rng.uniform(4.5, 7.0)
        p0 = rng.uniform(0, 2 * np.pi)
        ph = phase(f * (1 + vib * np.sin(2 * np.pi * rate * t + p0)))
        for c in range(2):
            fl = lowpass(rng.standard_normal(n), flick_hz)
            fl = np.clip(0.6 + 0.45 * fl / (np.std(fl) + 1e-12), 0, None)
            out[:, c] += np.sin(ph + rng.uniform(0, 2 * np.pi)) * fl / np.sqrt(i + 1)
    return out / np.sqrt(len(freqs))


def stone(t, t0, f, tau, attack=0.003):
    """SYSTEM tone: plain, centred, dry; a sine with a whisper of third harmonic."""
    ph = phase(np.where(t >= t0, f, 0.0) * np.ones_like(t))
    return (np.sin(ph) + 0.12 * np.sin(3 * ph)) * env_ad(t, t0, attack, tau)


# ----------------------------------------------------------------------------------------------------------
# LATTICE: inside the head. Soft, close, dry, neural.
# ----------------------------------------------------------------------------------------------------------

def lattice_notice(t, r):
    return ltone(t, 0.0, 784.0, 0.045, r) + 0.9 * ltone(t, 0.075, 1174.7, 0.055, r)


def lattice_warning(t, r):
    # the pair is 0.14 s apart, slower than the critical pulse (0.105 s), so tempo escalates with the alert
    return (ltone(t, 0.0, 740.0, 0.06, r, fm_idx=0.7, h2=0.04)
            + 0.95 * ltone(t, 0.14, 554.4, 0.065, r, fm_idx=0.7, h2=0.04))


def lattice_critical(t, r):
    """Urgency from rhythm, level and pitch, not from harshness: harmonic FM (ratio 2) at a low index, little breath,
    and the voice low-passed at 3 kHz."""
    x = np.zeros((len(t), 2))
    for k, t0 in enumerate((0.0, 0.105, 0.21)):
        x += ltone(t, t0, 932.3, 0.04, r, attack=0.004, fm_ratio=2.0, fm_idx=0.55, breath=0.02)
        x += 0.5 * ltone(t, t0, 466.2, 0.05, r, attack=0.004, fm_ratio=1.0, fm_idx=0.4, breath=0.0)
    return signal.sosfilt(signal.butter(2, 3000, "low", fs=SR, output="sos"), x, axis=0)


# The scan and combat pings are soft FM blips: a 3.5 ms raised-cosine attack (about 2 ms 10-90 %), no breath noise, pitch 1.8 kHz or lower, so
# they stay inside the head and do not borrow the Anchor's clicks (they may fire often in combat).

def lattice_scan_start(t, r):
    x = np.zeros((len(t), 2))
    for k in range(8):
        u = k / 7
        x += (0.5 + 0.5 * u) * ltone(t, 0.16 * u ** 0.75, 880 * 2.0 ** u, 0.007, r, attack=0.0035,
                                     fm_idx=0.3, glide=0.0, breath=0.0)
    f = glide_freq(t, 0.0, 500, 1100, 0.17)
    x += 0.2 * st(np.sin(phase(f)) * np.sin(np.pi * np.clip(t / 0.17, 0, 1)) ** 2)
    return x


def lattice_scan_lock(t, r):
    x = 0.8 * ltone(t, 0.0, 1661.2, 0.008, r, attack=0.0035, fm_idx=0.3, glide=0.0, breath=0.0)
    x += 0.8 * ltone(t, 0.045, 1661.2, 0.008, r, attack=0.0035, fm_idx=0.3, glide=0.0, breath=0.0)
    x += ltone(t, 0.09, 1318.5, 0.05, r, attack=0.003, breath=0.02)
    x += 0.35 * ltone(t, 0.09, 659.3, 0.06, r, attack=0.004, breath=0.0)
    return x


def lattice_scan_lost(t, r):
    return ltone(t, 0.0, 1200, 0.035, r, attack=0.003, fm_idx=0.3, f_end=700, glide_time=0.08)


def lattice_objective(t, r):
    return (0.8 * ltone(t, 0.0, 659.3, 0.07, r) + 0.9 * ltone(t, 0.09, 880.0, 0.07, r)
            + ltone(t, 0.18, 1108.7, 0.09, r))


def lattice_waypoint(t, r):
    return (ltone(t, 0.0, 1318.5, 0.1, r, attack=0.002, fm_idx=0.35, h2=0.1)
            + 0.3 * ltone(t, 0.0, 659.3, 0.06, r, attack=0.003, breath=0.0))


def lattice_level_up(t, r):
    x = np.zeros((len(t), 2))
    for k, f in enumerate((440.0, 554.37, 659.26, 880.0)):
        x += (1 - 0.1 * k) * ltone(t, 0.055 * k, f, 0.45, r, attack=0.02, fm_ratio=1.0, fm_idx=0.5,
                                   glide=0.004, h2=0.1, breath=0.03)
    x += 0.35 * ltone(t, 0.0, 220.0, 0.5, r, attack=0.08, fm_ratio=1.0, fm_idx=0.3, glide=0.0, breath=0.0)
    x += 0.15 * ltone(t, 0.2, 1760.0, 0.2, r, attack=0.01, fm_idx=0.2, breath=0.0)
    return x


def lattice_sync(t, r):
    """Detuned voices, wide apart in the two ears, pull into one consonant chord in the centre."""
    n = len(t)
    x = np.zeros((n, 2))
    swell = raised(t / 0.55) * (0.35 + 0.65 * np.exp(-np.maximum(t - 0.55, 0) / 0.25))
    for i, F in enumerate((220.0, 330.0, 440.0, 660.0, 880.0)):
        d = r.uniform(0.02, 0.04) * (1 if i % 2 else -1)
        for c, s in enumerate((-1, 1)):
            f = F * (1 + s * d * np.exp(-t / 0.28))
            ph = phase(f)
            x[:, c] += np.sin(ph + 0.25 * swell * np.sin(ph)) / (1 + 0.3 * i)
    x *= swell[:, None]
    breath_env = raised(t / 0.45) * raised((0.75 - t) / 0.3)
    for c in range(2):
        x[:, c] += 0.15 * breath_env * sweep_noise(n, 1000, 5000, 1.5, r, span=0.6)
    x += 0.5 * ltone(t, 0.58, 1760.0, 0.02, r, attack=0.001, breath=0.0)
    return x


def lattice_combat_in(t, r):
    x = 0.6 * ltone(t, 0.0, 1480, 0.007, r, attack=0.0035, fm_idx=0.2, glide=0.0, breath=0.0)
    x += 0.7 * ltone(t, 0.03, 1661.2, 0.007, r, attack=0.0035, fm_idx=0.2, glide=0.0, breath=0.0)
    x += ltone(t, 0.05, 520, 0.035, r, attack=0.003, f_end=880, glide_time=0.03, detune=0.0005)
    return x


def lattice_combat_out(t, r):
    n = len(t)
    x = ltone(t, 0.0, 880, 0.08, r, attack=0.006, f_end=520, glide_time=0.12, detune=0.002)
    e = env_ad(t, 0.0, 0.01, 0.07)
    for c in range(2):
        x[:, c] += 0.25 * e * sweep_noise(n, 4000, 1000, 1.2, r)
    return x


def lattice_low_vital(t, r):
    """Loop, 1.0 s: a soft two-beat pulse. Every frequency is a whole number of hertz and the envelope is summed
    over neighbouring periods, so the clip is exactly periodic and loops without a seam."""
    n = len(t)
    T = n / SR

    def beat(tc, amp, tau):
        e = np.zeros(n)
        for k in (-1, 0, 1):
            tl = t - tc + k * T
            e += np.where(tl >= 0, raised(tl / 0.012) * np.exp(-np.maximum(tl - 0.012, 0) / tau), 0.0)
        return amp * e

    env = beat(0.30, 1.0, 0.11) + beat(0.52, 0.6, 0.09)
    x = np.zeros((n, 2))
    # 123 Hz body (was 82 Hz, lost on small speakers) with a 300-600 Hz pulse layer that carries the beat on laptops
    body = circ_bandnoise(n, 320, 560, r)
    for c, hi in enumerate((369.0, 370.0)):
        ph = 2 * np.pi * 123.0 * t
        x[:, c] = (0.45 * np.sin(ph + 0.5 * env * np.sin(2 * ph)) + 0.6 * np.sin(2 * ph)
                   + 0.35 * np.sin(2 * np.pi * hi * t) + 0.18 * np.sin(2 * np.pi * (hi + 123.0) * t))
        x[:, c] *= env
        x[:, c] += 0.10 * env * body
        x[:, c] += 0.03 * env * circ_bandnoise(n, 1500, 5000, r)
    return x


# ----------------------------------------------------------------------------------------------------------
# ANCHOR: a physical device on the left wrist that throws light.
# ----------------------------------------------------------------------------------------------------------

def anchor_raise(t, r):
    """Servo first, then the device unlatches with a bright 3.4 kHz click (anchor_lower is the reverse: a dull
    latch first, then a short, muffled servo)."""
    m = 0.35 * servo(t, 0.0, 0.17, 150, 240, r)
    m += click(t, 0.175, r, fc=3400, decay=0.002)
    m += 0.7 * click(t, 0.182, r, fc=2100, decay=0.003)
    m += 0.35 * thunk(t, 0.176, 200, 150, 0.02) + 0.35 * knock(t, 0.176, r, f=620)
    return room(place_left(m), 0.12, 0.06, r)


def anchor_project_on(t, r):
    n = len(t)
    m = 0.5 * click(t, 0.0, r, fc=4200, decay=0.0015)
    swell = raised((t - 0.02) / 0.3) * np.exp(-np.maximum(t - 0.32, 0) / 0.06)
    # the sweep starts at 500 Hz so the swell has body; the shimmer is 6 dB down and stops at 4.2 kHz
    m += 0.34 * swell * sweep_noise(n, 450, 3500, 1.2, r, shape=0.8, span=0.36)
    m += 0.25 * swell * np.sin(phase(glide_freq(t, 0.02, 880, 1320, 0.3)))
    x = place_left(m)
    sh_env = raised((t - 0.1) / 0.25) * np.exp(-np.maximum(t - 0.35, 0) / 0.06)
    x += balance(0.14 * sh_env[:, None] * shimmer(t, (2637, 3520, 4186), r), -0.2)
    return room(x, 0.2, 0.1, r)


def anchor_project_off(t, r):
    n = len(t)
    e = raised(t / 0.008) * np.exp(-t / 0.07)
    m = 0.35 * e * sweep_noise(n, 4500, 500, 1.2, r, span=0.18)
    m += 0.25 * e * np.sin(phase(glide_freq(t, 0.0, 1320, 660, 0.15)))
    # it ends on a light shutter tick and a small glass note rather than a knock, to stay apart from anchor_raise
    m += 0.2 * thunk(t, 0.17, 220, 150, 0.015) + 0.2 * click(t, 0.17, r, fc=4000, decay=0.0012)
    m += 0.2 * glass(t, 0.172, 1760, 0.03)
    x = place_left(m)
    sh = shimmer(t, (4186, 3520, 2637), r) * (raised(t / 0.006) * np.exp(-t / 0.06))[:, None]
    x += balance(0.18 * sh, -0.2)
    return room(x, 0.18, 0.08, r)


def anchor_lower(t, r):
    """A closing latch: a dull 1.5 kHz click with a wooden knock, then a short, muffled servo winding down, and a
    drier, shorter room than anchor_raise."""
    m = 0.9 * click(t, 0.0, r, fc=1500, decay=0.003, noise=0.15)
    m += 0.5 * knock(t, 0.0, r, f=480, decay=0.012) + 0.3 * thunk(t, 0.0, 200, 140, 0.018)
    m += 0.18 * lowpass(servo(t, 0.03, 0.07, 210, 160, r), 1800)
    return room(place_left(m), 0.05, 0.03, r)


def anchor_hum_loop(t, r):
    """Loop, 4.0 s: air, not a note. The body is circularly filtered band noise (150-700 Hz) breathing at 0.25 and
    0.5 Hz, with fainter mid and high noise filling 700 Hz-9 kHz; three faint inharmonic partials (not multiples of
    one fundamental) sit under the noise in their own critical bands. Every frequency and modulation is a multiple of
    0.25 Hz, the noise is filtered circularly and the right-ear delay is a circular shift, so the clip is exactly
    periodic."""
    n = len(t)
    x = np.zeros((n, 2))
    for c in range(2):
        body = circ_bandnoise(n, 150, 700, r)
        mid = circ_bandnoise(n, 700, 2500, r)
        air = circ_bandnoise(n, 2500, 9000, r)
        am1 = 0.75 + 0.25 * np.sin(2 * np.pi * 0.25 * t + 0.4 + c)
        am2 = 0.8 + 0.2 * np.sin(2 * np.pi * 0.5 * t + 1.7 + 0.6 * c)
        x[:, c] = 0.5 * am1 * body + 0.2 * am2 * mid + 0.16 * (1.6 - am1) * air
        for k, (f, am) in enumerate(((1187.25, 0.25), (1913.5, 0.75), (3071.75, 0.5))):
            x[:, c] += 0.006 * (0.5 + 0.5 * np.sin(2 * np.pi * am * t + k + c)) * np.sin(2 * np.pi * f * t + k)
    x[:, 1] = np.roll(x[:, 1], N(ANCHOR_ITD))
    # start the loop where the noise is steadiest (the smallest level change between neighbouring 5 ms blocks), so
    # the first play, which the game fades in from sample 0, begins calmly; a circular shift keeps it periodic
    k = N(0.005)
    lv = 10 * np.log10((x[: (n // k) * k].mean(axis=1).reshape(-1, k) ** 2).mean(axis=1) + 1e-20)
    step = np.abs(lv - np.roll(lv, 1))
    x = np.roll(x, -int(np.argmin(step)) * k, axis=0)
    return balance(x, ANCHOR_PAN)


def anchor_app(t, r):
    n = len(t)
    e = raised((t - 0.01) / 0.07) * np.exp(-np.maximum(t - 0.08, 0) / 0.03)
    m = 0.5 * e * sweep_noise(n, 600, 4500, 1.0, r, span=0.12)
    m += 0.8 * click(t, 0.1, r, fc=3400, decay=0.0015)
    m += 0.25 * (glass(t, 0.1, 1975.5, 0.03) + 0.7 * glass(t, 0.1, 2960, 0.025))
    return room(place_left(lowpass(m, 6500)), 0.12, 0.06, r)


# Round-robin variants (fix 6): the most frequent ticks come in four versions with their own seed and click
# frequency, so the game can rotate them as well as jitter the pitch.
HOVER_FC = (3000.0, 3300.0, 2800.0, 3150.0)
HOVER_GLASS = (2750.0, 2900.0, 2600.0, 2820.0)
ROTATE_FC = (3000.0, 2750.0, 3250.0, 2900.0)
MOVE_F = (1046.5, 1018.0, 1075.0, 1032.0)
SLIDER_F = (1568.0, 1525.0, 1612.0, 1546.0)


def anchor_hover(t, r, v=0):
    m = click(t, 0.0, r, fc=HOVER_FC[v], decay=0.0012) + 0.1 * glass(t, 0.0, HOVER_GLASS[v], 0.008)
    return place_left(lowpass(m, 8000))


def anchor_select(t, r):
    m = click(t, 0.0, r, fc=3600, decay=0.0015)
    m += 0.5 * glass(t, 0.008, 1318.5, 0.03) + 0.35 * glass(t, 0.02, 1975.5, 0.028)
    return room(place_left(m), 0.1, 0.05, r)


def anchor_back(t, r):
    m = click(t, 0.0, r, fc=2800, decay=0.0018)
    m += 0.5 * glass(t, 0.006, 1480, 0.03, f_end=1110, glide_time=0.05)
    return room(place_left(m), 0.1, 0.05, r)


def anchor_error(t, r):
    m = np.zeros_like(t)
    for t0 in (0.0, 0.07):
        m += 0.4 * click(t, t0, r, fc=1100, decay=0.003, noise=0.15, body_f=330, body_amt=0.6, body_tau=0.018)
        ph = phase(np.where(t >= t0, 262.0, 0.0) * np.ones_like(t))
        m += 0.35 * np.sin(ph + 0.8 * np.sin(ph * 1.48)) * env_ad(t, t0, 0.003, 0.03)
        m += 0.22 * knock(t, t0, r, f=520)
    return room(place_left(m), 0.08, 0.05, r)


def anchor_equip(t, r):
    n = len(t)
    specs = []
    for k in range(90):
        u = (k + r.uniform()) / 90
        specs.append((0.26 * np.sqrt(u), np.exp(r.uniform(np.log(1800), np.log(5500))), r.uniform(0.003, 0.008),
                      0.25 + 0.75 * u, ANCHOR_PAN + r.uniform(-0.4, 0.4)))
    x = 0.38 * grains(n, specs, r)
    m = 0.5 * thunk(t, 0.27, 200, 140, 0.025) + 0.5 * knock(t, 0.27, r, f=560)
    m += 0.4 * click(t, 0.27, r, fc=2000, decay=0.002)
    m += 0.15 * glass(t, 0.272, 1318.5, 0.05)
    x += place_left(m)
    return room(x, 0.15, 0.08, r)


def anchor_unequip(t, r):
    n = len(t)
    m = 0.6 * click(t, 0.0, r, fc=2400, decay=0.002) + 0.35 * thunk(t, 0.0, 210, 150, 0.02)
    m += 0.35 * knock(t, 0.0, r, f=660)
    specs = []
    for k in range(60):
        u = (k + r.uniform()) / 60
        f = 4500 * (1500 / 4500) ** u * np.exp(r.uniform(-0.15, 0.15))
        specs.append((0.02 + 0.24 * u ** 1.4, f, r.uniform(0.003, 0.007), 1.0 - 0.85 * u,
                      ANCHOR_PAN + r.uniform(-0.4, 0.4)))
    x = place_left(m) + 0.34 * grains(n, specs, r)
    return room(lowpass(x, 7000), 0.15, 0.07, r)


def anchor_drop(t, r):
    n = len(t)
    m = 0.6 * thunk(t, 0.0, 200, 140, 0.025) + 0.8 * knock(t, 0.0, r, f=460, decay=0.012)
    m += 0.5 * click(t, 0.0, r, fc=1400, decay=0.004, noise=0.3)
    specs = [(0.01 + 0.08 * r.uniform(), np.exp(r.uniform(np.log(2000), np.log(5000))), r.uniform(0.003, 0.006),
              r.uniform(0.2, 0.5), ANCHOR_PAN + r.uniform(-0.3, 0.3)) for _ in range(12)]
    x = place_left(m) + 0.35 * grains(n, specs, r)
    return room(x, 0.1, 0.05, r)


def anchor_drag_start(t, r):
    m = 0.6 * click(t, 0.0, r, fc=4200, decay=0.001) + 0.5 * glass(t, 0.004, 900, 0.02, f_end=1400, glide_time=0.03)
    return place_left(m)


def anchor_drag_end(t, r):
    m = click(t, 0.0, r, fc=3000, decay=0.0015)
    m += 0.4 * glass(t, 0.002, 1400, 0.02, f_end=1050, glide_time=0.03)
    m += 0.2 * thunk(t, 0.002, 240, 170, 0.012) + 0.35 * knock(t, 0.002, r, f=640, decay=0.007)
    return place_left(m)


def anchor_inspect(t, r):
    """Grains rise and lose their randomness, converging on the chord that then sounds: the hologram resolves."""
    n = len(t)
    targets = np.array([1320.0, 1980.0, 2640.0, 3960.0])
    specs = []
    for k in range(160):
        u = (k + r.uniform()) / 160
        tg = targets[r.integers(len(targets))]
        f = tg * 2 ** (r.uniform(-1.2, 1.2) * (1 - u) ** 1.5)
        specs.append((0.45 * u ** 0.7, f, r.uniform(0.004, 0.01), 0.3 + 0.7 * u, ANCHOR_PAN + r.uniform(-0.45, 0.45)))
    x = 0.35 * grains(n, specs, r)
    e = raised(t / 0.35) * np.exp(-np.maximum(t - 0.42, 0) / 0.03)
    x += place_left(0.12 * e * sweep_noise(n, 1000, 5000, 1.2, r, span=0.45))
    m = sum(a * glass(t, 0.44, f, 0.07, attack=0.006) for f, a in ((1320, 0.6), (1980, 0.45), (2640, 0.3)))
    x += place_left(m)
    return room(x, 0.15, 0.08, r)


def anchor_rotate_tick(t, r, v=0):
    return place_left(click(t, 0.0, r, fc=ROTATE_FC[v], decay=0.0009))


def anchor_install(t, r):
    m = 0.55 * click(t, 0.0, r, fc=3000, decay=0.002, body_f=240, body_amt=0.5)
    m += 0.3 * knock(t, 0.0, r, f=600)
    m += 0.22 * servo(t, 0.03, 0.21, 180, 320, r)
    m += 0.6 * click(t, 0.27, r, fc=3800, decay=0.0012)
    m += 0.45 * glass(t, 0.28, 990, 0.05, attack=0.003) + 0.4 * glass(t, 0.34, 1485, 0.07, attack=0.003)
    return room(place_left(m), 0.12, 0.06, r)


# ----------------------------------------------------------------------------------------------------------
# SYSTEM: neutral, quiet, plain; centred and dry.
# ----------------------------------------------------------------------------------------------------------

def system_open(t, r):
    return st(stone(t, 0.0, 523.25, 0.03) + stone(t, 0.045, 784.0, 0.035))


def system_close(t, r):
    return st(stone(t, 0.0, 784.0, 0.025) + stone(t, 0.035, 523.25, 0.03))


def system_move(t, r, v=0):
    return st(stone(t, 0.0, MOVE_F[v], 0.006 * (1 + 0.08 * (v % 2)), attack=0.001))


def system_select(t, r):
    return st(stone(t, 0.0, 880.0, 0.02, attack=0.002) + 0.25 * stone(t, 0.0, 1760.0, 0.012, attack=0.002))


def system_toggle(t, r):
    return st(stone(t, 0.0, 1174.7, 0.008, attack=0.001) + stone(t, 0.03, 880.0, 0.012, attack=0.001))


def system_slider(t, r, v=0):
    return st(stone(t, 0.0, SLIDER_F[v], 0.003 * (1 + 0.1 * (v % 2)), attack=0.0008))


# ----------------------------------------------------------------------------------------------------------
# The set: name -> (seconds, loudness target, loop, release seconds, intended use)
# The loudness target is the loudest 50 ms, A-weighted (see loudness_max): a deliberate hierarchy from the critical
# alert down to the tiny ticks. Peaks follow from it and are checked against the -6 dBFS ceiling. The targets are the
# earlier K-weighted ones moved down 1.5 dB (the typical K-A difference of the mid-frequency clips), so the mid clips
# keep their level and the bass-heavy ones no longer sit below their slot; system_move is 3 dB lower than before.
# ----------------------------------------------------------------------------------------------------------

SET = {
    "lattice_notice": (0.25, -24.5, False, 0.0, "Ocular HUD: a new notice or message in the corner feed."),
    "lattice_warning": (0.35, -21.5, False, 0.0, "Ocular HUD: amber caution (load, hunger, thirst, nano low)."),
    "lattice_critical": (0.5, -17.5, False, 0.0, "Ocular HUD: red critical state (health critical, hazard)."),
    "lattice_scan_start": (0.2, -29.5, False, 0.0, "Ocular HUD: scan or focus begins on a target."),
    "lattice_scan_lock": (0.3, -26.5, False, 0.0, "Ocular HUD: target identified and bracketed."),
    "lattice_scan_lost": (0.15, -30.5, False, 0.0, "Ocular HUD: focus target lost."),
    "lattice_objective": (0.5, -22.5, False, 0.0, "Ocular HUD: objective updated or completed."),
    "lattice_waypoint": (0.4, -24.5, False, 0.0, "Ocular HUD: waypoint set or reached."),
    "lattice_level_up": (1.2, -20.5, False, 0.35, "Ocular HUD: level gained."),
    "lattice_sync": (1.5, -22.5, False, 0.45, "Ocular HUD: Lattice neural sync when the HUD comes up (load, wake)."),
    "lattice_combat_in": (0.2, -28.5, False, 0.0, "Ocular HUD: switches into the combat layout."),
    "lattice_combat_out": (0.3, -29.5, False, 0.0, "Ocular HUD: returns to the calm layout."),
    "lattice_low_vital": (1.0, -32.5, True, 0.0, "Ocular HUD: loops while health is low; fade it in and out."),
    "anchor_raise": (0.35, -28.5, False, 0.0, "Wrist device: the arm comes up and the device unlatches."),
    "anchor_project_on": (0.55, -24.5, False, 0.08, "Wrist device: the holographic workspace opens."),
    "anchor_project_off": (0.3, -27.5, False, 0.05, "Wrist device: the workspace collapses."),
    "anchor_lower": (0.25, -30.5, False, 0.0, "Wrist device: the arm goes down and the device latches."),
    "anchor_hum_loop": (4.0, -47.0, True, 0.0, "Wrist device: very quiet bed while the workspace is open."),
    "anchor_app": (0.2, -29.5, False, 0.0, "Wrist device: switch application or tab."),
    "anchor_hover": (0.04, -45.0, False, 0.0, "Wrist device: pointer or focus moves onto an element (4 variants)."),
    "anchor_select": (0.12, -29.5, False, 0.0, "Wrist device: confirm or open."),
    "anchor_back": (0.12, -31.5, False, 0.0, "Wrist device: back or cancel."),
    "anchor_error": (0.2, -27.5, False, 0.0, "Wrist device: action refused (cannot equip, no space)."),
    "anchor_equip": (0.4, -24.5, False, 0.04, "Wrist device: an item is equipped and materialises."),
    "anchor_unequip": (0.3, -27.5, False, 0.0, "Wrist device: an item is taken off."),
    "anchor_drop": (0.25, -27.5, False, 0.0, "Wrist device: an item is dropped or discarded."),
    "anchor_drag_start": (0.08, -33.5, False, 0.0, "Wrist device: an item is picked up for dragging."),
    "anchor_drag_end": (0.1, -33.5, False, 0.0, "Wrist device: a dragged item is set down."),
    "anchor_inspect": (0.6, -25.5, False, 0.06, "Wrist device: the 3D item preview builds."),
    "anchor_rotate_tick": (0.03, -47.5, False, 0.0, "Wrist device: detent while rotating the preview (4 variants)."),
    "anchor_install": (0.5, -24.5, False, 0.08, "Wrist device: a module, mod or upgrade is installed."),
    "system_open": (0.15, -28.5, False, 0.0, "Menus: pause or settings opens."),
    "system_close": (0.12, -29.5, False, 0.0, "Menus: pause or settings closes."),
    "system_move": (0.03, -42.5, False, 0.0, "Menus: focus moves between rows (4 variants)."),
    "system_select": (0.08, -30.5, False, 0.0, "Menus: activate a button."),
    "system_toggle": (0.08, -31.5, False, 0.0, "Menus: a toggle changes."),
    "system_slider": (0.02, -41.5, False, 0.0, "Menus: a slider step (4 variants)."),
}

# Round-robin sets: the first version keeps the plain name, the others add _b, _c, _d. The generator takes v.
VARIANTS = {"anchor_hover": 4, "anchor_rotate_tick": 4, "system_move": 4, "system_slider": 4}


# ----------------------------------------------------------------------------------------------------------
# Finishing, measuring and quality control
# ----------------------------------------------------------------------------------------------------------

def db(x):
    return 20 * np.log10(max(float(x), 1e-12))


def finish(x, loud_target, loop, release, rng):
    n = len(x)
    if loop:
        # remove everything below 25 Hz (and DC) in the frequency domain so the loop stays periodic
        spec = np.fft.rfft(x, axis=0)
        spec[np.fft.rfftfreq(n, 1 / SR) < 25] = 0
        x = np.fft.irfft(spec, n, axis=0)
    else:
        # ticks under 0.1 s have nothing below 100 Hz; a higher corner keeps the filter's own settling short
        corner = 25 if n >= N(0.1) else 80
        # causal, from rest: every clip starts in silence, so there is no edge effect (a forward-backward filter's
        # edge padding turned sharp onsets into a large sub-bass swing)
        x = signal.sosfilt(signal.butter(2, corner, "high", fs=SR, output="sos"), x, axis=0)
        t = tvec(n)
        # a release of at least 15 % of the clip (up to 30 ms) unless the clip sets a longer one
        rel = max(release, min(0.03, 0.15 * n / SR), END_FADE)
        fade = raised(t / 0.0005) * raised((t[-1] - t) / rel)
        x = x * fade[:, None]
        # a 25 Hz high-pass cannot reach DC in a 40 ms click: remove what is left with an offset shaped like the
        # clip's own smoothed envelope, so it sits under the sound and both ends stay at zero
        envl = signal.sosfiltfilt(signal.butter(2, 150, "low", fs=SR, output="sos"), np.abs(x).mean(axis=1))
        envl = np.clip(envl, 0, None) * fade
        x = x - (x.mean(axis=0) / envl.mean())[None, :] * envl[:, None]
    x = x * (0.1 / np.max(np.abs(x)))
    x = x * 10 ** ((loud_target - loudness_max(x)) / 20)
    # 1-LSB TPDF dither; on one-shots it follows the fade so both ends are exact digital silence
    d = (rng.uniform(-0.5, 0.5, x.shape) + rng.uniform(-0.5, 0.5, x.shape)) / 32768
    if not loop:
        d *= (np.abs(x).max(axis=1) > 0)[:, None] * fade[:, None]
    q = np.round((x + d) * 32767).astype(np.int16)
    return q


def write_wav(path, q):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(q.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.astype("<i2").tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2 and w.getnchannels() == 2, path
        q = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2)
    return q


def short_rms(x, win):
    m = (x ** 2).mean(axis=1)
    k = max(N(win), 1)
    c = np.convolve(m, np.ones(k) / k, mode="valid")
    return np.sqrt(c.max())


K_SOS = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585],
                  [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621]])   # ITU-R BS.1770 K-weighting, 48 kHz


def _a_weighting_sos():
    """IEC 61672 A-weighting as a digital filter (bilinear transform of the analogue poles), 0 dB at 1 kHz."""
    w = [2 * np.pi * f for f in (20.598997, 107.65265, 737.86223, 12194.217)]
    z, p, k = signal.bilinear_zpk([0, 0, 0, 0], [-w[0], -w[0], -w[1], -w[2], -w[3], -w[3]], 1.0, SR)
    sos = signal.zpk2sos(z, p, k)
    _, h = signal.sosfreqz(sos, worN=[1000.0], fs=SR)
    sos[0, :3] /= np.abs(h[0])
    return sos


A_SOS = _a_weighting_sos()


def loudness_max(x, win=0.05):
    """Loudest 50 ms of the clip, A-weighted, summed over both channels (same offset as a LUFS meter, so the numbers
    sit close to the earlier K-weighted ones for mid-frequency clips). A-weighting is used rather than K because these
    clips play quietly: K barely discounts low frequencies, which let bass-heavy clips sound far quieter than their
    slot (24 Nov 2026 review). Interface clips are shorter than the 400 ms gate of a real LUFS meter, so this is for
    comparing clips with each other only."""
    pad = np.concatenate([x, np.zeros((N(win), 2))])
    k = signal.sosfilt(A_SOS, pad, axis=0)
    ms = (k ** 2).sum(axis=1)
    c = np.convolve(ms, np.ones(N(win)) / N(win), mode="valid")
    return -0.691 + 10 * np.log10(max(c.max(), 1e-20))


def sub_bass_db(x, fc=40.0):
    spec = np.abs(np.fft.rfft(x.mean(axis=1), n=max(len(x), N(0.5)))) ** 2
    f = np.fft.rfftfreq(max(len(x), N(0.5)), 1 / SR)
    return 10 * np.log10((spec[f < fc].sum() + 1e-30) / (spec.sum() + 1e-30))


def measure(name, q, seconds, loop, release):
    x = q.astype(float) / 32768
    n = len(x)
    peak = np.abs(x).max()
    up = signal.resample_poly(x, 4, 1, axis=0)
    true_peak = np.abs(up).max()
    rms = np.sqrt((x ** 2).mean())
    win = min(0.01, 0.15 * seconds)
    st_max = short_rms(x, win)
    bal = db(np.sqrt((x[:, 0] ** 2).mean())) - db(np.sqrt((x[:, 1] ** 2).mean()))
    dc = np.abs(x.mean(axis=0)).max()
    problems = []
    if np.abs(q).max() >= 32767:
        problems.append("clipped")
    if db(peak) > -6.0 + 1e-6:
        problems.append(f"peak {db(peak):.2f} dBFS above -6")
    if db(true_peak) > -5.5:
        problems.append(f"true peak {db(true_peak):.2f} dBFS above -5.5")
    if dc > 0.001:
        problems.append(f"DC {dc:.5f}")
    if sub_bass_db(x) > -20:
        problems.append(f"energy below 40 Hz {sub_bass_db(x):.1f} dB")
    if abs(n / SR - seconds) > 0.1 * seconds:
        problems.append(f"length {n / SR:.3f} s against {seconds}")
    seam = None
    if loop:
        # continuity: the jump from the last sample to the first is no bigger than an ordinary step inside the
        # clip, and the last and first 5 ms match in level and in spectrum. For noise, two neighbouring 5 ms blocks
        # differ by chance, so the seam's difference is compared with every adjacent pair of blocks inside the clip
        # (it must be within 3 dB, or no worse than the most different ordinary pair inside the clip).
        steps = np.abs(np.diff(x, axis=0))
        jump = np.abs(x[0] - x[-1]).max()
        typical = np.percentile(steps, 99.5)
        k = N(0.005)
        blocks = x[: (n // k) * k].mean(axis=1).reshape(-1, k)
        lv = 20 * np.log10(np.sqrt((blocks ** 2).mean(axis=1)) + 1e-12)
        sp = np.abs(np.fft.rfft(blocks * np.hanning(k), axis=1))
        sp /= np.linalg.norm(sp, axis=1, keepdims=True) + 1e-12
        lvl = abs(lv[0] - lv[-1])
        corr = float(np.dot(sp[0], sp[-1]))
        lvl_max = float(np.abs(np.diff(lv)).max())
        corr_min = float((sp[1:] * sp[:-1]).sum(axis=1).min())
        seam = {"jump": round(float(jump), 6), "typical_step_p99_5": round(float(typical), 6),
                "level_diff_db_first_last_5ms": round(float(lvl), 2),
                "level_diff_db_adjacent_5ms_max": round(lvl_max, 2),
                "spectral_corr_first_last_5ms": round(corr, 3), "spectral_corr_adjacent_5ms_min": round(corr_min, 3)}
        if jump > max(typical, 2 / 32768):
            problems.append(f"seam jump {jump:.6f} > typical {typical:.6f}")
        if lvl > max(3.0, lvl_max):
            problems.append(f"seam level differs {lvl:.1f} dB (adjacent blocks at most {lvl_max:.1f})")
        if corr < min(0.8, corr_min):
            problems.append(f"seam spectra differ (corr {corr:.2f}, adjacent blocks at least {corr_min:.2f})")
    else:
        if np.abs(q[0]).max() > 1 or np.abs(q[-1]).max() > 1:
            problems.append("does not start and end at silence")
        if db(np.abs(x[-N(0.002):]).max()) > -60:
            problems.append("last 2 ms above -60 dBFS")
        # it must have decayed before the final fade, so the fade never cuts off sound
        a, b = n - N(END_FADE) - N(win), n - N(END_FADE)
        pre = np.sqrt((x[a:b] ** 2).mean())
        if db(pre) > db(st_max) - 20:
            problems.append(f"still sounding before the end fade ({db(pre) - db(st_max):.1f} dB re max)")
    return {
        "peak_dbfs": round(db(peak), 2),
        "true_peak_dbfs": round(db(true_peak), 2),
        "rms_dbfs": round(db(rms), 2),
        "short_term_max_rms_dbfs": round(db(st_max), 2),
        "loudness_max_50ms_a": round(float(loudness_max(x)), 1),
        "below_40hz_db": round(float(sub_bass_db(x)), 1),
        "balance_left_minus_right_db": round(float(bal), 2),
        "dc_max": round(float(dc), 6),
        "seam": seam,
    }, problems


# ----------------------------------------------------------------------------------------------------------
# Contact sheet and montage
# ----------------------------------------------------------------------------------------------------------

COLOURS = {"lattice": "#39c6d6", "anchor": "#e0a040", "system": "#b0b0b0"}


def contact_sheet(clips, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cols = 6
    rows = int(np.ceil(len(clips) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3.2, rows * 2.4), facecolor="#101418")
    for ax in axes.flat:
        ax.set_facecolor("#101418")
        ax.axis("off")
    for ax, (name, q, info) in zip(axes.flat, clips):
        ax.axis("on")
        x = q.astype(float).mean(axis=1) / 32768
        nper = 256 if len(x) < 4800 else 512
        f, tt, Z = signal.stft(x, SR, nperseg=nper, noverlap=nper * 3 // 4)
        S = 20 * np.log10(np.maximum(2 * np.abs(Z), 1e-9))
        ax.pcolormesh(tt, np.maximum(f, 1), S, vmin=-110, vmax=-20, cmap="magma", shading="auto")
        ax.set_yscale("log")
        ax.set_ylim(60, 20000)
        ax.set_xlim(0, len(x) / SR)
        ax.tick_params(colors="#808890", labelsize=6)
        ax.set_yticks([100, 1000, 10000])
        ax.set_yticklabels(["100", "1k", "10k"])
        sysname = name.split("_")[0]
        loop = " LOOP" if info["loop"] else ""
        ax.set_title(f"{name}{loop}\npk {info['peak_dbfs']:.0f}  loud {info['loudness_max_50ms_a']:.0f}  "
                     f"L-R {info['balance_left_minus_right_db']:+.1f} dB",
                     fontsize=7, color=COLOURS[sysname], pad=3)
        for s in ax.spines.values():
            s.set_color("#30363c")
    fig.suptitle("Ashfall interface sounds: spectrograms (mid channel, dBFS -110..-20, log frequency 60 Hz-20 kHz, "
                 "time axis in seconds per clip)", color="#d0d4d8", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=90, facecolor=fig.get_facecolor())
    plt.close(fig)


def montage(clips, path, md_path):
    gap, group_gap = N(0.6), N(1.2)
    parts = [np.zeros((N(0.3), 2), dtype=np.int16)]
    lines = ["# Montage order", "",
             "`montage.wav` (48 kHz, 16 bit, stereo) plays every clip once at its authored level, 0.6 s apart, "
             "with 1.2 s between the three systems. The two loops play twice back to back, so the seam can be heard. "
             "Nothing in it has been normalised: it is how loud the clips are relative to each other.", "",
             "| # | Starts at | Clip | System | Length (s) | Peak (dBFS) | Loudest 50 ms (A) |",
             "|---|---|---|---|---|---|---|"]
    pos = N(0.3)
    prev = None
    for i, (name, q, info) in enumerate(clips, 1):
        sysname = name.split("_")[0]
        if prev and sysname != prev:
            parts.append(np.zeros((group_gap - gap, 2), dtype=np.int16))
            pos += group_gap - gap
        prev = sysname
        body = np.concatenate([q, q]) if info["loop"] else q
        lines.append(f"| {i} | {pos / SR:6.2f} s | {name}{' (x2, loop)' if info['loop'] else ''} | {sysname} | "
                     f"{info['seconds']} | {info['peak_dbfs']} | {info['loudness_max_50ms_a']} |")
        parts.append(body)
        parts.append(np.zeros((gap, 2), dtype=np.int16))
        pos += len(body) + gap
    write_wav(path, np.concatenate(parts))
    lines += ["", f"Total length {pos / SR:.1f} s.", ""]
    md_path.write_text("\n".join(lines))


# ----------------------------------------------------------------------------------------------------------

GENERATORS = {name: globals()[name] for name in SET}


def main():
    OUT.mkdir(exist_ok=True)
    clips, failures, manifest = [], {}, []
    jobs = [(base, v, VARIANTS.get(base, 1), spec) for base, spec in SET.items() for v in range(VARIANTS.get(base, 1))]
    for base, v, count, (seconds, loud_target, loop, release, use) in jobs:
        name = base if v == 0 else f"{base}_{'abcd'[v]}"
        r = rng_for(name)
        t = tvec(N(seconds))
        x = GENERATORS[base](t, r, v) if count > 1 else GENERATORS[base](t, r)
        assert x.shape == (len(t), 2), (name, x.shape)
        q = finish(x, loud_target, loop, release, rng_for(name, 1))
        path = OUT / f"{name}.wav"
        write_wav(path, q)
        back = read_wav(path)
        assert np.array_equal(back, q), name
        info, problems = measure(name, back, seconds, loop, release)
        entry = {"name": name, "system": name.split("_")[0], "file": f"out/{name}.wav",
                 "seconds": round(len(q) / SR, 4), "loudness_target": loud_target, **info, "loop": loop, "use": use,
                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        if count > 1:
            entry["round_robin"] = {"set": base, "index": v + 1, "of": count}
        if entry["seam"] is None:
            del entry["seam"]
        manifest.append(entry)
        clips.append((name, back, entry))
        if problems:
            failures[name] = problems
        print(f"{name:22s} {entry['seconds']:6.3f}s  pk {info['peak_dbfs']:6.1f}  tp {info['true_peak_dbfs']:6.1f}  "
              f"rms {info['rms_dbfs']:6.1f}  loud {info['loudness_max_50ms_a']:6.1f}  "
              f"sub40 {info['below_40hz_db']:6.1f}  L-R {info['balance_left_minus_right_db']:+5.1f}"
              f"{'  ' + '; '.join(problems) if problems else ''}")
    (HERE / "manifest.json").write_text(json.dumps({
        "generator": "build_audio.py",
        "format": {"sample_rate": SR, "bits": 16, "channels": 2},
        "levels": "authored levels (loudest 50 ms A-weighted = loudness_target); import in Unity without Normalize "
                  "and without Force To Mono, on a 2D source (spatial blend 0) so the Anchor's left placement survives",
        "verified_by": "measurement only; nobody has listened to these clips",
        "clips": manifest}, indent=1) + "\n")
    contact_sheet(clips, HERE / "spectrograms.png")
    montage(clips, HERE / "montage.wav", HERE / "MONTAGE.md")
    if failures:
        raise SystemExit("QC FAILED:\n" + "\n".join(f"  {k}: {'; '.join(v)}" for k, v in failures.items()))
    print(f"QC passed for {len(clips)} clips.")


if __name__ == "__main__":
    main()
