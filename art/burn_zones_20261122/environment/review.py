"""Cycles CPU reviews of the exported GLBs, materials.json and the OSL port of the ground shader.

  blender.sh review.py -- [shot ...]      a shot name, a prefix ending in *, or nothing for the whole set
Every frame carries a white (0.9) and a mid-grey (0.18) card at the lower left, at the subject's light.
"""
import sys, json, math, os
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Vector as V
from bz_kit import ART, FIELD, HERE, ZONES, hdir

want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in want
want = [w for w in want if w != 'quick']
OUT = HERE / ('work' if QUICK else 'review')
OUT.mkdir(exist_ok=True)
MATS = json.loads((ART / 'materials.json').read_text())
U = lambda x, y, z: V((-x, -z, y))


def sel(name):
    return not want or any(name == w or (w.endswith('*') and name.startswith(w[:-1])) for w in want)


# ---------------------------------------------------------------- shots, zone offsets: eye x, z -> target x, height, z
EYE = 1.65
SHOTS = []
shot = lambda name, zone, eye, look, lens=24, h=EYE, size=(1280, 720), kind='world', **kw: SHOTS.append(
    dict(name=name, zone=zone, eye=eye, look=look, lens=lens, h=h, size=size, kind=kind, **kw))
c, b = 'cinderline', 'bloomworks'
shot('entry_c_gate_side', c, (26.5, 5.2), (-4, 3.6, 2), 22)
shot('entry_c_west', c, (-25.5, -12.5), (4, 2.6, -8), 22)
shot('entry_c_north', c, (3.5, 25.0), (-3, 3.4, -2), 22)
shot('entry_b_trail_side', b, (27.0, 15.5), (0, 4.4, 4), 22)
shot('entry_b_south', b, (4.5, -30), (1, 4.0, 2), 22)
shot('entry_b_west', b, (-29.5, .5), (2, 4.0, 4), 22)
shot('hero_flare_3m', c, (-8.6, 12.2), (-12.2, 3.6, 13.1), 18)
shot('hero_flare_full', c, (2.5, 3.0), (-11.4, 8.5, 12.6), 20)
shot('hero_tower_3m', b, (5.5, 12.4), (7.4, 4.8, 18.5), 18)
shot('hero_tower_full', b, (-4.5, 8.5), (7, 7.2, 17.5), 20)
shot('hero_vat_3m', b, (-4.3, -.6), (-.2, 2.4, 2.7), 22)
shot('hero_vat_south', b, (3.0, -4.6), (-.3, 3.0, 2.8), 20)
shot('hero_tanks_3m', b, (11.0, -11.6), (15.8, 2.0, -14.8), 20)
shot('haz_c_rupture', c, (-4.2, -13.2), (2.0, 1.9, -15.6), 22)
shot('haz_c_jet', c, (13.5, -12.0), (5, 1.6, -14.6), 22)
shot('haz_c_embers', c, (5.6, 12.4), (9, .4, 15.2), 26)
shot('haz_c_sump', c, (4.6, 2.6), (-1.4, .4, .4), 26)
shot('haz_c_seep', c, (-11.8, 1.2), (-17.6, .4, -3.6), 26)
shot('haz_c_span', c, (2.0, .9), (2.4, 2.7, 8), 24)
shot('haz_c_roof', c, (-2.0, -2.2), (-9.2, 3.4, -6.4), 22)
shot('haz_b_bands_12m', b, (-13.2, -2.5), (-1.0, .7, 1.4), 26)
shot('haz_b_pit', b, (17.5, 12.3), (11.6, .3, 7.8), 26)
shot('haz_b_jet', b, (5.0, -22.6), (11, 1.2, -18.6), 24)
shot('haz_b_span', b, (-2.0, -19.5), (-1.6, 2.7, -12), 24)
shot('haz_b_rib', b, (-9.0, .2), (-3.2, 4.4, 2.4), 22)
shot('haz_b_lip', b, (-1.8, 10.2), (5.8, 4.8, 12.8), 22)
shot('c_fuel_line', c, (-16.0, -13.0), (2, 2.4, -14.8), 22)
shot('c_pump_house', c, (16.8, -1.0), (8.4, 1.8, -7.6), 22)
shot('c_hall', c, (-5.0, .6), (-10, 2.8, -6.4), 20)
shot('b_hall', b, (9.8, -6.2), (-1.5, 3.4, 2.0), 20)
shot('b_camp', b, (-14.2, 9.6), (-18, 1.1, 14.2), 24)
shot('post_c', c, (24.6, 6.6), (21.2, 1.6, 10.2), 30)
shot('post_b', b, (26.4, 13.6), (24, 1.6, 17), 30)
shot('ground_1m_c', c, (-13.2, 5.0), (-14.6, 0, 5.1), 24)
shot('ground_1m_b', b, (-6.0, -1.6), (-4.2, 0, -.2), 22)
shot('node_c_pump', c, (11.2, -5.2), (9, .5, -6.3), 30)
shot('node_c_carcass', c, (15.9, 2.4), (14.5, .3, 1), 30)
shot('node_b_core', b, (-3.9, 1.6), (-2.5, .5, 3.2), 30)
shot('node_b_locker', b, (-10.6, 4.2), (-8.8, .9, 5.2), 30)
shot('island_b', b, (1.4, -12), (5.0, .6, -11.8), 22, deck=True)
shot('island_c', c, (5.4, 8), (8.2, .6, 8.1), 22, deck=True)
for h in ('c_span', 'c_roof', 'b_span', 'b_rib', 'b_lip'):
    SHOTS.append(dict(name='states_' + h, kind='states', piece=h, size=(1280, 560)))
