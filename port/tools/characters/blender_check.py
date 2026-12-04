"""Independent import check with Blender's glTF importer (headless, no rendering).
blender.sh blender_check.py -- in.glb out.json
Reports armature bone count, mesh objects, actions with frame ranges, and world joint head positions at the first frame
of each action, converted back to glTF axes (glTF = (x, z, -y) of Blender)."""
import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
probe = ['Hips', 'Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftForeArm', 'neck']
res = {'file': src, 'bones': len(arm.data.bones), 'meshes': [{'name': m.name, 'verts': len(m.data.vertices), 'groups': len(m.vertex_groups),
       'armatureModifier': any(md.type == 'ARMATURE' and md.object == arm for md in m.modifiers), 'materials': [s.material.name for s in m.material_slots if s.material]} for m in meshes],
       'fps': bpy.context.scene.render.fps, 'actions': {}}
if arm.animation_data is None: arm.animation_data_create()
for act in bpy.data.actions:
    arm.animation_data.action = act
    f0, f1 = act.frame_range
    bpy.context.scene.frame_set(int(round(f0)))
    bpy.context.view_layer.update()
    pos = {}
    for n in probe:
        pb = arm.pose.bones.get(n)
        if pb is None: continue
        w = arm.matrix_world @ pb.head
        pos[n] = [round(w.x, 4), round(w.z, 4), round(-w.y, 4)]
    res['actions'][act.name] = {'frameRange': [f0, f1], 'seconds': (f1 - f0) / bpy.context.scene.render.fps, 'fcurves': len(act.fcurves) if hasattr(act, 'fcurves') and act.fcurves is not None else None, 'jointsAtFirstFrame': pos}
json.dump(res, open(out, 'w'), indent=1)
print('BLENDER CHECK OK', len(res['actions']))
