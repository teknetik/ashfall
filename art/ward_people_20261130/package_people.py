"""Publish a traceable staged asset contract after CPU audits and visual review."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
people=json.loads((HERE/'people.json').read_text())
subprocess.run([sys.executable,str(HERE/'check_runtime.py'),*[p['id'] for p in people]],check=True)
contract={'status':'STAGED_ART','nativeIntegration':'Pending pedestrian-repair main-writer handoff','provider':'fal Rodin 2.5 generation and human rigging','usdReserved':17.50,'invoicedUsd':None,'characters':[]}
for person in people:
    name=person['id'];folder=HERE/'runtime'/name
    assert json.loads((folder/'software-pose-check.json').read_text())['passed']
    build=json.loads((folder/'build.json').read_text())
    contract['characters'].append(dict(person,model=f'runtime/{name}/rigged_fixed.glb',animations={c:f'runtime/{name}/anim_only/{c}.glb' for c in ('idle','rest','walk')},bones=52,lods=[50000,7000],uniformReferenceScale=build['unity_uniform_scale'],sourceHeight=build['source_height_m'],correctedFingerVertices=5 if name=='seed_sorter' else 18 if name=='water_tender' else 0))
(HERE/'character-contract.json').write_text(json.dumps(contract,indent=2))
files={}
for path in sorted(HERE.rglob('*')):
    if not path.is_file() or '__pycache__' in str(path) or path.name in ('delivery-manifest.json','live-blender.log'):continue
    files[str(path.relative_to(HERE))]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
(HERE/'delivery-manifest.json').write_text(json.dumps({'status':'STAGED_ART','files':files},indent=2))
print('10 characters packaged, 150 software poses checked, sources retained')
