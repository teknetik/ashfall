"""Add the previously qualified eight-metre Hauler regression, without changing its gates."""
import ast
import hashlib
import json
from pathlib import Path
import shutil

state=Path.home()/'.local/state/ward-programme'
old=state/'combined-20261130/native-v3';new=state/'combined-20261130/native-v4'
source=state/'road-hauler-20261129/native-r3-cpu-v9'
assert not new.exists()
for name,sha in json.loads((old/'scripts-sha256.json').read_text()).items():
    assert hashlib.sha256((old/name).read_bytes()).hexdigest()==sha,name
shutil.copytree(old,new)
for p in new.rglob('*'):
    if p.is_file():
        p.chmod(p.stat().st_mode|0o200)
        if p.suffix in ('.py','.sh') or p.name=='systemd-run':p.write_text(p.read_text().replace(str(old),str(new)).replace('combined-20261130/native-v3','combined-20261130/native-v4'))
(new/'hauler').mkdir();frozen=json.loads((source/'SHA256.json').read_text())
for name in ('driver.py','cpu_pacing.py','check_road_hauler.py','check_road_hauler_route.py','survey-path.json'):
    assert hashlib.sha256((source/name).read_bytes()).hexdigest()==frozen[name],name
    shutil.copy2(source/name,new/'hauler'/name)
p=new/'hauler/driver.py'
p.chmod(p.stat().st_mode|0o200)
p.write_text(p.read_text().replace('qa = interface.qa',"os.environ.update(RH_WIDTH='640',RH_HEIGHT='360',RH_RENDER_PERCENT='50',RH_TEXTURE_LIMIT='2')\nqa = interface.qa"))
p=new/'driver.py';s=p.read_text();needle="if script==here/'workshop'/'combined_workshop.py':";assert s.count(needle)==1
s=s.replace(needle,"if script==here/'hauler'/'check_road_hauler.py':\n    runpy.run_path(str(here/'hauler'/'driver.py'),run_name='__main__')\nel"+needle)
p.write_text(s)
for p in new.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
manifest={str(p.relative_to(new)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(new.rglob('*')) if p.is_file() and p.name!='scripts-sha256.json'}
(new/'scripts-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
dst=Path('/home/teknetik/code/ao2/art/combined_delivery_20261130/native-v4');assert not dst.exists();shutil.copytree(new,dst)
print(json.dumps(dict(path=str(new),files=len(manifest),sha256=hashlib.sha256((new/'scripts-sha256.json').read_bytes()).hexdigest())))
