"""Weather the Ward concrete barriers and render them against the sandbag modules.

  blender.sh weather_barriers.py -- [bake] [review]

Writes only to this folder (build/, review/). Sources in Assets are read, never changed.
Colours are scene-linear. The review has a white (0.8) and mid-grey (0.18) card.
"""
import bpy, math, os, sys, json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
WG = os.path.join(HERE, '../../unity/AthenHill/Assets/AthenHill/Art/WestGate')
B = os.path.join(HERE, 'build')
SRC = {'A': ('PH_JerseyBarrierA', 'PH_concrete_road_barrier'), 'B': ('PH_JerseyBarrierB', 'PH_concrete_road_barrier_02')}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.render.threads_mode = 'FIXED'; s.render.threads = 8
    s.view_settings.view_transform = 'Standard'
    return s

def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def load(path):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    ms = [o for o in new if o.type == 'MESH']
    for o in ms:
        m = o.matrix_world.copy(); o.parent = None
        o.data = o.data.copy(); o.data.transform(m); o.matrix_world.identity()
    for o in new:
        if o not in ms: bpy.data.objects.remove(o)
    return sorted(ms, key=tris, reverse=True)

class G:
    def __init__(self, mat):
        mat.use_nodes = True; self.t = mat.node_tree; self.t.nodes.clear()
    def n(self, kind, props=None, **ins):
        n = self.t.nodes.new('ShaderNode' + kind)
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in ins.items(): self.put(n.inputs[int(k[1:]) if k[0] == 'i' and k[1:].isdigit() else k.replace('_', ' ')], v)
        return n
    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, sock)
        else: sock.default_value = v
    def math(self, op, a, b=0.0): return self.n('Math', {'operation': op, 'use_clamp': True}, i0=a, i1=b).outputs[0]
    def ramp(self, x, lo, hi): return self.n('MapRange', None, Value=x, From_Min=lo, From_Max=hi).outputs[0]
    def mix(self, f, a, b): return self.n('Mix', {'data_type': 'RGBA'}, i0=f, i6=a, i7=b).outputs[2]
    def img(self, path, data=False):
        i = bpy.data.images.load(path)
        if data: i.colorspace_settings.name = 'Non-Color'
        return self.n('TexImage', {'image': i})
    def noise(self, co, scale, detail=6.0): return self.n('TexNoise', None, Vector=co, Scale=scale, Detail=detail).outputs[0]

def bake(key):
    s = reset(); s.cycles.samples = 12
    name, tex = SRC[key]
    ms = load(f'{WG}/Props/{name}.glb'); o = ms[0]
    for x in ms[1:]: x.hide_render = True
    P = f'{WG}/Props/Textures/{tex}_'
    mat = bpy.data.materials.new('weather'); g = G(mat)
    base = g.img(P + 'BaseMap.jpg').outputs[0]; mask = g.img(P + 'Mask.png', True)
    geo = g.n('NewGeometry'); co = g.n('TexCoord').outputs['Object']
    z = g.n('SeparateXYZ', None, Vector=co).outputs[2]
    up = g.n('SeparateXYZ', None, Vector=geo.outputs['Normal']).outputs[2]
    big = g.noise(co, 2.2); fine = g.noise(co, 24.0)
    streak = g.noise(g.n('Mapping', None, Vector=co, Scale=(13, 13, .7)).outputs[0], 1.6)
    ao = g.n('AmbientOcclusion', {'samples': 16}, Distance=.14).outputs['AO']
    c = g.mix(g.math('MULTIPLY', g.ramp(big, .35, .7), .45), base, (.20, .15, .105, 1))          # sun-stained cast
    c = g.mix(g.math('MULTIPLY', g.ramp(streak, .54, .72), .5), c, (.055, .042, .032, 1))        # run-off streaks
    c = g.mix(g.math('MULTIPLY', g.ramp(ao, .85, .35), .75), c, (.05, .037, .027, 1))            # grime in recesses
    wear = g.math('MULTIPLY', g.ramp(geo.outputs['Pointiness'], .53, .60), g.ramp(fine, .40, .60))
    c = g.mix(g.math('MULTIPLY', wear, .55), c, (.36, .31, .25, 1))                              # chipped arrises
    top = g.math('MULTIPLY', g.ramp(up, .45, .92), g.ramp(g.math('MULTIPLY', g.math('ADD', big, 0), 1.0), .28, .58))
    wob = g.n('Math', {'operation': 'ADD'}, i0=z, i1=g.n('Math', {'operation': 'MULTIPLY'}, i0=big, i1=.34).outputs[0]).outputs[0]
    foot = g.math('MULTIPLY', g.ramp(wob, .46, .20), g.ramp(fine, .22, .55))
    sand = g.math('MAXIMUM', g.math('MULTIPLY', top, .85), g.math('MULTIPLY', foot, .9))
    c = g.mix(sand, c, g.mix(fine, (.25, .15, .075, 1), (.40, .27, .15, 1)))                     # Berms sand
    rough = g.math('MAXIMUM', g.math('SUBTRACT', 1.0, mask.outputs['Alpha']), g.math('MULTIPLY', sand, .95))
    orm = g.n('CombineColor', None, Red=1.0, Green=rough, Blue=0.0).outputs[0]
    em = g.n('Emission'); g.n('OutputMaterial', None, Surface=em.outputs[0])
    o.data.materials.clear(); o.data.materials.append(mat)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    baked = {}
    for what, sock in (('BaseMap', c), ('ORM', orm)):
        g.put(em.inputs['Color'], sock)
        im = bpy.data.images.new(f'SR_{key}_{what}', 2048, 2048)
        if what == 'ORM': im.colorspace_settings.name = 'Non-Color'
        t = g.n('TexImage', {'image': im}); g.t.nodes.active = t
        bpy.ops.object.bake(type='EMIT', margin=16)
        im.filepath_raw = f'{B}/SR_Barrier{key}_{what}.png'; im.file_format = 'PNG'; im.save()
        baked[what] = im.filepath_raw
    out = bpy.data.materials.new(f'SR_Barrier{key}'); g = G(out)
    sep = g.n('SeparateColor', None, Color=g.img(baked['ORM'], True).outputs[0])
    nm = g.n('NormalMap', None, Color=g.img(P + 'Normal.jpg', True).outputs[0])
    p = g.n('BsdfPrincipled', None, Base_Color=g.img(baked['BaseMap']).outputs[0], Roughness=sep.outputs['Green'], Metallic=sep.outputs['Blue'], Normal=nm.outputs[0])
    g.n('OutputMaterial', None, Surface=p.outputs[0])
    bpy.ops.object.select_all(action='DESELECT')
    for i, x in enumerate(ms):
        x.hide_render = False; x.name = f'SR_Barrier{key}_LOD{i}'
        x.data.materials.clear(); x.data.materials.append(out); x.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{B}/SR_Barrier{key}.glb', use_selection=True, export_image_format='JPEG', export_jpeg_quality=92)
    return {'source': name, 'lod_tris': [tris(x) for x in ms], 'size_m': [round(v, 3) for v in o.dimensions]}

