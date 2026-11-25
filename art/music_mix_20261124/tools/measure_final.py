"""Run measure.py over the three masters in final/ -> measure/final.json (avoids long command lines with spaces)."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLES = ['Lamps of the Water Court', 'Cairns of the Outer Berms', 'Quiet of the Old Machines']
files = [str(HERE.parent / 'final' / (t + '.mp3')) for t in TITLES]
subprocess.run([sys.executable, str(HERE / 'measure.py'), str(HERE.parent / 'measure' / 'final.json'), *files], check=True)
