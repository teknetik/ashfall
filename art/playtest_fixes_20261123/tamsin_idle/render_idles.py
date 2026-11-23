"""Tamsin idle candidates (copied from torr_idle/render_idles.py): each Meshy clip GLB (with skin) posed at fractions of its length, front three-quarter and side,
Cycles CPU, grey world. blender.sh render_idles.py -- out_dir clip.glb [clip.glb ...]"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
out = a[0]; clips = a[1:]; os.makedirs(out, exist_ok=True)
FR = (0.05, .35, .65)
for path in clips:
    name = os.path.splitext(os.path.basename(path))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path, merge_vertices=True, bone_heuristic='BLENDER')
    s = bpy.context.scene
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
    for o in bpy.data.objects:
        if o.type == 'MESH' and o is not me: o.hide_render = True
    act = arm.animation_data.action; f0, f1 = act.frame_range
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 8; s.cycles.use_denoising = False
    s.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[1].default_value = .6; bg.inputs[0].default_value = (.6, .65, .7, 1); s.world = w
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.collection.objects.link(sun); sun.data.energy = 2.4; sun.rotation_euler = (1, 0, -.5)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'
    s.render.resolution_x = 360; s.render.resolution_y = 520
    print('CLIP', name, 'frames', f0, f1, flush=True)
    for i, f in enumerate(FR):
        s.frame_set(int(f0 + (f1 - f0) * f)); bpy.context.view_layer.update()
        ev = me.evaluated_get(bpy.context.evaluated_depsgraph_get())
        co = np.array([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices]); lo, hi = co.min(0), co.max(0); h = hi[2] - lo[2]
        t = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + h * .5))
        for view, d in (('q', Vector((.45, -1, 0))), ('s', Vector((1, 0, 0)))):
            cam.location = t + d.normalized() * h * 3; cam.data.ortho_scale = h * 1.08
            cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
            s.render.filepath = f'{out}/{name}_{i}{view}.png'; bpy.ops.render.render(write_still=True)
print('RENDER OK')
