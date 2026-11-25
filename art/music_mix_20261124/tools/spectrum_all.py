"""Run spectrum.py over the six playlist tracks (installed copies) and the raw takes.

python3 art/music_mix_20261124/tools/spectrum_all.py LABEL      -> measure/spectrum-LABEL.json
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MUSIC = ROOT / 'unity/AthenHill/Assets/AthenHill/Audio/Music'
TITLES = ['Oasis of Ruins', 'Dust of the Giants', 'Dust of Alshain',
          'Lamps of the Water Court', 'Cairns of the Outer Berms', 'Quiet of the Old Machines']
label = sys.argv[1] if len(sys.argv) > 1 else 'now'
files = [str(MUSIC / (t + '.mp3')) for t in TITLES]
if '--final' in sys.argv:
    files += [str(HERE.parent / 'final' / (t + '.mp3')) for t in TITLES[3:]]
if '--takes' in sys.argv:
    files += [str(HERE.parent / 'takes' / (t + '.mp3')) for t in ('a2', 'b1', 'c1')]
subprocess.run([sys.executable, str(HERE / 'spectrum.py'), str(HERE.parent / 'measure' / f'spectrum-{label}.json'), *files], check=True)
