"""Bounded geometry checks of actual authored mechanisms; CPU BVH, no render.
Scope: selected service/steering clearances, not a whole-machine collision certificate.
"""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
root=bpy.data.objects['YM_ROOT'];scene=bpy.context.scene
objects=[o for o in bpy.data.collections['Karaveen Yard Mule 20261128'].all_objects if o.type=='MESH']
def snapshot(o):
    dep=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dep);me=ev.to_mesh()
    vv=[ev.matrix_world@v.co for v in me.vertices];pp=[list(p.vertices) for p in me.polygons]
    bbox=([min(v[i] for v in vv) for i in range(3)],[max(v[i] for v in vv) for i in range(3)])
    tree=BVHTree.FromPolygons(vv,pp,all_triangles=False,epsilon=.00005);ev.to_mesh_clear()
    return bbox,tree
def intersects(a,b):
    if any(a[0][1][i]<b[0][0][i] or b[0][1][i]<a[0][0][i] for i in range(3)):return False
    return bool(a[1].overlap(b[1]))
def settle(values):
    for k,v in values.items():root[k]=v
    root.update_tag();scene.frame_set(scene.frame_current);bpy.context.view_layer.update()
def sweep(name,values,moving,obstacles):
    hits=[];n=0
    for i,v in enumerate(values):
        settle(v);a=[(o.name,snapshot(o)) for o in moving];b=[(o.name,snapshot(o)) for o in obstacles]
        for an,aa in a:
            for bn,bb in b:
                if intersects(aa,bb):hits.append({'sample':i,'controls':v,'a':an,'b':bn})
        n+=1
    return {'name':name,'samples':n,'moving_meshes':len(moving),'obstacle_meshes':len(obstacles),'overlaps':hits,'passed':not hits}
