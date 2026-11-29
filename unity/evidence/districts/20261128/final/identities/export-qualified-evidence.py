"""Run only after native jobs stop. Copy evidence, excluding private saves/config/home."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import shutil

S = Path('/home/teknetik/.local/state/ward-programme/karaveen-20261128')
REPO = Path('/home/teknetik/code/ao2')
EXCLUDED = {'home', 'config', 'save', '__pycache__'}
ALLOWED = {'.json', '.jsonl', '.txt', '.log', '.out', '.rc', '.md', '.png', '.mp4', '.webm'}

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576), b''):h.update(chunk)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    dest=args.out.resolve()
    if dest.exists():raise SystemExit('Refusing to overwrite existing evidence destination')
    if not dest.is_relative_to(REPO/'unity/evidence'):raise SystemExit('Destination must be beneath unity/evidence')
    native=S/'native'
    # User-owned settings/saves and opaque process-memory dumps are not evidence exports.
    selected=[]
    for p in sorted(native.rglob('*')):
        rel=p.relative_to(native)
        if any(x in EXCLUDED for x in rel.parts):continue
        if p.is_symlink():raise SystemExit('Unexpected symlink: '+str(p))
        if not p.is_file():continue
        if p.name == 'core' or p.name.startswith(('mono_crash.', 'core.')) or p.suffix in {'.blob', '.core', '.dmp'}:continue
        if p.suffix.lower() not in ALLOWED and p.name != 'pid':continue
        selected.append((p,Path('native')/rel))
    identity_names=[
        'districts-r3b-build-identity.json','districts-r3b-source-hashes.json',
        'oasis-r5-pre-profile-package.json','districts-r3b-pre-profile-package.json',
        'owner-approved-profile-metadata.json','profile-qa-source-freeze.json',
        'run-r3b-profiles-health-v2.sh','run-r3b-inherited-followup-c.sh',
        'run-r3b-installed-verification.sh','native.sh','run-case-instrumented.sh',
        'run-case-health-v2.sh','check_native_health_v2.py','watch_player_pressure.py',
        'protected-source.json','verify-delivery-freeze.py','export-qualified-evidence.py',
        'delivery-freeze-pre-uptime.json','main-profiles-gpu-handoff-check.json',
        'vehicle-window-reclaimed.json','owner-approved-late-uptime-metadata.json',
        'late-uptime-source-freeze.json','run-r3b-late-uptime-pair.sh',
        'owner-approved-freight-sparse-metadata.json','freight-sparse-source-freeze.json',
        'run-r3b-freight-sparse-followup.sh',
        'installed-qa-source-freeze.json','districts-r3b-promotion.json',
        'promote-qualified-districts.py','delivery-freeze-final.json',
        'verify-final-installed.py','AGENTS-before-districts-delivery.md'
    ]
    for name in identity_names:
        p=S/name
        if not p.is_file():raise SystemExit('Missing identity source '+str(p))
        selected.append((p,Path('identities')/name))
    for folder in ('profile-qa-source-snapshot','late-uptime-source-snapshot','freight-sparse-source-snapshot','installed-qa-source-snapshot'):
        for p in sorted((S/folder).rglob('*')):
            if p.is_file():selected.append((p,Path('identities')/folder/p.relative_to(S/folder)))
    dest.mkdir(parents=True)
    rows=[]
    for src,rel in selected:
        out=dest/rel;out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,out)
        original_hash=sha(src)
        if sha(out)!=original_hash:raise RuntimeError('Copy hash mismatch: '+str(src))
        rows.append(dict(source=str(src),exported=str(rel),bytes=out.stat().st_size,sha256=original_hash))
    index=dict(createdUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               scope='Native evidence and exact identities; no private home/config/save or process-memory dumps',
               qualification='Export is not acceptance; see final README and retained failures',files=rows)
    (dest/'export-index.json').write_text(json.dumps(index,indent=2)+'\n')
    print(json.dumps(dict(out=str(dest),files=len(rows),bytes=sum(x['bytes'] for x in rows))))

if __name__=='__main__':main()
