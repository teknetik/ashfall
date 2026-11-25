"""Copies the twenty frames this record keeps from a capture_hud_native.py output folder, as JPEG 90, with each frame's
hud.ocular row from report.json in captures/manifest.json.

  uv run --with pillow python copy_captures.py RUN_DIR
"""
import json
import sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
KEEP = ['1300-01-explore-third-full', '1300-02-explore-third-adaptive', '1300-03-explore-first-full', '1300-04-navigate-adaptive',
        '1300-23-edge-pinned', '1300-05-scan-merchant', '1300-07-pistol-first', '1300-08-rifle-third', '1300-10-low-vitality',
        '1300-12-food-water-empty', '1300-14-device-first', '1300-16-droid-no-sensor', '1300-17-burn-zone', '1300-19-larger-text',
        '1300-22-larger-text-720', '2030-01-explore-third-full', '2030-02-explore-third-adaptive', '2030-14-device-first',
        '1300-30-droid-threat-analysis', '1300-31-salvage-tactical']

run = Path(sys.argv[1])
out = HERE / 'captures'
out.mkdir(exist_ok=True)
report = json.loads((run / 'report.json').read_text())
rows = {}
for m in report.get('manifest', []):
    s = json.dumps(m)
    for k in KEEP:
        if k in s:
            rows[k] = m
for k in KEEP:
    src = run / ('run-tactical' if k.startswith('1300-3') else 'run') / (k + '.png')
    if not src.exists():
        print('missing', src)
        continue
    Image.open(src).convert('RGB').save(out / (k + '.jpg'), quality=90)
(out / 'manifest.json').write_text(json.dumps({k: rows.get(k) for k in KEEP}, indent=1))
print('copied', len(list(out.glob('*.jpg'))))
