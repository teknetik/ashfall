"""Add the independently staged workshop case to an immutable native revision."""
import ast
import hashlib
import json
from pathlib import Path
import shutil

STATE=Path.home()/'.local/state/ward-programme'
old=STATE/'combined-20261130/native-v1';new=STATE/'combined-20261130/native-v2'
source=STATE/'mule-workshop/combined-native-20261130'
assert not new.exists()
for path,sha in json.loads((old/'scripts-sha256.json').read_text()).items():
    assert hashlib.sha256((old/path).read_bytes()).hexdigest()==sha,path
for line in (source/'SHA256SUMS').read_text().splitlines():
    sha,path=line.split(maxsplit=1);assert hashlib.sha256((source/path).read_bytes()).hexdigest()==sha,path
shutil.copytree(old,new)
for p in new.rglob('*'):
    if p.is_file():
        p.chmod(p.stat().st_mode|0o200)
        if p.suffix in ('.py','.sh') or p.name=='systemd-run':p.write_text(p.read_text().replace(str(old),str(new)).replace('combined-20261130/native-v1','combined-20261130/native-v2'))
(new/'workshop').mkdir()
for name in ('combined_workshop.py','workshop_mule_inputs.py','wheels.py'):
    shutil.copy2(source/name,new/'workshop'/name)
p=new/'driver.py'
p.write_text('''import os
from pathlib import Path
import runpy
import sys
here=Path(__file__).resolve().parent
script=Path(os.environ['ATHEN_TEST_SCRIPT']).resolve()
if script==here/'workshop'/'combined_workshop.py':
    sys.path.insert(0,str(script.parent))
    runpy.run_path(str(script),run_name='__main__')
else:
    adapter=here/'pip'/'native-driver.py' if script==here/'pip'/'check_pip_rescue.py' else here/'mule_driver.py'
    runpy.run_path(str(adapter),run_name='__main__')
''')
p=new/'supervise.py';s=p.read_text()
needle='child = subprocess.Popen([str(HERE/"run.sh")], cwd=ROOT)'
assert s.count(needle)==1
s=s.replace(needle,'''for filename,expected in grant.get('extraFiles',{}).items():
    with Path(filename).open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=expected:
            raise RuntimeError('Bound workshop receipt or settings changed: '+filename)
for key,value in grant.get('environment',{}).items():
    if key not in ('MULE_WORKSHOP_CASE','MULE_WORKSHOP_BINDING','MULE_WORKSHOP_EARNED'):
        raise RuntimeError('Unexpected native environment key: '+key)
    os.environ[key]=str(value)
'''+needle)
p.write_text(s)
for p in new.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
manifest={str(p.relative_to(new)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(new.rglob('*')) if p.is_file() and p.name!='scripts-sha256.json'}
(new/'scripts-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(dict(path=str(new),files=len(manifest),sha256=hashlib.sha256((new/'scripts-sha256.json').read_bytes()).hexdigest())))
