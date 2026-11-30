"""Match the original Pip software timing switch before any native launch."""
import ast
import hashlib
import json
from pathlib import Path
import shutil

state=Path.home()/'.local/state/ward-programme/combined-20261130'
old=state/'native-v4';new=state/'native-v5';assert not new.exists()
for name,sha in json.loads((old/'scripts-sha256.json').read_text()).items():
    assert hashlib.sha256((old/name).read_bytes()).hexdigest()==sha,name
shutil.copytree(old,new)
for p in new.rglob('*'):
    if p.is_file():
        p.chmod(p.stat().st_mode|0o200)
        if p.suffix in ('.py','.sh') or p.name=='systemd-run':p.write_text(p.read_text().replace(str(old),str(new)).replace('combined-20261130/native-v4','combined-20261130/native-v5'))
p=new/'run.sh';s=p.read_text();assert s.count('export MULE_CAPTURE=0 MULE_VIDEO=0')==1
p.write_text(s.replace('export MULE_CAPTURE=0 MULE_VIDEO=0','export MULE_CAPTURE=0 MULE_VIDEO=0 MULE_QA_SOFTWARE_INPUT=1'))
for p in new.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
manifest={str(p.relative_to(new)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(new.rglob('*')) if p.is_file() and p.name!='scripts-sha256.json'}
(new/'scripts-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
dst=Path('/home/teknetik/code/ao2/art/combined_delivery_20261130/native-v5');assert not dst.exists();shutil.copytree(new,dst)
print(json.dumps(dict(path=str(new),files=len(manifest),sha256=hashlib.sha256((new/'scripts-sha256.json').read_bytes()).hexdigest())))
