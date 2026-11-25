"""Master the chosen ElevenLabs takes into game MP3s that sit level with the existing playlist.

python3 art/music_mix_20261124/tools/master.py

Per take: decode to 48 kHz float, remove DC, trim dead air (keep 0.25 s before the first sound and 0.5 s after the last),
raised-cosine fade-in 1.5 s and fade-out 3.0 s, then gain + look-ahead limiter (ffmpeg alimiter, -1.6 dBFS sample
ceiling, latency compensated) and an MP3 encode (libmp3lame, 48 kHz stereo, 192 kbps CBR, the bitrate of the two 8 Sep
tracks and the sample rate of Oasis of Ruins). The gain is iterated on the decoded MP3 until:

  * integrated loudness = -14.5 LUFS (Oasis of Ruins) within 0.15 LU, and
  * true peak <= -1.0 dBTP (the two Dust tracks sit at -1.3; Oasis' +0.1 is an over, not a ceiling to copy).

Review round, 24 Nov 2026 (v2 masters, README "Review round"):
  * an intro skip per track after the dead-air trim (Cairns 5 s, Quiet 10 s), so a session that opens on one of them
    does not sit near silence for 20-30 s; trimmed starts get a 2.5 s fade-in instead of 1.5 s;
  * a gentle tilt EQ before the gain stage, because all three takes measured far duller and more low-heavy than the
    supplied tracks: high shelf +3.5 dB at 3 kHz on all three (slope 0.5), low shelf -3 dB at 250 Hz on Lamps and
    Cairns (the two with 10+ dB more 100-400 Hz energy than Oasis relative to their 500 Hz-1 kHz level).
  ``--v1`` rebuilds the first (installed until the review) masters: no skip, no EQ.

The music .meta files have normalize: 1, but Unity applies Normalize only together with Force To Mono (off here), so the
file loudness is what the player hears. (A first version of this script assumed peak normalisation; Unity's manual says
otherwise, and it was changed before any file was installed.)
"""
import json
import re
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
TAKES = HERE / 'takes'
WORK = HERE / 'measure' / 'master_work'
FINAL = HERE / 'final'
RATE = 48000
TARGET_LUFS = -14.5   # Oasis of Ruins, the default track (measure/existing.json); Dust of Alshain is -15.0
TP_CEILING = -1.0
LIMIT_DBFS = -1.6
import sys

V1 = '--v1' in sys.argv
TILT = 'lowshelf=f=250:g=-3:t=s:w=0.5,highshelf=f=3000:g=3.5:t=s:w=0.5'
AIR = 'highshelf=f=3000:g=3.5:t=s:w=0.5'
# (take, title, intro skip s after the dead-air trim, EQ filter chain or '')
PICKS = [
    ('a2', 'Lamps of the Water Court', 0.0, TILT),
    ('b1', 'Cairns of the Outer Berms', 5.0, TILT),
    ('c1', 'Quiet of the Old Machines', 10.0, AIR),
]
if V1:
    PICKS = [(take, title, 0.0, '') for take, title, _, _ in PICKS]


def decode(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-'])
    return np.frombuffer(raw, dtype='<f4').reshape(-1, 2).astype(np.float64)


def loudness(path):
    res = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-filter_complex', 'ebur128=peak=true+sample',
                         '-f', 'null', '-'], capture_output=True, text=True)
    text = res.stderr[res.stderr.rfind('Summary:'):]
    def grab(pattern):
        m = re.search(pattern, text, re.S)
        return float(m.group(1))
    return {'integrated_lufs': grab(r'I:\s*(-?[\d.]+) LUFS'), 'lra_lu': grab(r'LRA:\s*(-?[\d.]+) LU'),
            'true_peak_dbtp': grab(r'True peak:\s*Peak:\s*(-?[\d.]+)'), 'sample_peak_dbfs': grab(r'Sample peak:\s*Peak:\s*(-?[\d.]+)')}


