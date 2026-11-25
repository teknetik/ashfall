"""Copy the integration run's check logs, reports and Edit Mode summaries into ../runs (text only).

  python3 copy_runs.py
"""
import shutil
from pathlib import Path

S = Path('/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124')
OUT = Path(__file__).resolve().parent.parent / 'runs'
OUT.mkdir(exist_ok=True)
for name in ('integrate-foundation', 'integrate-hud', 'integrate-inventory', 'integrate-pages', 'integrate-apps',
             'integrate-hudcap', 'integrate-invcap', 'integrate-pagescap', 'integrate-appscap'):
    out = S / 'native' / (name + '.out')
    if out.exists():
        shutil.copy(out, OUT / (name + '.out'))
    rep = S / 'native' / name / 'report.json'
    if rep.exists():
        shutil.copy(rep, OUT / (name + '-report.json'))
for name in ('integrate-prog', 'integrate-all'):
    p = S / 'editmode' / ('editmode-%s.summary' % name)
    if p.exists():
        shutil.copy(p, OUT / ('editmode-%s.summary' % name))
for name in ('build-integrate-final.result', 'build-integrate-final.revision', 'build-integrate-final.dirty'):
    p = S / 'build' / name
    if p.exists():
        shutil.copy(p, OUT / name)
print(sorted(p.name for p in OUT.iterdir()))
