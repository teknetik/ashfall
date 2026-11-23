"""Check the hound voices against the usual features of dog vocalisations.

The target ranges are from general knowledge of canine acoustics, not measured from recordings.
Narrow-band panels show the harmonics, wide-band panels the pulses and formants.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
from make_audio import OUT, SR

# Bark pitch is searched below the first formant (930 Hz), whose octave otherwise wins the autocorrelation.
# name, part, window (s), pitch search (Hz), expected f0, expected spectral centroid
PARTS = [('hound_alert', 'growl', (.3, 1.3), (35, 220), (35, 160), (300, 1400)),
         ('hound_alert', 'bark 1', (1.59, 1.75), (100, 560), (120, 500), (500, 2200)),
         ('hound_alert', 'bark 2', (1.99, 2.18), (100, 560), (100, 500), (500, 2200)),
         ('hound_attack', 'snarl', (.1, .6), (50, 400), (60, 300), (800, 2800)),
         ('hound_hurt', 'yelp', (.02, .13), (400, 2000), (700, 1500), (900, 3000)),
         ('hound_death', 'whine', (.1, .3), (250, 1500), (500, 1100), (700, 2400)),
         ('hound_death', 'exhale', (1.5, 2.1), None, None, (400, 2000))]
lines = ['part                    f0_Hz  harmonicity  centroid_Hz  verdict']
for name, part, (a, b), search, want_f0, want_centre in PARTS:
    x = wavfile.read(OUT / f'{name}.wav')[1][int(a * SR):int(b * SR)] / 32768.
    f, P = signal.welch(x, SR, nperseg=min(4096, len(x)))
    centre = (f * P).sum() / P.sum()
    ok, f0, clarity = want_centre[0] <= centre <= want_centre[1], 0, 0
    if search:
        pitches, clarities = [], []
        size = int(SR * max(3 / search[0], .025))
        for i in range(0, max(len(x) - size, 1), max(size // 2, 1)):
            w = x[i:i + size] - x[i:i + size].mean()
            ac = signal.fftconvolve(w, w[::-1])[len(w) - 1:] / np.arange(len(w), 0, -1)
            lo, hi = int(SR / search[1]), min(int(SR / search[0]), len(w) - 1)
            k = lo + np.argmax(ac[lo:hi])
            pitches.append(SR / k)
            clarities.append(ac[k] / ac[0])
        f0, clarity = np.median(pitches), np.median(clarities)
        ok &= want_f0[0] <= f0 <= want_f0[1]
    lines.append('%-22s %6.0f  %11.2f  %11.0f  %s' % (f'{name[6:]}: {part}', f0, clarity, centre, 'in range' if ok else 'OUT OF RANGE'))

fig, ax = plt.subplots(4, 2, figsize=(18, 17))
for row, name in zip(ax, ('hound_alert', 'hound_attack', 'hound_hurt', 'hound_death')):
    x = wavfile.read(OUT / f'{name}.wav')[1] / 32768.
    for a, size, kind in ((row[0], 2048, 'narrow band'), (row[1], 256, 'wide band')):
        f, t, S = signal.spectrogram(x, SR, nperseg=size, noverlap=size * 7 // 8, nfft=max(size, 2048))
        db = 10 * np.log10(S + 1e-11)
        a.pcolormesh(t, f, db, vmin=db.max() - 60, vmax=db.max(), shading='auto', cmap='magma', rasterized=True)
        a.set_ylim(0, 6000)
        a.set_title(f'{name}, {kind}')
fig.tight_layout()
fig.savefig(D / 'review/hound-spectrograms.png', dpi=80)
(D / 'review/hound-acoustics.txt').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
