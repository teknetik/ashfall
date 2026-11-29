"""Align source controls with nose-X / driver-left-Y and native positive-right steering."""
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'source'))
import export_hauler
export_hauler.apply_pose(export_hauler.pose(1),1)
changed=[]
for key in ['FL','FR']:
    o=bpy.data.objects['RH_steer_'+key]
    f=next(f for f in o.animation_data.drivers if f.data_path=='rotation_euler' and f.array_index==2)
    if not f.driver.expression.strip().startswith('atan('):raise RuntimeError(('Unexpected steering expression',f.driver.expression))
    f.driver.expression='-('+f.driver.expression.strip()+')';changed.append(o.name)
o=bpy.data.objects['RH_steering_wheel']
for f in o.animation_data.drivers:
    if f.data_path=='rotation_quaternion' and f.array_index in [1,3]:f.driver.expression='-('+f.driver.expression.strip()+')'
for key in ['FL','FR','ML','MR','RL','RR']:
    o=bpy.data.objects['RH_wheel_'+key];f=next(f for f in o.animation_data.drivers if f.data_path=='rotation_euler' and f.array_index==1);f.driver.expression='-('+f.driver.expression.strip()+')'
p=ROOT/'review/rig-contract.json';r=json.loads(p.read_text());r['controls']['steering']['description']='Positive driver-right (+Y); source front yaw -Z; clockwise hand wheel viewed from driver';p.write_text(json.dumps(r,indent=2))
export_hauler.apply_pose(export_hauler.pose(1),1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
print('RH_SOURCE_AXES_CORRECTED',changed,flush=True)
