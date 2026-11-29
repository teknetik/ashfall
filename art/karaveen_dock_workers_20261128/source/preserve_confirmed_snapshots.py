"""Preserve only the root-authorized, inventoried ao2 temporary snapshots."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat

ART = Path(__file__).resolve().parents[1]
ROOT = Path('/home/teknetik/.local/state/ward-programme/vehicle-delivery-20261128/scratch-recovery')
DEST = ROOT / 'codex-snapshots'
INVENTORY = ART / 'review/tmp-snapshot-ownership.json'
MANIFEST = ART / 'review/tmp-snapshot-preservation.json'
UID = os.getuid()
EXPECTED = 42

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()

def state():
    s = os.statvfs('/tmp')
    result = {'time': utc(), 'tmpfs_used_bytes': (s.f_blocks-s.f_bfree)*s.f_frsize,
              'meminfo': Path('/proc/meminfo').read_text(), 'swaps': Path('/proc/swaps').read_text()}
    z = Path('/sys/block/zram0/mm_stat')
    result['zram_mm_stat'] = z.read_text() if z.exists() else None
    return result

def ensure_idle(source=None):
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            comm = (p/'comm').read_text().strip()
            if comm.lower() in ('blender', 'unity', 'athenhill', 'athenhill.x86_64'):
                raise RuntimeError('Heavy app is active: '+p.name+' '+comm)
            if source is not None and p.stat().st_uid == UID:
                for fd in (p/'fd').iterdir():
                    try:
                        target = os.readlink(fd)
                        if target == str(source) or target.startswith(str(source)+'/'):
                            raise RuntimeError('Source is open in process '+p.name)
                    except (FileNotFoundError, PermissionError):
                        pass
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            pass

def files_under(root):
    entries=[]
    for base, dirs, files in os.walk(root):
        for name in dirs+files:
            p=Path(base)/name; s=p.lstat()
            if s.st_uid != UID or stat.S_ISLNK(s.st_mode):
                raise RuntimeError('Unexpected owner or symlink: '+str(p))
            if name.endswith('.lock'):
                raise RuntimeError('Active lock: '+str(p))
            if stat.S_ISREG(s.st_mode):
                entries.append(p.relative_to(root))
            elif not stat.S_ISDIR(s.st_mode):
                raise RuntimeError('Unexpected special file: '+str(p))
    return sorted(entries)

def save(report):
    text=json.dumps(report,indent=2)+'\n'
    for target in (MANIFEST, ROOT/'tmp-snapshot-preservation.json'):
        temp=target.with_suffix('.writing')
        temp.write_text(text)
        os.replace(temp,target)

def main():
    items=json.loads(INVENTORY.read_text())
    assert len(items)==EXPECTED and all(x['programme_paths']>0 and x['git_returncode']==0 for x in items)
    DEST.mkdir(parents=True,exist_ok=True)
    report={'started':utc(),'inventory_sha256':digest(INVENTORY),'before':state(),'snapshots':[]}
    save(report)
    ensure_idle()
    for item in sorted(items,key=lambda x:x['mtime']):
        source=Path(item['path']); dest=DEST/source.name
        assert source.parent==Path('/tmp') and source.name.startswith('tmp.')
        assert source.is_dir() and not source.is_symlink() and not dest.exists()
        assert source.stat().st_uid==UID
        assert sorted(p.name for p in source.iterdir())==['index','objects']
        assert datetime.datetime.fromtimestamp((source/'index').stat().st_mtime,datetime.timezone.utc).isoformat()==item['mtime']
        assert digest(source/'index')==item['index_sha256']
        ensure_idle(source)
        paths=files_under(source)
        assert sum((source/p).stat().st_size for p in paths)==item['bytes']
        dest.mkdir()
        row={'source':str(source),'destination':str(dest),'started':utc(),'files':[]}
        for rel in paths:
            a=source/rel; b=dest/rel
            before=a.stat(); sha=digest(a)
            b.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(a,b)
            with b.open('rb') as saved:
                os.fsync(saved.fileno())
            after=a.stat()
            assert (before.st_size,before.st_mtime_ns,before.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino)
            assert b.stat().st_size==before.st_size and digest(b)==sha and digest(a)==sha
            row['files'].append({'path':str(rel),'bytes':before.st_size,'sha256':sha})
        # Restore directory permissions/times after creating their children.
        source_dirs=[Path(base) for base, dirs, files in os.walk(source)]
        row['directories']=[]
        for a in reversed(source_dirs):
            rel=a.relative_to(source); b=dest/rel; s=a.stat()
            shutil.copystat(a,b)
            row['directories'].append({'path':str(rel),'mode':stat.S_IMODE(s.st_mode),'mtime_ns':s.st_mtime_ns})
        assert files_under(source)==paths and files_under(dest)==paths
        ensure_idle(source)
        # Recheck every source before replacing its alias; preserve all bytes on disk.
        for f in row['files']:
            assert digest(source/f['path'])==f['sha256']
        backup=source.with_name('.ward-preserved-original-'+source.name)
        link=source.with_name('.ward-preserved-link-'+source.name)
        assert not backup.exists() and not link.exists()
        os.symlink(dest,link)
        os.rename(source,backup)
        try:
            os.rename(link,source)
            assert source.is_symlink() and source.resolve()==dest.resolve()
            for f in row['files']:
                assert (source/f['path']).stat().st_size==f['bytes']
            shutil.rmtree(backup)
        except BaseException:
            if source.is_symlink(): source.unlink()
            if backup.exists(): os.rename(backup,source)
            raise
        row.update(finished=utc(),alias_verified=True,bytes=sum(f['bytes'] for f in row['files']))
        report['snapshots'].append(row)
        save(report)
        print('PRESERVED',len(report['snapshots']),source.name,row['bytes'],flush=True)
    # Check all aliases and their actual target bytes after the complete move.
    for row in report['snapshots']:
        source=Path(row['source'])
        assert source.is_symlink() and str(source.resolve())==row['destination']
        for f in row['files']:
            assert digest(source/f['path'])==f['sha256']
        row['final_alias_content_verified']=True
    report.update(finished=utc(),after=state(),complete=True,total_bytes=sum(r['bytes'] for r in report['snapshots']))
    save(report)
    print('DONE',report['total_bytes'],'bytes',len(report['snapshots']),'aliases',flush=True)

if __name__=='__main__':
    main()
