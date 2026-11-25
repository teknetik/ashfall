"""Measure music files without listening: loudness, peaks, spectrum over time, tempo, key, silence, ends, voice cues.

python3 art/music_mix_20261124/tools/measure.py OUT.json FILE [FILE ...]

Needs ffmpeg/ffprobe and numpy. Loudness, LRA and true peak come from ffmpeg's ebur128 filter (ITU-R BS.1770 / EBU R128).
Everything else is computed here with numpy on a 48 kHz stereo decode.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 48000
BANDS = [(20, 60, 'sub'), (60, 250, 'low'), (250, 1000, 'lowmid'), (1000, 4000, 'mid'), (4000, 10000, 'high'), (10000, 20000, 'air')]
NOTES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
# Krumhansl-Kessler key profiles.
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def probe(path):
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
        'format=duration,bit_rate:stream=codec_name,codec_type,sample_rate,channels,bit_rate', '-of', 'json', str(path)])
    data = json.loads(out)
    audio = [s for s in data['streams'] if s.get('codec_type') == 'audio'][0]
    return {'codec': audio.get('codec_name'), 'sample_rate': int(audio.get('sample_rate', 0)), 'channels': audio.get('channels'),
            'stream_bit_rate': int(audio['bit_rate']) if audio.get('bit_rate') else None,
            'container_bit_rate': int(data['format']['bit_rate']) if data['format'].get('bit_rate') else None,
            'duration_s': round(float(data['format']['duration']), 3),
            'has_cover_art': any(s.get('codec_type') == 'video' for s in data['streams'])}


def ebur128(path):
    res = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-filter_complex', 'ebur128=peak=true',
                          '-f', 'null', '-'], capture_output=True, text=True)
    text = res.stderr[res.stderr.rfind('Summary:'):]
    def grab(label):
        m = re.search(label + r'\s*:?\s*(-?[\d.]+|-inf)', text)
        return float(m.group(1)) if m and m.group(1) != '-inf' else None
    return {'integrated_lufs': grab(r'I:'), 'lra_lu': grab(r'LRA:'), 'true_peak_dbtp': grab(r'Peak:')}


def decode(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-'])
    return np.frombuffer(raw, dtype='<f4').reshape(-1, 2).astype(np.float64)


def db(x):
    return float(20 * np.log10(max(float(x), 1e-12)))


def stft_mag(mono, n=4096, hop=2048):
    frames = (len(mono) - n) // hop
    win = np.hanning(n)
    out = np.empty((frames, n // 2 + 1), dtype=np.float32)
    for i in range(frames):
        out[i] = np.abs(np.fft.rfft(mono[i * hop:i * hop + n] * win))
    return out, np.fft.rfftfreq(n, 1 / RATE), hop


def tempo(mono):
    # Onset strength: half-wave rectified log-spectral flux on 512-sample hops, autocorrelated over 40-200 BPM.
    n, hop = 2048, 512
    frames = (len(mono) - n) // hop
    win = np.hanning(n)
    prev = None
    flux = np.zeros(frames)
    for i in range(frames):
        mag = np.log1p(1000 * np.abs(np.fft.rfft(mono[i * hop:i * hop + n] * win))[:400])  # up to ~9 kHz
        if prev is not None:
            flux[i] = np.maximum(mag - prev, 0).sum()
        prev = mag
    flux -= np.convolve(flux, np.ones(32) / 32, mode='same')
    flux = np.maximum(flux, 0)
    fps = RATE / hop
    ac = np.correlate(flux, flux, mode='full')[len(flux) - 1:]
    ac /= ac[0] if ac[0] else 1
    lags = np.arange(len(ac))
    bpm = np.where(lags > 0, 60 * fps / np.maximum(lags, 1), 0)
    mask = (bpm >= 40) & (bpm <= 200)
    if not mask.any():
        return None, 0.0, 0.0
    # Weight toward a 60-120 BPM prior (log-Gaussian around 90) so half/double choices are stable.
    weight = np.exp(-0.5 * (np.log2(np.maximum(bpm, 1) / 90) / 0.9) ** 2)
    score = ac * weight * mask
    best = int(np.argmax(score))
    onset_rate = float((flux > flux.mean() + 2 * flux.std()).sum() / (len(mono) / RATE))
    return round(float(bpm[best]), 1), round(float(ac[best]), 3), round(onset_rate, 2)


def key_estimate(mag, freqs):
    chroma = np.zeros(12)
    valid = (freqs > 55) & (freqs < 5000)
    midi = 69 + 12 * np.log2(freqs[valid] / 440)
    pcs = np.round(midi).astype(int) % 12
    energy = (mag[:, valid] ** 2).sum(axis=0)
    for pc in range(12):
        chroma[pc] = energy[pcs == pc].sum()
    chroma /= chroma.sum() if chroma.sum() else 1
    best = (-2, '')
    for root in range(12):
        for prof, name in ((MAJOR, 'major'), (MINOR, 'minor')):
            r = np.corrcoef(chroma, np.roll(prof, root))[0, 1]
            if r > best[0]:
                best = (r, NOTES[root] + ' ' + name)
    return best[1], round(float(best[0]), 3), [round(float(c), 3) for c in chroma]


def voice_cue(mono):
    # Speech and singing put a 3-7 Hz syllable modulation on the 300-3400 Hz band, and that band stands out from
    # its neighbours. Report both; neither is proof, both are cheap flags to look at more closely.
    n, hop = 1024, 480  # 100 frames per second
    frames = (len(mono) - n) // hop
    win = np.hanning(n)
    freqs = np.fft.rfftfreq(n, 1 / RATE)
    vb = (freqs >= 300) & (freqs <= 3400)
    nb = ((freqs >= 80) & (freqs < 300)) | ((freqs > 3400) & (freqs <= 8000))
    env = np.zeros(frames)
    ratio = np.zeros(frames)
    for i in range(frames):
        p = np.abs(np.fft.rfft(mono[i * hop:i * hop + n] * win)) ** 2
        env[i] = p[vb].sum()
        ratio[i] = 10 * np.log10((p[vb].mean() + 1e-12) / (p[nb].mean() + 1e-12))
    env = np.log1p(env / (env.mean() + 1e-12))
    seg = 400  # 4 s windows
    mods = []
    for s in range(0, len(env) - seg, seg // 2):
        e = env[s:s + seg] - env[s:s + seg].mean()
        spec = np.abs(np.fft.rfft(e * np.hanning(seg))) ** 2
        f = np.fft.rfftfreq(seg, 1 / 100)
        syll = spec[(f >= 3) & (f <= 7)].sum()
        tot = spec[(f >= 0.5) & (f <= 20)].sum() + 1e-12
        mods.append(syll / tot)
    mods = np.array(mods) if mods else np.zeros(1)
    return {'syllable_mod_share_median': round(float(np.median(mods)), 3), 'syllable_mod_share_p95': round(float(np.percentile(mods, 95)), 3),
            'voice_band_vs_neighbours_db_median': round(float(np.median(ratio)), 2), 'voice_band_vs_neighbours_db_p95': round(float(np.percentile(ratio, 95)), 2)}


def ends(samples):
    # RMS in 100 ms blocks; fade-in = time to reach within 10 dB of the track's median block RMS; fade-out likewise from the end.
    blk = RATE // 10
    nb = len(samples) // blk
    r = np.sqrt((samples[:nb * blk] ** 2).mean(axis=1).reshape(nb, blk).mean(axis=1))
    rdb = 20 * np.log10(np.maximum(r, 1e-9))
    med = np.median(rdb)
    above = np.flatnonzero(rdb > med - 10)
    first_sound = np.flatnonzero(rdb > -60)
    silences = []
    quiet = rdb < -50
    start = None
    for i, q in enumerate(np.append(quiet, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if i - start >= 10:
                silences.append([round(start / 10, 1), round(i / 10, 1)])
            start = None
    return {'median_block_rms_dbfs': round(float(med), 2),
            'first_audible_s': round(float(first_sound[0] / 10), 2) if len(first_sound) else None,
            'reaches_body_s': round(float(above[0] / 10), 2) if len(above) else None,
            'leaves_body_s_before_end': round(float((nb - 1 - above[-1]) / 10), 2) if len(above) else None,
            'first_2s_rms_dbfs': round(db(np.sqrt((samples[:2 * RATE] ** 2).mean())), 2),
            'last_2s_rms_dbfs': round(db(np.sqrt((samples[-2 * RATE:] ** 2).mean())), 2),
            'last_100ms_rms_dbfs': round(db(np.sqrt((samples[-RATE // 10:] ** 2).mean())), 2),
            'silences_over_1s_below_-50dbfs': silences,
            'rms_per_10s_dbfs': [round(float(20 * np.log10(max(np.sqrt((samples[i:i + 10 * RATE] ** 2).mean()), 1e-9))), 1)
                                 for i in range(0, len(samples), 10 * RATE)]}


def measure(path):
    path = Path(path)
    s = decode(path)
    mono = s.mean(axis=1)
    mag, freqs, hop = stft_mag(mono)
    power = (mag.astype(np.float64) ** 2)
    total = power.sum()
    bands = {name: round(10 * np.log10(power[:, (freqs >= lo) & (freqs < hi)].sum() / total + 1e-12), 2) for lo, hi, name in BANDS}
    cent = (power * freqs).sum(axis=1) / (power.sum(axis=1) + 1e-12)
    per10 = int(10 * RATE / hop)
    centroid_10s = [round(float(np.median(cent[i:i + per10])), 0) for i in range(0, len(cent), per10)]
    flat = np.exp(np.log(mag[:, 10:1500] + 1e-9).mean(axis=1)) / (mag[:, 10:1500].mean(axis=1) + 1e-9)
    bpm, bpm_strength, onsets = tempo(mono)
    key, key_r, chroma = key_estimate(mag, freqs)
    mid = s.mean(axis=1); side = (s[:, 0] - s[:, 1]) / 2
    result = {'file': path.name, **probe(path), **ebur128(path),
              'sample_peak_dbfs': round(db(np.abs(s).max()), 2),
              'samples_at_or_over_0.999': int((np.abs(s) >= 0.999).sum()),
              'rms_dbfs': round(db(np.sqrt((s ** 2).mean())), 2),
              'crest_db': round(db(np.abs(s).max()) - db(np.sqrt((s ** 2).mean())), 2),
              'band_share_db': bands,
              'spectral_centroid_hz_median': round(float(np.median(cent)), 0),
              'spectral_centroid_hz_per_10s': centroid_10s,
              'spectral_flatness_median': round(float(np.median(flat)), 4),
              'tempo_bpm_estimate': bpm, 'tempo_autocorr_strength': bpm_strength, 'strong_onsets_per_s': onsets,
              'key_estimate': key, 'key_correlation': key_r, 'chroma': chroma,
              'stereo_lr_correlation': round(float(np.corrcoef(s[:, 0], s[:, 1])[0, 1]), 3),
              'side_to_mid_db': round(db(np.sqrt((side ** 2).mean())) - db(np.sqrt((mid ** 2).mean())), 2),
              'dc_offset': [round(float(v), 5) for v in s.mean(axis=0)],
              **ends(s), **voice_cue(mono)}
    return result


def main():
    out = Path(sys.argv[1])
    results = []
    for f in sys.argv[2:]:
        print('measuring', Path(f).name, flush=True)
        results.append(measure(f))
    out.write_text(json.dumps(results, indent=2) + '\n')
    for r in results:
        print(json.dumps({k: r[k] for k in ('file', 'duration_s', 'integrated_lufs', 'lra_lu', 'true_peak_dbtp', 'tempo_bpm_estimate',
                                              'key_estimate', 'spectral_centroid_hz_median', 'band_share_db', 'reaches_body_s',
                                              'leaves_body_s_before_end', 'syllable_mod_share_median', 'voice_band_vs_neighbours_db_median')}))


if __name__ == '__main__':
    main()
