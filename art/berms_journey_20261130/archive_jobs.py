"""Retain completed Editor attempts and hashes, including deferred and failed jobs."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]
STATE = Path.home() / '.local/state/ward-programme/berms-journey-20261130'
OUT = ROOT / 'unity/evidence/berms_journey/20261130/editor-jobs'
OUT.mkdir(parents=True, exist_ok=True)
names = ('tests.xml', 'Editor.log', 'compile.log', 'editor-exit', 'wrapper-exit',
         'memory-profile.json', 'retired-stale-unity-segments.json',
         'build-resources.jsonl', 'memory-pressure-stop.json')
for source in sorted(STATE.glob('journey-*')):
    if not source.is_dir():
        continue
    destination = OUT / source.name
    destination.mkdir(exist_ok=True)
    for name in names:
        path = source / name
        if path.is_file():
            target = destination / name
            if target.exists():
                assert target.read_bytes() == path.read_bytes(), str(path)
            else:
                shutil.copy2(path, target)

records = []
for folder in sorted(OUT.glob('journey-*')):
    files = [dict(name=p.name, bytes=p.stat().st_size,
                  sha256=hashlib.file_digest(p.open('rb'), 'sha256').hexdigest())
             for p in sorted(folder.iterdir()) if p.is_file()]
    records.append(dict(job=folder.name, files=files))
(OUT / 'index.json').write_text(json.dumps(records, indent=2) + '\n')
print(json.dumps(dict(attempts=len(records), index=str(OUT / 'index.json'))))