def flat(name, col):
    m = bpy.data.materials.new(name); g = G(m)
    g.n('OutputMaterial', None, Surface=g.n('BsdfPrincipled', None, Base_Color=(*col, 1), Roughness=.95).outputs[0])
    return m

def review():
    s = reset(); s.cycles.samples = 40; s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = 1800, 720
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .68, .80, 1); bg.inputs[1].default_value = .36
    sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 3.3; sd.color = (1, .9, .74); sd.angle = math.radians(.8)
    so = bpy.data.objects.new('sun', sd); s.collection.objects.link(so); so.rotation_euler = (math.radians(43), 0, math.radians(-38))
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(flat('sand', (.27, .17, .09)))
    for x, v in ((-5.3, .8), (-4.8, .18)):
        bpy.ops.mesh.primitive_plane_add(size=.42, location=(x, -1.5, .01)); bpy.context.object.data.materials.append(flat('card', (v, v, v)))
    bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=1.8, location=(-5.2, .3, .9)); bpy.context.object.data.materials.append(flat('man', (.1, .12, .14)))
    hm = bpy.data.materials.new('hessian'); g = G(hm); T = f'{WG}/Textures/WG_Hessian_'
    nm = g.n('NormalMap', None, Color=g.img(T + 'Normal.jpg', True).outputs[0])
    g.n('OutputMaterial', None, Surface=g.n('BsdfPrincipled', None, Base_Color=g.img(T + 'BaseMap.jpg').outputs[0], Roughness=.9, Normal=nm.outputs[0]).outputs[0])
    def place(path, x, y=0., z=0., yaw=0., roll=0., bag=False):
        ms = load(path)
        for m in ms[1:]: bpy.data.objects.remove(m)
        o = ms[0]; o.rotation_mode = 'XYZ'; o.location = (x, y, z); o.rotation_euler = (0, math.radians(roll), math.radians(yaw))
        if bag: o.data.materials.clear(); o.data.materials.append(hm)
        return o
    S = f'{WG}/Structures/WG_Sandbag'; A, BB = f'{B}/SR_BarrierA.glb', f'{B}/SR_BarrierB.glb'
    cd = bpy.data.cameras.new('c'); cd.lens = 42; cam = bpy.data.objects.new('c', cd); s.collection.objects.link(cam); s.camera = cam
    cam.location = (0, -13.2, 2.5); cam.rotation_euler = (Vector((0, 0, .45)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    now = [place(S + 'Wall2mHigh.glb', -3.4, bag=True), place(S + 'Wall2mLow.glb', -.9, bag=True),
           place(S + 'CurveHigh.glb', 1.7, bag=True), place(S + 'Pile.glb', 4.3, bag=True)]
    s.render.filepath = f'{HERE}/review/current.png'; bpy.ops.render.render(write_still=True)
    for o in now: bpy.data.objects.remove(o)
    place(BB, -3.4); place(A, -.9, z=-.33, yaw=4, roll=3)
    place(BB, 1.15, y=.1, yaw=22); place(BB, 2.5, y=-.2, yaw=-38); place(A, 4.3, z=-.45, yaw=-14, roll=13)
    s.render.filepath = f'{HERE}/review/proposed.png'; bpy.ops.render.render(write_still=True)
    cam.location = (-1.3, -3.6, 1.65); cam.rotation_euler = (Vector((-2.2, 0, .4)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 32
    s.render.filepath = f'{HERE}/review/proposed_close.png'; bpy.ops.render.render(write_still=True)

steps = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['bake', 'review']
if 'bake' in steps:
    r = {k: bake(k) for k in SRC}
    json.dump(r, open(f'{B}/manifest.json', 'w'), indent=1); print('BAKED', r)
if 'review' in steps: review()
