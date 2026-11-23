"""The 26 burn-zone sounds, synthesised (numpy/scipy, deterministic, no samples and no paid service).

  ~/.local/state/ward-programme/heavy.sh uv run --with numpy --with scipy python make_audio.py [names]

Mono 44.1 kHz 16-bit in Assets/AthenHill/Audio/BurnZones. Loops are built circularly (FFT filters, wrapped events),
so the last sample runs into the first. Loops sit at -24 LUFS, one-shots peak at -6 dBFS.
Sources are noise, impulse showers, stick-slip pulse trains through modal banks, and a jittered glottal pulse through
moving formants. No steady sine is used anywhere.
"""
import sys
import zlib
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
OUT = Path(__file__).resolve().parents[3] / 'unity/AthenHill/Assets/AthenHill/Audio/BurnZones'
JOBS = {}


def job(fn):
    JOBS[fn.__name__] = fn
    return fn


def samples(seconds):
    return int(round(seconds * SR))


def band(x, lo=0.0, hi=SR / 2, order=3, tilt=0.0):
    """Circular (FFT) band filter, so a filtered loop still loops. `tilt` is in dB per octave about 1 kHz."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if lo > 0:
        g /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    if hi < SR / 2:
        g /= np.sqrt(1 + (f / hi) ** (2 * order))
    if tilt:
        g *= (np.maximum(f, 25) / 1000) ** (tilt / 6.02)
    return np.fft.irfft(X * g, len(x))


def unit(x):
    return x / (np.std(x) + 1e-12)


def noise(rng, n, lo=0.0, hi=SR / 2, order=3, tilt=0.0):
    return unit(band(rng.standard_normal(n), lo, hi, order, tilt))


def wander(rng, n, hz, depth, mean=1.0):
    """A slow random envelope that wraps."""
    X = np.zeros(n // 2 + 1, complex)
    top = max(int(hz * n / SR), 3)
    X[1:top + 1] = (rng.standard_normal(top) + 1j * rng.standard_normal(top)) / np.arange(1, top + 1) ** .3
    return np.maximum(mean + depth * unit(np.fft.irfft(X, n)), 0)


def env(n, *points):
    t, v = zip(*points)
    return np.interp(np.arange(n) / SR, t, v)


def hit(n, at, attack, decay):
    t = np.arange(n) / SR - at
    return np.where(t < 0, 0, np.minimum(t / max(attack, 1e-4), 1) * np.exp(-np.maximum(t, 0) / decay))


def place(out, x, at, gain=1.0, loop=False):
    i = samples(at)
    if loop:
        idx = (np.arange(len(x)) + i) % len(out)
        np.add.at(out, idx, x * gain)
    elif i < len(out):
        m = min(len(x), len(out) - i)
        out[i:i + m] += x[:m] * gain


def ping(rng, freqs, decays, amps=None, seconds=None):
    """A modal impact: inharmonic partials, each slightly detuned and split so that none rings as a beep."""
    seconds = seconds or max(decays) * 6
    t = np.arange(samples(seconds)) / SR
    out = np.zeros_like(t)
    for i, (f, d) in enumerate(zip(freqs, decays)):
        a = amps[i] if amps else 1 / (1 + i * .35)
        for split in (1 + rng.normal(0, .003), 1 + rng.normal(.01, .004)):
            out += a * np.sin(2 * np.pi * f * split * t + rng.uniform(0, 6.28)) * np.exp(-t / (d * rng.uniform(.8, 1.1)))
    out *= np.minimum(t / .0007, 1)
    return unit_peak(out)


def unit_peak(x):
    return x / (np.max(np.abs(x)) + 1e-12)


def metal(rng, size=1.0, ring=.12, count=9):
    f = np.sort(rng.uniform(1, 16, count)) * 190 / size
    f = f[f < 14000]
    body = ping(rng, f, [ring / (1 + i * .25) for i in range(len(f))])
    click = burst(rng, .02, 900, 11000, .003)
    out = np.zeros(max(len(body), len(click)))
    place(out, body, 0, .8)
    place(out, click, 0, .6)
    return out


def burst(rng, seconds, lo, hi, decay, attack=.0005):
    n = max(samples(seconds), 64)
    x = unit_peak(band(rng.standard_normal(n), lo, hi))
    return x * hit(n, 0, attack, decay) * np.minimum((n - np.arange(n)) / (n * .2), 1)


def thud(rng, hz=90.0, decay=.12):
    n = samples(decay * 6)
    body = unit_peak(band(rng.standard_normal(n), hz * .4, hz * 2.2, 2))
    return body * hit(n, 0, .002, decay)


def shower(rng, n, rate, lo, hi, short, long, loop=False, density=None, power=1.8):
    """Poisson impulses with a heavy-tailed level: crackle, grit, rubble."""
    out = np.zeros(n)
    count = rng.poisson(rate * n / SR)
    at = rng.random(count) * n / SR
    if density is not None and count:
        keep = rng.random(count) < np.interp(at, np.arange(n) / SR, density / (density.max() + 1e-9))
        at = at[keep]
    for t in at:
        d = rng.uniform(short, long)
        centre = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        g = burst(rng, d * 5, centre * .55, min(centre * 1.8, 20000), d)
        place(out, g, t, min(rng.pareto(power) * .25 + .1, 1.6), loop)
    return out


def slip(rng, n, rate, jitter=.2):
    """Stick-slip: an irregular pulse train whose rate follows `rate` (Hz per sample)."""
    phase = np.cumsum(rate * np.maximum(1 + unit(band(rng.standard_normal(n), 0, 18)) * jitter, .1) / SR)
    edges = np.flatnonzero(np.diff(np.floor(phase)) > 0)
    out = np.zeros(n)
    out[edges] = rng.lognormal(0, .5, len(edges))
    return out


def resonate(rng, x, freqs, decays, loop=False):
    ir = ping(rng, freqs, decays)
    if loop:
        return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir, len(x)), len(x))
    return signal.fftconvolve(x, ir)[:len(x)]


def moving(x, response):
    """Time-varying filter: response(t, f) is a gain for each short-time spectrum cell."""
    f, t, X = signal.stft(x, SR, nperseg=1024, noverlap=896)
    T, F = np.meshgrid(t, f)
    return np.fft.irfft(np.fft.rfft(signal.istft(X * response(T, F), SR, nperseg=1024, noverlap=896)[1][:len(x)]), len(x))


def sweep(x, t_points, hz_points, width=.45):
    def response(T, F):
        c = np.interp(T, t_points, hz_points)
        return np.exp(-(np.log(np.maximum(F, 20) / c) / width) ** 2)
    return unit(moving(x, response))


def voice(rng, n, pitch, jitter=.03, breath=.2, rough=0.0):
    """Glottal pulses with jitter, an optional subharmonic roughness, and breath in the open phase."""
    f0 = pitch * np.maximum(1 + unit(band(rng.standard_normal(n), 0, 45)) * jitter, .3)
    phase = np.cumsum(f0) / SR
    p, cycle = phase % 1, np.floor(phase)
    open_ = np.where(p < .55, np.sin(np.pi * np.minimum(p / .55, 1)) ** 2, 0)
    shimmer = 1 + jitter * 3 * np.interp(cycle, np.arange(cycle.max() + 2), rng.standard_normal(int(cycle.max()) + 2))
    if rough:
        shimmer *= 1 - rough * ((cycle % 2) * .7 + .3 * band(rng.standard_normal(n), 20, 90) * 8)
    src = np.diff(open_ * shimmer, prepend=0) * SR / np.maximum(f0, 1)
    return unit(src) + breath * unit(band(rng.standard_normal(n), 700, 8000)) * (.3 + open_)


def formants(x, tracks):
    """tracks: [(times, centre Hz, bandwidth Hz, gain)]"""
    def response(T, F):
        g = np.full(F.shape, .012)
        for times, centres, width, gain in tracks:
            c = np.interp(T, times, centres)
            g += gain / np.sqrt(1 + ((F - c) / (width / 2)) ** 2) ** 1.5
        return g
    return unit(moving(x, response))


def echo(x, *taps):
    out = x.copy()
    for delay, gain, top in taps:
        place(out, band(x, 60, top), delay, gain)
    return out


# ---- loops ---------------------------------------------------------------------------------------------------------

@job
def fire_loop(rng):
    n = samples(7)
    roar = noise(rng, n, 70, 420, 2) * wander(rng, n, 7, .3) * .42
    lick = noise(rng, n, 300, 1800, 2, -3) * wander(rng, n, 14, .45) * .26
    hiss = noise(rng, n, 3000, 10000) * wander(rng, n, 3, .4) * .035
    fine = shower(rng, n, 42, 1500, 9000, .0007, .004, True, wander(rng, n, 2, .6)) * 3.6
    pops = shower(rng, n, 3.0, 400, 1600, .006, .02, True) * 3.2
    knock = shower(rng, n, .7, 120, 300, .02, .05, True) * 2.0
    return roar + lick + hiss + fine + pops + knock


@job
def jet_loop(rng):
    n = samples(4.5)
    buzz = np.maximum(1 + unit(band(rng.standard_normal(n), 25, 75)) * .3, 0)
    roar = noise(rng, n, 90, 900, 2) * buzz * wander(rng, n, 5, .12)
    tear = noise(rng, n, 900, 4500, 2, -2) * buzz * .55
    hiss = noise(rng, n, 5000, 14000) * wander(rng, n, 9, .15) * .16
    spit = shower(rng, n, 24, 1200, 6000, .001, .005, True)
    return roar + tear + hiss + spit


@job
def gas_loop(rng):
    n = samples(6)
    hiss = noise(rng, n, 1600, 7000, 2, -2) * wander(rng, n, 4, .3) * .55
    breath = noise(rng, n, 250, 900, 2) * wander(rng, n, 1.2, .45) * .35
    seep = noise(rng, n, 8000, 13000) * wander(rng, n, 18, .5) * .06
    out = hiss + breath + seep
    for at in rng.random(22) * 6:        # wet glugs in the sump
        d = rng.uniform(.05, .12)
        x = noise(rng, samples(d), 60, 4000)
        f = rng.uniform(180, 420)
        g = sweep(x, [0, d], [f, f * rng.uniform(1.6, 2.4)], .16) * hit(len(x), 0, .006, d / 3)
        place(out, g, at, rng.uniform(.3, .8), True)
    return out


@job
def heat_loop(rng):
    n = samples(6.5)
    air = noise(rng, n, 110, 260, 2) * wander(rng, n, 2, .3) * .3
    draught = noise(rng, n, 700, 1900, 2, -3) * wander(rng, n, 9, .5) * .2
    sizzle = shower(rng, n, 16, 3000, 10000, .001, .003, True, wander(rng, n, 1, .8)) * 1.4
    out = air + draught + sizzle
    for at in np.sort(rng.random(19) * 6.5):     # plate ticking as it expands
        p = metal(rng, rng.uniform(.3, .8), rng.uniform(.015, .05))
        place(out, p, at, rng.uniform(.6, 1.5), True)
    return out


@job
def ash_wind_loop(rng):
    n = samples(8)
    gust = wander(rng, n, .6, .32)
    low = noise(rng, n, 90, 380, 2) * gust * .55
    mid = noise(rng, n, 380, 1300, 2, -4) * gust ** 2 * wander(rng, n, 3, .2) * .5
    howl = noise(rng, n, 520, 640, 2) * wander(rng, n, 1, .7, .5) * gust * .22
    flakes = noise(rng, n, 5000, 12000) * gust ** 3 * .03
    patter = shower(rng, n, 30, 2500, 8000, .001, .004, True, gust ** 2) * 1.2
    return low + mid + howl + flakes + patter


# ---- hazards -------------------------------------------------------------------------------------------------------

@job
def jet_tell(rng):
    n = samples(1.45)
    x = rng.standard_normal(n)
    rise = sweep(x, [0, 1.4], [700, 6500], .3) * env(n, (0, 0), (.1, .25), (1.0, .7), (1.38, 1), (1.45, 0))
    low = noise(rng, n, 120, 700) * env(n, (0, 0), (.7, .08), (1.38, .45), (1.45, 0))
    stutter = np.maximum(1 + unit(band(rng.standard_normal(n), 8, 28)) * .5, 0)
    out = rise * np.where(np.arange(n) < samples(.6), stutter, 1) + low
    place(out, metal(rng, 1.2, .04), .02, 1.4)
    place(out, metal(rng, .6, .025), .17, .7)
    out += shower(rng, n, 30, 2000, 8000, .001, .003, density=env(n, (0, .1), (1.4, 1))) * .7
    return out


@job
def gas_blast(rng):
    n = samples(3)
    crack = noise(rng, n, 700, 9000) * hit(n, .02, .001, .03) * 2.2
    whump = noise(rng, n, 30, 170, 2) * hit(n, .025, .012, .3) * 2.6
    roll = sweep(rng.standard_normal(n), [0, .4, 3], [1100, 500, 160], .6) * hit(n, .03, .05, .5) * 1.0
    tail = noise(rng, n, 60, 500, 2) * hit(n, .3, .2, .7) * .35
    debris = shower(rng, n, 60, 600, 6000, .003, .012, density=env(n, (0, 0), (.3, 1), (1.8, .1), (2.6, 0))) * .8
    out = np.tanh((crack + whump + roll + tail) * .7) + debris
    for at in (.55, .8, 1.15):
        place(out, metal(rng, rng.uniform(.5, 1.2), .05), at, .25)
    return echo(out, (.21, .2, 1200), (.47, .1, 700))


@job
def burn_hit(rng):
    n = samples(.8)
    whuff = noise(rng, n, 80, 600) * hit(n, 0, .01, .07) * 1.5
    sear = noise(rng, n, 2500, 9500) * hit(n, .02, .03, .16) * .6
    spit = shower(rng, n, 130, 2000, 9000, .001, .005, density=env(n, (0, 1), (.7, 0))) * 1.0
    return whuff + sear + spit


@job
def dose_tick(rng):
    """Crawling crystal grains over a soft pressure pulse: deliberately not a counter click."""
    n = samples(.42)
    out = noise(rng, n, 120, 320) * hit(n, .01, .03, .07) * .5
    for i in range(16):
        at = .01 + .25 * (i / 16) ** 1.4 + rng.uniform(0, .01)
        f = rng.uniform(2200, 5200)
        grain = ping(rng, [f, f * 1.37, f * 2.2], [.006, .004, .003], seconds=.04)
        place(out, grain, at, .7 * (1 - i / 20))
        place(out, burst(rng, .02, 3000, 9000, .004), at, .35)
    return out


@job
def creak(rng):
    n = samples(2.3)
    t = np.arange(n) / SR
    rate = np.interp(t, [0, .5, .8, 1.3, 1.7, 2.3], [28, 75, 40, 110, 60, 30])
    level = env(n, (0, 0), (.1, .7), (.55, 1), (.72, .15), (.9, .8), (1.35, 1), (1.6, .3), (1.8, .7), (2.3, 0))
    bow = slip(rng, n, rate) * level
    groan = unit(resonate(rng, bow, [172, 263, 411, 587, 933, 1370, 2110], [.07, .06, .04, .03, .02, .012, .008])) * .8
    body = unit(resonate(rng, slip(rng, n, rate * .5) * level, [71, 118, 205], [.09, .07, .05])) * .35
    grit = shower(rng, n, 90, 2000, 8000, .001, .004, density=env(n, (0, 0), (.6, .2), (1.5, 1), (2.3, .3))) * 1.2
    out = groan + body + grit
    for at in (.74, 1.62):
        place(out, burst(rng, .08, 300, 5000, .012), at, 2.5)
    return out


@job
def collapse(rng):
    n = samples(3.4)
    out = noise(rng, n, 28, 160, 2) * env(n, (0, 0), (.25, .8), (.9, 1), (2, .3), (3.4, 0)) * 1.2
    place(out, burst(rng, .15, 250, 7000, .025), .03, 4)
    blows = np.sort(np.r_[.22, .42, rng.uniform(.3, 1.8, 24)])
    for i, at in enumerate(blows):
        big = i in (1, 4, 9)
        place(out, thud(rng, rng.uniform(60, 160), .16 if big else .06), at, 3.2 if big else rng.uniform(.7, 1.6))
        if i % 3 == 0:
            place(out, metal(rng, rng.uniform(.8, 2.4), rng.uniform(.05, .14)), at + .01, rng.uniform(.4, 1.0))
        place(out, burst(rng, .1, 400, 3500, .02), at, rng.uniform(.6, 1.4))
    out += shower(rng, n, 190, 500, 6000, .002, .01, density=env(n, (0, 0), (.4, 1), (1.6, .5), (3.2, 0))) * 1.1
    out += noise(rng, n, 1200, 6000) * env(n, (0, 0), (.8, .25), (2, .1), (3.4, 0)) * .8
    return np.tanh(out * .4)


# ---- work ----------------------------------------------------------------------------------------------------------

@job
def work_pry(rng):
    n = samples(1.6)
    out = np.zeros(n)
    for start, length, lo, hi in ((.02, .38, 50, 90), (.5, .3, 80, 140), (.9, .42, 60, 190)):
        m = samples(length)
        bow = slip(rng, m, np.linspace(lo, hi, m)) * np.sin(np.linspace(0, np.pi, m)) ** .6
        modes = np.array([310, 470, 760, 1240, 1890, 2650]) * rng.uniform(.85, 1.15)
        place(out, unit(resonate(rng, bow, list(modes), [.04, .035, .025, .02, .012, .008])), start, .8)
        place(out, noise(rng, m, 1500, 6000) * np.sin(np.linspace(0, np.pi, m)) * .15, start)
    place(out, thud(rng, 130, .05), 1.33, 2.5)
    place(out, metal(rng, .9, .07), 1.33, 2.2)
    return out


@job
def work_cut(rng):
    n = samples(1.9)
    load = env(n, (0, 0), (.06, .5), (.2, .45), (.26, 1), (.75, .9), (.8, .4), (.92, 1), (1.4, .85), (1.45, .45), (1.55, 1), (1.8, .7), (1.9, 0))
    motor = slip(rng, n, 190 + 50 * (1 - load), .06)
    body = unit(resonate(rng, motor, [380, 690, 1130, 1730, 2900], [.004, .004, .003, .002, .002]))
    teeth = np.maximum(1 + unit(band(rng.standard_normal(n), 90, 220)) * .5, 0)
    grind = noise(rng, n, 1400, 8500, 2) * teeth * load ** 2
    sparks = shower(rng, n, 120, 3000, 12000, .0008, .004, density=load ** 3) * .8
    return (body * .45 * np.minimum(load * 3, 1) + grind * .65 + sparks) * np.minimum(load * 4, 1)


@job
def work_break(rng):
    n = samples(1.6)
    out = np.zeros(n)
    for i, at in enumerate((.04, .52, 1.0)):
        g = 1 + i * .3
        place(out, thud(rng, 110 + i * 25, .05), at, 2.6 * g)
        place(out, burst(rng, .09, 600, 7000, .014), at, 1.8 * g)
        place(out, metal(rng, [1.6, 1.2, 1.9][i], .04), at + .003, .9)
        after = shower(rng, samples(.45), 70 * g, 900, 5000, .002, .008, density=env(samples(.45), (0, 1), (.45, 0)))
        place(out, after, at + .03, g)
    return out


@job
def work_scrape(rng):
    n = samples(1.6)
    out = np.zeros(n)
    for i, (at, length) in enumerate(((.02, .4), (.55, .33), (1.02, .5))):
        m = samples(length)
        shape = np.sin(np.linspace(0, np.pi, m)) ** .7
        tex = np.maximum(1 + unit(band(rng.standard_normal(m), 30, 110)) * .6, 0)
        rasp = sweep(rng.standard_normal(m), [0, length], [[1400, 2400], [2800, 1700], [1100, 3100]][i], .5)
        chips = shower(rng, m, 260, 1800, 8000, .0008, .003)
        place(out, (rasp * tex * .6 + chips * .9) * shape, at)
    return out


@job
def work_unbolt(rng):
    n = samples(1.7)
    out = np.zeros(n)
    m = samples(.22)
    squeal = unit(resonate(rng, slip(rng, m, np.linspace(160, 90, m), .3), [820, 1330, 2210, 3470], [.01, .008, .006, .004]))
    place(out, squeal * np.sin(np.linspace(0, np.pi, m)), .02, .5)
    for start, count, gap in ((.3, 6, .035), (.66, 7, .03), (1.0, 5, .026)):
        for i in range(count):
            at = start + i * gap * rng.uniform(.9, 1.1)
            place(out, ping(rng, [1900, 2750, 4100, 6300], [.005, .004, .003, .002], seconds=.03), at, rng.uniform(.8, 1.2))
            place(out, burst(rng, .02, 1500, 9000, .002), at, .8)
    place(out, metal(rng, .3, .05), 1.36, 1.3)
    place(out, metal(rng, .28, .03), 1.49, .6)
    place(out, metal(rng, .27, .02), 1.56, .3)
    return out


@job
def piece_drop(rng):
    n = samples(.95)
    out = np.zeros(n)
    for at, g in ((.005, 1), (.2, .4), (.31, .17)):
        place(out, thud(rng, 105, .05), at, 2.4 * g)
        place(out, metal(rng, 1.5, .06), at, 1.2 * g)
        place(out, burst(rng, .12, 700, 4500, .025), at, g)
    out += shower(rng, n, 80, 1500, 6000, .001, .006, density=env(n, (0, 1), (.6, 0))) * .4
    return out


@job
def piece_lift(rng):
    n = samples(.62)
    cloth = noise(rng, n, 700, 4500, 2) * wander(rng, n, 25, .7) * env(n, (0, 0), (.12, .8), (.3, .3), (.45, .6), (.62, 0)) * .35
    drag = noise(rng, n, 200, 900) * env(n, (0, 0), (.04, .6), (.16, 0)) * .5
    out = cloth + drag
    place(out, metal(rng, .7, .025), .1, .7)
    place(out, thud(rng, 170, .025), .4, 1.2)
    return out


@job
def inspect(rng):
    n = samples(.4)
    out = noise(rng, n, 1500, 6000) * env(n, (0, 0), (.06, .12), (.2, .02), (.4, 0))
    for at, g in ((.03, .6), (.15, 1)):
        place(out, ping(rng, [1250, 1980, 3300, 5100], [.006, .005, .003, .002], seconds=.04), at, g * .7)
        place(out, burst(rng, .025, 900, 7000, .003), at, g)
    return out


# ---- creatures and people ------------------------------------------------------------------------------------------

def glottis(rng, n, pitch, jitter=.03, shimmer=.15, sub=0.0, chaos=0.0, open_q=.6, over=4):
    """Canine source, cycle by cycle at 4x: Rosenberg pulses (differentiated for lip radiation) with period and
    amplitude perturbation, period doubling (`sub`, the growl) and bursts of irregular cycles (`chaos`)."""
    rate, m = SR * over, n * over
    track = [np.broadcast_to(q, (n,)) for q in (pitch, jitter, shimmer, sub, chaos)]
    out, at, k = np.zeros(m), 0, 0
    while at < m:
        f, jit, shim, double, wild = [q[min(at // over, n - 1)] for q in track]
        period = rate / max(f, 30) * max(1 + rng.normal() * jit, .5)
        amp = max(1 + rng.normal() * shim, .1)
        if k % 2:
            amp *= 1 - double
            period *= 1 + double * .13
        if rng.random() < wild:
            period *= rng.uniform(.6, 1.5)
            amp *= rng.uniform(.3, 1.4)
        length = max(int(period), 8)
        rise = max(int(length * open_q * .68), 2)
        fall = max(int(length * open_q * .32), 2)
        pulse = np.concatenate([.5 - .5 * np.cos(np.pi * np.arange(rise) / rise), np.cos(.5 * np.pi * np.arange(fall) / fall)]) * amp
        take = min(len(pulse), m - at)
        out[at:at + take] = pulse[:take]
        at += length
        k += 1
    opening = signal.resample_poly(out, 1, over)[:n]
    return unit(np.diff(opening, prepend=0)), np.clip(opening, 0, 1.5)


def canine(rng, n, pitch, tracks, breath=.3, air=(700, 6500), **source):
    """Source and filter: the folds plus turbulence that comes mostly through the open phase, then a moving tract."""
    buzz, opening = glottis(rng, n, pitch, **source)
    turbulence = noise(rng, n, air[0], air[1], 2) * (.35 + opening)
    return formants(buzz + breath * turbulence, tracks)


def bark(rng, seconds, high):
    n = samples(seconds)
    t = np.arange(n) / SR
    d = seconds
    pitch = np.interp(t, [0, .2 * d, .5 * d, d], [.62 * high, high, .85 * high, .45 * high])
    tract = [([0, .25 * d, d], [480, 930, 520], 200, 1.0), ([0, .25 * d, d], [1300, 1720, 1250], 280, .75),
             ([0, d], [2700, 2500], 420, .35), ([0], [3700], 600, .18)]     # the mouth opens and shuts
    body = canine(rng, n, pitch, tract, breath=.55, jitter=.07, shimmer=.3, sub=.4, chaos=.18)
    body = np.tanh(body * .8) * env(n, (0, 0), (.009, 1), (.35 * d, .85), (.6 * d, .3), (d, 0))
    chest = noise(rng, n, 120, 330) * hit(n, 0, .006, .04) * .35
    cough = noise(rng, n, 900, 5000) * hit(n, 0, .002, .018) * .35
    return body + chest + cough


@job
def hound_alert(rng):
    """A chesty growl that rattles and swells, a catch of breath, two rough barks."""
    n = samples(2.4)
    out = np.zeros(n)
    m = samples(1.5)
    t = np.arange(m) / SR
    pitch = np.interp(t, [0, .5, .9, 1.3, 1.5], [78, 92, 84, 118, 135])
    tract = [([0, .8, 1.5], [380, 430, 560], 130, 1.0), ([0, .8, 1.5], [1050, 1180, 1350], 200, .75),
             ([0], [2050], 300, .4), ([0], [2900], 420, .22), ([0], [3800], 600, .1)]
    growl = canine(rng, m, pitch, tract, breath=.22, jitter=.06, shimmer=.22, sub=np.interp(t, [0, 1.5], [.4, .7]), chaos=.07)
    rattle = np.maximum(1 + unit(band(rng.standard_normal(m), 18, 34)) * .42, .1)
    place(out, band(growl * rattle, 75) * env(m, (0, 0), (.15, .3), (.6, .55), (.8, .4), (1.3, .85), (1.5, 0)), 0)
    m = samples(.14)
    suck = formants(rng.standard_normal(m), [([0], [700], 400, 1), ([0], [1900], 700, .6)])
    place(out, suck * np.sin(np.linspace(0, np.pi, m)) * .16, 1.43)
    place(out, bark(rng, .21, 390), 1.58, 1.7)
    place(out, bark(rng, .25, 330), 1.98, 2.0)
    return out


@job
def hound_attack(rng):
    """A rising snarl through bared teeth, then jaws, spit and the end of the growl."""
    n = samples(1.1)
    out = np.zeros(n)
    m = samples(.66)
    t = np.arange(m) / SR
    pitch = np.interp(t, [0, .2, .45, .66], [125, 175, 265, 210])
    tract = [([0, .45, .66], [460, 720, 600], 170, 1.0), ([0, .45, .66], [1300, 1750, 1500], 260, .95),
             ([0], [2500], 380, .6), ([0], [3400], 500, .3)]
    snarl = canine(rng, m, pitch, tract, breath=.5, air=(1200, 7000), jitter=.09, shimmer=.3,
                   sub=.6, chaos=np.interp(t, [0, .5], [.08, .35]))
    flutter = np.maximum(1 + unit(band(rng.standard_normal(m), 26, 48)) * .38, .1)
    teeth = noise(rng, m, 2500, 7500) * flutter * .13
    place(out, np.tanh(snarl * .9) * flutter * env(m, (0, 0), (.06, .5), (.42, 1), (.6, .8), (.66, 0)) + teeth * env(m, (0, 0), (.4, 1), (.66, 0)), 0)
    for at, g in ((.665, 1.6), (.677, 1.2)):
        place(out, burst(rng, .03, 1100, 7500, .003), at, g)
    place(out, thud(rng, 240, .016), .665, 1.0)
    m = samples(.17)
    slop = sweep(rng.standard_normal(m), [0, .05, .17], [2400, 750, 1500], .4) * shower(rng, m, 300, 300, 3000, .002, .006)
    place(out, unit(slop) * env(m, (0, 0), (.01, .4), (.17, 0)), .685)
    place(out, shower(rng, m, 120, 600, 3500, .002, .007), .69, .9)
    m = samples(.3)
    tail = canine(rng, m, np.linspace(120, 88, m), [([0], [420], 140, 1), ([0], [1150], 220, .6), ([0], [2300], 350, .3)],
                  breath=.3, jitter=.07, shimmer=.25, sub=.65, chaos=.1)
    place(out, tail * env(m, (0, 0), (.04, .45), (.3, 0)), .8)
    return out


@job
def hound_hurt(rng):
    """One sharp arched yelp that cracks, and a smaller one after it."""
    n = samples(.72)
    out = np.zeros(n)
    for at, d, high, level in ((0, .26, 1250, 1.0), (.37, .24, 850, .38)):
        m = samples(d)
        t = np.arange(m) / SR
        pitch = np.interp(t, [0, .15 * d, .4 * d, .75 * d, d], [.5 * high, .97 * high, high, .65 * high, .36 * high])
        crack = np.interp(t, [0, .5 * d, .65 * d, d], [.04, .04, .45, .3])
        tract = [([0, .3 * d, d], [750, 1250, 700], 380, 1.0), ([0, .3 * d, d], [1900, 2350, 1700], 450, .7),
                 ([0], [3300], 600, .4), ([0], [4600], 800, .18)]
        cry = canine(rng, m, pitch, tract, breath=.42, jitter=.035, shimmer=.16, sub=crack, chaos=crack * .3, open_q=.5)
        place(out, cry * env(m, (0, 0), (.012, 1), (.55 * d, .7), (d, 0)), at, level)
    return out


@job
def hound_death(rng):
    """A cry that sags into a breaking whine, then the long breath out."""
    n = samples(2.6)
    out = np.zeros(n)
    m = samples(1.45)
    t = np.arange(m) / SR
    pitch = np.interp(t, [0, .06, .2, .55, .8, 1.15, 1.45], [520, 980, 840, 640, 660, 330, 150])
    pitch = pitch * (1 + .06 * unit(band(rng.standard_normal(m), 4, 9)))
    broken = np.interp(t, [0, .3, .4, .6, .85, 1.45], [.1, .15, .45, .1, .5, .7])
    tract = [([0, .2, 1.45], [700, 900, 420], 300, 1.0), ([0, .2, 1.45], [1800, 2000, 1250], 380, .6), ([0], [3100], 550, .3)]
    whine = canine(rng, m, pitch, tract, breath=.4, jitter=.04, shimmer=.2, sub=broken, chaos=broken * .25, open_q=.55)
    place(out, whine * env(m, (0, 0), (.02, 1), (.25, .65), (.38, .25), (.55, .5), (.85, .4), (.98, .15), (1.1, .3), (1.45, 0)), 0)
    m = samples(1.15)
    t = np.arange(m) / SR
    rattle = np.maximum(1 + unit(band(rng.standard_normal(m), 12, 26)) * np.interp(t, [0, 1.15], [.1, .6]), 0)
    air = formants(rng.standard_normal(m), [([0, 1.1], [620, 420], 320, 1), ([0, 1.1], [1500, 1100], 420, .7), ([0], [2600], 700, .3)])
    place(out, band(air, 150) * rattle * env(m, (0, 0), (.16, .55), (.5, .3), (1.15, 0)), 1.36)
    return out


@job
def responder_call(rng):
    """Far off: something metal-throated calls twice and is answered by the rock."""
    n = samples(3)
    out = np.zeros(n)
    for at, length, high in ((.02, .75, 1.0), (.95, 1.0, 1.25)):
        m = samples(length)
        t = np.arange(m) / SR
        pitch = np.interp(t, [0, length * .3, length], [120, 235 * high, 150])
        src = voice(rng, m, pitch, .06, .3, .55)
        x = formants(src, [([0, length / 2, length], [500, 900, 600], 200, 1), ([0, length / 2, length], [1300, 1750, 1200], 260, .7), ([0], [2700], 500, .3)])
        x = np.tanh((x + unit(resonate(rng, x, [233, 391, 677, 1109], [.03, .03, .02, .01])) * .5) * .9)
        place(out, x * env(m, (0, 0), (.12, .8), (length * .6, 1), (length, 0)), at)
        place(out, metal(rng, 1.4, .05), at + length * .62, .35)
    return echo(band(out, 150, 3800), (.18, .4, 2200), (.39, .28, 1400), (.71, .16, 900), (.93, .08, 600))


@job
def scav_hurt(rng):
    n = samples(.48)
    t = np.arange(n) / SR
    src = band(voice(rng, n, np.interp(t, [0, .05, .3, .48], [135, 168, 112, 95]), .035, .22, .12), 150, tilt=3)
    x = formants(src, [([0, .3], [690, 540], 120, 1), ([0, .3], [1150, 1050], 150, .55), ([0], [2450], 220, .22), ([0], [3350], 300, .1)])
    push = noise(rng, n, 600, 3000) * hit(n, .0, .01, .035) * .4
    return x * env(n, (0, 0), (.015, 1), (.14, .7), (.3, .15), (.48, 0)) + push


@job
def scav_death(rng):
    n = samples(1.8)
    t = np.arange(n) / SR
    src = band(voice(rng, n, np.interp(t, [0, .08, .5, 1], [145, 158, 100, 72]), .05, .3, .25), 140, tilt=3)
    x = formants(src, [([0, .4, 1], [640, 520, 430], 130, 1), ([0, .4, 1], [1120, 1000, 900], 160, .5), ([0], [2400], 240, .2)])
    out = x * env(n, (0, 0), (.02, 1), (.18, .6), (.32, .35), (.55, .2), (.75, 0))
    air = formants(rng.standard_normal(n), [([0], [550], 300, 1), ([0], [1250], 400, .7), ([0], [2600], 700, .4)])
    out += air * env(n, (0, 0), (.4, 0), (.65, .22), (1.0, .05), (1.2, 0))
    out += noise(rng, n, 700, 3500) * env(n, (0, 0), (.8, 0), (.95, .2), (1.15, 0)) * .6   # cloth
    place(out, thud(rng, 95, .07), 1.0, 1.8)
    place(out, thud(rng, 120, .04), 1.2, .8)
    return out


# ---- mastering -----------------------------------------------------------------------------------------------------

def k_weight(x):
    """BS.1770 weighting for 44.1 kHz."""
    out = x
    for kind, f0, gain, q in (('shelf', 1681.9745, 3.99984, .7071752), ('high', 38.13547, 0, .5003270)):
        k = np.tan(np.pi * f0 / SR)
        den = 1 + k / q + k * k
        if kind == 'shelf':
            vh = 10 ** (gain / 20)
            vb = vh ** .4996667741545416
            b = [(vh + vb * k / q + k * k) / den, 2 * (k * k - vh) / den, (vh - vb * k / q + k * k) / den]
        else:
            b = [1 / den, -2 / den, 1 / den]
        out = signal.lfilter(b, [1, 2 * (k * k - 1) / den, (1 - k / q + k * k) / den], out)
    return out


def lufs(x):
    y = k_weight(np.concatenate([x, x]))[len(x):]
    return -.691 + 10 * np.log10(np.mean(y * y) + 1e-12)


def master(name, x):
    x = band(x - x.mean(), 28, 17000, 2)
    if name.endswith('_loop'):
        g = 10 ** ((-24 - lufs(x)) / 20)
        ceiling = 10 ** (-3 / 20)
        for _ in range(3):      # a soft ceiling for crackle spikes, then bring the loudness back
            y = x * g
            over = np.abs(y) > ceiling * .6
            y[over] = np.sign(y[over]) * (ceiling * .6 + ceiling * .4 * np.tanh((np.abs(y[over]) - ceiling * .6) / (ceiling * .4)))
            g *= 10 ** ((-24 - lufs(y)) / 20)
        return y
    x = x / np.max(np.abs(x))
    # spiky sounds get more glue than sustained ones, so that a thud and a growl sit at about the same loudness
    for drive in (1.3, 1.8, 2.4, 3.2, 4.2):
        glued = np.tanh(x * drive)
        glued *= 10 ** (-6 / 20) / np.max(np.abs(glued))
        if lufs(glued) > -22:
            break
    x = glued
    a, r = samples(.002), samples(.025)
    x[:a] *= np.linspace(0, 1, a)
    x[-r:] *= np.linspace(1, 0, r) ** 2
    return x / np.max(np.abs(x)) * 10 ** (-6 / 20)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or JOBS:
        rng = np.random.default_rng(zlib.crc32(name.encode()) + 20261122)
        x = master(name, JOBS[name](rng))
        dither = (rng.random(len(x)) - rng.random(len(x))) / 32768
        if not name.endswith('_loop'):
            dither[:2] = dither[-2:] = 0
        wavfile.write(OUT / f'{name}.wav', SR, np.round(np.clip(x + dither, -1, 1) * 32767).astype(np.int16))
        print('%-16s %.2f s' % (name, len(x) / SR), flush=True)


if __name__ == '__main__':
    main()
