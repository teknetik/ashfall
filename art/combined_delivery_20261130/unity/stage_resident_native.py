"""Remove unused legacy Mule monkey-patches from the resident-only adapter."""
import ast
import hashlib
import json
from pathlib import Path
import shutil

state=Path.home()/'.local/state/ward-programme/combined-20261130'
old=state/'native-v2';new=state/'native-v3';assert not new.exists()
for name,sha in json.loads((old/'scripts-sha256.json').read_text()).items():
    assert hashlib.sha256((old/name).read_bytes()).hexdigest()==sha,name
shutil.copytree(old,new)
for p in new.rglob('*'):
    if p.is_file():
        p.chmod(p.stat().st_mode|0o200)
        if p.suffix in ('.py','.sh') or p.name=='systemd-run':p.write_text(p.read_text().replace(str(old),str(new)).replace('combined-20261130/native-v2','combined-20261130/native-v3'))
p=new/'mule_driver.py';s=p.read_text()
begin=s.index('def extend_observation(');end=s.index('qa.launch=launch')
s=s[:begin]+s[end:]
# Both resident cases use their own unchanged assertions and physical actors.
# Neither calls the old Mule drive/contact helper. Main now has its own software
# timing switch, so importing a second obsolete timing rewrite is inappropriate.
s=s.replace('import inspect\n','').replace('from driving import WalkingPaceDriver\n','').replace('from population import observe\n','')
(new/'resident_driver.py').write_text(s);p.unlink()
p=new/'driver.py';p.write_text(p.read_text().replace("here/'mule_driver.py'","here/'resident_driver.py'"))
for p in new.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
manifest={str(p.relative_to(new)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(new.rglob('*')) if p.is_file() and p.name!='scripts-sha256.json'}
(new/'scripts-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
dst=Path('/home/teknetik/code/ao2/art/combined_delivery_20261130/native-v3');assert not dst.exists();shutil.copytree(new,dst)
print(json.dumps(dict(path=str(new),files=len(manifest),sha256=hashlib.sha256((new/'scripts-sha256.json').read_bytes()).hexdigest())))
