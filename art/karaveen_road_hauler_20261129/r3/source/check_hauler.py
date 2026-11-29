"""Source control and declared geometric sweeps. Retain every failure in JSON.
Discrete triangle-surface intersections are not continuous collision certification.
"""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'source'))
import importlib,export_hauler
importlib.reload(export_hauler)
from export_hauler import apply_pose, pose, bounds
source=bpy.data.scenes['RH_SOURCE'];bpy.context.window.scene=source
col=bpy.data.collections['Road Hauler 02'];root=bpy.data.objects['RH_ROOT']
controls=json.loads((ROOT/'review/rig-contract.json').read_text())['controls']
neutral={k:v['default'] for k,v in controls.items()}
report={'controls':[],'wheel_sweeps':[],'damper_checks':[],'rigid_link_checks':[],'service_sweeps':[],'failures':[],'limitations':'Discrete mesh-surface intersections and control responses; intended joints/fasteners excluded explicitly, enclosure containment not exhaustively certified. Unity route, physics, character, materials and gameplay untested.'}

def bvh(objects):
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();vs=[];fs=[]
    for o in objects:
        if o.type!='MESH':continue
        ev=o.evaluated_get(dg);mesh=ev.to_mesh();xf=ev.matrix_world;offset=len(vs)
        vs.extend(xf@v.co for v in mesh.vertices)
        fs.extend(tuple(offset+i for i in p.vertices) for p in mesh.polygons)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs,all_triangles=False) if fs else None

def descendants(cid):
    o=bpy.data.objects['RH_'+cid]
    return [x for x in o.children_recursive if x.type=='MESH']

apply_pose(neutral)
report['steering_geometry']=[]
rear_x=sum(bpy.data.objects['RH_steer_'+k].matrix_world.translation.x for k in ['ML','MR','RL','RR'])/4
for value in [-1,-.3,.3,1]:
    p=dict(neutral);p['steering']=value;apply_pose(p);centres=[];angles=[];directions=[]
    for key in ['FL','FR']:
        o=bpy.data.objects['RH_steer_'+key];hub=o.matrix_world.translation;forward=(o.matrix_world.to_3x3()@Vector((-1,0,0))).normalized()
        centres.append(hub.y+(rear_x-hub.x)*(-forward.x)/forward.y);angles.append(abs(math.atan2(forward.y,-forward.x)));directions.append(forward.y*value>0)
    ok=all(directions) and abs(centres[0]-centres[1])<1e-4 and centres[0]*value>0 and (angles[1]>angles[0] if value>0 else angles[0]>angles[1])
    report['steering_geometry'].append({'control':value,'tandem_x':rear_x,'turn_centre_y':centres,'angles_rad':angles,'passed':ok})
    if not ok:report['failures'].append('Front wheel planes do not share the correct tandem turning centre: '+str(value))
apply_pose(neutral)
driven=[o for o in col.objects if o.animation_data and o.animation_data.drivers or o.constraints]
before={o.name:o.matrix_world.copy() for o in driven}
for name,info in controls.items():
    trial=dict(neutral);trial[name]=info['max'] if not name.startswith('spin_') else .25
    apply_pose(trial)
    changed=[]
    for o in driven:
        a=before[o.name];b=o.matrix_world
        delta=max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
        if delta>1e-5:changed.append(o.name)
    ok=bool(changed);report['controls'].append({'control':name,'value':trial[name],'changed_nodes':changed,'passed':ok})
    if not ok:report['failures'].append('No response: '+name)
    apply_pose(neutral)
invalid=[o.name+':'+f.data_path for o in col.objects if o.animation_data for f in o.animation_data.drivers if not f.is_valid]
report['invalid_drivers']=invalid
report['driver_count']=sum(len(o.animation_data.drivers) for o in col.objects if o.animation_data)
report['failures'].extend('Invalid driver '+n for n in invalid)

