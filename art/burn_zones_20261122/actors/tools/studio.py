"""Shared review studio (Blender 5.2, Cycles CPU): desert sun and sky fill, a white and an 18 % grey card, a 1.8 m
marker. Scripts import it by adding their folder to sys.path."""
import bpy, math
from mathutils import Vector

SAMPLES = 16


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 2
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = 'PNG'
    s.render.threads_mode = 'FIXED'
    s.render.threads = 10
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.render.fps = 30
    return s


def material(name, rgb, rough=.85, emit=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (*rgb, 1)
    n.inputs['Roughness'].default_value = rough
    if emit:
        n.inputs['Emission Color'].default_value = (*rgb, 1)
        n.inputs['Emission Strength'].default_value = emit
    return m


def box(name, at, size, mat):
    x, y, z = (v / 2 for v in size)
    p = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(p, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = bpy.data.objects.new(name, me)
    o.location = at
    me.materials.append(mat)
    bpy.context.collection.objects.link(o)
    return o


def studio(marker=(-1.15, .3), cards=(1.15, .4), ground=(.30, .25, .20)):
    s = bpy.context.scene
    w = bpy.data.worlds.new('sky')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (.42, .47, .55, 1)
    bg.inputs[1].default_value = .75
    s.world = w
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 2.5
    sun.color = (1, .93, .84)
    sun.angle = math.radians(2)
    o = bpy.data.objects.new('sun', sun)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = Vector((-.45, .55, -.72)).to_track_quat('-Z', 'Y').to_euler()
    box('ground', (0, 0, -.005), (30, 30, .01), material('sand', ground))
    if marker:
        a, b = material('m1', (.6, .05, .03)), material('m2', (.8, .8, .8))
        for i in range(6):
            box('marker', (*marker, .15 + .3 * i), (.06, .06, .3), a if i % 2 == 0 else b)
    if cards:
        box('white', (cards[0], cards[1], .22), (.2, .02, .2), material('white', (.9, .9, .9)))
        box('grey', (cards[0], cards[1], .44), (.2, .02, .2), material('grey', (.18, .18, .18)))


def look(cam_at, target, lens=50, ortho=None):
    s = bpy.context.scene
    c = bpy.data.objects.get('cam')
    if not c:
        c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        bpy.context.collection.objects.link(c)
    c.data.type = 'ORTHO' if ortho else 'PERSP'
    c.data.lens = lens
    c.data.clip_start = .03
    if ortho:
        c.data.ortho_scale = ortho
    c.location = cam_at
    c.rotation_euler = (Vector(target) - Vector(cam_at)).to_track_quat('-Z', 'Y').to_euler()
    s.camera = c


def shot(path, w=640, h=640):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