SHOTS.append(dict(name='salvage_c', kind='nodes', zone=c, size=(1280, 720)))
SHOTS.append(dict(name='salvage_b', kind='nodes', zone=b, size=(1280, 720)))
SHOTS.append(dict(name='salvage_c_spent', kind='nodes', zone=c, spent=True, size=(1280, 720)))
SHOTS.append(dict(name='salvage_b_spent', kind='nodes', zone=b, spent=True, size=(1280, 720)))
SHOTS.append(dict(name='pieces', kind='pieces', size=(1280, 500)))
# low side-on, one structure at a time, so the supports can be judged by eye
CARRIES = dict(c_span='gantry', c_roof='processing_hall', b_span='catwalk', b_rib='vat_hall', b_lip='cooling_tower')
for zid, z_ in ZONES.items():
    for key in z_['structures']:
        SHOTS.append(dict(name=f'side_{zid}_{key}', kind='side', zone=zid, key=key, size=(1280, 720)))
SHOTS.append(dict(name='lods', kind='lods', size=(1280, 720)))

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.device = 'CPU'
S.cycles.shading_system = True
S.cycles.samples = 8 if QUICK else 16
S.cycles.use_denoising = True
S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.cycles.max_bounces = 3
S.cycles.diffuse_bounces = 2
S.cycles.glossy_bounces = 2
S.cycles.transparent_max_bounces = 6
S.render.threads_mode = 'FIXED'
S.render.threads = 12
S.render.use_persistent_data = True
S.render.image_settings.file_format = 'JPEG'
S.render.image_settings.quality = 90
S.view_settings.view_transform = 'Khronos PBR Neutral'
S.view_settings.look = 'None'

w = bpy.data.worlds.new('sky'); S.world = w; w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
N.clear()
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
L.new(tc.outputs['Generated'], sep.inputs[0])
rp = N.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements
e[0].position, e[0].color = 0.0, (.43, .32, .27, 1)
e[1].position, e[1].color = .62, (.075, .14, .30, 1)
for p_, col in ((.07, (.52, .40, .36, 1)), (.22, (.22, .27, .38, 1))):
    k = e.new(p_); k.color = col
L.new(sep.outputs['Z'], rp.inputs[0])
bg = N.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 1.15
L.new(rp.outputs[0], bg.inputs[0])
amb = N.new('ShaderNodeBackground')      # Ward's day ambient: near-neutral, warmed by the bounce off the bowl
amb.inputs['Strength'].default_value = 1.0
ar = N.new('ShaderNodeValToRGB'); ar.color_ramp.elements[0].color = (.62, .50, .40, 1); ar.color_ramp.elements[1].color = (.40, .41, .44, 1)
ar.color_ramp.elements[1].position = .8
L.new(sep.outputs['Z'], ar.inputs[0]); L.new(ar.outputs[0], amb.inputs[0])
lp = N.new('ShaderNodeLightPath'); ms = N.new('ShaderNodeMixShader')
L.new(lp.outputs['Is Camera Ray'], ms.inputs[0]); L.new(amb.outputs[0], ms.inputs[1]); L.new(bg.outputs[0], ms.inputs[2])
wo = N.new('ShaderNodeOutputWorld'); L.new(ms.outputs[0], wo.inputs[0])

sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.15; sun.color = (1, .86, .70); sun.angle = math.radians(.8)
so = bpy.data.objects.new('sun', sun); S.collection.objects.link(so)
d = U(.45, .86, -.40)          # toward the sun: high, south-east
so.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()


def img(path, srgb):
    i = bpy.data.images.load(str(path), check_existing=True)
    i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return i


def material(name):
    cur = bpy.data.materials.get('RV_' + name)
    if cur:
        return cur
    d = MATS[name]
    m = bpy.data.materials.new('RV_' + name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')

    def tex(key, srgb):
        t = N.new('ShaderNodeTexImage'); t.image = img(ART / d[key], srgb)
        return t
    base = tex('base', True); mask = tex('mask', False); nt = tex('normal', False)
    sc = N.new('ShaderNodeSeparateColor'); L.new(mask.outputs[0], sc.inputs[0])
    ao = N.new('ShaderNodeMix'); ao.data_type = 'RGBA'; ao.blend_type = 'MULTIPLY'; ao.inputs[0].default_value = .55
    L.new(base.outputs[0], ao.inputs[6]); L.new(sc.outputs[1], ao.inputs[7]); L.new(ao.outputs[2], bs.inputs['Base Color'])
    L.new(sc.outputs[0], bs.inputs['Metallic'])
    ro = N.new('ShaderNodeMath'); ro.operation = 'SUBTRACT'; ro.inputs[0].default_value = 1; ro.use_clamp = True
    L.new(mask.outputs[1], ro.inputs[1]); L.new(ro.outputs[0], bs.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); L.new(nt.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], bs.inputs['Normal'])
    nm.inputs['Strength'].default_value = 1.0
    if d.get('emission'):
        et = tex('emission', True); mu = N.new('ShaderNodeVectorMath'); mu.operation = 'MULTIPLY'
        mu.inputs[1].default_value = d['emissionColor'][:3]
        L.new(et.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1
    sh = bs.outputs[0]
    if d.get('clip'):
        gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = d['clip']
        L.new(base.outputs[1], gt.inputs[0])
        tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
        L.new(gt.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(sh, mx.inputs[2]); sh = mx.outputs[0]
    L.new(sh, out.inputs['Surface'])
    return m


def load(path, origin, keep, parent_coll):
    """origin in Unity world; keep(node name) -> show."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        base = o.name.split('.')[0]
        if not keep(base):
            bpy.data.objects.remove(o)
            continue
        for i, m in enumerate(o.data.materials if o.type == 'MESH' else []):
            o.data.materials[i] = material(m.name.split('.')[0])
        if o.parent is None:
            o.location = o.location + U(*origin)
        for col in list(o.users_collection):
            col.objects.unlink(o)
        parent_coll.objects.link(o)


def terrain(zone, coll, cx, cz, half=80, flat=None):
    n = 161
    t = (np.arange(n) / (n - 1) * 2 - 1)
    s = np.sign(t) * (np.abs(t) * .45 + np.abs(t) ** 3 * .55) * half * (2.2 if flat is None else 1)
    X, Z = np.meshgrid(s + cx, s + cz)
    Y = FIELD.ground(X, Z) if flat is None else np.zeros_like(X) + flat
    vs = np.stack([-X.ravel(), -Z.ravel(), Y.ravel()], 1)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1))
    a = (j * n + i).ravel()
    fs = np.stack([a, a + 1, a + n + 1, a + n], 1)
    me = bpy.data.meshes.new('ground')
    me.from_pydata(vs.tolist(), [], fs.tolist())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update()
    o = bpy.data.objects.new('ground', me); coll.objects.link(o)
    me.materials.append(ground_material(zone))
    return o


def script_sockets(node, report=None):
    """Blender 5.2 on Arch ships an oslquery binding that cannot return types, so the sockets are read from the .oso."""
    for line in OSO.read_text().splitlines():
        w = line.split()
        if len(w) < 3 or w[0] not in ('param', 'oparam'):
            continue
        kind = dict(color='NodeSocketColor', point='NodeSocketVector', normal='NodeSocketVector', float='NodeSocketFloat')[w[1]]
        socks = node.inputs if w[0] == 'param' else node.outputs
        if w[2] not in socks:
            socks.new(type=kind, name=w[2], identifier=w[2])
    return True


import _cycles
from cycles import osl as cycles_osl
OSO = HERE / 'work/burn_preview.oso'
assert _cycles.osl_compile(str(HERE / 'burn_preview.osl'), str(OSO)), 'OSL compile failed'
cycles_osl.update_script_node = script_sockets


def ground_material(zone):
    m = bpy.data.materials.new('ground_%s' % zone); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    sc = N.new('ShaderNodeScript'); sc.mode = 'EXTERNAL'; sc.filepath = str(OSO); script_sockets(sc)
    geo = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sp.inputs[0])

    def coord(scale, ox=0.0, oz=0.0):
        cb = N.new('ShaderNodeCombineXYZ')
        for k, o in ((0, ox), (1, oz)):
            mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'
            mu.inputs[1].default_value = -scale; mu.inputs[2].default_value = o
            L.new(sp.outputs[k], mu.inputs[0]); L.new(mu.outputs[0], cb.inputs[k])
        return cb.outputs[0]
    for layer, a, n, size in ((1, 'SandAlb', 'SandN', 1.8), (0, 'ScreeAlb', 'ScreeN', 2.6), (3, 'CrustAlb', 'CrustN', 1.35)):
        co = coord(1 / size)
        for kind, name in (('AH', a), ('NRA', n)):
            t = N.new('ShaderNodeTexImage'); t.image = img(HERE / f'work/layer{layer}_{kind}.png', kind == 'AH')
            t.image.alpha_mode = 'CHANNEL_PACKED'
            L.new(co, t.inputs[0]); L.new(t.outputs[0], sc.inputs[name])
    if zone:
        z = ZONES[zone]; H = z['radius'] + 9; cx, cz = z['centre']
        t = N.new('ShaderNodeTexImage'); t.image = img(ART / f'Ground/BurnMask_{zone}.png', False)
        t.image.alpha_mode = 'CHANNEL_PACKED'; t.extension = 'CLIP'
        L.new(coord(1 / (2 * H), -(cx - H) / (2 * H), -(cz - H) / (2 * H)), t.inputs[0])
        L.new(t.outputs[0], sc.inputs['Mask']); L.new(t.outputs[1], sc.inputs['MaskA'])
        sc.inputs['RectX'].default_value = cx - H; sc.inputs['RectZ'].default_value = cz - H
        sc.inputs['Extra'].default_value = 91.0 if zone == 'bloomworks' else 0.0
    m['script'] = sc.name
    for k, v in (('WorldX', 0.0), ('WorldZ', 0.0)):
        sc.inputs[k].default_value = v
    bs = N.new('ShaderNodeBsdfPrincipled'); out = N.new('ShaderNodeOutputMaterial')
    L.new(sc.outputs['Albedo'], bs.inputs['Base Color']); L.new(sc.outputs['Rough'], bs.inputs['Roughness'])
    L.new(sc.outputs['OutN'], bs.inputs['Normal']); L.new(sc.outputs['Emit'], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = 1
    L.new(bs.outputs[0], out.inputs[0])
    return m


def card_mat(v):
    m = bpy.data.materials.new('card'); m.use_nodes = True
    n = m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (v, v, v, 1); n.inputs['Roughness'].default_value = 1
    return m


CARDS = (card_mat(.9), card_mat(.18))
cam = bpy.data.cameras.new('cam'); cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'
co = bpy.data.objects.new('cam', cam); S.collection.objects.link(co); S.camera = co
card_objs = []
for m in CARDS:
    me = bpy.data.meshes.new('card'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.update()
    me.materials.append(m)
    o = bpy.data.objects.new('card', me); S.collection.objects.link(o); card_objs.append(o)

CUR = {}


def aim(eye, look, lens, size):
    S.render.resolution_x, S.render.resolution_y = [int(v * (.6 if QUICK else 1)) for v in size]
    cam.lens = lens; cam.clip_start = .03; cam.clip_end = 2000
    co.location = eye
    q = (look - eye).to_track_quat('-Z', 'Y')
    co.rotation_euler = q.to_euler()
    for m in bpy.data.materials:
        if 'script' in m:
            m.node_tree.nodes[m['script']].inputs['CamPos'].default_value = eye
    hw = 18 / lens; hh = hw * size[1] / size[0]
    d = .5
    right, up, fwd = q @ V((1, 0, 0)), q @ V((0, 1, 0)), q @ V((0, 0, -1))
    nd = U(.45, .86, -.40).normalized()
    n = (nd * .75 - fwd * .75).normalized()
    for i, o in enumerate(card_objs):
        o.location = eye + fwd * d + right * (-hw + .075 + .12 * i) * d + up * (-hh + .09) * d
        o.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
        o.scale = (.042 * d, .042 * d, 1)


def new_coll(key):
    for o in list(bpy.data.objects):
        if o.name not in ('sun', 'cam') and o not in card_objs:
            bpy.data.objects.remove(o)
    for c in list(S.collection.children):
        S.collection.children.unlink(c); bpy.data.collections.remove(c)
    for m in list(bpy.data.materials):
        if 'script' in m:
            bpy.data.materials.remove(m)
    c = bpy.data.collections.new(str(key)); S.collection.children.link(c)
    return c


def world(zone):
    if CUR.get('key') == zone:
        return
    CUR['key'] = zone
    coll = new_coll(zone)
    z = ZONES[zone]; cx, cz = z['centre']
    org = lambda at, g, y=0.0: (cx + at[0], g + y, cz + at[1])
    for k, b in z['structures'].items():
        load(ART / f'Structures/{zone}_{k}.glb', org(b['at'], b['ground']), lambda n: n == 'LOD0', coll)
    load(ART / f'Structures/{zone}_scatter.glb', org([0, 0], z['ground']), lambda n: n == 'LOD0', coll)
    states = dict(c_span='Weak', c_roof='Weak', b_span='Failing', b_rib='Failing', b_lip='Weak')
    for h in z['hazards']:
        if h['kind'] in ('span', 'overhead'):
            load(ART / f"Moving/{h['id']}.glb", org(h['at'], h['ground'], h['y']), lambda n, s=states[h['id']]: n == s, coll)
    for s in z['salvage']:
        load(ART / f"Salvage/{s['id']}.glb", org(s['at'], s['ground'], s['y']), lambda n: n in ('Body', 'Work'), coll)
    terrain(zone, coll, cx, cz)


def figure(coll, at):
    """1.8 m scale figure."""
    m = card_mat(.12)
    base = at[1]
    for dx, y0, y1, w in ((-.11, 0, .9, .15), (.11, 0, .9, .15), (0, .88, 1.48, .4), (-.27, .85, 1.45, .11), (.27, .85, 1.45, .11), (0, 1.55, 1.8, .22)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=U(at[0] + dx, base + (y0 + y1) / 2, at[2]))
        o = bpy.context.object; o.scale = (w, .18, y1 - y0); o.data.materials.append(m)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)


def studio(s):
    CUR['key'] = s['name']
    coll = new_coll(s['name'])
    B = dict()
    if s['kind'] == 'states':
        h = next(h for z in ZONES.values() for h in z['hazards'] if h['id'] == s['piece'])
        span = h['kind'] == 'span'
        base = h['ground'] + h['y']
        sx = h['size'][0] + 1.5
        shift = 0.0
        for i, st in enumerate(('Sound', 'Weak', 'Failing', 'Fallen')):
            x = (i - 1.5) * sx
            y = h['y'] if span else min(h['y'], 4.2)
            load(ART / f"Moving/{h['id']}.glb", (x, h['y'] if st == 'Fallen' else y, 0), lambda n, st=st: n == st, coll)
            figure(coll, (x - sx * .42, 0, 1.2))
        terrain(None, coll, 0, 0, 120, flat=-.06)
        return U(0, 1.65, -12.5 if span else -13.0), U(0, 2.3, 0), 17 if sx > 5.2 else 22
    if s['kind'] == 'side':
        z = ZONES[s['zone']]; cx, cz = z['centre']
        b = z['structures'][s['key']]
        ox, oz = cx + b['at'][0], cz + b['at'][1]
        load(ART / f"Structures/{s['zone']}_{s['key']}.glb", (ox, b['ground'], oz), lambda n: n == 'LOD0', coll)
        for h in z['hazards']:
            if CARRIES.get(h['id']) == s['key']:
                load(ART / f"Moving/{h['id']}.glb", (cx + h['at'][0], h['ground'] + h['y'], cz + h['at'][1]), lambda n: n == 'Weak', coll)
        terrain(s['zone'], coll, cx, cz)
        w, dep = b['size']
        hi = b['height'] + (1.0 if s['key'] != 'cooling_tower' else 2.5)
        lens = 28 if hi < 12 else 22
        hw = 18 / lens
        dist = max((w + 2.2) / 2 / hw, hi / 2 / (hw * .5625) * .95) + dep / 2
        ex, ez = ox, oz - dist
        if s['key'] == 'cooling_tower':     # the east side shows what the lip hangs from
            dist = max(7.5 / hw, hi / 2 / (hw * .5625)) + w / 2
            oz -= 3.0
            ex, ez = ox + dist, oz
        g = float(FIELD.ground(ex, ez))
        figure(coll, (ox - w / 2 - .5, float(FIELD.ground(ox - w / 2 - .5, oz - dep / 2 - .3)), oz - dep / 2 - .3))
        return U(ex, g + 1.0, ez), U(ox, b['ground'] + hi * .45, oz), lens
    if s['kind'] == 'lods':
        items = (('cinderline', 'flare_stack'), ('bloomworks', 'cooling_tower'))
        for j, (zid, key) in enumerate(items):
            for i in range(3):
                load(ART / f'Structures/{zid}_{key}.glb', ((i - 1) * 11.5 + (j - .5) * 36, 0, 0), lambda n, i=i: n == f'LOD{i}', coll)
        terrain(None, coll, 0, 0, 120, flat=-.3)
        return U(0, 2.2, -44), U(0, 8.5, 0), 21
    if s['kind'] == 'pieces':
        fs = sorted((ART / 'Pieces').glob('*.glb'))
        for i, f in enumerate(fs):
            load(f, ((i % 6 - 2.5) * .62, .16, (i // 6) * .6), lambda n: True, coll)
        terrain(None, coll, 0, 0, 30, flat=0.0)
        return U(0, 1.6, -2.0), U(0, .1, .3), 26
    items = [(n, ZONES[s['zone']]) for n in ZONES[s['zone']]['salvage']]
    show = ('Body', 'Spent') if s.get('spent') else ('Body', 'Work')
    for i, (n, z) in enumerate(items):
        x = (i % 6 - 2.5) * 2.2 + (1.1 if i >= 6 else 0)
        zz = (i // 6) * 4.2
        load(ART / f"Salvage/{n['id']}.glb", (x, .04, zz), lambda q: q in show, coll)
    terrain(None, coll, 0, 0, 60, flat=-.02)
    figure(coll, (6.3, 0, 4.2))
    return U(0, 5.2, -6.8), U(0, .3, 1.5), 21


for s in SHOTS:
    if not sel(s['name']):
        continue
    if s['kind'] == 'world':
        world(s['zone'])
        z = ZONES[s['zone']]; cx, cz = z['centre']
        if s.get('deck'):
            h = next(h for h in z['hazards'] if h['kind'] == 'span')
            ge = gl = h['ground'] + h['y']
        else:
            ge = float(FIELD.ground(cx + s['eye'][0], cz + s['eye'][1]))
            gl = float(FIELD.ground(cx + s['look'][0], cz + s['look'][2]))
        aim(U(cx + s['eye'][0], ge + s['h'], cz + s['eye'][1]), U(cx + s['look'][0], gl + s['look'][1], cz + s['look'][2]), s['lens'], s['size'])
    else:
        e, l, lens = studio(s)
        aim(e, l, lens, s['size'])
    S.render.filepath = str(OUT / (s['name'] + '.jpg'))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', s['name'], flush=True)
