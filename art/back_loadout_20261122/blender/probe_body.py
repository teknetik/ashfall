"""Measure the neutral-pose body and the carrier/vest at the back: per height, the back surface (max y near x=0), the
front, half width, plus joint heights. Usage: blender.sh probe_body.py"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import bpy, json
from mathutils import Vector
H = B.H
arm, body = H.load_hero(); H.set_pose(arm, body, 'neutral')
car = B.load_armour(arm, B.CARRIER); vest = B.load_armour(arm, B.VEST)
bf = B.frozen(body, 'bf'); cf = B.frozen(car, 'cf'); vf = B.frozen(vest, 'vf')
rec = {'joints': {b: [round(x, 4) for x in H.pose_head(arm, b)] for b in ('Hips', 'Spine02', 'Spine01', 'Spine', 'neck', 'Head', 'LeftShoulder', 'LeftArm', 'RightArm', 'LeftUpLeg')}}
rows = []
def ext(o, z, dz=0.01, xs=0.08):
    ws = [v.co for v in o.data.vertices if abs(v.co.z - z) < dz]
    if not ws: return None
    c = [w for w in ws if abs(w.x) < xs]
    return dict(back=round(max((w.y for w in c), default=float('nan')), 4), front=round(min((w.y for w in c), default=float('nan')), 4),
                halfw=round(max(abs(w.x) for w in ws), 4))
for zi in range(80, 172, 4):
    z = zi / 100; rows.append(dict(z=z, body=ext(bf, z), carrier=ext(cf, z), vest=ext(vf, z)))
rec['rows'] = rows
# body torso half width excluding arms: approximate with |x| of vertices weighted to torso bones
B.log(json.dumps(rec['joints']))
for r in rows: B.log(r['z'], r['body'], 'CAR', r['carrier'], 'VEST', r['vest'])
(B.WORK / 'probe_body.json').write_text(json.dumps(rec, indent=1))
