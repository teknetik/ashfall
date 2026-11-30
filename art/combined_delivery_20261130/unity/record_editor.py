"""Retain exact Editor evidence and a compact, honest test/build summary."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

ROOT=Path('/home/teknetik/code/ao2')
STATE=Path.home()/'.local/state/ward-programme/combined-20261130'
run=STATE/'jobs'/sys.argv[1];name=sys.argv[2]
dest=ROOT/'unity/evidence/combined_delivery/20261130'/name
assert (run/'closed.json').exists() and not dest.exists()
dest.mkdir()
files={}
for filename in ('Editor.log','compile.log','editor-exit','tests.xml','resource-usage.json','closed.json','release-observation.json','job.py'):
    src=run/filename
    if src.exists():
        shutil.copy2(src,dest/filename)
        files[filename]=hashlib.sha256(src.read_bytes()).hexdigest()
report=dict(job=run.name,editorExit=int((run/'editor-exit').read_text()),files=files)
if (run/'tests.xml').exists():
    tree=ET.parse(run/'tests.xml').getroot()
    report['results']=tree.attrib
    report['failures']=[dict(name=t.get('fullname'),result=t.get('result'),message=t.findtext('failure/message')) for t in tree.iter('test-case') if t.get('result')!='Passed']
    report['passed']=report['editorExit']==0 and int(tree.get('failed'))==0 and int(tree.get('skipped'))==0 and int(tree.get('passed'))==int(tree.get('total'))
    if report['passed']:
        (dest.parent/'editmode-result.json').write_text(json.dumps(report,indent=2)+'\n')
(dest/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({key:value for key,value in report.items() if key!='files'}))
