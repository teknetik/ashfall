"""Shared Blender helpers for the Anchor device scripts (Blender 5.2, headless, Cycles on the CPU only)."""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BODY_GLB = os.path.join(REPO, "unity/AthenHill/Assets/AthenHill/Art/Imported/Meshy/colonist.glb")
FPARMS_GLB = os.path.join(REPO, "unity/AthenHill/Assets/AthenHill/Art/Armour/TutorialSet/TS_FPArms.glb")
WORK = os.path.join(HERE, "work")
RENDERS = os.path.join(HERE, "renders")
THREADS = 8


def script_args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def g2b(v):
    """glTF (+Y up, +Z front) to Blender (+Z up, -Y front), for points and directions."""
    return Vector((v[0], -v[2], v[1]))


def b2g(v):
    return Vector((v[0], v[2], -v[1]))


G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def gmat_to_bmat(m):
    """4x4 in glTF world space (nested lists) to the same frame expressed in Blender world space."""
    return G2B @ Matrix(m) @ G2B.inverted()


def reset_scene():
    for ob in bpy.data.objects[:]:
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in bpy.data.collections[:]:
        bpy.data.collections.remove(coll)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.images,
                  bpy.data.curves, bpy.data.armatures, bpy.data.actions, bpy.data.node_groups):
        for b in block[:]:
            if b.users == 0:
                block.remove(b)
    return bpy.context.scene


def setup_cycles(scene, w=1280, h=720, samples=64, transparent=False, view="Standard", exposure=0.0):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = THREADS
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.view_settings.view_transform = view
    scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0
    scene.render.use_persistent_data = False


def look_at_matrix(loc, target, up=(0, 0, 1)):
    loc, target, up = Vector(loc), Vector(target), Vector(up)
    f = (target - loc).normalized()
    z = -f
    x = up.cross(z)
    if x.length < 1e-6:
        x = Vector((1, 0, 0))
    x.normalize()
    y = z.cross(x)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], y[i], z[i], loc[i]
    return m


def add_camera(scene, name, loc, target, lens=50.0, up=(0, 0, 1), ortho_scale=None, clip=(0.01, 50.0), fstop=None,
               focus=None, sensor=36.0):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = sensor
    cam.clip_start, cam.clip_end = clip
    if ortho_scale:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho_scale
    if fstop:
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = fstop
        cam.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    ob = bpy.data.objects.new(name, cam)
    scene.collection.objects.link(ob)
    ob.matrix_world = look_at_matrix(loc, target, up)
    return ob


def add_area_light(scene, name, loc, target, power, size=0.3, color=(1, 1, 1), size_y=None, spread=None):
    li = bpy.data.lights.new(name, "AREA")
    li.energy = power
    li.color = color
    li.shape = "RECTANGLE" if size_y else "SQUARE"
    li.size = size
    if size_y:
        li.size_y = size_y
    if spread is not None:
        li.spread = spread
    ob = bpy.data.objects.new(name, li)
    scene.collection.objects.link(ob)
    ob.matrix_world = look_at_matrix(loc, target)
    return ob


def set_world(scene, color=(0.5, 0.5, 0.5), strength=1.0, sky=False, sun_elev=40.0, sun_rot=30.0):
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    nt = world.node_tree
    for n in nt.nodes[:]:
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    if sky:
        tex = nt.nodes.new("ShaderNodeTexSky")
        tex.sky_type = "MULTIPLE_SCATTERING"
        tex.sun_elevation = math.radians(sun_elev)
        tex.sun_rotation = math.radians(sun_rot)
        nt.links.new(tex.outputs[0], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (*color, 1.0)
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    return world


def simple_material(name, color, rough=0.5, metallic=0.0, emission=None, strength=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    bsdf = next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def add_plane(scene, name, loc, size, mat, normal=(0, 0, 1), up=(0, 1, 0)):
    """A rectangle (size = (sx, sy)) centred at loc, facing normal."""
    me = bpy.data.meshes.new(name)
    sx, sy = size
    n = Vector(normal).normalized()
    x = Vector(up).cross(n)
    if x.length < 1e-6:
        x = Vector((1, 0, 0))
    x.normalize()
    y = n.cross(x)
    c = Vector(loc)
    vs = [c + x * (-sx / 2) + y * (-sy / 2), c + x * (sx / 2) + y * (-sy / 2), c + x * (sx / 2) + y * (sy / 2),
          c + x * (-sx / 2) + y * (sy / 2)]
    me.from_pydata([tuple(v) for v in vs], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    return new


def import_body(path=BODY_GLB, rest=True):
    """Import the player body; returns (armature object, [mesh objects]). The armature is put in its rest pose."""
    new = import_glb(path)
    arm = next(o for o in new if o.type == "ARMATURE")
    meshes = [o for o in new if o.type == "MESH"]
    if arm.animation_data:
        arm.animation_data.action = None
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    if rest:
        arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    return arm, meshes


def render_to(scene, cam, path):
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


def load_json(path):
    with open(path) as f:
        return json.load(f)
