import bpy,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'source'))
import importlib,export_hauler
importlib.reload(export_hauler)
from export_hauler import apply_pose
controls=json.loads((ROOT/'review/rig-contract.json').read_text())['controls'];neutral={k:v['default'] for k,v in controls.items()}
c=bpy.data.collections['Road Hauler 02']
def snap(o):
 v=[o.matrix_world@x.co for x in o.data.vertices];f=[tuple(p.vertices) for p in o.data.polygons]
 return ([min(x[i] for x in v) for i in range(3)],[max(x[i] for x in v) for i in range(3)]),BVHTree.FromPolygons(v,f)
def pairs(cid,obstacles,pose):
 p=dict(neutral);p.update(pose);apply_pose(p)
 a=[o for o in bpy.data.objects['RH_'+cid].children_recursive if o.type=='MESH']
 b=[o for o in c.objects if o.type=='MESH' and o.get('component_id') in obstacles]
 sa={o.name:snap(o) for o in a};sb={o.name:snap(o) for o in b};hits=[]
 for an,(ab,at) in sa.items():
  for bn,(bb,bt) in sb.items():
   if all(ab[0][i]<=bb[1][i] and bb[0][i]<=ab[1][i] for i in range(3)) and at.overlap(bt):hits.append((an,bn))
 return hits
report={
 'rear_neutral':pairs('wheel_ML',['chassis','front_fenders','rear_fenders_M','rear_fenders_R','cargo_deck','cab_tilt','cab_mounts','power_core'],{}),
 'rear_bump':pairs('wheel_ML',['chassis','front_fenders','rear_fenders_M','rear_fenders_R','cargo_deck','cab_tilt','cab_mounts','power_core'],{'travel_ML':.09}),
 'front_full_lock':pairs('wheel_FL',['chassis','front_fenders','rear_fenders_M','rear_fenders_R','cargo_deck','cab_tilt','cab_mounts','power_core'],{'steering':-1,'travel_FL':.09}),
 'cab_neutral':pairs('cab_tilt',['power_core','cargo_deck','chassis','rear_fenders_M','rear_fenders_R'],{}),
 'power_neutral':pairs('power_cassette',['power_core','cargo_deck','chassis','front_fenders','rear_fenders_M','rear_fenders_R'],{'service_left':1}),
 'power_half':pairs('power_cassette',['power_core','cargo_deck','chassis','front_fenders','rear_fenders_M','rear_fenders_R'],{'power_out':.5,'service_left':1}),
 'tank_neutral':pairs('tank_pallet',['case_0','case_1','case_2','case_3','tied_load'],{}),
 'tailgate_neutral':pairs('tailgate',['tank_pallet','rear_lights'],{})}
(ROOT/'review/collision-pairs.json').write_text(json.dumps(report,indent=2))
for k,v in report.items():print(k,len(v),json.dumps(v[:35]))
apply_pose(neutral)
