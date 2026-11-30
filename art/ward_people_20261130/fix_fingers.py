"""Repair isolated provider fingertip vertices incorrectly weighted to Hips."""
from pathlib import Path
import json
import struct
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'karaveen_dock_workers_20261128/source'))
from check_runtime_glb import read,acc

for name in ('seed_sorter','water_tender'):
    path=HERE/'runtime'/name/'rigged_fixed.glb'
    original=path.with_name('before-finger-fix.glb')
    if not original.exists():original.write_bytes(path.read_bytes())
    data,blob=read(original)
    binary=bytearray(blob)
    joints=data['skins'][0]['joints']
    names=[data['nodes'][n]['name'] for n in joints]
    mapping={i:names.index(side+'Hand') for i,bone in enumerate(names) for side in ('Left','Right') if bone.startswith(side+'Hand') and bone!=side+'Hand'}
    changed=0
    for mesh in data['meshes']:
        for primitive in mesh['primitives']:
            attrs=primitive['attributes']
            ja=data['accessors'][attrs['JOINTS_0']]
            wa=data['accessors'][attrs['WEIGHTS_0']]
            assert ja['componentType'] in (5121,5123) and wa['componentType']==5126
            joint_size=1 if ja['componentType']==5121 else 2
            joint_format='<4B' if joint_size==1 else '<4H'
            jv=data['bufferViews'][ja['bufferView']]
            wv=data['bufferViews'][wa['bufferView']]
            joint_rows=np.array(list(acc(data,blob,attrs['JOINTS_0'])),dtype=int)
            weight_rows=np.array(list(acc(data,blob,attrs['WEIGHTS_0'])))
            positions=np.array(list(acc(data,blob,attrs['POSITION'])))
            faces=np.array(list(acc(data,blob,primitive['indices'])),dtype=int).reshape(-1,3)
            hips=names.index('Hips')
            candidates=np.where((np.sum(weight_rows*(joint_rows==hips),axis=1)>.01)&(np.abs(positions[:,0])>.3))[0]
            all_hand=np.where(np.sum(weight_rows*np.isin(joint_rows,list(mapping)),axis=1)>.9)[0]
            for i in candidates:
                nearest=all_hand[np.argmin(np.linalg.norm(positions[all_hand]-positions[i],axis=1))]
                if np.linalg.norm(positions[nearest]-positions[i])>.03:continue
                struct.pack_into(joint_format,binary,jv.get('byteOffset',0)+ja.get('byteOffset',0)+i*jv.get('byteStride',4*joint_size),*joint_rows[nearest])
                struct.pack_into('<4f',binary,wv.get('byteOffset',0)+wa.get('byteOffset',0)+i*wv.get('byteStride',16),*weight_rows[nearest])
                changed+=1
    encoded=json.dumps(data,separators=(',',':')).encode();encoded+=b' '*((-len(encoded))%4)
    path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(encoded)+len(binary))+struct.pack('<I4s',len(encoded),b'JSON')+encoded+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
    (path.parent/'finger-fix.json').write_text(json.dumps({'changedVertices':changed,'sourcePreserved':True,'fingerBonesPreserved':True,'derivedFingerMotion':'Original finger animation retained; isolated Hips-weighted fingertip vertices inherit adjacent finger skin weights','visualReview':'Software posed-mesh review required'},indent=2))
    print(name,changed,'derived hand vertices corrected')
