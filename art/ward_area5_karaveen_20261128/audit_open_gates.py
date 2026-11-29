"""Audit triangles as well as vertices against the open gate's central envelope.

A vertex-only check missed faces stretched across the opening in R1. Clip each
triangle in projected Y/Z space, retaining geometry-file hashes and failures.
"""
import hashlib,json,sys
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path.insert(0,str(R/'art/basin_mountains_20261001'))
import glb_io
def half(poly,axis,bound,sign):
    out=[]
    if not poly:return out
    a=poly[-1];da=(a[axis]-bound)*sign
    for b in poly:
        db=(b[axis]-bound)*sign
        if (da>=0)!=(db>=0):out.append(a+(b-a)*da/(da-db))
        if db>=0:out.append(b)
        a,da=b,db
    return out
rows=[]
for path in sorted((H/'staged-models').glob('OpenGate*.glb')):
    _,meshes=glb_io.meshes(path);bad=0;triangles=0;area=0.0
    for mesh in meshes:
        for tri in mesh['P'][mesh['I']]:
            triangles+=1
            if tri[:,1].max()<.4 or tri[:,1].min()>4.3 or tri[:,2].max()<-1.8 or tri[:,2].min()>1.8:continue
            poly=[p[[1,2]] for p in tri]
            for axis,bound,sign in [(0,.4,1),(0,4.3,-1),(1,-1.8,1),(1,1.8,-1)]:poly=half(poly,axis,bound,sign)
            if len(poly)<3:continue
            signed=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1]));a=abs(signed)/2
            if a>1e-8:bad+=1;area+=a
    rows.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'triangles':triangles,'openingIntersectingTriangles':bad,'projectedObstructionAreaM2':area})
out={'passed':len(rows)==6 and all(row['openingIntersectingTriangles']==0 for row in rows),'scope':'triangle projection in local Y.4..4.3 / Z-1.8..1.8; exact installed gate/native route still required','models':rows}
(H/'review/open-gate-triangle-clearance.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=1));assert out['passed']
