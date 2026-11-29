"""Read-only pre-promotion integrity audit. Run only after the native queue closes.

No repair, restoration, dependency changes or automatic allowlist expansion occurs.
The CLI deliberately has fixed programme roots and one fixed evidence destination.
Hashes stream in 1MiB chunks; only the final JSON report is written. Root owns the
source freeze and serial app/resource schedule; per-file consistency is checked,
but this reader does not create an atomic filesystem snapshot.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys


ROOT=Path(__file__).resolve().parents[3]
STATE=Path('/home/teknetik/.local/state/ward-programme/vehicle-delivery-20261128')
PROTECTED_BASELINE=STATE/'protected-source-baseline.json'
NORMAL_PLAYER=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
BASELINE_PLAYER=STATE/'baseline-districts-r3b'
OUTPUT=ROOT/'unity/evidence/vehicle_delivery/20261128/integrity-before-promotion.json'
EXPECTED_PROTECTED_COUNT=28666
EXPECTED_SOURCE_CHANGES=frozenset({
    'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity',
    'unity/AthenHill/Assets/AthenHill/Scripts/GameSession.cs',
    'unity/AthenHill/Assets/AthenHill/Scripts/Journal/QuestJournal.cs',
    'unity/AthenHill/Assets/AthenHill/Scripts/NativeQa.cs',
    'unity/AthenHill/Assets/AthenHill/Scripts/Save/WardSaveData.cs',
    'unity/AthenHill/Assets/AthenHill/Scripts/Save/WardSaveGame.cs',
    'unity/AthenHill/ProjectSettings/TagManager.asset',
})


def utc():
    return datetime.now(timezone.utc).isoformat()


def identity(info):
    return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)


def sha256(path,expected_identity=None):
    """Reject mutation during a read instead of retaining a mixed-content hash."""
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):raise ValueError('Hash input is not a regular file: '+str(path))
        if expected_identity is not None and identity(before)!=expected_identity:
            raise RuntimeError('File changed before hashing: '+str(path))
        for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
        after=os.fstat(stream.fileno())
    if identity(before)!=identity(after):raise RuntimeError('File changed while hashing: '+str(path))
    if identity(before)!=identity(Path(path).lstat()):raise RuntimeError('File path changed while hashing: '+str(path))
    return digest.hexdigest()


def source_comparison(root,baseline,expected_changes):
    unchanged=0;changed=[];missing=[];errors=[]
    if not isinstance(baseline,dict):raise ValueError('Protected source baseline must be a path-to-SHA256 dictionary')
    for name,expected_hash in sorted(baseline.items()):
        relative=PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts or not relative.parts:
            errors.append(dict(path=name,error='Baseline path is not repository-relative'));continue
        if not isinstance(expected_hash,str) or len(expected_hash)!=64 or any(c not in '0123456789abcdef' for c in expected_hash):
            errors.append(dict(path=name,error='Baseline SHA256 is malformed'));continue
        path=Path(root)/Path(*relative.parts)
        try:
            info=path.lstat()
            # The protected baseline records file hashes, not link targets. Never
            # follow a replacement symlink outside its protected source contract.
            if not stat.S_ISREG(info.st_mode):
                errors.append(dict(path=name,error='Protected path is no longer a regular file',mode=oct(stat.S_IMODE(info.st_mode))))
                continue
            actual_hash=sha256(path,identity(info))
            if actual_hash==expected_hash:unchanged+=1
            else:changed.append(dict(path=name,baselineSHA256=expected_hash,currentSHA256=actual_hash,
                                     intentional=name in expected_changes))
        except FileNotFoundError:missing.append(name)
        except (OSError,ValueError,RuntimeError) as error:errors.append(dict(path=name,error=str(error)))
    unexpected=[item for item in changed if not item['intentional']]
    return dict(passed=not missing and not errors and not unexpected,
                protectedPaths=len(baseline),unchangedPaths=unchanged,
                expectedIntentionalPaths=sorted(expected_changes),changedPaths=changed,
                unexpectedChanges=unexpected,missingPaths=missing,errors=errors,
                scope='Only paths in the protected baseline; new vehicle asset/source paths are outside this inherited-data comparison')


def tree_manifest(root):
    """Record directory/file permission modes and symlink targets without following links."""
    root=Path(root);entries={};errors=[];total_bytes=0;files=0
    def visit(path,relative):
        nonlocal total_bytes,files
        name=relative.as_posix()
        try:
            info=path.lstat();mode=oct(stat.S_IMODE(info.st_mode))
            if stat.S_ISLNK(info.st_mode):
                target=os.readlink(path)
                entries[name]=dict(type='symlink',mode=mode,target=target,
                                   targetSHA256=hashlib.sha256(os.fsencode(target)).hexdigest())
            elif stat.S_ISDIR(info.st_mode):
                entries[name]=dict(type='directory',mode=mode)
                for child in sorted(path.iterdir(),key=lambda item:item.name):visit(child,relative/child.name)
            elif stat.S_ISREG(info.st_mode):
                entries[name]=dict(type='file',mode=mode,bytes=info.st_size,sha256=sha256(path,identity(info)))
                total_bytes+=info.st_size;files+=1
            else:
                entries[name]=dict(type='unsupported',mode=mode)
                errors.append(dict(path=name,error='Unsupported special file in player package'))
        except (OSError,ValueError,RuntimeError) as error:errors.append(dict(path=name,error=str(error)))
    visit(root,PurePosixPath('.'))
    if not files:errors.append(dict(path='.',error='Player package has no regular files'))
    return dict(root=str(root),files=files,bytes=total_bytes,entries=entries,errors=errors)


def player_comparison(normal,baseline):
    old=tree_manifest(baseline);current=tree_manifest(normal)
    old_entries=old['entries'];now_entries=current['entries']
    missing=sorted(set(old_entries)-set(now_entries));added=sorted(set(now_entries)-set(old_entries))
    changes=[dict(path=name,baseline=old_entries[name],current=now_entries[name])
             for name in sorted(set(old_entries)&set(now_entries)) if old_entries[name]!=now_entries[name]]
    return dict(passed=not old['errors'] and not current['errors'] and not missing and not added and not changes,
                expected='Current normal player remains byte/mode/symlink-identical to districts-r3b before promotion',
                baseline=old,current=current,missingPaths=missing,addedPaths=added,changedPaths=changes)


def main():
    if len(sys.argv)!=1:
        print('Usage: python3 art/karaveen_vehicle_delivery_20261128/qa/verify_delivery_inputs.py',file=sys.stderr)
        return 2
    report=dict(passed=False,startedUTC=utc(),repository=str(ROOT),state=str(STATE),
                report=str(OUTPUT),protectedBaseline=str(PROTECTED_BASELINE),errors=[],
                sourceWrites=False,restoredFiles=False,allowlistExpanded=False,
                consistency='Per-file mutation-during-hash checks; source/package must stay frozen for the whole audit')
    try:
        baseline=json.loads(PROTECTED_BASELINE.read_text())
        report['protectedBaselineSHA256']=sha256(PROTECTED_BASELINE)
        if not isinstance(baseline,dict) or len(baseline)!=EXPECTED_PROTECTED_COUNT:
            raise ValueError('Protected baseline must contain exactly%d paths'%EXPECTED_PROTECTED_COUNT)
        if not EXPECTED_SOURCE_CHANGES.issubset(baseline):
            raise ValueError('Protected baseline lacks an expected intentional-change path')
        report['protectedSource']=source_comparison(ROOT,baseline,EXPECTED_SOURCE_CHANGES)
        report['normalPlayer']=player_comparison(NORMAL_PLAYER,BASELINE_PLAYER)
        report['passed']=report['protectedSource']['passed'] and report['normalPlayer']['passed']
    except (OSError,ValueError,RuntimeError) as error:report['errors'].append(str(error))
    report['finishedUTC']=utc()
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(report,indent=2)+'\n')
    print(('PASS' if report['passed'] else 'FAIL')+' pre-promotion integrity: '+str(OUTPUT))
    return 0 if report['passed'] else 1


if __name__=='__main__':sys.exit(main())
