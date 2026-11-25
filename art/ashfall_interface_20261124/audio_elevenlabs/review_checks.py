"""Read-only measurements behind the 24 Nov review fixes, run on out/ (and variants/ with --variants).

    uv run --no-project --with numpy --with scipy python review_checks.py [--variants]

Prints, per clip: A-weighted loudness against the synthesised target, peaks, length against the synthesised slot,
time spent under -50 dB re peak at the end, side against mid, correlation at the Anchor's 0.22 ms lag, the range
of L-R over 50 ms blocks, blocks where the channels cancel, centroid, share above 3 kHz, the loudest 10 ms in
2-5 kHz, energy below 40 Hz, the 10th-percentile 20 ms RMS under the maximum (flatness of the envelope), the
attack of the loudest event, and the strongest narrow line. The hum also gets its seam and steadiness numbers.
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import master as M  # noqa: E402

SR = M.SR
HERE = M.HERE


def read(p):
    with wave.open(str(p), 'rb') as w:
        assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (48000, 2, 2), p
        return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, 2).astype(float) / 32768


def rms_series(v, win):
    k = max(int(win * SR), 1)
    return np.sqrt(np.convolve(v ** 2, np.ones(k) / k, mode='same'))


def check(p, targets, slots):
    name = p.stem if p.parent.name == 'out' else p.stem.rsplit('_', 1)[0]
    x = read(p)
    n = len(x)
    m = x.mean(axis=1)
    r = {'file': str(p.relative_to(HERE)), 'seconds': round(n / SR, 3)}
    r['A'] = round(M.loudness_max(x), 1)
    r['A_minus_target'] = round(r['A'] - targets[name], 1)
    r['peak'] = round(M.db(np.abs(x).max()), 1)
    r['true_peak'] = round(M.db(M.true_peak(x)), 1)
    r['len_vs_slot_pct'] = round(100 * (n / SR / slots[name] - 1))
    st = M.stereo_stats(x)
    r.update({k: st[k] for k in ('side_minus_mid_db', 'corr_at_itd_lag', 'lr_db_range_50ms_blocks', 'cancelling_blocks_s')})
    f, pw = signal.welch(m, SR, nperseg=min(4096, n))
    r['centroid'] = round(float((f * pw).sum() / pw.sum()))
    r['share_above_3k'] = round(float(pw[f > 3000].sum() / pw.sum()), 3)
    r['band_2_5k_max10'] = round(M.band_max10(x, 2000, 5000), 1)
    r['below_40hz_db'] = round(M.sub_bass_db(x), 1)
    lines = M.spectral_lines(m, 150, 16000, 0.0, nper=8192 if n > 8192 else 2048)[:1]
    r['strongest_line'] = lines[0] if lines else None
    if name == 'anchor_hum_loop' or p.stem.startswith('anchor_hum_loop'):
        steps = np.abs(np.diff(x, axis=0)).max(axis=1)
        r100 = rms_series(m, 0.1)[int(0.05 * SR):-int(0.05 * SR)]
        r['seam'] = {'jump': round(float(np.abs(x[0] - x[-1]).max()), 5),
                     'typical_step_p99_5': round(float(np.percentile(steps, 99.5)), 5),
                     'level_diff_5ms_db': round(M.db(M.rms(x[-240:])) - M.db(M.rms(x[:240])), 2),
                     'rms100_range_db': round(M.db(r100.max()) - M.db(r100.min()), 2)}
        f2, p2 = signal.welch(m, SR, nperseg=8192)
        sel = (f2 > 60) & (f2 < 16000)
        r['flatness'] = round(float(np.exp(np.mean(np.log(p2[sel]))) / np.mean(p2[sel])), 3)
        r['bands_db'] = {f'{a}-{b}': round(10 * np.log10(p2[(f2 >= a) & (f2 < b)].sum() / p2.sum()), 1)
                         for a, b in ((60, 150), (150, 400), (400, 1000), (1000, 3000), (3000, 6000), (6000, 24000))}
        return r
    e = M.envelope(x)
    above = np.flatnonzero(e > e.max() * 10 ** (-50 / 20))
    r['tail_under_m50_ms'] = round(1000 * (n - 1 - above[-1]) / SR, 1)
    a60 = np.flatnonzero(np.abs(x).max(axis=1) > 10 ** (-60 / 20))
    r['tail_under_m60dbfs_ms'] = round(1000 * (n - 1 - a60[-1]) / SR, 1)
    r20 = rms_series(m, 0.02)
    body = r20[int(0.01 * SR):-int(0.03 * SR)] if n > int(0.1 * SR) else r20
    r['floor_p10_db_re_max'] = round(M.db(np.percentile(body, 10)) - M.db(r20.max()), 1)
    r['time_to_loudest_10ms'] = round(int(np.argmax(rms_series(m, 0.01))) / SR, 3)
    e1 = rms_series(np.abs(x).max(axis=1), 0.001)
    i = int(np.argmax(e1))
    j = i
    while j > 0 and e1[j] > 0.1 * e1[i]:
        j -= 1
    k = j
    while k < i and e1[k] < 0.9 * e1[i]:
        k += 1
    r['attack_ms'] = round(1000 * (k - j) / SR, 2)
    r['first_last_samples_zero'] = bool(np.abs(x[0]).max() == 0 and np.abs(x[-1]).max() < 2 / 32768)
    return r


def main():
    targets = {k: v[1] for k, v in M.SET.items()}
    slots = {k: v[0] for k, v in M.SET.items()}
    st, ss = M.synth_info()
    targets.update(st)
    slots.update(ss)
    files = sorted((HERE / 'out').glob('*.wav'))
    if '--variants' in sys.argv:
        files += sorted((HERE / 'variants').glob('*.wav'))
    res = [check(p, targets, slots) for p in files]
    for r in res:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
