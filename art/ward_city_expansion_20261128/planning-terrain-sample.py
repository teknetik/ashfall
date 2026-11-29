"""Read-only remaining-zone sample, adapted from Area 5 survey_saved.py. No Unity/Blender.

This reads serialized mesh positions and indices, rather than assuming the older
heightfield is still the installed terrain. Only identity-transformed basin mesh
children are accepted. Output belongs to this programme, never to Assets.
"""
import hashlib,json,re,sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SCENE=ROOT/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
def docs(text):
    return {int(m[2]):(int(m[1]),m[3]) for m in re.finditer(r'^--- !u!(\d+) &(-?\d+)([^\n]*\n.*?)(?=^--- !u!|\Z)',text,re.M|re.S)}
def mesh(path):
    s=path.read_text();n=int(re.search(r'm_VertexCount: (\d+)',s)[1])
    raw=bytes.fromhex(re.search(r'_typelessdata: ([0-9a-f]+)',s)[1])
    stride=len(raw)//n
    assert len(raw)%n==0 and stride>=12,(path,stride)
    channels=re.search(r'm_Channels:\n(.*?)    m_DataSize:',s,re.S)[1]
    assert re.search(r'- stream: 0\n      offset: 0\n      format: 0\n      dimension: 3',channels)
    p=np.ndarray((n,3),dtype='<f4',buffer=raw,strides=(stride,4)).astype(float)
    raw_i=bytes.fromhex(re.search(r'm_IndexBuffer: ([0-9a-f]+)',s)[1])
    fmt=int(re.search(r'm_IndexFormat: (\d+)',s)[1])
    triangles=np.frombuffer(raw_i,dtype='<u4' if fmt else '<u2').reshape(-1,3)
    return p,triangles
def main():
    scene=SCENE.read_text();ds=docs(scene)
    gid=next(i for i,(t,s) in ds.items() if t==1 and '\n  m_Name: Basin expanse\n' in s)
    tid=next(i for i,(t,s) in ds.items() if t==4 and f'm_GameObject: {{fileID: {gid}}}' in s)
    child_ids=[i for i,(t,s) in ds.items() if t==4 and f'm_Father: {{fileID: {tid}}}' in s]
    guids={}
    for meta in (ROOT/'unity/AthenHill/Assets/AthenHill/Art').rglob('*.meta'):
        if not (meta.name.endswith('.asset.meta') or meta.name.endswith('.glb.meta')):continue
        match=re.search(r'^guid: (\w+)',meta.read_text(),re.M)
        if match:guids[match[1]]=Path(str(meta)[:-5])
    meshes=[];records=[];glbs={}
    for child in child_ids:
        s=ds[child][1]
        assert 'm_LocalPosition: {x: 0, y: 0, z: 0}' in s
        assert 'm_LocalRotation: {x: 0, y: 0, z: 0, w: 1}' in s
        assert 'm_LocalScale: {x: 1, y: 1, z: 1}' in s
        go=int(re.search(r'm_GameObject: \{fileID: (\d+)\}',s)[1])
        mf=next(v for typ,v in ds.values() if typ==33 and f'm_GameObject: {{fileID: {go}}}' in v)
        guid=re.search(r'm_Mesh: \{fileID: -?\d+, guid: (\w+)',mf)[1]
        path=guids[guid]
        if path.suffix=='.glb':
            sys.path.insert(0,str(ROOT/'art/basin_mountains_20261001'))
            import glb_io
            if path not in glbs:glbs[path]=glb_io.meshes(path)[1]
            name=re.search(r'm_Name: (.*)',ds[go][1])[1]
            candidates=[m for m in glbs[path] if m['node']==name]
            assert len(candidates)==1,(name,len(candidates))
            m=candidates[0];assert not m['T'] and not m['R'] and not m['S']
            p=m['P'].copy();p[:,0]*=-1;idx=m['I']
        else:p,idx=mesh(path)
        # Restrict triangles to the +X survey; no large temporary scene arrays.
        tri=p[idx];keep=(tri[:,:,0].max(1)>=-52)&(tri[:,:,0].min(1)<=144)&(tri[:,:,2].max(1)>=-90)&(tri[:,:,2].min(1)<=90)
        if keep.any():meshes.append(tri[keep])
        records.append({'guid':guid,'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'trianglesInRegion':int(keep.sum())})
    tri=np.concatenate(meshes);a,b,c=tri[:,0],tri[:,1],tri[:,2]
    det=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2])
    usable=np.abs(det)>1e-8;a,b,c,det=a[usable],b[usable],c[usable],det[usable]
    samples=[]
    for z in range(-90,91,2):
        for x in range(-52,145,2):
            u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/det
            v=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/det
            w=1-u-v;hit=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)
            samples.append({'x':x,'z':z,'y':round(float((u*a[:,1]+v*b[:,1]+w*c[:,1])[hit].max()),4) if hit.any() else None})
    yard=[r['y'] for r in samples if 58<=r['x']<=100 and -28<=r['z']<=32 and r['y'] is not None]
    out={'sceneSha256':hashlib.sha256(scene.encode()).hexdigest(),'method':'current saved identity-transformed Basin mesh triangles; barycentric sample every 2m','scope':'terrain only; live physics/other colliders still required after owner release','basinMeshes':records,'samples':samples,'referenceKaraveenYard':{'x':[58,100],'z':[-28,32],'minTerrain':min(yard),'maxTerrain':max(yard)}}
    (HERE/'planning-terrain-survey.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({'basinMeshes':len(records),'samples':len(samples),'referenceKaraveenYard':out['referenceKaraveenYard']}))
if __name__=='__main__':main()
