"""Per-second RMS (dBFS) of the first N seconds of music files, to choose intro trims (review finding 5).

python3 art/music_mix_20261124/tools/intro_levels.py SECONDS FILE [FILE ...]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 48000
HERE = Path(__file__).resolve().parent.parent
MUSIC = HERE.parents[1] / 'unity/AthenHill/Assets/AthenHill/Audio/Music'


def resolve(arg):
    # A bare title or take name is looked up in final/, takes/ and the game's music folder.
    if '/' in arg:
        return arg
    for d in (HERE / 'final', HERE / 'takes', MUSIC):
        if (d / (arg + '.mp3')).exists():
            return str(d / (arg + '.mp3'))
    raise SystemExit('not found: ' + arg)


secs = int(sys.argv[1])
for f in map(resolve, sys.argv[2:]):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', f, '-t', str(secs), '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-'])
    x = np.frombuffer(raw, dtype='<f4').astype(np.float64)
    vals = [20 * np.log10(max(np.sqrt((x[i:i + RATE] ** 2).mean()), 1e-9)) for i in range(0, len(x) - RATE + 1, RATE)]
    print(Path(f).name[:30].ljust(30), ' '.join(f'{v:4.0f}' for v in vals))
