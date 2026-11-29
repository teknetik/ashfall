"""Skinning check: a rig's own clip GLB posed at fractions of its length, rendered front-on (Cycles CPU, grey).
blender.sh pose_check.py -- clip.glb out_prefix [fractions=0,.25,.5,.75]"""
import bpy, sys
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
fr = [float(x) for x in (a[2] if len(a) > 2 else '0,.25,.5,.75').split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0], merge_vertices=True, bone_heuristic='BLENDER')
s = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in bpy.data.objects:
    if o.type == 'MESH' and o is not me: o.hide_render = True
act = arm.animation_data.action
if len(a) > 3:     # pose a built file with that clip
    for o in list(bpy.data.objects): o.hide_render = True
    act.use_fake_user = True
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=a[3], bone_heuristic='BLENDER')
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == 'ARMATURE'); me = next(o for o in new if o.type == 'MESH' and o.name.startswith('char1') and 'lod1' not in o.name)
    for o in new: o.hide_render = o.type == 'MESH' and o is not me
    arm.animation_data_create(); arm.animation_data.action = act
    if getattr(act, 'slots', None): arm.animation_data.action_slot = act.slots[0]
f0, f1 = act.frame_range
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 8; s.render.threads_mode='FIXED'; s.render.threads=6; s.cycles.use_denoising = False
s.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = .5
w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .65, .7, 1); s.world = w
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.collection.objects.link(sun); sun.data.energy = 2.4; sun.rotation_euler = (1, 0, -.5)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'
s.render.resolution_x = 500; s.render.resolution_y = 700
for i, f in enumerate(fr):
    s.frame_set(int(f0 + (f1 - f0) * f)); bpy.context.view_layer.update()
    ev = me.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.array([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices]); lo, hi = co.min(0), co.max(0); h = hi[2] - lo[2]
    t = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + h * .5))
    cam.location = t + Vector((.35, -1, 0)).normalized() * h * 3; cam.data.ortho_scale = h * 1.18
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = f'{a[1]}_{i}.png'; bpy.ops.render.render(write_still=True)
