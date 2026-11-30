"""Actual exported four-influence GLB weights, topology and required-joint check; no DCC."""
from pathlib import Path
import json,struct,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'karaveen_dock_workers_20261128/source'))
import inspect_glb
inspect_glb.REQUIRED=[{'Neck':'neck','Spine':'Spine02','Spine1':'Spine01','Spine2':'Spine'}.get(n,n) for n in inspect_glb.REQUIRED]
audit=inspect_glb.audit
H=Path(__file__).resolve().parent
FMT={5121:('B',1),5123:('H',2),5125:('I',4),5126:('f',4)}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def read(path):
    raw=path.read_bytes();l=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+l]);start=20+l
    n=struct.unpack_from('<I',raw,start)[0];return d,raw[start+8:start+8+n]
def acc(d,b,i):
    a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];fmt,size=FMT[a['componentType']];n=WIDTH[a['type']]
    stride=v.get('byteStride',size*n);start=v.get('byteOffset',0)+a.get('byteOffset',0)
    scale=255 if a['componentType']==5121 else 65535 if a['componentType']==5123 else 1
    for j in range(a['count']):
        row=struct.unpack_from('<'+fmt*n,b,start+j*stride)
        yield tuple(x/scale for x in row) if a.get('normalized') else row
def run(name):
    path=H/'runtime'/name/'rigged_fixed.glb';d,b=read(path);report=audit(path)
    weights=[];bad=[];maxinf=0;maxsumerr=0.;maxjoint=0
    for m in d['meshes']:
        for p in m['primitives']:
            attrs=p['attributes'];assert 'JOINTS_1' not in attrs and 'WEIGHTS_1' not in attrs
            for i,(w,j) in enumerate(zip(acc(d,b,attrs['WEIGHTS_0']),acc(d,b,attrs['JOINTS_0']))):
                maxinf=max(maxinf,sum(x>1e-7 for x in w));maxsumerr=max(maxsumerr,abs(sum(w)-1));maxjoint=max(maxjoint,max(j))
                if any(not math.isfinite(x) or x<0 for x in w) or abs(sum(w)-1)>.0002:bad.append(i)
    report.update(max_influences=maxinf,max_weight_sum_error=maxsumerr,max_joint_index=maxjoint,bad_weight_vertices=len(bad))
    report['passed']=report['passed'] and maxinf<=4 and maxsumerr<.0002 and maxjoint<52 and not bad and len(d['meshes'])==2
    (H/'runtime'/name/'runtime-check.json').write_text(json.dumps(report,indent=2))
    assert report['passed'],report
    print('RUNTIME_GLB_PASS',name,report['triangles'],'triangles,52 joints, max4 influences, max sum error',maxsumerr)
if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
