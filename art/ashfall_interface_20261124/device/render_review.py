"""Review renders of the Anchor device (Cycles, CPU, 1280x720).

Run: blender.sh /abs/path/render_review.py -- [set] [prefix] [views]
  set:    device (studio views of the device alone), arm (on the game's first-person arm), all (default)
  prefix: file name prefix in renders/ (default "review")
  views:  optional comma list to limit the run: beauty, top, side, end, close (device);
          firstperson, onarm_close, armoured, extension, flexion (arm)
Uses the materials stored in anchor_device.blend; a group that has none (a freshly built, unbaked file) gets the
procedural source materials, which is how a material change is previewed before the bake.

Exposure: every lit view has a card of albedo 0.8 in frame or beside the device. Its displayed value is printed
("card ..."); under AgX with the light normalised it reads about 200 of 255, light grey, never clipped.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bl_common as C  # noqa: E402

ARGS = C.script_args()
SET = ARGS[0] if ARGS else "all"
PREFIX = ARGS[1] if len(ARGS) > 1 else "review"
ONLY = ARGS[2].split(",") if len(ARGS) > 2 else None
SAMPLES = 64

bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "anchor_device.blend"))
import device_materials as DM  # noqa: E402

scene = bpy.context.scene
ROOT = bpy.data.objects["AnchorDevice"]
GROUPS = [o for o in ROOT.children if o.type == "MESH"]
for ob in GROUPS:
    if not ob.data.materials or ob.data.materials[0] is None:
        DM.assign_procedural([ob])

OUT = C.RENDERS
ARMOUR_DIR = os.path.dirname(C.FPARMS_GLB)
os.makedirs(OUT, exist_ok=True)


def want(view):
    return ONLY is None or view in ONLY


def lights_off():
    for ob in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(ob, do_unlink=True)


def card(loc, normal, up, size=0.02):
    mat = C.simple_material("WhiteCard", (0.8, 0.8, 0.8), rough=0.85)
    return C.add_plane(scene, "WhiteCard", loc, (size, size), mat, normal=normal, up=up)


def ground(z, color=(0.30, 0.27, 0.23), size=3.0):
    mat = C.simple_material("Ground", color, rough=0.85)
    return C.add_plane(scene, "Ground", (0, 0, z), (size, size), mat)


def sample(path, cam, point):
    """Displayed sRGB (0-255) of the rendered image at a world point, mean of a 5 x 5 patch; None if off frame."""
    v = world_to_camera_view(scene, cam, Vector(point))
    if not (0.02 < v.x < 0.98 and 0.02 < v.y < 0.98 and v.z > 0):
        return None
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    a = a.reshape(h, w, 4)
    x, y = int(v.x * w), int(v.y * h)
    return tuple(int(round(c * 255)) for c in a[y - 2:y + 3, x - 2:x + 3, :3].mean((0, 1)))


def render(cam, name, card_at=None):
    path = os.path.join(OUT, "%s_%s.png" % (PREFIX, name))
    C.render_to(scene, cam, path)
    if card_at is not None:
        print("card", name, sample(path, cam, card_at))
    return path


def device_set():
    lights_off()
    # exposure -0.7: with this rig at 0 the 0.30 ground displayed at 190 and the 0.8 card clipped toward white
    C.setup_cycles(scene, 1280, 720, SAMPLES, view="AgX", exposure=-0.7)
    C.set_world(scene, color=(0.42, 0.44, 0.47), strength=0.55)
    zmin = min((ob.matrix_world @ Vector(c)).z for ob in GROUPS for c in ob.bound_box)
    ground(zmin - 0.0005)
    # the card lies on the ground beyond the elbow end: near the left edge of the beauty view, clear of the shadow
    card_at = Vector((-0.046, 0.161, zmin + 0.0002))
    card(card_at, (0, 0, 1), (0, 1, 0), 0.03)
    tgt = Vector((0.0, -0.005, 0.0))
    C.add_area_light(scene, "Key", (-0.35, -0.45, 0.55), tgt, 18.0, size=0.35)
    C.add_area_light(scene, "Rim", (0.45, 0.35, 0.25), tgt, 9.0, size=0.25, color=(0.85, 0.9, 1.0))
    C.add_area_light(scene, "Fill", (0.4, -0.5, 0.1), tgt, 3.0, size=0.6)
    cams = {
        "beauty": C.add_camera(scene, "cam_beauty", (-0.17, -0.25, 0.17), (0.0, 0.002, -0.012), lens=60),
        "top": C.add_camera(scene, "cam_top", (0, 0.012, 0.5), (0, 0.012, 0), up=(1, 0, 0), ortho_scale=0.2),
        "side": C.add_camera(scene, "cam_side", (-0.5, 0.012, -0.036), (0, 0.012, -0.036), ortho_scale=0.21),
        "end": C.add_camera(scene, "cam_end", (0, -0.5, -0.036), (0, 0, -0.036), ortho_scale=0.21),
        # screen and projector lens, from the hand end on the thumb side
        "close": C.add_camera(scene, "cam_close", (-0.075, -0.165, 0.105), (0.0, -0.014, 0.004), lens=70),
    }
    for k, cam in cams.items():
        if want(k):
            render(cam, k, card_at)


# ------------------------------------------------------------------------------------------------- on the arm
VFOV = 50.0          # the game's first-person vertical field of view (ARCHITECTURE.md 3.2)
VIEW_XY = (0.60, 0.27)   # where the device sits in the view: x from the left, y from the bottom
VIEW_DIST = 0.38     # metres from the eye
CAM_PITCH = 8.0      # degrees below the horizon
FOREARM_LENS = (0.86, 0.17, 0.48)  # forearm axis toward the hand, in lens space (right, up, away)
SCREEN_ROLL = 15.0   # degrees the screen is rolled back from facing the eye, which shows the thumb-side skirt
SHOULDER_LENS = (-0.19, -0.22, -0.07)  # where the left shoulder sits relative to the eye (right, up, away)


def device_to_body_matrix(m, info):
    """Device frame -> Blender world of the imported body (rest pose)."""
    W = Vector(m["wrist_joint"])
    a = Vector(m["axis_toward_hand"])
    d = Vector(m["dorsal"])
    u = Vector(m["ulnar"])
    k = info["slope_k"]
    N = math.sqrt(1 + k * k)
    s0, h0 = info["s0_mm"] / 1000.0, info["h0_mm"] / 1000.0
    o = W - a * s0 + d * h0
    X, Y, Z = u, (-a + d * k) / N, (a * k + d) / N
    mat = Matrix.Identity(4)
    for i, v in enumerate((X, Y, Z)):
        vb = C.g2b(v)
        for r in range(3):
            mat[r][i] = vb[r]
    ob = C.g2b(o)
    for r in range(3):
        mat[r][3] = ob[r]
    return mat


def sky_world(zenith=(0.14, 0.27, 0.52), horizon=(0.62, 0.52, 0.40), below=(0.16, 0.12, 0.085)):
    """A plain gradient sky with known radiance (the sky texture's own scale made the first pass 2.5 stops hot)."""
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    nt = world.node_tree
    for n in nt.nodes[:]:
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])

    def ramp(a, b):
        n = nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(sep.outputs["Z"], n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value = a, b
        n.clamp = True
        return n.outputs[0]

    def mix(fac, ca, cb):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        ins = [s for s in n.inputs if s.type == "RGBA"]
        nt.links.new(fac, n.inputs[0])
        for sock, c in zip(ins, (ca, cb)):
            if isinstance(c, tuple):
                sock.default_value = (*c, 1.0)
            else:
                nt.links.new(c, sock)
        return [s for s in n.outputs if s.type == "RGBA"][0]

    sky = mix(ramp(0.0, 0.45), horizon, zenith)
    col = mix(ramp(-0.03, 0.0), below, sky)
    nt.links.new(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs["Surface"])


def attach_skinned(path, arm):
    """Import a skinned armour piece made for the same rig and bind it to `arm`. Returns its mesh objects."""
    new = C.import_glb(path)
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        for md in o.modifiers:
            if md.type == "ARMATURE":
                md.object = arm
        o.parent = arm
        o.matrix_parent_inverse.identity()
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def body_skin_material():
    """TS_FPArms.glb carries no textures (the game gives it the body's skin material): take it from the body."""
    new = C.import_glb(C.BODY_GLB)
    mesh = next(o for o in new if o.type == "MESH" and o.data.materials)
    mat = mesh.data.materials[0]
    mat.use_fake_user = True
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    return mat


def basis(x, y):
    z = x.cross(y)
    return Matrix((x, y, z)).transposed()


class ArmRig:
    """The game's first-person arms with the device on LeftForeArm, placed in lens space the way the game places
    its arm clone (the body is hidden, the shoulder is put where the view needs it)."""

    def __init__(self):
        self.m = C.load_json(os.path.join(C.WORK, "arm_measure.json"))
        info = C.load_json(os.path.join(C.WORK, "build_info.json"))
        self.s0, self.h0 = info["s0_mm"] / 1000.0, info["h0_mm"] / 1000.0
        self.arm, meshes = C.import_body(C.FPARMS_GLB)
        self.rest_matrix = self.arm.matrix_world.copy()
        skin = body_skin_material()
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(skin)
        self.gloves = attach_skinned(os.path.join(ARMOUR_DIR, "TS_Gloves.glb"), self.arm)
        self.guards = attach_skinned(os.path.join(ARMOUR_DIR, "TS_ArmGuards.glb"), self.arm)
        bpy.context.view_layer.update()
        arm = self.arm
        wr = arm.matrix_world @ arm.pose.bones["LeftHand"].bone.head_local
        print("wrist check (m):", (wr - C.g2b(self.m["wrist_joint"])).length)
        ROOT.matrix_world = device_to_body_matrix(self.m, info)
        bpy.context.view_layer.update()
        mw = ROOT.matrix_world.copy()
        ROOT.parent = arm
        ROOT.parent_type = "BONE"
        ROOT.parent_bone = "LeftForeArm"
        ROOT.matrix_world = mw
        bpy.context.view_layer.update()
        arm.data.pose_position = "POSE"

    def armour(self, on):
        for o in self.gloves + self.guards:
            o.hide_render = not on
            o.hide_set(not on)

    def pose(self, cam_m, wrist_bend_deg=0.0):
        """Put the device at VIEW_XY, VIEW_DIST of the camera. wrist_bend_deg > 0 extends the wrist (back of the hand
        toward the forearm), < 0 flexes it. Returns (a, d, wrist): forearm axis, dorsal axis, wrist joint (world)."""
        arm = self.arm
        bones = arm.pose.bones
        arm.matrix_world = self.rest_matrix.copy()  # a second pose starts from the same place
        bpy.context.view_layer.update()
        Rc = cam_m.to_3x3()

        def lens(x, y, z):  # lens space (right, up, away) to a world direction
            return Rc @ Vector((x, y, -z))

        t = math.tan(math.radians(VFOV / 2))
        ray = Vector(((VIEW_XY[0] - 0.5) * 2 * t * 16 / 9, (VIEW_XY[1] - 0.5) * 2 * t, 1.0)).normalized()
        o_dev = cam_m.translation + lens(*ray) * VIEW_DIST
        a = lens(*FOREARM_LENS).normalized()
        to_eye = -lens(*ray)
        d = (to_eye - a * to_eye.dot(a)).normalized()
        cands = [d * math.cos(s * math.radians(SCREEN_ROLL)) + a.cross(d) * math.sin(s * math.radians(SCREEN_ROLL))
                 for s in (1, -1)]
        d = max(cands, key=lambda v: v.dot(Rc @ Vector((0, 1, 0))))
        wrist = o_dev + a * self.s0 - d * self.h0

        am = arm.matrix_world
        S0 = am @ bones["LeftArm"].bone.head_local
        E0 = am @ bones["LeftForeArm"].bone.head_local
        W0 = am @ bones["LeftHand"].bone.head_local
        lu, lf = (E0 - S0).length, (W0 - E0).length
        elbow = wrist - a * lf
        s_nat = cam_m.translation + lens(*SHOULDER_LENS)
        shoulder = elbow + (s_nat - elbow).normalized() * lu
        # move the whole rig so its left shoulder is there; the body faces the way the camera looks
        arm.matrix_world = Matrix.Translation(shoulder - S0) @ arm.matrix_world
        bpy.context.view_layer.update()
        am = arm.matrix_world
        ami = am.inverted()
        a_rest = C.g2b(self.m["axis_toward_hand"]).normalized()
        d_rest = C.g2b(self.m["dorsal"]).normalized()
        R_fore = basis(a, d) @ basis(a_rest, d_rest).inverted()
        R_up = (E0 - S0).normalized().rotation_difference((elbow - shoulder).normalized()).to_matrix()
        R_hand = Matrix.Rotation(math.radians(wrist_bend_deg), 3, a.cross(d)) @ R_fore

        def set_world(n, R, head):
            pb = bones[n]
            rest = am @ pb.bone.matrix_local
            M = (R @ rest.to_3x3()).to_4x4()
            M.translation = head
            pb.matrix = ami @ M
            bpy.context.view_layer.update()

        set_world("LeftArm", R_up, shoulder)
        set_world("LeftForeArm", R_fore, elbow)
        set_world("LeftHand", R_hand, wrist)
        for pb in bones:  # a loose fist
            n = pb.name.lower()
            if n.endswith("_l") and any(f in n for f in ("index", "middle", "ring", "pinky")):
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = (math.radians(62 if "_01" in n else 72), 0, 0)
            if n.endswith("_l") and "thumb" in n:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = (math.radians(24), 0, 0)
        bpy.context.view_layer.update()
        return a, d, wrist


def arm_set():
    lights_off()
    rig = ArmRig()
    eye = Vector((0.0, 0.0, 1.62))
    p = math.radians(CAM_PITCH)
    fwd = Vector((0.0, -math.cos(p), -math.sin(p)))
    cam = C.add_camera(scene, "cam_fp", eye, eye + fwd, lens=12.0 / math.tan(math.radians(VFOV / 2)),
                       clip=(0.05, 5000.0))
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24.0
    bpy.context.view_layer.update()
    a, d, wrist = rig.pose(cam.matrix_world)
    dev = ROOT.matrix_world.translation.copy()
    v = world_to_camera_view(scene, cam, dev)
    print("device in view (x from left, y from bottom) %.3f %.3f, %.3f m from the eye" % (v.x, v.y, (dev - eye).length))
    X = ROOT.matrix_world.to_3x3() @ Vector((1, 0, 0))
    up_view = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
    right_view = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
    print("device +X (ulnar, the mark's open top) in the view: up %.2f, right %.2f" % (X.dot(up_view), X.dot(right_view)))
    print("forearm axis toward the hand in the view: right %.2f, up %.2f" % (a.dot(right_view), a.dot(up_view)))
    fwd_view = -(cam.matrix_world.to_3x3() @ Vector((0, 0, 1)))
    Yd = ROOT.matrix_world.to_3x3() @ Vector((0, 0, 1))  # device dorsal axis (the screen normal), Blender frame
    json.dump({
        "what": "the pose of the review renders (render_review.py): the game's first-person arms placed in lens "
                "space; right/up/away are the camera's axes",
        "vertical_fov_deg": VFOV, "camera_pitch_below_horizon_deg": CAM_PITCH,
        "device_in_view_xy": [round(v.x, 3), round(v.y, 3)], "device_distance_m": round((dev - eye).length, 3),
        "mark_open_top_axis_in_view": {"right": round(X.dot(right_view), 3), "up": round(X.dot(up_view), 3),
                                       "away": round(X.dot(fwd_view), 3)},
        "forearm_axis_toward_hand_in_view": {"right": round(a.dot(right_view), 3), "up": round(a.dot(up_view), 3),
                                             "away": round(a.dot(fwd_view), 3)},
        "screen_normal_in_view": {"right": round(Yd.dot(right_view), 3), "up": round(Yd.dot(up_view), 3),
                                  "away": round(Yd.dot(fwd_view), 3)},
    }, open(os.path.join(C.WORK, "review_pose.json"), "w"), indent=1)

    C.setup_cycles(scene, 1280, 720, SAMPLES, view="AgX", exposure=0.0)
    sky_world()
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 3.0   # about pi W/m2 puts a white card facing the sun at 1.0
    sun.angle = math.radians(1.5)
    sun.color = (1.0, 0.90, 0.78)
    so = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(so)
    so.matrix_world = C.look_at_matrix(dev - right_view * 0.7 + Vector((0, 0, 1.0)) - fwd * 0.25, dev)
    ground(0.0, color=(0.36, 0.28, 0.20), size=3000.0)
    # the exposure card lies on the ground where the lower right of the view lands
    t = math.tan(math.radians(VFOV / 2))
    ray = cam.matrix_world.to_3x3() @ Vector(((0.90 - 0.5) * 2 * t * 16 / 9, (0.11 - 0.5) * 2 * t, -1.0))
    card_at = eye + ray * (-(eye.z - 0.002) / ray.z)
    card(card_at, (0, 0, 1), (0, 1, 0), 0.4)

    def close_cam(name):
        c2 = C.add_camera(scene, name, dev + (eye - dev).normalized() * 0.21, dev + a * 0.004, lens=50.0,
                          clip=(0.02, 5000.0))
        return c2

    if want("firstperson") or want("onarm_close"):
        rig.armour(False)
        if want("firstperson"):
            render(cam, "firstperson", card_at)
        if want("onarm_close"):
            render(close_cam("cam_fp_close"), "onarm_close")
    if want("armoured"):
        rig.armour(True)
        render(cam, "firstperson_armoured", card_at)
        render(close_cam("cam_fp_close_armoured"), "onarm_close_armoured")
    for name, bend in (("extension", 35.0), ("flexion", -35.0)):
        if not want(name):
            continue
        rig.armour(False)
        a, d, wrist = rig.pose(cam.matrix_world, bend)
        # look at the crease the bend closes: the back of the wrist when extended, the palm side when flexed,
        # from that side and a little from the thumb side
        side = d if bend > 0 else -d
        radial = a.cross(d)
        tgt = wrist + side * 0.03
        cw = C.add_camera(scene, "cam_" + name, tgt + (side * 0.75 - a * 0.15 + radial * 0.55).normalized() * 0.22,
                          tgt, lens=50.0, clip=(0.02, 5000.0))
        render(cw, "wrist_" + name)


if SET in ("device", "all"):
    device_set()
if SET in ("arm", "all"):
    arm_set()
print("RESULT ok")
