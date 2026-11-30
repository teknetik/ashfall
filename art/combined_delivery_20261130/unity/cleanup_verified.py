"""Retire only reviewed generated duplicates after final installed acceptance."""
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path('/home/teknetik/code/ao2');WARD=Path.home()/'.local/state/ward-programme'
REVIEW=ROOT/'unity/evidence/combined_delivery/20261130'
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest
acceptance=json.loads((REVIEW/'FINAL-ACCEPTANCE.json').read_text());assert acceptance['complete'] is True
expected=json.loads((REVIEW/'normal-installed-package.json').read_text())
plan=json.loads((REVIEW/'cleanup-plan.json').read_text())
allowed={str(Path('/home/teknetik/code')/project/'unity/AthenHill'/suffix) for project in ('ao2-first-companion','ao2-mule-workshop') for suffix in ('Library','Logs','Temp','obj','Builds/LinuxDevelopment')}
locks=[]
try:
    for name in ('blender-1.lock','unity.lock'):
        f=(WARD/name).open('a');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
    for proc in Path('/proc').glob('[0-9]*'):
        try:exe=(proc/'exe').resolve(strict=True)
        except (OSError,RuntimeError):continue
        assert exe.name not in ('Unity','AthenHill.x86_64','blender','Unity.DataStore'),(proc.name,str(exe))
    subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
    normal=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
    assert manifest(normal)['entries']==expected['entries'],'Combined installed player changed'
    previous=json.loads((REVIEW/'normal-before-package.json').read_text())
    assert manifest(WARD/'combined-20261130/recovery/resident-player-before')['entries']==previous['entries']
    # These complete legacy rollbacks are explicitly protected, independently of
    # the generated private checkout caches and obsolete feature-only players.
    for path,receipt in [
        (WARD/'integration-20261129/recovery/r3-grip1-1838/player',ROOT/'unity/evidence/resident_repair/20261130/normal-before-package.json'),
        (WARD/'road-hauler-20261129/installed-ground-r5-before-hauler',ROOT/'unity/evidence/resident_repair/20261130/ground-rollback-package.json')]:
        assert manifest(path)['entries']==json.loads(receipt.read_text())['entries']
    old=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
    candidates=list(plan['candidates'])
    if old.exists():
        assert manifest(old)['entries']==previous['entries'],'Exchanged old normal has unknown files'
        candidates.append(dict(path=str(old),reason='Exchanged normal duplicates the verified complete resident rollback',files=previous['files'],apparentBytes=previous['bytes']))
        allowed.add(str(old))
    free_before=shutil.disk_usage(ROOT).free;deleted=[]
    for item in candidates:
        path=Path(item['path'])
        assert str(path) in allowed and path.is_dir() and not path.is_symlink(),path
        # Never follow a symlink to an unreviewed directory.
        assert path.resolve()==path,path
        if 'Builds' in path.parts:
            identity=path/'BUILD-IDENTITY.json'
            receipt=manifest(path)
            (REVIEW/('retired-'+path.parts[4]+'-'+path.name+'-package.json')).write_text(json.dumps(receipt,indent=2)+'\n')
        if path.name=='Logs':
            # Preserve even generated import-worker logs outside the retired cache.
            # The native/Editor qualification logs already live in evidence/state.
            archive=REVIEW/'retired-cache-logs'/path.parts[4]
            assert not archive.exists(),archive
            shutil.copytree(path,archive)
            for original in path.rglob('*'):
                if original.is_file():
                    assert original.read_bytes()==(archive/original.relative_to(path)).read_bytes()
        shutil.rmtree(path)
        deleted.append({**item,'status':'DELETED'})
    assert manifest(normal)['entries']==expected['entries'],'Installed package changed during cleanup'
    record=dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),deleted=deleted,apparentBytesRetired=sum(row['apparentBytes'] for row in deleted),freeBefore=free_before,freeAfter=shutil.disk_usage(ROOT).free,preserved=plan['preserve'],note='Physical free-space delta is measured separately because reflinked files can share extents. Source worktrees, source/art, earned saves and raw qualification evidence remain.')
    (REVIEW/'cleanup-result.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({key:value for key,value in record.items() if key!='deleted'},indent=2))
finally:
    for f in reversed(locks):f.close()
