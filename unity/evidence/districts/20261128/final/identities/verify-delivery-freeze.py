"""Read-only source/package verification; run after heavy/native jobs stop."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

R=Path('/home/teknetik/code/ao2')
S=Path('/home/teknetik/.local/state/ward-programme/karaveen-20261128')
SCENE='unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576), b''):h.update(chunk)
    return h.hexdigest()

def verify_package(root, manifest):
    expected=json.loads(manifest.read_text())
    paths={str(p.relative_to(root)):p for p in root.rglob('*') if p.is_file()}
    actual={k:sha(p) for k,p in sorted(paths.items())}
    return dict(root=str(root),expectedManifest=str(manifest),expectedManifestSha256=sha(manifest),
                files=len(actual),actualHashes=actual,
                missing=sorted(set(expected)-set(actual)),extra=sorted(set(actual)-set(expected)),
                changed=[k for k in expected.keys() & actual.keys() if expected[k]!=actual[k]],
                passed=actual==expected)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--candidate-root',type=Path,default=R/'unity/AthenHill/Builds/LinuxDevelopment')
    ap.add_argument('--old-installed-root',type=Path,default=R/'unity/AthenHill/Builds/batch-final-20261127')
    ap.add_argument('--allow-agents-documentation-update',action='store_true')
    args=ap.parse_args()
    if args.out.exists():raise SystemExit('Refusing to overwrite existing verification record')
    packages={}
    for role,root,manifest in [
        ('profileBaseline',S/'baseline-oasis-r5',S/'oasis-r5-pre-profile-package.json'),
        ('candidate',args.candidate_root,S/'districts-r3b-pre-profile-package.json'),
        ('previousInstalled',args.old_installed_root,S/'oasis-r5-pre-profile-package.json')]:
        packages[role]=verify_package(root,manifest)
        print(role,packages[role]['files'],packages[role]['passed'],flush=True)
    frozen=json.loads((S/'districts-r3b-source-hashes.json').read_text())
    frozen_changed=[k for k,v in frozen.items() if not(R/k).is_file() or sha(R/k)!=v]
    protected=json.loads((S/'protected-source.json').read_text())
    excluded={SCENE}
    if args.allow_agents_documentation_update:excluded.add('AGENTS.md')
    protected_changed=[k for k,v in protected.items() if k not in excluded and (not(R/k).is_file() or sha(R/k)!=v)]
    record=dict(createdUtc=datetime.now(timezone.utc).isoformat(),scope='Read-only post-qualification package and source freeze verification',
                packages=packages,sourceFreeze=dict(checked=len(frozen),changed=frozen_changed),
                protectedSource=dict(checked=len(protected)-len(excluded),changed=protected_changed,intentionallyExcluded=sorted(excluded)),
                sceneSha256=sha(R/SCENE),runtimeDllSha256=sha(args.candidate_root/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),
                passed=all(v['passed'] for v in packages.values()) and not frozen_changed and not protected_changed)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as f:json.dump(record,f,indent=2);f.write('\n')
    print(json.dumps(dict(out=str(args.out),passed=record['passed'],sourceChecked=len(frozen),protectedChecked=record['protectedSource']['checked'])))
    raise SystemExit(0 if record['passed'] else 1)

if __name__=='__main__':main()
