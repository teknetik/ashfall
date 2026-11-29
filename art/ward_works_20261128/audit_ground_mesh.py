"""Compare actual exported road triangles with declared centreline grade.

Detects holes, rail intrusion and overlapping surfaces before Unity. Native
capsule/slope/edge checks are still required.
"""
import json,math,sys
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path.insert(0,str(R/'art/basin_mountains_20261001'));import glb_io
_,meshes=glb_io.meshes(H/'staged-models/WorksRoads_LOD0.glb')
tris=[]
for mesh in meshes:
    p=mesh['P'].copy();p[:,0]*=-1;tris.append(p[mesh['I']])
tri=np.concatenate(tris);a,b,c=tri[:,0],tri[:,1],tri[:,2]
det=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);good=np.abs(det)>1e-9
a,b,c,det=a[good],b[good],c[good],det[good]
rows=[]
for route in json.loads((H/'layout-draft.json').read_text())['routes'][:3]:
    bad=[];maximum=0;minimum=0;count=0
    for p,q in zip(route['points'],route['points'][1:]):
        p,q=np.array(p,float),np.array(q,float);n=math.ceil(np.linalg.norm((q-p)[[0,2]])/.2)
        for k in range(n+1):
            v=p+(q-p)*k/n;x,z=v[0],v[2];expected=v[1]+.02;count+=1
            u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/det
            w=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/det;t=1-u-w;hit=(u>=-1e-6)&(w>=-1e-6)&(t>=-1e-6)
            if not hit.any():bad.append({'p':v.tolist(),'error':'no triangle'});continue
            actual=float((u*a[:,1]+w*b[:,1]+t*c[:,1])[hit].max());delta=actual-expected;maximum=max(maximum,delta);minimum=min(minimum,delta)
            if abs(delta)>.08:bad.append({'p':v.tolist(),'expectedY':expected,'actualY':actual,'delta':delta})
    rows.append({'route':route['name'],'samples':count,'maxPositiveErrorM':maximum,'maxNegativeErrorM':minimum,'failures':bad})
report={'passed':all(not r['failures'] for r in rows),'scope':'actual exported triangles, centreline Y within80mm; no Unity/native/cross-width certification','routes':rows}
(H/'ground-triangle-height-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=1)[:6500]);assert report['passed']
