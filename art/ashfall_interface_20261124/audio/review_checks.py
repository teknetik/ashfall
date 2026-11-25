#!/usr/bin/env python3
"""Measurements behind the 24 Nov 2026 review fixes, run on the built set in out/.

    uv run --with numpy==2.3.5 --with scipy==1.16.3 python review_checks.py

Prints, per clip: K- and A-weighted loudest 50 ms, share of energy below 150 Hz, spectral centroid, share above 3 kHz,
loudest 10 ms in the 2-5 kHz band, 10-90 % attack of the loudest event; then the nearest neighbours by 1/3-octave
spectral shape, the hum's tonality, and the hover/move/tick margins under the confirmations. Read-only.
"""
import importlib.util
import wave
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ba", HERE / "build_audio.py")
ba = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ba)
SR = ba.SR


def db(v):
    return 20 * np.log10(max(float(v), 1e-12))


def read(name):
    with wave.open(str(HERE / "out" / f"{name}.wav")) as w:
        q = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2)
    return q.astype(float) / 32768


def k_loud(x, win=0.05):
    pad = np.concatenate([x, np.zeros((ba.N(win), 2))])
    k = signal.sosfilt(ba.K_SOS, pad, axis=0)
    ms = (k ** 2).sum(axis=1)
    c = np.convolve(ms, np.ones(ba.N(win)) / ba.N(win), mode="valid")
    return -0.691 + 10 * np.log10(max(c.max(), 1e-20))


def spectrum(m):
    n = len(m)
    nfft = max(n, SR // 2)
    S = np.abs(np.fft.rfft(m * np.hanning(n), nfft)) ** 2
    return np.fft.rfftfreq(nfft, 1 / SR), S


def main():
    names = [e["name"] for e in __import__("json").loads((HERE / "manifest.json").read_text())["clips"]]
    feats = {}
    print(f"{'clip':24s} {'K50':>6s} {'A50':>6s} {'K-A':>5s} {'<150':>6s} {'cent':>6s} {'>3k':>6s} {'2-5k10':>7s} "
          f"{'att ms':>6s} {'pk':>6s}")
    for name in names:
        x = read(name)
        m = x.mean(axis=1)
        f, S = spectrum(m)
        tot = S.sum() + 1e-30

        def band(a, b):
            return 10 * np.log10(S[(f >= a) & (f < b)].sum() / tot + 1e-30)

        cen = (f * S).sum() / tot
        b25 = signal.sosfilt(signal.butter(4, [2000, 5000], "band", fs=SR, output="sos"), m)
        b25_10 = db(np.sqrt(np.convolve(b25 ** 2, np.ones(480) / 480, "valid").max()))
        e = np.sqrt(np.convolve(m ** 2, np.ones(48) / 48, "same"))
        i_max = np.argmax(e)
        i10 = np.argmax(e[:i_max + 1] >= 0.1 * e[i_max])
        i90 = np.argmax(e[:i_max + 1] >= 0.9 * e[i_max])
        K, A = k_loud(x), ba.loudness_max(x)
        print(f"{name:24s} {K:6.1f} {A:6.1f} {K - A:5.1f} {band(20, 150):6.1f} {cen:6.0f} {band(3000, 24000):6.1f} "
              f"{b25_10:7.1f} {(i90 - i10) / SR * 1000:6.2f} {db(np.abs(x).max()):6.1f}")
        edges = 100 * 2 ** (np.arange(0, 21) / 3)
        bands = np.array([S[(f >= edges[i]) & (f < edges[i + 1])].sum() for i in range(len(edges) - 1)])
        feats[name] = 10 * np.log10(bands / bands.sum() + 1e-12)

    print("\nnearest neighbours by 1/3-octave spectral shape (rms dB difference)")
    for a in names:
        d = sorted((np.sqrt(np.mean((feats[a] - feats[b]) ** 2)), b) for b in names if b != a)[:2]
        print(f"  {a:24s}", ", ".join(f"{b} {v:.1f}" for v, b in d))

    x = read("anchor_hum_loop")
    m = x[:, 0]
    S = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    band = (f > 50) & (f < 12000)
    Sm = S[band]
    flat = float(np.exp(np.mean(np.log(Sm + 1e-30))) / np.mean(Sm))
    # strongest narrow lines: bins standing far above their 40 Hz neighbourhood
    med = signal.medfilt(S, 161)
    ratio = 10 * np.log10((S + 1e-30) / (med + 1e-30))
    top = np.argsort(np.where(band, ratio, -1e9))[-6:][::-1]
    print(f"\nhum (left): rms {db(np.sqrt((m ** 2).mean())):.1f} dBFS, spectral flatness 50 Hz-12 kHz {flat:.3f}")
    for i in top:
        fr = f[i]
        erb = 24.7 * (4.37 * fr / 1000 + 1)
        tm = np.abs(f - fr) < 0.3
        nb = (np.abs(f - fr) < erb / 2) & ~tm
        tnr = 10 * np.log10(S[tm].sum() / (S[nb].sum() + 1e-30))
        print(f"  line {fr:8.2f} Hz: {10 * np.log10(S[tm].sum() / S.sum()):6.1f} dB re total, "
              f"tone-to-noise in its ERB {tnr:5.1f} dB")
    for lo, hi in ((150, 400), (400, 700), (700, 2000), (2000, 9000)):
        sel = (f >= lo) & (f < hi)
        print(f"  band {lo}-{hi} Hz: {10 * np.log10(S[sel].sum() / S.sum()):6.1f} dB re total")

    def st(n, win=0.01):
        y = read(n)
        e = (y ** 2).mean(axis=1)
        k = int(win * SR)
        return 10 * np.log10(np.convolve(e, np.ones(k) / k, "valid").max())

    print("\nmargins on the 10 ms max RMS")
    for a, b in (("anchor_hover", "anchor_select"), ("anchor_rotate_tick", "anchor_install"),
                 ("system_move", "system_select"), ("system_slider", "system_select")):
        print(f"  {a} {st(a):.1f} vs {b} {st(b):.1f}: {st(b) - st(a):.1f} dB")


if __name__ == "__main__":
    main()