def main():
    action=root.animation_data.action;root.animation_data.action=None
    originals={k:root[k] for k in root.keys() if isinstance(root[k],float)}
    base={k:(.5 if k=='steering' or k.startswith('suspension_') else 0.) for k in originals}
    try:
        for o in bpy.data.collections['Karaveen Yard Mule 20261128'].all_objects:
            if o.animation_data:
                for f in o.animation_data.drivers:f.driver.expression=f.driver.expression+' '
        settle(base)
        # Confirm genuine response, so disabled/frozen drivers cannot produce false clearance passes.
        responses=[]
        for control,node,path,index,minimum in [
            ('hood_open','YM_nose_service','rotation_euler',1,1.39),
            ('battery_out','YM_power_cassette','location',0,1.39),
            ('tailgate_open','YM_tailgate','rotation_euler',1,1.49),
            ('steering','YM_upright_FL','rotation_euler',2,.7),
            ('steering','YM_steering_input','rotation_quaternion',1,.58),
        ]+[(f'wheel_spin_{k}',f'YM_wheel_{k}','rotation_euler',1,6.28) for k in ['FL','FR','RL','RR']]+[(f'suspension_{k}',f'YM_upright_{k}','location',2,.139) for k in ['FL','FR','RL','RR']]:
            settle({**base,control:0.});a=getattr(bpy.data.objects[node],path)[index]
            settle({**base,control:1.});b=getattr(bpy.data.objects[node],path)[index]
            responses.append({'control':control,'start':a,'end':b,'delta':abs(b-a),'minimum':minimum,'passed':abs(b-a)>=minimum})
        settle(base)
        hood=[o for o in objects if o['component_id']=='nose_service']
        obstacles=[o for o in objects if o['component_id'] in ['controller','operator','steering_input','chassis']]
        results=[sweep('hood_vs_electronics_operator_chassis',[{**base,'hood_open':i/20} for i in range(21)],hood,obstacles)]
        settle(base)
        pack=[o for o in objects if o['component_id']=='power_cassette']
        fixed=[o for o in objects if o['component_id'] in ['chassis','cargo_bed','operator'] or o.name.startswith(('RL_tyre','RR_tyre'))]
        results.append(sweep('rear_pack_extraction_vs_structure',[{**base,'battery_out':i/20} for i in range(21)],pack,fixed))
        settle(base)
        tyres=[o for o in objects if o.name.startswith(('FL_tyre','FR_tyre','FL_tread','FR_tread'))]
        # Fixed reinforced towers/pivot bushes intentionally excluded: source joints seat there.
        fixed=[o for o in objects if o['component_id'] in ['chassis','controller','operator','nose_service']]
        values=[{**base,'steering':i/8,'suspension_FL':t,'suspension_FR':u} for i in range(9) for t in [0.,.5,1.] for u in [0.,.5,1.]]
        results.append(sweep('front_tyres_steering_and_travel_vs_structure',values,tyres,fixed))
        rear=[o for o in objects if o.name.startswith(('RL_tyre','RR_tyre','RL_tread','RR_tread'))]
        rear_fixed=[o for o in objects if o['component_id'] in ['chassis','cargo_bed','operator','power_cassette','tailgate']]
        results.append(sweep('rear_tyres_travel_vs_structure',[{**base,'suspension_RL':t,'suspension_RR':u} for t in [0.,.5,1.] for u in [0.,.5,1.]],rear,rear_fixed))
        gate=[o for o in objects if o['component_id']=='tailgate']
        gate_fixed=[o for o in objects if o['component_id'] in ['cargo_bed','cargo','chassis']]
        results.append(sweep('tailgate_vs_bed_and_cargo',[{**base,'tailgate_open':i/20} for i in range(21)],gate,gate_fixed))
        dampers=[]
        for key in ['FL','FR','RL','RR']:
            rod=bpy.data.objects[key+'_shock_rod'];body=bpy.data.objects[key+'_shock_body']
            rod_length=max(c[2] for c in rod.bound_box)-min(c[2] for c in rod.bound_box)
            body_length=max(c[2] for c in body.bound_box)-min(c[2] for c in body.bound_box)
            for t in [0.,.25,.5,.75,1.]:
                settle({**base,'suspension_'+key:t})
                separation=(rod.matrix_world.translation-body.matrix_world.translation).length
                rod_top_clearance=separation-rod_length
                overlap=rod_length+body_length-separation
                direction=(body.matrix_world.translation-rod.matrix_world.translation).normalized()
                aim=rod.matrix_world.to_3x3().col[2].normalized().dot(direction)
                dampers.append({'corner':key,'control':t,'overlap_m':overlap,'top_clearance_m':rod_top_clearance,'axis_dot':aim,'passed':overlap>.02 and rod_top_clearance>.02 and aim>.999})
        allfinite=all(all(math.isfinite(c) for c in v.co) for o in objects for v in o.data.vertices)
        uv=all(o.data.uv_layers.active is not None for o in objects)
        drivers=[f for o in bpy.data.collections['Karaveen Yard Mule 20261128'].all_objects if o.animation_data for f in o.animation_data.drivers]
        valid=all(f.driver.is_valid for f in drivers)
        report={'finite_geometry':allfinite,'all_meshes_uv_mapped':uv,'all_drivers_valid':valid,'driver_count':len(drivers),'control_responses':responses,'damper_checks':dampers,'sweeps':results,'passed':allfinite and uv and valid and all(r['passed'] for r in results) and all(r['passed'] for r in responses) and all(r['passed'] for r in dampers),'limits':'Discrete surface intersection samples. Does not detect every containment/contact, between-sample collision or all wheel/hub/fastener interfaces. Tyre checks use selected body obstacles; joints are designed contact.'}
        (ROOT/'review/mechanical-check.json').write_text(json.dumps(report,indent=2))
        print('YM_MECHANICAL_CHECK',json.dumps({'passed':report['passed'],'driver_count':len(drivers),'drivers_valid':valid,'responses_failed':[r for r in responses if not r['passed']],'damper_failures':[r for r in dampers if not r['passed']],'sweeps':[{'name':r['name'],'samples':r['samples'],'hits':len(r['overlaps']),'examples':r['overlaps'][:3]} for r in results]}))
    finally:
        settle(originals);root.animation_data.action=action;scene.frame_set(1)

if __name__=='__main__':main()
