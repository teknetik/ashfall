"""Freeze all dirty/untracked Unity inputs, including inherited Berms work, before a candidate build."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parents[2]
STATE=Path.home()/'.local/state/ward-programme/pip-companion-20261130'
scopes=['unity/AthenHill/Assets','unity/AthenHill/ProjectSettings','unity/AthenHill/Packages']
raw=subprocess.check_output(['git','ls-files','-m','-o','--exclude-standard','-z','--',*scopes],cwd=ROOT)
paths=sorted(set(p.decode() for p in raw.split(b'\0') if p))
records=[]
for relative in paths:
    path=ROOT/relative
    if path.is_file():
        records.append(dict(path=relative,bytes=path.stat().st_size,sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()))
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
record=dict(utc=stamp,head=head,branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
    note='Current dirty checkout, including inherited Berms work. No commit or reset performed.',inputs=records)
record['revision']=hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()[:16]
path=ROOT/'art/pip_companion_20261130'/('source-'+stamp+'.json');path.write_text(json.dumps(record,indent=2)+'\n')
archive=STATE/'recovery'/('source-'+stamp+'.tar.gz');archive.parent.mkdir(parents=True,exist_ok=True)
with tarfile.open(archive,'w:gz') as tar:
    for row in records:tar.add(ROOT/row['path'],arcname=row['path'],recursive=False)
    tar.add(path,arcname='source-manifest.json')
with tarfile.open(archive) as tar:
    for row in records:
        assert hashlib.sha256(tar.extractfile(row['path']).read()).hexdigest()==row['sha256']
print(json.dumps(dict(manifest=str(path),revision=record['revision'],inputs=len(records),verifiedArchive=str(archive))))
