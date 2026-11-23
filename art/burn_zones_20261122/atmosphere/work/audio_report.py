"""Listen by analysis: spectrogram sheet, levels, seam, tonality and how alike any two sounds are."""
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import sys
D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
from make_audio import OUT, SR, JOBS, lufs

fig, ax = plt.subplots(7, 4, figsize=(22, 21))
bands, lines = {}, ['name seconds peak_dBFS LUFS flatness tonal_share first last seam(x median step)']
for a, name in zip(ax.flat, JOBS):
    sr, x = wavfile.read(OUT / f'{name}.wav')
    assert sr == SR and x.ndim == 1, name
    x = x / 32768.
    f, t, S = signal.spectrogram(x, SR, nperseg=1024, noverlap=820)
    db = 10 * np.log10(S + 1e-10)
    a.pcolormesh(t, f, db, vmin=db.max() - 75, vmax=db.max(), shading='auto', cmap='magma', rasterized=True)
    a.set_yscale('symlog', linthresh=200)
    a.set_ylim(40, 18000)
    f2, P = signal.welch(x, SR, nperseg=min(8192, len(x)))
    flat = np.exp(np.mean(np.log(P[1:] + 1e-14))) / np.mean(P[1:])
    i = np.argmax(P)
    tonal = P[max(i - 2, 0):i + 3].sum() / P.sum() if f2[i] > 250 else 0
    seam = abs(x[0] - x[-1]) / (np.median(abs(np.diff(x))) + 1e-9)
    a.set_title('%s  %.2f s  pk %.1f  %.1f LUFS' % (name, len(x) / SR, 20 * np.log10(abs(x).max()), lufs(x)), fontsize=11)
    lines.append('%-16s %5.2f %6.1f %6.1f %7.4f %5.2f %8.4f %8.4f %6.2f %s' % (
        name, len(x) / SR, 20 * np.log10(abs(x).max()), lufs(x), flat, tonal, x[0], x[-1], seam,
        'BEEP?' if tonal > .35 else ''))
    edges = np.geomspace(40, 18000, 25)
    e = np.array([S[(f >= lo) & (f < max(hi, lo + 44))].sum(0).mean() for lo, hi in zip(edges[:-1], edges[1:])]) + 1e-12
    env = np.array([np.sqrt(np.mean(c * c)) for c in np.array_split(x, 24)]) + 1e-9
    v = [np.log10(e), np.log10(env)]
    bands[name] = np.concatenate([(q - q.mean()) / (q.std() + 1e-9) for q in v])
for a in ax.flat[len(JOBS):]:
    a.axis('off')
fig.tight_layout()
fig.savefig(D / 'review/spectrograms.png', dpi=80)
pairs = sorted(((np.corrcoef(bands[a], bands[b])[0, 1], a, b) for i, a in enumerate(bands) for b in list(bands)[i + 1:]), reverse=True)[:6]
lines += ['most alike (band and envelope correlation, 1 = same)'] + ['  %.2f %s / %s' % p for p in pairs]
(D / 'review/audio-levels.txt').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
