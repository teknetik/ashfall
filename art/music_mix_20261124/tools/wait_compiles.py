"""Wait until the worktree compiles again (another agent may be mid-edit), checking every 30 s, at most MINUTES.

python3 art/music_mix_20261124/tools/wait_compiles.py [MINUTES]
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
limit = time.monotonic() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 9)
while True:
    r = subprocess.run([sys.executable, 'unity/tools/compile_check.py'], cwd=ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        print('compiles')
        sys.exit(0)
    if time.monotonic() > limit:
        print('still not compiling:\n' + '\n'.join(l for l in r.stdout.splitlines() if 'error' in l)[:1500])
        sys.exit(1)
    time.sleep(30)
