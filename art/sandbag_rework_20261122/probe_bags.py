"""Show what each baked-bag piece looks like with the bags marked, then removed.  blender.sh probe_bags.py"""
import bpy, os, math
from mathutils import Vector
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(H, '../../unity/AthenHill/Assets/AthenHill/Art/')
R = 'TrainingRange/Structures/TR_'
ITEMS = [('bastion_n', 'WardLife/Models/WL_GateBastionN_LOD1', ''), ('bastion_s', 'WardLife/Models/WL_GateBastionS_LOD1', ''),
         ('breach', 'PerimeterWalls/Models/PW_BW_LOD1', 'PW_BW_breach_5p00'), ('collapse', 'PerimeterWalls/Models/PW_BW_LOD1', 'PW_BW_collapse_5p00'),
         ('blast', R + 'BlastWall', 'LOD0'), ('barricade', R + 'CoverBarricade', 'LOD0'), ('bench', R + 'ShootingBench', 'LOD0'),
         ('gate', R + 'LaneGate', 'LOD0'), ('frame', R + 'DroidFrame', 'LOD0'), ('revetment', R + 'Revetment', 'LOD0'),
         ('dish', 'Rooftops/Models/RT_Dish_LOD1', ''), ('sail', 'ShadeSails/Models/SS_Apron_Rig_LOD1', ''),
         ('tower2', 'WardBuildings/Models/Watchtower2_LOD1', '')]
os.makedirs(H + '/review/probe', exist_ok=True)
for key, path, flt in ITEMS:
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 6; s.render.threads_mode = 'FIXED'; s.render.threads = 8
    s.view_settings.view_transform = 'Standard'; s.render.resolution_x, s.render.resolution_y = 560, 400
    bpy.ops.import_scene.gltf(filepath=A + path + '.glb'); bpy.context.view_layer.update()
    ms = []
    for o in list(s.objects):
        if o.type != 'MESH': continue
        if flt and (flt not in o.name or (flt == 'LOD0' and '.001' in o.name)): bpy.data.objects.remove(o)
        else: ms.append(o)
    def mat(c, hidden=False):
        m = bpy.data.materials.new('m'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
        n = t.nodes.new('ShaderNodeBsdfTransparent' if hidden else 'ShaderNodeBsdfDiffuse'); n.inputs[0].default_value = c
        t.links.new(n.outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); return m
    clay, red, gone = mat((.5, .5, .48, 1)), mat((.75, .05, .03, 1)), mat((1, 1, 1, 1), True)
    slots = []; pts = []
    for o in ms:
        bag = [bool(m.material and ('Hessian' in m.material.name or 'SD_Sack' in m.material.name)) for m in o.material_slots]
        o.data = o.data.copy()
        for i, b in enumerate(bag):
            o.data.materials[i] = red if b else clay
            if b: slots.append((o.data, i))
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts: continue
    lo = Vector(map(min, zip(*pts))); hi = Vector(map(max, zip(*pts))); mid = (lo + hi) / 2
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .45, .6, 1)
    d = bpy.data.lights.new('s', 'SUN'); d.energy = 2.5; o = bpy.data.objects.new('s', d); s.collection.objects.link(o); o.rotation_euler = (.7, .2, .5)
    cd = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cd); s.collection.objects.link(c); s.camera = c; cd.lens = 45
    for view, v in (('a', Vector((.45, -1, .42))), ('b', Vector((-.5, 1, .5)))):
        c.location = mid + v.normalized() * (hi - lo).length * 1.12; c.rotation_euler = (mid - c.location).to_track_quat('-Z', 'Y').to_euler()
        for state in ('marked', 'removed'):
            for me, i in slots: me.materials[i] = red if state == 'marked' else gone
            s.render.filepath = f'{H}/review/probe/{key}_{view}_{state}.png'; bpy.ops.render.render(write_still=True)
