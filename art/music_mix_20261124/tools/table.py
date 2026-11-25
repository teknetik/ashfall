"""Side-by-side measurement table (markdown) of the existing and new tracks, from measure/existing.json and measure/final.json.

python3 art/music_mix_20261124/tools/table.py > art/music_mix_20261124/measure/comparison.md
"""
import json
from pathlib import Path

M = Path(__file__).resolve().parent.parent / 'measure'
rows = json.loads((M / 'existing.json').read_text()) + json.loads((M / 'final.json').read_text())


def mmss(s):
    s = round(s)
    return '%d:%02d' % (s // 60, s % 60)


cols = [
    ('Length', lambda r: mmss(r['duration_s'])),
    ('Format', lambda r: '%s %d kHz %s kbps' % (r['codec'], r['sample_rate'] // 1000, round((r['stream_bit_rate'] or r['container_bit_rate']) / 1000))),
    ('Integrated LUFS', lambda r: r['integrated_lufs']),
    ('True peak dBTP', lambda r: r['true_peak_dbtp']),
    ('LRA LU', lambda r: r['lra_lu']),
    ('Samples at 0 dBFS', lambda r: r['samples_at_or_over_0.999']),
    ('Centroid Hz', lambda r: int(r['spectral_centroid_hz_median'])),
    ('Band dB sub/low/lowmid/mid/high/air', lambda r: ' / '.join('%.0f' % v for v in r['band_share_db'].values())),
    ('Tempo est. BPM (strength)', lambda r: '%s (%.2f)' % (r['tempo_bpm_estimate'], r['tempo_autocorr_strength'])),
    ('Key est. (r)', lambda r: '%s (%.2f)' % (r['key_estimate'], r['key_correlation'])),
    ('Stereo L/R corr.', lambda r: r['stereo_lr_correlation']),
    ('Reaches body / leaves body before end (s)', lambda r: '%s / %s' % (r['reaches_body_s'], r['leaves_body_s_before_end'])),
    ('First / last 2 s RMS dBFS', lambda r: '%s / %s' % (r['first_2s_rms_dbfs'], r['last_2s_rms_dbfs'])),
    ('Silences > 1 s under -50 dBFS', lambda r: ', '.join('%s-%s' % tuple(x) for x in r['silences_over_1s_below_-50dbfs']) or 'none'),
    ('Voice cue: 3-7 Hz modulation share (median)', lambda r: r['syllable_mod_share_median']),
    ('Voice cue: 300-3400 Hz vs neighbours dB (median / p95)', lambda r: '%s / %s' % (r['voice_band_vs_neighbours_db_median'], r['voice_band_vs_neighbours_db_p95'])),
]
names = [r['file'].replace('.mp3', '') for r in rows]
print('| | ' + ' | '.join(names) + ' |')
print('|---|' + '---|' * len(names))
for label, f in cols:
    print('| ' + label + ' | ' + ' | '.join(str(f(r)) for r in rows) + ' |')
print()
print('RMS per 10 s (dBFS):')
print()
for r, n in zip(rows, names):
    print('- %s: %s' % (n, ' '.join('%.0f' % v for v in r['rms_per_10s_dbfs'])))
