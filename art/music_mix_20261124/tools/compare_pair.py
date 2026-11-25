"""Are two audio files the same recording? Normalised cross-correlation of decoded mono at 8 kHz over +-2 s lags.

python3 art/music_mix_20261124/tools/compare_pair.py A B
"""
import subprocess
import sys

import numpy as np


def mono(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-map', '0:a:0', '-f', 'f32le', '-ar', '8000', '-ac', '1', '-'])
    x = np.frombuffer(raw, dtype='<f4').astype(np.float64)
    return x - x.mean()


a, b = mono(sys.argv[1]), mono(sys.argv[2])
n = min(len(a), len(b))
a, b = a[:n], b[:n]
size = 1 << int(np.ceil(np.log2(2 * n)))
xc = np.fft.irfft(np.fft.rfft(a, size) * np.conj(np.fft.rfft(b, size)), size)
xc = np.concatenate((xc[-16000:], xc[:16001]))
norm = np.sqrt((a ** 2).sum() * (b ** 2).sum())
best = int(np.argmax(np.abs(xc)))
print({'samples': n, 'best_lag_s': (best - 16000) / 8000, 'normalised_xcorr': round(float(xc[best] / norm), 4),
       'rms_ratio_db': round(float(10 * np.log10((a ** 2).mean() / (b ** 2).mean())), 2)})
