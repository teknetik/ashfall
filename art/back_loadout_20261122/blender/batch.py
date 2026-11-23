"""Run several of this folder's Blender scripts in ONE Blender process (one wait for the shared slot).
Usage: blender.sh batch.py -- "fit_pack.py field_backpack" "look.py field_backpack armour=none" ..."""
import sys, runpy, shlex, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent
jobs = sys.argv[sys.argv.index('--') + 1:]
bad = 0
for j in jobs:
    a = shlex.split(j); print('BLOAD BATCH >>>', j, flush=True)
    sys.argv = [str(HERE / a[0]), '--'] + a[1:]
    try: runpy.run_path(str(HERE / a[0]), run_name='__main__')
    except SystemExit as e:
        if e.code not in (0, None): bad += 1; print('BLOAD BATCH exit', e.code, j, flush=True)
    except Exception: bad += 1; traceback.print_exc(); print('BLOAD BATCH FAILED', j, flush=True)
sys.exit(1 if bad else 0)
