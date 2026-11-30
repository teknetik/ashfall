"""Check the installed GLB, its rigid joints and the two poses used by PipWalker."""
from pathlib import Path
import struct
import json
import sys
import numpy as np

here = Path(__file__).resolve().parent
model = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parents[1] / 'unity/AthenHill/Assets/AthenHill/Resources/PipMaintenance.glb'
raw = model.read_bytes()
magic,version,total = struct.unpack_from('<4sII', raw)
assert magic == b'glTF' and version == 2 and total == len(raw)
jlen,kind = struct.unpack_from('<I4s',raw,12)
doc = json.loads(raw[20:20+jlen]); base = 28+jlen
nodes = doc['nodes']; names = {n['name']:i for i,n in enumerate(nodes)}
assert len(nodes) == len(names) and all('uri' not in i for i in doc.get('images', []))
assert all('uri' not in b for b in doc['buffers'])
children = {child:p for p,n in enumerate(nodes) for child in n.get('children', [])}
def vecs(i):
    a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
    assert a['componentType']==5126 and a['type']=='VEC3'
    offset=base+v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.ndarray((a['count'],3),dtype='<f4',buffer=raw,offset=offset,strides=(v.get('byteStride',12),4))
def parent(child,expected):
    assert children[names[child]]==names[expected],child
for side in 'LR':
    for joint,upstream in [('Hip','Chassis'),('Knee','Hip'+side),('Ankle','Knee'+side),
                           ('Sole','Ankle'+side),('Shoulder','Chassis'),('Elbow','Shoulder'+side)]:
        parent(joint+side,upstream)
parent('Head','Chassis')
joints= {'Hip':-67,'Knee':124,'Ankle':-57,'Shoulder':-14,'Elbow':-52,'Head':20}
def pose(fold):
    cache={}
    def world(i):
        if i in cache:return cache[i]
        n=nodes[i]
        assert 'matrix' not in n and 'rotation' not in n and 'scale' not in n, n['name']
        local=np.eye(4);local[:3,3]=n.get('translation',[0,0,0])
        # glTF mirrors the Unity X axis. Rotation about X has identical signed angles.
        a=np.radians(joints.get(n['name'].rstrip('LR'),0)*fold)
        c,s=np.cos(a),np.sin(a);local[1:3,1:3]=((c,-s),(s,c))
        cache[i]=world(children[i])@local if i in children else local
        return cache[i]
    pos=[]
    for i,n in enumerate(nodes):
        if 'mesh' not in n:continue
        m=world(i)
        for p in doc['meshes'][n['mesh']]['primitives']:
            verts=vecs(p['attributes']['POSITION'])
            normals=vecs(p['attributes']['NORMAL'])
            assert np.isfinite(verts).all() and np.allclose(np.linalg.norm(normals,axis=1),1,atol=.002)
            assert 'TEXCOORD_0' in p['attributes'] and p.get('mode',4)==4
            pos.append(verts@m[:3,:3].T+m[:3,3])
    verts=np.concatenate(pos);vmin,vmax=verts.min(0),verts.max(0)
    sole=min(world(names['Sole'+side])[1,3] for side in 'LR')
    assert abs(vmin[1]-sole)<.012,(vmin[1],sole)
    return dict(width=round(vmax[0]-vmin[0],4),height=round(vmax[1]-vmin[1],4),
                depth=round(vmax[2]-vmin[2],4),soleOffset=round(float(sole),4))
rising=[pose(t) for t in np.linspace(1,0,9)]
fold,stand=rising[0],rising[-1]
assert 1.19<stand['height']<1.32 and fold['height']<stand['height']-.25
assert all(p['width'] < .50 and p['depth'] < .60 for p in rising)
assert all(p['height'] <= q['height']+.005 for p,q in zip(rising,rising[1:])), rising
triangles=sum(doc['accessors'][p['indices']]['count']//3 for mesh in doc['meshes'] for p in mesh['primitives'])
assert 2500 < triangles < 45000
# Every weathered surface uses the same three packed maps. Check their actual
# payloads and channel bindings, including tangents on the textured primitives.
def texture_image(slot):
    return doc['textures'][slot['index']]['source']

finishes = set()
for material in doc['materials']:
    pbr = material['pbrMetallicRoughness']
    if 'baseColorTexture' in pbr:
        finishes.add(material['name'])
        color = texture_image(pbr['baseColorTexture'])
        packed = texture_image(pbr['metallicRoughnessTexture'])
        normal = texture_image(material['normalTexture'])
        assert len({color, packed, normal}) == 3
        for i in (color, packed, normal):
            src = doc['images'][i]
            view = doc['bufferViews'][src['bufferView']]
            start = base + view.get('byteOffset', 0)
            assert raw[start:start+8] == b'\x89PNG\r\n\x1a\n'
            assert struct.unpack_from('>II', raw, start+16) == (2048,2048)
assert finishes == {'Pip_'+s for s in ('gunmetal','iron','rubber','copper','repair','porcelain','wrap')}
assert len(doc['images']) == 3
emissive = [mat['name'] for mat in doc['materials'] if any(mat.get('emissiveFactor',[]))]
assert emissive == ['Pip_lamp'], emissive
for mesh in doc['meshes']:
    for primitive in mesh['primitives']:
        if doc['materials'][primitive['material']]['name'] in finishes:
            assert 'TANGENT' in primitive['attributes']

# Blender batches the ear and pin with their matching material on each shin.
# Test the two actual circular end planes of each part in the batched geometry.
def gltf_point(x, y, z):
    return np.array([x,z,-y])

end_planes = 0
for side,sign in [('L',1),('R',-1)]:
    knee = gltf_point(sign*.117,-.054,.344)
    ankle = gltf_point(sign*.134,.024,.084)
    mesh = next(m for m in doc['meshes'] if m['name']=='Knee'+side+' casting')
    for eye,along in [(gltf_point(sign*.118,-.023,.308),.13),(gltf_point(sign*.138,.049,.112),.89)]:
        center = knee+(ankle-knee)*along
        across = gltf_point(.010,0,0)
        for a,b,radius,material in [(center,eye,.009,'Pip_gunmetal'),(eye-across,eye+across,.008,'Pip_iron')]:
            axis = (b-a)/np.linalg.norm(b-a)
            pos = np.concatenate([vecs(prim['attributes']['POSITION']) for prim in mesh['primitives']
                                  if doc['materials'][prim['material']]['name']==material])
            for endpoint in (a,b):
                delta = pos+knee-endpoint
                distance = delta@axis
                radius_at = np.linalg.norm(delta-distance[:,None]*axis,axis=1)
                ring = delta[(np.abs(distance)<.00012) & (radius_at>radius*.55) & (radius_at<radius*1.03)]
                assert len(np.unique(ring.round(5),axis=0)) >= 8, (side,material,endpoint)
                end_planes += 1
report=dict(standingMetres=stand,foldedMetres=fold,triangles=triangles,rigidMeshes=len(doc['meshes']),
            jointMarkers=sum('mesh' not in n for n in nodes),materials=len(doc['materials']),embeddedFinishes=len(doc['images']),
            firstStandPoseSamples=len(rising),shinMountEndPlanes=end_planes)
print(json.dumps(report,indent=2))
