"""Fresh verified COW package recovery; never replaces the normal player or touches live saves."""
from pathlib import Path
import json,hashlib,subprocess,stat,os,datetime
REPO=Path(__file__).resolve().parents[3]
ROOT=REPO/'art/karaveen_road_hauler_20261129'
SOURCE=REPO/'unity/AthenHill/Builds/batch-final-20261127'
DEST=Path.home()/'.local/state/ward-programme/road-hauler-20261129/installed-ground-r5-before-hauler'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for data in iter(lambda:f.read(4*1024*1024),b''):h.update(data)
    return h.hexdigest()
identity=json.loads((SOURCE/'BUILD-IDENTITY.json').read_text())
assert identity['label']=='ground-r5'
assert digest(SOURCE/'AthenHill_Data/Managed/AthenHill.Runtime.dll')==identity['runtimeSHA256']
if not DEST.exists():
    DEST.mkdir(parents=True)
    subprocess.run(['cp','-a','--reflink=auto',str(SOURCE)+'/.',str(DEST)+'/'],check=True)
rows=[]
for p in sorted(SOURCE.rglob('*')):
    rel=p.relative_to(SOURCE);other=DEST/rel;s=p.lstat();mode=stat.S_IMODE(s.st_mode)
    assert stat.S_IMODE(other.lstat().st_mode)==mode,str(rel)
    if p.is_symlink():
        assert other.is_symlink() and os.readlink(other)==os.readlink(p),str(rel)
        rows.append({'path':str(rel),'kind':'symlink','target':os.readlink(p),'mode':mode})
    elif p.is_file():
        sha=digest(p);assert other.stat().st_size==s.st_size and digest(other)==sha,str(rel)
        rows.append({'path':str(rel),'kind':'file','bytes':s.st_size,'sha256':sha,'mode':mode})
report={'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'verified','source':str(SOURCE),'recovery':str(DEST),'identity':identity,'files':rows,'bytes':sum(r.get('bytes',0) for r in rows),'scope':'Current accepted player only; independent verified COW copy, no hardlinks, no install/promotion, no user saves.'}
(ROOT/'review/installed-recovery.json').write_text(json.dumps(report,indent=2))
print('RH_CURRENT_PACKAGE_RECOVERY',len(rows),report['bytes'],flush=True)
