#!/usr/bin/env python3
"""Measures the interface clips the game ships today, so the new set can match their conventions.

Read-only. Prints a table and writes existing_clips.json beside this script.

    uv run --with numpy python measure_existing.py
"""
import json
import struct
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parents[2] / "unity/AthenHill/Assets/AthenHill/Audio"

# Everything in Audio/UI, plus the ElevenLabs clips CityAudio plays as interface cues.
CLIPS = sorted((AUDIO / "UI").glob("*.wav")) + [
    AUDIO / "ElevenLabs" / n
    for n in ("terminal-click.wav", "trade-confirm.wav", "access-denied.wav", "lattice-open.wav", "lattice-link.wav")
]


def db(x):
    return 20 * np.log10(max(float(x), 1e-12))


def read(path):
    with wave.open(str(path), "rb") as w:
        ch, width, rate, frames = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(frames)
    if width == 2:
        x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
    elif width == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        x = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int8).astype(np.int32) << 16)) / 8388608.0
    elif width == 4:
        x = np.frombuffer(raw, "<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError(f"unsupported sample width {width}")
    return x.reshape(-1, ch), rate, width


def importer(path):
    """The Unity import settings that matter for level and channels."""
    meta = Path(str(path) + ".meta")
    out = {}
    if meta.exists():
        for line in meta.read_text().splitlines():
            key = line.strip().split(":")[0]
            if key in ("forceToMono", "normalize", "loadType", "compressionFormat", "preloadAudioData", "3D"):
                out[key] = line.split(":", 1)[1].strip()
    return out


def main():
    rows = []
    for path in CLIPS:
        if not path.exists():
            print(f"missing: {path}", file=sys.stderr)
            continue
        x, rate, width = read(path)
        peak = np.max(np.abs(x))
        rms = np.sqrt(np.mean(x ** 2))
        n = len(x)
        edge = max(1, int(rate * 0.001))
        rows.append({
            "file": str(path.relative_to(AUDIO)),
            "rate": rate,
            "channels": x.shape[1],
            "bits": width * 8,
            "seconds": round(n / rate, 4),
            "peak_dbfs": round(db(peak), 2),
            "rms_dbfs": round(db(rms), 2),
            "crest_db": round(db(peak) - db(rms), 2),
            "dc": round(float(np.mean(x)), 6),
            "first_ms_peak_dbfs": round(db(np.max(np.abs(x[:edge]))), 1),
            "last_ms_peak_dbfs": round(db(np.max(np.abs(x[-edge:]))), 1),
            "import": importer(path),
        })
    head = f"{'file':38} {'rate':>6} {'ch':>2} {'bit':>3} {'sec':>7} {'peak':>7} {'rms':>7} {'dc':>9} {'end':>7}  import"
    print(head)
    for r in rows:
        imp = r["import"]
        note = f"mono={imp.get('forceToMono', '?')} normalize={imp.get('normalize', '?')} load={imp.get('loadType', '?')} fmt={imp.get('compressionFormat', '?')}"
        print(f"{r['file']:38} {r['rate']:>6} {r['channels']:>2} {r['bits']:>3} {r['seconds']:>7.3f} {r['peak_dbfs']:>7.1f} "
              f"{r['rms_dbfs']:>7.1f} {r['dc']:>9.5f} {r['last_ms_peak_dbfs']:>7.1f}  {note}")
    (HERE / "existing_clips.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
