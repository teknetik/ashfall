"""Put back a committed evidence file that a re-run verify overwrote (keeps old evidence intact; read-only git use).

python3 art/music_mix_20261124/tools/restore_evidence.py REPO_RELATIVE_PATH
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
rel = sys.argv[1]
data = subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + rel])
(ROOT / rel).write_bytes(data)
print('restored', rel, len(data), 'bytes')
