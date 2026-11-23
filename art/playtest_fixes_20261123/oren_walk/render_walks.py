"""Oren walk candidates on his own body: each clip GLB's action on rigged_fixed.glb, side view at six phases of the cycle
(and a front three-quarter at one), Cycles CPU. blender.sh render_walks.py -- unused out_dir label=skinned_clip.glb ... (retarget.py --body makes them)"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
body, out = a[0], a[1]; os.makedirs(out, exist_ok=True)
for spec in a[2:]:
    label, clip = spec.split('=')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=clip, bone_heuristic='BLENDER')
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); act = arm.animation_data.action
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']; me = max(meshes, key=lambda o: len(o.data.vertices))
    for o in meshes: o.hide_render = o is not me
    s = bpy.context.scene; f0, f1 = act.frame_range; fps = s.render.fps / s.render.fps_base
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 8; s.cycles.use_denoising = False
    s.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[1].default_value = .6; bg.inputs[0].default_value = (.6, .65, .7, 1); s.world = w
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.collection.objects.link(sun); sun.data.energy = 2.4; sun.rotation_euler = (1, 0, -.5)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'
    s.render.resolution_x = 300; s.render.resolution_y = 460
    hips = arm.pose.bones.get('Hips')
    s.frame_set(int(f0)); h0 = (arm.matrix_world @ hips.head).copy(); s.frame_set(int(f1)); h1 = (arm.matrix_world @ hips.head).copy()
    print('CLIP', label, 'frames', f0, f1, 'seconds %.2f' % ((f1 - f0) / fps), 'hips drift', tuple(round(x, 3) for x in (h1 - h0)), 'drift speed %.3f m/s' % ((h1 - h0).length / max(1e-3, (f1 - f0) / fps)), flush=True)
    for i in range(6):
        s.frame_set(int(f0 + (f1 - f0) * i / 6)); bpy.context.view_layer.update()
        ev = me.evaluated_get(bpy.context.evaluated_depsgraph_get())
        co = np.array([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices]); lo, hi = co.min(0), co.max(0); h = hi[2] - lo[2]
        t = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + h * .5))
        views = (('s', Vector((1, 0, 0))),) + ((('q', Vector((.6, -1, 0))),) if i == 0 else ())
        for view, d in views:
            cam.location = t + d.normalized() * 6; cam.data.ortho_scale = 2.1
            cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
            s.render.filepath = f'{out}/{label}_{i}{view}.png'; bpy.ops.render.render(write_still=True)
print('RENDER OK')