# Wheel-vs-body sweep includes the entire wheel assembly, body/cab/steps/skid/deck.
# Suspension hubs, axle halfshafts, moving dampers and intended wheel fasteners excluded.
fixed_cids=['chassis','front_fenders','rear_fenders_M','rear_fenders_R','cargo_deck','cab_tilt','cab_mounts','power_core']
fixed=[o for o in col.objects if o.type=='MESH' and o.get('component_id') in fixed_cids]
fixedtree=bvh(fixed)
for key in ['FL','FR','ML','MR','RL','RR']:
    for travel in [-.09,0,.09]:
        for steer in [-1,-.5,0,.5,1] if key.startswith('F') else [0]:
            p=dict(neutral);p['travel_'+key]=travel;p['steering']=steer;apply_pose(p)
            moving=bvh(descendants('wheel_'+key));pairs=moving.overlap(fixedtree)
            rec={'corner':key,'travel_m':travel,'steering':steer,'surface_intersections':len(pairs),'passed':not pairs};report['wheel_sweeps'].append(rec)
            if pairs:report['failures'].append(f'Wheel-body collision {key} travel={travel} steering={steer} pairs={len(pairs)}')
    for travel in [-.09,0,.09]:
        p=dict(neutral);p['travel_'+key]=travel;apply_pose(p)
        top=bpy.data.objects['RH_shock_top_'+key].matrix_world.translation;foot=bpy.data.objects['RH_shock_foot_'+key].matrix_world.translation
        distance=(top-foot).length
        # Body .331m + rod .465m => overlap stays positive, with no fully bottomed telescoping pair.
        overlap=math.hypot(.14,.30)+math.hypot(.15,.44)-distance
        ok=.04<overlap<.36
        report['damper_checks'].append({'corner':key,'travel_m':travel,'mount_distance_m':distance,'engagement_m':overlap,'passed':ok})
        if not ok:report['failures'].append(f'Damper engagement {key} {travel}: {overlap}')
        for level,z in [('lower',.68),('upper',.96)]:
            for dx in [-.25,.25]:
                target=bpy.data.objects['RH_link_end_'+level+'_'+key+str(dx)]
                start=Vector(({'F':-2.65,'M':1.9,'R':3.35}[key[0]]+dx,(-1 if key[1]=='L' else 1)*.55,z))
                distance=(target.matrix_world.translation-start).length;error=abs(distance-math.hypot(.25,.38));ok=error<1e-5
                report['rigid_link_checks'].append({'corner':key,'level':level,'dx':dx,'travel_m':travel,'length_m':distance,'error_m':error,'passed':ok})
                if not ok:report['failures'].append(f'Rigid arm length changed {key} {level} {dx}: {error}')
apply_pose(neutral)

# Service motion against explicitly named unrelated assemblies; intended hinge/seat/socket contacts excluded.
service_cases=[
 ('door_left','door_L',['power_core','cargo_deck','chassis','cab_mounts'],{}),
 ('door_right','door_R',['power_core','cargo_deck','chassis','cab_mounts'],{}),
 ('cab_tilt','cab_tilt',['power_core','cargo_deck','chassis','rear_fenders_M','rear_fenders_R']+['wheel_'+k for k in ['FL','FR','ML','MR','RL','RR']],{}),
 ('power_out','power_cassette',['power_core','cargo_deck','chassis','front_fenders','rear_fenders_M','rear_fenders_R'],{'service_left':1}),
 ('tank_lift','tank_pallet',['case_0','case_1','case_2','case_3','tied_load'],{}),
 ('tailgate','tailgate',['tank_pallet','rear_lights'],{}),
 ('service_left','service_panel_L',['cab_tilt','cargo_deck'],{}),
 ('service_right','service_panel_R',['cab_tilt','cargo_deck'],{})]
for control,cid,obstacles,prereq in service_cases:
    for step in range(11):
        p=dict(neutral);p.update(prereq);p[control]=step/10;apply_pose(p)
        moving=bvh(descendants(cid));fixed=bvh([o for o in col.objects if o.type=='MESH' and o.get('component_id') in obstacles])
        pairs=moving.overlap(fixed) if moving and fixed else []
        rec={'control':control,'value':step/10,'obstacle_components':obstacles,'surface_intersections':len(pairs),'passed':not pairs};report['service_sweeps'].append(rec)
        if pairs:report['failures'].append(f'Service collision {control} value={step/10} pairs={len(pairs)}')
apply_pose(neutral)
report['source_bounds']=bounds(col.objects)
report['source_filepath']=bpy.data.filepath
report['source_action_linked']=bool(root.animation_data and root.animation_data.action)
report['finite_geometry']=all(all(math.isfinite(v) for v in vert.co) for o in col.objects if o.type=='MESH' for vert in o.data.vertices)
report['all_meshes_uv']=all(bool(o.data.uv_layers.active) for o in col.objects if o.type=='MESH')
if not report['finite_geometry']:report['failures'].append('Non-finite geometry')
if not report['all_meshes_uv']:report['failures'].append('Missing UVs')
report['passed']=not report['failures'] and not report['source_action_linked']
(ROOT/'review/mechanical-check.json').write_text(json.dumps(report,indent=2))
print('RH_MECHANICAL_CHECK',json.dumps({'passed':report['passed'],'controls':len(report['controls']),'drivers':report['driver_count'],'wheel_sweeps':len(report['wheel_sweeps']),'damper_checks':len(report['damper_checks']),'service_sweeps':len(report['service_sweeps']),'failures':report['failures']}),flush=True)
