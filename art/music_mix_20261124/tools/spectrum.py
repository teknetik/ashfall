"""Brightness of music files, for the review round of 24 Nov 2026 (finding 4: the new tracks measured much duller).

python3 art/music_mix_20261124/tools/spectrum.py OUT.json FILE [FILE ...]

Per file (48 kHz mono decode, 4096-point Hann STFT, hop 2048, frames under -60 dBFS RMS skipped):
  * 95 % and 85 % spectral rolloff of the long-term power spectrum,
  * band shares of total power: 1-2, 2-4, 4-8, 8-16 kHz (dB),
  * long-term average spectrum in 1/3-octave bands from 100 Hz to 16 kHz, each relative to the 500 Hz-1 kHz level, so
    a band-limited source shows as a cliff rather than a slope.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 48000


def decode(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-'])
    return np.frombuffer(raw, dtype='<f4').astype(np.float64)


def analyse(path):
    x = decode(path)
    n, hop = 4096, 2048
    win = np.hanning(n)
    frames = (len(x) - n) // hop
    freqs = np.fft.rfftfreq(n, 1 / RATE)
    acc = np.zeros(len(freqs))
    used = 0
    for i in range(frames):
        seg = x[i * hop:i * hop + n]
        if np.sqrt((seg ** 2).mean()) < 1e-3:   # -60 dBFS
            continue
        acc += np.abs(np.fft.rfft(seg * win)) ** 2
        used += 1
    p = acc / max(used, 1)
    total = p.sum()
    cum = np.cumsum(p) / total

    def band(lo, hi):
        return round(float(10 * np.log10(p[(freqs >= lo) & (freqs < hi)].sum() / total + 1e-15)), 2)

    ref = p[(freqs >= 500) & (freqs < 1000)].mean()
    third = {}
    f = 100.0
    while f <= 16000:
        lo, hi = f / 2 ** (1 / 6), f * 2 ** (1 / 6)
        sel = (freqs >= lo) & (freqs < hi)
        if sel.any():
            third[str(int(round(f)))] = round(float(10 * np.log10(p[sel].mean() / ref + 1e-15)), 1)
        f *= 2 ** (1 / 3)
    return {'file': Path(path).name,
            'rolloff95_hz': round(float(freqs[np.searchsorted(cum, .95)]), 0),
            'rolloff85_hz': round(float(freqs[np.searchsorted(cum, .85)]), 0),
            'share_db': {'1-2k': band(1000, 2000), '2-4k': band(2000, 4000), '4-8k': band(4000, 8000), '8-16k': band(8000, 16000)},
            'third_octave_rel_500_1k_db': third}


def main():
    out = Path(sys.argv[1])
    res = [analyse(f) for f in sys.argv[2:]]
    out.write_text(json.dumps(res, indent=2) + '\n')
    for r in res:
        t = r['third_octave_rel_500_1k_db']
        print(f"{r['file'][:28]:28s} r95 {r['rolloff95_hz']:6.0f} r85 {r['rolloff85_hz']:6.0f} {r['share_db']} "
              f"| 2k {t.get('2000')} 4k {t.get('3969', t.get('4000'))} 8k {t.get('7937', t.get('8000'))} 12.6k {t.get('12699')} 16k {t.get('16000')}")


if __name__ == '__main__':
    main()