def prepare(take, skip_s=0.0):
    s = decode(TAKES / (take + '.mp3'))
    s -= s.mean(axis=0)
    blk = RATE // 20
    nb = len(s) // blk
    rms = np.sqrt((s[:nb * blk] ** 2).mean(axis=1).reshape(nb, blk).mean(axis=1))
    loud = np.flatnonzero(20 * np.log10(np.maximum(rms, 1e-9)) > -60)
    start = max(0, loud[0] * blk - int(.25 * RATE))
    if skip_s > 0:
        start = loud[0] * blk + int(skip_s * RATE)
    end = min(len(s), (loud[-1] + 1) * blk + int(.5 * RATE))
    s = s[start:end].copy()
    for seconds, head in ((2.5 if skip_s > 0 else 1.5, True), (3.0, False)):
        n = int(seconds * RATE)
        ramp = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n)))[:, None]
        if head:
            s[:n] *= ramp
        else:
            s[-n:] *= ramp[::-1]
    out = WORK / (take + '-prepared.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', str(out)],
                   input=s.astype('<f4').tobytes(), check=True)
    return out, {'trim_start_s': round(start / RATE, 3), 'trim_end_s': round(end / RATE, 3), 'length_s': round(len(s) / RATE, 3)}


def render(prepared, gain_db, title, out, eq=''):
    limit = 10 ** (LIMIT_DBFS / 20)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(prepared),
                    '-af', (eq + ',' if eq else '') + f'volume={gain_db:.3f}dB,alimiter=limit={limit:.5f}:attack=5:release=120:level=disabled:latency=1',
                    '-ar', str(RATE), '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '192k',
                    '-id3v2_version', '3', '-metadata', f'title={title}', '-metadata', 'comment=Instrumental. Generated with ElevenLabs Music (music_v2_5), mastered 24 Nov 2026' + ('.' if V1 else ' (v2).'),
                    str(out)], check=True)
    return loudness(out)


def render_limiter_report(prepared, gain_db, eq=''):
    # How hard the limiter works: peak overshoot above its ceiling before limiting, and the share of 10 ms blocks over it.
    if eq:
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(prepared), '-af', eq, '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-'])
        s = np.frombuffer(raw, dtype='<f4').reshape(-1, 2).astype(np.float64) * 10 ** (gain_db / 20)
    else:
        s = decode(prepared) * 10 ** (gain_db / 20)
    blk = RATE // 100
    nb = len(s) // blk
    peaks = np.abs(s[:nb * blk]).max(axis=1).reshape(nb, blk).max(axis=1)
    limit = 10 ** (LIMIT_DBFS / 20)
    return {'max_overshoot_db': round(max(0.0, 20 * np.log10(peaks.max() / limit)), 2),
            'blocks_over_ceiling_pct': round(100 * float((peaks > limit).mean()), 3)}


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    FINAL.mkdir(parents=True, exist_ok=True)
    report = []
    for take, title, skip_s, eq in PICKS:
        prepared, trim = prepare(take, skip_s)
        trim.update({'intro_skip_s': skip_s, 'eq': eq})
        before = loudness(prepared)
        gain = TARGET_LUFS - before['integrated_lufs']
        out = FINAL / (title + '.mp3')
        history = []
        for _ in range(10):
            m = render(prepared, gain, title, out, eq)
            history.append({'gain_db': round(gain, 3), **m})
            print(take, history[-1], flush=True)
            if abs(m['integrated_lufs'] - TARGET_LUFS) <= .15 and m['true_peak_dbtp'] <= TP_CEILING:
                break
            if m['true_peak_dbtp'] > TP_CEILING:
                gain -= 0.2
            else:
                gain += (TARGET_LUFS - m['integrated_lufs']) * 0.9
        else:
            raise SystemExit(f'{take}: did not converge')
        limited = render_limiter_report(prepared, gain, eq)
        history[-1]['limiter_gain_reduction_db_max'] = limited
        report.append({'take': take, 'title': title, 'file': out.name, 'prepared': trim, 'prepared_loudness': before,
                       'iterations': history, 'final': history[-1]})
    (HERE / 'measure' / ('master_report-v1.json' if V1 else 'master_report.json')).write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
